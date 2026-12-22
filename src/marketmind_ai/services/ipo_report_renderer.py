from marketmind_ai.services.financial_guardrails import (
    safe_decimal,
    validate_ipo_record,
)

from marketmind_ai.services.ipo_risk_engine import (
    assess_ipo_risk,
)


def format_number(value, decimals=2):

    number = safe_decimal(value)

    if number is None:
        return "N/A"

    return f"{number:,.{decimals}f}"


def format_money(value):

    number = safe_decimal(value)

    if number is None:
        return "N/A"

    return f"INR {number:,.2f}"


def format_percent(value):

    if safe_decimal(value) is None:
        return "N/A"

    return f"{format_number(value)}%"


def format_subscription(value):

    if safe_decimal(value) is None:
        return "N/A"

    return f"{format_number(value)}x"


def render_ipo_record(record: dict) -> str:

    validation = validate_ipo_record(record)

    lines = [
        "",
        f"Company: {record.get('company_name', 'Unknown')}",
        f"Category: {record.get('category', 'N/A')}",
        f"Lifecycle: {record.get('lifecycle_status', 'N/A')}",
    ]

    if validation["status"] == "invalid":

        lines.append("DATA VALIDATION FAILED")

        for error in validation["errors"]:
            lines.append(f"- {error}")

        lines.append("Financial metrics withheld.")

        return "\n".join(lines)

    metrics = record.get("financial_metrics") or {}

    risk = assess_ipo_risk(record)

    listing = risk["listing_assessment"]
    fundamental = risk["fundamental_assessment"]

    lines.extend([
        f"Opening date: {record.get('opening_date') or 'N/A'}",
        f"Closing date: {record.get('closing_date') or 'N/A'}",
        f"Allotment date: {record.get('allotment_date') or 'N/A'}",
        f"Refund date: {record.get('refund_date') or 'N/A'}",
        f"Demat date: {record.get('demat_date') or 'N/A'}",
        f"Listing date: {record.get('listing_date') or 'N/A'}",

        "Price band: "
        + format_money(record.get("price_band_min"))
        + " - "
        + format_money(record.get("price_band_max")),

        f"Lot size: {format_number(record.get('lot_size'), 0)}",

        "Investment per lot: "
        + format_money(metrics.get("investment_per_lot")),

        "Minimum application investment: "
        + format_money(metrics.get("minimum_investment")),

        f"GMP: {format_money(record.get('gmp'))}",

        "GMP percentage: "
        + format_percent(metrics.get("gmp_percentage")),

        "Estimated listing price: "
        + format_money(metrics.get("expected_listing_price")),

        "Estimated profit per lot: "
        + format_money(metrics.get("estimated_profit_per_lot")),

        "Consolidated subscription: "
        + format_subscription(record.get("consolidated_subscription")),

        "Listing score: "
        + format_number(listing.get("score"), 0)
        + " / 100",

        f"Listing signal: {listing.get('signal', 'N/A')}",
        f"Listing decision: {listing.get('decision', 'WAIT')}",

        "Fundamental score: "
        + format_number(fundamental.get("score"), 0)
        + " / 100",

        f"Fundamental signal: {fundamental.get('signal', 'N/A')}",
        f"Long-term decision: {fundamental.get('decision', 'WAIT')}",
    ])

    subscriptions = record.get("supplementary_subscriptions") or {}

    for label, field, fallback in [
        ("Retail", "retail_subscription", "retail"),
        ("NII", "nii_subscription", "nii"),
        ("QIB", "qib_subscription", "qib"),
    ]:

        value = record.get(field)

        if value is None:
            value = subscriptions.get(fallback)

        lines.append(
            f"{label} subscription: {format_subscription(value)}"
        )

    fundamentals = record.get("fundamentals") or {}
    growth = fundamentals.get("growth_metrics") or {}

    if growth:

        lines.extend([
            "Latest revenue (INR crore): "
            + format_number(growth.get("latest_revenue")),

            "Latest profit (INR crore): "
            + format_number(growth.get("latest_profit")),

            "Revenue growth: "
            + format_percent(growth.get("revenue_growth_pct")),

            "Profit growth: "
            + format_percent(growth.get("profit_growth_pct")),

            "Profit margin: "
            + format_percent(growth.get("latest_profit_margin_pct")),
        ])

    lines.append("Warnings:")

    for warning in validation["warnings"]:
        lines.append(f"- {warning}")

    lines.append("Sources:")

    for source in record.get("source_urls", []):
        lines.append(f"- {source}")

    return "\n".join(lines)


def render_ipo_report(dataset: dict) -> str:

    lines = [
        "=" * 65,
        "MARKETMIND AI - STRUCTURED IPO RESEARCH REPORT",
        "=" * 65,
        f"As of: {dataset.get('as_of_date', 'N/A')}",
        f"Data status: {dataset.get('status', 'unknown')}",
        f"Records: {dataset.get('returned_records', 0)}",
    ]

    groups = dataset.get("ipos", {})

    for lifecycle, categories in groups.items():

        lines.append("\n" + "=" * 65)
        lines.append(lifecycle.upper().replace("_", " "))

        for category, records in categories.items():

            lines.append(f"\n--- {category.upper()} ---")

            for record in records:
                lines.append(render_ipo_record(record))

    lines.append("\nDATA LIMITATIONS")

    for limitation in dataset.get("limitations", []):
        lines.append(f"- {limitation}")

    lines.extend([
        "",
        "GMP is unofficial and may change.",
        "Estimated listing returns are not guaranteed.",
        "Risk scores are preliminary screening indicators.",
        "This report is not personalized investment advice.",
    ])

    return "\n".join(lines)
