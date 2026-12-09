from collections.abc import Mapping, Sequence

from services.job_matcher import normalize_skills
from services.resume_analyzer import (
    detect_skills,
    extract_education_information,
    extract_experience_information,
    extract_project_information,
)
from services.skill_gap_analyzer import analyze_skill_gap


NOT_SPECIFIED = "Not specified"
BEGINNER = "Beginner"
STUDENT_FRESHER = "Student / Fresher"
JUNIOR = "Junior"
INTERMEDIATE = "Intermediate"
ADVANCED = "Advanced"

_PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def _experience_count(experience_information: object) -> int:
    if not isinstance(experience_information, Sequence) or isinstance(
        experience_information, (str, bytes)
    ):
        return 0
    return sum(isinstance(entry, Mapping) for entry in experience_information)


def _has_education_information(education_information: object) -> bool:
    if not isinstance(education_information, Mapping):
        return False
    return any(
        isinstance(value, str)
        and value.strip()
        and value.strip().lower() != "not detected"
        for value in education_information.values()
    )


def _project_count(project_information: object) -> int:
    if not isinstance(project_information, Sequence) or isinstance(
        project_information, (str, bytes)
    ):
        return 0
    return sum(isinstance(project, Mapping) for project in project_information)


def _current_career_level(
    education_information: object,
    experience_information: object,
    candidate_skills: object,
    project_information: object,
) -> str:
    experience_count = _experience_count(experience_information)
    skill_count = len(normalize_skills(candidate_skills))
    project_count = _project_count(project_information)
    has_education = _has_education_information(education_information)

    if experience_count >= 4 or (experience_count >= 2 and skill_count >= 5):
        return ADVANCED
    if experience_count >= 2 or (
        experience_count == 1 and (skill_count >= 4 or project_count >= 1)
    ):
        return INTERMEDIATE
    if experience_count == 1:
        return JUNIOR
    if has_education and (skill_count > 0 or project_count > 0):
        return STUDENT_FRESHER
    if skill_count > 0 or project_count > 0:
        return BEGINNER
    return STUDENT_FRESHER if has_education else BEGINNER


def _target_role_label(target_role: object) -> str:
    if isinstance(target_role, str) and target_role.strip():
        return target_role.strip()
    return NOT_SPECIFIED


def _candidate_skills(
    candidate_skills: object,
    resume_text: str,
) -> object:
    if candidate_skills is not None:
        return candidate_skills
    return detect_skills(resume_text)


def _ordered_missing_skills(missing_skills: object) -> list[dict[str, str]]:
    if not isinstance(missing_skills, Sequence) or isinstance(
        missing_skills, (str, bytes)
    ):
        return []

    entries = []
    for item in missing_skills:
        if not isinstance(item, Mapping):
            continue
        skill = item.get("skill")
        priority = item.get("priority", "Low")
        if not isinstance(skill, str) or not skill.strip():
            continue
        if not isinstance(priority, str) or priority not in _PRIORITY_ORDER:
            priority = "Low"
        entries.append({"skill": skill, "priority": priority})

    return sorted(
        entries,
        key=lambda item: (_PRIORITY_ORDER[item["priority"]], item["skill"]),
    )


def _skills_for_priorities(
    missing_skills: list[dict[str, str]],
    priorities: set[str],
) -> list[str]:
    return [
        item["skill"]
        for item in missing_skills
        if item["priority"] in priorities
    ]


def _phase_topics(skills: list[str]) -> list[str]:
    return skills or ["No missing skills identified for this target role."]


