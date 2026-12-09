"""Semantic similarity for user-supplied target skills, separate from exact matches."""

from collections.abc import Sequence

import numpy as np

from services.job_matcher import normalize_skills
from services.semantic_engine import encode_texts


def find_semantically_related_skills(
    candidate_skills: object,
    target_skills: object,
    threshold: float = 0.72,
) -> dict[str, object]:
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("Semantic skill threshold must be between 0 and 1.")

    candidates = normalize_skills(candidate_skills)
    targets = normalize_skills(target_skills)
    exact_candidate_set = set(candidates)
    unmatched_targets = [skill for skill in targets if skill not in exact_candidate_set]
    if not candidates or not unmatched_targets:
        return {
            "related": [],
            "threshold": threshold,
            "note": "Related skills are suggestions only and do not count as exact matches.",
        }

    vectors = encode_texts([*candidates, *unmatched_targets])
    candidate_vectors = vectors[:len(candidates)]
    related_vectors = vectors[len(candidates):]
    related = []
    for target, target_vector in zip(unmatched_targets, related_vectors):
        similarities = candidate_vectors @ target_vector
        best_index = int(np.argmax(similarities))
        similarity = float(np.clip(similarities[best_index], -1.0, 1.0))
        if similarity >= threshold:
            related.append({
                "target_skill": target,
                "candidate_skill": candidates[best_index],
                "cosine_similarity": round(similarity, 4),
            })
    return {
        "related": related,
        "threshold": threshold,
        "note": "Related skills are suggestions only and do not count as exact matches.",
    }
