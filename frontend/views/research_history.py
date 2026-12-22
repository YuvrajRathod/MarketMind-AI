import json

import streamlit as st

from api_client import get, delete, APIError


def render():

    st.title("Research History")

    st.caption("Access previously saved financial research")

    col1, col2 = st.columns(2)

    research_type = col1.selectbox(
        "Research Type",
        [
            "ALL",
            "IPO",
            "STOCK",
            "NEWS",
            "PROSPECTUS",
            "GENERAL",
        ],
    )

    limit = col2.selectbox(
        "Records Per Page",
        [5, 10, 20, 50],
        index=1,
    )

    filter_signature = (research_type, limit)

    if st.session_state.get("history_filter") != filter_signature:

        st.session_state["history_filter"] = filter_signature
        st.session_state["history_offset"] = 0

    offset = st.session_state.get("history_offset", 0)

    try:

        result = get(
            "/api/v1/history",
            params={
                "research_type": research_type,
                "limit": limit,
                "offset": offset,
            },
        )

    except APIError as exc:

        st.error(str(exc))
        return

    items = result.get("items") or []

    st.caption(
        f"Page {offset // limit + 1} | "
        f"{len(items)} records returned"
    )

    if not items:

        st.info("No research records on this page.")

    for item in items:

        research_id = item["research_id"]

        with st.expander(item.get("query") or "Research"):

            st.caption(
                f"Type: {item.get('research_type')} | "
                f"Status: {item.get('status')} | "
                f"Created: {item.get('created_at')}"
            )

            response = item.get("response")

            if isinstance(response, dict):

                answer = response.get("answer")

                if answer:

                    st.markdown(str(answer))

                with st.expander("Structured Response"):

                    st.json(response)

                st.download_button(
                    "Download Research",
                    data=json.dumps(
                        response,
                        indent=2,
                        default=str,
                    ),
                    file_name=f"research_{research_id}.json",
                    mime="application/json",
                    key=f"download_{research_id}",
                )

            else:

                st.info(
                    "No saved response is available "
                    "for this research record."
                )

            confirmed = st.checkbox(
                "Confirm deletion",
                key=f"confirm_{research_id}",
            )

            if st.button(
                "Delete Research",
                key=f"delete_{research_id}",
                disabled=not confirmed,
            ):

                try:

                    delete(f"/api/v1/history/{research_id}")

                    st.rerun()

                except APIError as exc:

                    st.error(str(exc))

    left, right = st.columns(2)

    if left.button(
        "Previous Page",
        disabled=offset == 0,
    ):

        st.session_state["history_offset"] = max(
            0, offset - limit
        )

        st.rerun()

    if right.button(
        "Next Page",
        disabled=not result.get("has_more"),
    ):

        st.session_state["history_offset"] = (
            result.get("next_offset") or offset + limit
        )

        st.rerun()
