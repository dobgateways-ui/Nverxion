import os
import requests
import streamlit as st
import pandas as pd

def render():
    st.header("Connected paper terminal")
    st.caption("Private single-operator API; synthetic prices only.")
    base=os.getenv("NVERXION_API_URL","http://127.0.0.1:8502")
    token=os.getenv("NVERXION_API_TOKEN","")
    def call(method,path,data=None):
        r=requests.request(method,base.rstrip("/")+path,json=data,headers={"Authorization":"Bearer "+token},timeout=15)
        r.raise_for_status()
        return r.json()
    def action(path,data=None):
        try:
            call("POST",path,data)
            st.rerun()
        except requests.RequestException as e: st.error("API request failed: "+str(e))
    try: d=call("GET","/snapshot")
    except requests.RequestException as e:
        st.error("Backend unavailable: "+str(e));return
    account=d["account"][0];quotes={x["symbol"]:x["price"] for x in d["quotes"]}
    st.metric("Virtual cash",f"${account['cash']:,.2f}")
    st.metric("Equity",f"${account['cash']+sum(p['qty']*quotes[p['symbol']] for p in d['positions']):,.2f}")
    a,b=st.columns(2)
    if a.button("Advance synthetic market"): action("/advance")
    if b.button("Resume" if account["halted"] else "Halt"): action("/halt",{"halted":not bool(account["halted"])})
    trade,portfolio,orders,alerts=st.tabs(["Trade","Portfolio","Orders","Alerts and watchlist"])
    with trade:
        st.dataframe(pd.DataFrame(d["quotes"]))
        with st.form("api_order"):
            s=st.selectbox("Symbol",list(quotes));side=st.selectbox("Side",["Buy","Sell"])
            qty=st.number_input("Shares",min_value=.001,value=1.0)
            kind=st.selectbox("Order type",["Market","Limit","Stop","Stop limit","Trailing stop"])
            lim=st.number_input("Limit",min_value=.01,value=100.0)
            stop=st.number_input("Stop",min_value=.01,value=100.0)
            trail=st.number_input("Trailing %",min_value=.1,max_value=99.0,value=5.0)
            if st.form_submit_button("Submit paper order"): action("/orders",dict(symbol=s,side=side,qty=qty,kind=kind,limit=lim,stop=stop,trail=trail))
    with portfolio:
        st.dataframe(pd.DataFrame(d["positions"]))
        st.dataframe(pd.DataFrame(d["ledger"]))
    with orders:
        st.dataframe(pd.DataFrame(d["orders"]))
        for o in d["orders"]:
            if o["status"]=="Pending" and st.button(f"Cancel #{o['id']}",key=f"cancel_api_{o['id']}"): action(f"/orders/{o['id']}/cancel")
    with alerts:
        st.dataframe(pd.DataFrame(d["alerts"]))
        st.dataframe(pd.DataFrame(d["watchlist"]))
        s=st.selectbox("Watch / alert symbol",list(quotes))
        if st.button("Toggle watchlist"): action(f"/watchlist/{s}/toggle")
        p=st.number_input("Alert threshold",min_value=.01,value=100.0)
        direction=st.selectbox("Direction",["Above","Below"])
        if st.button("Create alert"): action("/alerts",dict(symbol=s,threshold=p,direction=direction))
