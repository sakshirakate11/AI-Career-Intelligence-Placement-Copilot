from collections.abc import Mapping

import streamlit as st
import pandas as pd
from utils.navigation import persist_user_result, require_authenticated_page

from services.career_rag import answer_with_career_rag
from services.llm_provider import LLMUnavailableError
from services.semantic_engine import SemanticModelUnavailable


st.set_page_config(page_title="Career Copilot | AI Career Intelligence", page_icon="🤖", layout="wide")
require_authenticated_page("Career Insights")

EXAMPLE_QUESTIONS = (
    "How can I improve my resume?",
    "Which skills should I learn?",
    "Which career role suits me?",
    "How should I prepare for interviews?",
    "What should I do next?",
)


def _available_career_data() -> dict[str, object]:
    """Collect completed page results and compatible aliases from session state."""
    career_data: dict[str, object] = {}
    resume_data = st.session_state.get("resume_intelligence", {})
    if not isinstance(resume_data, dict):
        resume_data = {}
    resume_aliases = {
        "detected_skills": ("detected_skills", "skills_by_category"),
        "project_information": ("project_information", "projects"),
        "certification_information": ("certification_information", "certifications"),
        "education_information": ("education_information", "education"),
        "experience_information": ("experience_information", "experience"),
    }
    for field_name, session_keys in resume_aliases.items():
        if field_name not in resume_data:
            for key in session_keys:
                if key in st.session_state:
                    resume_data[field_name] = st.session_state[key]
                    break
    if resume_data:
        career_data["resume_intelligence"] = resume_data
    active_resume_id = st.session_state.get("active_resume_analysis_id")
    extracted_resume_text = st.session_state.get("resume_extracted_text_by_id", {})
    if isinstance(extracted_resume_text, dict):
        active_text = extracted_resume_text.get(active_resume_id)
        if isinstance(active_text, str) and active_text.strip():
            career_data["resume_text"] = active_text

    source_aliases = {
        "ai_resume_score": ("resume_score_result", "score_result", "ai_resume_score", "ats_score"),
        "skill_gap_analysis": ("skill_gap_result", "skill_gap_required_result"),
        "career_roadmap": ("career_roadmap_result",),
        "interview_preparation": ("interview_prep_result",),
        "job_matching": ("job_match_result", "sample_match_results"),
    }
    for source, keys in source_aliases.items():
        for key in keys:
            if key in st.session_state:
                career_data[source] = st.session_state[key]
                break
    mock_results = st.session_state.get("mock_interview_results")
    if mock_results:
        career_data["interview_preparation"] = {
            "preparation": career_data.get("interview_preparation", {}),
            "mock_interview_results": mock_results,
        }
    return career_data


def _render_value(value: object) -> None:
    if isinstance(value, Mapping):
        st.json(value)
    elif isinstance(value, list):
        for item in value:
            st.write(f"- {item}" if isinstance(item, str) else item)
    else:
        st.write(value)


def _render_guidance(guidance: object) -> None:
    if not isinstance(guidance, dict):
        st.info("No personalized guidance is available yet.")
        return
    for label, value in guidance.items():
        with st.expander(label.replace("_", " ").title(), expanded=True):
            _render_value(value)


def _render_history() -> None:
    for exchange in reversed(st.session_state.get("career_copilot_history", [])):
        st.markdown(f"**User question:** {exchange['question']}")
        if isinstance(exchange.get("answer"), str):
            st.markdown(exchange["answer"])
            sources = exchange.get("sources", [])
            if sources:
                st.caption("Retrieved sources: " + ", ".join(sources))
            st.caption(f"Generated with configured model: {exchange.get('model', 'unknown')}")
        else:
            st.caption("Saved rule-based guidance from an earlier version (not LLM-generated).")
            st.markdown("**Career guidance**")
            _render_guidance(exchange.get("guidance"))
            st.markdown("**Recommended next action**")
            st.info(exchange.get("next_action", ""))


st.title("🤖 Career Copilot")
st.subheader("💬 Ask Your Career Question")
st.caption(
    "Answers use per-user Chroma retrieval and your configured LLM. Personal profile context "
    "is sent only to that provider. Gemini and OpenAI are hosted; Ollama can run locally."
)

with st.expander("Example questions"):
    for example in EXAMPLE_QUESTIONS:
        st.write(f"- {example}")

with st.form("career_copilot_question"):
    question = st.text_area(
        "Career question",
        placeholder="e.g. Which skills should I learn for my target role?",
        height=110,
    )
    submitted = st.form_submit_button("Ask Career Copilot", type="primary", width="stretch")
if submitted:
    if not question.strip():
        st.warning("Enter a career question before asking Career Copilot.")
    else:
        try:
            response = answer_with_career_rag(
                question=question,
                career_data=_available_career_data(),
                user_id=int(st.session_state.user_id),
            )
        except (LLMUnavailableError, SemanticModelUnavailable, RuntimeError, ValueError) as error:
            st.warning(f"AI response was not generated: {error}")
        else:
            history = st.session_state.setdefault("career_copilot_history", [])
            history.append({
                "question": question.strip(),
                "answer": response["answer"],
                "sources": response["sources"],
                "model": response["model"],
            })
            persist_user_result("career_copilot_history", history)

st.divider()
st.subheader("🎯 Career Guidance")
if st.session_state.get("career_copilot_history"):
    _render_history()
else:
    st.info("Ask a question to connect your resume, job, skill, roadmap, and interview insights.")

st.subheader("📊 Career Insights")
available_data = _available_career_data()
resume_score = available_data.get("ai_resume_score", {})
job_match = available_data.get("job_matching", {})
skill_gap = available_data.get("skill_gap_analysis", {})
mock_scores = st.session_state.get("mock_interview_scores", [])
insight_scores = []
if isinstance(resume_score, dict) and isinstance(resume_score.get("total_score"), (int, float)):
    insight_scores.append({"Analysis": "Resume", "Score": resume_score["total_score"]})
if isinstance(job_match, dict) and isinstance(job_match.get("score"), (int, float)):
    insight_scores.append({"Analysis": "Job match", "Score": job_match["score"]})
if isinstance(skill_gap, dict) and isinstance(skill_gap.get("match_percentage"), (int, float)):
    insight_scores.append({"Analysis": "Skill coverage", "Score": skill_gap["match_percentage"]})
if mock_scores:
    insight_scores.append({"Analysis": "Interview practice", "Score": round(sum(mock_scores) / len(mock_scores))})

if insight_scores:
    insight_columns = st.columns(len(insight_scores))
    for column, score in zip(insight_columns, insight_scores):
        with column:
            st.metric(score["Analysis"], f"{score['Score']}/100")
    insight_chart = pd.DataFrame(insight_scores).set_index("Analysis")
    st.bar_chart(insight_chart, y="Score", y_label="Score out of 100", x_label="Completed analysis")
else:
    st.info("Complete an analysis to see your career readiness insights here.")
if available_data:
    for source, value in available_data.items():
        with st.expander(source.replace("_", " ").title()):
            _render_value(value)
else:
    st.info("Career insights are not available yet. Complete an analysis page first.")

st.subheader("🔥 Recommended Next Action")
history = st.session_state.get("career_copilot_history", [])
st.info(history[-1]["next_action"] if history else "Ask a question to receive a personalized next action.")