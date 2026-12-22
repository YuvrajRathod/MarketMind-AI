from marketmind_ai.core.observability import track_operation
from marketmind_ai.core.resilience import resilient_provider
from marketmind_ai.core.cache_decorator import cached_provider

from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from marketmind_ai.tools.gmp_tools import HEADERS


@track_operation("gmptoday_provider")
@cached_provider("gmp", ttl_seconds=300)
@resilient_provider("gmptoday", min_interval=2, max_attempts=2)
def fetch_ipo_gmp_details(url: str) -> dict:

    try:

        response = httpx.get(
            url,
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

            "title": (
                soup.title.get_text(strip=True)
                if soup.title
                else None
            ),

            "total_tables": len(tables),

            "tables": tables,
        }

    except (httpx.HTTPError, ValueError) as exc:

        return {
            "status": "error",
            "source": url,
            "error": str(exc),
        }
