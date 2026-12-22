from marketmind_ai.core.observability import track_operation
import json
import re

from collections import Counter

from marketmind_ai.agents.verification_agent import (
    create_verification_agent,
)

from marketmind_ai.schemas.verification import (
    VerificationResponse,
)

from marketmind_ai.services.rag_answer_service import (
    answer_prospectus_question,
)


def normalize_whitespace(text: str) -> str:

    return " ".join(text.split())


def contains_placeholder(text: str) -> bool:

    return bool(
        re.search(
            r"\[\s*[●•▪■]\s*\]",
            text,
        )
    )


def sanitize_claim(statement: str) -> str:

    # Remove an unspecified aggregate offer amount.
    statement = re.sub(
        r"\s+aggregating\s+(?:up\s+)?to\s+"
        r"₹\s*\[\s*[●•▪■]\s*\]\s*"
        r"(?:million|billion|crore|lakh)\b",
        "",
        statement,
        flags=re.IGNORECASE,
    )

    return normalize_whitespace(statement)


def parse_verification_response(
    content,
) -> VerificationResponse:

    if isinstance(content, VerificationResponse):
        return content

    if isinstance(content, dict):
        return VerificationResponse.model_validate(
            content
        )

    if not isinstance(content, str):
        raise ValueError("Unexpected response type")

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content.strip(),
        flags=re.IGNORECASE,
    )

    content = re.sub(
        r"\s*```$",
        "",
        content,
    )

    return VerificationResponse.model_validate_json(
        content
    )


def verify_financial_claims(
    rag_result: dict,
) -> dict:

    claims = rag_result.get("claims", [])

    if not claims:

        return {
            "status": "unavailable",
            "verification_status": "NO_CLAIMS",
            "accepted_claims": [],
            "assessments": [],
        }

    try:

        source_map = {
            citation["source_id"]: citation
            for citation in rag_result.get(
                "citations", []
            )
        }

        prepared_claims = []

        for index, claim in enumerate(
            claims, start=1
        ):

            original_statement = claim["statement"]

            statement = sanitize_claim(
                original_statement
            )

            source_ids = claim["source_ids"]

            evidence = [
                {
                    "source_id": source_id,
                    "text": source_map[
                        source_id
                    ].get("evidence", ""),
                }
                for source_id in source_ids
                if source_id in source_map
            ]

            prepared_claims.append({
                "claim_id": f"C{index}",
                "statement": statement,
                "original_statement": original_statement,
                "placeholder_removed": (
                    statement != normalize_whitespace(
                        original_statement
                    )
                ),
                "source_ids": source_ids,
                "evidence": evidence,
            })

        agent = create_verification_agent()

        response = agent.run(
            json.dumps({
                "claims": [
                    {
                        "claim_id": claim["claim_id"],
                        "statement": claim["statement"],
                        "evidence": claim["evidence"],
                    }
                    for claim in prepared_claims
                ],
            }, ensure_ascii=False)
        )

        verification = parse_verification_response(
            response.content
        )

        expected_ids = {
            claim["claim_id"]
            for claim in prepared_claims
        }

        returned_ids = [
            item.claim_id
            for item in verification.assessments
        ]

        if (
            set(returned_ids) != expected_ids
            or len(returned_ids) != len(expected_ids)
        ):

            raise ValueError(
                "Missing, duplicate or unknown claim IDs"
            )

        assessment_map = {
            item.claim_id: item
            for item in verification.assessments
        }

        assessments = []
        accepted_claims = []

        for claim in prepared_claims:

            assessment = assessment_map[
                claim["claim_id"]
            ]

            evidence_map = {
                item["source_id"]: item["text"]
                for item in claim["evidence"]
            }

            validation_errors = []

            valid_quotes = []

            for quote in assessment.evidence_quotes:

                source_text = evidence_map.get(
                    quote.source_id, ""
                )

                normalized_quote = (
                    normalize_whitespace(quote.quote)
                )

                if (
                    not normalized_quote
                    or normalized_quote not in
                    normalize_whitespace(source_text)
                ):

                    validation_errors.append(
                        "Invalid evidence quote: "
                        + quote.source_id
                    )

                    continue

                valid_quotes.append(
                    quote.model_dump()
                )

            verdict = assessment.verdict

            if contains_placeholder(
                claim["statement"]
            ):

                validation_errors.append(
                    "Unresolved financial placeholder"
                )

            if (
                verdict == "SUPPORTED"
                and not valid_quotes
            ):

                validation_errors.append(
                    "Supported claim has no valid quote"
                )

            if validation_errors:

                verdict = "INSUFFICIENT_EVIDENCE"

            record = {
                "claim_id": claim["claim_id"],
                "statement": claim["statement"],
                "source_ids": claim["source_ids"],
                "verdict": verdict,
                "reason": assessment.reason,
                "evidence_quotes": valid_quotes,
                "placeholder_removed": claim[
                    "placeholder_removed"
                ],
                "validation_errors": validation_errors,
            }

            assessments.append(record)

            if verdict == "SUPPORTED":

                accepted_claims.append({
                    "claim_id": claim["claim_id"],
                    "statement": claim["statement"],
                    "source_ids": list(dict.fromkeys(
                        quote["source_id"]
                        for quote in valid_quotes
                    )),
                })

        counts = Counter(
            item["verdict"]
            for item in assessments
        )

        total = len(prepared_claims)

        supported = len(accepted_claims)

        return {
            "status": (
                "success" if supported == total
                else "partial" if supported
                else "unavailable"
            ),
            "verification_status": (
                "ALL_CLAIMS_SUPPORTED"
                if supported == total
                else "PARTIALLY_SUPPORTED"
                if supported
                else "NO_SUPPORTED_CLAIMS"
            ),
            "total_claims": total,
            "supported_claims": supported,
            "rejected_claims": total - supported,
            "supported_claim_percentage": round(
                supported / total * 100, 2
            ),
            "verdict_counts": dict(counts),
            "accepted_claims": accepted_claims,
            "assessments": assessments,
        }

    except Exception as exc:

        return {
            "status": "error",
            "verification_status": "VERIFICATION_FAILED",
            "accepted_claims": [],
            "assessments": [],
            "error": str(exc),
        }


