from services.job_matcher import normalize_skills


PRIORITY_HIGH = "High"
PRIORITY_MEDIUM = "Medium"
PRIORITY_LOW = "Low"


def _skill_priority_map(
    required_skills: object,
    preferred_skills: object,
    relevant_skills: object,
    useful_skills: object,
) -> dict[str, str]:
    priorities: dict[str, str] = {}
    for skill in normalize_skills(useful_skills):
        priorities[skill] = PRIORITY_LOW
    for skill in normalize_skills(relevant_skills):
        priorities[skill] = PRIORITY_MEDIUM
    for skill in normalize_skills(preferred_skills):
        priorities[skill] = PRIORITY_MEDIUM
    for skill in normalize_skills(required_skills):
        priorities[skill] = PRIORITY_HIGH
    return priorities


def get_skill_priority(
    skill: object,
    required_skills: object = None,
    preferred_skills: object = None,
    relevant_skills: object = None,
    useful_skills: object = None,
) -> str:
    normalized_skill = normalize_skills([skill])
    if not normalized_skill:
        return PRIORITY_LOW
    return _skill_priority_map(
        required_skills,
        preferred_skills,
        relevant_skills,
        useful_skills,
    ).get(normalized_skill[0], PRIORITY_LOW)


def _percentage(numerator: int, denominator: int) -> int:
    if denominator == 0:
        return 0
    return round(numerator / denominator * 100)


def analyze_skill_gap(
    candidate_skills: object,
    required_skills: object = None,
    preferred_skills: object = None,
    relevant_skills: object = None,
    useful_skills: object = None,
) -> dict[str, object]:
    """Compare extracted candidate skills with a target job's skill requirements."""
    candidate_skill_set = set(normalize_skills(candidate_skills))
    priorities = _skill_priority_map(
        required_skills,
        preferred_skills,
        relevant_skills,
        useful_skills,
    )
    target_skills = sorted(priorities)
    matched_skills = [skill for skill in target_skills if skill in candidate_skill_set]
    missing_skills = [
        {
            "skill": skill,
            "priority": priorities[skill],
        }
        for skill in target_skills
        if skill not in candidate_skill_set
    ]
    match_percentage = _percentage(len(matched_skills), len(target_skills))

    return {
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "match_percentage": match_percentage,
        "skill_gap_percentage": 100 - match_percentage if target_skills else 0,
    }
