from marketmind_ai.core.observability import track_operation
import time

from datetime import datetime, timezone

from marketmind_ai.tools.prospectus_tools import (
    discover_prospectus,
)

from marketmind_ai.services.prospectus_service import (
    process_prospectus,
)

from marketmind_ai.services.document_chunker import (
    process_document_chunks,
)

from marketmind_ai.services.vector_store_service import (
    index_document,
)

from marketmind_ai.tools.prospectus_rag_tools import (
    get_indexed_documents,
    normalize_company_name,
)


SUPPORTED_DOCUMENT_TYPES = {
    "RHP",
    "DRHP",
    "UDRHP",
}

MAX_DOWNLOAD_ATTEMPTS = 3


def find_indexed_documents(
    company_name: str,
    document_type: str,
) -> list[dict]:

    normalized_name = normalize_company_name(
        company_name
    )

    return [
        document
        for document in get_indexed_documents()
        if (
            normalize_company_name(
                document["company_name"]
            ) == normalized_name
            and document["document_type"]
            == document_type
        )
    ]


@track_operation("prospectus_ingestion")
def ingest_prospectus(
    company_name: str,
    document_type: str = "RHP",
    force_refresh: bool = False,
) -> dict:

    start = time.perf_counter()

    company_name = company_name.strip()
    document_type = document_type.strip().upper()

    stages = {}
    errors = []

    def finish(status: str, **extra) -> dict:

        return {
            "status": status,
            "company_name": company_name,
            "document_type": document_type,
            "stages": stages,
            "errors": errors,
            "execution_time_seconds": round(
                time.perf_counter() - start, 2
            ),
            "completed_at": datetime.now(
                timezone.utc
            ).isoformat(),
            **extra,
        }

    if not company_name:

        return finish(
            "error",
            error="Company name is required",
        )

    if document_type not in SUPPORTED_DOCUMENT_TYPES:

        return finish(
            "error",
            error="Unsupported document type",
        )

    try:

        # Stage 1: Check existing documents

        existing = find_indexed_documents(
            company_name,
            document_type,
        )

        stages["existing_index_check"] = {
            "status": "success",
            "matching_documents": len(existing),
        }

        if existing and not force_refresh:

            return finish(
                "already_indexed",
                documents=existing,
                message=(
                    "Matching prospectus already exists. "
                    "Download and indexing skipped."
                ),
            )

        # Stage 2: Discover official prospectus

        print("Discovering official prospectus...")

        discovery = discover_prospectus(
            company_name=company_name,
            max_results=10,
        )

        candidates = [
            document
            for document in discovery.get(
                "documents", []
            )
            if document.get("is_direct_pdf")
        ]

        candidates.sort(
            key=lambda item: (
                item.get("document_type")
                != document_type
            )
        )

        stages["discovery"] = {
            "status": discovery.get("status"),
            "total_candidates": len(candidates),
        }

        if not candidates:

            return finish(
                "unavailable",
                message=(
                    "No direct official prospectus "
                    "PDF candidate found."
                ),
            )

        # Stage 3: Download and validate PDF

        processed_document = None

        for candidate in candidates[
            :MAX_DOWNLOAD_ATTEMPTS
        ]:

            print(
                "Processing candidate:",
                candidate["url"],
            )

            response = process_prospectus(
                company_name=company_name,
                url=candidate["url"],
            )

            if response.get("status") != "success":

                errors.append({
                    "stage": "download",
                    "url": candidate["url"],
                    "error": response.get(
                        "error", "PDF processing failed"
                    ),
                })

                continue

            if not response.get(
                "company_identity_match"
            ):

                errors.append({
                    "stage": "identity_validation",
                    "url": candidate["url"],
                    "error": "Company identity mismatch",
                })

                continue

            if response.get(
                "document_type"
            ) != document_type:

                errors.append({
                    "stage": "document_type_validation",
                    "url": candidate["url"],
                    "error": (
                        "Unexpected document type: "
                        + str(response.get("document_type"))
                    ),
                })

                continue

            processed_document = response
            break

        if processed_document is None:

            stages["download"] = {
                "status": "failed"
            }

            return finish(
                "unavailable",
                message=(
                    "No candidate passed document "
                    "validation."
                ),
            )

        stages["download"] = {
            "status": "success",
            "file_path": processed_document[
                "file_path"
            ],
            "source_url": processed_document[
                "source_url"
            ],
            "document_id": processed_document[
                "sha256"
            ],
            "total_pages": processed_document[
                "total_pages"
            ],
        }

        # Stage 4: Chunk document

        print("Creating document chunks...")

        chunks = process_document_chunks(
            file_path=processed_document["file_path"],
            company_name=company_name,
            source_url=processed_document["source_url"],
        )

        stages["chunking"] = chunks

        if chunks.get("status") not in {
            "success", "partial"
        }:

            return finish(
                "error",
                error="Document chunking failed",
            )

        # Stage 5: Generate embeddings and index

        print("Indexing document in ChromaDB...")

        indexing = index_document(
            file_path=chunks["output_file"],
        )

        stages["indexing"] = indexing

        if indexing.get("status") != "success":

            return finish(
                "error",
                error="Vector indexing failed",
            )

        # Stage 6: Confirm indexed document

        documents = find_indexed_documents(
            company_name,
            document_type,
        )

        document_id = processed_document["sha256"]

        matching_document = [
            document
            for document in documents
            if document["document_id"] == document_id
        ]

        if not matching_document:

            return finish(
                "error",
                error="Indexed document not found",
            )

        stages["final_validation"] = {
            "status": "success",
            "document_id": document_id,
        }

        return finish(
            "success"
            if chunks["status"] == "success"
            else "partial",
            documents=matching_document,
            total_chunks=chunks["total_chunks"],
            source_url=processed_document["source_url"],
            verification_status=(
                "PRELIMINARY_CONTENT_CHECK"
            ),
        )

    except Exception as exc:

        return finish(
            "error",
            error=str(exc),
        )
