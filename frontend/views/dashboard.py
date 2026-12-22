import streamlit as st

from api_client import get, APIError


def render():

    st.title("MarketMind AI")

    st.caption(
        "Multi-Agent Financial Intelligence "
        "& IPO Research Platform"
    )

    try:

        profile = get("/api/v1/profile", timeout=10)

        context = get("/api/v1/context", timeout=10)

        alerts = get(
            "/api/v1/alerts",
            params={"active_only": True},
            timeout=10,
        )

    except APIError as exc:

        st.error(str(exc))
        return

    st.subheader(
        f"Welcome, {profile['username'].title()}"
    )

    watchlist = context.get("watchlist", {})

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("REST APIs", 24)
    col2.metric("Research Agents", 3)
    col3.metric("Watchlist Assets", watchlist.get("total", 0))
    col4.metric("Active Alerts", alerts.get("total", 0))

    st.divider()

    st.subheader("Research Workspace")

    left, right = st.columns(2)

    with left:

        st.markdown("### Financial Intelligence")

        st.markdown("""
- Multi-agent financial research
- Mainboard and SME IPO analysis
- GMP and subscription tracking
- Stock fundamentals
- Financial news research
- Rule-based risk screening
""")

    with right:

        st.markdown("### AI & Personalization")

        st.markdown("""
- Prospectus document ingestion
- Hybrid vector and BM25 retrieval
- Cross-encoder reranking
- Citation and claim verification
- Persistent user memory
- Automated alerts and reports
""")

    st.divider()

    st.subheader("Your Watchlist")

    stocks = watchlist.get("stocks", [])
    ipos = watchlist.get("ipos", [])

    left, right = st.columns(2)

    with left:

        st.markdown("**Stocks**")

        if stocks:

            for symbol in stocks:
                st.write(symbol)

        else:
            st.info("No stocks in your watchlist.")

    with right:

        st.markdown("**IPOs**")

        if ipos:

            for symbol in ipos:
                st.write(symbol)

        else:
            st.info("No IPOs in your watchlist.")

    st.subheader("Recent Research")

    history = context.get("recent_research", [])

    if history:

        st.dataframe(
            history,
            hide_index=True,
            width="stretch",
        )

    else:

        st.info("No research history available.")

    st.caption(
        "Financial data may be delayed or incomplete. "
        "GMP is unofficial. Research is not investment advice."
    )
