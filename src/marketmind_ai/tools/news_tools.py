from marketmind_ai.core.observability import track_operation
from marketmind_ai.core.resilience import resilient_provider
from marketmind_ai.core.cache_decorator import cached_provider

from datetime import datetime, timezone

from ddgs import DDGS


@track_operation("news_provider")
@cached_provider("news", ttl_seconds=900)
@resilient_provider("ddgs", min_interval=2, max_attempts=2)
def search_financial_news(query: str, max_results: int = 5) -> dict:
    """Search recent financial news and company announcements.

    Args:
        query: Company, IPO or financial market search query.
        max_results: Maximum number of news articles.
    """
    try:
        results = DDGS(timeout=15).news(
            query,
            region="in-en",
            timelimit="w",
            max_results=min(max_results, 10),
        )

        return {
            "query": query,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "articles": [
                {
                    "title": item.get("title"),
                    "description": item.get("body"),
                    "url": item.get("url"),
                    "source": item.get("source"),
                    "published_at": item.get("date"),
                }
                for item in results
            ],
        }

    except Exception as exc:
        return {"error": str(exc), "query": query}
