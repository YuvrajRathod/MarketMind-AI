
from datetime import date, datetime, timedelta


def parse_ipo_date(
    value: str | None,
    reference_date: date,
) -> date | None:

    if not value:
        return None

    value = value.strip()

    if value.upper() in {"-", "NA", "N/A", "TBA", "TBD"}:
        return None

    # Dates containing an explicit year
    for fmt in (
        "%d-%b-%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%d %b %Y",
    ):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    # Dates without an explicit year
    candidates = []

    for year in (
        reference_date.year - 1,
        reference_date.year,
        reference_date.year + 1,
    ):
        try:
            parsed = datetime.strptime(
                f"{value}-{year}",
                "%d-%b-%Y",
            ).date()

            candidates.append(parsed)

        except ValueError:
            continue

    if not candidates:
        return None

    return min(
        candidates,
        key=lambda candidate: abs(
            (candidate - reference_date).days
        ),
    )


def get_ipo_lifecycle_status(
    today: date,
    opening_date: date | None,
    closing_date: date | None,
    allotment_date: date | None = None,
    listing_date: date | None = None,
) -> str:

    if not opening_date or not closing_date:
        return "UNKNOWN"

    if closing_date < opening_date:
        return "INVALID_DATE_RANGE"

    if allotment_date and allotment_date < closing_date:
        return "INVALID_DATE_RANGE"

    if listing_date and listing_date < (
        allotment_date or closing_date
    ):
        return "INVALID_DATE_RANGE"

    if today < opening_date:

        if opening_date <= today + timedelta(days=30):
            return "UPCOMING"

        return "FUTURE"

    if today == closing_date:
        return "CLOSING_TODAY"

    if today < closing_date:
        return "OPEN_BY_SCHEDULE"

    if listing_date and today >= listing_date:
        return "LISTING_DATE_REACHED"

    if allotment_date and today < allotment_date:
        return "AWAITING_ALLOTMENT_BY_SCHEDULE"

    if allotment_date and today == allotment_date:
        return "ALLOTMENT_SCHEDULED_TODAY"

    if listing_date and today < listing_date:
        return "AWAITING_LISTING_BY_SCHEDULE"

    return "CLOSED"
