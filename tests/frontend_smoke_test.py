import sys
from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "frontend"))

BASE_URL = "http://127.0.0.1:8000"

PAGES = [
    "Dashboard",
    "AI Research",
    "IPO Research",
    "Stock Research",
    "Financial News",
    "Prospectus RAG",
    "Watchlist",
    "Alerts",
    "Daily Reports",
    "Research History",
    "Settings",
]


def main():

    print("\n=== BACKEND VALIDATION ===\n")

    with httpx.Client(timeout=15) as client:

        health = client.get(f"{BASE_URL}/health")
        health.raise_for_status()

        assert health.json()["status"] == "healthy"

        print("FastAPI health: PASS")

        ready = client.get(f"{BASE_URL}/ready")
        ready.raise_for_status()

        assert ready.json()["status"] == "ready"

        print("PostgreSQL readiness: PASS")

        schema = client.get(f"{BASE_URL}/openapi.json")
        schema.raise_for_status()

        operations = sum(
            method in {
                "get", "post", "put", "delete", "patch"
            }
            for path in schema.json()["paths"].values()
            for method in path
        )

        assert operations == 24

        print(f"REST endpoints: {operations}/24 PASS")

    print("\n=== FRONTEND VALIDATION ===\n")

    app = AppTest.from_file(
        str(ROOT / "frontend" / "app.py"),
        default_timeout=60,
    )

    app.run()

    failures = []

    for page in PAGES:

        try:

            app.sidebar.radio[0].set_value(page).run()

            exceptions = [
                str(item.message)
                for item in app.exception
            ]

            errors = [
                str(item.value)
                for item in app.error
            ]

            if exceptions or errors:

                raise RuntimeError(
                    "; ".join(exceptions + errors)
                )

            print(f"{page}: PASS")

        except Exception as exc:

            failures.append(page)

            print(f"{page}: FAIL — {exc}")

    print("\n=== FINAL SUMMARY ===\n")

    print(f"Frontend modules passed: {len(PAGES) - len(failures)}/11")
    print(f"Frontend modules failed: {len(failures)}")
    print("Financial research submissions: 0")
    print("LLM calls: 0")

    if failures:

        print("Failed modules:", ", ".join(failures))
        sys.exit(1)

    print("\nFrontend smoke testing: PASS")


if __name__ == "__main__":

    main()
