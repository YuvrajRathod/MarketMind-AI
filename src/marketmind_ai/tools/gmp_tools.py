from marketmind_ai.core.observability import track_operation
from marketmind_ai.core.resilience import resilient_provider
from marketmind_ai.core.cache_decorator import cached_provider

from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup


GMP_URL = "https://www.investorgain.com/report/live-ipo-gmp/331/"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml",
}


@track_operation("investorgain_provider")
@cached_provider("gmp", ttl_seconds=300)
@resilient_provider("investorgain", min_interval=2, max_attempts=2)
def fetch_gmp_data() -> dict:

    try:
        response = httpx.get(
            GMP_URL,
            headers=HEADERS,
            timeout=20,
            follow_redirects=True,
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        tables = []

        for table in soup.find_all("table"):

            rows = []

            for row in table.find_all("tr"):

                cells = [
                    cell.get_text(" ", strip=True)
                    for cell in row.find_all(["th", "td"])
                ]

                if cells:
                    rows.append(cells)

            if rows:
                tables.append(rows)

        return {
            "status": "success" if tables else "unavailable",
            "source": str(response.url),
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_tables": len(tables),
            "tables": tables,
        }

    except Exception as exc:
        return {
            "status": "error",
            "source": GMP_URL,
            "error": str(exc),
        }
