
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

from marketmind_ai.tools.ipo_tools import search_ipo_data


def collect_ipo_data() -> dict:
    today = datetime.now(ZoneInfo("Asia/Kolkata"))

    date = today.strftime("%d %B %Y")
    month = today.strftime("%B %Y")

    queries = {
        "official_mainboard": (
            f"site:nseindia.com current IPO {month}"
        ),
        "official_sme": (
            f"site:bseindia.com SME IPO {month}"
        ),
        "ipo_calendar": (
            f"site:chittorgarh.com IPO calendar {month}"
        ),
        "gmp": (
            f"site:investorgain.com IPO GMP {date}"
        ),
        "subscription": (
            f"site:chittorgarh.com IPO subscription {date}"
        ),
    }

    results = {}

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            name: executor.submit(search_ipo_data, query, 5)
            for name, query in queries.items()
        }

        for name, future in futures.items():
            try:
                results[name] = future.result()
            except Exception as exc:
                results[name] = {"error": str(exc)}

    return {
        "retrieved_at": today.isoformat(),
        "data": results,
    }
