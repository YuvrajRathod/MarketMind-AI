
from datetime import date, timedelta

from marketmind_ai.schemas.ipo import IPOData

from marketmind_ai.services.ipo_merger import (
    merge_ipo_data,
    normalize_company_name,
)

from marketmind_ai.services.ipo_date_parser import (
    parse_ipo_date,
    get_ipo_lifecycle_status,
)


def get_record_dates(record: dict, today: date) -> dict:

    return {
        "opening_date": parse_ipo_date(
            record.get("opening_date_raw"), today
        ),
        "closing_date": parse_ipo_date(
            record.get("closing_date_raw"), today
        ),
        "allotment_date": parse_ipo_date(
            record.get("allotment_date_raw"), today
        ),
        "listing_date": parse_ipo_date(
            record.get("listing_date_raw"), today
        ),
    }


def build_ipo_lifecycle_dataset(
    nse_ipos: list[IPOData],
    supplementary_records: list[dict],
    today: date,
) -> dict:

    merged = merge_ipo_data(
        nse_ipos,
        supplementary_records,
    )

    supplementary_index = {}

    for record in supplementary_records:

        key = normalize_company_name(
            record["company_name"]
        )

        supplementary_index.setdefault(
            key, []
        ).append(record)

    unified = []
    errors = []
    existing_names = set()

    # Enrich existing NSE records
    for ipo in merged["ipos"]:

        key = normalize_company_name(ipo.company_name)

        existing_names.add(key)

        candidates = supplementary_index.get(key, [])

        candidates = [
            record for record in candidates
            if record["category"] == ipo.category
            and record.get("exchange") in {
                None, ipo.exchange, "BOTH"
            }
            and record.get("issue_price") is not None
            and record["issue_price"] == ipo.price_band_max
        ]

        if (
            len(candidates) == 1
            and ipo.company_name in merged["matched"]
        ):

            dates = get_record_dates(
                candidates[0], today
            )

            # Enrich only when issue dates agree
            if (
                dates["opening_date"] == ipo.opening_date
                and dates["closing_date"] == ipo.closing_date
            ):

                updates = {
                    "allotment_date": (
                        ipo.allotment_date
                        or dates["allotment_date"]
                    ),
                    "listing_date": (
                        ipo.listing_date
                        or dates["listing_date"]
                    ),
                }

                lifecycle = get_ipo_lifecycle_status(
                    today,
                    ipo.opening_date,
                    ipo.closing_date,
                    updates["allotment_date"],
                    updates["listing_date"],
                )

                if lifecycle != "INVALID_DATE_RANGE":

                    ipo = IPOData.model_validate({
                        **ipo.model_dump(),
                        **updates,
                    })

                else:
                    errors.append({
                        "company": ipo.company_name,
                        "error": "Invalid supplementary dates",
                    })

            else:
                errors.append({
                    "company": ipo.company_name,
                    "error": "Source date mismatch",
                })

        unified.append({
            "ipo": ipo,
            "data_origin": "NSE_PRIMARY",
        })

    # Add InvestorGain-exclusive records
    for key, candidates in supplementary_index.items():

        if key in existing_names:
            continue

        if len(candidates) != 1:
            errors.append({
                "company": key,
                "error": "Ambiguous supplementary records",
            })
            continue

        record = candidates[0]

        try:

            if record["category"] not in {
                "MAINBOARD", "SME", "INVIT"
            }:
                continue

            dates = get_record_dates(record, today)

            lifecycle = get_ipo_lifecycle_status(
                today,
                dates["opening_date"],
                dates["closing_date"],
                dates["allotment_date"],
                dates["listing_date"],
            )

            if lifecycle == "INVALID_DATE_RANGE":
                raise ValueError("Invalid IPO date range")

            ipo = IPOData(
                company_name=record["company_name"],
                category=record["category"],
                exchange=record.get("exchange"),

                price_band_max=record.get("issue_price"),
                lot_size=record.get("lot_size"),

                opening_date=dates["opening_date"],
                closing_date=dates["closing_date"],
                allotment_date=dates["allotment_date"],
                listing_date=dates["listing_date"],

                source_urls=[record["source"]],
                retrieved_at=record["retrieved_at"],

                verified=False,
            )

            unified.append({
                "ipo": ipo,
                "data_origin": "INVESTORGAIN_ONLY",
            })

            existing_names.add(key)

        except Exception as exc:
            errors.append({
                "company": record["company_name"],
                "error": str(exc),
            })

    # Classify IPO lifecycle
    groups = {
        "open": [],
        "upcoming": [],
        "recently_closed": [],
        "listing_date_reached": [],
        "other": [],
    }

    for record in unified:

        ipo = record["ipo"]

        lifecycle = get_ipo_lifecycle_status(
            today,
            ipo.opening_date,
            ipo.closing_date,
            ipo.allotment_date,
            ipo.listing_date,
        )

        record["lifecycle_status"] = lifecycle

        if lifecycle in {
            "OPEN_BY_SCHEDULE",
            "CLOSING_TODAY",
        }:
            groups["open"].append(record)

        elif lifecycle == "UPCOMING":
            groups["upcoming"].append(record)

        elif lifecycle == "LISTING_DATE_REACHED":
            groups["listing_date_reached"].append(record)

        elif (
            lifecycle in {
                "CLOSED",
                "AWAITING_ALLOTMENT_BY_SCHEDULE",
                "ALLOTMENT_SCHEDULED_TODAY",
                "AWAITING_LISTING_BY_SCHEDULE",
            }
            and ipo.closing_date
            and ipo.closing_date >= today - timedelta(days=30)
        ):
            groups["recently_closed"].append(record)

        else:
            groups["other"].append(record)

    return {
        "status": (
            "unavailable" if not unified
            else "partial"
            if errors or merged["status"] != "success"
            else "success"
        ),
        "total": len(unified),
        "matched_count": merged["matched_count"],
        "counts": {
            key: len(records)
            for key, records in groups.items()
        },
        "groups": groups,
        "conflicts": merged["conflicts"],
        "errors": errors,
    }
