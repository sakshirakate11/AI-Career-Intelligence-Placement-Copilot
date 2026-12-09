"""Hybrid skill-learning recommendations grounded in target requirements and preferences."""

from collections.abc import Mapping, Sequence

import numpy as np

from services.job_matcher import normalize_skills
from services.learning_recommender import build_learning_recommendations
from services.semantic_engine import encode_texts


PRIORITY_WEIGHTS = {"high": 1.0, "medium": 0.65, "low": 0.3}


def build_hybrid_skill_recommendations(
    missing_skills: object,
    candidate_skills: object,
    preferences: str = "",
) -> list[dict[str, object]]:
    base_recommendations = build_learning_recommendations(missing_skills)
    if not base_recommendations:
        return []

    candidate_names = normalize_skills(candidate_skills)
    preference_text = preferences.strip()
    targets = [item["skill"] for item in base_recommendations]
    vectors = None
    if candidate_names or preference_text:
        embedding_texts = [*candidate_names, *targets]
        if preference_text:
            embedding_texts.append(preference_text)
        vectors = encode_texts(embedding_texts)

    candidate_vectors = vectors[:len(candidate_names)] if candidate_names else None
    target_offset = len(candidate_names)
    target_vectors = vectors[target_offset:target_offset + len(targets)] if vectors is not None else None
    preference_vector = vectors[-1] if preference_text and vectors is not None else None

    ranked = []
    for index, recommendation in enumerate(base_recommendations):
        priority = recommendation["priority"].lower()
        importance = PRIORITY_WEIGHTS.get(priority, PRIORITY_WEIGHTS["low"])
        components = {"requirement_importance": {"weight": 0.65, "score": importance}}
        reasons = []
        if priority == "high":
            reasons.append("Marked high priority in the supplied target requirements.")
        elif priority == "medium":
            reasons.append("Marked medium priority in the supplied target requirements.")
        else:
            reasons.append("Listed as a useful skill in the supplied target requirements.")

        if candidate_vectors is not None and target_vectors is not None:
            similarities = candidate_vectors @ target_vectors[index]
            best_index = int(np.argmax(similarities))
            affinity = max(0.0, float(similarities[best_index]))
            components["transferable_skill_affinity"] = {"weight": 0.25, "score": affinity}
            if affinity >= 0.5:
                reasons.append(
                    f"Your existing {candidate_names[best_index]} skill is semantically related "
                    "to this target skill."
                )

        if preference_vector is not None and target_vectors is not None:
            preference_score = max(
                0.0,
                float(np.clip(target_vectors[index] @ preference_vector, -1.0, 1.0)),
            )
            components["preference_alignment"] = {"weight": 0.10, "score": preference_score}
            if preference_score >= 0.35:
                reasons.append("This skill aligns semantically with the preference you entered.")

        total_weight = sum(float(component["weight"]) for component in components.values())
        score = sum(
            float(component["weight"]) * float(component["score"])
            for component in components.values()
        ) / total_weight
        ranked.append({
            **recommendation,
            "recommendation_score": round(score * 100, 1),
            "score_type": "hybrid ranking score, not a probability",
            "components": components,
            "reasons": reasons,
        })

    return sorted(ranked, key=lambda item: item["recommendation_score"], reverse=True)
