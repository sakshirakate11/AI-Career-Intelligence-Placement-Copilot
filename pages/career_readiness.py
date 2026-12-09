import streamlit as st

from services.readiness_baseline import calculate_readiness_baseline
from utils.navigation import require_authenticated_page


st.set_page_config(
    page_title="Career Readiness | AI Career Intelligence",
    page_icon="📊",
    layout="wide",
)
require_authenticated_page("Career Readiness")

st.title("Career readiness")
st.caption("An explainable baseline built only from completed analyses in your account.")

resume_result = st.session_state.get("resume_score_result", {})
job_result = st.session_state.get("job_match_result", {})
skill_result = st.session_state.get("skill_gap_result", {})
interview_scores = st.session_state.get("mock_interview_scores", [])

metrics = {
    "resume_score": resume_result.get("total_score") if isinstance(resume_result, dict) else None,
    "job_match_score": (
        job_result.get("rule_based_fit_score", job_result.get("score"))
        if isinstance(job_result, dict)
        else None
    ),
    "skill_gap_score": (
        skill_result.get("match_percentage")
        if isinstance(skill_result, dict)
        else None
    ),
    "interview_score": (
        round(sum(interview_scores) / len(interview_scores))
        if isinstance(interview_scores, list) and interview_scores
        else None
    ),
}
result = calculate_readiness_baseline(metrics)

with st.container(border=True):
    st.subheader("Current readiness estimate")
    if result["score"] is None:
        st.info("Complete a resume, job, skill-gap, or interview analysis to calculate a baseline.")
    else:
        score_column, category_column = st.columns(2)
        with score_column:
            st.metric("Readiness baseline", f"{result['score']}/100")
            st.progress(result["score"] / 100)
        with category_column:
            st.metric("Category", result["category"])

st.subheader("Contributing results")
if result["factors"]:
    st.dataframe(result["factors"], hide_index=True, width="stretch")
else:
    st.info("No completed results are available yet.")

st.warning(
    "This is not a trained machine-learning prediction. No suitable labeled placement "
    "dataset is present in the project, so no classifier has been trained."
)
st.caption(result["method"])
st.markdown(
    "A supervised model should only be added after obtaining an authorized dataset with "
    "a clearly defined placement/readiness label and enough independent candidate records "
    "for leakage-safe training and evaluation. See `docs/AI_MODELS.md`."
)
