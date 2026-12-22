from marketmind_ai.services.embedding_service import (
    embed_query,
)

from marketmind_ai.services.vector_store_service import (
    get_collection,
)


def build_metadata_filter(
    company_name: str = "",
    document_type: str = "",
    document_id: str = "",
) -> dict | None:

    filters = []

    if company_name.strip():
        filters.append({
            "company_name": company_name.strip()
        })

    if document_type.strip():
        filters.append({
            "document_type": document_type.strip().upper()
        })

    if document_id.strip():
        filters.append({
            "document_id": document_id.strip()
        })

    if not filters:
        return None

    if len(filters) == 1:
        return filters[0]

    return {"$and": filters}


def retrieve_documents(
    query: str,
    company_name: str = "",
    document_type: str = "",
    document_id: str = "",
    top_k: int = 5,
) -> dict:

    try:

        query = query.strip()

        if not query:
            raise ValueError("Query cannot be empty")

        top_k = max(1, min(top_k, 20))

        collection = get_collection()

        if collection.count() == 0:
            return {
                "status": "unavailable",
                "query": query,
                "results": [],
                "error": "Vector collection is empty",
            }

        metadata_filter = build_metadata_filter(
            company_name=company_name,
            document_type=document_type,
            document_id=document_id,
        )

        query_embedding = embed_query(query)

        parameters = {
            "query_embeddings": [query_embedding],
            "n_results": min(top_k, collection.count()),
            "include": [
                "documents",
                "metadatas",
                "distances",
            ],
        }

        if metadata_filter:
            parameters["where"] = metadata_filter

        response = collection.query(**parameters)

        results = []

        for index, chunk_id in enumerate(
            response["ids"][0]
        ):

            metadata = response["metadatas"][0][index]

            distance = response["distances"][0][index]

            similarity = max(
                -1.0,
                min(1.0, 1.0 - distance),
            )

            results.append({
                "rank": index + 1,
                "chunk_id": chunk_id,
                "text": response["documents"][0][index],
                "similarity_score": round(similarity, 4),
                "cosine_distance": round(distance, 4),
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

        return {
            "status": "success" if results else "unavailable",
            "query": query,
            "search_type": "semantic_vector_search",
            "metadata_filter": metadata_filter,
            "requested_top_k": top_k,
            "returned_results": len(results),
            "results": results,
        }

    except Exception as exc:

        return {
            "status": "error",
            "query": query,
            "results": [],
            "error": str(exc),
        }
