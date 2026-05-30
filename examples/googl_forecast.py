"""
Google (GOOGL) stock forecast & analysis using the Kronos foundation model.

Fetches recent daily OHLCV data via yfinance, runs the Kronos predictor to
forecast the next N trading days, saves a chart, and prints a plain-English
analysis (expected direction, return, range, volatility).

Usage:
    python examples/googl_forecast.py                  # GOOGL, 30-day horizon
    python examples/googl_forecast.py MSFT 20 cpu      # ticker horizon device

Note: Kronos forecasts candlesticks statistically from price/volume patterns.
It has no knowledge of news, earnings, or fundamentals. Treat output as a
probabilistic pattern projection, NOT investment advice.
"""

import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # headless: save to file instead of opening a window
import matplotlib.pyplot as plt
import yfinance as yf

from model import Kronos, KronosTokenizer, KronosPredictor


def pick_device(requested: str | None) -> str:
    import torch

    if requested:
        return requested
    if torch.cuda.is_available():
        return "cuda:0"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def fetch_ohlcv(ticker: str, lookback: int) -> pd.DataFrame:
    """Return a clean OHLCV dataframe with lowercase columns + an 'amount' col."""
    # Pull extra calendar days so we land >= lookback trading days.
    raw = yf.download(
        ticker,
        period="3y",
        interval="1d",
        auto_adjust=True,
        progress=False,
    )
    if raw.empty:
        raise SystemExit(f"No data returned for '{ticker}'. Check the symbol.")

    # yfinance returns a MultiIndex (field, ticker) for single tickers too.
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)

    raw = raw.rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume",
        }
    )
    df = raw[["open", "high", "low", "close", "volume"]].copy()
    df["amount"] = df["close"] * df["volume"]  # turnover proxy (optional col)
    df = df.dropna().tail(lookback)
    df.index.name = "timestamps"
    return df.reset_index()


def main():
    ticker = sys.argv[1].upper() if len(sys.argv) > 1 else "GOOGL"
    pred_len = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    device = pick_device(sys.argv[3] if len(sys.argv) > 3 else None)

    lookback = 400  # <= Kronos-small/base max_context of 512

    print(f"Device: {device}")
    print(f"Fetching {lookback} trading days of {ticker}...")
    df = fetch_ohlcv(ticker, lookback)
    print(f"Got {len(df)} rows: {df['timestamps'].iloc[0].date()} -> "
          f"{df['timestamps'].iloc[-1].date()}")

    print("Loading Kronos-small + tokenizer (first run downloads from HF)...")
    tokenizer = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base")
    model = Kronos.from_pretrained("NeoQuasar/Kronos-small")
    predictor = KronosPredictor(model, tokenizer, device=device, max_context=512)

    x_df = df[["open", "high", "low", "close", "volume", "amount"]]
    x_timestamp = df["timestamps"]
    # Future business days (skips weekends; ignores market holidays).
    last = df["timestamps"].iloc[-1]
    y_timestamp = pd.Series(
        pd.bdate_range(start=last + pd.Timedelta(days=1), periods=pred_len)
    )

    print(f"Forecasting next {pred_len} trading days...")
    pred_df = predictor.predict(
        df=x_df,
        x_timestamp=x_timestamp,
        y_timestamp=y_timestamp,
        pred_len=pred_len,
        T=1.0,
        top_p=0.9,
        sample_count=5,  # average several sampled paths for a smoother estimate
        verbose=True,
    )
    pred_df.index = y_timestamp.values

    # ---- Analysis ----
    last_close = float(x_df["close"].iloc[-1])
    fc_close = pred_df["close"].astype(float)
    end_price = float(fc_close.iloc[-1])
    fc_high = float(pred_df["high"].astype(float).max())
    fc_low = float(pred_df["low"].astype(float).min())
    total_ret = (end_price / last_close - 1) * 100
    daily_rets = fc_close.pct_change().dropna()
    ann_vol = float(daily_rets.std() * np.sqrt(252) * 100)
    direction = "UP ▲" if total_ret > 0 else "DOWN ▼"

    print("\n" + "=" * 60)
    print(f"  KRONOS FORECAST — {ticker}")
    print("=" * 60)
    print(f"  Last close ({df['timestamps'].iloc[-1].date()}): ${last_close:,.2f}")
    print(f"  Horizon: {pred_len} trading days "
          f"(through {y_timestamp.iloc[-1].date()})")
    print(f"  Projected close: ${end_price:,.2f}  ({total_ret:+.2f}%)")
    print(f"  Overall direction: {direction}")
    print(f"  Projected range: ${fc_low:,.2f} – ${fc_high:,.2f}")
    print(f"  Implied annualized volatility: {ann_vol:.1f}%")
    print("=" * 60)
    print("  NOTE: statistical pattern projection, not investment advice.")
    print("=" * 60 + "\n")

    # ---- Chart ----
    out_png = os.path.join(os.path.dirname(__file__), f"{ticker}_kronos_forecast.png")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 1]})
    hist_t = df["timestamps"]
    ax1.plot(hist_t, x_df["close"], color="#1f77b4", lw=1.4, label="History")
    ax1.plot(pred_df.index, fc_close, color="#d62728", lw=1.6, label="Forecast")
    ax1.fill_between(pred_df.index, pred_df["low"].astype(float),
                     pred_df["high"].astype(float), color="#d62728", alpha=0.15,
                     label="Forecast H/L band")
    ax1.axvline(hist_t.iloc[-1], color="gray", ls="--", lw=0.8)
    ax1.set_title(f"{ticker} — Kronos {pred_len}-day forecast "
                  f"({total_ret:+.1f}%)", fontsize=14)
    ax1.set_ylabel("Price ($)")
    ax1.legend(loc="upper left")
    ax1.grid(alpha=0.3)

    ax2.bar(hist_t, x_df["volume"], color="#1f77b4", alpha=0.6, width=1.0)
    ax2.bar(pred_df.index, pred_df["volume"].astype(float), color="#d62728",
            alpha=0.6, width=1.0)
    ax2.set_ylabel("Volume")
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_png, dpi=130)
    print(f"Chart saved to: {out_png}")

    csv_out = os.path.join(os.path.dirname(__file__), f"{ticker}_forecast.csv")
    pred_df.to_csv(csv_out)
    print(f"Forecast table saved to: {csv_out}")


if __name__ == "__main__":
    main()
