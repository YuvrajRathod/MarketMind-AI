import json

import streamlit as st

from api_client import post, APIError


def render():

    st.title("Daily Financial Reports")

    st.caption(
        "Generate personalized IPO research reports"
    )

    col1, col2 = st.columns(2)

    col1.metric("Scheduled Report", "09:00 AM IST")
    col2.metric("Alert Check Interval", "15 minutes")

    st.info(
        "Automatic scheduling requires a separate "
        "MarketMind scheduler process."
    )

    st.markdown("""
Reports include:

- Open, upcoming and recently closed IPOs
- Mainboard and SME analysis
- GMP and subscription information
- Fundamental and risk assessments
- IPOs closing today or tomorrow
- Saved watchlist and user preferences
- Financial data validation and limitations
""")

    if st.button(
        "Generate Daily Report",
        type="primary",
    ):

        st.session_state.pop("daily_report_result", None)

        try:

            with st.spinner("Generating financial report..."):

                result = post(
                    "/api/v1/reports/daily",
                    timeout=600,
                )

            st.session_state["daily_report_result"] = result

        except APIError as exc:

            st.error(str(exc))

    result = st.session_state.get("daily_report_result")

    if result:

        status = result.get("status", "unknown")

        if status == "success":

            st.success("Daily report generated successfully.")

        else:

            st.warning(f"Report status: {status}")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "IPO Records",
            result.get("ipo_records", 0),
        )

        col2.metric(
            "Closing Soon",
            result.get("closing_soon_count", 0),
        )

        col3.metric(
            "Invalid Records",
            result.get("invalid_records", 0),
        )

        st.caption(
            f"Generated at: {result.get('generated_at', 'N/A')}"
        )

        st.subheader("Generated Report Files")

        if result.get("report_path"):

            st.code(result["report_path"])

        if result.get("text_report_path"):

            st.code(result["text_report_path"])

        st.caption(
            "Report files are saved locally by the backend "
            "inside data/reports."
        )

        with st.expander("Report Generation Details"):

            st.json(result)

        st.download_button(
            "Download Report Metadata",
            data=json.dumps(result, indent=2, default=str),
            file_name="daily_report_metadata.json",
            mime="application/json",
        )

    with st.expander("Start Automatic Scheduler"):

        st.code(
            "uv run python -m marketmind_ai.scheduler",
            language="bash",
        )

    st.caption(
        "Scheduled jobs run only while the local scheduler "
        "is active. GMP is unofficial and returns are not guaranteed."
    )
