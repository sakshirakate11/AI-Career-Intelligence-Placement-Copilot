import streamlit as st
from database import DatabaseConnectionError, load_user_results, save_user_result


FEATURE_PAGES = {
    "Resume Intelligence": "pages/resume_analysis.py",
    "Job Matching": "pages/job_matching.py",
    "Skill Gap Analysis": "pages/skill_gap.py",
    "Career Roadmap": "pages/career_roadmap.py",
    "Interview Preparation": "pages/interview_prep.py",
    "Career Insights": "pages/career_copilot.py",
    "Career Readiness": "pages/career_readiness.py",
}
FEATURE_SLUGS = {
    "resume": "Resume Intelligence",
    "jobs": "Job Matching",
    "skills": "Skill Gap Analysis",
    "roadmap": "Career Roadmap",
    "interview": "Interview Preparation",
    "insights": "Career Insights",
    "readiness": "Career Readiness",
}

THEME_CSS = """
<style>
:root {
    color-scheme: dark;
    --app-bg: #0F172A;
    --sidebar-bg: #111827;
    --card-bg: #1E293B;
    --card-secondary: #273449;
    --text-primary: #F8FAFC;
    --text-secondary: #CBD5E1;
    --text-muted: #94A3B8;
    --accent-primary: #38BDF8;
    --accent-secondary: #818CF8;
    --success: #22C55E;
    --warning: #F59E0B;
    --error: #EF4444;
    --border: #334155;
}
.stApp {
    color: var(--text-primary);
    background: var(--app-bg);
    font-family: Inter, "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.stApp [data-testid="stAppViewContainer"],
.stApp [data-testid="stMain"] {
    color: var(--text-primary);
    background: var(--app-bg) !important;
}
.stApp [data-testid="stMain"] > div {
    background: transparent;
}
.stApp [data-testid="stSidebarNav"] {
    display: none;
}
.stApp [data-testid="stMainBlockContainer"],
.stApp .block-container {
    color: var(--text-primary);
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
    color: var(--text-primary) !important;
    font-family: Inter, "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.stApp [data-testid="stCaptionContainer"],
.stApp small,
.stApp .stCaption {
    color: var(--text-muted);
}
.stApp a {
    color: var(--accent-primary);
}
.stApp [data-testid="stSidebar"] {
    color: var(--text-primary);
    background: var(--sidebar-bg);
    border-right: 1px solid var(--border);
}
.stApp [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
.stApp [data-testid="stSidebar"] label,
.stApp [data-testid="stSidebar"] p {
    color: var(--text-secondary);
}
.stApp [data-testid="stSidebar"] .stButton > button {
    color: var(--text-secondary);
    background: #1E293B;
    border: 1px solid var(--border);
    border-radius: 10px;
    transition: background-color .18s ease, border-color .18s ease, transform .18s ease;
}
.stApp [data-testid="stSidebar"] .stButton > button:hover {
    color: var(--text-primary);
    background: #273449;
    border-color: var(--accent-secondary);
}
.stApp [data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card-bg);
    border-color: var(--border);
    border-radius: 14px;
}
.stApp [data-testid="stTextInput"] input,
.stApp [data-testid="stNumberInput"] input,
.stApp [data-testid="stTextArea"] textarea,
.stApp [data-testid="stDateInput"] input,
.stApp [data-testid="stTimeInput"] input,
.stApp [data-testid="stFileUploader"] section,
.stApp [data-baseweb="select"] > div {
    color: var(--text-primary);
    background: var(--card-secondary);
    border-color: var(--border);
    border-radius: 9px;
}
.stApp [data-testid="stTextInput"] input::placeholder,
.stApp [data-testid="stNumberInput"] input::placeholder,
.stApp [data-testid="stTextArea"] textarea::placeholder {
    color: var(--text-muted);
    opacity: 1;
}
.stApp [data-testid="stTextInput"] input:focus,
.stApp [data-testid="stNumberInput"] input:focus,
.stApp [data-testid="stTextArea"] textarea:focus {
    border-color: var(--accent-primary);
    box-shadow: 0 0 0 2px rgb(56 189 248 / 22%);
}
.stApp [data-testid="stTextInput"] label,
.stApp [data-testid="stNumberInput"] label,
.stApp [data-testid="stTextArea"] label,
.stApp [data-testid="stSelectbox"] label,
.stApp [data-testid="stMultiSelect"] label,
.stApp [data-testid="stFileUploader"] label,
.stApp [data-testid="stCheckbox"] label,
.stApp [data-testid="stRadio"] label,
.stApp [data-testid="stSlider"] label {
    color: var(--text-secondary);
}
.stApp [data-baseweb="popover"],
.stApp [data-baseweb="menu"],
.stApp [role="listbox"] {
    color: var(--text-primary);
    background: var(--card-bg);
    border-color: var(--border);
}
.stApp [role="option"]:hover,
.stApp [role="option"][aria-selected="true"] {
    background: var(--card-secondary);
}
.stApp [data-testid="stBaseButton-primary"] {
    color: var(--app-bg) !important;
    background: var(--accent-primary) !important;
    border: 1px solid var(--accent-primary) !important;
    border-radius: 9px;
    font-weight: 700;
    box-shadow: 0 6px 18px rgb(56 189 248 / 16%);
}
.stApp [data-testid="stBaseButton-primary"]:hover {
    background: #7DD3FC !important;
    border-color: #7DD3FC !important;
    transform: translateY(-1px);
}
.stApp [data-testid^="stBaseButton-"]:not([data-testid="stBaseButton-primary"]) {
    color: var(--text-secondary);
    background: var(--card-secondary);
    border: 1px solid var(--border);
    border-radius: 9px;
    transition: background-color .18s ease, border-color .18s ease, transform .18s ease;
}
.stApp [data-testid^="stBaseButton-"]:not([data-testid="stBaseButton-primary"]):hover {
    color: var(--text-primary);
    background: #334155;
    border-color: var(--accent-secondary);
}
.stApp [data-testid^="stBaseButton-"]:disabled,
.stApp [data-testid^="stBaseButton-"][disabled],
.stApp input:disabled,
.stApp textarea:disabled {
    color: #94A3B8 !important;
    background: #1E293B !important;
    border-color: #334155 !important;
    opacity: .65;
    cursor: not-allowed;
}
.stApp [data-testid="stExpander"] {
    color: var(--text-primary);
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
}
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stExpander"] summary p {
    color: var(--text-primary);
}
.stApp [data-testid="stAlert"] {
    color: var(--text-primary);
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 11px;
}
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
    color: var(--text-primary);
}
.stApp [data-testid="stMetric"] {
    color: var(--text-primary);
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px;
}
.stApp [data-testid="stMetric"] label,
.stApp [data-testid="stMetric"] [data-testid="stMetricLabel"] {
    color: var(--text-secondary);
}
.stApp [data-testid="stDataFrame"],
.stApp [data-testid="stTable"] {
    border-color: var(--border);
    border-radius: 10px;
}
.stApp [data-testid="stFileUploader"] section {
    border: 1px dashed var(--border);
}
.stApp [data-testid="stFileUploader"] button {
    color: var(--text-primary);
    background: var(--card-bg);
    border-color: var(--border);
}
.stApp .metric-card, .stApp .panel, .stApp .skill-panel,
.stApp .ri-score-card, .stApp .ri-empty,
.stApp .prep-note {
    color: var(--text-primary) !important;
    background: var(--card-bg) !important;
    border-color: var(--border) !important;
}
.stApp .metric-card h3, .stApp .metric-value,
.stApp .section-header h2, .stApp .skill-label,
.stApp .role-name, .stApp .priority-name,
.stApp .roadmap-item strong, .stApp .timeline-title,
.stApp .copilot-card h2 {
    color: var(--text-primary) !important;
}
.stApp .metric-meta, .stApp .dashboard-subtitle,
.stApp .role-card p, .stApp .priority-card p,
.stApp .roadmap-item p, .stApp .activity-item p,
.stApp .activity-item small, .stApp .progress-row .label {
    color: var(--text-secondary) !important;
}
.stApp .skill-card, .stApp .role-card, .stApp .priority-card,
.stApp .activity-item {
    color: var(--text-primary) !important;
    background: var(--card-secondary) !important;
    border-color: var(--border) !important;
}
.stApp .copilot-card {
    color: var(--text-primary) !important;
    background: #1E293B !important;
    border-color: var(--border) !important;
}
.stApp .copilot-card p {
    color: var(--text-secondary) !important;
}
.stApp .copilot-card input {
    color: var(--text-primary) !important;
    background: var(--card-secondary) !important;
    border-color: var(--border) !important;
}
.stApp .dashboard-title {
    color: var(--text-primary) !important;
}
.stApp .welcome-row, .stApp .metric-trend,
.stApp .skill-level, .stApp .role-match,
.stApp .activity-icon {
    color: #86EFAC !important;
}
.stApp .status-badge, .stApp .role-match, .stApp .activity-icon {
    background: rgb(34 197 94 / 12%) !important;
    border-color: rgb(34 197 94 / 30%) !important;
}
.stApp .progress-track, .stApp .ring::before {
    background: #273449;
    box-shadow: inset 0 0 0 1px var(--border);
}
.stApp .small-tag, .stApp .skill-level,
.stApp .priority-card .cta-link {
    color: #C7D2FE !important;
    background: rgb(129 140 248 / 14%) !important;
    border-color: rgb(129 140 248 / 30%) !important;
}
.stApp .priority-pill.high { color: #FCA5A5 !important; background: rgb(239 68 68 / 14%) !important; }
.stApp .priority-pill.medium { color: #FCD34D !important; background: rgb(245 158 11 / 14%) !important; }
.stApp .priority-pill.recommended { color: #7DD3FC !important; background: rgb(56 189 248 / 14%) !important; }
.stApp .match-hero h1, .stApp .gap-hero h1,
.stApp .prep-hero h1, .stApp .ri-section-title {
    color: var(--text-primary) !important;
}
.stApp .match-hero p, .stApp .gap-hero p,
.stApp .prep-hero p, .stApp .roadmap-intro,
.stApp .ri-section-copy, .stApp .ri-file-meta,
.stApp .ri-score-caption {
    color: var(--text-secondary) !important;
}
.stApp .skill-chip, .stApp .result-summary,
.stApp .ri-chip, .stApp .ri-note {
    color: var(--text-secondary) !important;
    background: var(--card-secondary) !important;
    border-color: var(--border) !important;
}
.stApp .ri-hero {
    color: var(--text-primary) !important;
    background: linear-gradient(112deg, #111827 0%, #1E293B 68%, #273449 100%) !important;
    border-color: var(--border) !important;
}
.stApp .ri-hero h1, .stApp .ri-hero p {
    color: var(--text-primary) !important;
}
.stApp .ri-score-card strong, .stApp .ri-score-card span,
.stApp .ri-result-label {
    color: var(--text-primary) !important;
}
.stApp .ri-upload-box {
    color: var(--text-secondary) !important;
    background: var(--card-secondary) !important;
    border-color: var(--text-muted) !important;
}
.stApp .ri-note {
    border-left-color: var(--accent-secondary) !important;
}
.stApp .st-key-auth_page_shell > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {
    color: var(--text-primary) !important;
    background: var(--card-bg) !important;
    border-color: var(--border) !important;
}
.stApp .st-key-auth_card {
    color: var(--text-primary) !important;
    background: var(--card-bg) !important;
}
.stApp .st-key-auth_card h2, .stApp .st-key-auth_card p,
.stApp .st-key-auth_card [data-testid="stTextInput"] label,
.stApp .st-key-auth_card [data-testid="stCheckbox"] label {
    color: var(--text-secondary) !important;
}
.stApp .st-key-auth_card [data-testid="stTextInput"] input {
    color: var(--text-primary) !important;
    background: var(--card-secondary) !important;
    border-color: var(--border) !important;
}
.stApp .st-key-auth_card [data-testid="stTextInput"] input::placeholder {
    color: var(--text-muted) !important;
}
.stApp .st-key-auth_card [data-testid="stBaseButton-secondary"] {
    color: var(--text-secondary) !important;
    background: var(--card-secondary) !important;
    border-color: var(--border) !important;
}
.stApp .st-key-auth_card [data-testid="stBaseButton-primary"] {
    color: var(--app-bg) !important;
    background: var(--accent-primary) !important;
}
.stApp .st-key-auth_card [data-testid="stCheckbox"] label > div:first-of-type {
    background: var(--card-secondary) !important;
    border-color: var(--border) !important;
}
.stApp .st-key-auth_back [data-testid^="stBaseButton-"] {
    color: var(--text-secondary);
    background: transparent;
}
@media (max-width: 760px) {
    .stApp .block-container { padding-left: 1rem; padding-right: 1rem; }
    .stApp .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (prefers-reduced-motion: reduce) {
    .stApp *, .stApp *::before, .stApp *::after { transition-duration: .01ms !important; }
}
</style>
"""


