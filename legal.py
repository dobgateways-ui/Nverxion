import streamlit as st

NOTICES = {
    "Privacy Policy": """This private research prototype processes uploaded market CSV files and stores paper orders, holdings, alerts and virtual cash in a server-side SQLite database. Server and reverse-proxy logs may contain connection metadata. Do not upload personal, financial account or confidential information. Access is intended for a single authorized operator; multi-user isolation is not implemented. The server operator controls retention, backups, access and deletion. Contact the operator for privacy requests. No production privacy compliance or third-party data-sharing guarantees are asserted.""",
    "Terms & Conditions": """Use this prototype for lawful research and simulated trading only. No real-money orders, deposits, brokerage, banking or retirement services are provided. Users must have rights to uploaded data. Results may contain errors and the service may be interrupted. To the extent permitted by applicable law, the prototype is provided as is, without guarantees of accuracy or availability. Mandatory legal rights remain unaffected.""",
    "Financial Risk Disclosure": """Synthetic quotes, historical studies, AI estimates and hypothetical returns are not reliable predictions of future performance. Actual trading can result in substantial losses. Simulation omits some real-world costs and execution constraints. Nothing here constitutes personalized investment advice or a recommendation to trade.""",
    "Copyright & Intellectual Property": """© 2027 NVERXION. All rights reserved, subject to confirmation of the legal rights holder. Third-party software and market data remain subject to their respective licenses. No rights in third-party materials are claimed."""
}

def render():
    st.sidebar.markdown("---")
    st.sidebar.caption("© 2027 NVERXION. All rights reserved.")
    with st.sidebar.expander("Privacy, terms and legal notices"):
        for title, body in NOTICES.items():
            st.markdown("**" + title + "**")
            st.write(body)
    if st.sidebar.checkbox("Show full legal notices", key="show_legal"):
        st.header("Privacy, Legal & Compliance")
        for title, body in NOTICES.items():
            st.subheader(title)
            st.write(body)
        st.stop()