def _build_learning_phases(
    missing_skills: list[dict[str, str]],
) -> list[dict[str, object]]:
    high_priority = _skills_for_priorities(missing_skills, {"High"})
    high_and_medium = _skills_for_priorities(missing_skills, {"High", "Medium"})
    all_missing = [item["skill"] for item in missing_skills]
    phases = (
        (
            "Foundation",
            "Build the baseline needed for the target role.",
            high_priority,
            "Review foundational concepts for",
        ),
        (
            "Skill Development",
            "Strengthen the highest-priority gaps through deliberate practice.",
            high_and_medium,
            "Practice and apply",
        ),
        (
            "Project Building",
            "Create evidence of capability in the missing target-role skills.",
            all_missing,
            "Build a small project demonstrating",
        ),
        (
            "Job Preparation",
            "Prepare application materials around the remaining skill gaps.",
            high_and_medium,
            "Update resume and portfolio evidence for",
        ),
        (
            "Interview Preparation",
            "Practice explaining and applying the target-role skill gaps.",
            all_missing,
            "Practice explaining solutions involving",
        ),
    )

    learning_phases = []
    for phase_name, objective, skills, activity_prefix in phases:
        topics = _phase_topics(skills)
        if skills:
            activities = [f"{activity_prefix}: {', '.join(skills)}."]
        else:
            activities = ["Review your current strengths and maintain readiness for this phase."]
        learning_phases.append(
            {
                "phase_name": phase_name,
                "main_objective": objective,
                "skills_topics": topics,
                "suggested_activities": activities,
            }
        )
    return learning_phases


def _plan_topics(skills: list[str]) -> list[str]:
    return skills or ["No missing skills identified for this target role."]


def _build_development_plan(
    missing_skills: list[dict[str, str]],
) -> list[dict[str, object]]:
    high_priority = _skills_for_priorities(missing_skills, {"High"})
    medium_and_low = _skills_for_priorities(missing_skills, {"Medium", "Low"})
    all_missing = [item["skill"] for item in missing_skills]
    plan_data = (
        (
            "First 30 Days",
            "highest_priority_skills",
            high_priority,
            "learning_goals",
            "Learn the fundamentals of",
            "practice_activities",
            "Practice the highest-priority gaps through focused exercises:",
        ),
        (
            "Days 31-60",
            "intermediate_skill_development",
            medium_and_low,
            "project_building_activities",
            "Build a project that demonstrates",
            "practical_application",
            "Apply the missing skills in a practical workflow:",
        ),
        (
            "Days 61-90",
            "advanced_preparation",
            all_missing,
            "resume_job_preparation",
            "Document evidence of capability in",
            "interview_preparation",
            "Practice explaining and applying:",
        ),
    )

    development_plan = []
    for (
        period,
        first_label,
        first_skills,
        second_label,
        second_prefix,
        third_label,
        third_prefix,
    ) in plan_data:
        first_topics = _plan_topics(first_skills)
        second_topics = _plan_topics(
            first_skills if period == "First 30 Days" else all_missing
        )
        third_topics = _plan_topics(first_skills)
        development_plan.append(
            {
                "period": period,
                first_label: first_topics,
                second_label: [
                    f"{second_prefix} {', '.join(second_topics)}."
                    if second_topics != _plan_topics([])
                    else "No missing skills identified for this target role."
                ],
                third_label: [
                    f"{third_prefix} {', '.join(third_topics)}."
                    if third_topics != _plan_topics([])
                    else "No missing skills identified for this target role."
                ],
            }
        )
    return development_plan


def _project_recommendation_title(skill: str) -> str:
    titles = {
        "docker": "Containerized Service Project",
        "fastapi": "FastAPI Backend Service",
        "javascript": "Interactive JavaScript Application",
        "machine learning": "Machine Learning Prediction Project",
        "pandas": "Data Analysis Workflow",
        "python": "Python Automation Project",
        "react": "React Interactive Application",
        "sql": "SQL Reporting Application",
    }
    return titles.get(skill.lower(), f"{skill.title()} Practice Project")


def _build_project_recommendations(
    missing_skills: list[dict[str, str]],
) -> list[dict[str, object]]:
    recommendations = []
    for item in missing_skills:
        if item["priority"] != "High":
            continue
        skill = item["skill"]
        difficulty = (
            "Advanced"
            if skill.lower() in {"deep learning", "generative ai", "kubernetes", "rag"}
            else "Intermediate"
        )
        recommendations.append(
            {
                "project_title": _project_recommendation_title(skill),
                "skills_practiced": [skill],
                "why_useful": f"Builds practical evidence for the missing high-priority skill: {skill}.",
                "suggested_difficulty": difficulty,
            }
        )
    return recommendations


