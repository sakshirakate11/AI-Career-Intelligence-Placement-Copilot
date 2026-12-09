import streamlit as st
from utils.navigation import require_authenticated_page
from utils.navigation import persist_user_result

from services.interview_prep import (
    DIFFICULTY_LABELS,
    DIFFICULTIES,
    analyze_answer,
    build_mock_interview_questions,
    calculate_interview_readiness,
    generate_interview_improvement_plan,
    generate_interview_preparation,
)
from services.ai_career_assist import (
    evaluate_interview_answer_with_llm,
    generate_interview_questions_with_llm,
)
from services.llm_provider import LLMUnavailableError
from services.job_matcher import normalize_skills


st.set_page_config(
    page_title="Interview Preparation | AI Career Intelligence",
    page_icon="🎤",
    layout="wide",
)
require_authenticated_page("Interview Preparation")


ROLE_PRESETS = (
    "Software Engineer",
    "Data Analyst",
    "Frontend Developer",
    "Backend Developer",
    "Machine Learning Engineer",
    "DevOps Engineer",
)


def _resume_profile() -> tuple[object, object, object, object, object, bool]:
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
        profile.get("experience_information", st.session_state.get("experience_information")),
    )
    candidate_education = st.session_state.get(
        "candidate_education",
        profile.get("education_information", st.session_state.get("education_information", {})),
    )
    candidate_projects = st.session_state.get(
        "candidate_projects",
        profile.get("project_information", st.session_state.get("project_information")),
    )
    candidate_certifications = st.session_state.get(
        "candidate_certifications",
        profile.get(
            "certification_information",
            st.session_state.get("certification_information"),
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
            "candidate_certifications",
            "certification_information",
        )
    )
    return (
        candidate_skills,
        candidate_education,
        candidate_experience,
        candidate_projects,
        candidate_certifications,
        has_resume_data,
    )


def _stored_target_role() -> str:
    roadmap = st.session_state.get("career_roadmap_result", {})
    if isinstance(roadmap, dict) and isinstance(roadmap.get("target_role"), str):
        return roadmap["target_role"].strip()

    for key in ("skill_gap_role", "job_matching_role", "target_role"):
        value = st.session_state.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    job_match = st.session_state.get("job_match_result", {})
    if isinstance(job_match, dict) and isinstance(job_match.get("job_title"), str):
        return job_match["job_title"].strip()
    return ""


def _missing_skills() -> object:
    skill_gap = st.session_state.get("skill_gap_result", {})
    if isinstance(skill_gap, dict) and "missing_skills" in skill_gap:
        return skill_gap["missing_skills"]

    roadmap = st.session_state.get("career_roadmap_result", {})
    if isinstance(roadmap, dict):
        return roadmap.get("priority_skills", roadmap.get("skills_to_learn", []))
    return []


