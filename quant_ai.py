"""Research-only probabilistic model with chronological holdout."""
import numpy as np
import pandas as pd
import streamlit as st

def features(d):
    d=d.copy().sort_values(["ticker","date"]).drop_duplicates(["ticker","date"])
    g=d.groupby("ticker")
    d["ret"]=g.close.pct_change()
    d["volatility"]=d.groupby("ticker").ret.transform(lambda x:x.rolling(20).std())
    d["rvol"]=d.volume/g.volume.transform(lambda x:x.shift().rolling(20).mean()).replace(0,np.nan)
    for n in (10,20,50,200):
        d[f"sma{n}"]=g.close.transform(lambda x:x.rolling(n).mean())
    d["trend"]=d.close/d.sma20-1
    d["macd"]=g.close.transform(lambda x:x.ewm(span=12,adjust=False).mean()-x.ewm(span=26,adjust=False).mean())
    d["macd_pct"]=d.macd/d.close
    d["upper"]=d.sma20+2*g.close.transform(lambda x:x.rolling(20).std())
    d["lower"]=d.sma20-2*g.close.transform(lambda x:x.rolling(20).std())
    return d

def render():
    st.header("NVERXION Quantitative AI Lab")
    st.caption("Experimental historical model. No live signals or guaranteed returns.")
    f=st.file_uploader("Adjusted daily CSV: ticker,date,close,volume",type="csv",key="quant_ai")
    h=st.slider("Forecast sessions",1,45,1)
    target=st.selectbox("Target return (%)",[-4,5,10,20,50,100,200,300])
    if not f:return
    try:
        d=pd.read_csv(f)
        d.date=pd.to_datetime(d.date)
        for c in ["close","volume"]:d[c]=pd.to_numeric(d[c],errors="raise")
        d=d.dropna(subset=["ticker","date","close","volume"])
        d=d[(d.close>0)&(d.volume>=0)]
        d=features(d)
        cols=["ret","volatility","rvol","trend","macd_pct"]
        g=d.groupby("ticker")
        d["end"]=g.date.shift(-h)
        d["forward"]=g.close.shift(-h)/d.close-1
        d["hit"]=(d.forward<=target/100 if target<0 else d.forward>=target/100).astype(int)
        clean=d.replace([np.inf,-np.inf],np.nan).dropna(subset=cols)
        dates=sorted(clean.date.unique())
        if len(dates)<60:raise ValueError("Need at least 60 usable trading dates")
        cutoff=dates[int(len(dates)*.7)]
        train=clean[clean.end<cutoff];test=clean[(clean.date>=cutoff)&clean.forward.notna()]
        if len(train)<100 or len(test)<30 or train.hit.nunique()<2:raise ValueError("Insufficient labeled examples or target events")
        mu=train[cols].mean();sd=train[cols].std().replace(0,1)
        def matrix(frame):return np.column_stack([np.ones(len(frame)),((frame[cols]-mu)/sd).clip(-10,10).to_numpy()])
        x=matrix(train);y=train.hit.to_numpy();w=np.zeros(x.shape[1])
        sigmoid=lambda z:1/(1+np.exp(-np.clip(z,-35,35)))
        for _ in range(500):w-=.05*(x.T@(sigmoid(x@w)-y)/len(y)+.001*np.r_[0,w[1:]])
        p=sigmoid(matrix(test)@w);base=train.hit.mean()
        st.write({"training_rows":len(train),"holdout_rows":len(test),"holdout_events":int(test.hit.sum()),"brier":float(np.mean((p-test.hit)**2)),"baseline_brier":float(np.mean((base-test.hit)**2))})
        latest=clean.groupby("ticker").tail(1).copy()
        latest["model_probability"]=sigmoid(matrix(latest)@w)
        st.dataframe(latest[["ticker","date","model_probability"]].sort_values("model_probability",ascending=False))
        st.bar_chart(pd.Series(w[1:],index=cols,name="standardized coefficient"))
        ticker=st.selectbox("Chart symbol",sorted(d.ticker.unique()))
        st.line_chart(d[d.ticker==ticker].set_index("date")[["close","sma20","sma50","upper","lower"]])
        st.caption("Uncalibrated logistic model; overlapping observations, corporate actions and survivorship can distort results. Features use completed sessions.")
    except Exception as ex:st.error(str(ex))
