import streamlit as st
import pandas as pd
import math

def render():
    st.header("NVERXION Lab — Paper trading")
    st.caption("Synthetic quotes; no broker connection or real funds. Market orders only in this release.")
    quotes={"NVDA":140.0,"AAPL":230.0,"MSFT":420.0,"SPY":600.0,"DEMO":2.5}
    if "paper_cash" not in st.session_state:
        st.session_state.paper_cash=100000.0
        st.session_state.paper_positions={}
        st.session_state.paper_history=[]
        st.session_state.paper_watch=[]
    s=st.session_state
    ticker=st.selectbox("Symbol",list(quotes),key="paper_symbol")
    price=quotes[ticker]
    side=st.radio("Side",["Buy","Sell"],horizontal=True)
    qty=st.number_input("Shares (fractional supported)",min_value=0.001,value=1.0,step=0.1)
    fill=round(price*(1.001 if side=="Buy" else .999),4)
    st.metric("Simulated quote",f"${price:,.2f}")
    st.write(f"Estimated execution: ${fill:,.4f} per share (10 bps slippage)")
    if st.button("Submit paper market order"):
        pos=s.paper_positions.get(ticker,{"qty":0.0,"avg":0.0})
        amount=qty*fill
        if not math.isfinite(qty) or qty<=0:
            st.error("Invalid quantity")
        elif side=="Buy" and amount<=s.paper_cash:
            total=pos["qty"]+qty
            s.paper_positions[ticker]={"qty":total,"avg":(pos["qty"]*pos["avg"]+amount)/total}
            s.paper_cash-=amount
            s.paper_history.append({"symbol":ticker,"side":side,"qty":qty,"fill":fill,"realized":0.0})
        elif side=="Sell" and qty<=pos["qty"]:
            s.paper_cash+=amount
            s.paper_positions[ticker]={"qty":pos["qty"]-qty,"avg":pos["avg"]}
            s.paper_history.append({"symbol":ticker,"side":side,"qty":qty,"fill":fill,"realized":qty*(fill-pos["avg"])})
        else:
            st.error("Insufficient cash or shares")
    if st.button("Toggle watchlist"):
        if ticker in s.paper_watch: s.paper_watch.remove(ticker)
        else: s.paper_watch.append(ticker)
    st.write("Watchlist:", ", ".join(s.paper_watch) or "Empty")
    rows=[{"symbol":k,"shares":v["qty"],"average_cost":v["avg"],"value":v["qty"]*quotes[k],"unrealized":v["qty"]*(quotes[k]-v["avg"])} for k,v in s.paper_positions.items() if v["qty"]>0]
    st.metric("Buying power",f"${s.paper_cash:,.2f}")
    st.metric("Equity",f"${s.paper_cash+sum(r['value'] for r in rows):,.2f}")
    st.dataframe(pd.DataFrame(rows))
    st.subheader("Order history")
    st.dataframe(pd.DataFrame(s.paper_history))
