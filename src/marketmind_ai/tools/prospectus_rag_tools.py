import re

from marketmind_ai.services.vector_store_service import (
    get_collection,
)

from marketmind_ai.services.financial_verification_service import (
    answer_verified_prospectus_question,
)


def normalize_company_name(name: str) -> str:

    name = re.sub(
        r"\b(limited|ltd|private|pvt)\b",
        "",
        name.lower(),
    )

    return re.sub(r"[^a-z0-9]", "", name)


def get_indexed_documents() -> list[dict]:

    collection = get_collection()

    response = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in response.get("metadatas") or []:

        document_id = metadata["document_id"]

        documents[document_id] = {
            "company_name": metadata["company_name"],
            "document_type": metadata["document_type"],
            "document_id": document_id,
            "source_url": metadata["source_url"],
        }

    return list(documents.values())


def research_prospectus(
    company_name: str,
    question: str,
    document_type: str = "RHP",
) -> dict:
    """
    Answer financial questions using indexed IPO prospectuses.

    Args:
        company_name: Name of the IPO company.
        question: Specific question about the prospectus.
        document_type: RHP, DRHP or UDRHP.

    Returns:
        Evidence-screened claims and page-level citations.
    """

    try:

        if not company_name.strip() or not question.strip():

            raise ValueError(
                "Company name and question are required"
            )

        document_type = document_type.strip().upper()

        if document_type not in {"RHP", "DRHP", "UDRHP"}:

            raise ValueError("Unsupported document type")

        documents = get_indexed_documents()

        matches = [
            document
            for document in documents
            if (
                normalize_company_name(
                    document["company_name"]
                )
                == normalize_company_name(company_name)
                and document["document_type"]
                == document_type
            )
        ]

        if not matches:

            return {
                "status": "unavailable",
                "company_name": company_name,
                "message": (
                    "Requested prospectus is not indexed."
                ),
                "available_documents": documents,
            }

        if len(matches) > 1:

            return {
                "status": "ambiguous",
                "message": (
                    "Multiple document versions found. "
                    "Document selection is required."
                ),
                "matching_documents": matches,
            }

        document = matches[0]

        result = answer_verified_prospectus_question(
            query=question,
            company_name=document["company_name"],
            document_type=document["document_type"],
            document_id=document["document_id"],
        )

        verification = result.get("verification", {})

        return {
            "status": result.get("status"),
            "company_name": document["company_name"],
            "document_type": document["document_type"],
            "answer_status": result.get("answer_status"),
            "claims": result.get("claims", []),
            "citations": result.get("citations", []),
            "verification_status": verification.get(
                "verification_status",
                result.get("verification_status"),
            ),
            "supported_claim_percentage": verification.get(
                "supported_claim_percentage"
            ),
            "missing_information": result.get(
                "missing_information", []
            ),
            "limitations": result.get("limitations", []),
            "error": result.get("error")
                or verification.get("error"),
            "disclaimer": result.get("disclaimer"),
        }

    except Exception as exc:

        return {
            "status": "error",
            "company_name": company_name,
            "error": str(exc),
        }
