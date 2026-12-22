import uuid

from sqlalchemy import select, delete, func
from sqlalchemy.dialects.postgresql import insert

from marketmind_ai.database.connection import (
    get_db_session,
)

from marketmind_ai.database.models import (
    UserPreference,
)


def save_preference(
    user_id: str,
    key: str,
    value,
) -> dict:

    key = key.strip().lower()

    if not key or len(key) > 100:
        raise ValueError("Invalid preference key")

    with get_db_session() as session:

        statement = insert(UserPreference).values(
            user_id=uuid.UUID(user_id),
            preference_key=key,
            preference_value={"value": value},
        )

        statement = statement.on_conflict_do_update(
            constraint="uq_user_preference",
            set_={
                "preference_value": {
                    "value": value
                },
                "updated_at": func.now(),
            },
        )

        session.execute(statement)

    return {
        "status": "success",
        "key": key,
        "value": value,
    }


def get_preference(
    user_id: str,
    key: str,
    default=None,
):

    with get_db_session() as session:

        preference = session.execute(
            select(UserPreference).where(
                UserPreference.user_id
                == uuid.UUID(user_id),

                UserPreference.preference_key
                == key.strip().lower(),
            )
        ).scalar_one_or_none()

        if preference is None:
            return default

        return preference.preference_value["value"]


def get_all_preferences(user_id: str) -> dict:

    with get_db_session() as session:

        preferences = session.execute(
            select(UserPreference).where(
                UserPreference.user_id
                == uuid.UUID(user_id)
            )
        ).scalars().all()

        return {
            item.preference_key:
            item.preference_value["value"]
            for item in preferences
        }


def delete_preference(
    user_id: str,
    key: str,
) -> dict:

    with get_db_session() as session:

        result = session.execute(
            delete(UserPreference).where(
                UserPreference.user_id
                == uuid.UUID(user_id),

                UserPreference.preference_key
                == key.strip().lower(),
            )
        )

        deleted = result.rowcount > 0

    return {
        "status": (
            "success" if deleted else "not_found"
        ),
        "key": key,
        "deleted": deleted,
    }


def build_user_context(user_id: str) -> dict:

    return {
        "user_id": user_id,
        "preferences": get_all_preferences(user_id),
    }
