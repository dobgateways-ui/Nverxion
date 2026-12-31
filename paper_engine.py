"""Local single-user paper exchange. Never connect to real funds."""
import sqlite3, os, math, random
from contextlib import contextmanager
DB=os.getenv("NVERXION_DB","nverxion_paper.sqlite3")
SEED={"NVDA":140,"AAPL":230,"MSFT":420,"SPY":600,"DEMO":2.5,"BTC-USD":90000,"ETH-USD":3000}
@contextmanager
def db():
    c=sqlite3.connect(DB,timeout=15)
    c.row_factory=sqlite3.Row
    try:
        with c:
            c.execute("BEGIN IMMEDIATE")
            yield c
    finally: c.close()
def init():
    with db() as c:
        for sql in [
        "CREATE TABLE IF NOT EXISTS account(id INTEGER PRIMARY KEY,cash REAL NOT NULL, halted INTEGER DEFAULT 0)",
        "CREATE TABLE IF NOT EXISTS quotes(symbol TEXT PRIMARY KEY,price REAL NOT NULL)",
        "CREATE TABLE IF NOT EXISTS ticks(id INTEGER PRIMARY KEY,symbol TEXT,price REAL,created TEXT DEFAULT CURRENT_TIMESTAMP)",
        "CREATE TABLE IF NOT EXISTS positions(symbol TEXT PRIMARY KEY,qty REAL,avg REAL)",
        "CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,symbol TEXT,side TEXT,qty REAL,kind TEXT,lim REAL,stop REAL,trail REAL,anchor REAL,triggered INTEGER DEFAULT 0,status TEXT DEFAULT 'Pending',fill REAL,realized REAL,created TEXT DEFAULT CURRENT_TIMESTAMP)",
        "CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY,amount REAL,reason TEXT,order_id INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP)",
        "CREATE TABLE IF NOT EXISTS watchlist(symbol TEXT PRIMARY KEY)",
        "CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY,symbol TEXT,threshold REAL,direction TEXT,status TEXT DEFAULT 'Active')"]:
            c.execute(sql)
        if c.execute("INSERT OR IGNORE INTO account(id,cash) VALUES(1,100000)").rowcount:
            c.execute("INSERT INTO ledger(amount,reason) VALUES(100000,'Initial virtual capital')")
        for s,p in SEED.items(): c.execute("INSERT OR IGNORE INTO quotes VALUES(?,?)",(s,p))
def rows(sql,args=()):
    with db() as c: return [dict(r) for r in c.execute(sql,args)]
def submit(s,side,qty,kind,lim,stop,trail):
    if s not in SEED or side not in ("Buy","Sell") or kind not in ("Market","Limit","Stop","Stop limit","Trailing stop"): raise ValueError("Invalid order")
    if not all(math.isfinite(v) and v>0 for v in (qty,lim,stop,trail)) or trail>=100: raise ValueError("Invalid quantity or price")
    with db() as c:
        if c.execute("SELECT halted FROM account").fetchone()[0]: raise ValueError("Trading halted")
        p=c.execute("SELECT price FROM quotes WHERE symbol=?",(s,)).fetchone()[0]
        c.execute("INSERT INTO orders(symbol,side,qty,kind,lim,stop,trail,anchor) VALUES(?,?,?,?,?,?,?,?)",(s,side,qty,kind,lim,stop,trail,p))
        match(c)
def match(c):
    if c.execute("SELECT halted FROM account").fetchone()[0]: return
    for o in c.execute("SELECT * FROM orders WHERE status='Pending' ORDER BY id").fetchall():
        s=o["symbol"]; buy=o["side"]=="Buy"; q=o["qty"]; k=o["kind"]
        p=c.execute("SELECT price FROM quotes WHERE symbol=?",(s,)).fetchone()[0]
        f=p*(1.001 if buy else .999)
        limit=f<=o["lim"] if buy else f>=o["lim"]
        stop=p>=o["stop"] if buy else p<=o["stop"]
        anchor=min(p,o["anchor"]) if buy else max(p,o["anchor"])
        c.execute("UPDATE orders SET anchor=? WHERE id=?",(anchor,o["id"]))
        trailing=p>=anchor*(1+o["trail"]/100) if buy else p<=anchor*(1-o["trail"]/100)
        triggered=o["triggered"] or (stop if k in ("Stop","Stop limit") else trailing if k=="Trailing stop" else False)
        if triggered: c.execute("UPDATE orders SET triggered=1 WHERE id=?",(o["id"],))
        if not (k=="Market" or k=="Limit" and limit or k=="Stop limit" and triggered and limit or k in ("Stop","Trailing stop") and triggered): continue
        cash=c.execute("SELECT cash FROM account").fetchone()[0]
        pos=c.execute("SELECT qty,avg FROM positions WHERE symbol=?",(s,)).fetchone()
        n,avg=tuple(pos) if pos else (0,0)
        if (buy and q*f>cash) or (not buy and q>n):
            c.execute("UPDATE orders SET status='Rejected' WHERE id=?",(o["id"],));continue
        delta=-q*f if buy else q*f
        new=n+q if buy else n-q
        cost=(n*avg+q*f)/new if buy else avg if new else 0
        c.execute("INSERT OR REPLACE INTO positions VALUES(?,?,?)",(s,new,cost))
        c.execute("UPDATE account SET cash=cash+?",(delta,))
        c.execute("UPDATE orders SET status='Filled',fill=?,realized=? WHERE id=?",(f,0 if buy else q*(f-avg),o["id"]))
        c.execute("INSERT INTO ledger(amount,reason,order_id) VALUES(?,?,?)",(delta,o["side"],o["id"]))
def advance():
    with db() as c:
        for r in c.execute("SELECT * FROM quotes").fetchall():
            p=max(.01,r["price"]*(1+random.uniform(-.025,.025)))
            c.execute("UPDATE quotes SET price=? WHERE symbol=?",(p,r["symbol"]))
            c.execute("INSERT INTO ticks(symbol,price) VALUES(?,?)",(r["symbol"],p))
            c.execute("UPDATE alerts SET status='Triggered' WHERE symbol=? AND status='Active' AND ((direction='Above' AND threshold<=?) OR (direction='Below' AND threshold>=?))",(r["symbol"],p,p))
        match(c)
def cancel(i):
    with db() as c: c.execute("UPDATE orders SET status='Cancelled' WHERE id=? AND status='Pending'",(i,))
def halt(value):
    with db() as c: c.execute("UPDATE account SET halted=?",(int(value),))
def watch(s):
    with db() as c:
        if not c.execute("DELETE FROM watchlist WHERE symbol=?",(s,)).rowcount: c.execute("INSERT INTO watchlist VALUES(?)",(s,))
def alert(s,p,d):
    with db() as c: c.execute("INSERT INTO alerts(symbol,threshold,direction) VALUES(?,?,?)",(s,p,d))
