import streamlit as st

from api_client import get, post, delete, APIError


def render():

    st.title("My Watchlist")

    st.caption("Track your preferred stocks and IPOs")

    with st.form("watchlist_add_form"):

        col1, col2 = st.columns(2)

        asset_type = col1.selectbox(
            "Asset Type", ["STOCK", "IPO"]
        )

        symbol = col2.text_input(
            "Stock Symbol or IPO Name",
            placeholder="TCS.NS or Carlsberg India Limited",
            max_chars=200,
        )

        company_name = st.text_input(
            "Company Name (optional)",
            max_chars=255,
        )

        notes = st.text_area(
            "Notes (optional)",
            max_chars=1000,
        )

        submitted = st.form_submit_button(
            "Add to Watchlist",
            type="primary",
        )

    if submitted:

        if not symbol.strip():

            st.warning("Enter a stock symbol or IPO name.")

        else:

            try:

                result = post(
                    "/api/v1/watchlist",
                    payload={
                        "symbol": symbol.strip(),
                        "asset_type": asset_type,
                        "company_name": company_name.strip() or None,
                        "notes": notes.strip() or None,
                    },
                )

                if result.get("status") == "already_exists":
                    st.info("Asset already exists in your watchlist.")
                elif result.get("status") == "success":
                    st.success("Asset added successfully.")
                else:
                    st.warning(str(result.get("status")))

            except APIError as exc:

                st.error(str(exc))

    st.divider()

    asset_filter = st.selectbox(
        "Filter Watchlist",
        ["ALL", "STOCK", "IPO"],
    )

    try:

        result = get(
            "/api/v1/watchlist",
            params={"asset_type": asset_filter},
        )

    except APIError as exc:

        st.error(str(exc))
        return

    items = result.get("items") or []

    st.metric("Watchlist Assets", len(items))

    if not items:

        st.info("No assets in your watchlist.")
        return

    for item in items:

        with st.container(border=True):

            left, right = st.columns([4, 1])

            with left:

                st.subheader(item["symbol"])

                st.caption(item["asset_type"])

                if item.get("company_name"):
                    st.write(item["company_name"])

                if item.get("notes"):
                    st.write(item["notes"])

            with right:

                if st.button(
                    "Remove",
                    key=f"remove_{item['watchlist_id']}",
                ):

                    try:

                        delete(
                            "/api/v1/watchlist",
                            params={
                                "symbol": item["symbol"],
                                "asset_type": item["asset_type"],
                            },
                        )

                        st.rerun()

                    except APIError as exc:

                        st.error(str(exc))
