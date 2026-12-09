import re
from collections.abc import Mapping, Sequence
from datetime import date


REQUIRED_SKILLS_MAX = 50
PREFERRED_SKILLS_MAX = 20
EDUCATION_MAX = 15
EXPERIENCE_MAX = 15

MISSING_VALUES = {
    "",
    "Not detected",
    "No experience detected",
}


def normalize_skill(skill: object) -> str:
    if not isinstance(skill, str):
        return ""
    normalized = re.sub(r"[^a-z0-9+#]+", " ", skill.lower()).strip()
    return re.sub(r"\s+", " ", normalized)


def normalize_skills(skills: object) -> list[str]:
    raw_skills: list[object] = []
    if isinstance(skills, Mapping):
        for category_skills in skills.values():
            if isinstance(category_skills, Sequence) and not isinstance(category_skills, (str, bytes)):
                raw_skills.extend(category_skills)
            elif isinstance(category_skills, str):
                raw_skills.append(category_skills)
    elif isinstance(skills, Sequence) and not isinstance(skills, (str, bytes)):
        raw_skills.extend(skills)
    elif isinstance(skills, str):
        raw_skills.append(skills)

    unique_skills = {normalized for skill in raw_skills if (normalized := normalize_skill(skill))}
    return sorted(unique_skills)


def _skill_lookup(skills: object) -> dict[str, str]:
    lookup: dict[str, str] = {}
    raw_skills: list[object] = []
    if isinstance(skills, Mapping):
        for category_skills in skills.values():
            if isinstance(category_skills, Sequence) and not isinstance(category_skills, (str, bytes)):
                raw_skills.extend(category_skills)
            elif isinstance(category_skills, str):
                raw_skills.append(category_skills)
    elif isinstance(skills, Sequence) and not isinstance(skills, (str, bytes)):
        raw_skills.extend(skills)
    elif isinstance(skills, str):
        raw_skills.append(skills)

    for skill in raw_skills:
        normalized = normalize_skill(skill)
        if normalized and normalized not in lookup:
            lookup[normalized] = str(skill).strip()
    return lookup


def compare_skills(candidate_skills: object, job_skills: object) -> dict[str, list[str]]:
    candidate_lookup = _skill_lookup(candidate_skills)
    job_lookup = _skill_lookup(job_skills)
    matched = [job_lookup[skill] for skill in sorted(job_lookup) if skill in candidate_lookup]
    missing = [job_lookup[skill] for skill in sorted(job_lookup) if skill not in candidate_lookup]
    return {"matched": matched, "missing": missing}


def compare_required_skills(candidate_skills: object, required_skills: object) -> dict[str, list[str]]:
    return compare_skills(candidate_skills, required_skills)


def compare_preferred_skills(candidate_skills: object, preferred_skills: object) -> dict[str, list[str]]:
    return compare_skills(candidate_skills, preferred_skills)


def get_matched_skills(
    candidate_skills: object,
    required_skills: object,
    preferred_skills: object = None,
) -> dict[str, list[str]]:
    return {
        "required": compare_required_skills(candidate_skills, required_skills)["matched"],
        "preferred": compare_preferred_skills(candidate_skills, preferred_skills)["matched"],
    }


def get_missing_skills(
    candidate_skills: object,
    required_skills: object,
    preferred_skills: object = None,
) -> dict[str, list[str]]:
    return {
        "required": compare_required_skills(candidate_skills, required_skills)["missing"],
        "preferred": compare_preferred_skills(candidate_skills, preferred_skills)["missing"],
    }


def _has_value(value: object) -> bool:
    return isinstance(value, str) and value.strip() not in MISSING_VALUES


def _experience_entries(experience_information: object) -> list[Mapping[str, object]]:
    if isinstance(experience_information, Sequence) and not isinstance(experience_information, (str, bytes)):
        return [entry for entry in experience_information if isinstance(entry, Mapping)]
    return []


def score_education_match(education_information: object) -> int:
    if not isinstance(education_information, Mapping):
        return 0
    fields = (
        "degree",
        "college_or_university",
        "field_or_specialization",
        "graduation_year",
    )
    present_fields = sum(_has_value(education_information.get(field)) for field in fields)
    return round(present_fields / len(fields) * EDUCATION_MAX)


