
import re

from marketmind_ai.schemas.ipo import IPOData


def normalize_company_name(name: str) -> str:

    name = name.lower().strip()

    name = re.sub(
        r"\b(limited|ltd|private|pvt)\b",
        "",
        name,
    )

    return re.sub(r"[^a-z0-9]", "", name)


def merge_ipo_data(
    nse_ipos: list[IPOData],
    supplementary_records: list[dict],
) -> dict:

    supplementary_index = {}

    for record in supplementary_records:

        key = normalize_company_name(
            record["company_name"]
        )

        supplementary_index.setdefault(
            key, []
        ).append(record)

    merged = []
    matched = []
    unmatched = []
    conflicts = []

    for ipo in nse_ipos:

        key = normalize_company_name(
            ipo.company_name
        )

        candidates = supplementary_index.get(key, [])

        candidates = [
            record for record in candidates
            if record["category"] == ipo.category
            and record.get("exchange") in {
                None, ipo.exchange, "BOTH"
            }
        ]

        if len(candidates) != 1:

            unmatched.append(ipo.company_name)
            merged.append(ipo)

            if len(candidates) > 1:
                conflicts.append({
                    "company": ipo.company_name,
                    "reason": "Ambiguous company match",
                })

            continue

        supplementary = candidates[0]

        if (
            ipo.price_band_max is None
            or supplementary.get("issue_price") is None
            or ipo.price_band_max
            != supplementary["issue_price"]
        ):
            conflicts.append({
                "company": ipo.company_name,
                "reason": "Issue price mismatch or missing",
            })

            merged.append(ipo)
            continue

        updates = {}

        if ipo.lot_size is None:
            updates["lot_size"] = supplementary.get(
                "lot_size"
            )

        if ipo.gmp is None:
            updates["gmp"] = supplementary.get("gmp")

        sources = [
            str(url) for url in ipo.source_urls
        ]

        source = supplementary.get("source")

        if source and source not in sources:
            sources.append(source)

        updates["source_urls"] = sources

        updated_ipo = IPOData.model_validate({
            **ipo.model_dump(),
            **updates,
        })

        merged.append(updated_ipo)
        matched.append(ipo.company_name)

    return {
        "status": "partial" if conflicts or unmatched else "success",
        "total": len(merged),
        "matched_count": len(matched),
        "matched": matched,
        "unmatched": unmatched,
        "conflicts": conflicts,
        "ipos": merged,
    }
