from decimal import Decimal, InvalidOperation


def safe_decimal(value):

    if value is None or isinstance(value, bool):
        return None

    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None

    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_ipo_record(record: dict) -> dict:

    errors = []
    warnings = []

    price_min = safe_decimal(record.get("price_band_min"))
    price_max = safe_decimal(record.get("price_band_max"))
    lot_size = safe_decimal(record.get("lot_size"))

    if price_min is not None and price_min <= 0:
        errors.append("Invalid lower price band")

    if price_max is not None and price_max <= 0:
        errors.append("Invalid upper price band")

    if (
        price_min is not None
        and price_max is not None
        and price_min > price_max
    ):
        errors.append("Price band order is invalid")

    if lot_size is not None:

        if lot_size <= 0 or lot_size != lot_size.to_integral_value():
            errors.append("Invalid lot size")

    metrics = record.get("financial_metrics") or {}

    gmp = safe_decimal(record.get("gmp"))
    gmp_pct = safe_decimal(metrics.get("gmp_percentage"))

    investment = safe_decimal(
        metrics.get("investment_per_lot")
    )

    expected_price = safe_decimal(
        metrics.get("expected_listing_price")
    )

    estimated_profit = safe_decimal(
        metrics.get("estimated_profit_per_lot")
    )

    if (
        price_max is not None
        and price_max > 0
        and lot_size is not None
        and investment is not None
    ):

        if abs(investment - price_max * lot_size) > Decimal("0.01"):
            errors.append("Investment per lot mismatch")

    if gmp is not None and price_max is not None and price_max > 0:

        if gmp_pct is not None:

            expected_pct = gmp / price_max * 100

            if abs(gmp_pct - expected_pct) > Decimal("0.02"):
                errors.append("GMP percentage mismatch")

        if expected_price is not None:

            if abs(expected_price - (price_max + gmp)) > Decimal("0.01"):
                errors.append("Expected listing price mismatch")

        if estimated_profit is not None and lot_size is not None:

            if abs(estimated_profit - gmp * lot_size) > Decimal("0.01"):
                errors.append("Estimated profit mismatch")

    elif any(
        value is not None
        for value in [gmp_pct, expected_price, estimated_profit]
    ):

        errors.append("GMP-derived metrics lack required inputs")

    if expected_price is not None and expected_price < 0:
        errors.append("Negative expected listing price")

    for field in [
        "retail_subscription",
        "nii_subscription",
        "qib_subscription",
        "total_subscription",
        "consolidated_subscription",
    ]:

        value = safe_decimal(record.get(field))

        if value is not None and value < 0:
            errors.append(f"Negative subscription: {field}")

    if gmp is None:
        warnings.append("GMP unavailable")

    if not record.get("source_urls"):
        warnings.append("Source URLs unavailable")

    if record.get("category") == "SME":
        warnings.append("SME liquidity and exit risk")

    if record.get("minimum_lots") is None:
        warnings.append("Minimum application lots unverified")

    return {
        "status": "invalid" if errors else "valid",
        "errors": errors,
        "warnings": warnings,
    }
