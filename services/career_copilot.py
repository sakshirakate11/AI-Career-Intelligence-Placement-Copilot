"""Rule-based career guidance built from the application's existing results."""

import re
from collections.abc import Mapping, Sequence


RESUME_IMPROVEMENT = "Resume improvement"
JOB_MATCHING = "Job matching"
SKILL_DEVELOPMENT = "Skill development"
CAREER_ROADMAP = "Career roadmap"
INTERVIEW_PREPARATION = "Interview preparation"
GENERAL_CAREER_GUIDANCE = "General career guidance"

_INTENT_RULES = (
    (RESUME_IMPROVEMENT, ("resume", "cv", "ats", "bullet point", "resume score")),
    (JOB_MATCHING, ("job", "role fit", "suitable role", "matching role", "apply")),
    (SKILL_DEVELOPMENT, ("skill gap", "learn", "learning", "missing skill", "improve my skill")),
    (CAREER_ROADMAP, ("roadmap", "career path", "career plan", "long term", "next step")),
    (INTERVIEW_PREPARATION, ("interview", "mock interview", "interview question")),
)

_ALIASES = {
    "resume": ("resume_intelligence", "resume_analysis", "resume"),
    "score": ("ai_resume_score", "resume_score_result", "resume_score", "score_result", "ats_score"),
    "jobs": ("job_matching", "job_match_result", "job_match", "job_match_score", "sample_match_results"),
    "skills": ("skill_gap_analysis", "skill_gap_result", "skill_gap", "skills_gap"),
    "roadmap": ("career_roadmap", "career_roadmap_result", "roadmap"),
    "interview": ("interview_preparation", "interview_prep_result", "interview_prep"),
}

_MISSING_VALUES = {
    "", "not detected", "not specified", "no experience detected",
    "no projects detected", "no certifications detected",
}


def _text_values(value: object) -> list[str]:
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, Mapping):
        return [str(item).strip() for item in value.values() if str(item).strip()]
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [item.strip() for item in value if isinstance(item, str) and item.strip()]
    return []


def _present(value: object) -> bool:
    if isinstance(value, str):
        return value.strip().lower() not in _MISSING_VALUES
    if isinstance(value, Mapping):
        return any(_present(item) for item in value.values())
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return any(_present(item) for item in value)
    return value is not None


def _entries(value: object) -> list[Mapping[str, object]]:
    if isinstance(value, Mapping):
        return [value]
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [item for item in value if isinstance(item, Mapping)]
    return []


def _first(data: Mapping[str, object], names: tuple[str, ...]) -> object:
    for name in names:
        if name in data and _present(data[name]):
            return data[name]
    return None


def _find_source(career_data: Mapping[str, object], source: str) -> object:
    for alias in _ALIASES[source]:
        if alias in career_data and _present(career_data[alias]):
            return career_data[alias]
    return None


def _source_map(career_data: Mapping[str, object]) -> dict[str, object]:
    return {
        source: value
        for source in _ALIASES
        if (value := _find_source(career_data, source)) is not None
    }


def detect_intent(question: str) -> str:
    """Detect intent using ordered, transparent keyword rules."""
    normalized = re.sub(r"\s+", " ", question.lower()).strip() if isinstance(question, str) else ""
    for intent, keywords in _INTENT_RULES:
        if any(keyword in normalized for keyword in keywords):
            return intent
    return GENERAL_CAREER_GUIDANCE


def _resume_guidance(resume: object, score: object) -> dict[str, object]:
    resume_data = resume if isinstance(resume, Mapping) else {}
    score_data = score if isinstance(score, Mapping) else {}
    breakdown = score_data.get("breakdown", {})
    weak_sections = []
    if isinstance(breakdown, Mapping):
        for section, values in breakdown.items():
            if isinstance(values, Mapping) and values.get("score") is not None and values.get("max"):
                if values["score"] < values["max"]:
                    weak_sections.append(f"Strengthen {section}: {values['score']}/{values['max']}.")

    skills = _first(resume_data, ("detected_skills", "skills_by_category", "skills", "candidate_skills"))
    projects = _first(resume_data, ("project_information", "projects"))
    certifications = _first(resume_data, ("certification_information", "certifications"))
    return {
        "ai_resume_score": score_data.get("total_score", score_data.get("score", "Not available yet")),
        "score_breakdown": breakdown if isinstance(breakdown, Mapping) else {},
        "resume_strengths": _text_values(score_data.get("strengths")),
        "areas_for_improvement": _text_values(score_data.get("improvements")),
        "score_based_guidance": weak_sections,
        "detected_skills": skills if _present(skills) else "Not available yet",
        "projects": projects if _present(projects) else "Not available yet",
        "certifications": certifications if _present(certifications) else "Not available yet",
    }


