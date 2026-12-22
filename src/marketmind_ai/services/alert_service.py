import uuid
import math

from sqlalchemy import select, update

from marketmind_ai.database.connection import get_db_session
from marketmind_ai.database.models import Alert


SUPPORTED_ALERT_TYPES = {
    "STOCK_PRICE_ABOVE",
    "STOCK_PRICE_BELOW",
    "IPO_GMP_ABOVE",
    "IPO_CLOSING_SOON",
    "IPO_SUBSCRIPTION_ABOVE",
}


def serialize_alert(item: Alert) -> dict:

    return {
        "alert_id": str(item.alert_id),
        "alert_type": item.alert_type,
        "symbol": item.symbol,
        "condition": item.condition,
        "is_active": item.is_active,
        "last_triggered_at": (
            item.last_triggered_at.isoformat()
            if item.last_triggered_at else None
        ),
        "created_at": item.created_at.isoformat(),
    }


def create_alert(
    user_id: str,
    alert_type: str,
    symbol: str,
    threshold: float,
) -> dict:

    alert_type = alert_type.strip().upper()
    symbol = " ".join(symbol.strip().upper().split())
    threshold = float(threshold)

    if alert_type not in SUPPORTED_ALERT_TYPES:
        raise ValueError("Unsupported alert type")

    if not symbol or len(symbol) > 200:
        raise ValueError("Invalid asset symbol")

    if not math.isfinite(threshold):
        raise ValueError("Threshold must be finite")

    if alert_type == "IPO_CLOSING_SOON":

        if threshold < 0 or not threshold.is_integer():
            raise ValueError("Expected non-negative whole days")

    elif alert_type != "IPO_GMP_ABOVE" and threshold <= 0:

        raise ValueError("Threshold must be positive")

    with get_db_session() as session:

        alert = Alert(
            user_id=uuid.UUID(user_id),
            alert_type=alert_type,
            symbol=symbol,
            condition={"threshold": threshold},
            is_active=True,
        )

        session.add(alert)
        session.flush()
        session.refresh(alert)

        return {
            "status": "success",
            "alert": serialize_alert(alert),
        }


def get_alerts(
    user_id: str,
    active_only: bool = False,
) -> dict:

    with get_db_session() as session:

        statement = select(Alert).where(
            Alert.user_id == uuid.UUID(user_id)
        )

        if active_only:

            statement = statement.where(
                Alert.is_active.is_(True)
            )

        statement = statement.order_by(
            Alert.created_at.desc(),
            Alert.alert_id,
        )

        alerts = session.execute(
            statement
        ).scalars().all()

        return {
            "status": "success",
            "total": len(alerts),
            "alerts": [
                serialize_alert(item)
                for item in alerts
            ],
        }


def deactivate_alert(
    user_id: str,
    alert_id: str,
) -> dict:

    with get_db_session() as session:

        result = session.execute(
            update(Alert)
            .where(
                Alert.user_id == uuid.UUID(user_id),
                Alert.alert_id == uuid.UUID(alert_id),
                Alert.is_active.is_(True),
            )
            .values(is_active=False)
        )

        changed = result.rowcount > 0

    return {
        "status": "success" if changed else "not_found",
        "deactivated": changed,
    }
