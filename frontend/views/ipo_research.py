import json

import streamlit as st

from api_client import get, APIError


def display_value(value):

    return "N/A" if value is None or value == "" else value


def money(value):

    if value is None:
        return "N/A"

    try:
        return f"₹{float(value):,.2f}"
    except (ValueError, TypeError):
        return "N/A"


def percentage(value):

    if value is None:
        return "N/A"

    try:
        return f"{float(value):.2f}%"
    except (ValueError, TypeError):
        return "N/A"


def subscription(value):

    if value is None:
        return "N/A"

    try:
        return f"{float(value):.2f}x"
    except (ValueError, TypeError):
        return "N/A"


def flatten_ipos(dataset):

    return [
        {
            **record,
            "lifecycle_group": lifecycle,
            "display_category": category,
        }
        for lifecycle, categories in dataset.get("ipos", {}).items()
        for category, records in categories.items()
        for record in records
    ]


def build_table(records):

    rows = []

    for record in records:

        validation = record.get("data_validation") or {}

        valid = validation.get("status") == "valid"

        metrics = (
            record.get("financial_metrics") or {}
            if valid else {}
        )

        risk = record.get("risk_assessment") or {}

        listing = risk.get("listing_assessment") or {}

        rows.append({
            "Company": record.get("company_name"),
            "Category": record.get("display_category"),
            "Status": record.get("lifecycle_status"),
            "Opening": record.get("opening_date"),
            "Closing": record.get("closing_date"),
            "Issue Price": money(record.get("price_band_max")),
            "Lot Size": display_value(record.get("lot_size")),
            "Investment / Lot": money(
                metrics.get("investment_per_lot")
            ),
            "GMP %": percentage(
                metrics.get("gmp_percentage")
            ),
            "Estimated Listing": money(
                metrics.get("expected_listing_price")
            ),
            "Estimated Profit / Lot": money(
                metrics.get("estimated_profit_per_lot")
            ),
            "Subscription": subscription(
                record.get("consolidated_subscription")
            ),
            "Listing Score": display_value(
                listing.get("score") if valid else None
            ),
            "Decision": display_value(
                listing.get("decision") if valid else None
            ),
        })

    return rows


