
import re
from datetime import datetime
from decimal import Decimal

from marketmind_ai.schemas.ipo import IPOData


SEGMENT_MAPPING = {
    "Equity": "MAINBOARD",
    "SME": "SME",
    "InvIT": "INVIT",
}


def parse_date(value):
    if not value:
        return None

    return datetime.strptime(
        value, "%d-%b-%Y"
    ).date()


def parse_decimal(value):
    if value is None or str(value).strip() in {
        "", "-", "NA", "N/A"
    }:
        return None

    return Decimal(str(value).replace(",", ""))


def parse_price_band(value):
    if not value:
        return None, None

    prices = re.findall(
        r"\d+(?:\.\d+)?",
        value.replace(",", "")
    )

    if len(prices) == 1:
        price = Decimal(prices[0])
        return price, price

    if len(prices) == 2:
        return Decimal(prices[0]), Decimal(prices[1])

    return None, None


def normalize_nse_ipos(response: dict) -> dict:
    if response.get("status") != "success":
        return {
            "status": "error",
            "ipos": [],
            "errors": [
                response.get("error", "Unknown error")
            ],
        }

    ipos = []
    errors = []

    for item in response.get("data", []):
        try:
            category = SEGMENT_MAPPING.get(
                item.get("segment")
            )

            if category is None:
                raise ValueError("Unsupported IPO segment")

            min_price, max_price = parse_price_band(
                item.get("issuePrice")
            )

            issue_size = parse_decimal(
                item.get("issueSize")
            )

            ipo = IPOData(
                company_name=item["companyName"],
                symbol=item.get("symbol"),
                category=category,
                exchange="NSE",
                issue_type=item.get("issueType"),
                issue_size_shares=(
                    int(issue_size)
                    if issue_size is not None
                    else None
                ),
                opening_date=parse_date(
                    item.get("issueStartDate")
                ),
                closing_date=parse_date(
                    item.get("issueEndDate")
                ),
                price_band_min=min_price,
                price_band_max=max_price,
                total_subscription=parse_decimal(
                    item.get("noOfTime")
                ),
                consolidated_subscription=parse_decimal(
                    item.get("noOfTotalMeantcons")
                ),
                exchange_status=item.get("status"),
                source_urls=[response["source"]],
                retrieved_at=response["retrieved_at"],
                verified=False,
            )

            ipos.append(ipo)

        except Exception as exc:
            errors.append({
                "company": item.get("companyName"),
                "error": str(exc),
            })

    return {
        "status": (
            "success" if not errors
            else "partial" if ipos
            else "error"
        ),
        "total": len(ipos),
        "ipos": ipos,
        "errors": errors,
    }
