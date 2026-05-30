"""Generate a self-contained HTML report for the GOOGL Kronos analysis."""
import base64
import os

HERE = os.path.dirname(__file__)
png_path = os.path.join(HERE, "GOOGL_kronos_forecast.png")
with open(png_path, "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode()

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GOOGL — Kronos Technical Report</title>
<style>
  :root {{
    --bg:#0d1117; --card:#161b22; --border:#30363d; --txt:#e6edf3;
    --muted:#8b949e; --bull:#3fb950; --bear:#f85149; --neutral:#d29922;
    --accent:#58a6ff;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--txt);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    line-height:1.5; }}
  .wrap {{ max-width:1000px; margin:0 auto; padding:32px 20px 60px; }}
  header {{ display:flex; align-items:baseline; justify-content:space-between;
    flex-wrap:wrap; gap:12px; border-bottom:1px solid var(--border); padding-bottom:16px; }}
  h1 {{ font-size:28px; margin:0; }}
  h1 .tick {{ color:var(--accent); }}
  .price {{ font-size:34px; font-weight:700; }}
  .sub {{ color:var(--muted); font-size:14px; }}
  .verdict {{ display:inline-block; padding:4px 12px; border-radius:20px;
    font-weight:700; font-size:13px; letter-spacing:.5px; }}
  .v-bull {{ background:rgba(63,185,80,.15); color:var(--bull); border:1px solid var(--bull); }}
  section {{ margin-top:28px; }}
  h2 {{ font-size:15px; text-transform:uppercase; letter-spacing:1px;
    color:var(--muted); border-bottom:1px solid var(--border); padding-bottom:6px; }}
  .grid {{ display:grid; gap:14px; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px;
    padding:14px 16px; }}
  .card .label {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.5px; }}
  .card .val {{ font-size:20px; font-weight:600; margin-top:4px; }}
  .bull {{ color:var(--bull); }} .bear {{ color:var(--bear); }} .neutral {{ color:var(--neutral); }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; }}
  th,td {{ text-align:left; padding:9px 12px; border-bottom:1px solid var(--border); font-size:14px; }}
  th {{ color:var(--muted); font-weight:600; }}
  td.r, th.r {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .targets {{ display:grid; gap:14px; grid-template-columns:repeat(3,1fr); }}
  .tgt {{ border-radius:10px; padding:18px; text-align:center; border:1px solid var(--border); }}
  .tgt.base {{ background:rgba(88,166,255,.10); border-color:var(--accent); }}
  .tgt .t-label {{ font-size:12px; text-transform:uppercase; color:var(--muted); letter-spacing:.5px; }}
  .tgt .t-price {{ font-size:30px; font-weight:700; margin:6px 0 2px; }}
  .tgt .t-move {{ font-size:15px; font-weight:600; }}
  img {{ width:100%; border:1px solid var(--border); border-radius:10px; margin-top:8px; }}
  .pill {{ display:inline-block; padding:2px 9px; border-radius:6px; font-size:13px; font-weight:600; }}
  .p-bull {{ background:rgba(63,185,80,.15); color:var(--bull); }}
  .p-bear {{ background:rgba(248,81,73,.15); color:var(--bear); }}
  .p-neu {{ background:rgba(210,153,34,.15); color:var(--neutral); }}
  .disclaimer {{ margin-top:30px; padding:16px; background:rgba(210,153,34,.08);
    border:1px solid var(--neutral); border-radius:10px; font-size:13px; color:#d8c08a; }}
  .lead {{ font-size:15px; color:var(--txt); }}
  footer {{ margin-top:40px; color:var(--muted); font-size:12px; text-align:center; }}
</style>
</head>
<body>
<div class="wrap">

  <header>
    <div>
      <h1>Alphabet <span class="tick">GOOGL</span></h1>
      <div class="sub">Kronos foundation-model analysis · close 2026-05-29 · daily, 400-day lookback</div>
    </div>
    <div style="text-align:right">
      <div class="price">$380.34</div>
      <div class="verdict v-bull">TA: BULLISH · KRONOS: PULLBACK</div>
    </div>
  </header>

  <section>
    <p class="lead">Long-term trend is firmly up (price above the 50- &amp; 200-day averages, golden-cross intact),
    but the stock is <strong>extended near 52-week highs after a +122% year</strong> with momentum rolling over.
    Classical TA reads <span class="pill p-bull">net bullish</span>; the Kronos pattern model projects
    <span class="pill p-bear">mean-reversion</span> over the next ~6 weeks. Both agree the name is stretched.</p>
  </section>

  <section>
    <h2>Forecast Chart</h2>
    <img src="data:image/png;base64,{img_b64}" alt="GOOGL Kronos forecast chart">
  </section>

  <section>
    <h2>🎯 Kronos Price Target — 30 trading days</h2>
    <div class="targets">
      <div class="tgt"><div class="t-label">Bear · 15th pct</div>
        <div class="t-price">$267</div><div class="t-move bear">−29.6%</div></div>
      <div class="tgt base"><div class="t-label">Base · median</div>
        <div class="t-price">$282</div><div class="t-move bear">−25.9%</div></div>
      <div class="tgt"><div class="t-label">Bull · 85th pct</div>
        <div class="t-price">$295</div><div class="t-move bear">−22.3%</div></div>
    </div>
    <p class="sub">Median of 8 sampled trajectories × 3 averaged paths each. Reproduced across runs ($277–$289).</p>
  </section>

  <section>
    <h2>Trend</h2>
    <div class="grid">
      <div class="card"><div class="label">SMA 20</div><div class="val">$391.15 <span class="bear">▼</span></div></div>
      <div class="card"><div class="label">SMA 50</div><div class="val">$347.57 <span class="bull">▲</span></div></div>
      <div class="card"><div class="label">SMA 200</div><div class="val">$299.70 <span class="bull">▲</span></div></div>
      <div class="card"><div class="label">EMA 12 / 26</div><div class="val">$387 / $378</div></div>
    </div>
  </section>

  <section>
    <h2>Momentum</h2>
    <div class="grid">
      <div class="card"><div class="label">RSI (14)</div><div class="val neutral">52.9</div></div>
      <div class="card"><div class="label">MACD hist</div><div class="val bear">−3.90</div></div>
      <div class="card"><div class="label">Return 3mo</div><div class="val bull">+24.2%</div></div>
      <div class="card"><div class="label">Return 12mo</div><div class="val bull">+122.1%</div></div>
    </div>
  </section>

  <section>
    <h2>Volatility &amp; Levels</h2>
    <div class="grid">
      <div class="card"><div class="label">ATR (14)</div><div class="val">$9.50 <span class="sub">(2.5%)</span></div></div>
      <div class="card"><div class="label">Ann. Vol (60d)</div><div class="val">35%</div></div>
      <div class="card"><div class="label">Bollinger (20,2)</div><div class="val">$378 – $404</div></div>
      <div class="card"><div class="label">52-wk range</div><div class="val">$165 – $403</div><div class="sub">91% of range</div></div>
      <div class="card"><div class="label">Resistance</div><div class="val bear">$408</div></div>
      <div class="card"><div class="label">Support</div><div class="val bull">$348 → $319 → $306</div></div>
    </div>
  </section>

  <section>
    <h2>Signal Scorecard — 3 ▲ / 2 ▼ → Bullish</h2>
    <table>
      <tr><th>Signal</th><th class="r">Read</th></tr>
      <tr><td>Price vs SMA50</td><td class="r"><span class="pill p-bull">bullish</span></td></tr>
      <tr><td>Price vs SMA200</td><td class="r"><span class="pill p-bull">bullish</span></td></tr>
      <tr><td>SMA50 vs SMA200 (golden cross)</td><td class="r"><span class="pill p-bull">bullish</span></td></tr>
      <tr><td>MACD vs signal</td><td class="r"><span class="pill p-bear">bearish</span></td></tr>
      <tr><td>RSI(14)</td><td class="r"><span class="pill p-neu">neutral</span></td></tr>
      <tr><td>Price vs Bollinger mid</td><td class="r"><span class="pill p-bear">bearish</span></td></tr>
    </table>
  </section>

  <section>
    <h2>Read-Through</h2>
    <p class="lead">Holding <strong>$378</strong> (SMA20 / lower Bollinger) keeps the picture benign. Losing
    <strong>$348</strong> (SMA50) opens the door toward the <strong>$306–319</strong> swing zone — roughly
    Kronos's bear case. Upside is capped near <strong>$408</strong> resistance / the 52-week high.</p>
  </section>

  <div class="disclaimer">
    ⚠️ <strong>Not investment advice.</strong> Kronos forecasts purely from price/volume <em>patterns</em> — it has
    no knowledge of earnings, guidance, product/AI news, or macro. A −26% base case on a stock up 122% in a year is
    best read as <em>"statistically over-extended, expect reversion,"</em> not a literal prediction. Pair with
    fundamentals and a catalyst calendar before acting.
  </div>

  <footer>Generated with Kronos-small (NeoQuasar) · {os.path.basename(png_path)} embedded · for research/education only</footer>

</div>
</body>
</html>
"""

out = os.path.join(HERE, "GOOGL_report.html")
with open(out, "w") as f:
    f.write(html)
print("WROTE", out, len(html), "bytes")
