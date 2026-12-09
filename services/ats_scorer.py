from collections.abc import Mapping, Sequence


SCORE_MAXIMUMS = {
    "Contact Information": 10,
    "Education": 10,
    "Technical Skills": 20,
    "Experience": 15,
    "Projects": 15,
    "Certifications": 10,
    "Resume Keywords / Relevance": 10,
    "Resume Completeness and Readability": 10,
}

MISSING_VALUES = {"", "Not detected", "No experience detected", "No projects detected", "No certifications detected"}
ATS_KEYWORDS = (
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "responsibilities",
    "developed",
    "implemented",
)


def _has_value(value: object) -> bool:
    return isinstance(value, str) and value.strip() not in MISSING_VALUES


def _entries(value: object) -> list[Mapping[str, object]]:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return [entry for entry in value if isinstance(entry, Mapping)]
    return []


def score_contact_information(candidate_information: Mapping[str, object]) -> int:
    field_points = {"name": 3, "email": 4, "phone": 3}
    return sum(points for field, points in field_points.items() if _has_value(candidate_information.get(field)))


def score_education(education_information: Mapping[str, object]) -> int:
    field_points = {
        "degree": 4,
        "college_or_university": 3,
        "field_or_specialization": 2,
        "graduation_year": 1,
    }
    return sum(points for field, points in field_points.items() if _has_value(education_information.get(field)))


def score_technical_skills(skills_by_category: Mapping[str, object]) -> int:
    populated_categories = sum(
        1
        for skills in skills_by_category.values()
        if isinstance(skills, Sequence) and not isinstance(skills, (str, bytes)) and skills
    )
    return min(SCORE_MAXIMUMS["Technical Skills"], populated_categories * 4)


def score_experience(experience_information: object) -> int:
    experiences = _entries(experience_information)
    if not experiences:
        return 0

    score = 8
    detail_fields = ("role", "company", "duration", "description")
    detail_count = sum(
        1
        for experience in experiences
        for field in detail_fields
        if _has_value(experience.get(field))
    )
    score += min(7, detail_count)
    return min(SCORE_MAXIMUMS["Experience"], score)


def score_projects(project_information: object) -> int:
    projects = _entries(project_information)
    if not projects:
        return 0

    score = 7
    if any(_has_value(project.get("technologies")) for project in projects):
        score += 4
    if any(_has_value(project.get("description")) for project in projects):
        score += 4
    return min(SCORE_MAXIMUMS["Projects"], score)


def score_certifications(certification_information: object) -> int:
    certifications = _entries(certification_information)
    if not certifications:
        return 0

    score = 5
    if any(_has_value(certification.get("issuer")) for certification in certifications):
        score += 3
    if any(_has_value(certification.get("date")) for certification in certifications):
        score += 2
    return min(SCORE_MAXIMUMS["Certifications"], score)


def score_resume_keywords(resume_text: str) -> int:
    if not resume_text:
        return 0
    matched_keywords = sum(1 for keyword in ATS_KEYWORDS if keyword in resume_text.lower())
    return round(matched_keywords / len(ATS_KEYWORDS) * SCORE_MAXIMUMS["Resume Keywords / Relevance"])


def get_ats_keyword_feedback(resume_text: str) -> dict[str, list[str]]:
    """Return only the rubric keywords found or absent in the supplied resume."""
    normalized_text = resume_text.lower() if isinstance(resume_text, str) else ""
    return {
        "matched": [keyword for keyword in ATS_KEYWORDS if keyword in normalized_text],
        "recommended": [keyword for keyword in ATS_KEYWORDS if keyword not in normalized_text],
    }


def score_completeness_and_readability(resume_text: str) -> int:
    if not resume_text or not resume_text.strip():
        return 0

    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    score = 0
    if len(resume_text.split()) >= 80:
        score += 4
    elif len(resume_text.split()) >= 30:
        score += 2
    if len(lines) >= 8:
        score += 2
    if any(line.startswith(("-", "•", "*")) for line in lines):
        score += 2
    if 20 <= sum(len(line) for line in lines) / len(lines) <= 120:
        score += 2
    return min(SCORE_MAXIMUMS["Resume Completeness and Readability"], score)


def _score_breakdown(
    resume_text: str,
    candidate_information: Mapping[str, object],
    education_information: Mapping[str, object],
    skills_by_category: Mapping[str, object],
    experience_information: object,
    project_information: object,
    certification_information: object,
) -> dict[str, dict[str, int]]:
    scores = {
        "Contact Information": score_contact_information(candidate_information),
        "Education": score_education(education_information),
        "Technical Skills": score_technical_skills(skills_by_category),
        "Experience": score_experience(experience_information),
        "Projects": score_projects(project_information),
        "Certifications": score_certifications(certification_information),
        "Resume Keywords / Relevance": score_resume_keywords(resume_text),
        "Resume Completeness and Readability": score_completeness_and_readability(resume_text),
    }
    return {
        section: {"score": score, "max": SCORE_MAXIMUMS[section]}
        for section, score in scores.items()
    }


def _feedback(
    breakdown: Mapping[str, Mapping[str, int]],
) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    improvements: list[str] = []
    feedback_labels = {
        "Contact Information": "Contact information",
        "Education": "Education details",
        "Technical Skills": "Technical skills",
        "Experience": "Experience details",
        "Projects": "Project portfolio",
        "Certifications": "Certifications",
        "Resume Keywords / Relevance": "Resume keywords and relevance",
        "Resume Completeness and Readability": "Resume completeness and readability",
    }

    for section, values in breakdown.items():
        score = values["score"]
        maximum = values["max"]
        label = feedback_labels[section]
        if score >= maximum * 0.7:
            strengths.append(f"{label} are well represented.")
        else:
            improvements.append(f"Add or strengthen {label.lower()}.")

    return strengths, improvements


def calculate_resume_score(
    resume_text: str,
    candidate_information: Mapping[str, object],
    education_information: Mapping[str, object],
    skills_by_category: Mapping[str, object],
    experience_information: object,
    project_information: object,
    certification_information: object,
) -> dict[str, object]:
    breakdown = _score_breakdown(
        resume_text,
        candidate_information,
        education_information,
        skills_by_category,
        experience_information,
        project_information,
        certification_information,
    )
    total_score = max(
        0,
        min(100, sum(values["score"] for values in breakdown.values())),
    )
    strengths, improvements = _feedback(breakdown)
    return {
        "total_score": total_score,
        "breakdown": breakdown,
        "strengths": strengths,
        "improvements": improvements,
        "ats_keyword_feedback": get_ats_keyword_feedback(resume_text),
    }
