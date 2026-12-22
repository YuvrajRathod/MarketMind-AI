from marketmind_ai.core.observability import track_operation

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from marketmind_ai.tools.nse_ipo_tools import fetch_nse_ipos
from marketmind_ai.tools.gmp_tools import fetch_gmp_data

from marketmind_ai.services.ipo_normalizer import normalize_nse_ipos
from marketmind_ai.services.gmp_normalizer import normalize_gmp_data

from marketmind_ai.services.ipo_lifecycle_service import (
    build_ipo_lifecycle_dataset,
)

from marketmind_ai.services.financial_calculator import (
    calculate_ipo_metrics,
)

from marketmind_ai.services.gmp_enrichment_service import (
    enrich_ipos_with_gmp,
)


def serialize(value):

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, dict):
        return {
            key: serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [serialize(item) for item in value]

    return value


@track_operation("ipo_research")
def get_structured_ipo_data(
    lifecycle: str = "all",
    category: str = "all",
    include_gmp: bool = False,
    company_name: str = "",
    include_fundamentals: bool = False,
) -> dict:
    """
    Retrieve structured Indian IPO research.

    lifecycle: all, open, upcoming, recently_closed,
               listing_date_reached, other.

    category: all, mainboard, sme, invit.

    include_gmp: Include GMP, history and detailed subscriptions.

    company_name: Optional company name filter.

    include_fundamentals: Include financial statements,
                          growth, margins and peer comparison.
    """

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    lifecycle = lifecycle.lower().strip()
    category = category.upper().strip()
    company_name = company_name.lower().strip()

    valid_groups = {
        "all",
        "open",
        "upcoming",
        "recently_closed",
        "listing_date_reached",
        "other",
    }

    if lifecycle not in valid_groups:
        return {
            "status": "error",
            "error": "Invalid lifecycle",
        }

    if category not in {
        "ALL", "MAINBOARD", "SME", "INVIT"
    }:
        return {
            "status": "error",
            "error": "Invalid category",
        }

    # Parallel primary data collection
    with ThreadPoolExecutor(max_workers=2) as executor:

        nse_future = executor.submit(fetch_nse_ipos)

        supplementary_future = executor.submit(
            fetch_gmp_data
        )

        nse_raw = nse_future.result()
        supplementary_raw = supplementary_future.result()

    nse = normalize_nse_ipos(nse_raw)

    supplementary = normalize_gmp_data(
        supplementary_raw
    )

    dataset = build_ipo_lifecycle_dataset(
        nse["ipos"],
        supplementary["records"],
        today,
    )

    selected = []
    groups = {}

    # Filter before enrichment
    for group_name, records in dataset["groups"].items():

        if lifecycle != "all" and group_name != lifecycle:
            continue

        if lifecycle == "all" and group_name in {
            "listing_date_reached", "other"
        }:
            continue

        groups[group_name] = {
            "MAINBOARD": [],
            "SME": [],
            "INVIT": [],
        }

        for item in records:

            ipo = item["ipo"]

            if category != "ALL" and ipo.category != category:
                continue

            if (
                company_name
                and company_name not in ipo.company_name.lower()
            ):
                continue

            selected.append((group_name, item))

    # Independent enrichment eligibility
    gmp_eligible = {
        item["ipo"].company_name
        for group_name, item in selected
        if include_gmp
        and group_name in {"open", "upcoming"}
        and item["ipo"].category != "INVIT"
    }

    fundamental_eligible = {
        item["ipo"].company_name
        for group_name, item in selected
        if include_fundamentals
        and item["ipo"].category != "INVIT"
    }

    eligible_names = gmp_eligible | fundamental_eligible

    eligible = [
        item["ipo"]
        for _, item in selected
        if item["ipo"].company_name in eligible_names
    ]

    enrichment_index = {}

    if eligible:

        enriched = enrich_ipos_with_gmp(
            eligible,
            include_fundamentals=include_fundamentals,
        )

        enrichment_index = {
            item["company_name"]: item
            for item in enriched["results"]
        }

    # Build final report
    for group_name, item in selected:

        ipo = item["ipo"]
        name = ipo.company_name

        record = ipo.model_dump(mode="json")

        record["data_origin"] = item["data_origin"]

        record["lifecycle_status"] = item[
            "lifecycle_status"
        ]

        record["verification_status"] = (
            "CROSS_VERIFIED"
            if ipo.verified
            else "NOT_INDEPENDENTLY_VERIFIED"
        )

        record["days_until_closing"] = (
            (ipo.closing_date - today).days
            if ipo.closing_date
            else None
        )

        # Prevent unvalidated GMP estimates
        base_ipo = ipo.model_copy(
            update={
                "gmp": None,
                "gmp_updated_at": None,
            }
        )

        metrics = calculate_ipo_metrics(base_ipo)

        record["gmp"] = None
        record["gmp_updated_at"] = None
        record["gmp_details"] = None
        record["fundamentals"] = None
        record["supplementary_subscriptions"] = {}

        record["gmp_status"] = (
            "not_applicable"
            if include_gmp
            else "not_requested"
        )

        record["fundamental_status"] = (
            "not_applicable"
            if include_fundamentals
            else "not_requested"
        )

        enrichment = enrichment_index.get(name, {})

        # GMP and supplementary subscriptions
        if name in gmp_eligible:

            record["gmp_status"] = enrichment.get(
                "status", "unavailable"
            )

            record["gmp_error"] = enrichment.get("error")

            record["gmp_source"] = enrichment.get("source")

            details = enrichment.get("gmp_data") or {}

            record["gmp_details"] = details

            record["supplementary_subscriptions"] = (
                details.get("subscriptions", {})
            )

            if record["gmp_status"] in {
                "success", "partial"
            }:

                record["gmp"] = details.get("latest_gmp")

                metrics = enrichment["financial_metrics"]

        # Independent fundamental analysis
        if name in fundamental_eligible:

            record["fundamental_status"] = enrichment.get(
                "fundamental_status", "unavailable"
            )

            record["fundamentals"] = enrichment.get(
                "fundamental_data"
            )

            record["fundamental_error"] = enrichment.get(
                "fundamental_error"
            )

            if record["fundamental_status"] == "unavailable":
                record["fundamental_error"] = (
                    record["fundamental_error"]
                    or enrichment.get("error")
                    or "Fundamental data unavailable"
                )

        record["financial_metrics"] = metrics

        groups[group_name][ipo.category].append(
            serialize(record)
        )

    # Independent coverage summaries
    def coverage(names, status_field, requested):

        statuses = [
            enrichment_index.get(name, {}).get(
                status_field, "unavailable"
            )
            for name in names
        ]

        complete = statuses.count("success")
        partial = statuses.count("partial")
        total = len(names)

        if not requested:
            status = "not_requested"
        elif not total:
            status = "not_applicable"
        elif complete == total:
            status = "success"
        elif complete or partial:
            status = "partial"
        else:
            status = "unavailable"

        return {
            "status": status,
            "total": total,
            "complete": complete,
            "partial": partial,
            "successful": complete + partial,
            "unavailable": total - complete - partial,
        }

    gmp_summary = coverage(
        gmp_eligible,
        "status",
        include_gmp,
    )

    fundamental_summary = coverage(
        fundamental_eligible,
        "fundamental_status",
        include_fundamentals,
    )

    status = dataset["status"]

    if status != "unavailable" and (
        nse["status"] != "success"
        or supplementary["status"] != "success"
        or gmp_summary["status"] in {
            "partial", "unavailable"
        }
        or fundamental_summary["status"] in {
            "partial", "unavailable"
        }
    ):
        status = "partial"

    return serialize({

        "status": status,

        "as_of_date": today.isoformat(),

        "filters": {
            "lifecycle": lifecycle,
            "category": category,
            "company_name": company_name,
            "include_gmp": include_gmp,
            "include_fundamentals": include_fundamentals,
        },

        "providers": {

            "NSE": {
                "status": nse["status"],
                "source": nse_raw.get("source"),
                "retrieved_at": nse_raw.get("retrieved_at"),
            },

            "InvestorGain": {
                "status": supplementary["status"],
                "source": supplementary_raw.get("source"),
                "retrieved_at": supplementary_raw.get(
                    "retrieved_at"
                ),
            },

            "GMP Today": {
                "gmp": gmp_summary,
                "fundamentals": fundamental_summary,
            },
        },

        "total_dataset_records": dataset["total"],

        "returned_records": len(selected),

        "matched_count": dataset["matched_count"],

        "lifecycle_counts": dataset["counts"],

        "ipos": groups,

        "conflicts": dataset["conflicts"],

        "errors": {
            "nse": nse["errors"],
            "investorgain": supplementary["errors"],
            "lifecycle": dataset["errors"],
        },

        "limitations": [
            "Upcoming and recently closed windows are 30 days.",
            "InvestorGain-only records are not officially verified.",
            "Missing date years are inferred.",
            "Confirmed versus tentative dates are not verified.",
            "Listing dates do not confirm actual listing.",
            "Direct BSE integration is unavailable.",
            "GMP is unofficial and coverage is partial.",
            "GMP estimates are not guaranteed returns.",
            "Exact GMP update time may be unavailable.",
            "GMP enrichment covers open and upcoming IPOs only.",
            "Supplementary subscriptions are not independently verified.",
            "Fundamentals are supplementary and not RHP-verified.",
            "Peer data may be incomplete.",
            "Debt and issuer valuation may be unavailable.",
            "Investment per lot is not minimum investment.",
            "Closing dates do not confirm bidding availability.",
        ],
    })
