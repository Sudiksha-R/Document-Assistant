from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    embeddings = get_model().encode(texts, normalize_embeddings=True)
    return embeddings.astype(float).tolist()


def cosine_scores(query_embedding: list[float], matrix: list[list[float]]) -> np.ndarray:
    if not matrix:
        return np.array([])
    return np.asarray(matrix, dtype=float) @ np.asarray(query_embedding, dtype=float)
