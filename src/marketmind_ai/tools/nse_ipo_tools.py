from marketmind_ai.core.observability import track_operation
from marketmind_ai.core.resilience import resilient_provider
from marketmind_ai.core.cache_decorator import cached_provider

from datetime import datetime, timezone

import httpx


NSE_BASE_URL = "https://www.nseindia.com"
NSE_IPO_URL = f"{NSE_BASE_URL}/api/ipo-current-issue"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json, text/html, */*",
    "Accept-Language": "en-IN,en;q=0.9",
    "Referer": f"{NSE_BASE_URL}/",
}


@track_operation("nse_ipo_provider")
@cached_provider("ipo", ttl_seconds=300)
@resilient_provider("nse", min_interval=2, max_attempts=2)
def fetch_nse_ipos() -> dict:
    try:
        with httpx.Client(
            headers=HEADERS,
            timeout=20,
            follow_redirects=True,
        ) as client:

            client.get(NSE_BASE_URL)

            response = client.get(NSE_IPO_URL)
            response.raise_for_status()

            data = response.json()

            return {
                "status": "success",
                "source": NSE_IPO_URL,
                "retrieved_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "data": data,
            }

    except (httpx.HTTPError, ValueError) as exc:
        return {
            "status": "error",
            "source": NSE_IPO_URL,
            "error": str(exc),
        }
