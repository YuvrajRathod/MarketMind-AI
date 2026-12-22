
import re
from decimal import Decimal, InvalidOperation


def parse_number(value):
    if not value:
        return None

    value = str(value).strip()

    if value in {"-", "N/A", "NA"}:
        return None

    value = (
        value.replace(",", "")
        .replace("₹", "")
        .strip()
    )

    try:
        number = Decimal(value)
        return number if number.is_finite() else None

    except InvalidOperation:
        return None


def parse_company_name(value):

    name = re.split(
        r"\s+(?:NSE SME|BSE SME|InvIT IPO|IPO)(?:\s|$)",
        value,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]

    return name.strip()


def get_category(value):

    value = value.upper()

    if "INVIT" in value:
        return "INVIT"

    if "SME" in value:
        return "SME"

    if "IPO" in value:
        return "MAINBOARD"

    return "UNKNOWN"


def get_exchange(value):

    value = value.upper()

    if "NSE SME" in value:
        return "NSE"

    if "BSE SME" in value:
        return "BSE"

    return None


def normalize_gmp_data(response: dict) -> dict:

    records = []
    errors = []

    if response.get("status") != "success":
        return {
            "status": "error",
            "records": [],
            "errors": [
                response.get("error", "Data unavailable")
            ],
        }

    for table in response.get("tables", []):

        if not table:
            continue

        headers = [
            re.sub(r"[▲▼]", "", header).strip()
            for header in table[0]
        ]

        required = {"Name", "Lot", "Open", "Close"}

        if not required.issubset(headers):
            continue

        for row in table[1:]:

            try:
                if len(row) != len(headers):
                    raise ValueError("Column count mismatch")

                item = dict(zip(headers, row))

                raw_name = item.get("Name", "")

                # Skip empty names and repeated header rows
                if not raw_name or raw_name.strip().lower() == "name":
                    continue

                lot = parse_number(item.get("Lot"))

                if lot is not None:
                    if lot <= 0 or lot != lot.to_integral_value():
                        raise ValueError("Invalid lot size")

                record = {
                    "company_name": parse_company_name(raw_name),
                    "raw_company_name": raw_name,

                    "category": get_category(raw_name),
                    "exchange": get_exchange(raw_name),

                    "issue_price": parse_number(
                        item.get("Price (₹)")
                    ),

                    "lot_size": (
                        int(lot) if lot is not None else None
                    ),

                    "issue_size_raw": item.get("IPO Size"),
                    "subscription_raw": item.get("Sub"),

                    "opening_date_raw": item.get("Open"),
                    "closing_date_raw": item.get("Close"),
                    "allotment_date_raw": item.get("BoA Dt"),
                    "listing_date_raw": item.get("Listing"),

                    "updated_at_raw": item.get("Updated-On"),

                    "gmp": None,
                    "gmp_updated_at": None,

                    "source": response.get("source"),
                    "retrieved_at": response.get("retrieved_at"),
                }

                records.append(record)

            except Exception as exc:
                errors.append({
                    "row": row,
                    "error": str(exc),
                })

    return {
        "status": (
            "partial" if records and errors
            else "success" if records
            else "unavailable"
        ),
        "total": len(records),
        "records": records,
        "errors": errors,
    }
