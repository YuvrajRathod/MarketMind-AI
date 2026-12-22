import json
import uuid

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from marketmind_ai.services.ipo_research_service import (
    get_structured_ipo_data,
)

from marketmind_ai.services.personalization_service import (
    build_personalized_context,
)

from marketmind_ai.services.ipo_risk_engine import (
    assess_ipo_risk,
)

from marketmind_ai.services.ipo_report_renderer import (
    render_ipo_report,
)

from marketmind_ai.services.financial_guardrails import (
    validate_ipo_record,
)

from marketmind_ai.core.observability import (
    track_operation,
)


REPORT_DIR = Path("data/reports")
IST = ZoneInfo("Asia/Kolkata")


def atomic_write(path: Path, content: str):

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary_path.write_text(
        content,
        encoding="utf-8",
    )

    temporary_path.replace(path)


@track_operation("daily_financial_report")
def generate_daily_report(user_id: str) -> dict:

    user_id = str(uuid.UUID(user_id))

    now = datetime.now(IST)

    context = build_personalized_context(user_id)

    dataset = get_structured_ipo_data(
        lifecycle="all",
        category="all",
        include_gmp=True,
        include_fundamentals=True,
    )

    closing_soon = []
    invalid_records = 0

    for categories in dataset.get("ipos", {}).values():

        for records in categories.values():

            for record in records:

                validation = validate_ipo_record(record)

                record["data_validation"] = validation

                if validation["status"] == "invalid":

                    invalid_records += 1
                    record["risk_assessment"] = None
                    continue

                record["risk_assessment"] = assess_ipo_risk(
                    record
                )

                days = record.get("days_until_closing")

                if (
                    record.get("lifecycle_status") in {
                        "OPEN_BY_SCHEDULE",
                        "CLOSING_TODAY",
                    }
                    and days in {0, 1}
                ):

                    closing_soon.append({
                        "company_name": record.get(
                            "company_name"
                        ),
                        "category": record.get("category"),
                        "closing_date": record.get(
                            "closing_date"
                        ),
                        "days_until_closing": days,
                    })

    status = dataset.get("status", "unknown")

    if invalid_records and status == "success":
        status = "partial"

    report = {
        "report_id": uuid.uuid4().hex,
        "report_type": "DAILY_IPO_REPORT",
        "generated_at": now.isoformat(),
        "user_id": user_id,
        "status": status,
        "invalid_records": invalid_records,
        "preferences": context["preferences"],
        "watchlist": context["watchlist"],
        "closing_soon": closing_soon,
        "ipo_research": dataset,
        "disclaimer": (
            "GMP is unofficial. Market data may be delayed. "
            "Screening scores are preliminary and returns "
            "are not guaranteed."
        ),
    }

    user_directory = REPORT_DIR / user_id

    user_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    filename = (
        f"daily_report_{now:%Y-%m-%d}_"
        f"{report['report_id'][:8]}"
    )

    json_path = user_directory / f"{filename}.json"
    text_path = user_directory / f"{filename}.txt"

    atomic_write(
        json_path,
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            default=str,
        ),
    )

    lines = [
        "MARKETMIND AI - DAILY IPO REPORT",
        f"Generated at: {now.isoformat()}",
        f"Report status: {status}",
        f"Invalid records: {invalid_records}",
        "",
        "IPOs CLOSING TODAY OR TOMORROW",
    ]

    for item in closing_soon:

        lines.append(
            f"- {item['company_name']} | "
            f"{item['category']} | "
            f"Closing: {item['closing_date']}"
        )

    if not closing_soon:
        lines.append("No qualifying records available.")

    lines.append("")
    lines.append(render_ipo_report(dataset))

    atomic_write(
        text_path,
        "\n".join(lines),
    )

    return {
        "status": status,
        "report_id": report["report_id"],
        "generated_at": report["generated_at"],
        "report_path": str(json_path),
        "text_report_path": str(text_path),
        "closing_soon_count": len(closing_soon),
        "invalid_records": invalid_records,
        "ipo_records": dataset.get("returned_records", 0),
    }