def _display_questions(
    questions: object,
    empty_message: str,
    selected_difficulty: str,
    section_key: str,
    include_practice: bool = True,
) -> None:
    if not isinstance(questions, list) or not questions:
        st.info(empty_message)
        return

    filtered_questions = [
        item
        for item in questions
        if isinstance(item, dict)
        and (not selected_difficulty or item.get("difficulty") == selected_difficulty)
    ]
    if not filtered_questions:
        st.info("No questions match the selected difficulty.")
        return

    for index, item in enumerate(filtered_questions, start=1):
        difficulty = item.get("difficulty", "Medium")
        topic = item.get("topic", "Interview question")
        with st.expander(f"{index}. {topic} · {DIFFICULTY_LABELS.get(difficulty, difficulty)}"):
            question = item.get("question", "")
            st.write(question)
            if not include_practice:
                continue
            answer_id = f"{section_key}_{index}_{topic}"
            with st.form(f"answer_form_{answer_id}"):
                answer = st.text_area(
                    "Your answer",
                    key=f"answer_text_{answer_id}",
                    placeholder="Write your answer using a clear explanation and a concrete example.",
                )
                submitted = st.form_submit_button("Submit Answer")
            if submitted:
                st.session_state[f"answer_analysis_{answer_id}"] = analyze_answer(
                    question=question,
                    answer=answer,
                    topic=topic,
                )
            analysis = st.session_state.get(f"answer_analysis_{answer_id}")
            if isinstance(analysis, dict):
                st.markdown("**Answer Quality Score /100**")
                st.metric("Rule-based score", f"{analysis['score']}/100")
                st.caption("This is a transparent practice aid, not human-level interview evaluation.")
                st.markdown("**What was done well**")
                for strength in analysis.get("strengths", []):
                    st.markdown(f"- {strength}")
                st.markdown("**What could be improved**")
                for improvement in analysis.get("improvements", []):
                    st.markdown(f"- {improvement}")
                if st.button(
                    "Request LLM feedback on this written answer",
                    key=f"ai_evaluate_{answer_id}",
                ):
                    preparation = st.session_state.get("interview_prep_result", {})
                    target_role = (
                        preparation.get("target_role", "unspecified role")
                        if isinstance(preparation, dict)
                        else "unspecified role"
                    )
                    try:
                        feedback, model_name = evaluate_interview_answer_with_llm(
                            question=question,
                            answer=answer,
                            target_role=target_role,
                        )
                    except (LLMUnavailableError, ValueError) as error:
                        st.warning(f"AI feedback was not generated: {error}")
                    else:
                        st.session_state[f"ai_answer_feedback_{answer_id}"] = {
                            "text": feedback,
                            "model": model_name,
                        }
                ai_feedback = st.session_state.get(f"ai_answer_feedback_{answer_id}")
                if isinstance(ai_feedback, dict):
                    st.markdown("**LLM-generated feedback for your written answer**")
                    st.caption(f"Generated by {ai_feedback.get('model', 'configured model')}. Spoken communication was not evaluated.")
                    st.markdown(ai_feedback.get("text", ""))


def _display_topics(topics: object, selected_difficulty: str) -> None:
    if not isinstance(topics, list) or not topics:
        st.info("No technical topics were generated for this role.")
        return

    filtered_topics = [
            {
                "Topic": item.get("topic", ""),
                "Difficulty": DIFFICULTY_LABELS.get(
                    item.get("difficulty", "Medium"),
                    item.get("difficulty", "Medium"),
                ),
                "Based on": item.get("source", "candidate data"),
            }
            for item in topics
            if isinstance(item, dict)
            and (not selected_difficulty or item.get("difficulty") == selected_difficulty)
        ]
    if not filtered_topics:
        st.info("No technical topics match the selected difficulty.")
        return

    st.dataframe(
        filtered_topics,
        hide_index=True,
        width="stretch",
    )


def _show_mock_analysis(analysis: object) -> None:
    if not isinstance(analysis, dict):
        return
    st.markdown("**Answer Quality Score /100**")
    st.metric("Rule-based score", f"{analysis.get('score', 0)}/100")
    st.markdown("**What was done well**")
    for strength in analysis.get("strengths", []):
        st.markdown(f"- {strength}")
    st.markdown("**What could be improved**")
    for improvement in analysis.get("improvements", []):
        st.markdown(f"- {improvement}")


