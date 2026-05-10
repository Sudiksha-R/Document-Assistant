from .config import TOP_K
from .db import fetch_chunks
from .embeddings import cosine_scores, embed_texts


def search(question: str, top_k: int = TOP_K) -> list[dict]:
    chunks = fetch_chunks()
    if not chunks:
        return []

    query_embedding = embed_texts([question])[0]
    scores = cosine_scores(query_embedding, [chunk["embedding"] for chunk in chunks])
    ranked = scores.argsort()[::-1][:top_k]

    results = []
    for idx in ranked:
        chunk = chunks[int(idx)]
        results.append(
            {
                "score": round(float(scores[int(idx)]), 4),
                "document_id": chunk["document_id"],
                "filename": chunk["filename"],
                "chunk_index": chunk["chunk_index"],
                "text": chunk["text"],
            }
        )
    return results
