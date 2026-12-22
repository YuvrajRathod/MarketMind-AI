import json

from functools import lru_cache
from pathlib import Path

import chromadb

from marketmind_ai.services.embedding_service import (
    MODEL_NAME,
    EMBEDDING_DIMENSION,
    embed_documents,
)


VECTOR_STORE_PATH = "data/vectorstore/ipo"

COLLECTION_NAME = "ipo_prospectus_bge_v1"

INDEX_BATCH_SIZE = 128


@lru_cache(maxsize=1)
def get_vector_client():

    return chromadb.PersistentClient(
        path=VECTOR_STORE_PATH
    )


def get_collection():

    collection = get_vector_client().get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        metadata={
            "hnsw:space": "cosine",
            "embedding_model": MODEL_NAME,
            "embedding_dimension": EMBEDDING_DIMENSION,
        },
    )

    metadata = collection.metadata or {}

    if metadata.get("embedding_model") != MODEL_NAME:
        raise ValueError("Embedding model mismatch")

    if metadata.get("embedding_dimension") != EMBEDDING_DIMENSION:
        raise ValueError("Embedding dimension mismatch")

    return collection


def load_chunks(file_path: str) -> list[dict]:

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(path)

    chunks = []

    with path.open(encoding="utf-8") as file:

        for line in file:

            if line.strip():
                chunks.append(json.loads(line))

    if not chunks:
        raise ValueError("No chunks available")

    ids = [chunk["chunk_id"] for chunk in chunks]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate chunk IDs detected")

    return chunks


def index_document(file_path: str) -> dict:

    chunks = load_chunks(file_path)

    collection = get_collection()

    total = len(chunks)

    indexed = 0
    skipped = 0

    for start in range(0, total, INDEX_BATCH_SIZE):

        batch = chunks[
            start:start + INDEX_BATCH_SIZE
        ]

        ids = [
            chunk["chunk_id"]
            for chunk in batch
        ]

        existing = collection.get(
            ids=ids,
            include=[],
        )

        existing_ids = set(
            existing.get("ids", [])
        )

        pending = [
            chunk for chunk in batch
            if chunk["chunk_id"] not in existing_ids
        ]

        skipped += len(batch) - len(pending)

        if not pending:
            continue

        texts = [
            chunk["text"]
            for chunk in pending
        ]

        embeddings = embed_documents(texts)

        if (
            len(embeddings) != len(pending)
            or any(
                len(vector) != EMBEDDING_DIMENSION
                for vector in embeddings
            )
        ):
            raise ValueError("Invalid embedding output")

        collection.upsert(
            ids=[
                chunk["chunk_id"]
                for chunk in pending
            ],
            documents=texts,
            embeddings=embeddings,
            metadatas=[
                chunk["metadata"]
                for chunk in pending
            ],
        )

        indexed += len(pending)

        print(
            f"Processed: {indexed + skipped}/{total}"
        )

    return {
        "status": "success",
        "collection": COLLECTION_NAME,
        "embedding_model": MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "total_chunks": total,
        "newly_indexed": indexed,
        "already_indexed": skipped,
        "collection_count": collection.count(),
        "storage_path": VECTOR_STORE_PATH,
    }
