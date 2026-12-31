"""Read-only market data adapters. No order execution."""
import os
import httpx

def _get(url, params=None, headers=None):
    with httpx.Client(timeout=20, follow_redirects=False) as client:
        response = client.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response.json()

def _key(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not configured")
    return value

def finnhub_quote(symbol):
    return _get("https://finnhub.io/api/v1/quote", {"symbol": symbol}, {"X-Finnhub-Token": _key("FINNHUB_API_KEY")})

def massive_previous_close(symbol):
    from urllib.parse import quote
    return _get("https://api.massive.com/v2/aggs/ticker/" + quote(symbol, safe="") + "/prev", headers={"Authorization": "Bearer " + _key("MASSIVE_API_KEY")})

def sec_submissions(cik):
    return _get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", headers={"User-Agent": _key("SEC_USER_AGENT")})

def kraken_ticker(pair):
    return _get("https://api.kraken.com/0/public/Ticker", {"pair": pair})

def coinbase_spot(pair):
    from urllib.parse import quote
    return _get("https://api.coinbase.com/v2/prices/" + quote(pair, safe="") + "/spot")

def alpaca_paper_account():
    return _get("https://paper-api.alpaca.markets/v2/account", headers={"APCA-API-KEY-ID": _key("ALPACA_KEY"), "APCA-API-SECRET-KEY": _key("ALPACA_SECRET")})

def nasdaq_dataset(code):
    import nasdaqdatalink
    return nasdaqdatalink.get(code, api_key=_key("NASDAQ_DATA_LINK_API_KEY"))
