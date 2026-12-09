"""Sentence-transformer embeddings shared by matching and retrieval features."""

from functools import lru_cache
import os
from typing import Sequence

import httpx
import numpy as np


DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class SemanticModelUnavailable(RuntimeError):
    """Raised when the configured embedding model cannot be loaded."""


@lru_cache(maxsize=2)
def _load_encoder(model_name: str):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise SemanticModelUnavailable(
            "Sentence Transformers is not installed. Install the project requirements "
            "to enable semantic matching."
        ) from error
    try:
        return SentenceTransformer(model_name)
    except (httpx.HTTPError, OSError, RuntimeError, ValueError) as error:
        raise SemanticModelUnavailable(
            f"Embedding model '{model_name}' could not be loaded. Check the model name "
            "and model download/network configuration."
        ) from error


def encode_texts(texts: Sequence[str]) -> np.ndarray:
    clean_texts = [text.strip() for text in texts if isinstance(text, str) and text.strip()]
    if not clean_texts:
        raise ValueError("At least one non-empty text is required for embedding.")

    model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()
    if not model_name:
        raise ValueError("EMBEDDING_MODEL cannot be empty.")
    try:
        vectors = _load_encoder(model_name).encode(
            clean_texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except (OSError, RuntimeError, ValueError) as error:
        raise SemanticModelUnavailable(
            f"Embedding inference failed for model '{model_name}': {error}"
        ) from error
    result = np.asarray(vectors, dtype=np.float32)
    if result.ndim != 2 or result.shape[0] != len(clean_texts):
        raise SemanticModelUnavailable("The embedding model returned an invalid vector shape.")
    return result


def cosine_similarity(left_text: str, right_text: str) -> float:
    """Return cosine similarity in [-1, 1]; this is not a probability."""
    if not left_text.strip() or not right_text.strip():
        raise ValueError("Both texts are required for cosine similarity.")
    vectors = encode_texts([left_text, right_text])
    return float(np.clip(np.dot(vectors[0], vectors[1]), -1.0, 1.0))


def rank_texts(query: str, candidates: Sequence[dict[str, str]]) -> list[dict[str, object]]:
    """Rank actual supplied text records by cosine similarity to a query."""
    if not query.strip():
        raise ValueError("The semantic matching query cannot be empty.")
    valid_candidates = [
        item for item in candidates
        if isinstance(item, dict)
        and isinstance(item.get("text"), str)
        and item["text"].strip()
    ]
    if not valid_candidates:
        return []

    vectors = encode_texts([query, *(item["text"] for item in valid_candidates)])
    ranked = []
    for index, item in enumerate(valid_candidates, start=1):
        similarity = float(np.clip(np.dot(vectors[0], vectors[index]), -1.0, 1.0))
        ranked.append({
            **item,
            "cosine_similarity": similarity,
            "similarity_score": round(max(0.0, similarity) * 100, 1),
        })
    return sorted(ranked, key=lambda item: item["cosine_similarity"], reverse=True)


def semantic_job_match(resume_text: str, job_description: str) -> dict[str, object]:
    if not resume_text.strip():
        raise ValueError("Resume text is required for semantic job matching.")
    if not job_description.strip():
        raise ValueError("A real job description is required for semantic job matching.")
    similarity = cosine_similarity(resume_text, job_description)
    return {
        "cosine_similarity": similarity,
        "similarity_score": round(max(0.0, similarity) * 100, 1),
        "score_type": "cosine similarity, not a probability or employer ATS result",
        "model": os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL),
    }
