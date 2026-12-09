import json
from pathlib import Path

import streamlit as st
from utils.navigation import require_authenticated_page
from utils.navigation import persist_user_result

from services.job_intelligence import evaluate_job_description
from services.job_catalog import load_configured_jobs
from services.job_matcher import calculate_job_match_score, normalize_skills
from services.resume_parser import extract_text_from_document
from services.resume_analyzer import detect_skills
from services.semantic_engine import SemanticModelUnavailable


st.set_page_config(page_title="Job Matching | AI Career Intelligence", page_icon="💼", layout="wide")
require_authenticated_page("Job Matching")


st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] { background: #f7f9fc; }
    .match-hero { padding: 1.2rem 0 1.6rem; }
    .match-hero h1 { margin-bottom: .35rem; color: #172554; }
    .match-hero p { color: #64748b; font-size: 1.05rem; }
    .panel { padding: 1.25rem; border: 1px solid #e2e8f0; border-radius: 14px; background: #ffffff; box-shadow: 0 8px 24px rgba(15, 23, 42, .04); }
    .skill-chip { display: inline-block; margin: .2rem .35rem .2rem 0; padding: .35rem .65rem; border-radius: 999px; background: #eef2ff; color: #3730a3; font-size: .85rem; }
    .result-summary { padding: 1rem; border-left: 4px solid #4f46e5; border-radius: 8px; background: #eef2ff; color: #1e1b4b; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _resume_profile() -> tuple[object, object, object, object, object, object, bool]:
    profile = st.session_state.get("resume_intelligence", {})
    if not isinstance(profile, dict):
        profile = {}

    candidate_skills = st.session_state.get(
        "candidate_skills",
        profile.get(
            "detected_skills",
            st.session_state.get("detected_skills", st.session_state.get("skills_by_category", {})),
        ),
    )
    candidate_education = st.session_state.get(
        "candidate_education",
        profile.get("education_information", st.session_state.get("education_information", {})),
    )
    candidate_experience = st.session_state.get(
        "candidate_experience",
        profile.get("experience_information", st.session_state.get("experience_information", [])),
    )
    candidate_projects = profile.get("project_information", [])
    candidate_certifications = profile.get("certification_information", [])
    candidate_information = st.session_state.get("resume_candidate_information", {})
    has_resume_data = any(
        key in st.session_state or key in profile
        for key in (
            "candidate_skills",
            "detected_skills",
            "skills_by_category",
            "candidate_education",
            "education_information",
            "candidate_experience",
            "experience_information",
        )
    )
    return (
        candidate_skills,
        candidate_education,
        candidate_experience,
        candidate_projects,
        candidate_certifications,
        candidate_information,
        has_resume_data,
    )


def _parse_skills(value: str) -> list[str]:
    return normalize_skills([skill.strip() for skill in value.split(",") if skill.strip()])


def _display_skills(skills: object) -> None:
    normalized_skills = normalize_skills(skills)
    if normalized_skills:
        st.markdown(" ".join(f'<span class="skill-chip">{skill.title()}</span>' for skill in normalized_skills), unsafe_allow_html=True)
    else:
        st.info("No resume skills are available yet. Analyze a resume first, then return here.")


def _resume_text(profile: dict[str, object]) -> str:
    active_id = st.session_state.get("active_resume_analysis_id")
    extracted = st.session_state.get("resume_extracted_text_by_id", {})
    if isinstance(extracted, dict):
        text = extracted.get(active_id)
        if isinstance(text, str) and text.strip():
            return text

    fragments = []
    for label, value in (
        ("Candidate", st.session_state.get("resume_candidate_information", {})),
        ("Skills", profile.get("detected_skills", {})),
        ("Education", profile.get("education_information", {})),
        ("Experience", profile.get("experience_information", [])),
        ("Projects", profile.get("project_information", [])),
    ):
        if value:
            fragments.append(f"{label}: {value}")
    return "\n".join(fragments)


def _analyze_candidate(
    job: dict[str, object],
    profile: dict[str, object],
    resume_text: str,
    candidate_skills: object,
    candidate_education: object,
    candidate_experience: object,
    candidate_projects: object,
    candidate_certifications: object,
    candidate_information: object,
    required_skills: list[str],
    preferred_skills: list[str],
    experience_requirement: str,
) -> dict[str, object]:
    title = str(job["title"])
    description = str(job["description"])
    try:
        result = evaluate_job_description(
            resume_text=resume_text,
            candidate_skills=candidate_skills,
            candidate_education=candidate_education,
            candidate_experience=candidate_experience,
            candidate_projects=candidate_projects,
            candidate_information=candidate_information,
            candidate_certifications=candidate_certifications,
            job_title=title,
            job_description=description,
            required_skills=required_skills,
            preferred_skills=preferred_skills,
            experience_requirement=experience_requirement or None,
            resume_score=st.session_state.get("resume_score_result"),
        )
    except SemanticModelUnavailable as error:
        rule_result = calculate_job_match_score(
            candidate_skills=candidate_skills,
            candidate_education=candidate_education,
            candidate_experience=candidate_experience,
            job_title=title,
            required_skills=required_skills,
            preferred_skills=preferred_skills,
            job_experience_requirement=experience_requirement or None,
        )
        return {
            **rule_result,
            "semantic_relevance": None,
            "semantic_error": str(error),
            "ats_compatibility_score": None,
        }
    return {**result, "score": result["rule_based_fit_score"], "description_source": job["source"]}


st.markdown(
    '<div class="match-hero"><h1>💼 Job Matching</h1><p>Compare your Resume Intelligence profile with the requirements of a target role.</p></div>',
    unsafe_allow_html=True,
)

(
    candidate_skills,
    candidate_education,
    candidate_experience,
    candidate_projects,
    candidate_certifications,
    candidate_information,
    has_resume_data,
) = _resume_profile()
resume_profile = st.session_state.get("resume_intelligence", {})
if not isinstance(resume_profile, dict):
    resume_profile = {}

with st.container(border=True):
    st.subheader("Candidate skills")
    _display_skills(candidate_skills)
    if not has_resume_data:
        st.info("Analyze or upload a resume in Resume Intelligence first to enable job matching.")

st.subheader("Job requirements")
left_column, right_column = st.columns(2, gap="large")
with left_column:
    job_title = st.text_input("Target job title", placeholder="Use the title from the real job posting")
    required_skills_text = st.text_area(
        "Required skills",
        placeholder="Python, SQL, REST APIs",
        help="Enter requirements from the actual job description, separated by commas.",
    )
with right_column:
    preferred_skills_text = st.text_area(
        "Preferred skills",
        placeholder="Docker, AWS, Git",
        help="Separate skills with commas.",
    )
    experience_requirement = st.text_input(
        "Required experience (optional)",
        placeholder="e.g. 3 years",
    )
st.caption("Provide real job descriptions below. The application does not invent job listings or employer requirements.")
try:
    configured_job_catalog = load_configured_jobs()
except (OSError, ValueError, json.JSONDecodeError) as error:
    st.error(f"The configured job catalog could not be loaded: {error}")
    configured_job_catalog = []

job_description = st.text_area(
    "Paste a job description",
    height=180,
    placeholder="Paste the responsibilities and qualifications from a real posting.",
)
job_description_files = st.file_uploader(
    "Or upload job descriptions (PDF, DOCX, TXT, or Markdown)",
    type=["pdf", "docx", "txt", "md"],
    accept_multiple_files=True,
    max_upload_size=10,
)
detected_posting_skills = []
if job_description.strip():
    skills_by_category = detect_skills(job_description)
    detected_posting_skills = normalize_skills(
        [skill for skills in skills_by_category.values() for skill in skills]
    )
if detected_posting_skills:
    st.caption(
        "Recognized skill terms in the pasted description: "
        + ", ".join(detected_posting_skills)
        + ". Select required/preferred skills from the posting above; priorities are not guessed."
    )

if st.button("Analyze job match", type="primary", width="stretch"):
    if not has_resume_data:
        st.warning("Analyze a resume in Resume Intelligence before matching jobs.")
    elif not job_title.strip() and not job_description_files and not configured_job_catalog:
        st.warning("Enter a target job title or upload a job description.")
    else:
        descriptions = []
        if job_description.strip():
            descriptions.append({
                "title": job_title.strip() or "Pasted job description",
                "description": job_description.strip(),
                "source": "Pasted job description",
            })
        for uploaded in job_description_files or []:
            try:
                extracted = extract_text_from_document(uploaded.name, uploaded.getvalue())
            except (OSError, ValueError, RuntimeError) as error:
                st.error(f"Could not read {uploaded.name}: {error}")
                continue
            if not extracted:
                st.warning(f"No readable text was extracted from {uploaded.name}.")
                continue
            descriptions.append({
                "title": Path(uploaded.name).stem,
                "description": extracted,
                "source": uploaded.name,
            })
        descriptions.extend(
            {
                "title": job["title"],
                "description": job["description"],
                "source": "Configured job catalog",
            }
            for job in configured_job_catalog
        )
        if descriptions:
            resume_text = _resume_text(resume_profile)
            if not resume_text:
                st.warning("No resume text or extracted profile is available. Analyze a resume first.")
            else:
                results = [
                    _analyze_candidate(
                        job,
                        resume_profile,
                        resume_text,
                        candidate_skills,
                        candidate_education,
                        candidate_experience,
                        candidate_projects,
                        candidate_certifications,
                        candidate_information,
                        _parse_skills(required_skills_text),
                        _parse_skills(preferred_skills_text),
                        experience_requirement.strip(),
                    )
                    for job in descriptions
                ]
                results.sort(
                    key=lambda item: (
                        item["semantic_relevance"]["cosine_similarity"]
                        if isinstance(item.get("semantic_relevance"), dict)
                        else -1
                    ),
                    reverse=True,
                )
                st.session_state.job_match_results = results
                st.session_state.job_match_result = results[0]
                st.session_state.job_matching_role = results[0]["job_title"]
                persist_user_result("job_match_results", results)
                persist_user_result("job_match_result", results[0])
                persist_user_result("job_matching_role", results[0]["job_title"])
        elif not job_description.strip() and not job_description_files and not configured_job_catalog:
            st.warning("Paste or upload at least one real job description to continue.")

match_results = st.session_state.get("job_match_results")
if not isinstance(match_results, list):
    legacy_result = st.session_state.get("job_match_result")
    match_results = [legacy_result] if isinstance(legacy_result, dict) else []
if match_results:
    st.divider()
    st.subheader("Top matching jobs")
    st.caption("Ranked by Sentence Transformer cosine similarity when the embedding model is available. Similarity is not a probability.")
    for index, result in enumerate(match_results, start=1):
        with st.container(border=True):
            heading_column, score_column = st.columns([2, 1])
            with heading_column:
                st.markdown(f"### {index}. {result['job_title']}")
                st.caption(result.get("description_source", "Previously saved job analysis"))
            with score_column:
                if isinstance(result.get("semantic_relevance"), dict):
                    semantic = result["semantic_relevance"]
                    st.metric("Semantic similarity", f"{semantic['similarity_score']}/100")
                    st.caption(semantic["score_type"])
                else:
                    st.warning(f"Semantic score unavailable: {result.get('semantic_error', 'not calculated')}")
            if result.get("ats_compatibility_score") is not None:
                st.metric("Explainable ATS compatibility estimate", f"{result['ats_compatibility_score']}/100")
                st.caption(result.get("ats_score_disclaimer", ""))
                st.caption(result.get("score_formula", ""))
                coverage = result.get("job_specific_keyword_coverage")
                if coverage is not None:
                    st.metric("Job-specific keyword coverage", f"{coverage}%")
            st.metric("Rule-based fit score", f"{result.get('score', 0)}/100")

            matched = result.get("matched_skills", {})
            missing = result.get("missing_skills", {})
            st.markdown(f"**Why it matches:** {result.get('summary', 'Calculated from the provided role requirements.')}")
            details_column, missing_column = st.columns(2)
            with details_column:
                st.markdown("**Strong matching skills**")
                st.write(", ".join(matched.get("required", []) + matched.get("preferred", [])) or "None")
            with missing_column:
                st.markdown("**Missing important skills**")
                st.write(", ".join(missing.get("required", []) + missing.get("preferred", [])) or "None")
            breakdown = result.get("rule_based_breakdown", result.get("breakdown", {}))
            if breakdown:
                with st.expander("Explain the rule-based score"):
                    st.json(breakdown)
            components = result.get("ats_score_components")
            if isinstance(components, dict):
                with st.expander("Explain the ATS compatibility estimate"):
                    st.dataframe(
                        [
                            {
                                "Component": label,
                                "Weight": values.get("weight"),
                                "Score": values.get("score"),
                            }
                            for label, values in components.items()
                            if isinstance(values, dict)
                        ],
                        hide_index=True,
                        width="stretch",
                    )
                    st.caption(result.get("project_relevance_note", ""))
                if result.get("project_relevance") is not None:
                    st.metric("Project relevance", f"{result['project_relevance']}/100")