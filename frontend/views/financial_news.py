import json

import streamlit as st

from api_client import get, APIError


def render():

    st.title("Financial News")

    st.caption(
        "Search recent financial and market developments"
    )

    with st.form("financial_news_form"):

        query = st.text_input(
            "News Search",
            value="Indian stock market latest news",
            max_chars=300,
        )

        max_results = st.slider(
            "Maximum Articles",
            min_value=1,
            max_value=10,
            value=5,
        )

        submitted = st.form_submit_button(
            "Search Financial News",
            type="primary",
        )

    if submitted:

        st.session_state.pop("financial_news_result", None)

        if len(query.strip()) < 2:

            st.warning("Enter a valid search query.")

        else:

            try:

                with st.spinner("Searching financial news..."):

                    result = get(
                        "/api/v1/news",
                        params={
                            "query": query.strip(),
                            "max_results": max_results,
                        },
                        timeout=120,
                    )

                st.session_state["financial_news_result"] = result

            except APIError as exc:

                st.error(str(exc))

    result = st.session_state.get("financial_news_result")

    if not result:
        return

    articles = result.get("articles") or []

    col1, col2 = st.columns(2)

    col1.metric("Articles Found", len(articles))

    col2.metric(
        "Search Status",
        result.get("status", "Returned"),
    )

    st.caption(
        f"Retrieved at: {result.get('retrieved_at', 'N/A')}"
    )

    if not articles:

        st.info("No matching news articles were returned.")

    for article in articles:

        with st.container(border=True):

            st.subheader(
                article.get("title") or "Untitled article"
            )

            st.caption(
                f"{article.get('source') or 'Unknown source'} | "
                f"{article.get('published_at') or 'Date unavailable'}"
            )

            st.write(
                article.get("description")
                or "Description unavailable."
            )

            url = article.get("url") or ""

            if url.startswith(("https://", "http://")):

                st.link_button("Read Original Article", url)

    st.download_button(
        "Download News Research",
        data=json.dumps(result, indent=2, default=str),
        file_name="marketmind_financial_news.json",
        mime="application/json",
    )

    st.caption(
        "News results are retrieved from external sources. "
        "Use AI Research for sentiment and market-impact analysis."
    )
