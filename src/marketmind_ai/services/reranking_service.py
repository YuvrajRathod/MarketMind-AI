import math

from functools import lru_cache

from sentence_transformers import CrossEncoder

from marketmind_ai.services.hybrid_retrieval_service import (
    hybrid_search,
)


RERANKER_MODEL = (
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

CANDIDATE_LIMIT = 20
RERANK_BATCH_SIZE = 16


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoder:

    return CrossEncoder(
        RERANKER_MODEL,
        device="cpu",
        max_length=512,
        trust_remote_code=False,
    )


def rerank_documents(
    query: str,
    candidates: list[dict],
    top_k: int = 5,
) -> list[dict]:

    if not query.strip():
        raise ValueError("Query cannot be empty")

    if not candidates:
        return []

    top_k = max(1, min(top_k, len(candidates)))

    model = get_reranker()

    pairs = [
        (query, candidate["text"])
        for candidate in candidates
    ]

    scores = model.predict(
        pairs,
        batch_size=RERANK_BATCH_SIZE,
        show_progress_bar=False,
    )

    if len(scores) != len(candidates):
        raise ValueError("Invalid reranker output")

    ranked = []

    for candidate, score in zip(candidates, scores):

        score = float(score)

        if not math.isfinite(score):
            raise ValueError("Invalid reranker score")

        record = {
            **candidate,
            "previous_rank": candidate["rank"],
            "reranker_score": score,
        }

        ranked.append(record)

    ranked.sort(
        key=lambda item: (
            -item["reranker_score"],
            item["previous_rank"],
        )
    )

    results = []

    for rank, record in enumerate(
        ranked[:top_k],
        start=1,
    ):

        record["rank"] = rank

        record["rank_improvement"] = (
            record["previous_rank"] - rank
        )

        record["reranker_score"] = round(
            record["reranker_score"],
            6,
        )

        results.append(record)

    return results


def search_with_reranking(
    query: str,
    company_name: str = "",
    document_type: str = "",
    document_id: str = "",
    top_k: int = 5,
) -> dict:

    top_k = max(1, min(top_k, CANDIDATE_LIMIT))

    response = hybrid_search(
        query=query,
        company_name=company_name,
        document_type=document_type,
        document_id=document_id,
        top_k=CANDIDATE_LIMIT,
    )

    candidates = response.get("results", [])

    base_result = {
        "query": query,
        "search_type": "hybrid_search_with_reranking",
        "reranker_model": RERANKER_MODEL,
        "hybrid_status": response.get("status"),
        "vector_candidates": response.get(
            "vector_candidates", 0
        ),
        "bm25_candidates": response.get(
            "bm25_candidates", 0
        ),
        "reranking_candidates": len(candidates),
        "errors": dict(response.get("errors", {})),
    }

    if not candidates:

        return {
            **base_result,
            "status": response.get("status", "unavailable"),
            "reranking_applied": False,
            "returned_results": 0,
            "results": [],
            "error": response.get("error"),
        }

    try:

        results = rerank_documents(
            query=query,
            candidates=candidates,
            top_k=top_k,
        )

        return {
            **base_result,
            "status": (
                "success"
                if response.get("status") == "success"
                else "partial"
            ),
            "reranking_applied": True,
            "returned_results": len(results),
            "results": results,
        }

    except Exception as exc:

        fallback_results = candidates[:top_k]

        return {
            **base_result,
            "status": "partial",
            "reranking_applied": False,
            "fallback": "hybrid_rrf_results",
            "returned_results": len(fallback_results),
            "results": fallback_results,
            "reranking_error": str(exc),
        }
