"""Explainable rule-based fit plus an explicitly separate semantic score."""

from collections.abc import Mapping, Sequence

from services.ats_scorer import calculate_resume_score
from services.job_matcher import calculate_job_match_score, normalize_skills
from services.semantic_engine import semantic_job_match


def evaluate_job_description(
    *,
    resume_text: str,
    candidate_skills: object,
    candidate_education: object,
    candidate_experience: object,
    candidate_projects: object,
    candidate_information: object,
    candidate_certifications: object,
    job_title: str,
    job_description: str,
    required_skills: object = None,
    preferred_skills: object = None,
    experience_requirement: object = None,
    resume_score: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Score only against requirements and description supplied by the user."""
    if not resume_text.strip():
        raise ValueError("No resume text or extracted candidate profile is available.")
    if not job_description.strip():
        raise ValueError("Provide a real job description before matching.")

    rule_match = calculate_job_match_score(
        candidate_skills=candidate_skills,
        candidate_education=candidate_education,
        candidate_experience=candidate_experience,
        job_title=job_title,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        job_experience_requirement=experience_requirement,
    )
    semantic = semantic_job_match(resume_text, job_description)

    required = normalize_skills(required_skills)
    preferred = normalize_skills(preferred_skills)
    matched = rule_match["matched_skills"]
    matched_count = len(matched["required"]) + len(matched["preferred"])
    keyword_count = len(required) + len(preferred)
    keyword_coverage = round(matched_count / keyword_count * 100) if keyword_count else None

    score_data = resume_score if isinstance(resume_score, Mapping) else {}
    generic_resume_score = score_data.get("total_score")
    if not isinstance(generic_resume_score, (int, float)):
        generic_resume_score = calculate_resume_score(
            resume_text=resume_text,
            candidate_information=candidate_information if isinstance(candidate_information, Mapping) else {},
            education_information=candidate_education if isinstance(candidate_education, Mapping) else {},
            skills_by_category=candidate_skills if isinstance(candidate_skills, Mapping) else {},
            experience_information=candidate_experience,
            project_information=candidate_projects,
            certification_information=candidate_certifications,
        )["total_score"]

    project_entries = (
        [candidate_projects]
        if isinstance(candidate_projects, Mapping)
        else candidate_projects
        if isinstance(candidate_projects, Sequence) and not isinstance(candidate_projects, (str, bytes))
        else []
    )
    project_fragments = []
    for project in project_entries:
        if isinstance(project, Mapping):
            project_fragments.extend(
                str(project[field]).strip()
                for field in ("name", "title", "technologies", "description")
                if project.get(field)
            )
        elif isinstance(project, str) and project.strip():
            project_fragments.append(project.strip())
    project_relevance = None
    if project_fragments:
        project_relevance = semantic_job_match(
            " ".join(project_fragments),
            job_description,
        )["similarity_score"]

    rule_score = rule_match["score"]
    components: dict[str, dict[str, object]] = {
        "Semantic resume relevance": {"weight": 40, "score": semantic["similarity_score"]},
        "Rule-based skills, education, and experience fit": {"weight": 25, "score": rule_score},
        "Resume completeness": {"weight": 20, "score": generic_resume_score},
    }
    if project_relevance is not None:
        components["Project relevance"] = {"weight": 10, "score": project_relevance}
    if keyword_coverage is not None:
        components["Explicit keyword coverage"] = {"weight": 5, "score": keyword_coverage}
    available_weight = sum(int(item["weight"]) for item in components.values())
    ats_score = round(
        sum(float(item["weight"]) * float(item["score"]) for item in components.values())
        / available_weight
    )
    return {
        "job_title": job_title,
        "ats_compatibility_score": ats_score,
        "ats_score_disclaimer": (
            "Explainable project estimate only; not an employer ATS result or hiring probability."
        ),
        "score_formula": (
            "Weighted mean of available components: resume semantic relevance (40%), "
            "rule-based fit (25%), resume completeness (20%), project relevance (10%), "
            "and explicitly supplied keyword coverage (5%). Missing optional components "
            "are excluded and remaining weights are renormalized."
        ),
        "semantic_relevance": semantic,
        "project_relevance": project_relevance,
        "ats_score_components": components,
        "job_specific_keyword_coverage": keyword_coverage,
        "matched_skills": rule_match["matched_skills"],
        "missing_skills": rule_match["missing_skills"],
        "rule_based_fit_score": rule_score,
        "rule_based_breakdown": rule_match["breakdown"],
        "generic_resume_score": generic_resume_score,
        "project_relevance_note": (
            "Cosine similarity between extracted project details and the supplied job "
            "description; it does not judge project quality."
        ),
        "candidate_project_count": len(candidate_projects) if isinstance(candidate_projects, list) else 0,
    }
