import streamlit as st
from utils.navigation import require_authenticated_page
from utils.navigation import persist_user_result

from services.job_matcher import normalize_skills
from services.skill_gap_analyzer import (
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_MEDIUM,
    analyze_skill_gap,
)
from services.learning_recommender import build_learning_recommendations
from services.recommendation_engine import build_hybrid_skill_recommendations
from services.resume_analyzer import detect_skills
from services.resume_parser import extract_text_from_document
from services.semantic_engine import SemanticModelUnavailable
from services.skill_semantics import find_semantically_related_skills


st.set_page_config(
    page_title="Skill Gap Analysis | AI Career Intelligence",
    page_icon="🎯",
    layout="wide",
)
require_authenticated_page("Skill Gap Analysis")


def _resume_skills() -> tuple[object, bool, str]:
    profile = st.session_state.get("resume_intelligence", {})
    if not isinstance(profile, dict):
        profile = {}

    candidate_skills = st.session_state.get(
        "candidate_skills",
        profile.get(
            "detected_skills",
            st.session_state.get(
                "detected_skills",
                st.session_state.get("skills_by_category", {}),
            ),
        ),
    )
    has_resume_data = any(
        key in st.session_state or key in profile
        for key in (
            "candidate_skills",
            "detected_skills",
            "skills_by_category",
        )
    )
    if not has_resume_data:
        return candidate_skills, False, "missing"
    try:
        has_candidate_skills = bool(normalize_skills(candidate_skills))
    except (TypeError, ValueError, AttributeError):
        return candidate_skills, True, "invalid"
    return candidate_skills, True, "valid" if has_candidate_skills else "empty"


def _parse_skill_text(value: str) -> list[str]:
    return [skill.strip() for skill in value.split(",") if skill.strip()]


def _skills_by_priority(missing_skills: object, priority: str) -> list[str]:
    if not isinstance(missing_skills, list):
        return []
    return [
        item["skill"]
        for item in missing_skills
        if isinstance(item, dict) and item.get("priority") == priority
    ]


