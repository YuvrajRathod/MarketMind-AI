
from decimal import Decimal

from marketmind_ai.services.gmp_detail_normalizer import (
    parse_numeric,
)


def calculate_growth(current, previous):

    if current is None or previous is None:
        return None

    if previous <= 0:
        return None

    return round(
        ((current - previous) / previous)
        * Decimal("100"),
        2,
    )


def calculate_margin(profit, revenue):

    if profit is None or revenue is None:
        return None

    if revenue <= 0:
        return None

    return round(
        (profit / revenue) * Decimal("100"),
        2,
    )


def normalize_fundamentals(response: dict) -> dict:

    result = {
        "status": "unavailable",
        "source": response.get("source"),
        "retrieved_at": response.get("retrieved_at"),
        "financials": {},
        "growth_metrics": {},
        "peers": [],
        "errors": [],
    }

    if response.get("status") != "success":
        result["error"] = response.get("error")
        return result

    financials = {}
    peers = []

    for table in response.get("tables", []):

        if not table:
            continue

        headers = [
            str(header).strip()
            for header in table[0]
        ]

        lower_headers = [
            header.lower()
            for header in headers
        ]

        # Identify financial statement tables
        is_financial_table = (
            "crore" in lower_headers[0]
            and any(
                header.startswith("fy")
                for header in lower_headers[1:]
            )
        )

        if is_financial_table:

            for row in table[1:]:

                if len(row) != len(headers):
                    continue

                metric = row[0].strip().lower()

                for period, value in zip(
                    headers[1:], row[1:]
                ):

                    financials.setdefault(period, {})

                    financials[period][metric] = (
                        parse_numeric(value)
                    )

        # Identify peer comparison tables
        elif (
            "company" in lower_headers
            and any(
                "p/e" in header
                for header in lower_headers
            )
        ):

            for row in table[1:]:

                if len(row) != len(headers):
                    continue

                peer = {}

                for header, value in zip(headers, row):

                    key = header.lower()

                    if key == "company":
                        peer[header] = value
                    else:
                        peer[header] = parse_numeric(value)

                peers.append(peer)

    # Use full financial years only
    annual_periods = sorted(
        [
            period
            for period in financials
            if period.upper().startswith("FY")
            and period[2:].isdigit()
        ],
        key=lambda period: int(period[2:]),
        reverse=True,
    )

    growth_metrics = {}

    if len(annual_periods) >= 2:

        latest_period = annual_periods[0]
        previous_period = annual_periods[1]

        latest = financials[latest_period]
        previous = financials[previous_period]

        revenue_key = None

        # Prefer net revenue when consistently available
        for key in (
            "net revenue (after excise)",
            "revenue from operations",
            "revenue",
        ):

            if (
                latest.get(key) is not None
                and previous.get(key) is not None
            ):
                revenue_key = key
                break

        profit_key = None

        for key in (
            "profit after tax",
            "pat",
            "net profit",
        ):

            if (
                latest.get(key) is not None
                and previous.get(key) is not None
            ):
                profit_key = key
                break

        latest_revenue = latest.get(revenue_key)
        previous_revenue = previous.get(revenue_key)

        latest_profit = latest.get(profit_key)
        previous_profit = previous.get(profit_key)

        consecutive_years = (
            int(latest_period[2:])
            - int(previous_period[2:])
            == 1
        )

        growth_metrics = {
            "latest_period": latest_period,
            "previous_period": previous_period,

            "revenue_basis": revenue_key,
            "profit_basis": profit_key,

            "latest_revenue": latest_revenue,
            "previous_revenue": previous_revenue,

            "latest_profit": latest_profit,
            "previous_profit": previous_profit,

            "revenue_growth_pct": (
                calculate_growth(
                    latest_revenue,
                    previous_revenue,
                )
                if consecutive_years else None
            ),

            "profit_growth_pct": (
                calculate_growth(
                    latest_profit,
                    previous_profit,
                )
                if consecutive_years else None
            ),

            "latest_profit_margin_pct": calculate_margin(
                latest_profit,
                latest_revenue,
            ),

            "previous_profit_margin_pct": calculate_margin(
                previous_profit,
                previous_revenue,
            ),
        }

    result["financials"] = financials
    result["growth_metrics"] = growth_metrics
    result["peers"] = peers
    result["financial_unit"] = "INR crore"

    result["status"] = (
        "success" if financials and peers
        else "partial" if financials or peers
        else "unavailable"
    )

    result["verification_status"] = (
        "NOT_INDEPENDENTLY_VERIFIED"
    )

    return result
