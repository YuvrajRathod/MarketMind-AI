import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
import pymupdf

from marketmind_ai.tools.prospectus_tools import is_trusted_domain

DOCUMENT_DIR = Path("data/documents/ipo")
MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_REDIRECTS = 5

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/pdf,*/*",
}


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def validate_url(url: str) -> None:
    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or not is_trusted_domain(url)
        or parsed.username
        or parsed.password
        or parsed.port not in {None, 443}
    ):
        raise ValueError("Untrusted document URL")


def download_pdf_once(url: str) -> tuple[bytes, str]:
    current_url = url

    with httpx.Client(
        headers=HEADERS,
        timeout=60,
        follow_redirects=False,
    ) as client:

        for _ in range(MAX_REDIRECTS + 1):

            validate_url(current_url)

            with client.stream("GET", current_url) as response:

                if response.is_redirect:
                    location = response.headers.get("location")

                    if not location:
                        raise ValueError("Invalid redirect")

                    current_url = urljoin(current_url, location)
                    continue

                response.raise_for_status()

                content = bytearray()

                for chunk in response.iter_bytes():
                    content.extend(chunk)

                    if len(content) > MAX_FILE_SIZE:
                        raise ValueError("PDF exceeds maximum file size")

                if not content.startswith(b"%PDF-"):
                    raise ValueError("Downloaded content is not a PDF")

                return bytes(content), current_url

    raise ValueError("Too many redirects")


def detect_document_type(text: str) -> str:

    headings = {
        "UPDATED DRAFT RED HERRING PROSPECTUS": "UDRHP",
        "DRAFT RED HERRING PROSPECTUS": "DRHP",
        "RED HERRING PROSPECTUS": "RHP",
        "DRAFT ABRIDGED PROSPECTUS": "DRAFT_ABRIDGED_PROSPECTUS",
        "ABRIDGED PROSPECTUS": "ABRIDGED_PROSPECTUS",
        "PROSPECTUS": "PROSPECTUS",
    }

    lines = [
        " ".join(line.upper().split())
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines[:30]:

        if line in headings:
            return headings[line]

    return "UNKNOWN"


def process_prospectus(company_name: str, url: str) -> dict:

    try:
        if not company_name.strip():
            raise ValueError("Company name is required")

        content, final_url = download_pdf(url)
        checksum = hashlib.sha256(content).hexdigest()

        pages = []

        with pymupdf.open(
            stream=content,
            filetype="pdf",
        ) as document:

            if document.needs_pass:
                raise ValueError("Password-protected PDF")

            if document.page_count == 0:
                raise ValueError("Empty PDF")

            cover_text = "\n".join(
                document[index].get_text()
                for index in range(min(2, document.page_count))
            )

            company_match = (
                normalize_text(company_name)
                in normalize_text(cover_text)
            )

            document_type = detect_document_type(
                document[0].get_text()
            )

            if not company_match:
                raise ValueError(
                    "Company identity could not be confirmed"
                )

            if document_type == "UNKNOWN":
                raise ValueError(
                    "Prospectus type could not be identified"
                )

            for index, page in enumerate(document):

                text = page.get_text().strip()

                pages.append({
                    "page_number": index + 1,
                    "text": text,
                    "character_count": len(text),
                })

        extracted_pages = sum(
            bool(page["text"]) for page in pages
        )

        if extracted_pages == 0:
            raise ValueError("No extractable PDF text")

        DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)

        slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            company_name.lower(),
        ).strip("-")

        filename = (
            f"{slug}_{document_type.lower()}"
            f"_{checksum[:12]}.pdf"
        )

        file_path = DOCUMENT_DIR / filename
        file_path.write_bytes(content)

        return {
            "status": (
                "success"
                if extracted_pages == len(pages)
                else "partial"
            ),
            "company_name": company_name,
            "document_type": document_type,
            "source_url": final_url,
            "file_path": str(file_path),
            "file_size_bytes": len(content),
            "sha256": checksum,
            "company_identity_match": company_match,
            "verification_status": "PRELIMINARY_CONTENT_CHECK",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "total_pages": len(pages),
            "extracted_pages": extracted_pages,
            "empty_pages": len(pages) - extracted_pages,
            "total_characters": sum(
                page["character_count"] for page in pages
            ),
            "pages": pages,
        }

    except Exception as exc:
        return {
            "status": "error",
            "company_name": company_name,
            "source_url": url,
            "error": str(exc),
        }


def download_pdf(url: str):

    import time
    import httpx

    max_attempts = 3

    for attempt in range(1, max_attempts + 1):

        try:

            return download_pdf_once(url)

        except (
            httpx.TransportError,
            httpx.HTTPStatusError,
        ) as exc:

            if isinstance(exc, httpx.HTTPStatusError):

                status = exc.response.status_code

                if status not in {
                    408, 429, 500, 502, 503, 504
                }:
                    raise

            if attempt == max_attempts:
                raise

            delay = 2 ** attempt

            print(
                f"PDF download attempt {attempt} failed. "
                f"Retrying in {delay} seconds..."
            )

            time.sleep(delay)
