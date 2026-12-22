import json
import time

from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from marketmind_ai.services.retrieval_service import (
    retrieve_documents,
)

from marketmind_ai.services.hybrid_retrieval_service import (
    hybrid_search,
)

from marketmind_ai.services.reranking_service import (
    search_with_reranking,
)

from marketmind_ai.services.financial_verification_service import (
    answer_verified_prospectus_question,
)


DATASET_PATH = Path(
    "data/evaluation/ipo_rag_dataset.json"
)

REPORT_PATH = Path(
    "data/evaluation/ipo_rag_evaluation_report.json"
)

TOP_K = 5

RETRIEVERS = {
    "semantic": retrieve_documents,
    "hybrid": hybrid_search,
    "reranked": search_with_reranking,
}


def calculate_retrieval_metrics(
    results: list[dict],
    relevant_pages: list[int],
    top_k: int = TOP_K,
) -> dict:

    relevant = set(relevant_pages)

    if not relevant:
        return {}

    retrieved_pages = [
        item["metadata"]["page_number"]
        for item in results[:top_k]
    ]

    relevant_hits = [
        page in relevant
        for page in retrieved_pages
    ]

    unique_hits = (
        set(retrieved_pages) & relevant
    )

    reciprocal_rank = 0.0

    for rank, hit in enumerate(
        relevant_hits, start=1
    ):

        if hit:
            reciprocal_rank = 1 / rank
            break

    return {
        "precision_at_k": round(
            sum(relevant_hits) / top_k, 4
        ),
        "known_page_recall_at_k": round(
            len(unique_hits) / len(relevant), 4
        ),
        "hit_rate_at_k": int(bool(unique_hits)),
        "reciprocal_rank": round(
            reciprocal_rank, 4
        ),
        "retrieved_pages": retrieved_pages,
        "relevant_pages": sorted(relevant),
    }


def evaluate_retrieval(
    sample: dict,
    strategy: str,
) -> dict:

    retriever = RETRIEVERS[strategy]

    start = time.perf_counter()

    response = retriever(
        query=sample["question"],
        company_name=sample["company_name"],
        document_type=sample["document_type"],
        top_k=TOP_K,
    )

    latency = time.perf_counter() - start

    metrics = calculate_retrieval_metrics(
        results=response.get("results", []),
        relevant_pages=sample["relevant_pages"],
    )

    return {
        "question_id": sample["id"],
        "strategy": strategy,
        "status": response.get("status"),
        "reranking_applied": response.get(
            "reranking_applied"
        ),
        "latency_seconds": round(latency, 3),
        **metrics,
    }


def normalize_answer(text: str) -> str:

    return " ".join(text.lower().split())


def evaluate_answer(sample: dict) -> dict:

    start = time.perf_counter()

    response = answer_verified_prospectus_question(
        query=sample["question"],
        company_name=sample["company_name"],
        document_type=sample["document_type"],
    )

    latency = time.perf_counter() - start

    claims = response.get("claims", [])

    answer_text = normalize_answer(
        " ".join(
            claim["statement"]
            for claim in claims
        )
    )

    expected_groups = sample[
        "expected_fact_groups"
    ]

    matched_groups = []

    for group in expected_groups:

        matched_groups.append(
            any(
                normalize_answer(fact) in answer_text
                for fact in group
            )
        )

    fact_coverage = (
        sum(matched_groups) / len(expected_groups)
        if expected_groups
        else None
    )

    verification = response.get(
        "verification", {}
    )

    citation_ids = {
        citation["source_id"]
        for citation in response.get(
            "citations", []
        )
    }

    referenced_ids = {
        source_id
        for claim in claims
        for source_id in claim.get(
            "source_ids", []
        )
    }

    citation_validity = (
        len(referenced_ids & citation_ids)
        / len(referenced_ids)
        if referenced_ids
        else None
    )

    abstained = (
        response.get("status") == "unavailable"
        and response.get("answer_status")
        == "INSUFFICIENT_EVIDENCE"
        and not claims
    )

    if sample["answerable"]:

        passed = (
            response.get("status") == "success"
            and fact_coverage == 1.0
            and citation_validity == 1.0
        )

    else:

        passed = abstained

    return {
        "question_id": sample["id"],
        "answerable": sample["answerable"],
        "status": response.get("status"),
        "answer_status": response.get(
            "answer_status"
        ),
        "expected_fact_coverage": fact_coverage,
        "matched_fact_groups": matched_groups,
        "citation_validity": citation_validity,
        "claim_acceptance_percentage": (
            verification.get(
                "supported_claim_percentage"
            )
        ),
        "abstained": abstained,
        "passed": passed,
        "claims": claims,
        "latency_seconds": round(latency, 3),
    }