def apply_theme() -> None:
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def clear_user_session() -> None:
    """Remove authentication and all profile-derived data from this session."""
    user_data_keys = {
        "user_id",
        "user_name",
        "user_results_loaded_for",
        "requested_feature_page",
        "resume_intelligence",
        "resume_score_result",
        "resume_candidate_information",
        "resume_analysis_history",
        "active_resume_analysis_id",
        "resume_role_gap",
        "resume_copilot_messages",
        "resume_extracted_text",
        "resume_extracted_text_by_id",
        "resume_upload_version",
        "resume_target_role",
        "resume_required_skills",
        "confirm_delete_resume_id",
        "clear_resume_upload",
        "job_match_result",
        "job_matching_role",
        "sample_match_results",
        "skill_gap_result",
        "skill_gap_required_result",
        "skill_gap_role",
        "career_roadmap_result",
        "interview_prep_result",
        "mock_interview_questions",
        "mock_interview_index",
        "mock_interview_answers",
        "mock_interview_scores",
        "mock_interview_results",
        "mock_interview_active",
        "mock_interview_completed",
        "career_copilot_history",
        "job_match_results",
        "ai_roadmap_suggestions",
        "ai_interview_questions",
        "career_readiness_result",
    }
    user_data_keys.update(
        key for key in st.session_state.keys()
        if key.startswith((
            "answer_analysis_",
            "ai_answer_feedback_",
            "resume_upload_",
            "resume_chat_",
            "resume_question_",
        ))
    )
    for key in user_data_keys:
        st.session_state.pop(key, None)
    st.session_state.is_authenticated = False
    st.session_state.page = "landing"
    st.session_state.auth_tab = "signin"


