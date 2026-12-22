
from marketmind_ai.services.ipo_research_service import (
    get_structured_ipo_data,
)

from marketmind_ai.services.ipo_risk_engine import (
    assess_ipo_risk,
)


def remove_empty(data: dict) -> dict:

    return {
        key: value
        for key, value in data.items()
        if value is not None
        and value != {}
        and value != []
        and value != ""
    }


def compact_assessment(assessment: dict) -> dict:

    return {
        "score": assessment.get("score"),
        "signal": assessment.get("signal"),
        "data_coverage_pct": assessment.get(
            "data_coverage_pct"
        ),
        "strengths": assessment.get("strengths", []),
        "risks": assessment.get("risks", []),
        "missing_data": assessment.get("missing_data", []),
        "decision": assessment.get("decision"),
    }


def compact_ipo_record(
    record: dict,
    include_gmp: bool,
    include_fundamentals: bool,
    include_history: bool,
    include_peers: bool,
    include_risk: bool,
) -> dict:

    fields = [
        "company_name",
        "symbol",
        "category",
        "exchange",
        "issue_type",
        "price_band_min",
        "price_band_max",
        "lot_size",
        "opening_date",
        "closing_date",
        "allotment_date",
        "listing_date",
        "lifecycle_status",
        "days_until_closing",
        "total_subscription",
        "consolidated_subscription",
        "data_origin",
        "verification_status",
    ]

    compact = {
        key: record.get(key)
        for key in fields
    }

    metrics = record.get("financial_metrics") or {}

    compact["financial_metrics"] = remove_empty(metrics)

    if include_gmp:

        details = record.get("gmp_details") or {}

        compact.update({
            "gmp_status": record.get("gmp_status"),
            "gmp": record.get("gmp"),
            "gmp_source": record.get("gmp_source"),
            "gmp_error": record.get("gmp_error"),
            "gmp_date": details.get("gmp_date"),
            "gmp_retrieved_at": details.get("retrieved_at"),
            "gmp_range": details.get("gmp_range"),
            "tracker_count": details.get("tracker_count"),
            "supplementary_subscriptions": record.get(
                "supplementary_subscriptions"
            ),
        })

        if include_history:

            compact["seven_day_history"] = details.get(
                "seven_day_history"
            )

    if include_fundamentals:

        fundamentals = record.get("fundamentals") or {}

        compact.update({
            "fundamental_status": record.get(
                "fundamental_status"
            ),
            "fundamental_error": record.get(
                "fundamental_error"
            ),
            "growth_metrics": remove_empty(
                fundamentals.get("growth_metrics") or {}
            ),
            "financial_unit": fundamentals.get(
                "financial_unit"
            ),
            "fundamental_source": fundamentals.get(
                "source"
            ),
            "fundamental_retrieved_at": fundamentals.get(
                "retrieved_at"
            ),
        })

        if include_peers:

            compact["peers"] = fundamentals.get("peers")

    if include_risk:

        assessment = assess_ipo_risk(record)

        compact["listing_assessment"] = compact_assessment(
            assessment["listing_assessment"]
        )

        compact["fundamental_assessment"] = compact_assessment(
            assessment["fundamental_assessment"]
        )

    return remove_empty(compact)


def get_score(record: dict, assessment: str):

    score = record.get(assessment, {}).get("score")

    return score if score is not None else -1


def research_ipos(
    lifecycle: str = "all",
    category: str = "all",
    company_name: str = "",
    include_gmp: bool = False,
    include_fundamentals: bool = False,
    include_history: bool = False,
    include_peers: bool = False,
    include_risk: bool = False,
    sort_by: str = "default",
    offset: int = 0,
    limit: int = 5,
) -> dict:
    """
    Retrieve compact Indian IPO research.

    lifecycle: all, open, upcoming, recently_closed,
               listing_date_reached, other.
    category: all, mainboard, sme, invit.
    company_name: Optional company filter.
    include_gmp: Include GMP and subscriptions.
    include_fundamentals: Include growth and margins.
    include_history: Include seven-day GMP history.
    include_peers: Include peer comparison.
    include_risk: Include deterministic risk assessments.
    sort_by: default, listing_score, fundamental_score.
    offset: Starting record index.
    limit: Maximum records per response, between 1 and 5.
    """

    if sort_by not in {
        "default",
        "listing_score",
        "fundamental_score",
    }:

        return {
            "status": "error",
            "error": "Invalid sorting option",
        }

    include_risk = (
        include_risk or sort_by != "default"
    )

    include_gmp = (
        include_gmp or include_history or include_risk
    )

    include_fundamentals = (
        include_fundamentals
        or include_peers
        or include_risk
    )

    offset = max(0, offset)
    limit = max(1, min(limit, 5))

    raw = get_structured_ipo_data(
        lifecycle=lifecycle,
        category=category,
        company_name=company_name,
        include_gmp=include_gmp,
        include_fundamentals=include_fundamentals,
    )

    if raw.get("status") == "error":
        return raw

    records = []

    for group_name, categories in raw.get("ipos", {}).items():

        for _, ipos in categories.items():

            for ipo in ipos:

                record = compact_ipo_record(
                    ipo,
                    include_gmp,
                    include_fundamentals,
                    include_history,
                    include_peers,
                    include_risk,
                )

                record["lifecycle_group"] = group_name

                records.append(record)

    # Rank complete scores before missing scores
    if sort_by == "listing_score":

        records.sort(
            key=lambda item: get_score(
                item, "listing_assessment"
            ),
            reverse=True,
        )

    elif sort_by == "fundamental_score":

        records.sort(
            key=lambda item: get_score(
                item, "fundamental_assessment"
            ),
            reverse=True,
        )

    total = len(records)

    selected = records[offset:offset + limit]

    has_more = offset + len(selected) < total

    return {
        "status": raw.get("status"),
        "as_of_date": raw.get("as_of_date"),
        "total_records": total,
        "returned_records": len(selected),
        "offset": offset,
        "has_more": has_more,
        "next_offset": (
            offset + len(selected)
            if has_more else None
        ),
        "sort_by": sort_by,
        "providers": raw.get("providers"),
        "ipos": selected,
        "risk_methodology": (
            "Rule-based screening v1.0"
            if include_risk else None
        ),
        "limitations": [
            "GMP is unofficial; returns are not guaranteed.",
            "Fundamentals are not independently RHP-verified.",
            "Missing fields mean unavailable or not requested.",
            "Lifecycle dates are schedule-based.",
            "Direct BSE coverage is unavailable.",
            "Subscription ratios are expressed in times (x).",
            "Scores are preliminary heuristics, not return probabilities.",
            "Ranking by score is not risk-adjusted investment advice.",
            "Sector-specific benchmarks and verified valuation are pending.",
        ],
        "conflict_count": len(raw.get("conflicts", [])),
        "error_counts": {
            key: len(value)
            for key, value in raw.get("errors", {}).items()
        },
    }
