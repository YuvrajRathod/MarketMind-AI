import hashlib
import json
import re

from pathlib import Path
from datetime import datetime, timezone

import pymupdf

from marketmind_ai.services.prospectus_service import (
    detect_document_type,
    normalize_text,
)


OUTPUT_DIR = Path("data/processed/ipo")

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def clean_text(text: str) -> str:

    text = text.replace("\x00", "")

    text = re.sub(r"[ \t]+", " ", text)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:

    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk configuration")

    text = clean_text(text)

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        if end < len(text):

            boundary = text.rfind(
                "\n",
                start + chunk_size // 2,
                end,
            )

            if boundary == -1:

                boundary = text.rfind(
                    " ",
                    start + chunk_size // 2,
                    end,
                )

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(start + 1, end - overlap)

    return chunks


def process_document_chunks(
    file_path: str,
    company_name: str,
    source_url: str,
) -> dict:

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(path)

    checksum = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    processed_at = datetime.now(
        timezone.utc
    ).isoformat()

    chunks = []
    processed_pages = 0

    with pymupdf.open(path) as document:

        if document.needs_pass or document.page_count == 0:
            raise ValueError("Invalid or protected PDF")

        total_pages = document.page_count

        cover_text = "\n".join(
            document[index].get_text()
            for index in range(min(2, total_pages))
        )

        if (
            not company_name.strip()
            or normalize_text(company_name)
            not in normalize_text(cover_text)
        ):
            raise ValueError("Company identity mismatch")

        document_type = detect_document_type(
            document[0].get_text()
        )

        if document_type not in {"RHP", "DRHP", "UDRHP"}:
            raise ValueError(
                f"Unsupported document type: {document_type}"
            )

        for page_index, page in enumerate(document):

            page_chunks = split_text(page.get_text())

            if not page_chunks:
                continue

            processed_pages += 1

            for chunk_index, text in enumerate(page_chunks):

                page_number = page_index + 1

                identity = (
                    f"{checksum}:"
                    f"{page_number}:"
                    f"{chunk_index}:"
                    f"{CHUNK_SIZE}:"
                    f"{CHUNK_OVERLAP}:v1"
                )

                chunk_id = hashlib.sha256(
                    identity.encode("utf-8")
                ).hexdigest()

                chunks.append({
                    "chunk_id": chunk_id,
                    "text": text,
                    "metadata": {
                        "company_name": company_name,
                        "document_type": document_type,
                        "document_id": checksum,
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                        "source_url": source_url,
                        "file_name": path.name,
                        "character_count": len(text),
                        "processed_at": processed_at,
                        "verification_status": (
                            "PRELIMINARY_CONTENT_CHECK"
                        ),
                    },
                })

    if not chunks:
        raise ValueError("No document chunks generated")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / (
        f"{path.stem}_chunks.jsonl"
    )

    with output_path.open("w", encoding="utf-8") as file:

        for chunk in chunks:

            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    return {
        "status": (
            "success"
            if processed_pages == total_pages
            else "partial"
        ),
        "company_name": company_name,
        "document_type": document_type,
        "document_id": checksum,
        "total_pages": total_pages,
        "processed_pages": processed_pages,
        "total_chunks": len(chunks),
        "unique_chunk_ids": len({
            chunk["chunk_id"] for chunk in chunks
        }),
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "average_chunk_length": round(
            sum(len(chunk["text"]) for chunk in chunks)
            / len(chunks),
            2,
        ),
        "output_file": str(output_path),
        "processed_at": processed_at,
    }
