import streamlit as st
import pandas as pd
import paper_engine as e

def render():
    e.init()
    st.header("NVERXION Pro | Paper exchange")
    st.warning("Local single-user simulator. Shared database: do not expose publicly. Synthetic quotes, no real funds.")
    a=e.rows("SELECT * FROM account")[0]
    cols=st.columns(3)
    if cols[0].button("Advance market"): e.advance();st.rerun()
    if cols[1].button("Resume" if a["halted"] else "Emergency halt"): e.halt(not a["halted"]);st.rerun()
    cols[2].metric("Virtual cash",f"${a['cash']:,.2f}")
    quotes={r["symbol"]:r["price"] for r in e.rows("SELECT * FROM quotes")}
    t=st.tabs(["Trade","Portfolio","Orders","Watchlist & alerts","Ledger"])
    with t[0]:
        s=st.selectbox("Instrument",list(quotes))
        p=quotes[s]
        st.metric("Synthetic quote",f"${p:,.2f}")
        hist=pd.DataFrame(e.rows("SELECT id,price FROM ticks WHERE symbol=? ORDER BY id",(s,)))
        if not hist.empty: st.line_chart(hist.set_index("id"))
        with st.form("order"):
            side=st.radio("Side",["Buy","Sell"],horizontal=True)
            kind=st.selectbox("Order type",["Market","Limit","Stop","Stop limit","Trailing stop"])
            unit=st.radio("Quantity mode",["Shares","Dollars"],horizontal=True)
            amount=st.number_input("Amount",min_value=.001,value=1.0)
            lim=st.number_input("Limit price",min_value=.0001,value=float(p),format="%.4f")
            stop=st.number_input("Stop price",min_value=.0001,value=float(p),format="%.4f")
            trail=st.number_input("Trailing percent",min_value=.01,max_value=99.0,value=2.0)
            if st.form_submit_button("Submit paper order",disabled=bool(a["halted"])):
                try:
                    e.submit(s,side,amount if unit=="Shares" else amount/(p*(1.001 if side=="Buy" else .999)),kind,lim,stop,trail)
                    st.rerun()
                except ValueError as ex: st.error(str(ex))
        st.caption("Dollar amounts convert to quantity at current estimated fill; conditional orders can execute at different prices. Pending orders do not reserve funds; affordability checked at execution.")
    with t[1]:
        pos=e.rows("SELECT * FROM positions WHERE qty>0")
        for r in pos:
            r["value"]=r["qty"]*quotes[r["symbol"]];r["unrealized"]=r["qty"]*(quotes[r["symbol"]]-r["avg"])
        st.metric("Equity",f"${a['cash']+sum(r['value'] for r in pos):,.2f}")
        st.dataframe(pd.DataFrame(pos))
    with t[2]:
        orders=e.rows("SELECT * FROM orders ORDER BY id DESC")
        st.dataframe(pd.DataFrame(orders))
        pending=[r["id"] for r in orders if r["status"]=="Pending"]
        if pending:
            i=st.selectbox("Pending order",pending)
            if st.button("Cancel order"): e.cancel(i);st.rerun()
        st.download_button("Export orders",pd.DataFrame(orders).to_csv(index=False),"orders.csv")
    with t[3]:
        w=st.selectbox("Watch symbol",list(quotes))
        if st.button("Toggle watchlist"): e.watch(w);st.rerun()
        st.dataframe(pd.DataFrame(e.rows("SELECT w.symbol,q.price FROM watchlist w JOIN quotes q ON w.symbol=q.symbol")))
        threshold=st.number_input("Alert price",min_value=.0001,value=float(quotes[w]),format="%.4f")
        direction=st.radio("Trigger",["Above","Below"])
        if st.button("Create price alert"): e.alert(w,threshold,direction);st.rerun()
        st.dataframe(pd.DataFrame(e.rows("SELECT * FROM alerts ORDER BY id DESC")))
    with t[4]:
        ledger=pd.DataFrame(e.rows("SELECT * FROM ledger ORDER BY id DESC"))
        st.dataframe(ledger)
        st.download_button("Export cash ledger",ledger.to_csv(index=False),"ledger.csv")
