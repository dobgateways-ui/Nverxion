import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="NVERXION", layout="wide")
from pathlib import Path

artwork = Path(__file__).parent / "assets" / "nverxion.png"
if artwork.is_file():
    st.image(str(artwork), use_container_width=True)
else:
    st.caption("NVERXION artwork: install assets/nverxion.png to display the official banner.")

st.title("NVERXION")
st.caption("Stock market intelligence | Historical research prototype | Not live trading")

from legal import render as render_legal
render_legal()

workspace = st.sidebar.radio("Workspace", ["Research", "Paper trading", "Strategy studio", "Quantitative AI", "Global intelligence", "Event and exit research", "Connected terminal"])
if workspace == "Connected terminal":
    from api_terminal import render
    render()
    st.stop()
if workspace == "Event and exit research":
    from event_research import render
    render()
    st.stop()
if workspace == "Global intelligence":
    from global_intelligence import render
    render()
    st.stop()
if workspace == "Quantitative AI":
    from quant_ai import render
    render()
    st.stop()
if workspace == "Strategy studio":
    from strategy_studio import render
    render()
    st.stop()
if workspace == "Paper trading":
    from paper_lab import render
    render()
    st.stop()

required = {"ticker", "date", "open", "high", "low", "close", "volume"}
uploaded = st.file_uploader("Upload OHLCV CSV", type="csv")
target = st.sidebar.select_slider("Target next-day gain (%)", options=[5, 10, 20, 50, 100, 200, 300], value=5)
min_rvol = st.sidebar.slider("Minimum relative volume", 0.0, 10.0, 2.0, 0.5)

if uploaded is None:
    st.info("Upload historical daily data to begin. Required columns: ticker,date,open,high,low,close,volume.")
    st.stop()

try:
    d = pd.read_csv(uploaded)
    d.columns = d.columns.str.strip().str.lower()
    if not required.issubset(d.columns):
        st.error("Missing columns: " + ", ".join(sorted(required - set(d.columns))))
        st.stop()
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    for c in ["open", "high", "low", "close", "volume", "market_cap"]:
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=list(required))
    d = d[(d[["open", "high", "low", "close"]] > 0).all(axis=1) & (d.volume >= 0)]
    d = d.sort_values(["ticker", "date"]).drop_duplicates(["ticker", "date"], keep="last")
    g = d.groupby("ticker", sort=False)
    d["previous_close"] = g.close.shift(1)
    d["daily_gain_pct"] = (d.close / d.previous_close - 1) * 100
    d["intraday_high_pct"] = (d.high / d.previous_close - 1) * 100
    d["previous_avg_volume"] = g.volume.transform(lambda s: s.shift(1).rolling(20, min_periods=10).mean())
    d["relative_volume"] = d.volume / d.previous_avg_volume.replace(0, np.nan)
    d["sma20"] = g.close.transform(lambda s: s.rolling(20).mean())
    d["sma50"] = g.close.transform(lambda s: s.rolling(50).mean())
    d["sma200"] = g.close.transform(lambda s: s.rolling(200).mean())
    d["golden_cross"] = (d.groupby("ticker").sma50.shift(1) <= d.groupby("ticker").sma200.shift(1)) & (d.sma50 > d.sma200)
    delta = g.close.diff()
    up = delta.clip(lower=0).groupby(d.ticker).transform(lambda s: s.rolling(14).mean())
    down = (-delta.clip(upper=0)).groupby(d.ticker).transform(lambda s: s.rolling(14).mean())
    d["rsi14"] = 100 - 100 / (1 + up / down.replace(0, np.nan))
    d["next_day_return"] = d.groupby("ticker").daily_gain_pct.shift(-1)
    d["next_day_hit"] = d.next_day_return >= target
    d["price_band"] = pd.cut(d.close, [0, 5, 20, 100, np.inf], labels=["Under $5", "$5–20", "$20–100", "Over $100"])
    if "market_cap" in d:
        d["cap_band"] = pd.cut(d.market_cap, [0, 3e8, 2e9, 1e10, 2e11, np.inf], labels=["Micro", "Small", "Mid", "Large", "Mega"])
except Exception as exc:
    st.error(f"Could not process dataset: {exc}")
    st.stop()

tabs = st.tabs(["Scanner", "Gain cohorts", "Volume", "Technical", "Catalysts", "Correlations", "Pattern study", "Research notes"])
with tabs[0]:
    latest = d.groupby("ticker", sort=False).tail(1)
    selected = latest[latest.relative_volume >= min_rvol]
    st.metric("Stocks meeting relative-volume filter", len(selected))
    st.dataframe(selected[["ticker", "date", "close", "daily_gain_pct", "relative_volume", "rsi14", "golden_cross"]], use_container_width=True)
with tabs[1]:
    historical = d.dropna(subset=["next_day_return"])
    st.write("Next-day close-to-close gains by price band")
    st.dataframe(historical.groupby("price_band", observed=True).agg(sessions=("next_day_hit", "size"), hit_rate=("next_day_hit", "mean"), mean_next_return=("next_day_return", "mean")))
    if "cap_band" in d:
        st.write("By market capitalization")
        st.dataframe(historical.groupby("cap_band", observed=True).agg(sessions=("next_day_hit", "size"), hit_rate=("next_day_hit", "mean")))
with tabs[2]:
    st.write("Relative volume compares a day's volume to the preceding 20 sessions, excluding the current session.")
    for multiple in [1, 2, 3, 5, 10]:
        cohort = d[(d.relative_volume >= multiple) & d.next_day_return.notna()]
        st.write(f"{multiple}x: {len(cohort)} observations; {cohort.next_day_hit.mean():.1%} next-day hit rate" if len(cohort) else f"{multiple}x: no observations")
with tabs[3]:
    ticker = st.selectbox("Ticker", sorted(d.ticker.unique()))
    t = d[d.ticker == ticker].set_index("date")
    st.line_chart(t[["close", "sma20", "sma50", "sma200"]])
    st.dataframe(t[["close", "rsi14", "golden_cross"]].tail(20))
with tabs[4]:
    st.write("Optional catalyst fields are descriptive; no live news, earnings, or options feed is connected.")
    for field in ["earnings_event", "news_catalyst", "options_volume", "short_interest_pct"]:
        if field in d:
            st.write(field)
            st.dataframe(d[["ticker", "date", field, "next_day_return"]].dropna(subset=[field]).tail(50))
with tabs[5]:
    cols = [c for c in ["relative_volume", "rsi14", "daily_gain_pct", "intraday_high_pct", "next_day_return"] if c in d]
    st.dataframe(d[cols].corr(numeric_only=True))
    st.caption("Correlations are descriptive, not evidence of causation.")
with tabs[6]:
    study = d[(d.relative_volume >= min_rvol) & d.next_day_return.notna()]
    st.metric("Historical observations", len(study))
    st.metric("Historical next-day hit rate", f"{study.next_day_hit.mean():.1%}" if len(study) else "N/A")
    st.download_button("Export filtered observations", study.to_csv(index=False), file_name="nverxion_pattern_study.csv", mime="text/csv")
with tabs[7]:
    st.markdown("""### Handwritten research agenda
- Compare 5%, 10%, 20%, 50%, 100%, 200%, and 300% single-day gain events.
- Investigate unusual volume, market cap, price bands, volatility and momentum.
- Study moving averages, golden crosses, RSI and historical relationships.
- Evaluate earnings, news, options activity and short interest when point-in-time data exists.
- Validate any predictive model with walk-forward testing, transaction costs and delisted stocks.

**Not implemented:** real-time market data, calibrated AI forecasts, automated alerts and brokerage orders.
""")
