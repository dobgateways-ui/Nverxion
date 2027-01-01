"""Manual event research and historical seasonal/exit analysis."""
import numpy as np
import pandas as pd
import streamlit as st

def render():
    st.header("Event and exit research")
    st.caption("Research only; no live feed, notification delivery or automatic orders.")
    a,b,c=st.tabs(["Cross-sector event study","Seasonal FX","Trailing exit simulation"])
    with a:
        f=st.file_uploader("Daily CSV: date,sector,close (one sector index per date)",key="event_prices")
        event=st.date_input("Event date")
        horizon=st.slider("Post-event sessions",1,30,5)
        if f:
            try:
                d=pd.read_csv(f);d["date"]=pd.to_datetime(d.date,errors="coerce");d["close"]=pd.to_numeric(d.close,errors="coerce")
                d=d.dropna(subset=["date","sector","close"]);d=d[d.close>0].sort_values("date").drop_duplicates(["sector","date"])
                rows=[]
                for s,g in d.groupby("sector"):
                    pre=g[g.date<pd.Timestamp(event)];post=g[g.date>=pd.Timestamp(event)]
                    if len(pre) and len(post)>=horizon:
                        rows.append({"sector":s,"return_pct":100*(post.close.iloc[horizon-1]/pre.close.iloc[-1]-1)})
                st.dataframe(pd.DataFrame(rows))
                st.caption("Raw event-window returns, not causal or benchmark-adjusted effects.")
            except Exception as e: st.error(str(e))
    with b:
        f=st.file_uploader("FX CSV: date,pair,close",key="seasonal_fx")
        if f:
            try:
                d=pd.read_csv(f);d["date"]=pd.to_datetime(d.date,errors="coerce");d["close"]=pd.to_numeric(d.close,errors="coerce")
                d=d.dropna(subset=["date","pair","close"]);d=d[d.close>0].sort_values("date").drop_duplicates(["pair","date"])
                d["return_pct"]=d.groupby("pair").close.pct_change(fill_method=None)*100
                d["month"]=d.date.dt.month;d["year"]=d.date.dt.year
                monthly=d.dropna(subset=["return_pct"]).groupby(["pair","year","month"]).return_pct.agg(lambda x:100*((1+x/100).prod()-1)).reset_index()
                st.dataframe(monthly.groupby(["pair","month"]).return_pct.agg(years="size",mean="mean",positive_fraction=lambda x:(x>0).mean()))
                st.caption("Partial months may be included. Cultural events require separately sourced calendars.")
            except Exception as e: st.error(str(e))
    with c:
        f=st.file_uploader("Single asset CSV: date,close",key="exit_prices")
        trail=st.slider("Trailing drawdown (%)",1,30,5)
        costs=st.number_input("Round-trip cost (%)",0.0,10.0,.2,key="exit_cost")
        if f:
            try:
                d=pd.read_csv(f);d["date"]=pd.to_datetime(d.date,errors="coerce");d["close"]=pd.to_numeric(d.close,errors="coerce")
                d=d.dropna(subset=["date","close"]);d=d[d.close>0].sort_values("date").drop_duplicates("date")
                if len(d)<2: raise ValueError("At least two prices required")
                p=d.close.to_numpy();peak=np.maximum.accumulate(p);hits=np.flatnonzero(p/peak-1<=-trail/100)
                i=int(hits[0]) if len(hits) else len(p)-1
                st.metric("Illustrative net return (%)",f"{100*(p[i]/p[0]-1)-costs:.2f}")
                st.write("Exit observation:",str(d.date.iloc[i]),"Trailing trigger" if len(hits) else "End of sample")
                st.line_chart(d.set_index("date").close)
                st.caption("Single historical path; close-price execution assumption, no intraday fill guarantee.")
            except Exception as e: st.error(str(e))