def _role_guidance(resume: object, jobs: object, skills: object) -> dict[str, object]:
    resume_data = resume if isinstance(resume, Mapping) else {}
    skill_data = skills if isinstance(skills, Mapping) else {}
    return {
        "candidate_skills": _first(resume_data, ("detected_skills", "skills_by_category", "skills", "candidate_skills")) or "Not available yet",
        "education": _first(resume_data, ("education_information", "education")) or "Not available yet",
        "experience": _first(resume_data, ("experience_information", "experience")) or "Not available yet",
        "job_matching_results": jobs if _present(jobs) else "Not available yet",
        "matched_skills": skill_data.get("matched_skills", "Not available yet"),
        "skill_gap_for_role": skill_data.get("missing_skills", "Not available yet"),
    }


def _skill_guidance(skills: object, roadmap: object) -> dict[str, object]:
    skill_data = skills if isinstance(skills, Mapping) else {}
    roadmap_data = roadmap if isinstance(roadmap, Mapping) else {}
    missing = skill_data.get("missing_skills", roadmap_data.get("skills_to_learn", []))
    priorities = skill_data.get("priority_skills", roadmap_data.get("priority_skills", missing))
    topics = roadmap_data.get("recommended_learning_order")
    if not _present(topics):
        topics = [item.get("skill") for item in _entries(priorities) if item.get("skill")]
    return {
        "missing_skills": missing if _present(missing) else "Not available yet",
        "skill_priorities": priorities if _present(priorities) else "Not available yet",
        "recommended_learning_topics": topics if _present(topics) else "Not available yet",
    }


def _roadmap_guidance(roadmap: object) -> dict[str, object]:
    data = roadmap if isinstance(roadmap, Mapping) else {}
    fields = (
        "current_career_level", "target_role", "current_strengths", "skills_to_learn",
        "learning_phases", "development_plan", "project_recommendations", "milestones",
    )
    return {field: data.get(field, "Not available yet") for field in fields}


def _interview_guidance(interview: object) -> dict[str, object]:
    data = interview if isinstance(interview, Mapping) else {}
    fields = (
        "target_role", "technical_interview_topics", "technical_questions",
        "hr_interview_topics", "skill_based_questions", "project_based_questions",
        "resume_based_questions", "difficulty_level",
    )
    return {field: data.get(field, "Not available yet") for field in fields}


def _next_action(intent: str, sources: Mapping[str, object], guidance: Mapping[str, object]) -> str:
    if intent == RESUME_IMPROVEMENT and _present(sources.get("score")):
        improvements = guidance.get("areas_for_improvement") or guidance.get("score_based_guidance")
        return f"Improve the first listed resume issue: {improvements[0]}" if improvements else "Review the resume score breakdown and strengthen the lowest-scoring section."
    if intent == SKILL_DEVELOPMENT and _present(guidance.get("missing_skills")):
        priorities = guidance.get("skill_priorities")
        if isinstance(priorities, Sequence) and not isinstance(priorities, (str, bytes)) and priorities:
            first = priorities[0].get("skill") if isinstance(priorities[0], Mapping) else priorities[0]
            return f"Learn and practice the highest-priority skill: {first}."
        return "Start with the first missing skill and apply it in a small project."
    actions = {
        JOB_MATCHING: "Review the strongest matching role and apply after checking its remaining skill gaps.",
        CAREER_ROADMAP: "Follow the first incomplete roadmap phase or milestone.",
        INTERVIEW_PREPARATION: "Practice one technical or behavioral question for the target role.",
        GENERAL_CAREER_GUIDANCE: "Complete the next available career analysis and act on its highest-priority finding.",
    }
    return actions.get(
    intent,
    "Review your current career insights and complete the next recommended career action."
)


def answer_career_question(question: str, career_data: Mapping[str, object] | None = None) -> dict[str, object]:
    """Return evidence-based guidance without external services or invented data."""
    data = career_data if isinstance(career_data, Mapping) else {}
    intent = detect_intent(question if isinstance(question, str) else "")
    sources = _source_map(data)
    resume_guidance = _resume_guidance(sources.get("resume"), sources.get("score"))
    if intent == RESUME_IMPROVEMENT:
        guidance = resume_guidance
    elif intent == JOB_MATCHING:
        guidance = _role_guidance(sources.get("resume"), sources.get("jobs"), sources.get("skills"))
    elif intent == SKILL_DEVELOPMENT:
        guidance = _skill_guidance(sources.get("skills"), sources.get("roadmap"))
    elif intent == CAREER_ROADMAP:
        guidance = _roadmap_guidance(sources.get("roadmap"))
    elif intent == INTERVIEW_PREPARATION:
        guidance = _interview_guidance(sources.get("interview"))
    else:
        guidance = {
            "resume": resume_guidance,
            "role_guidance": _role_guidance(sources.get("resume"), sources.get("jobs"), sources.get("skills")),
            "skill_development": _skill_guidance(sources.get("skills"), sources.get("roadmap")),
            "roadmap": _roadmap_guidance(sources.get("roadmap")),
            "interview": _interview_guidance(sources.get("interview")),
        }
    available = {name: value for name, value in sources.items() if _present(value)}
    next_action = _next_action(intent, sources, guidance)
    if not available:
        next_action = "Career data is not available yet. Complete Resume Analysis or another career analysis page before choosing a personalized next action."
    return {
        "intent": intent,
        "relevant_career_information": available,
        "career_guidance": guidance,
        "recommended_next_action": next_action,
    }