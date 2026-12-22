from decimal import Decimal, InvalidOperation


METRIC_MAPPING = {
    "STOCK_PRICE_ABOVE": "current_price",
    "STOCK_PRICE_BELOW": "current_price",
    "IPO_GMP_ABOVE": "gmp_percentage",
    "IPO_CLOSING_SOON": "days_until_closing",
    "IPO_SUBSCRIPTION_ABOVE": "consolidated_subscription",
}


def to_decimal(value):

    try:

        number = Decimal(str(value))

        return number if number.is_finite() else None

    except (InvalidOperation, ValueError, TypeError):

        return None


def evaluate_alert(
    alert: dict,
    market_data: dict,
) -> dict:

    alert_type = alert["alert_type"]

    result = {
        "alert_id": alert["alert_id"],
        "alert_type": alert_type,
        "symbol": alert["symbol"],
        "triggered": False,
    }

    if not alert.get("is_active"):

        return {
            **result,
            "status": "inactive",
        }

    metric = METRIC_MAPPING.get(alert_type)

    if not metric:

        return {
            **result,
            "status": "unsupported",
        }

    threshold = to_decimal(
        alert.get("condition", {}).get("threshold")
    )

    actual = to_decimal(market_data.get(metric))

    if threshold is None or actual is None:

        return {
            **result,
            "status": "insufficient_data",
            "metric": metric,
        }

    if alert_type == "STOCK_PRICE_BELOW":

        triggered = actual < threshold

    elif alert_type == "IPO_CLOSING_SOON":

        triggered = 0 <= actual <= threshold

    else:

        triggered = actual > threshold

    return {
        **result,
        "status": "evaluated",
        "metric": metric,
        "actual_value": str(actual),
        "threshold": str(threshold),
        "triggered": triggered,
    }
