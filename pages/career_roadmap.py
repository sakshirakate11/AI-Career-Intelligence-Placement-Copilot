import streamlit as st
from utils.navigation import require_authenticated_page
from utils.navigation import persist_user_result

from services.career_roadmap import generate_career_roadmap
from services.job_matcher import normalize_skills
from services.resume_analyzer import detect_skills
from services.resume_parser import extract_text_from_document
from services.ai_career_assist import refine_roadmap_with_llm
from services.llm_provider import LLMUnavailableError


st.set_page_config(
    page_title="Career Roadmap | AI Career Intelligence",
    page_icon="🗺️",
    layout="wide",
)
require_authenticated_page("Career Roadmap")


def _resume_profile() -> tuple[object, object, object, object, bool]:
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
    candidate_experience = st.session_state.get(
        "candidate_experience",
        profile.get(
            "experience_information",
            st.session_state.get("experience_information"),
        ),
    )
    candidate_education = st.session_state.get(
        "candidate_education",
        profile.get(
            "education_information",
            st.session_state.get("education_information", {}),
        ),
    )
    candidate_projects = st.session_state.get(
        "candidate_projects",
        profile.get(
            "project_information",
            st.session_state.get("project_information"),
        ),
    )
    has_resume_data = any(
        key in st.session_state or key in profile
        for key in (
            "candidate_skills",
            "detected_skills",
            "skills_by_category",
            "candidate_experience",
            "experience_information",
            "candidate_education",
            "education_information",
            "candidate_projects",
            "project_information",
        )
    )
    return (
        candidate_skills,
        candidate_education,
        candidate_experience,
        candidate_projects,
        has_resume_data,
    )


def _parse_skills(value: str) -> list[str]:
    return [skill.strip() for skill in value.split(",") if skill.strip()]


def _display_list(values: object, empty_message: str) -> None:
    if isinstance(values, list) and values:
        for value in values:
            st.markdown(f"- {value}")
    else:
        st.info(empty_message)


def _display_priority_skills(values: object) -> None:
    if not isinstance(values, list) or not values:
        st.info("No missing priority skills for this target role.")
        return

    st.dataframe(
        values,
        column_config={
            "skill": "Skill",
            "priority": "Priority",
        },
        hide_index=True,
        width="stretch",
    )


st.title("🗺️ Career Roadmap")
st.caption("Build an explainable baseline from your resume and user-supplied target requirements. Optional LLM suggestions are labeled separately.")

