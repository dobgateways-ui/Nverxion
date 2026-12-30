# NVERXION

AI-oriented stock market research platform (historical-data prototype).

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Upload CSV with `ticker,date,open,high,low,close,volume`. Optional: `market_cap,sector,earnings_event,news_catalyst,options_volume,short_interest_pct`.

Includes historical stock screening, relative-volume analysis, gain thresholds, market-cap segmentation, technical indicators, next-day event studies, and CSV export. **No live data, validated predictions, broker integration, or real-money execution.** Historical correlations are not guarantees. Use point-in-time datasets and out-of-sample tests before any trading decisions.
