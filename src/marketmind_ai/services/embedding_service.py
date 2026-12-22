from functools import lru_cache

from sentence_transformers import SentenceTransformer


MODEL_NAME = "BAAI/bge-small-en-v1.5"

EMBEDDING_DIMENSION = 384

BATCH_SIZE = 32

QUERY_PREFIX = (
    "Represent this sentence for searching "
    "relevant passages: "
)


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:

    return SentenceTransformer(
        MODEL_NAME,
        device="cpu",
        trust_remote_code=False,
    )


def embed_documents(
    texts: list[str],
) -> list[list[float]]:

    if not texts:
        return []

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )

    return embeddings.tolist()


def embed_query(query: str) -> list[float]:

    if not query.strip():
        raise ValueError("Query cannot be empty")

    model = get_embedding_model()

    embedding = model.encode(
        QUERY_PREFIX + query.strip(),
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )

    return embedding.tolist()