st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] { background: #f7f9fc; }
    .roadmap-intro { color: #64748b; font-size: 1.02rem; margin-bottom: 1rem; }
    .roadmap-section { margin-top: 1.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

(
    candidate_skills,
    candidate_education,
    candidate_experience,
    candidate_projects,
    has_resume_data,
) = _resume_profile()

st.subheader("🎯 Career Goal")
with st.container(border=True):
    st.caption("Choose a target role and define the skills that matter for it.")
    normalized_candidate_skills = normalize_skills(candidate_skills)
    if not has_resume_data:
        st.info("Analyze a resume in Resume Intelligence first to build your roadmap.")
    elif not normalized_candidate_skills:
        st.warning("Your resume profile is available, but no technical skills were detected.")

target_role = st.text_input(
    "Target career role",
    placeholder="Use the role title from an actual job posting",
)
st.write(f"**Selected target:** {target_role}")

job_description_text = st.text_area(
    "Target job description (optional)",
    placeholder="Paste an actual job description. Recognized skill terms can be used as unclassified requirements.",
    height=150,
)
job_description_file = st.file_uploader(
    "Or upload a job description",
    type=["pdf", "docx", "txt", "md"],
    key="roadmap_job_description",
    max_upload_size=10,
)
required_skills_text = st.text_area(
    "Required skills",
    placeholder="Python, SQL, REST APIs",
    help="Separate skills with commas.",
)
preferred_skills_text = st.text_area(
    "Preferred skills",
    placeholder="Docker, AWS, Git",
    help="Separate skills with commas.",
)
relevant_skills_text = st.text_input(
    "Relevant skills",
    placeholder="Testing, Power BI",
    help="These are treated as medium-priority skills.",
)
useful_skills_text = st.text_input(
    "Useful skills",
    placeholder="Kubernetes, Excel",
    help="These are treated as low-priority skills.",
)

if st.button("Generate Career Roadmap", type="primary", use_container_width=True):
    if not target_role.strip():
        st.warning("Select or enter a target career role before generating a roadmap.")
    elif not has_resume_data:
        st.warning("Analyze a resume in Resume Intelligence before generating a roadmap.")
    elif not normalized_candidate_skills:
        st.warning("No candidate skills were detected. Analyze a resume with identifiable skills first.")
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
        required_skills = _parse_skills(required_skills_text)
        preferred_skills = _parse_skills(preferred_skills_text)
        relevant_skills = _parse_skills(relevant_skills_text)
        useful_skills = _parse_skills(useful_skills_text)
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
                    "Recognized skill terms from your description are treated as "
                    "medium-priority because the source did not rank their importance."
                )
        if not any((required_skills, preferred_skills, relevant_skills, useful_skills)):
            st.warning("Enter target-role skills or provide a description containing recognizable skill terms.")
            st.stop()
        roadmap_result = generate_career_roadmap(
            target_role=target_role,
            candidate_skills=candidate_skills,
            required_skills=required_skills,
            preferred_skills=preferred_skills,
            relevant_skills=relevant_skills,
            useful_skills=useful_skills,
            experience_information=candidate_experience,
            education_information=candidate_education,
            project_information=candidate_projects,
        )
        st.session_state.career_roadmap_result = roadmap_result
        persist_user_result("career_roadmap_result", roadmap_result)

roadmap = st.session_state.get("career_roadmap_result")
if isinstance(roadmap, dict):
    st.divider()
    if st.button("Generate optional AI roadmap suggestions", key="ai_roadmap_suggestions"):
        try:
            suggestion, model_name = refine_roadmap_with_llm(roadmap)
        except (LLMUnavailableError, ValueError) as error:
            st.warning(f"AI roadmap suggestions were not generated: {error}")
        else:
            st.session_state.ai_roadmap_suggestions = {
                "text": suggestion,
                "model": model_name,
            }
    ai_suggestions = st.session_state.get("ai_roadmap_suggestions")
    if isinstance(ai_suggestions, dict):
        with st.container(border=True):
            st.subheader("Optional LLM roadmap suggestions")
            st.caption(f"Generated by {ai_suggestions.get('model', 'configured model')}; suggestions are not verified job requirements.")
            st.markdown(ai_suggestions.get("text", ""))

    st.subheader("📊 Current Career Level")
    with st.container(border=True):
        level_column, role_column = st.columns(2)
        with level_column:
            st.metric("Detected level", roadmap["current_career_level"])
        with role_column:
            st.metric("Target role", roadmap["target_role"])

    st.subheader("💪 Current Strengths")
    with st.container(border=True):
        strengths_column, matched_column = st.columns(2, gap="large")
        with strengths_column:
            st.markdown("**Resume strengths**")
            _display_list(roadmap["current_strengths"], "No current strengths were detected.")
        with matched_column:
            st.markdown("**Matched target skills**")
            _display_list(roadmap["matched_skills"], "No target-role skills are currently matched.")
        if isinstance(candidate_education, dict) and any(candidate_education.values()):
            with st.expander("Education context", expanded=False):
                st.table(
                    {
                        "Degree": candidate_education.get("degree", "Not detected"),
                        "Institution": candidate_education.get(
                            "college_or_university", "Not detected"
                        ),
                        "Field": candidate_education.get(
                            "field_or_specialization", "Not detected"
                        ),
                        "Graduation Year": candidate_education.get(
                            "graduation_year", "Not detected"
                        ),
                    }
                )

    st.subheader("📚 Skills to Develop")
    with st.container(border=True):
        matched_count = len(roadmap["matched_skills"])
        missing_count = len(roadmap["skills_to_learn"])
        total_target_skills = matched_count + missing_count
        if total_target_skills:
            st.progress(
                matched_count / total_target_skills,
                text=f"Target skill coverage: {matched_count}/{total_target_skills}",
            )
        st.markdown("**Missing skills**")
        _display_list(roadmap["skills_to_learn"], "No additional skills are currently missing.")

        with st.expander("View learning phases", expanded=False):
            for phase in roadmap["learning_phases"]:
                st.markdown(f"**{phase['phase_name']}**")
                st.caption(phase["main_objective"])
                _display_list(phase["skills_topics"], "No topics identified.")
                _display_list(phase["suggested_activities"], "No activities suggested.")

    st.subheader("🔥 Priority Skills")
    _display_priority_skills(roadmap["priority_skills"])

    st.markdown("**Recommended learning order**")
    learning_order = roadmap["recommended_learning_order"]
    if learning_order:
        for index, skill in enumerate(learning_order, start=1):
            st.markdown(f"{index}. **{skill}**")
    else:
        st.info("No learning order is needed for the provided requirements.")

    st.subheader("🛠️ Recommended Projects")
    plan_labels = {
        "First 30 Days": (
            ("Highest-priority skills", "highest_priority_skills"),
            ("Learning goals", "learning_goals"),
            ("Practice activities", "practice_activities"),
        ),
        "Days 31-60": (
            ("Intermediate skill development", "intermediate_skill_development"),
            ("Project-building activities", "project_building_activities"),
            ("Practical application", "practical_application"),
        ),
        "Days 61-90": (
            ("Advanced preparation", "advanced_preparation"),
            ("Resume/job preparation", "resume_job_preparation"),
            ("Interview preparation", "interview_preparation"),
        ),
    }
    project_recommendations = roadmap["project_recommendations"]
    if not project_recommendations:
        st.info("No project recommendations are available because no missing high-priority skills were identified.")
    else:
        for recommendation in project_recommendations:
            with st.container(border=True):
                st.markdown(f"**{recommendation['project_title']}**")
                st.markdown(
                    f"**Skills practiced:** {', '.join(recommendation['skills_practiced'])}"
                )
                st.markdown(f"**Why it is useful:** {recommendation['why_useful']}")
                st.markdown(
                    f"**Suggested difficulty:** {recommendation['suggested_difficulty']}"
                )

    st.subheader("📅 30/60/90 Day Plan")
    for plan in roadmap["development_plan"]:
        with st.expander(plan["period"], expanded=plan["period"] == "First 30 Days"):
            for label, key in plan_labels[plan["period"]]:
                st.markdown(f"**{label}**")
                _display_list(plan[key], "No missing skills identified for this target role.")

    st.subheader("🏆 Career Milestones")
    completed_milestones = st.session_state.setdefault(
        "career_roadmap_completed_milestones", {}
    )
    milestone_categories = ("Skills", "Projects", "Resume", "Applications", "Interviews")
    for category in milestone_categories:
        st.markdown(f"##### {category}")
        category_milestones = [
            milestone
            for milestone in roadmap["milestones"]
            if milestone["category"] == category
        ]
        if not category_milestones:
            st.info(f"No {category.lower()} milestones are available yet.")
            continue
        for milestone in category_milestones:
            milestone_id = milestone["milestone_id"]
            completed = st.checkbox(
                milestone["milestone_title"],
                value=completed_milestones.get(milestone_id, False),
                key=f"career_milestone_{milestone_id}",
            )
            completed_milestones[milestone_id] = completed
            status = "Completed" if completed else "Not completed"
            st.caption(
                f"{status} · {milestone['description']} · "
                f"Related: {milestone['related_skill_or_activity']}"
            )