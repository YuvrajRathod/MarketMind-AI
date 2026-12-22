from marketmind_ai.services.bm25_service import (
    search_bm25,
)

from marketmind_ai.services.retrieval_service import (
    retrieve_documents,
)


RRF_K = 60

CANDIDATE_LIMIT = 20


def reciprocal_rank_fusion(
    vector_results: list[dict],
    bm25_results: list[dict],
    top_k: int = 5,
) -> list[dict]:

    combined = {}

    for search_type, results in [
        ("vector", vector_results),
        ("bm25", bm25_results),
    ]:

        for rank, result in enumerate(results, start=1):

            chunk_id = result["chunk_id"]

            if chunk_id not in combined:

                combined[chunk_id] = {
                    "chunk_id": chunk_id,
                    "text": result["text"],
                    "metadata": result["metadata"],
                    "citation": result["citation"],
                    "rrf_score": 0.0,
                    "vector_rank": None,
                    "bm25_rank": None,
                    "similarity_score": None,
                    "bm25_score": None,
                }

            record = combined[chunk_id]

            record["rrf_score"] += 1 / (RRF_K + rank)

            record[f"{search_type}_rank"] = rank

            if search_type == "vector":

                record["similarity_score"] = result.get(
                    "similarity_score"
                )

            else:

                record["bm25_score"] = result.get(
                    "bm25_score"
                )

    ranked = sorted(
        combined.values(),
        key=lambda item: (
            -item["rrf_score"],
            item["chunk_id"],
        ),
    )

    final_results = []

    for rank, record in enumerate(
        ranked[:top_k],
        start=1,
    ):

        record["rank"] = rank

        record["rrf_score"] = round(
            record["rrf_score"],
            6,
        )

        record["matched_by"] = [
            method
            for method in ["vector", "bm25"]
            if record[f"{method}_rank"] is not None
        ]

        final_results.append(record)

    return final_results


def hybrid_search(
    query: str,
    company_name: str = "",
    document_type: str = "",
    document_id: str = "",
    top_k: int = 5,
) -> dict:

    if not query.strip():
        return {
            "status": "error",
            "error": "Query cannot be empty",
            "results": [],
        }

    top_k = max(1, min(top_k, CANDIDATE_LIMIT))

    parameters = {
        "query": query,
        "company_name": company_name,
        "document_type": document_type,
        "document_id": document_id,
        "top_k": CANDIDATE_LIMIT,
    }

    vector_response = retrieve_documents(**parameters)

    bm25_response = search_bm25(**parameters)

    vector_results = vector_response.get("results", [])

    bm25_results = bm25_response.get("results", [])

    results = reciprocal_rank_fusion(
        vector_results=vector_results,
        bm25_results=bm25_results,
        top_k=top_k,
    )

    errors = {}

    for name, response in [
        ("vector", vector_response),
        ("bm25", bm25_response),
    ]:

        if response.get("status") == "error":
            errors[name] = response.get("error")

    if not results:
        status = "error" if errors else "unavailable"

    elif not vector_results or not bm25_results:
        status = "partial"

    else:
        status = "success"

    return {
        "status": status,
        "query": query,
        "search_type": "hybrid_bm25_vector_rrf",
        "rrf_k": RRF_K,
        "vector_status": vector_response.get("status"),
        "bm25_status": bm25_response.get("status"),
        "vector_candidates": len(vector_results),
        "bm25_candidates": len(bm25_results),
        "common_candidates": len(
            {item["chunk_id"] for item in vector_results}
            &
            {item["chunk_id"] for item in bm25_results}
        ),
        "returned_results": len(results),
        "results": results,
        "errors": errors,
    }
