import uuid

from sqlalchemy import update, func

from marketmind_ai.database.connection import get_db_session
from marketmind_ai.database.models import Alert

from marketmind_ai.services.alert_service import get_alerts
from marketmind_ai.services.alert_engine import evaluate_alert

from marketmind_ai.tools.stock_tools import get_stock_details

from marketmind_ai.services.ipo_research_service import (
    get_structured_ipo_data,
)

from marketmind_ai.core.observability import track_operation


def normalize_name(value):

    return " ".join(str(value or "").upper().split())


def fetch_alert_market_data(alert: dict) -> dict:

    alert_type = alert["alert_type"]
    symbol = alert["symbol"]

    if alert_type.startswith("STOCK_"):

        data = get_stock_details(symbol)

        if data.get("error"):
            return {}

        if data.get("currency") != "INR":
            return {}

        if normalize_name(data.get("symbol")) != symbol:
            return {}

        return {
            "current_price": data.get("current_price"),
            "source": data.get("source"),
            "market_timestamp": data.get("market_timestamp"),
        }

    if alert_type.startswith("IPO_"):

        result = get_structured_ipo_data(
            lifecycle="open",
            company_name=symbol,
            include_gmp=alert_type == "IPO_GMP_ABOVE",
        )

        matches = []

        for categories in result.get("ipos", {}).values():

            for records in categories.values():

                for record in records:

                    names = {
                        normalize_name(record.get("company_name")),
                        normalize_name(record.get("symbol")),
                    }

                    if symbol in names:
                        matches.append(record)

        if len(matches) != 1:
            return {}

        record = matches[0]

        if record.get("lifecycle_status") not in {
            "OPEN_BY_SCHEDULE",
            "CLOSING_TODAY",
        }:
            return {}

        metrics = record.get("financial_metrics") or {}

        gmp = None

        if record.get("gmp_status") in {"success", "partial"}:
            gmp = metrics.get("gmp_percentage")

        return {
            "gmp_percentage": gmp,
            "days_until_closing": record.get(
                "days_until_closing"
            ),
            "consolidated_subscription": record.get(
                "consolidated_subscription"
            ),
            "source_urls": record.get("source_urls", []),
            "as_of_date": result.get("as_of_date"),
        }

    return {}


def mark_alert_triggered(
    user_id: str,
    alert_id: str,
) -> bool:

    with get_db_session() as session:

        result = session.execute(
            update(Alert)
            .where(
                Alert.user_id == uuid.UUID(user_id),
                Alert.alert_id == uuid.UUID(alert_id),
                Alert.is_active.is_(True),
                Alert.last_triggered_at.is_(None),
            )
            .values(
                last_triggered_at=func.now(),
                is_active=False,
            )
        )

        return result.rowcount > 0


@track_operation("alert_monitoring")
def monitor_alerts(user_id: str) -> dict:

    alerts = get_alerts(
        user_id,
        active_only=True,
    )["alerts"]

    results = []
    triggered_count = 0
    errors = 0

    for alert in alerts:

        try:

            market_data = fetch_alert_market_data(alert)

            evaluation = evaluate_alert(
                alert,
                market_data,
            )

            evaluation["market_data"] = market_data
            evaluation["notification_generated"] = False

            if evaluation["triggered"]:

                marked = mark_alert_triggered(
                    user_id,
                    alert["alert_id"],
                )

                evaluation["notification_generated"] = marked

                if marked:
                    triggered_count += 1

            results.append(evaluation)

        except Exception as exc:

            errors += 1

            results.append({
                "alert_id": alert["alert_id"],
                "symbol": alert["symbol"],
                "status": "error",
                "error_type": type(exc).__name__,
                "triggered": False,
            })

    return {
        "status": "partial" if errors else "success",
        "checked_alerts": len(alerts),
        "triggered_alerts": triggered_count,
        "errors": errors,
        "results": results,
        "limitations": [
            "Market data may be delayed or cached.",
            "IPO GMP is unofficial.",
            "Closing dates do not confirm bidding availability.",
            "Triggered alerts are automatically deactivated.",
        ],
    }
