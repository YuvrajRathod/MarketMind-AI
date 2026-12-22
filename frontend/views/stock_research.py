import json

import streamlit as st

from api_client import get, APIError


def format_number(value, prefix="", suffix=""):

    if value is None:
        return "N/A"

    try:
        return f"{prefix}{float(value):,.2f}{suffix}"
    except (ValueError, TypeError):
        return "N/A"


def render():

    st.title("Stock Research")

    st.caption("Indian equity market research and fundamentals")

    with st.form("stock_research_form"):

        col1, col2 = st.columns([3, 1])

        symbol = col1.text_input(
            "Stock Symbol",
            value="TCS",
            max_chars=25,
        )

        exchange = col2.selectbox(
            "Exchange",
            ["NSE", "BSE"],
        )

        submitted = st.form_submit_button(
            "Fetch Stock Research",
            type="primary",
        )

    if submitted:

        st.session_state.pop("stock_research_result", None)

        symbol = symbol.strip().upper()

        if not symbol:

            st.warning("Enter a valid stock symbol.")

        else:

            if not symbol.endswith((".NS", ".BO")):

                symbol += ".NS" if exchange == "NSE" else ".BO"

            try:

                with st.spinner("Fetching stock information..."):

                    result = get(
                        f"/api/v1/stocks/{symbol}",
                        timeout=120,
                    )

                st.session_state["stock_research_result"] = result

            except APIError as exc:

                st.error(str(exc))

    result = st.session_state.get("stock_research_result")

    if not result:
        return

    data = result.get("data") or {}

    currency = data.get("currency") or ""

    prefix = "₹" if currency == "INR" else f"{currency} "

    st.subheader(
        data.get("company") or data.get("symbol", "Stock")
    )

    st.caption(
        f"Symbol: {data.get('symbol', 'N/A')} | "
        f"Sector: {data.get('sector', 'N/A')}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Current Price",
        format_number(data.get("current_price"), prefix),
    )

    col2.metric(
        "Previous Close",
        format_number(data.get("previous_close"), prefix),
    )

    col3.metric(
        "P/E Ratio",
        format_number(data.get("pe_ratio")),
    )

    col4.metric(
        "Forward P/E",
        format_number(data.get("forward_pe")),
    )

    st.divider()

    st.subheader("Financial Fundamentals")

    rows = []

    for label, key in [
        ("Market Capitalization", "market_cap"),
        ("Revenue", "revenue"),
        ("Total Debt", "total_debt"),
        ("52 Week High", "52_week_high"),
        ("52 Week Low", "52_week_low"),
    ]:

        rows.append({
            "Metric": label,
            "Value": format_number(data.get(key), prefix),
        })

    for label, key in [
        ("Profit Margin", "profit_margin"),
        ("Return on Equity", "roe"),
    ]:

        value = data.get(key)

        try:
            value = float(value) * 100
        except (TypeError, ValueError):
            value = None

        rows.append({
            "Metric": label,
            "Value": format_number(value, suffix="%"),
        })

    st.dataframe(
        rows,
        hide_index=True,
        width="stretch",
    )

    st.caption(
        f"Market timestamp: {data.get('market_timestamp') or 'Unavailable'}"
    )

    source = data.get("source")

    if source:
        st.write("Source:", source)

    with st.expander("Structured Stock Data"):

        st.json(data)

    st.download_button(
        "Download Stock Research",
        data=json.dumps(result, indent=2, default=str),
        file_name="marketmind_stock_research.json",
        mime="application/json",
    )

    st.warning(
        "Market data may be delayed or cached. "
        "Financial figures require independent verification."
    )