def _estimate_experience_years(experience_information: object) -> float:
    entries = _experience_entries(experience_information)
    estimates: list[float] = []
    for entry in entries:
        duration = entry.get("duration")
        if not isinstance(duration, str):
            continue
        explicit_years = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*years?", duration, re.IGNORECASE)
        if explicit_years:
            estimates.append(float(explicit_years.group(1)))
            continue

        years = [int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", duration)]
        if years:
            end_year = date.today().year if re.search(r"present|current", duration, re.IGNORECASE) else years[-1]
            estimates.append(max(0.0, end_year - years[0]))
    return sum(estimates)


def _required_experience_years(requirement: object) -> float | None:
    if isinstance(requirement, (int, float)) and requirement >= 0:
        return float(requirement)
    if isinstance(requirement, str):
        match = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*years?", requirement, re.IGNORECASE)
        if match:
            return float(match.group(1))
    return None


def score_experience_match(
    experience_information: object,
    job_experience_requirement: object = None,
) -> int:
    entries = _experience_entries(experience_information)
    required_years = _required_experience_years(job_experience_requirement)
    if required_years is None:
        return EXPERIENCE_MAX if entries else 0
    if not entries:
        return 0

    estimated_years = _estimate_experience_years(experience_information)
    if estimated_years >= required_years:
        return EXPERIENCE_MAX
    if estimated_years > 0 or entries:
        return round(EXPERIENCE_MAX / 2)
    return 0


def _score_skill_group(
    comparison: Mapping[str, Sequence[str]],
    maximum: int,
    job_skills: object,
) -> int:
    job_skill_count = len(_skill_lookup(job_skills))
    if job_skill_count == 0:
        return 0
    matched_count = len(comparison.get("matched", []))
    return round(matched_count / job_skill_count * maximum)


def build_match_summary(
    job_title: str,
    score: int,
    matched_skills: Mapping[str, Sequence[str]],
    missing_skills: Mapping[str, Sequence[str]],
) -> str:
    title = job_title.strip() if isinstance(job_title, str) and job_title.strip() else "this role"
    matched_required = list(matched_skills.get("required", []))
    missing_required = list(missing_skills.get("required", []))
    summary = f"Match for {title}: {score}/100."
    if matched_required:
        summary += f" Matched required skills: {', '.join(matched_required)}."
    if missing_required:
        summary += f" Missing required skills: {', '.join(missing_required)}."
    if not matched_required and not missing_required:
        summary += " No required skills were provided for comparison."
    return summary


def calculate_job_match_score(
    candidate_skills: object,
    candidate_education: object,
    candidate_experience: object,
    job_title: str,
    required_skills: object = None,
    preferred_skills: object = None,
    job_experience_requirement: object = None,
) -> dict[str, object]:
    required_comparison = compare_required_skills(candidate_skills, required_skills)
    preferred_comparison = compare_preferred_skills(candidate_skills, preferred_skills)
    matched_skills = {
        "required": required_comparison["matched"],
        "preferred": preferred_comparison["matched"],
    }
    missing_skills = {
        "required": required_comparison["missing"],
        "preferred": preferred_comparison["missing"],
    }

    breakdown = {
        "Required skills": {
            "score": _score_skill_group(required_comparison, REQUIRED_SKILLS_MAX, required_skills),
            "max": REQUIRED_SKILLS_MAX,
        },
        "Preferred skills": {
            "score": _score_skill_group(preferred_comparison, PREFERRED_SKILLS_MAX, preferred_skills),
            "max": PREFERRED_SKILLS_MAX,
        },
        "Education": {
            "score": score_education_match(candidate_education),
            "max": EDUCATION_MAX,
        },
        "Experience": {
            "score": score_experience_match(candidate_experience, job_experience_requirement),
            "max": EXPERIENCE_MAX,
        },
    }
    total_score = max(0, min(100, sum(values["score"] for values in breakdown.values())))
    return {
        "job_title": job_title,
        "score": total_score,
        "breakdown": breakdown,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "summary": build_match_summary(job_title, total_score, matched_skills, missing_skills),
    }
