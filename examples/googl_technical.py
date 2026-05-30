"""
Technical breakdown + Kronos-based price target for a stock (default GOOGL).

Pure pandas/numpy indicators (no TA-Lib needed):
  trend:    SMA20/50/200, EMA12/26, MACD
  momentum: RSI(14), MACD histogram, 1/3/6/12-mo returns
  vol:      ATR(14), Bollinger Bands(20,2), annualized vol
  levels:   52-wk high/low, recent swing support/resistance, BB edges

Then runs Kronos with many sampled paths to produce a base/bull/bear target.

Usage: python examples/googl_technical.py [TICKER] [HORIZON_DAYS] [DEVICE]
Not investment advice — statistical + rules-based projection only.
"""

import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import pandas as pd
import yfinance as yf

from model import Kronos, KronosTokenizer, KronosPredictor


# ---------------- indicators ----------------
def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn
    return 100 - 100 / (1 + rs)


def atr(df, n=14):
    h, l, c = df["high"], df["low"], df["close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def macd(close, fast=12, slow=26, sig=9):
    ema_f = close.ewm(span=fast, adjust=False).mean()
    ema_s = close.ewm(span=slow, adjust=False).mean()
    line = ema_f - ema_s
    signal = line.ewm(span=sig, adjust=False).mean()
    return line, signal, line - signal


def swing_levels(df, window=5, lookback=120):
    """Recent fractal swing highs (resistance) / lows (support)."""
    d = df.tail(lookback)
    highs, lows = [], []
    h, l = d["high"].values, d["low"].values
    for i in range(window, len(d) - window):
        if h[i] == max(h[i - window:i + window + 1]):
            highs.append(h[i])
        if l[i] == min(l[i - window:i + window + 1]):
            lows.append(l[i])
    return sorted(set(round(x, 2) for x in lows)), sorted(set(round(x, 2) for x in highs))


def fetch(ticker, lookback=400):
    raw = yf.download(ticker, period="3y", interval="1d", auto_adjust=True, progress=False)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw = raw.rename(columns=str.lower)
    df = raw[["open", "high", "low", "close", "volume"]].dropna()
    df["amount"] = df["close"] * df["volume"]
    return df.tail(lookback)


def pick_device(req):
    import torch
    if req:
        return req
    if torch.cuda.is_available():
        return "cuda:0"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def main():
    ticker = sys.argv[1].upper() if len(sys.argv) > 1 else "GOOGL"
    horizon = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    device = pick_device(sys.argv[3] if len(sys.argv) > 3 else None)

    df = fetch(ticker)
    c = df["close"]
    price = float(c.iloc[-1])

    sma20, sma50, sma200 = c.rolling(20).mean(), c.rolling(50).mean(), c.rolling(200).mean()
    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    r = rsi(c)
    ml, ms, mh = macd(c)
    a = atr(df)
    bb_mid = c.rolling(20).mean()
    bb_std = c.rolling(20).std()
    bb_up, bb_lo = bb_mid + 2 * bb_std, bb_mid - 2 * bb_std

    hi52, lo52 = float(c.tail(252).max()), float(c.tail(252).min())
    supports, resistances = swing_levels(df)
    near_sup = [s for s in supports if s < price][-3:]
    near_res = [s for s in resistances if s > price][:3]

    def ret(n):
        return (price / float(c.iloc[-n]) - 1) * 100 if len(c) > n else float("nan")

    ann_vol = float(c.pct_change().tail(60).std() * np.sqrt(252) * 100)
    last = lambda s: float(s.iloc[-1])

    # ---- Kronos multi-sample target ----
    print("Running Kronos (multi-sample) for price target...")
    tok = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base")
    mdl = Kronos.from_pretrained("NeoQuasar/Kronos-small")
    predictor = KronosPredictor(mdl, tok, device=device, max_context=512)
    x_df = df[["open", "high", "low", "close", "volume", "amount"]].reset_index(drop=True)
    x_ts = pd.Series(df.index)
    y_ts = pd.Series(pd.bdate_range(start=df.index[-1] + pd.Timedelta(days=1), periods=horizon))

    finals = []
    paths = []
    for i in range(8):  # 8 independent sampled trajectories
        p = predictor.predict(df=x_df, x_timestamp=x_ts, y_timestamp=y_ts,
                              pred_len=horizon, T=1.0, top_p=0.9, sample_count=3,
                              verbose=False)
        finals.append(float(p["close"].iloc[-1]))
        paths.append(p["close"].astype(float).values)
    finals = np.array(sorted(finals))
    base = float(np.median(finals))
    bear, bull = float(np.percentile(finals, 15)), float(np.percentile(finals, 85))

    # ---- scorecard ----
    signals = []
    signals.append(("Price vs SMA50", "bull" if price > last(sma50) else "bear"))
    signals.append(("Price vs SMA200", "bull" if price > last(sma200) else "bear"))
    signals.append(("SMA50 vs SMA200 (cross)", "bull" if last(sma50) > last(sma200) else "bear"))
    signals.append(("MACD vs signal", "bull" if last(ml) > last(ms) else "bear"))
    rv = last(r)
    signals.append(("RSI(14)", "bear" if rv > 70 else "bull" if rv < 30 else "neutral"))
    signals.append(("Price vs BB mid", "bull" if price > last(bb_mid) else "bear"))
    bulls = sum(1 for _, s in signals if s == "bull")
    bears = sum(1 for _, s in signals if s == "bear")
    bias = "BULLISH" if bulls > bears else "BEARISH" if bears > bulls else "NEUTRAL"

    p = print
    p("\n" + "=" * 64)
    p(f"  {ticker} — TECHNICAL BREAKDOWN   (close ${price:,.2f}, {df.index[-1].date()})")
    p("=" * 64)
    p("\n  TREND")
    p(f"    SMA20  ${last(sma20):,.2f}   SMA50 ${last(sma50):,.2f}   SMA200 ${last(sma200):,.2f}")
    p(f"    EMA12  ${last(ema12):,.2f}   EMA26 ${last(ema26):,.2f}")
    p(f"    Structure: {'price above all SMAs (uptrend)' if price>last(sma20)>last(sma50)>last(sma200) else 'mixed / see scorecard'}")
    p("\n  MOMENTUM")
    p(f"    RSI(14): {rv:.1f}  ({'overbought' if rv>70 else 'oversold' if rv<30 else 'neutral'})")
    p(f"    MACD: line {last(ml):+.2f}  signal {last(ms):+.2f}  hist {last(mh):+.2f} "
      f"({'bullish' if last(mh)>0 else 'bearish'})")
    p(f"    Returns: 1mo {ret(21):+.1f}%   3mo {ret(63):+.1f}%   6mo {ret(126):+.1f}%   12mo {ret(252):+.1f}%")
    p("\n  VOLATILITY")
    p(f"    ATR(14): ${last(a):,.2f} ({last(a)/price*100:.1f}% of price)   60d ann. vol: {ann_vol:.1f}%")
    p(f"    Bollinger(20,2): ${last(bb_lo):,.2f}  ..  ${last(bb_mid):,.2f}  ..  ${last(bb_up):,.2f}")
    p("\n  KEY LEVELS")
    p(f"    52-wk range: ${lo52:,.2f}  –  ${hi52:,.2f}   (now {((price-lo52)/(hi52-lo52)*100):.0f}% of range)")
    p(f"    Support:    {', '.join(f'${s:,.2f}' for s in near_sup) or 'n/a'}")
    p(f"    Resistance: {', '.join(f'${s:,.2f}' for s in near_res) or 'n/a'}")
    p("\n  SIGNAL SCORECARD")
    for name, s in signals:
        mark = "▲" if s == "bull" else "▼" if s == "bear" else "•"
        p(f"    {mark} {name:<26} {s}")
    p(f"    => {bulls} bullish / {bears} bearish  ->  {bias}")
    p("\n  KRONOS PRICE TARGET  (" + f"{horizon} trading days, 8x3 sampled paths)")
    p(f"    Bear (15th pct):  ${bear:,.2f}  ({(bear/price-1)*100:+.1f}%)")
    p(f"    Base (median):    ${base:,.2f}  ({(base/price-1)*100:+.1f}%)")
    p(f"    Bull (85th pct):  ${bull:,.2f}  ({(bull/price-1)*100:+.1f}%)")
    p("=" * 64)
    p("  Statistical + rules-based projection. NOT investment advice.")
    p("=" * 64 + "\n")


if __name__ == "__main__":
    main()
