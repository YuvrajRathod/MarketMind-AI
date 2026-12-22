from marketmind_ai.core.observability import track_operation
from marketmind_ai.core.resilience import resilient_provider
from marketmind_ai.core.cache_decorator import cached_provider
from datetime import datetime, timezone
from urllib.parse import urlparse

from ddgs import DDGS


TRUSTED_DOMAINS = {
    "sebi.gov.in",
    "nseindia.com",
    "nsearchives.nseindia.com",
    "bseindia.com",
}


def is_trusted_domain(url: str) -> bool:

    hostname = urlparse(url).hostname or ""

    return any(
        hostname == domain
        or hostname.endswith("." + domain)
        for domain in TRUSTED_DOMAINS
    )


@track_operation("prospectus_discovery")
@cached_provider("prospectus_discovery", ttl_seconds=86400)
@resilient_provider("ddgs", min_interval=2, max_attempts=2)
def discover_prospectus(
    company_name: str,
    max_results: int = 5,
) -> dict:

    company_name = company_name.strip()

    if not company_name:
        return {
            "status": "error",
            "error": "Company name is required",
        }

    max_results = max(1, min(max_results, 10))

    queries = [
        f'"{company_name}" red herring prospectus site:sebi.gov.in',
        f'"{company_name}" RHP DRHP site:nseindia.com',
        f'"{company_name}" prospectus site:bseindia.com',
    ]

    documents = []
    errors = []
    seen_urls = set()

    for query in queries:

        try:

            results = DDGS(timeout=15).text(
                query,
                region="in-en",
                max_results=max_results,
            )

            for item in results:

                url = item.get("href", "")
                title = item.get("title", "")
                description = item.get("body", "")

                if not url or url in seen_urls:
                    continue

                if not is_trusted_domain(url):
                    continue

                if urlparse(url).scheme != "https":
                    continue

                content = (title + " " + description).lower()

                if (
                    "draft red herring prospectus" in content
                    or "drhp" in content
                ):
                    document_type = "DRHP"

                elif (
                    "red herring prospectus" in content
                    or "rhp" in content
                ):
                    document_type = "RHP"

                elif "prospectus" in content:
                    document_type = "PROSPECTUS"

                else:
                    continue

                seen_urls.add(url)

                documents.append({
                    "title": title,
                    "url": url,
                    "document_type": document_type,
                    "source_domain": urlparse(url).hostname,
                    "description": description,
                    "is_direct_pdf": (
                        urlparse(url).path.lower().endswith(".pdf")
                    ),
                    "verification_status": "CANDIDATE_NOT_VERIFIED",
                })

        except Exception as exc:

            errors.append({
                "query": query,
                "error": str(exc),
            })

    priority = {
        "RHP": 0,
        "PROSPECTUS": 1,
        "DRHP": 2,
    }

    documents.sort(
        key=lambda item: (
            priority.get(item["document_type"], 3),
            not item["is_direct_pdf"],
        )
    )

    return {
        "status": (
            "partial" if documents and errors
            else "success" if documents
            else "unavailable"
        ),
        "company_name": company_name,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "total_documents": len(documents),
        "documents": documents,
        "errors": errors,
        "limitations": [
            "Search results are candidate documents.",
            "Company identity and document dates require verification.",
            "RHP and DRHP classification requires content verification.",
            "Official domain does not guarantee document relevance.",
        ],
    }
