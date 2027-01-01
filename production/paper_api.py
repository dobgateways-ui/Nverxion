"""Private single-operator paper API. Bind to loopback only."""
import os
import sys
import secrets
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, Header
from pydantic import BaseModel, Field
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paper_engine as engine

def authorize(authorization: str = Header(default="")):
    token=os.getenv("NVERXION_API_TOKEN","")
    if not token or not secrets.compare_digest(authorization,"Bearer "+token):
        raise HTTPException(401,"Unauthorized")

app=FastAPI(title="NVERXION Paper API",docs_url=None,redoc_url=None,openapi_url=None,dependencies=[Depends(authorize)])
class Order(BaseModel):
    symbol: str
    side: Literal["Buy","Sell"]
    qty: float=Field(gt=0,le=1000000,allow_inf_nan=False)
    kind: Literal["Market","Limit","Stop","Stop limit","Trailing stop"]="Market"
    limit: float=Field(default=1,gt=0,allow_inf_nan=False)
    stop: float=Field(default=1,gt=0,allow_inf_nan=False)
    trail: float=Field(default=5,gt=0,lt=100,allow_inf_nan=False)
class Alert(BaseModel):
    symbol: str
    threshold: float=Field(gt=0,allow_inf_nan=False)
    direction: Literal["Above","Below"]
class Halt(BaseModel):
    halted: bool

@app.get("/snapshot")
def snapshot():
    engine.init()
    with engine.db() as c:
        return {name:[dict(row) for row in c.execute(sql)] for name,sql in {
            "account":"SELECT * FROM account","quotes":"SELECT * FROM quotes",
            "positions":"SELECT * FROM positions","orders":"SELECT * FROM orders ORDER BY id DESC",
            "alerts":"SELECT * FROM alerts","ledger":"SELECT * FROM ledger ORDER BY id DESC LIMIT 500",
            "watchlist":"SELECT * FROM watchlist"}.items()}

@app.post("/orders")
def submit(o: Order):
    engine.init()
    try: engine.submit(o.symbol,o.side,o.qty,o.kind,o.limit,o.stop,o.trail)
    except ValueError as e: raise HTTPException(400,str(e))
    return snapshot()

@app.post("/orders/{order_id}/cancel")
def cancel(order_id:int):
    engine.init();engine.cancel(order_id);return snapshot()

@app.post("/advance")
def advance():
    engine.init();engine.advance();return snapshot()

@app.post("/halt")
def halt(h:Halt):
    engine.init();engine.halt(h.halted);return snapshot()

@app.post("/alerts")
def alert(a:Alert):
    engine.init()
    if a.symbol not in engine.SEED: raise HTTPException(400,"Unknown symbol")
    engine.alert(a.symbol,a.threshold,a.direction);return snapshot()

@app.post("/watchlist/{symbol}/toggle")
def watch(symbol:str):
    engine.init()
    if symbol not in engine.SEED: raise HTTPException(400,"Unknown symbol")
    engine.watch(symbol);return snapshot()
