from marketmind_ai.services.ipo_research_service import (
    get_structured_ipo_data,
)

from marketmind_ai.services.ipo_report_renderer import (
    render_ipo_report,
)

from marketmind_ai.services.daily_report_service import (
    generate_daily_report,
)

from marketmind_ai.services.personalized_research_service import (
    record_research_safely,
)

from marketmind_ai.core.observability import track_operation


@track_operation("structured_ipo_report")
def generate_ipo_report(
    lifecycle: str = "all",
    category: str = "all",
    company_name: str = "",
) -> dict:

    dataset = get_structured_ipo_data(
        lifecycle=lifecycle,
        category=category,
        company_name=company_name,
        include_gmp=True,
        include_fundamentals=True,
    )

    return {
        "status": dataset.get("status", "unavailable"),
        "report": render_ipo_report(dataset),
        "data": dataset,
    }


def handle_report_command(query: str, user: dict) -> bool:

    parts = query.strip().split(maxsplit=4)

    if not parts or parts[0].lower() != "report":
        return False

    if len(parts) >= 2 and parts[1].lower() == "daily":

        result = generate_daily_report(user["user_id"])

        print("Daily report status:", result["status"])
        print("Report saved:", result["report_path"])

        return True

    if len(parts) >= 2 and parts[1].lower() == "ipo":

        lifecycle = parts[2].lower() if len(parts) > 2 else "open"
        category = parts[3].lower() if len(parts) > 3 else "all"
        company_name = parts[4] if len(parts) > 4 else ""

        if lifecycle not in {
            "all", "open", "upcoming", "recently_closed"
        }:
            print("Invalid lifecycle filter")
            return True

        if category not in {
            "all", "mainboard", "sme", "invit"
        }:
            print("Invalid category filter")
            return True

        result = generate_ipo_report(
            lifecycle=lifecycle,
            category=category,
            company_name=company_name,
        )

        print(result["report"])

        status = result["status"]

        if status not in {
            "success", "partial", "error", "unavailable"
        }:
            status = "completed"

        record_research_safely(
            user_id=user["user_id"],
            query=query,
            response={
                "answer": result["report"],
            },
            status=status,
        )

        return True

    print("""
Financial Report Commands
-------------------------
report ipo
report ipo open mainboard
report ipo open sme
report ipo upcoming all
report ipo recently_closed all
report ipo all all
report ipo open mainboard <company name>
report daily
""")

    return True
