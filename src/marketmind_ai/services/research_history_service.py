import uuid

from sqlalchemy import select, delete

from marketmind_ai.database.connection import (
    get_db_session,
)

from marketmind_ai.database.models import ResearchHistory


def serialize_research(item: ResearchHistory) -> dict:

    return {
        "research_id": str(item.research_id),
        "query": item.query,
        "response": item.response,
        "research_type": item.research_type,
        "status": item.status,
        "created_at": item.created_at.isoformat(),
    }


def save_research(
    user_id: str,
    query: str,
    response: dict | None,
    research_type: str = "GENERAL",
    status: str = "completed",
) -> dict:

    query = query.strip()
    research_type = research_type.strip().upper()
    status = status.strip().lower()

    if not query:
        raise ValueError("Research query cannot be empty")

    if not research_type or len(research_type) > 50:
        raise ValueError("Invalid research type")

    if status not in {
        "completed", "success", "partial", "error", "unavailable"
    }:
        raise ValueError("Invalid research status")

    if response is not None and not isinstance(response, dict):
        raise ValueError("Response must be a dictionary")

    with get_db_session() as session:

        item = ResearchHistory(
            user_id=uuid.UUID(user_id),
            query=query,
            response=response,
            research_type=research_type,
            status=status,
        )

        session.add(item)
        session.flush()
        session.refresh(item)

        return serialize_research(item)


def get_research_history(
    user_id: str,
    research_type: str = "ALL",
    limit: int = 10,
    offset: int = 0,
) -> dict:

    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    research_type = research_type.strip().upper()

    with get_db_session() as session:

        statement = select(ResearchHistory).where(
            ResearchHistory.user_id == uuid.UUID(user_id)
        )

        if research_type != "ALL":

            statement = statement.where(
                ResearchHistory.research_type == research_type
            )

        statement = (
            statement.order_by(
                ResearchHistory.created_at.desc(),
                ResearchHistory.research_id.desc(),
            )
            .offset(offset)
            .limit(limit + 1)
        )

        items = session.execute(
            statement
        ).scalars().all()

        has_more = len(items) > limit
        items = items[:limit]

        return {
            "status": "success",
            "returned_records": len(items),
            "offset": offset,
            "has_more": has_more,
            "next_offset": (
                offset + limit if has_more else None
            ),
            "items": [
                serialize_research(item)
                for item in items
            ],
        }


def delete_research(
    user_id: str,
    research_id: str,
) -> dict:

    with get_db_session() as session:

        result = session.execute(
            delete(ResearchHistory).where(
                ResearchHistory.user_id == uuid.UUID(user_id),
                ResearchHistory.research_id == uuid.UUID(research_id),
            )
        )

        deleted = result.rowcount > 0

    return {
        "status": "success" if deleted else "not_found",
        "deleted": deleted,
    }
