from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from marketmind_ai.database.connection import (
    get_db_session,
)

from marketmind_ai.database.models import User


def get_or_create_user(username: str) -> dict:

    username = username.strip().lower()

    if not username or len(username) > 100:
        raise ValueError("Invalid username")

    with get_db_session() as session:

        statement = (
            insert(User)
            .values(username=username)
            .on_conflict_do_nothing(
                index_elements=["username"]
            )
        )

        session.execute(statement)

        user = session.execute(
            select(User).where(
                User.username == username
            )
        ).scalar_one()

        return {
            "user_id": str(user.user_id),
            "username": user.username,
            "created_at": user.created_at.isoformat(),
        }


def get_user(username: str) -> dict | None:

    with get_db_session() as session:

        user = session.execute(
            select(User).where(
                User.username == username.strip().lower()
            )
        ).scalar_one_or_none()

        if user is None:
            return None

        return {
            "user_id": str(user.user_id),
            "username": user.username,
            "created_at": user.created_at.isoformat(),
        }
