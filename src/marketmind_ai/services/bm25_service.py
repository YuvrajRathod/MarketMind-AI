import re

from functools import lru_cache

from rank_bm25 import BM25Okapi

from marketmind_ai.services.vector_store_service import (
    get_collection,
)

from marketmind_ai.services.retrieval_service import (
    build_metadata_filter,
)


def tokenize(text: str) -> list[str]:

    return re.findall(
        r"[a-z0-9]+",
        text.lower(),
    )


@lru_cache(maxsize=4)
def get_bm25_index(
    company_name: str,
    document_type: str,
    document_id: str,
    collection_count: int,
):

    collection = get_collection()

    metadata_filter = build_metadata_filter(
        company_name=company_name,
        document_type=document_type,
        document_id=document_id,
    )

    parameters = {
        "include": ["documents", "metadatas"],
    }

    if metadata_filter:
        parameters["where"] = metadata_filter

    response = collection.get(**parameters)

    records = []

    for index, chunk_id in enumerate(response["ids"]):

        text = response["documents"][index]

        tokens = tokenize(text)

        if not tokens:
            continue

        records.append({
            "chunk_id": chunk_id,
            "text": text,
            "metadata": response["metadatas"][index],
            "tokens": tokens,
        })

    if not records:
        return None, []

    index = BM25Okapi([
        record["tokens"]
        for record in records
    ])

    return index, records


def search_bm25(
    query: str,
    company_name: str = "",
    document_type: str = "",
    document_id: str = "",
    top_k: int = 20,
) -> dict:

    try:

        query_tokens = tokenize(query)

        if not query_tokens:
            raise ValueError("Query cannot be empty")

        top_k = max(1, min(top_k, 100))

        collection = get_collection()

        index, records = get_bm25_index(
            company_name.strip(),
            document_type.strip().upper(),
            document_id.strip(),
            collection.count(),
        )

        if index is None:
            return {
                "status": "unavailable",
                "results": [],
            }

        scores = index.get_scores(query_tokens)

        query_terms = set(query_tokens)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: (-float(scores[i]), records[i]["chunk_id"]),
        )

        results = []

        for i in ranked_indices:

            record = records[i]

            if not query_terms.intersection(record["tokens"]):
                continue

            metadata = record["metadata"]

            results.append({
                "rank": len(results) + 1,
                "chunk_id": record["chunk_id"],
                "text": record["text"],
                "bm25_score": round(float(scores[i]), 4),
                "metadata": metadata,
                "citation": {
                    "company_name": metadata["company_name"],
                    "document_type": metadata["document_type"],
                    "page_number": metadata["page_number"],
                    "source_url": metadata["source_url"],
                    "reference": (
                        f'{metadata["company_name"]} '
                        f'{metadata["document_type"]}, '
                        f'PDF page {metadata["page_number"]}'
                    ),
                },
            })

            if len(results) >= top_k:
                break

        return {
            "status": "success" if results else "unavailable",
            "search_type": "bm25",
            "query": query,
            "returned_results": len(results),
            "results": results,
        }

    except Exception as exc:

        return {
            "status": "error",
            "results": [],
            "error": str(exc),
        }