def restore_user_results() -> None:
    user_id = st.session_state.get("user_id")
    if not user_id or st.session_state.get("user_results_loaded_for") == user_id:
        return

    for result_key, payload in load_user_results(user_id).items():
        st.session_state[result_key] = payload
    st.session_state.user_results_loaded_for = user_id


def persist_user_result(result_key: str, payload: object) -> None:
    user_id = st.session_state.get("user_id")
    if not user_id:
        raise RuntimeError("An authenticated user is required to save analysis results.")
    try:
        save_user_result(user_id, result_key, payload)
    except DatabaseConnectionError:
        st.warning("This analysis is available for this session, but could not be saved to your account.")
        st.session_state[result_key] = payload
        return
    st.session_state[result_key] = payload


def require_authenticated_page(active_page: str) -> None:
    """Protect a feature page and render consistent navigation for signed-in users."""
    if not st.session_state.get("is_authenticated") or not st.session_state.get("user_id"):
        st.session_state.requested_feature_page = FEATURE_PAGES[active_page]
        st.session_state.page = "auth"
        st.switch_page("app.py")
        return

    restore_user_results()
    with st.sidebar:
        st.markdown("### AI Career Copilot")
        st.caption(f"Signed in as {st.session_state.get('user_name', 'Career professional')}")
        st.divider()
        if st.button("Dashboard", key="feature_nav_dashboard", width="stretch"):
            st.switch_page("app.py")
        for label, page_path in FEATURE_PAGES.items():
            if label == active_page:
                st.markdown(f"**{label}**")
            elif st.button(label, key=f"feature_nav_{page_path}", width="stretch"):
                st.switch_page(page_path)
        st.divider()
        if st.button("Log out", key="feature_nav_logout", width="stretch"):
            clear_user_session()
            st.switch_page("app.py")
    apply_theme()