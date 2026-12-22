
from datetime import datetime, timezone

import httpx


BSE_BASE_URL = "https://www.bseindia.com"

BSE_IPO_URL = (
    "https://api.bseindia.com/BseIndiaAPI/api/"
    "PublicIssue/w"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-IN,en;q=0.9",
    "Referer": f"{BSE_BASE_URL}/",
    "Origin": BSE_BASE_URL,
}


def fetch_bse_ipos() -> dict:

    try:
        with httpx.Client(
            headers=HEADERS,
            timeout=20,
            follow_redirects=True,
        ) as client:

            response = client.get(BSE_IPO_URL)
            response.raise_for_status()

            data = response.json()

            return {
                "status": "success",
                "source": BSE_IPO_URL,
                "retrieved_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "data": data,
            }

    except (httpx.HTTPError, ValueError) as exc:

        return {
            "status": "error",
            "source": BSE_IPO_URL,
            "error": str(exc),
        }
