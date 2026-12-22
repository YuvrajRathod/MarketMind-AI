import streamlit as st

from api_client import get, APIError

from views import (
    dashboard,
    ai_research,
    ipo_research,
    stock_research,
    financial_news,
    prospectus_rag,
    watchlist,
    alerts,
    daily_reports,
    research_history,
    settings,
)


st.set_page_config(
    page_title="MarketMind AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


PAGE_RENDERERS = {
    "Dashboard": dashboard.render,
    "AI Research": ai_research.render,
    "IPO Research": ipo_research.render,
    "Stock Research": stock_research.render,
    "Financial News": financial_news.render,
    "Prospectus RAG": prospectus_rag.render,
    "Watchlist": watchlist.render,
    "Alerts": alerts.render,
    "Daily Reports": daily_reports.render,
    "Research History": research_history.render,
    "Settings": settings.render,
}


with st.sidebar:

    st.title("📈 MarketMind AI")

    st.caption("Financial Intelligence Workspace")

    st.divider()

    page = st.radio(
        "Navigation",
        list(PAGE_RENDERERS),
        label_visibility="collapsed",
    )

    st.divider()

    try:

        health = get("/health", timeout=5)

        readiness = get("/ready", timeout=5)

        if (
            health.get("status") == "healthy"
            and readiness.get("status") == "ready"
        ):

            st.success("Backend connected")
            st.caption("PostgreSQL connected")

        else:

            st.warning("Backend readiness incomplete")

    except APIError as exc:

        st.error("Backend unavailable")
        st.caption(str(exc))

    st.caption("Made with ❤️ by Yuvraj Rathod")


PAGE_RENDERERS[page]()
