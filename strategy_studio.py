import streamlit as st
import pandas as pd
import numpy as np
import paper_engine as e

def render():
    e.init()
    st.header("NVERXION Research & Strategy Studio")
    research, options, risk, recurring = st.tabs(["Forward returns & backtest","Options payoff","Portfolio risk","Recurring paper orders"])
    with research:
        f=st.file_uploader("Historical adjusted daily prices CSV (ticker,date,close,volume)",type="csv",key="studio_csv")
        horizon=st.slider("Forward trading sessions",1,45,5)
        target=st.selectbox("Target return %",[-4,5,10,20,50,100,200,300])
        threshold=st.number_input("Relative volume threshold",min_value=0.1,value=2.0)
        if f:
            try:
                d=pd.read_csv(f)
                d["date"]=pd.to_datetime(d.date)
                for k in ["close","volume"]: d[k]=pd.to_numeric(d[k],errors="raise")
                d=d.dropna(subset=["ticker","date","close","volume"])
                d=d[(d.close>0)&(d.volume>=0)].sort_values(["ticker","date"]).drop_duplicates(["ticker","date"])
                g=d.groupby("ticker")
                d["rvol"]=d.volume/g.volume.transform(lambda x:x.shift(1).rolling(20).mean()).replace(0,np.nan)
                d["ema12"]=g.close.transform(lambda x:x.ewm(span=12,adjust=False).mean())
                d["ema26"]=g.close.transform(lambda x:x.ewm(span=26,adjust=False).mean())
                d["macd"]=d.ema12-d.ema26
                d["future_date"]=g.date.shift(-horizon)
                d["forward"]=100*(g.close.shift(-horizon)/d.close-1)
                dates=sorted(d.date.unique())
                if len(dates)<30: st.warning("At least 30 dates required.");return
                cutoff=dates[int(len(dates)*.7)]
                train=d[(d.future_date<cutoff)&d.forward.notna()]
                test=d[(d.date>=cutoff)&d.forward.notna()]
                for label,frame in [("Development",train),("Held-out",test)]:
                    cohort=frame[frame.rvol>=threshold]
                    hit=lambda x: x<=target if target<0 else x>=target
                    st.write(label,{"observations":len(cohort),"hit_rate":float(hit(cohort.forward).mean()) if len(cohort) else None,"baseline":float(hit(frame.forward).mean()) if len(frame) else None})
                st.caption("Descriptive event study, not a calibrated AI model or executable portfolio backtest. Overlapping observations and close-price execution can bias results.")
                st.download_button("Export research",d.to_csv(index=False),"research.csv")
            except Exception as ex: st.error(str(ex))
    with options:
        st.caption("Expiration payoff calculator only; no options execution.")
        spot=st.number_input("Reference underlying price",min_value=.01,value=100.0)
        legs=st.data_editor(pd.DataFrame([{"type":"Call","side":"Long","strike":100.0,"premium":5.0,"contracts":1}]),num_rows="dynamic",column_config={"type":st.column_config.SelectboxColumn(options=["Call","Put"]),"side":st.column_config.SelectboxColumn(options=["Long","Short"])})
        try:
            x=np.linspace(0,spot*3,301); y=np.zeros(len(x))
            for _,l in legs.iterrows():
                if l["type"] not in ("Call","Put") or l["side"] not in ("Long","Short") or not all(np.isfinite(float(l[k])) and float(l[k])>=0 for k in ["strike","premium","contracts"]): raise ValueError("Invalid leg")
                intrinsic=np.maximum(x-l.strike,0) if l["type"]=="Call" else np.maximum(l.strike-x,0)
                y+=(intrinsic-l.premium)*100*l.contracts*(1 if l.side=="Long" else -1)
            st.line_chart(pd.DataFrame({"expiration P/L":y},index=x))
            st.caption("Assumes 100-share contracts; excludes fees, early exercise and assignment. Loss may exceed chart range.")
        except Exception as ex: st.error(str(ex))
    with risk:
        p=pd.DataFrame(e.rows("SELECT p.symbol,p.qty*q.price AS exposure FROM positions p JOIN quotes q ON p.symbol=q.symbol WHERE p.qty>0"))
        if not p.empty:
            p["weight_pct"]=100*p.exposure/p.exposure.sum()
            st.bar_chart(p.set_index("symbol").weight_pct)
            st.dataframe(p)
            st.metric("Largest invested-position concentration",f"{p.weight_pct.max():.1f}%")
        else: st.info("No paper positions.")
    with recurring:
        with e.db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS recurring(id INTEGER PRIMARY KEY,symbol TEXT,amount REAL,active INTEGER DEFAULT 1)")
        s=st.selectbox("Paper symbol",list(e.SEED))
        amount=st.number_input("Virtual dollars per run",min_value=1.0,value=100.0)
        if st.button("Save recurring rule"):
            with e.db() as c: c.execute("INSERT INTO recurring(symbol,amount) VALUES(?,?)",(s,amount))
        rules=e.rows("SELECT * FROM recurring")
        st.dataframe(pd.DataFrame(rules))
        if rules:
            i=st.selectbox("Rule to disable",[r["id"] for r in rules])
            if st.button("Disable rule"):
                with e.db() as c: c.execute("UPDATE recurring SET active=0 WHERE id=?",(i,))
                st.rerun()
        if st.button("Run active rules once (paper only)"):
            for r in rules:
                if r["active"]:
                    p=e.rows("SELECT price FROM quotes WHERE symbol=?",(r["symbol"],))[0]["price"]
                    try: e.submit(r["symbol"],"Buy",r["amount"]/(p*1.001),"Market",p,p,2)
                    except ValueError as ex: st.error(str(ex))
            st.info("Run attempted. Inspect order history for fills or rejections.")
        st.caption("Manual batch trigger; no background scheduler.")
