"""Transparent readiness estimate; intentionally not a trained ML prediction."""

from collections.abc import Mapping
from numbers import Real


READINESS_METRICS = (
    ("Resume score", "resume_score"),
    ("Job match score", "job_match_score"),
    ("Target skill coverage", "skill_gap_score"),
    ("Interview practice score", "interview_score"),
)


def calculate_readiness_baseline(metrics: Mapping[str, object]) -> dict[str, object]:
    measured = []
    for label, key in READINESS_METRICS:
        value = metrics.get(key)
        if isinstance(value, Real) and not isinstance(value, bool):
            bounded = max(0.0, min(100.0, float(value)))
            measured.append({"factor": label, "score": round(bounded, 1)})

    if not measured:
        return {
            "score": None,
            "category": "Not enough data",
            "factors": [],
            "method": "Untrained baseline; equal-weight mean of completed application analyses.",
            "trained_model": False,
        }

    score = round(sum(item["score"] for item in measured) / len(measured), 1)
    category = "Developing" if score < 50 else "Progressing" if score < 75 else "Strong"
    return {
        "score": score,
        "category": category,
        "factors": measured,
        "method": "Untrained baseline; equal-weight mean of completed application analyses.",
        "trained_model": False,
    }