def aggregate_retrieval(
    records: list[dict],
) -> dict:

    summary = {}

    for strategy in RETRIEVERS:

        selected = [
            record
            for record in records
            if record["strategy"] == strategy
        ]

        if not selected:
            continue

        summary[strategy] = {
            "questions": len(selected),
            "successful_runs": sum(
                record["status"] == "success"
                and (
                    strategy != "reranked"
                    or record["reranking_applied"]
                )
                for record in selected
            ),
            "mean_precision_at_k": round(
                mean(
                    r["precision_at_k"]
                    for r in selected
                ), 4
            ),
            "mean_known_page_recall_at_k": round(
                mean(
                    r["known_page_recall_at_k"]
                    for r in selected
                ), 4
            ),
            "hit_rate_at_k": round(
                mean(
                    r["hit_rate_at_k"]
                    for r in selected
                ), 4
            ),
            "mrr": round(
                mean(
                    r["reciprocal_rank"]
                    for r in selected
                ), 4
            ),
            "average_latency_seconds": round(
                mean(
                    r["latency_seconds"]
                    for r in selected
                ), 3
            ),
        }

    return summary


def run_rag_evaluation(
    include_answer_evaluation: bool = False,
) -> dict:

    start = time.perf_counter()

    dataset = json.loads(
        DATASET_PATH.read_text(
            encoding="utf-8"
        )
    )

    retrieval_records = []
    answer_records = []

    for sample in dataset:

        print(
            f'Evaluating {sample["id"]}: '
            f'{sample["question"]}'
        )

        if sample["answerable"]:

            for strategy in RETRIEVERS:

                record = evaluate_retrieval(
                    sample, strategy
                )

                retrieval_records.append(record)

        if include_answer_evaluation:

            answer_records.append(
                evaluate_answer(sample)
            )

    answer_summary = None

    if answer_records:

        passed = sum(
            record["passed"]
            for record in answer_records
        )

        answer_summary = {
            "total_questions": len(answer_records),
            "passed": passed,
            "failed": len(answer_records) - passed,
            "test_pass_rate_percentage": round(
                passed / len(answer_records) * 100,
                2,
            ),
            "average_latency_seconds": round(
                mean(
                    r["latency_seconds"]
                    for r in answer_records
                ), 3
            ),
        }

    report = {
        "status": "completed",
        "evaluated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "dataset_size": len(dataset),
        "top_k": TOP_K,
        "retrieval_summary": aggregate_retrieval(
            retrieval_records
        ),
        "answer_summary": answer_summary,
        "retrieval_details": retrieval_records,
        "answer_details": answer_records,
        "execution_time_seconds": round(
            time.perf_counter() - start, 3
        ),
        "limitations": [
            "Small single-company development dataset.",
            "Relevant page labels are not exhaustive.",
            "Page-level relevance is a proxy for chunk relevance.",
            "Fact matching is lexical, not semantic correctness.",
            "Claim acceptance is not independent factual accuracy.",
            "Latency includes model initialization and caching effects.",
        ],
    }

    REPORT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return report
