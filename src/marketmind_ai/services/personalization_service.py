from marketmind_ai.services.memory_service import (
    get_all_preferences,
)

from marketmind_ai.services.watchlist_service import (
    get_watchlist,
)

from marketmind_ai.services.research_history_service import (
    get_research_history,
)

from marketmind_ai.core.observability import (
    track_operation,
)


@track_operation("personalization_context")
def build_personalized_context(
    user_id: str,
    history_limit: int = 5,
) -> dict:

    preferences = get_all_preferences(user_id)

    watchlist = get_watchlist(user_id)

    history = get_research_history(
        user_id=user_id,
        limit=max(1, min(history_limit, 10)),
    )

    return {
        "status": "success",
        "user_id": user_id,

        "preferences": preferences,

        "watchlist": {
            "total": watchlist["total"],
            "stocks": [
                item["symbol"]
                for item in watchlist["items"]
                if item["asset_type"] == "STOCK"
            ],
            "ipos": [
                item["symbol"]
                for item in watchlist["items"]
                if item["asset_type"] == "IPO"
            ],
        },

        "recent_research": [
            {
                "query": item["query"][:500],
                "research_type": item["research_type"],
                "status": item["status"],
                "created_at": item["created_at"],
            }
            for item in history["items"]
        ],
    }
