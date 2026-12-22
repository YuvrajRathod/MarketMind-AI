
from datetime import datetime, timezone

from ddgs import DDGS


def search_ipo_data(query: str, max_results: int = 8) -> dict:
    """Search Indian IPO information, GMP, subscription,
    allotment, listing dates and company fundamentals.
    """
    try:
        results = DDGS(timeout=15).text(
            query,
            region="in-en",
            max_results=min(max_results, 10),
        )

        return {
            "query": query,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "results": [
                {
                    "title": item.get("title"),
                    "description": item.get("body"),
                    "url": item.get("href"),
                }
                for item in results
            ],
        }

    except Exception as exc:
        return {
            "query": query,
            "error": str(exc),
        }