def _render_mock_interview(preparation: dict[str, object]) -> None:
    st.subheader("🎙️ Mock Interview")
    questions = st.session_state.get("mock_interview_questions", [])
    is_active = st.session_state.get("mock_interview_active", False)
    is_completed = st.session_state.get("mock_interview_completed", False)

    if not is_active and not is_completed:
        if st.button("Start Mock Interview", type="primary", key="start_mock_interview"):
            questions = build_mock_interview_questions(preparation)
            if not questions:
                st.warning("Generate preparation with available interview questions before starting.")
            else:
                st.session_state.mock_interview_questions = questions
                st.session_state.mock_interview_index = 0
                st.session_state.mock_interview_answers = []
                st.session_state.mock_interview_scores = []
                st.session_state.mock_interview_results = {}
                st.session_state.mock_interview_active = True
                st.session_state.mock_interview_completed = False
                persist_user_result("mock_interview_questions", questions)
                persist_user_result("mock_interview_index", 0)
                persist_user_result("mock_interview_answers", [])
                persist_user_result("mock_interview_scores", [])
                persist_user_result("mock_interview_results", {})
                st.rerun()
        return

    if is_completed:
        scores = st.session_state.get("mock_interview_scores", [])
        average_score = round(sum(scores) / len(scores)) if scores else 0
        st.success("Mock interview complete.")
        summary_columns = st.columns(3)
        summary_columns[0].metric("Questions answered", len(scores))
        summary_columns[1].metric("Answers submitted", len(st.session_state.get("mock_interview_answers", [])))
        summary_columns[2].metric("Average score", f"{average_score}/100")
        if st.button("Start New Mock Interview", key="restart_mock_interview"):
            st.session_state.mock_interview_completed = False
            st.session_state.mock_interview_active = False
            st.rerun()
        return

    current_index = st.session_state.get("mock_interview_index", 0)
    if not isinstance(questions, list) or current_index >= len(questions):
        st.session_state.mock_interview_active = False
        st.session_state.mock_interview_completed = True
        st.rerun()
        return

    current_question = questions[current_index]
    submitted_results = st.session_state.get("mock_interview_results", {})
    progress_value = (current_index + 1) / len(questions)
    st.progress(progress_value, text=f"Question {current_index + 1} of {len(questions)}")
    metric_columns = st.columns(3)
    scores = st.session_state.get("mock_interview_scores", [])
    metric_columns[0].metric("Questions answered", len(scores))
    metric_columns[1].metric("Answers submitted", len(st.session_state.get("mock_interview_answers", [])))
    average_score = round(sum(scores) / len(scores)) if scores else 0
    metric_columns[2].metric("Average score", f"{average_score}/100")

    st.caption(
        f"{current_question.get('category', 'interview').title()} · "
        f"{DIFFICULTY_LABELS.get(current_question.get('difficulty', 'Medium'), '🟡 Medium')}"
    )
    st.markdown(f"**{current_question.get('question', '')}**")
    with st.form(f"mock_interview_form_{current_index}"):
        answer = st.text_area(
            "Your answer",
            key=f"mock_interview_answer_{current_index}",
            placeholder="Answer as you would in an interview.",
        )
        submitted = st.form_submit_button("Submit Answer")
    if submitted and str(current_index) not in submitted_results and current_index not in submitted_results:
        analysis = analyze_answer(
            question=current_question.get("question", ""),
            answer=answer,
            topic=current_question.get("topic", ""),
        )
        submitted_results[str(current_index)] = analysis
        st.session_state.mock_interview_results = submitted_results
        st.session_state.mock_interview_answers.append(answer)
        st.session_state.mock_interview_scores.append(analysis["score"])
        persist_user_result("mock_interview_results", submitted_results)
        persist_user_result("mock_interview_answers", st.session_state.mock_interview_answers)
        persist_user_result("mock_interview_scores", st.session_state.mock_interview_scores)
        st.rerun()

    analysis = submitted_results.get(str(current_index), submitted_results.get(current_index))
    if isinstance(analysis, dict):
        _show_mock_analysis(analysis)
        is_last_question = current_index == len(questions) - 1
        if is_last_question:
            if st.button("Complete Interview", type="primary", key=f"complete_mock_{current_index}"):
                st.session_state.mock_interview_active = False
                st.session_state.mock_interview_completed = True
                st.rerun()
        elif st.button("Next Question", type="primary", key=f"next_mock_{current_index}"):
            st.session_state.mock_interview_index = current_index + 1
            st.rerun()


