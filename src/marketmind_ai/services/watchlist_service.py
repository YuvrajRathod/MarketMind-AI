import uuid

from sqlalchemy import select, delete
from sqlalchemy.dialects.postgresql import insert

from marketmind_ai.database.connection import (
    get_db_session,
)

from marketmind_ai.database.models import Watchlist


def normalize_asset(symbol: str, asset_type: str):

    asset_type = asset_type.strip().upper()
    symbol = " ".join(symbol.strip().upper().split())

    if asset_type not in {"STOCK", "IPO"}:
        raise ValueError("Asset type must be STOCK or IPO")

    if not symbol or len(symbol) > 200:
        raise ValueError("Invalid asset symbol")

    return symbol, asset_type


def serialize_watchlist(item: Watchlist) -> dict:

    return {
        "watchlist_id": str(item.watchlist_id),
        "symbol": item.symbol,
        "asset_type": item.asset_type,
        "company_name": item.company_name,
        "notes": item.notes,
        "created_at": item.created_at.isoformat(),
    }


def add_to_watchlist(
    user_id: str,
    symbol: str,
    asset_type: str = "STOCK",
    company_name: str | None = None,
    notes: str | None = None,
) -> dict:

    symbol, asset_type = normalize_asset(
        symbol, asset_type
    )

    with get_db_session() as session:

        statement = (
            insert(Watchlist)
            .values(
                user_id=uuid.UUID(user_id),
                symbol=symbol,
                asset_type=asset_type,
                company_name=company_name,
                notes=notes,
            )
            .on_conflict_do_nothing(
                constraint="uq_watchlist_asset"
            )
            .returning(Watchlist.watchlist_id)
        )

        inserted_id = session.execute(
            statement
        ).scalar_one_or_none()

        item = session.execute(
            select(Watchlist).where(
                Watchlist.user_id == uuid.UUID(user_id),
                Watchlist.symbol == symbol,
                Watchlist.asset_type == asset_type,
            )
        ).scalar_one()

        return {
            "status": (
                "success"
                if inserted_id is not None
                else "already_exists"
            ),
            "item": serialize_watchlist(item),
        }


def get_watchlist(
    user_id: str,
    asset_type: str = "ALL",
) -> dict:

    asset_type = asset_type.strip().upper()

    if asset_type not in {"ALL", "STOCK", "IPO"}:
        raise ValueError("Invalid asset type")

    with get_db_session() as session:

        statement = select(Watchlist).where(
            Watchlist.user_id == uuid.UUID(user_id)
        )

        if asset_type != "ALL":

            statement = statement.where(
                Watchlist.asset_type == asset_type
            )

        statement = statement.order_by(
            Watchlist.created_at.desc(),
            Watchlist.watchlist_id,
        )

        items = session.execute(
            statement
        ).scalars().all()

        return {
            "status": "success",
            "total": len(items),
            "items": [
                serialize_watchlist(item)
                for item in items
            ],
        }


def remove_from_watchlist(
    user_id: str,
    symbol: str,
    asset_type: str = "STOCK",
) -> dict:

    symbol, asset_type = normalize_asset(
        symbol, asset_type
    )

    with get_db_session() as session:

        result = session.execute(
            delete(Watchlist).where(
                Watchlist.user_id == uuid.UUID(user_id),
                Watchlist.symbol == symbol,
                Watchlist.asset_type == asset_type,
            )
        )

        deleted = result.rowcount > 0

    return {
        "status": (
            "success" if deleted else "not_found"
        ),
        "symbol": symbol,
        "asset_type": asset_type,
        "deleted": deleted,
    }
