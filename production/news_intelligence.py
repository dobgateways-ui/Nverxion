"""On-demand news ingestion and transparent heuristic exposure mapping."""
import os
import httpx

RULES = {
    "energy": (("oil", "opec", "crude", "refinery"), ("XLE", "USO", "XAL", "USD-CAD")),
    "rates": (("interest rate", "central bank", "federal reserve", "inflation"), ("TLT", "XLF", "QQQ", "EUR-USD", "USD-JPY")),
    "trade": (("tariff", "sanction", "export restriction"), ("SPY", "EEM", "USD-CNY")),
    "geopolitics": (("conflict", "ceasefire", "military", "geopolitical"), ("GLD", "XLE", "SPY")),
    "seasonal": (("holiday", "tourism", "festival"), ("XLY", "XRT", "XAL")),
}

def map_event(headline, summary=""):
    text=(headline+" "+summary).casefold()
    matches=[(category,assets) for category,(words,assets) in RULES.items() if any(w in text for w in words)]
    return {"categories":[x[0] for x in matches],"assets":sorted({a for _,assets in matches for a in assets}),"method":"keyword exposure mapping; no direction or probability inferred"}

def fetch_news():
    key=os.getenv("FINNHUB_API_KEY")
    if not key: raise RuntimeError("FINNHUB_API_KEY not configured")
    with httpx.Client(timeout=20) as client:
        r=client.get("https://finnhub.io/api/v1/news",params={"category":"general"},headers={"X-Finnhub-Token":key})
        r.raise_for_status()
        data=r.json()
    if not isinstance(data,list): raise ValueError("Unexpected news response")
    seen=set(); result=[]
    for item in data:
        ident=str(item.get("id") or item.get("url") or item.get("headline"))
        if ident in seen: continue
        seen.add(ident)
        headline=str(item.get("headline") or "")
        summary=str(item.get("summary") or "")
        result.append({"id":ident,"headline":headline,"source":item.get("source"),"timestamp":item.get("datetime"),"url":item.get("url"),**map_event(headline,summary)})
    return result