def _milestone(
    category: str,
    title: str,
    description: str,
    related_skill_or_activity: str,
) -> dict[str, object]:
    return {
        "milestone_id": f"{category.lower()}:{title.lower()}",
        "category": category,
        "milestone_title": title,
        "description": description,
        "related_skill_or_activity": related_skill_or_activity,
        "completion_status": False,
    }


def _build_milestones(
    target_role: str,
    missing_skills: list[dict[str, str]],
    project_recommendations: list[dict[str, object]],
) -> list[dict[str, object]]:
    milestones = []
    for item in missing_skills:
        skill = item["skill"]
        milestones.append(
            _milestone(
                "Skills",
                f"Learn {skill}",
                f"Address the {item['priority'].lower()}-priority skill gap for the target role.",
                skill,
            )
        )

    for recommendation in project_recommendations:
        skills = recommendation["skills_practiced"]
        milestones.append(
            _milestone(
                "Projects",
                f"Complete {recommendation['project_title']}",
                recommendation["why_useful"],
                ", ".join(skills),
            )
        )

    role = target_role or NOT_SPECIFIED
    missing_labels = ", ".join(item["skill"] for item in missing_skills)
    related_topics = missing_labels or role
    milestones.extend(
        (
            _milestone(
                "Resume",
                f"Update resume for {role}",
                "Document evidence from the roadmap learning and project activities.",
                related_topics,
            ),
            _milestone(
                "Applications",
                f"Apply for {role} opportunities",
                "Use the target role and completed roadmap work to guide applications.",
                role,
            ),
            _milestone(
                "Interviews",
                f"Practice {role} interviews",
                "Prepare to discuss the target role and the skills identified in the roadmap.",
                related_topics,
            ),
        )
    )
    return milestones


def generate_career_roadmap(
    target_role: str = "",
    candidate_skills: object = None,
    required_skills: object = None,
    preferred_skills: object = None,
    relevant_skills: object = None,
    useful_skills: object = None,
    resume_text: str = "",
    experience_information: object = None,
    education_information: object = None,
    project_information: object = None,
) -> dict[str, object]:
    """Generate a deterministic roadmap from extracted resume and job data."""
    extracted_skills = _candidate_skills(candidate_skills, resume_text)
    extracted_experience = (
        experience_information
        if experience_information is not None
        else extract_experience_information(resume_text)
    )
    extracted_education = (
        education_information
        if education_information is not None
        else extract_education_information(resume_text)
    )
    extracted_projects = (
        project_information
        if project_information is not None
        else extract_project_information(resume_text)
    )
    skill_gap = analyze_skill_gap(
        extracted_skills,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        relevant_skills=relevant_skills,
        useful_skills=useful_skills,
    )
    ordered_missing = _ordered_missing_skills(skill_gap.get("missing_skills"))
    project_recommendations = _build_project_recommendations(ordered_missing)

    return {
        "current_career_level": _current_career_level(
            extracted_education,
            extracted_experience,
            extracted_skills,
            extracted_projects,
        ),
        "target_role": _target_role_label(target_role),
        "current_strengths": normalize_skills(extracted_skills),
        "matched_skills": skill_gap.get("matched_skills", []),
        "skills_to_learn": [item["skill"] for item in ordered_missing],
        "priority_skills": ordered_missing,
        "recommended_learning_order": [
            item["skill"] for item in ordered_missing
        ],
        "learning_phases": _build_learning_phases(ordered_missing),
        "development_plan": _build_development_plan(ordered_missing),
        "project_recommendations": project_recommendations,
        "milestones": _build_milestones(
            _target_role_label(target_role),
            ordered_missing,
            project_recommendations,
        ),
    }