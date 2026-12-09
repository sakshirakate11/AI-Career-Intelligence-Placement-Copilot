from collections.abc import Mapping, Sequence

from services.job_matcher import normalize_skill


LEARNING_GUIDES: dict[str, dict[str, str]] = {
    "python": {
        "topic": "Python fundamentals and application development",
        "practice": "Build a small script or service that solves a practical problem.",
    },
    "sql": {
        "topic": "SQL querying, joins, aggregation, and data modeling",
        "practice": "Query a sample relational dataset and write reports with joins and aggregations.",
    },
    "docker": {
        "topic": "Docker images, containers, and compose workflows",
        "practice": "Containerize a small application and run it with a local compose setup.",
    },
    "git": {
        "topic": "Git version control and collaborative workflows",
        "practice": "Use branches, commits, pull requests, and conflict resolution in a small project.",
    },
    "javascript": {
        "topic": "JavaScript language fundamentals and browser programming",
        "practice": "Build an interactive browser feature using events, modules, and asynchronous code.",
    },
    "react": {
        "topic": "React components, state, effects, and composition",
        "practice": "Build a small responsive interface with reusable components and form state.",
    },
    "pandas": {
        "topic": "Pandas data cleaning, transformation, and analysis",
        "practice": "Clean and analyze a real-world CSV dataset, then document the findings.",
    },
    "rest apis": {
        "topic": "REST API design, HTTP methods, and integration patterns",
        "practice": "Design and implement a small CRUD API with validation and error handling.",
    },
}


def _guide_for_skill(skill: str) -> tuple[str, str]:
    guide = LEARNING_GUIDES.get(normalize_skill(skill))
    if guide:
        return guide["topic"], guide["practice"]
    return (
        f"{skill} fundamentals and role-relevant applications",
        f"Complete a small project that uses {skill} and document the key implementation decisions.",
    )


def _missing_skill_entries(missing_skills: object) -> list[tuple[str, str]]:
    if not isinstance(missing_skills, Sequence) or isinstance(missing_skills, (str, bytes)):
        return []

    entries: list[tuple[str, str]] = []
    seen_skills: set[str] = set()
    for item in missing_skills:
        if isinstance(item, Mapping):
            raw_skill = item.get("skill")
            priority = item.get("priority", "Low")
        else:
            raw_skill = item
            priority = "Low"
        if not isinstance(raw_skill, str) or not raw_skill.strip():
            continue
        normalized_skill = normalize_skill(raw_skill)
        if not normalized_skill or normalized_skill in seen_skills:
            continue
        seen_skills.add(normalized_skill)
        entries.append((raw_skill.strip(), str(priority)))
    return entries


def build_learning_recommendations(missing_skills: object) -> list[dict[str, str]]:
    """Create rule-based learning recommendations for analyzer-reported gaps only."""
    recommendations: list[dict[str, str]] = []
    for skill, priority in _missing_skill_entries(missing_skills):
        topic, practice = _guide_for_skill(skill)
        recommendations.append(
            {
                "skill": skill,
                "priority": priority,
                "suggested_learning_topic": topic,
                "suggested_practice_direction": practice,
            }
        )
    return recommendations
