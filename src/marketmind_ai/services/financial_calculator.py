
from decimal import Decimal

from marketmind_ai.schemas.ipo import IPOData


def calculate_ipo_metrics(ipo: IPOData) -> dict:
    price = ipo.price_band_max
    lot_size = ipo.lot_size
    gmp = ipo.gmp

    result = {
        "minimum_investment": None,
        "investment_per_lot": None,
        "gmp_percentage": None,
        "expected_listing_price": None,
        "estimated_profit_per_lot": None,
        "estimated_return_percentage": None,
    }

    if price is None:
        return result

    if lot_size is not None:
        result["investment_per_lot"] = price * lot_size

        if ipo.minimum_lots is not None:
            result["minimum_investment"] = (
                price * lot_size * ipo.minimum_lots
            )

    if gmp is not None:
        percentage = round(
            (gmp / price) * Decimal("100"), 2
        )

        result["gmp_percentage"] = percentage
        result["expected_listing_price"] = price + gmp
        result["estimated_return_percentage"] = percentage

        if lot_size is not None:
            result["estimated_profit_per_lot"] = (
                gmp * lot_size
            )

    return result