def _render_readiness_score() -> None:
    questions = st.session_state.get("mock_interview_questions", [])
    results = st.session_state.get("mock_interview_results", {})
    readiness = calculate_interview_readiness(questions, results)

    st.subheader("📊 Interview Readiness")
    st.caption("Rule-based Interview Readiness Score based only on current mock-interview performance data.")
    with st.container(border=True):
        score_column, progress_column = st.columns([1, 2])
        with score_column:
            st.metric("Readiness score", f"{readiness['score']}/100")
        with progress_column:
            st.progress(readiness["score"] / 100)
            st.caption(
                f"Questions attempted: {readiness['attempted']} of {readiness['total_questions']}"
            )

        st.markdown("**Score components**")
        component_rows = []
        for component in readiness["components"]:
            component_rows.append(
                {
                    "Component": component["component"],
                    "Score": f"{component['score']}/100" if component["assessed"] else "Not assessed",
                    "Weight": f"{component['weight']}%",
                    "Explanation": component["detail"],
                }
            )
        st.dataframe(component_rows, hide_index=True, width="stretch")

        strengths_column, improvements_column = st.columns(2, gap="large")
        with strengths_column:
            st.markdown("**Strengths**")
            if readiness["strengths"]:
                for strength in readiness["strengths"]:
                    st.markdown(f"- {strength}")
            else:
                st.info("No strengths identified yet from submitted answers.")
        with improvements_column:
            st.markdown("**Areas for improvement**")
            for improvement in readiness["improvements"]:
                st.markdown(f"- {improvement}")


def _render_improvement_plan() -> None:
    plan = generate_interview_improvement_plan(
        st.session_state.get("mock_interview_questions", []),
        st.session_state.get("mock_interview_results", {}),
    )
    priority_labels = {
        "High": "🔥 High Priority",
        "Medium": "🟠 Medium Priority",
        "Low": "🟢 Low Priority",
    }
    st.subheader("🔥 Improvement Plan")
    st.caption("Rule-based recommendations derived from submitted mock-interview performance.")
    for item in plan:
        with st.container(border=True):
            st.markdown(f"**{item['area']}** · {priority_labels[item['priority']]}")
            st.markdown(f"**Reason:** {item['reason']}")
            st.markdown(f"**Suggested practice activity:** {item['suggested_practice_activity']}")


