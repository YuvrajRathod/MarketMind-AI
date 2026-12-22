
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo


def parse_numeric(value):

    if value is None:
        return None

    value = str(value).strip()

    if value.upper() in {"", "-", "—", "NA", "N/A"}:
        return None

    value = (
        value.replace("₹", "")
        .replace(",", "")
        .replace("×", "")
        .replace("%", "")
        .strip()
    )

    try:
        number = Decimal(value)

        return number if number.is_finite() else None

    except InvalidOperation:
        return None


def normalize_gmp_details(response: dict) -> dict:

    if response.get("status") != "success":
        return {
            "status": "unavailable",
            "source": response.get("source"),
            "error": response.get("error"),
        }

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    history = []
    tracker_quotes = []
    subscriptions = {}
    errors = []

    for table in response.get("tables", []):

        if not table:
            continue

        headers = [
            str(header).strip().lower()
            for header in table[0]
        ]

        for row in table[1:]:

            if len(row) != len(headers):
                continue

            item = dict(zip(headers, row))

            try:

                # Historical GMP
                if {"date", "median"}.issubset(headers):

                    gmp = parse_numeric(item["median"])

                    if gmp is None:
                        continue

                    quote_date = date.fromisoformat(
                        item["date"]
                    )

                    if quote_date > today:
                        continue

                    tracker_count = parse_numeric(
                        item.get("trackers")
                    )

                    history.append({
                        "date": quote_date.isoformat(),
                        "gmp": gmp,
                        "range": item.get("range"),
                        "tracker_count": (
                            int(tracker_count)
                            if tracker_count is not None
                            else None
                        ),
                    })

                # Individual tracker quotes
                elif {"tracker", "quote"}.issubset(headers):

                    quote = parse_numeric(item["quote"])

                    if quote is not None:

                        tracker_quotes.append({
                            "tracker": item["tracker"],
                            "gmp": quote,
                        })

                # Category-wise subscriptions
                elif {
                    "category",
                    "times subscribed",
                }.issubset(headers):

                    category = item["category"].lower()

                    ratio = parse_numeric(
                        item["times subscribed"]
                    )

                    if ratio is None or ratio < 0:
                        continue

                    if "small nii" in category:
                        key = "small_nii"

                    elif "big nii" in category:
                        key = "big_nii"

                    elif "qib" in category:
                        key = "qib"

                    elif "nii" in category:
                        key = "nii"

                    elif "retail" in category:
                        key = "retail"

                    elif category == "total":
                        key = "total"

                    else:
                        continue

                    subscriptions[key] = ratio

            except (ValueError, TypeError) as exc:

                errors.append({
                    "row": row,
                    "error": str(exc),
                })

    # Sort GMP history by date
    history.sort(
        key=lambda item: item["date"],
        reverse=True,
    )

    latest = history[0] if history else None

    # Last seven calendar days
    cutoff = today - timedelta(days=6)

    seven_day_history = [
        item for item in history
        if date.fromisoformat(item["date"]) >= cutoff
    ]

    return {
        "status": (
            "partial" if latest and errors
            else "success" if latest
            else "unavailable"
        ),

        "source": response.get("source"),
        "retrieved_at": response.get("retrieved_at"),

        "latest_gmp": (
            latest["gmp"] if latest else None
        ),

        "gmp_date": (
            latest["date"] if latest else None
        ),

        "gmp_age_days": (
            (today - date.fromisoformat(
                latest["date"]
            )).days
            if latest else None
        ),

        "gmp_range": (
            latest["range"] if latest else None
        ),

        "tracker_count": (
            latest["tracker_count"] if latest else None
        ),

        "seven_day_history": seven_day_history,

        "tracker_quotes": tracker_quotes,

        "subscriptions": subscriptions,

        "errors": errors,
    }
