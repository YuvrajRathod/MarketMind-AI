import streamlit as st

from api_client import get, post, delete, APIError


ALERT_TYPES = {
    "STOCK_PRICE_ABOVE": "Stock price above (₹)",
    "STOCK_PRICE_BELOW": "Stock price below (₹)",
    "IPO_GMP_ABOVE": "IPO GMP return above (%)",
    "IPO_CLOSING_SOON": "IPO closing within (days)",
    "IPO_SUBSCRIPTION_ABOVE": "IPO subscription above (x)",
}


def render():

    st.title("Financial Alerts")

    st.caption("Create condition-based financial monitoring alerts")

    alert_type = st.selectbox(
        "Alert Type",
        list(ALERT_TYPES),
        format_func=lambda value: ALERT_TYPES[value],
    )

    with st.form("create_alert_form"):

        symbol = st.text_input(
            "Stock Symbol or IPO Name",
            max_chars=200,
        )

        if alert_type == "IPO_CLOSING_SOON":

            threshold = st.number_input(
                "Days Until Closing",
                min_value=0,
                value=1,
                step=1,
            )

        else:

            threshold = st.number_input(
                ALERT_TYPES[alert_type],
                value=0.0,
                step=1.0,
            )

        submitted = st.form_submit_button(
            "Create Alert",
            type="primary",
        )

    if submitted:

        if not symbol.strip():

            st.warning("Enter a valid asset name.")

        else:

            try:

                result = post(
                    "/api/v1/alerts",
                    payload={
                        "alert_type": alert_type,
                        "symbol": symbol.strip(),
                        "threshold": threshold,
                    },
                )

                if result.get("status") == "success":
                    st.success("Alert created successfully.")
                else:
                    st.warning(str(result.get("status")))

            except APIError as exc:

                st.error(str(exc))

    st.divider()

    if st.button("Check Active Alerts Now"):

        st.session_state.pop("alert_monitoring_result", None)

        try:

            with st.spinner("Checking financial alert conditions..."):

                result = post(
                    "/api/v1/alerts/check",
                    timeout=300,
                )

            st.session_state["alert_monitoring_result"] = result

        except APIError as exc:

            st.error(str(exc))

    monitoring = st.session_state.get("alert_monitoring_result")

    if monitoring:

        col1, col2 = st.columns(2)

        col1.metric(
            "Alerts Checked",
            monitoring.get("checked_alerts", 0),
        )

        col2.metric(
            "Alerts Triggered",
            monitoring.get("triggered_alerts", 0),
        )

        with st.expander("Monitoring Results"):

            st.json(monitoring)

    active_only = st.checkbox(
        "Show active alerts only",
        value=True,
    )

    try:

        result = get(
            "/api/v1/alerts",
            params={"active_only": active_only},
        )

    except APIError as exc:

        st.error(str(exc))
        return

    alerts = result.get("alerts") or []

    st.subheader("Saved Alerts")

    st.metric("Alerts", len(alerts))

    if not alerts:

        st.info("No matching alerts.")

    for alert in alerts:

        with st.container(border=True):

            left, right = st.columns([4, 1])

            with left:

                st.subheader(alert.get("symbol") or "Alert")

                st.write(
                    ALERT_TYPES.get(
                        alert["alert_type"],
                        alert["alert_type"],
                    )
                )

                st.write(
                    "Threshold:",
                    alert.get("condition", {}).get("threshold"),
                )

                if alert.get("is_active"):
                    st.success("Active")
                else:
                    st.caption("Inactive")

                if alert.get("last_triggered_at"):

                    st.caption(
                        f"Last triggered: {alert['last_triggered_at']}"
                    )

            with right:

                if alert.get("is_active"):

                    if st.button(
                        "Deactivate",
                        key=f"alert_{alert['alert_id']}",
                    ):

                        try:

                            delete(
                                f"/api/v1/alerts/{alert['alert_id']}"
                            )

                            st.rerun()

                        except APIError as exc:

                            st.error(str(exc))

    st.warning(
        "Alerts are one-shot conditions. Market data may be "
        "delayed. Automatic monitoring requires the scheduler "
        "to remain running."
    )