@track_operation("verified_prospectus_rag")
def answer_verified_prospectus_question(
    query: str,
    company_name: str,
    document_type: str = "RHP",
    document_id: str = "",
) -> dict:

    rag_result = answer_prospectus_question(
        query=query,
        company_name=company_name,
        document_type=document_type,
        document_id=document_id,
    )

    if not rag_result.get("claims"):

        return {
            **rag_result,
            "verification_status": "NOT_PERFORMED",
        }

    verification = verify_financial_claims(
        rag_result
    )

    accepted_claims = verification.get(
        "accepted_claims", []
    )

    used_source_ids = {
        source_id
        for claim in accepted_claims
        for source_id in claim["source_ids"]
    }

    citations = [
        {
            key: value
            for key, value in citation.items()
            if key != "evidence"
        }
        for citation in rag_result.get(
            "citations", []
        )
        if citation["source_id"] in used_source_ids
    ]

    if verification["status"] == "error":

        status = "error"

        answer_status = "INSUFFICIENT_EVIDENCE"

    elif not accepted_claims:

        status = "unavailable"

        answer_status = "INSUFFICIENT_EVIDENCE"

    elif (
        verification["status"] != "success"
        or rag_result["status"] != "success"
    ):

        status = "partial"

        answer_status = "PARTIALLY_ANSWERED"

    else:

        status = "success"

        answer_status = rag_result["answer_status"]

    return {
        "status": status,
        "query": query,
        "company_name": company_name,
        "answer_status": answer_status,
        "claims": accepted_claims,
        "citations": citations,
        "retrieval_status": rag_result.get(
            "retrieval_status"
        ),
        "citation_validation_status": rag_result.get(
            "citation_validation_status"
        ),
        "missing_information": rag_result.get(
            "missing_information", []
        ),
        "limitations": rag_result.get(
            "limitations", []
        ),
        "verification": verification,
        "disclaimer": (
            "Claims screened against retrieved prospectus "
            "evidence using an LLM verifier and exact "
            "quote validation. Independent factual "
            "verification is not guaranteed."
        ),
    }