st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] { background: #f7f9fc; }
    .prep-hero { padding: 1rem 0 1.25rem; }
    .prep-hero h1 { margin-bottom: .35rem; color: #172554; }
    .prep-hero p { color: #64748b; font-size: 1.05rem; }
    .prep-note { padding: .85rem 1rem; border-left: 4px solid #4f46e5; background: #eef2ff; color: #334155; }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    '<div class="prep-hero"><h1>🎤 Interview Preparation</h1><p>Practice transparent, role-specific questions grounded in your available career data.</p></div>',
    unsafe_allow_html=True,
)

(
    candidate_skills,
    candidate_education,
    candidate_experience,
    candidate_projects,
    candidate_certifications,
    has_resume_data,
) = _resume_profile()
normalized_skills = normalize_skills(candidate_skills)
stored_role = _stored_target_role()
role_options = ["Select a target role", *ROLE_PRESETS]
if stored_role and stored_role not in role_options:
    role_options.append(stored_role)
role_options.append("Other")
default_role_index = role_options.index(stored_role) if stored_role in role_options else 0

st.subheader("🎯 Target Role")
with st.container(border=True):
    selected_role = st.selectbox(
        "Choose the role you want to prepare for",
        role_options,
        index=default_role_index,
    )
    custom_role = st.text_input(
        "Enter a target role",
        disabled=selected_role != "Other",
        placeholder="e.g. Product Data Scientist",
    )
    target_role = custom_role.strip() if selected_role == "Other" else selected_role

    if stored_role and stored_role != "Unspecified role":
        st.caption(f"Using available career data for: {stored_role}")
    if not has_resume_data:
        st.info("No Resume Intelligence data is available yet. Role topics can still be generated.")
    elif not normalized_skills:
        st.warning("Resume data is available, but no candidate skills were detected.")
    else:
        st.caption(f"{len(normalized_skills)} candidate skill(s) available from Resume Intelligence.")

    if st.button("Generate Interview Preparation", type="primary", use_container_width=True):
        if target_role == "Select a target role" or not target_role:
            st.warning("Select or enter a target role before generating preparation.")
        else:
            preparation_result = generate_interview_preparation(
                target_role=target_role,
                candidate_skills=candidate_skills,
                missing_skills=_missing_skills(),
                experience_information=candidate_experience,
                project_information=candidate_projects,
                education_information=candidate_education,
                certification_information=candidate_certifications,
            )
            st.session_state.interview_prep_result = preparation_result
            persist_user_result("interview_prep_result", preparation_result)


preparation = st.session_state.get("interview_prep_result")
if isinstance(preparation, dict):
    st.divider()
    st.markdown(
        f'<div class="prep-note"><strong>Preparation focus:</strong> {preparation.get("target_role", "Unspecified role")}</div>',
        unsafe_allow_html=True,
    )
    if st.button(
        "Generate additional questions with configured AI",
        key="ai_generate_interview_questions",
    ):
        try:
            ai_questions, model_name = generate_interview_questions_with_llm(
                target_role=str(preparation.get("target_role", "unspecified role")),
                candidate_skills=candidate_skills,
                missing_skills=_missing_skills(),
                difficulty="mixed beginner, intermediate, and advanced",
            )
        except (LLMUnavailableError, ValueError) as error:
            st.warning(f"AI interview questions were not generated: {error}")
        else:
            st.session_state.ai_interview_questions = {
                "text": ai_questions,
                "model": model_name,
            }
    ai_questions = st.session_state.get("ai_interview_questions")
    if isinstance(ai_questions, dict):
        with st.container(border=True):
            st.subheader("LLM-generated practice questions")
            st.caption(f"Generated by {ai_questions.get('model', 'configured model')}; these are not predictions of an employer's interview.")
            st.markdown(ai_questions.get("text", ""))
    difficulty_options = ["All difficulties", *[DIFFICULTY_LABELS[level] for level in DIFFICULTIES]]
    selected_difficulty_label = st.selectbox(
        "Filter questions by difficulty",
        difficulty_options,
    )
    selected_difficulty = next(
        (
            level
            for level, label in DIFFICULTY_LABELS.items()
            if label == selected_difficulty_label
        ),
        "",
    )

    _render_readiness_score()

    st.subheader("🧠 Technical Questions")
    with st.container(border=True):
        _display_topics(preparation.get("technical_interview_topics"), selected_difficulty)
        _display_questions(
            preparation.get("technical_questions"),
            "No technical questions were generated because no detected skills were available.",
            selected_difficulty,
            "technical",
            include_practice=False,
        )

    st.subheader("💬 HR Questions")
    with st.container(border=True):
        hr_topics = preparation.get("hr_interview_topics", [])
        if isinstance(hr_topics, list):
            st.dataframe(
                [
                    {
                        "Topic": item.get("topic", ""),
                        "Difficulty": DIFFICULTY_LABELS.get(
                            item.get("difficulty", "Medium"),
                            item.get("difficulty", "Medium"),
                        ),
                    }
                    for item in hr_topics
                    if isinstance(item, dict)
                    and (not selected_difficulty or item.get("difficulty") == selected_difficulty)
                ],
                hide_index=True,
                width="stretch",
            )

    st.subheader("🚀 Project Questions")
    with st.container(border=True):
        _display_questions(
            preparation.get("project_based_questions"),
            "No project-based questions were generated because no project records were available.",
            selected_difficulty,
            "project",
            include_practice=False,
        )

    answer_practice_questions = []
    for question_key in (
        "technical_questions",
        "project_based_questions",
        "skill_based_questions",
        "resume_based_questions",
    ):
        question_values = preparation.get(question_key, [])
        if isinstance(question_values, list):
            answer_practice_questions.extend(question_values)

    st.subheader("📝 Answer Practice")
    with st.container(border=True):
        _display_questions(
            answer_practice_questions,
            "No interview questions are available for answer practice.",
            selected_difficulty,
            "answer_practice",
        )

    _render_mock_interview(preparation)
    _render_improvement_plan()