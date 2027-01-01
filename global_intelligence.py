import streamlit as st
import pandas as pd
import numpy as np

def render():
    st.header("Global Strategy & Forex Intelligence")
    st.caption("Historical research only. No live news feed or real-money execution.")
    tabs=st.tabs(["Strategy ranking","Forex correlation","Global events","Net profit","Opportunity research"])
    with tabs[0]:
        f=st.file_uploader("Strategy results CSV: date,sector,strategy,return_pct",key="strategy_results")
        cost=st.number_input("Round-trip costs (%)",0.0,10.0,0.2,key="strategy_cost")
        threshold=st.slider("Minimum win rate (%)",0,100,60)
        if f:
            try:
                d=pd.read_csv(f)
                d["date"]=pd.to_datetime(d.date,errors="coerce")
                d["net"]=pd.to_numeric(d.return_pct,errors="coerce")-cost
                d=d.dropna(subset=["date","sector","strategy","net"])
                dates=sorted(d.date.unique())
                if len(dates)<10: raise ValueError("At least ten distinct dates required")
                cutoff=dates[int(len(dates)*.7)]
                train=d[d.date<cutoff]; test=d[d.date>=cutoff]
                def stats(x):
                    return x.groupby(["sector","strategy"]).net.agg(samples="size",win_rate=lambda s:(s>0).mean(),mean_net="mean")
                a=stats(train); b=stats(test)
                eligible=a[(a.samples>=30)&(a.win_rate>=threshold/100)&(a.mean_net>0)]
                best=eligible.sort_values("mean_net",ascending=False).reset_index().drop_duplicates("sector").set_index(["sector","strategy"])
                st.dataframe(best.join(b,lsuffix="_train",rsuffix="_holdout"))
                st.caption("Selected on training data only; holdout results are descriptive. Overlapping trades and strategy selection bias may distort results.")
            except Exception as e: st.error(str(e))
    with tabs[1]:
        f=st.file_uploader("FX CSV: date and one positive price column per currency pair (consistent quote convention)",key="fx_data")
        threshold=st.slider("Minimum absolute correlation",0.0,1.0,.65,.01)
        window=st.slider("Rolling sessions",20,120,60)
        if f:
            try:
                d=pd.read_csv(f); d["date"]=pd.to_datetime(d.date,errors="coerce")
                p=d.dropna(subset=["date"]).sort_values("date").drop_duplicates("date").set_index("date").apply(pd.to_numeric,errors="coerce")
                ret=p.where(p>0).pct_change(fill_method=None)
                st.dataframe(ret.corr(min_periods=window))
                rows=[]
                for i,a in enumerate(ret.columns):
                    for b in ret.columns[i+1:]:
                        x=ret[[a,b]].dropna()
                        if len(x)<window: continue
                        roll=x[a].rolling(window).corr(x[b]).dropna()
                        corr=x[a].corr(x[b])
                        if abs(corr)>=threshold:
                            rows.append(dict(pair_a=a,pair_b=b,correlation=corr,samples=len(x),direction_agreement=(np.sign(x[a])==np.sign(x[b])).mean(),mean_abs_gap_pct=(x[a]-x[b]).abs().mean()*100,stable_fraction=(roll*np.sign(corr)>=threshold).mean()))
                st.dataframe(pd.DataFrame(rows))
                st.subheader("Monthly historical returns (%)")
                st.dataframe(ret.groupby(ret.index.month).mean()*100)
                st.caption("Correlation is not trade accuracy. Shared base currencies can mechanically inflate correlation.")
            except Exception as e: st.error(str(e))
    with tabs[2]:
        event=st.selectbox("Scenario",["Oil supply disruption","Interest rate increase","Trade sanctions","Holiday / seasonal demand","Other"])
        notes=st.text_area("Event details and source (manual input)")
        scenarios={"Oil supply disruption":"Energy, airlines, transport, oil-importing currencies","Interest rate increase":"Banks, bonds, growth equities, currency pairs","Trade sanctions":"Exporters, importers, commodities, affected currencies","Holiday / seasonal demand":"Retail, travel, tourism, local currencies","Other":"Identify exposed assets manually"}
        st.write("Potential exposures: "+scenarios[event])
        st.caption("Scenario checklist, not a directional forecast. Verify event timing, market expectations, liquidity and after-hours availability before any paper trade.")
    with tabs[3]:
        capital=st.number_input("Starting capital",min_value=0.0,value=10000.0)
        gross=st.number_input("Gross return per session (%)",-99.0,100.0,5.0)
        cost=st.number_input("Costs per session (%)",0.0,20.0,.2)
        tax=st.slider("Illustrative tax on positive aggregate profit (%)",0,50,20)
        days=st.slider("Sessions",1,365,20)
        rate=(gross-cost)/100
        if rate<=-1: st.error("Net loss cannot exceed 100% in this unleveraged model.")
        else:
            balance=capital*(1+rate)**days
            after=balance-max(0,balance-capital)*tax/100
            st.metric("Hypothetical after-tax balance",f"${after:,.2f}")
            st.metric("Net profit",f"${after-capital:,.2f}")
            st.write("Pre-tax doubling sessions:",int(np.ceil(np.log(2)/np.log1p(rate))) if rate>0 else "Not reached")
            st.caption("Constant-return scenario; not a forecast or actual tax calculation.")
    with tabs[4]:
        f=st.file_uploader("Historical prices CSV: ticker,date,close",key="opportunity_data")
        target=st.number_input("Target gain (%)",1.0,300.0,15.0)
        h=st.slider("Forward sessions",1,45,5)
        if f:
            try:
                d=pd.read_csv(f); d["date"]=pd.to_datetime(d.date,errors="coerce"); d["close"]=pd.to_numeric(d.close,errors="coerce")
                d=d.dropna(subset=["ticker","date","close"]); d=d[d.close>0].sort_values(["ticker","date"]).drop_duplicates(["ticker","date"])
                d["forward"]=d.groupby("ticker").close.shift(-h)/d.close-1
                d=d.dropna(subset=["forward"])
                d["hit"]=d.forward>=target/100
                st.dataframe(d.groupby("ticker").hit.agg(samples="size",historical_frequency="mean").query("samples >= 30").sort_values("historical_frequency",ascending=False))
                st.caption("Unconditional historical frequencies, not prospective alerts or calibrated predictions.")
            except Exception as e: st.error(str(e))