st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] { background: #f7f9fc; }
    .gap-hero { padding: 1.2rem 0 1.6rem; }
    .gap-hero h1 { margin-bottom: .35rem; color: #172554; }
    .gap-hero p { color: #64748b; font-size: 1.05rem; }
    .skill-panel { padding: 1rem 1.2rem; border: 1px solid #e2e8f0; border-radius: 14px; background: #ffffff; }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    '<div class="gap-hero"><h1>🎯 Skill Gap Analysis</h1><p>Compare your Resume Intelligence skills with the requirements of a target role.</p></div>',
    unsafe_allow_html=True,
)

candidate_skills, has_resume_data, candidate_skill_status = _resume_skills()

with st.container(border=True):
    st.subheader("Candidate skills")
    if candidate_skill_status == "valid":
        st.write(candidate_skills)
    elif candidate_skill_status == "missing":
        st.info("Analyze or upload a resume in Resume Intelligence first to use Skill Gap Analysis.")
    elif candidate_skill_status == "empty":
        st.warning("Your resume was analyzed, but no candidate skills were detected.")
    else:
        st.error("The detected candidate skill data is invalid. Please analyze the resume again.")

st.subheader("Target job")
job_role = st.text_input(
    "Target job role",
    placeholder="Use the role title from an actual job posting",
)
job_description_text = st.text_area(
    "Job description (optional)",
    placeholder="Paste an actual job description. Recognized skill terms can be extracted below.",
    height=150,
)
job_description_file = st.file_uploader(
    "Or upload a job description",
    type=["pdf", "docx", "txt", "md"],
    key="skill_gap_job_description",
    max_upload_size=10,
)
detected_requirement_skills = []
if job_description_text.strip():
    detected_by_category = detect_skills(job_description_text)
    detected_requirement_skills = normalize_skills(
        [skill for skills in detected_by_category.values() for skill in skills]
    )
if detected_requirement_skills:
    st.caption(
        "Recognized skill terms from the supplied description: "
        + ", ".join(detected_requirement_skills)
        + ". Confirm their importance; no priority is inferred."
    )

left_column, right_column = st.columns(2, gap="large")
with left_column:
    required_skills_text = st.text_area(
        "Required skills",
        placeholder="Python, SQL, REST APIs",
        help="Separate skills with commas.",
    )
with right_column:
    preferred_skills_text = st.text_area(
        "Preferred skills",
        placeholder="Docker, AWS, Git",
        help="Separate skills with commas.",
    )
relevant_skills_text = st.text_input(
    "Relevant skills (medium priority)",
    placeholder="Power BI, Testing",
    help="Use for skills found in the supplied description whose importance is not stated.",
)
useful_skills_text = st.text_input(
    "Useful skills (low priority)",
    placeholder="Excel, Kubernetes",
    help="Useful but non-essential skills.",
)
learning_preferences = st.text_input(
    "Learning or career preferences (optional)",
    placeholder="e.g. data engineering, cloud platforms, hands-on projects",
)

if st.button("Analyze Skill Gap", type="primary", use_container_width=True):
    st.session_state.pop("skill_gap_result", None)
    st.session_state.pop("skill_gap_required_result", None)
    if candidate_skill_status == "missing":
        st.warning("Analyze or upload a resume in Resume Intelligence before analyzing a skill gap.")
    elif candidate_skill_status == "empty":
        st.warning("No candidate skills were detected. Analyze a resume with identifiable skills first.")
    elif candidate_skill_status == "invalid":
        st.error("The detected candidate skill data is invalid. Please analyze the resume again.")
    elif not job_role.strip():
        st.warning("Enter the role title from the job description before analyzing the skill gap.")
    else:
        supplied_description = job_description_text.strip()
        if not supplied_description and job_description_file is not None:
            try:
                supplied_description = extract_text_from_document(
                    job_description_file.name,
                    job_description_file.getvalue(),
                )
            except (OSError, ValueError, RuntimeError) as error:
                st.error(f"The job description could not be read: {error}")
        if not supplied_description and not any(
            (required_skills_text.strip(), preferred_skills_text.strip(),
             relevant_skills_text.strip(), useful_skills_text.strip())
        ):
            st.warning("Paste/upload a real job description or enter skills from the posting.")
            st.stop()
        required_skills = _parse_skill_text(required_skills_text)
        preferred_skills = _parse_skill_text(preferred_skills_text)
        relevant_skills = _parse_skill_text(relevant_skills_text)
        useful_skills = _parse_skill_text(useful_skills_text)
        if supplied_description and not any(
            (required_skills, preferred_skills, relevant_skills, useful_skills)
        ):
            detected_by_category = detect_skills(supplied_description)
            detected_from_description = normalize_skills(
                [skill for skills in detected_by_category.values() for skill in skills]
            )
            relevant_skills.extend(detected_from_description)
            if detected_from_description:
                st.info(
                    "Recognized skill terms are treated as medium-priority only because "
                    "the description did not classify them as required or preferred."
                )
        if not required_skills:
            st.info("No required skills were provided for this target job.")
        if not preferred_skills:
            st.info("No preferred skills were provided for this target job.")
        if not required_skills and not preferred_skills and not relevant_skills and not useful_skills:
            st.warning("Add at least one required, preferred, relevant, or useful skill to analyze the gap.")
        else:
            try:
                result = analyze_skill_gap(
                    candidate_skills=candidate_skills,
                    required_skills=required_skills,
                    preferred_skills=preferred_skills,
                    relevant_skills=relevant_skills,
                    useful_skills=useful_skills,
                )
                required_result = analyze_skill_gap(
                    candidate_skills=candidate_skills,
                    required_skills=required_skills,
                )
                try:
                    semantic_relations = find_semantically_related_skills(
                        candidate_skills,
                        [
                            *required_skills,
                            *preferred_skills,
                            *relevant_skills,
                            *useful_skills,
                        ],
                    )
                except SemanticModelUnavailable as error:
                    semantic_relations = {
                        "related": [],
                        "status": "unavailable",
                        "message": str(error),
                    }
                result["semantic_skill_relations"] = semantic_relations
                try:
                    result["learning_recommendations"] = build_hybrid_skill_recommendations(
                        result["missing_skills"],
                        candidate_skills,
                        learning_preferences,
                    )
                except SemanticModelUnavailable as error:
                    result["learning_recommendations"] = build_learning_recommendations(
                        result["missing_skills"]
                    )
                    result["recommendation_status"] = {
                        "method": "rule-based",
                        "message": str(error),
                    }
                st.session_state.skill_gap_result = result
                st.session_state.skill_gap_required_result = required_result
                st.session_state.skill_gap_role = job_role
                persist_user_result("skill_gap_result", result)
                persist_user_result("skill_gap_required_result", required_result)
                persist_user_result("skill_gap_role", job_role)
            except (TypeError, ValueError, AttributeError):
                st.error("We couldn't analyze these skill values. Please review the inputs and try again.")

result = st.session_state.get("skill_gap_result")
required_result = st.session_state.get("skill_gap_required_result")
if isinstance(result, dict):
    st.divider()
    st.subheader(
        f"🎯 Skill Gap Overview · {st.session_state.get('skill_gap_role', 'target role')}"
    )

    metric_columns = st.columns(2)
    with metric_columns[0]:
        st.metric("Match Percentage", f"{result['match_percentage']}%")
        st.progress(result["match_percentage"] / 100)
    with metric_columns[1]:
        st.metric("Skill Gap Percentage", f"{result['skill_gap_percentage']}%")
        st.progress(result["skill_gap_percentage"] / 100)

    if isinstance(required_result, dict):
        required_total = len(required_result["matched_skills"]) + len(
            required_result["missing_skills"]
        )
        summary_columns = st.columns(3)
        summary_values = (
            ("Total Required Skills", required_total),
            ("Candidate Matching Skills", len(required_result["matched_skills"])),
            ("Missing Required Skills", len(required_result["missing_skills"])),
        )
        for column, (label, value) in zip(summary_columns, summary_values):
            with column:
                st.metric(label, value)
        top_skills = [item["skill"] for item in result["missing_skills"]]

    st.subheader("✅ Matched Skills")
    st.write(", ".join(result["matched_skills"]) or "No matched skills.")

    missing_skills = result["missing_skills"]
    st.subheader("❌ Missing Skills")
    st.write(", ".join(item["skill"] for item in missing_skills) or "No missing skills.")
    with st.expander("View missing skill details", expanded=bool(missing_skills)):
        st.write(missing_skills or "No missing skills.")
    semantic_relations = result.get("semantic_skill_relations", {})
    if isinstance(semantic_relations, dict) and semantic_relations.get("status") == "unavailable":
        st.warning(f"Semantic related-skill analysis is unavailable: {semantic_relations['message']}")
    elif isinstance(semantic_relations, dict) and semantic_relations.get("related"):
        st.subheader("🔎 Potentially related skills (not exact matches)")
        st.caption(semantic_relations.get("note", "Similarity suggestions are not exact matches."))
        st.dataframe(semantic_relations["related"], hide_index=True, width="stretch")

    st.subheader("🔥 Priority Skills")
    priority_columns = st.columns(3)
    priority_sections = (
        (priority_columns[0], "🔴 High Priority Skills", PRIORITY_HIGH),
        (priority_columns[1], "🟠 Medium Priority Skills", PRIORITY_MEDIUM),
        (priority_columns[2], "🟢 Low Priority Skills", PRIORITY_LOW),
    )
    for column, heading, priority in priority_sections:
        with column:
            st.markdown(f"**{heading}**")
            skills = _skills_by_priority(missing_skills, priority)
            st.write(", ".join(skills) or "None")

    recommendations = result.get("learning_recommendations")
    if not isinstance(recommendations, list):
        recommendations = build_learning_recommendations(result["missing_skills"])
    st.subheader("📚 Recommended Learning")
    st.markdown("**Top skills to learn:**")
    st.write(", ".join(top_skills) or "No missing skills.")
    recommendation_status = result.get("recommendation_status")
    if isinstance(recommendation_status, dict):
        st.warning(
            "Semantic personalization is unavailable; showing the explainable "
            f"rule-based recommendations instead. {recommendation_status.get('message', '')}"
        )
    if recommendations:
        for recommendation in recommendations:
            with st.expander(recommendation["skill"].title(), expanded=False):
                st.markdown(f"**Priority:** {recommendation['priority']}")
                if recommendation.get("recommendation_score") is not None:
                    st.metric(
                        "Hybrid recommendation score",
                        f"{recommendation['recommendation_score']}/100",
                    )
                    st.caption(recommendation.get("score_type", ""))
                    for reason in recommendation.get("reasons", []):
                        st.markdown(f"- {reason}")
                st.markdown(
                    f"**What to learn:** {recommendation['suggested_learning_topic']}"
                )
                st.markdown(
                    f"**Practice direction:** "
                    f"{recommendation['suggested_practice_direction']}"
                )
    else:
        st.info("No learning recommendations because no skills are missing.")