def render():

    st.title("IPO Research")

    st.caption(
        "Mainboard, SME and InvIT financial intelligence"
    )

    with st.form("ipo_research_form"):

        col1, col2 = st.columns(2)

        with col1:

            lifecycle = st.selectbox(
                "IPO Lifecycle",
                ["open", "upcoming", "recently_closed", "all"],
            )

        with col2:

            category = st.selectbox(
                "IPO Category",
                ["all", "mainboard", "sme", "invit"],
            )

        company_name = st.text_input(
            "Company Name (optional)",
            max_chars=255,
        )

        col1, col2, col3 = st.columns(3)

        include_gmp = col1.checkbox(
            "GMP Analysis",
            value=True,
        )

        include_fundamentals = col2.checkbox(
            "Fundamental Analysis",
            value=True,
        )

        include_risk = col3.checkbox(
            "Risk Assessment",
            value=True,
        )

        st.caption(
            "Risk assessment automatically enables "
            "GMP and fundamental analysis."
        )

        submitted = st.form_submit_button(
            "Fetch IPO Research",
            type="primary",
        )

    if submitted:

        st.session_state.pop("ipo_research_result", None)

        try:

            with st.spinner("Collecting and validating IPO data..."):

                result = get(
                    "/api/v1/ipos",
                    params={
                        "lifecycle": lifecycle,
                        "category": category,
                        "company_name": company_name.strip(),
                        "include_gmp": include_gmp,
                        "include_fundamentals": include_fundamentals,
                        "include_risk": include_risk,
                        "include_report": True,
                    },
                    timeout=300,
                )

            st.session_state["ipo_research_result"] = result

        except APIError as exc:

            st.error(str(exc))

    dataset = st.session_state.get("ipo_research_result")

    if not dataset:
        return

    records = flatten_ipos(dataset)

    status = dataset.get("status", "unknown")

    if status == "success":
        st.success("IPO data collection completed.")
    else:
        st.warning(f"Data collection status: {status}")

    st.caption(
        f"As of: {dataset.get('as_of_date', 'N/A')}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("IPO Records", len(records))

    col2.metric(
        "Mainboard",
        sum(
            str(r.get("display_category")).lower() == "mainboard"
            for r in records
        ),
    )

    col3.metric(
        "SME",
        sum(
            str(r.get("display_category")).lower() == "sme"
            for r in records
        ),
    )

    col4.metric(
        "Invalid Records",
        dataset.get("invalid_records", 0),
    )

    if not records:

        st.info("No IPO records match the selected filters.")

    else:

        st.subheader("IPO Comparison")

        st.dataframe(
            build_table(records),
            hide_index=True,
            width="stretch",
        )

        st.subheader("Detailed IPO Research")

        for record in records:

            name = record.get("company_name", "Unknown IPO")

            with st.expander(name):

                validation = record.get("data_validation") or {}

                valid = validation.get("status") == "valid"

                if not valid:

                    st.warning(
                        "Financial metrics withheld because "
                        "validation did not pass."
                    )

                metrics = (
                    record.get("financial_metrics") or {}
                    if valid else {}
                )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Upper Price Band",
                    money(record.get("price_band_max")),
                )

                col2.metric(
                    "GMP Return",
                    percentage(metrics.get("gmp_percentage")),
                )

                col3.metric(
                    "Estimated Profit / Lot",
                    money(metrics.get("estimated_profit_per_lot")),
                )

                tabs = st.tabs([
                    "IPO Details",
                    "GMP & Subscription",
                    "Fundamentals",
                    "Risk Assessment",
                    "Sources & Validation",
                ])

                with tabs[0]:

                    st.json({
                        key: record.get(key)
                        for key in [
                            "company_name",
                            "category",
                            "exchange",
                            "opening_date",
                            "closing_date",
                            "allotment_date",
                            "refund_date",
                            "demat_date",
                            "listing_date",
                            "price_band_min",
                            "price_band_max",
                            "lot_size",
                            "minimum_lots",
                            "lifecycle_status",
                        ]
                    })

                    st.write(
                        "Investment per lot:",
                        money(metrics.get("investment_per_lot")),
                    )

                    st.write(
                        "Minimum application investment:",
                        money(metrics.get("minimum_investment")),
                    )

                with tabs[1]:

                    st.caption(
                        f"GMP status: {record.get('gmp_status', 'N/A')}"
                    )

                    if valid:

                        st.json(record.get("gmp_details") or {})

                    st.json({
                        "retail": record.get("retail_subscription"),
                        "nii": record.get("nii_subscription"),
                        "qib": record.get("qib_subscription"),
                        "consolidated": record.get(
                            "consolidated_subscription"
                        ),
                        "supplementary": record.get(
                            "supplementary_subscriptions"
                        ),
                    })

                with tabs[2]:

                    fundamentals = record.get("fundamentals")

                    if fundamentals:
                        st.json(fundamentals)
                    else:
                        st.info("Fundamental data unavailable.")

                with tabs[3]:

                    risk = record.get("risk_assessment")

                    if risk and valid:
                        st.json(risk)
                    else:
                        st.info("Risk assessment unavailable.")

                with tabs[4]:

                    st.json(validation)

                    st.caption(
                        str(record.get("verification_status", "N/A"))
                    )

                    for url in record.get("source_urls", []):

                        if str(url).startswith("https://"):
                            st.write(str(url))

    report = dataset.get("report")

    if report:

        with st.expander("Complete Deterministic IPO Report"):

            st.text(report)

        st.download_button(
            "Download IPO Report",
            data=report,
            file_name="marketmind_ipo_report.txt",
            mime="text/plain",
        )

    st.download_button(
        "Download IPO Research JSON",
        data=json.dumps(dataset, indent=2, default=str),
        file_name="marketmind_ipo_research.json",
        mime="application/json",
    )

    with st.expander("Provider Status & Data Limitations"):

        st.json(dataset.get("providers", {}))

        for limitation in dataset.get("limitations", []):

            st.write(f"- {limitation}")

    st.warning(
        "GMP is unofficial and listing returns are not guaranteed. "
        "SME IPOs carry additional liquidity risk. "
        "Investment per lot may differ from minimum application investment."
    )
