
from decimal import Decimal, InvalidOperation


def to_decimal(value):

    if value is None:
        return None

    try:
        number = Decimal(str(value))

        return number if number.is_finite() else None

    except (InvalidOperation, ValueError, TypeError):
        return None


def assess_listing_potential(record: dict) -> dict:

    metrics = record.get("financial_metrics") or {}

    gmp_status = record.get("gmp_status")

    gmp_pct = to_decimal(
        metrics.get("gmp_percentage")
    )

    subscription = to_decimal(
        record.get("consolidated_subscription")
    )

    category = record.get("category")

    score = 0
    available_weight = 0

    strengths = []
    risks = []
    missing = []

    # GMP signal: maximum 60 points
    if (
        gmp_pct is not None
        and gmp_status in {"success", "partial"}
    ):

        available_weight += 60

        if gmp_pct >= 30:

            score += 60
            strengths.append("Strong positive GMP signal")
            risks.append("Elevated listing expectations")

        elif gmp_pct >= 15:

            score += 45
            strengths.append("Positive GMP signal")

        elif gmp_pct >= 5:

            score += 30
            strengths.append("Moderate positive GMP signal")

        elif gmp_pct > 0:

            score += 15
            risks.append("Limited indicative listing premium")

        else:

            risks.append("Non-positive GMP signal")

    else:

        missing.append("Fresh GMP")

    # Subscription demand: maximum 40 points
    if subscription is not None and subscription >= 0:

        available_weight += 40

        if subscription >= 20:

            score += 40
            strengths.append("Strong subscription demand")

        elif subscription >= 5:

            score += 30
            strengths.append("Positive subscription demand")

        elif subscription >= 1:

            score += 15

        else:

            risks.append("Subscription below 1x")

    else:

        missing.append("Consolidated subscription")

    if category == "SME":

        risks.append(
            "SME liquidity and exit risk"
        )

    # Do not score incomplete listing evidence
    final_score = (
        score if available_weight == 100
        else None
    )

    if final_score is None:

        signal = "INSUFFICIENT_DATA"

    elif final_score >= 75:

        signal = "STRONG"

    elif final_score >= 50:

        signal = "MODERATE"

    else:

        signal = "WEAK"

    return {
        "score": final_score,
        "maximum_score": 100,
        "signal": signal,
        "data_coverage_pct": available_weight,
        "strengths": strengths,
        "risks": risks,
        "missing_data": missing,
        "decision": "WAIT",
        "decision_reason": (
            "Listing signals alone are insufficient "
            "for a verified investment recommendation."
        ),
    }


def assess_fundamental_quality(record: dict) -> dict:

    fundamentals = record.get("fundamentals") or {}

    growth = (
        fundamentals.get("growth_metrics")
        or record.get("growth_metrics")
        or {}
    )

    revenue_growth = to_decimal(
        growth.get("revenue_growth_pct")
    )

    profit_growth = to_decimal(
        growth.get("profit_growth_pct")
    )

    margin = to_decimal(
        growth.get("latest_profit_margin_pct")
    )

    score = 0
    available_weight = 0

    strengths = []
    risks = []
    missing = []

    # Revenue growth: maximum 35 points
    if revenue_growth is not None:

        available_weight += 35

        if revenue_growth >= 20:

            score += 35
            strengths.append("Strong revenue growth")

        elif revenue_growth >= 10:

            score += 25
            strengths.append("Positive revenue growth")

        elif revenue_growth >= 0:

            score += 15

        else:

            risks.append("Negative revenue growth")

    else:

        missing.append("Annual revenue growth")

    # Profit growth: maximum 35 points
    if profit_growth is not None:

        available_weight += 35

        if profit_growth >= 20:

            score += 35
            strengths.append("Strong profit growth")

        elif profit_growth >= 10:

            score += 25
            strengths.append("Positive profit growth")

        elif profit_growth >= 0:

            score += 15

        else:

            risks.append("Negative profit growth")

    else:

        missing.append("Annual profit growth")

    # Profit margin: maximum 30 points
    if margin is not None:

        available_weight += 30

        if margin >= 20:

            score += 30
            strengths.append("High absolute profit margin")

        elif margin >= 10:

            score += 20

        elif margin >= 5:

            score += 10

        elif margin > 0:

            score += 5
            risks.append("Thin positive profit margin")

        else:

            risks.append("Non-positive profit margin")

    else:

        missing.append("Profit margin")

    final_score = (
        score if available_weight == 100
        else None
    )

    if final_score is None:

        signal = "INSUFFICIENT_DATA"

    elif final_score >= 75:

        signal = "STRONG"

    elif final_score >= 50:

        signal = "MODERATE"

    else:

        signal = "WEAK"

    missing.extend([
        "Verified issuer valuation",
        "Verified debt and cash flow",
        "Official RHP verification",
    ])

    return {
        "score": final_score,
        "maximum_score": 100,
        "signal": signal,
        "data_coverage_pct": available_weight,
        "strengths": strengths,
        "risks": risks,
        "missing_data": missing,
        "decision": "WAIT",
        "decision_reason": (
            "Growth and margin signals do not establish "
            "long-term investment suitability without "
            "verified valuation, debt and cash flow."
        ),
    }


def assess_ipo_risk(record: dict) -> dict:

    return {

        "company_name": record.get("company_name"),

        "listing_assessment": assess_listing_potential(
            record
        ),

        "fundamental_assessment": assess_fundamental_quality(
            record
        ),

        "methodology": "Rule-based screening v1.0",

        "verification_status": "PRELIMINARY",

        "disclaimer": (
            "Heuristic screening scores are not "
            "probabilities of returns or investment advice."
        ),
    }
