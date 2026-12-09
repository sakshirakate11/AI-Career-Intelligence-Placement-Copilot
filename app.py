import html
import textwrap

import streamlit as st

from auth import (
    authenticate_user,
    ensure_users_table,
    request_password_reset,
    reset_password,
    signup_user,
)
from services.career_rag import answer_with_career_rag
from services.llm_provider import LLMUnavailableError
from services.readiness_baseline import calculate_readiness_baseline
from services.semantic_engine import SemanticModelUnavailable
from utils.navigation import (
    FEATURE_PAGES,
    FEATURE_SLUGS,
    apply_theme,
    clear_user_session,
    persist_user_result,
    restore_user_results,
)


st.set_page_config(
    page_title="AI Career Intelligence",
    page_icon="🚀",
    layout="wide",
)


def add_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
        :root { --ink:#101936; --muted:#64708c; --blue:#3568f4; --violet:#7758e8; --line:#e5eaf5; }
        [data-testid="stAppViewContainer"] { background:#fbfcff; color:var(--ink); font-family:'DM Sans',sans-serif; }
        [data-testid="stHeader"], [data-testid="stToolbar"], footer { display:none; }
        [data-testid="stSidebarNav"] { display:none; }
        .block-container { max-width:1240px; padding:24px 48px 0; }
        h1,h2,h3 { font-family:'Manrope',sans-serif; color:var(--ink); }
        .brand { display:flex; align-items:center; gap:11px; color:var(--ink); font-family:'Manrope',sans-serif; font-size:16px; font-weight:800; }
        .brand-mark { display:grid; place-items:center; width:33px; height:33px; border-radius:10px; color:#fff; background:linear-gradient(145deg,var(--blue),var(--violet)); box-shadow:0 8px 18px rgba(53,104,244,.24); }
        .topbar { display:flex; align-items:center; justify-content:space-between; padding:8px 0 30px; }.nav { display:flex; gap:34px; margin-left:80px; }.nav a { color:#68738e; font-size:13px; font-weight:600; text-decoration:none; }.nav a:hover { color:var(--blue); }
        .hero { display:grid; grid-template-columns:1fr 1fr; align-items:center; gap:65px; min-height:570px; padding:35px 0 72px; }.eyebrow { display:inline-flex; gap:8px; margin-bottom:21px; color:var(--blue); font-size:11px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; }.eyebrow:before { content:''; width:23px; height:2px; margin-top:7px; background:var(--blue); } h1 { max-width:570px; margin:0; font-size:clamp(42px,5vw,69px); line-height:1.04; letter-spacing:-.045em; } h1 span { display:block; color:var(--blue); }.hero-copy { max-width:520px; margin:26px 0 25px; color:var(--muted); font-size:16px; line-height:1.75; }
        .primary-btn, .secondary-btn { width:100%; border:0; border-radius:9px; padding:14px 18px; font-family:'DM Sans',sans-serif; font-size:13px; font-weight:700; cursor:pointer; transition:transform .2s ease,box-shadow .2s ease,background .2s ease; }.primary-btn { color:#fff; background:var(--blue); box-shadow:0 10px 22px rgba(53,104,244,.2); }.secondary-btn { color:var(--ink); background:transparent; text-align:left; }.primary-btn:hover { background:#244dcc; box-shadow:0 13px 26px rgba(53,104,244,.28); transform:translateY(-2px); }
        .visual-wrap { position:relative; min-height:430px; }.visual-glow { position:absolute; inset:35px 15px 20px 25px; border-radius:50%; background:radial-gradient(circle,rgba(95,128,244,.17),transparent 66%); }.workspace { position:absolute; top:48px; right:18px; width:min(100%,485px); overflow:hidden; border:1px solid #d1daf2; border-radius:17px; background:rgba(255,255,255,.9); box-shadow:0 24px 60px rgba(40,64,129,.14); transform:rotate(2deg); }.workspace-top { display:flex; justify-content:space-between; padding:15px 19px; border-bottom:1px solid var(--line); }.window-dots { display:flex; gap:5px; }.window-dots i { width:6px; height:6px; border-radius:50%; background:#c7d0e5; }.window-dots i:first-child { background:#ffb26b; }.window-dots i:last-child { background:#8fd9bf; }.workspace-label { color:#8690a9; font-size:9px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; }.workspace-body { display:grid; grid-template-columns:105px 1fr; min-height:304px; }.workspace-side { padding:22px 14px; background:#f7f9fe; }.side-logo { width:24px; height:24px; margin-bottom:28px; border-radius:7px; background:var(--blue); }.side-line { width:69px; height:8px; margin:17px 0; border-radius:4px; background:#dfe6f5; }.side-line.active { width:76px; background:#d2dcff; }.workspace-main { padding:24px 22px; }.dash-kicker { color:#8290ae; font-size:10px; font-weight:700; }.dash-title { margin:5px 0 20px; font-family:'Manrope',sans-serif; font-size:20px; font-weight:800; }.dash-grid { display:grid; grid-template-columns:1.25fr 1fr; gap:11px; }.dash-card { padding:14px; border:1px solid #edf0f7; border-radius:10px; background:#fff; }.dash-card.wide { grid-column:span 2; }.card-label { color:#8994ae; font-size:9px; font-weight:700; }.card-number { margin:6px 0 10px; font-family:'Manrope',sans-serif; font-size:24px; font-weight:800; }.progress { height:6px; overflow:hidden; border-radius:4px; background:#e9edfa; }.progress b { display:block; width:78%; height:100%; border-radius:inherit; background:linear-gradient(90deg,var(--blue),var(--violet)); }.mini-bars { display:flex; align-items:end; gap:5px; height:42px; margin-top:9px; }.mini-bars i { display:block; width:13%; border-radius:3px 3px 0 0; background:#b7c5fc; }.mini-bars i:nth-child(1){height:35%}.mini-bars i:nth-child(2){height:55%;background:#91a7f8}.mini-bars i:nth-child(3){height:46%}.mini-bars i:nth-child(4){height:78%;background:var(--blue)}.mini-bars i:nth-child(5){height:65%;background:var(--violet)}.mini-bars i:nth-child(6){height:94%;background:#5fc8d8}.skill-row { display:flex; justify-content:space-between; margin-top:9px; color:#586580; font-size:10px; }.skill-row b { color:var(--blue); }.floating { position:absolute; z-index:2; display:flex; align-items:center; gap:10px; padding:12px 15px; border:1px solid #dee4f4; border-radius:11px; background:rgba(255,255,255,.95); box-shadow:0 13px 27px rgba(48,67,123,.13); color:#596680; font-size:11px; font-weight:700; }.floating strong { display:block; margin-top:3px; color:var(--ink); font-family:'Manrope',sans-serif; font-size:15px; }.float-one{top:25px;left:-2px}.float-two{right:-9px;bottom:81px}.float-three{bottom:22px;left:47px}.float-icon{display:grid;place-items:center;width:26px;height:26px;border-radius:8px;color:var(--blue);background:#edf2ff}.float-three .float-icon{color:#21a985;background:#e7f8f1}
        .band { margin:0 -48px; padding:34px max(48px,calc((100vw - 1144px)/2)); border-top:1px solid var(--line); border-bottom:1px solid var(--line); background:#f7f9ff; }.band-inner { display:flex; align-items:center; justify-content:space-between; gap:25px; }.band-label { color:#7d89a3; font-size:11px; font-weight:800; letter-spacing:.1em; text-transform:uppercase; }.stats { display:flex; gap:52px; }.stat strong { display:block; font-family:'Manrope',sans-serif; font-size:16px; }.stat small { display:block; margin-top:4px; color:#8a95ac; font-size:10px; }
        .section { padding:105px 0 44px; }.section-heading { max-width:570px; margin-bottom:38px; }.section-heading h2 { margin:0 0 13px; font-size:35px; letter-spacing:-.035em; line-height:1.15; }.section-heading p { margin:0; color:var(--muted); font-size:14px; line-height:1.7; }.feature-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:15px; }.feature-card { min-height:174px; padding:25px 24px; border:1px solid var(--line); border-radius:12px; background:#fff; transition:transform .2s ease,box-shadow .2s ease; }.feature-card:hover { box-shadow:0 14px 30px rgba(44,68,130,.08); transform:translateY(-4px); }.feature-icon { display:grid; place-items:center; width:38px; height:38px; margin-bottom:20px; border-radius:10px; color:var(--blue); background:#edf2ff; }.feature-card h3 { margin:0 0 7px; font-size:15px; }.feature-card p { margin:0; color:var(--muted); font-size:12px; line-height:1.55; }.steps { display:grid; grid-template-columns:repeat(4,1fr); border-top:1px solid var(--line); }.step { padding:31px 25px 25px 0; }.step:not(:last-child) { margin-right:28px; border-right:1px solid var(--line); }.step-number { margin-bottom:29px; color:var(--blue); font-family:'Manrope',sans-serif; font-size:12px; font-weight:800; }.step h3 { margin:0 0 9px; font-size:15px; }.step p { max-width:190px; margin:0; color:var(--muted); font-size:12px; line-height:1.6; }
        .cta { display:flex; align-items:center; justify-content:space-between; gap:30px; margin:104px 0 80px; padding:50px 57px; border-radius:17px; background:linear-gradient(110deg,#182b68,#283d8b 58%,#5148a2); box-shadow:0 20px 45px rgba(31,52,122,.18); }.cta h2 { margin:0 0 9px; color:#fff; font-size:29px; }.cta p { margin:0; color:#bfcaf0; font-size:13px; }.cta .primary-btn { width:auto; color:var(--ink); background:#fff; box-shadow:none; }.footer { display:flex; align-items:center; justify-content:space-between; padding:26px 0 35px; border-top:1px solid var(--line); color:#8993a8; font-size:11px; }.footer-meta { display:flex; gap:25px; }
        .auth-page { min-height:calc(100vh - 70px); display:grid; grid-template-columns:1fr 1fr; align-items:center; gap:70px; padding:35px 0 85px; }.auth-brand { margin-bottom:30px; }.auth-brand p { max-width:420px; margin:24px 0 30px; color:var(--muted); font-size:15px; line-height:1.7; }.auth-title { max-width:500px; margin:0; font-size:clamp(40px,4.5vw,62px); line-height:1.06; letter-spacing:-.045em; }.benefit { margin:15px 0; color:#53617e; font-size:13px; }.benefit span { display:inline-grid; place-items:center; width:21px; height:21px; margin-right:10px; border-radius:50%; color:#1fa986; background:#e6f8f1; }.auth-card { padding:37px 40px; border:1px solid var(--line); border-radius:17px; background:#fff; box-shadow:0 24px 60px rgba(40,64,129,.12); }.back-link { display:inline-block; margin-bottom:25px; color:#66728d; font-size:12px; font-weight:700; text-decoration:none; }.auth-card h2 { margin:0 0 8px; font-size:27px; }.auth-card > p { margin:0 0 24px; color:var(--muted); font-size:13px; line-height:1.6; }.auth-switch { display:flex; gap:4px; margin-bottom:27px; padding:4px; border-radius:9px; background:#f1f4fb; }.auth-switch button { flex:1; border:0; border-radius:7px; padding:10px; color:#7b87a1; background:transparent; font-family:inherit; font-size:12px; font-weight:700; cursor:pointer; }.auth-switch .active { color:var(--blue); background:#fff; box-shadow:0 2px 7px rgba(44,68,130,.08); }.auth-card label { display:block; margin:16px 0 7px; color:#53617e; font-size:12px; font-weight:700; }.auth-card input { width:100%; box-sizing:border-box; border:1px solid #dce3f1; border-radius:8px; padding:12px; color:var(--ink); font:13px 'DM Sans',sans-serif; }.auth-card input:focus { border-color:var(--blue); outline:2px solid #dce5ff; }.auth-options { display:flex; justify-content:flex-end; margin:13px 0 21px; }.forgot { color:var(--blue); font-size:11px; font-weight:700; }.auth-card .stButton { margin-top:18px; }.auth-card .stButton button { width:100%; border:0; border-radius:9px; padding:13px; color:#fff; background:var(--blue); font-weight:700; }.auth-card .stButton button:hover { color:#fff; background:#244dcc; }.auth-footer { margin-top:20px; text-align:center; color:#7d89a3; font-size:12px; }.auth-footer a { color:var(--blue); font-weight:700; cursor:pointer; }
        @media (max-width:820px) { .block-container{padding:20px 24px 0}.nav{display:none}.hero,.auth-page{grid-template-columns:1fr;gap:25px}.visual-wrap{min-height:410px}.workspace{right:0}.float-two{right:-2px}.band{margin:0 -24px;padding:30px 24px}.band-inner{display:block}.stats{flex-wrap:wrap;gap:20px 30px;margin-top:22px}.feature-grid,.steps{grid-template-columns:repeat(2,1fr)}.step:nth-child(2){border-right:0}.step:nth-child(3),.step:nth-child(4){border-top:1px solid var(--line)}.cta{display:block;margin-top:80px;padding:38px 30px}.cta .primary-btn{margin-top:27px}.footer{display:block}.footer-meta{margin-top:15px} }
        @media (max-width:520px) { h1{font-size:43px}.hero-copy{font-size:14px}.visual-wrap{min-height:345px;transform:scale(.9);transform-origin:top left;width:111%}.workspace{top:35px}.float-one{top:13px}.float-two{bottom:55px}.float-three{bottom:4px;left:28px}.feature-grid,.steps{grid-template-columns:1fr}.step{border-right:0!important;border-bottom:1px solid var(--line)}.step:last-child{border-bottom:0}.step:not(:last-child){margin-right:0}.step-number{margin-bottom:16px}.section{padding-top:78px}.section-heading h2{font-size:29px}.cta h2{font-size:25px}.auth-card{padding:28px 22px}.footer-meta{display:block;line-height:2} }
        </style>
        """,
        unsafe_allow_html=True,
    )


DASHBOARD_CSS = """
<style>
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f172a 0%, #111827 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.18);
    }
    [data-testid="stSidebar"] .block-container {
        padding-top: 1.2rem;
        padding-bottom: 1rem;
    }
    [data-testid="stSidebar"] .stButton > button {
        width: 100%;
        justify-content: flex-start;
        border: 1px solid transparent;
        background: rgba(255,255,255,0.03);
        color: #e2e8f0;
        border-radius: 12px;
        padding: 0.72rem 0.8rem;
        font-size: 0.96rem;
        font-weight: 600;
        text-align: left;
        box-shadow: none;
        margin: 0.22rem 0;
        transition: all 0.2s ease;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(99,102,241,0.14);
        border-color: rgba(129,140,248,0.42);
        transform: translateX(2px);
    }
    [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        background: rgba(239,68,68,0.10);
        color: #fecaca;
        border-color: rgba(239,68,68,0.25);
    }
    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 0 0 1.2rem;
        padding: 0.2rem 0.35rem 0.8rem;
        color: #f8fafc;
        font-size: 1.1rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        border-bottom: 1px solid rgba(148,163,184,0.14);
    }
    .sidebar-brand span {
        display: inline-grid;
        place-items: center;
        width: 30px;
        height: 30px;
        border-radius: 10px;
        background: linear-gradient(135deg, #4f46e5, #7c3aed);
        box-shadow: 0 10px 22px rgba(99,102,241,0.35);
    }
    .sidebar-active {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        margin: 0.22rem 0;
        padding: 0.72rem 0.8rem;
        border: 1px solid rgba(129,140,248,0.42);
        border-radius: 12px;
        background: linear-gradient(90deg, rgba(99,102,241,0.28), rgba(59,130,246,0.12));
        color: #ffffff;
        font-size: 0.96rem;
        font-weight: 700;
        box-shadow: inset 3px 0 0 #a5b4fc, 0 8px 20px rgba(15,23,42,0.16);
    }
    .sidebar-footer {
        margin-top: 1.2rem;
        padding-top: 0.9rem;
        border-top: 1px solid rgba(148,163,184,0.14);
        color: rgba(226,232,240,0.7);
        font-size: 0.7rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }
    .dashboard-shell {
        padding: 0.5rem 0 2rem;
    }
    .dashboard-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 1rem;
        margin-bottom: 1.35rem;
    }
    .welcome-row {
        margin: 0 0 0.55rem;
        color: #4f46e5;
        font-size: 0.96rem;
        font-weight: 700;
        letter-spacing: -0.01em;
    }
    .dashboard-title {
        margin: 0 0 0.4rem;
        color: #0f172a;
        font-size: clamp(2rem, 2.8vw, 2.8rem);
        line-height: 1.1;
        font-weight: 800;
        letter-spacing: -0.04em;
    }
    .dashboard-subtitle {
        margin: 0;
        color: #64748b;
        font-size: 1rem;
        line-height: 1.6;
    }
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.45rem 0.8rem;
        border-radius: 999px;
        background: rgba(16,185,129,0.08);
        border: 1px solid rgba(16,185,129,0.18);
        color: #047857;
        font-size: 0.8rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .status-badge span {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #10b981;
        box-shadow: 0 0 0 4px rgba(16,185,129,0.12);
    }
    .metric-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 1rem;
        margin: 1.2rem 0 1.8rem;
    }
    .content-grid {
        display: grid;
        grid-template-columns: 1.2fr 1fr;
        gap: 1.1rem;
        margin-bottom: 1.2rem;
    }
    .metric-card {
        padding: 1.1rem 1.1rem 0.9rem;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        background: rgba(255,255,255,0.9);
        box-shadow: 0 14px 30px rgba(15,23,42,0.04);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 18px 35px rgba(79,70,229,0.08);
    }
    .metric-card-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 0.9rem;
    }
    .metric-icon {
        display: inline-grid;
        place-items: center;
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: linear-gradient(135deg, rgba(79,70,229,0.12), rgba(59,130,246,0.16));
        font-size: 1.15rem;
    }
    .metric-trend {
        font-size: 0.75rem;
        font-weight: 700;
        color: #10b981;
    }
    .metric-card h3 {
        margin: 0 0 0.6rem;
        color: #475569;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.01em;
    }
    .metric-value {
        margin: 0;
        color: #0f172a;
        font-size: clamp(1.8rem, 2.1vw, 2.2rem);
        font-weight: 800;
        letter-spacing: -0.04em;
    }
    .metric-meta {
        margin-top: 0.35rem;
        color: #64748b;
        font-size: 0.82rem;
    }
    .panel {
        padding: 1.2rem 1.2rem 1rem;
        border: 1px solid #e2e8f0;
        border-radius: 22px;
        background: rgba(255,255,255,0.9);
        box-shadow: 0 14px 32px rgba(15,23,42,0.04);
    }
    .section-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 1rem;
    }
    .section-header h2 {
        margin: 0;
        color: #0f172a;
        font-size: 1.4rem;
        font-weight: 800;
        letter-spacing: -0.03em;
    }
    .small-tag {
        padding: 0.28rem 0.6rem;
        border-radius: 999px;
        background: #eef2ff;
        color: #4338ca;
        font-size: 0.72rem;
        font-weight: 700;
    }
    .readiness-wrap {
        display: grid;
        grid-template-columns: 220px 1fr;
        gap: 1.3rem;
        align-items: center;
        margin-top: 0.8rem;
    }
    .ring {
        position: relative;
        width: 170px;
        height: 170px;
        margin: 0 auto;
        border-radius: 50%;
        background: conic-gradient(#4f46e5 0 78%, #e2e8f0 78% 100%);
        display: grid;
        place-items: center;
    }
    .ring::before {
        content: "";
        width: 118px;
        height: 118px;
        border-radius: 50%;
        background: white;
        box-shadow: inset 0 0 0 1px #e2e8f0;
    }
    .ring-value {
        position: absolute;
        color: #0f172a;
        font-size: 2rem;
        font-weight: 800;
        letter-spacing: -0.04em;
    }
    .readiness-list {
        display: grid;
        gap: 0.8rem;
    }
    .progress-row {
        display: grid;
        gap: 0.35rem;
    }
    .progress-row .label {
        display: flex;
        justify-content: space-between;
        color: #475569;
        font-size: 0.82rem;
        font-weight: 600;
    }
    .progress-track {
        width: 100%;
        height: 10px;
        border-radius: 999px;
        background: #edf2f7;
        overflow: hidden;
    }
    .progress-fill {
        display: block;
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #4f46e5 0%, #7c3aed 100%);
    }
    .skills-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.8rem;
        margin-top: 0.8rem;
    }
    .skill-card {
        padding: 0.8rem 0.8rem 0.7rem;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        background: #f8fafc;
    }
    .skill-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .skill-label {
        font-size: 0.9rem;
        font-weight: 700;
        color: #0f172a;
    }
    .skill-level {
        padding: 0.25rem 0.45rem;
        border-radius: 999px;
        background: rgba(79,70,229,0.08);
        color: #4338ca;
        font-size: 0.66rem;
        font-weight: 700;
    }
    .role-grid,
    .priority-grid,
    .roadmap-grid,
    .activity-list {
        display: grid;
        gap: 0.8rem;
        margin-top: 0.9rem;
    }
    .role-card,
    .priority-card,
    .activity-item {
        padding: 0.9rem 0.9rem 0.8rem;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        background: #f8fafc;
    }
    .role-card-top,
    .priority-card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.6rem;
        margin-bottom: 0.45rem;
    }
    .role-name,
    .priority-name {
        font-size: 1rem;
        font-weight: 800;
        color: #0f172a;
    }
    .role-match,
    .priority-pill {
        padding: 0.26rem 0.5rem;
        border-radius: 999px;
        font-size: 0.7rem;
        font-weight: 700;
    }
    .role-match {
        background: rgba(16,185,129,0.09);
        color: #047857;
    }
    .priority-pill.high { background: rgba(239,68,68,0.08); color: #b91c1c; }
    .priority-pill.medium { background: rgba(245,158,11,0.1); color: #b45309; }
    .priority-pill.recommended { background: rgba(59,130,246,0.1); color: #1d4ed8; }
    .role-card p,
    .priority-card p,
    .roadmap-item p,
    .activity-item p {
        margin: 0.25rem 0 0.75rem;
        color: #64748b;
        line-height: 1.55;
        font-size: 0.82rem;
    }
    .cta-link {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 120px;
        padding: 0.55rem 0.8rem;
        border-radius: 10px;
        background: linear-gradient(90deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        border: none;
        font-weight: 700;
        font-size: 0.78rem;
        cursor: pointer;
    }
    .priority-card .cta-link {
        background: rgba(79,70,229,0.09);
        color: #4338ca;
        border: 1px solid rgba(79,70,229,0.14);
    }
    .roadmap-wrap {
        display: grid;
        gap: 0.8rem;
    }
    .roadmap-item {
        position: relative;
        padding: 0.9rem 0.8rem 0.8rem 1.1rem;
        border-left: 2px solid #dbeafe;
        margin-left: 0.6rem;
    }
    .roadmap-item::before {
        content: "";
        position: absolute;
        left: -0.45rem;
        top: 1.05rem;
        width: 0.75rem;
        height: 0.75rem;
        border-radius: 50%;
        background: linear-gradient(135deg, #4f46e5, #7c3aed);
        box-shadow: 0 0 0 4px rgba(79,70,229,0.12);
    }
    .roadmap-item strong {
        display: inline-block;
        margin-bottom: 0.25rem;
        color: #0f172a;
        font-size: 0.8rem;
        font-weight: 800;
    }
    .timeline-title {
        color: #0f172a;
        font-size: 0.95rem;
        font-weight: 800;
    }
    .activity-item {
        display: flex;
        align-items: center;
        gap: 0.8rem;
    }
    .activity-icon {
        display: inline-grid;
        place-items: center;
        width: 30px;
        height: 30px;
        border-radius: 10px;
        background: rgba(16,185,129,0.12);
        color: #047857;
        font-weight: 800;
    }
    .activity-item small {
        color: #64748b;
        font-size: 0.72rem;
    }
    .copilot-card {
        margin-top: 1.2rem;
        padding: 1.15rem 1.2rem;
        border: 1px solid rgba(79,70,229,0.14);
        border-radius: 22px;
        background: linear-gradient(135deg, rgba(79,70,229,0.05), rgba(14,165,233,0.04));
        box-shadow: 0 18px 35px rgba(79,70,229,0.06);
    }
    .copilot-card h2 {
        margin: 0 0 0.35rem;
        color: #0f172a;
        font-size: 1.45rem;
        letter-spacing: -0.03em;
    }
    .copilot-card p {
        margin: 0 0 0.9rem;
        color: #475569;
        line-height: 1.6;
    }
    .copilot-card input {
        width: 100%;
        border: 1px solid #dbeafe;
        border-radius: 12px;
        padding: 0.8rem 0.9rem;
        background: rgba(255,255,255,0.8);
        color: #0f172a;
        font-size: 0.92rem;
    }
    .copilot-card .stButton {
        margin-top: 0.75rem;
    }
    .copilot-card .stButton > button {
        background: linear-gradient(90deg, #4f46e5 0%, #7c3aed 100%);
        border: none;
        color: white;
        font-weight: 700;
        border-radius: 12px;
        padding: 0.7rem 1rem;
    }
    @media (max-width: 1100px) {
        .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .content-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 900px) {
        .dashboard-header { display: block; }
        .status-badge { margin-top: 0.8rem; }
    }
    @media (max-width: 700px) {
        .metric-grid, .skills-grid { grid-template-columns: 1fr; }
        .readiness-wrap { grid-template-columns: 1fr; }
    }
</style>
"""


def go_to(page):
    st.session_state.page = page
    st.rerun()


def logout_user():
    clear_user_session()


def render_dashboard():
    try:
        restore_user_results()
    except Exception:
        st.warning("Saved analyses could not be loaded. You can still use this session.")

    user_name = html.escape(st.session_state.get("user_name", "Career professional"))
    st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)
    apply_theme()

    with st.sidebar:
        st.markdown('<div class="sidebar-brand"><span>🚀</span>AI Career Copilot</div>', unsafe_allow_html=True)
        nav_items = [
            "📊 Dashboard",
            "📄 Resume Analysis",
            "💼 Job Matching",
            "🧠 Skill Gap",
            "🎯 Career Roadmap",
            "🎤 Interview Prep",
            "💬 Career Copilot",
            "📈 Career Insights",
            "📊 Career Readiness",
            "🚪 Logout",
        ]

        for item in nav_items:
            if item == "🚪 Logout":
                if st.button(item, key="sidebar_logout", use_container_width=True, type="secondary"):
                    logout_user()
                    st.rerun()
            elif item == "📊 Dashboard":
                st.markdown('<div class="sidebar-active"><span>📊</span>Dashboard</div>', unsafe_allow_html=True)
            else:
                label = item
                nav_key = f"nav_{label.replace(' ', '_').replace('📄','resume').replace('💼','jobs').replace('🧠','skills').replace('🎯','roadmap').replace('🎤','interview').replace('💬','copilot').replace('📈','insights')}"
                if st.button(label, key=nav_key, use_container_width=True):
                    feature_name = {
                        "📄 Resume Analysis": "Resume Intelligence",
                        "💼 Job Matching": "Job Matching",
                        "🧠 Skill Gap": "Skill Gap Analysis",
                        "🎯 Career Roadmap": "Career Roadmap",
                        "🎤 Interview Prep": "Interview Preparation",
                        "💬 Career Copilot": "Career Insights",
                        "📈 Career Insights": "Career Insights",
                        "📊 Career Readiness": "Career Readiness",
                    }[item]
                    st.switch_page(FEATURE_PAGES[feature_name])

        st.markdown('<div class="sidebar-footer">Workspace ready</div>', unsafe_allow_html=True)

    resume_score_result = st.session_state.get("resume_score_result", {})
    resume_score = resume_score_result.get("total_score") if isinstance(resume_score_result, dict) else None
    job_match_result = st.session_state.get("job_match_result", {})
    job_match_score = job_match_result.get("score") if isinstance(job_match_result, dict) else None
    skill_gap_result = st.session_state.get("skill_gap_result", {})
    skill_match_score = skill_gap_result.get("match_percentage") if isinstance(skill_gap_result, dict) else None
    interview_scores = st.session_state.get("mock_interview_scores", [])
    interview_score = round(sum(interview_scores) / len(interview_scores)) if interview_scores else None
    readiness_result = calculate_readiness_baseline({
        "resume_score": resume_score,
        "job_match_score": job_match_score,
        "skill_gap_score": skill_match_score,
        "interview_score": interview_score,
    })
    readiness_score = readiness_result["score"]
    has_readiness_data = bool(readiness_result["factors"])

    def metric_value(value: object) -> str:
        return f"{value}%" if isinstance(value, (int, float)) else "Not analyzed"

    metric_cards = [
        ("📈", "Career Readiness", metric_value(readiness_score), "Untrained, equal-weight baseline" if has_readiness_data else "Complete an analysis to begin"),
        ("📝", "Resume Score", metric_value(resume_score), "Based on your saved resume" if resume_score is not None else "Upload a resume to begin"),
        ("💼", "Job Match", metric_value(job_match_score), "Your latest target role" if job_match_score is not None else "Choose a target role to begin"),
        ("🧠", "Skill Gap", metric_value(skill_match_score), "Target-role skill coverage" if skill_match_score is not None else "Analyze a real job description"),
        ("🎤", "Interview Readiness", metric_value(interview_score), "Based on submitted practice answers" if interview_score is not None else "Practice an interview to begin"),
    ]

    metrics_html = "".join(
        f"""
        <div class="metric-card">
            <div class="metric-card-header">
                <div class="metric-icon">{icon}</div>
                <div class="metric-trend">●</div>
            </div>
            <h3>{title}</h3>
            <p class="metric-value">{value}</p>
            <div class="metric-meta">{meta}</div>
        </div>
        """ for icon, title, value, meta in metric_cards
    )

    readiness_items = [
        ("Resume Strength", resume_score),
        ("Role Alignment", job_match_score),
        ("Target Skill Coverage", skill_match_score),
        ("Interview Readiness", interview_score),
    ]
    readiness_items = [(label, score) for label, score in readiness_items if isinstance(score, (int, float))]
    readiness_html = "".join(
        f"""
        <div class="progress-row">
            <div class="label"><span>{label}</span><strong>{score}%</strong></div>
            <div class="progress-track"><span class="progress-fill" style="width: {score}%"></span></div>
        </div>
        """ for label, score in readiness_items
    )

    detected_skills = st.session_state.get("resume_intelligence", {})
    detected_skills = detected_skills.get("detected_skills", {}) if isinstance(detected_skills, dict) else {}
    skill_names = [skill for skills in detected_skills.values() if isinstance(skills, list) for skill in skills] if isinstance(detected_skills, dict) else []
    skill_cards = [(name, "Detected", 0) for name in skill_names[:8]]
    skill_cards_html = "".join(
        f"""
        <div class="skill-card">
            <div class="skill-card-top">
                <div class="skill-label">{name}</div>
                <div class="skill-level">{level}</div>
            </div>
        </div>
        """ for name, level, score in skill_cards
    )

    role_cards = (
        [(job_match_result.get("job_title", "Target role"), f"{job_match_score}% Match", job_match_result.get("summary", "Latest completed role comparison."))]
        if isinstance(job_match_result, dict) and isinstance(job_match_score, (int, float))
        else []
    )
    roles_html = "".join(
        f"""
        <div class="role-card">
            <div class="role-card-top">
                <div class="role-name">{title}</div>
                <div class="role-match">{match}</div>
            </div>
            <p>{desc}</p>
        </div>
        """ for title, match, desc in role_cards
    )
    if not roles_html:
        roles_html = '<p class="empty-state">Run Job Matching to see your latest target-role alignment.</p>'

    missing_skills = skill_gap_result.get("missing_skills", []) if isinstance(skill_gap_result, dict) else []
    priority_cards = [
        (item.get("skill", ""), item.get("priority", "Recommended"), "Recommended from your target-role skill analysis.", str(item.get("priority", "recommended")).lower())
        for item in missing_skills[:3]
        if isinstance(item, dict)
    ]
    priorities_html = "".join(
        f"""
        <div class="priority-card">
            <div class="priority-card-top">
                <div class="priority-name">{skill}</div>
                <div class="priority-pill {level_class}">{priority}</div>
            </div>
            <p>{reason}</p>
        </div>
        """ for skill, priority, reason, level_class in priority_cards
    )
    if not priorities_html:
        priorities_html = '<p class="empty-state">Complete Skill Gap Analysis to see recommended skills here.</p>'

    roadmap = st.session_state.get("career_roadmap_result", {})
    phases = roadmap.get("learning_phases", []) if isinstance(roadmap, dict) else []
    roadmap_items = [
        (phase.get("phase_name", "Learning phase"), phase.get("main_objective", ""))
        for phase in phases[:3]
        if isinstance(phase, dict)
    ]
    roadmap_html = "".join(
        f"""
        <div class="roadmap-item">
            <strong>{days}</strong>
            <div class="timeline-title">{item}</div>
        </div>
        """ for days, item in roadmap_items
    )
    if not roadmap_html:
        roadmap_html = '<p class="empty-state">Generate a roadmap to see your learning milestones here.</p>'

    activity_items = [
        (label, "Completed")
        for key, label in (
            ("resume_intelligence", "Resume analysis"),
            ("job_match_result", "Job matching"),
            ("skill_gap_result", "Skill gap analysis"),
            ("career_roadmap_result", "Career roadmap"),
            ("interview_prep_result", "Interview preparation"),
        )
        if st.session_state.get(key)
    ]
    activity_html = "".join(
        f"""
        <div class="activity-item">
            <div class="activity-icon">✓</div>
            <div>
                <div>{title}</div>
                <small>{time}</small>
            </div>
        </div>
        """ for title, time in activity_items
    )
    if not activity_html:
        activity_html = '<p class="empty-state">Your completed analyses will appear here.</p>'

    dashboard_html = f"""
    <div class="dashboard-shell">
        <div class="dashboard-header">
            <div>
                <div class="welcome-row">Welcome back, {user_name} 👋</div>
                <h1 class="dashboard-title">Career Intelligence Dashboard</h1>
                <p class="dashboard-subtitle">Your personalized overview of career readiness, skills and opportunities.</p>
            </div>
            <div class="status-badge"><span></span>AI Career System Ready</div>
        </div>

        <div class="metric-grid">
            {metrics_html}
        </div>

        <div class="content-grid">
            <div class="panel">
                <div class="section-header">
                    <h2>Career Readiness</h2>
                    <div class="small-tag">{metric_value(readiness_score)}</div>
                </div>
                <div class="readiness-wrap">
                    <div class="ring"><div class="ring-value">{metric_value(readiness_score)}</div></div>
                    <div class="readiness-list">{readiness_html or '<p class="empty-state">Complete an analysis to build your readiness overview.</p>'}</div>
                </div>
            </div>

            <div class="panel">
                <div class="section-header">
                    <h2>Technical Skills</h2>
                </div>
                <div class="skills-grid">{skill_cards_html or '<p class="empty-state">Analyze a resume to see your detected skills.</p>'}</div>
            </div>
        </div>

        <div class="content-grid">
            <div class="panel">
                <div class="section-header">
                    <h2>Recommended Career Roles</h2>
                </div>
                <div class="role-grid">{roles_html}</div>
            </div>

            <div class="panel">
                <div class="section-header">
                    <h2>Priority Skills to Learn</h2>
                </div>
                <div class="priority-grid">{priorities_html}</div>
            </div>
        </div>

        <div class="content-grid">
            <div class="panel">
                <div class="section-header">
                    <h2>Your Career Roadmap</h2>
                </div>
                <div class="roadmap-wrap">{roadmap_html}</div>
            </div>

            <div class="panel">
                <div class="section-header">
                    <h2>Recent Activity</h2>
                </div>
                <div class="activity-list">{activity_html}</div>
            </div>
        </div>

    </div>
    """

    st.html(textwrap.dedent(dashboard_html))

    action_columns = st.columns(3)
    action_items = (
        ("Analyze Resume", "pages/resume_analysis.py"),
        ("Find Job Matches", "pages/job_matching.py"),
        ("Build Skill Plan", "pages/skill_gap.py"),
        ("Generate Roadmap", "pages/career_roadmap.py"),
        ("Practice Interview", "pages/interview_prep.py"),
        ("Career Insights", "pages/career_copilot.py"),
        ("Career Readiness", "pages/career_readiness.py"),
    )
    for index, (label, page_path) in enumerate(action_items):
        with action_columns[index % len(action_columns)]:
            if st.button(label, key=f"dashboard_action_{index}", width="stretch"):
                st.switch_page(page_path)

    st.subheader("Ask Career Copilot")
    copilot_prompt = st.text_input(
        "Career question",
        key="copilot_prompt",
        placeholder="Ask about your next career move...",
    )
    if st.button("Ask Copilot", key="ask_copilot_button", type="primary"):
        if not copilot_prompt.strip():
            st.warning("Enter a question before asking Career Copilot.")
        else:
            career_data = {
                "resume_intelligence": st.session_state.get("resume_intelligence", {}),
                "ai_resume_score": st.session_state.get("resume_score_result", {}),
                "job_matching": st.session_state.get("job_match_result", {}),
                "skill_gap_analysis": st.session_state.get("skill_gap_result", {}),
                "career_roadmap": st.session_state.get("career_roadmap_result", {}),
                "interview_preparation": st.session_state.get("interview_prep_result", {}),
            }
            active_id = st.session_state.get("active_resume_analysis_id")
            extracted_texts = st.session_state.get("resume_extracted_text_by_id", {})
            if isinstance(extracted_texts, dict) and extracted_texts.get(active_id):
                career_data["resume_text"] = extracted_texts[active_id]
            try:
                response = answer_with_career_rag(
                    question=copilot_prompt,
                    career_data=career_data,
                    user_id=int(st.session_state.user_id),
                )
            except (LLMUnavailableError, SemanticModelUnavailable, RuntimeError, ValueError) as error:
                st.warning(f"AI response was not generated: {error}")
            else:
                st.markdown(response["answer"])
                if response["sources"]:
                    st.caption("Retrieved sources: " + ", ".join(response["sources"]))
                history = st.session_state.setdefault("career_copilot_history", [])
                history.append({
                    "question": copilot_prompt.strip(),
                    "answer": response["answer"],
                    "sources": response["sources"],
                    "model": response["model"],
                })
                persist_user_result("career_copilot_history", history)


AUTH_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
[data-testid="stAppViewContainer"]:has(.st-key-auth_page_shell) { background:#f4f6fb; }
[data-testid="stAppViewContainer"]:has(.st-key-auth_page_shell) .block-container { max-width:1160px; padding:24px 48px 45px; }
[data-testid="stAppViewContainer"]:has(.st-key-auth_page_shell) [data-testid="stSidebar"] { display:none; }
.st-key-auth_page_shell > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { display:grid; grid-template-columns:1fr 1fr; gap:0; align-items:stretch; overflow:hidden; border:1px solid #e4e8f1; border-radius:18px; background:#fff; box-shadow:0 28px 80px rgba(20,30,58,.12); font-family:'DM Sans',sans-serif; }
.st-key-auth_page_shell [data-testid="stColumn"] { width:100%!important; min-width:0; }
.st-key-auth_card [data-testid="stHorizontalBlock"] { display:flex; gap:1rem; overflow:visible; border:0; border-radius:0; background:transparent; box-shadow:none; }
.auth-brand { position:relative; display:flex; flex-direction:column; justify-content:center; min-height:650px; height:100%; box-sizing:border-box; overflow:hidden; padding:58px 56px; color:#f6f7ff; background:radial-gradient(ellipse at 18% 15%,rgba(107,121,255,.32),transparent 36%),radial-gradient(ellipse at 95% 85%,rgba(139,76,228,.26),transparent 42%),linear-gradient(145deg,#10152d 0%,#1a1b43 53%,#28214e 100%); }
.auth-brand:before,.auth-brand:after { position:absolute; content:''; pointer-events:none; }
.auth-brand:before { top:-140px; right:-130px; width:380px; height:380px; border:1px solid rgba(202,204,255,.12); border-radius:50%; box-shadow:0 0 0 32px rgba(202,204,255,.025),0 0 0 68px rgba(202,204,255,.02); }
.auth-brand:after { right:-80px; bottom:-150px; width:420px; height:300px; border-radius:50%; background:radial-gradient(ellipse,rgba(132,94,236,.18),transparent 70%); filter:blur(8px); }
.auth-brand > * { position:relative; z-index:1; }
.auth-brand a { display:none!important; }
.auth-brand .brand { display:flex; align-items:center; gap:11px; margin-bottom:74px; color:#f7f8ff; font-family:'Manrope',sans-serif; font-size:15px; font-weight:800; }
.auth-brand .brand-mark { display:grid; place-items:center; width:36px; height:36px; border:1px solid rgba(255,255,255,.22); border-radius:11px; color:#fff; background:linear-gradient(145deg,#6983ff,#9664e9); box-shadow:0 9px 24px rgba(86,91,224,.32); }
.auth-title { max-width:430px; margin:0; color:#f7f8ff; font-family:'Manrope',sans-serif; font-size:clamp(34px,3.8vw,48px); font-weight:800; line-height:1.13; letter-spacing:-.025em; }
.auth-title span { color:transparent; background:linear-gradient(95deg,#9db5ff,#c2a2ff); background-clip:text; -webkit-background-clip:text; }
.auth-brand p { max-width:390px; margin:20px 0 29px; color:#c0c6df; font-size:13px; line-height:1.75; }
.benefit { display:flex; align-items:center; gap:12px; margin:14px 0; color:#e4e7f5; font-size:12px; font-weight:500; }
.benefit span { display:grid; place-items:center; flex:0 0 29px; width:29px; height:29px; border:1px solid rgba(169,184,255,.2); border-radius:9px; color:#b8c5ff; background:rgba(139,157,255,.1); font-size:13px; }
.st-key-auth_card { display:flex; flex-direction:column; justify-content:center; min-height:650px; padding:54px clamp(32px,5vw,68px); background:#fff; }
.st-key-auth_card h2 { margin:0 0 8px; color:#151a2e; font-family:'Manrope',sans-serif; font-size:25px; font-weight:800; line-height:1.25; }
.st-key-auth_card p { color:#788198; }
.st-key-auth_card > [data-testid="stVerticalBlock"] > div > p { margin:0 0 25px; font-size:12px; line-height:1.6; }
.auth-switch { display:flex; gap:4px; margin-bottom:21px; padding:4px; border:1px solid #e8ebf3; border-radius:9px; background:#f5f6fa; }
.auth-switch button { flex:1; border:0; border-radius:6px; padding:10px; color:#7b8498; background:transparent; font-family:'DM Sans',sans-serif; font-size:11px; font-weight:700; cursor:pointer; }
.auth-switch .active { color:#4c54b8; background:#fff; box-shadow:0 2px 8px rgba(23,34,73,.1); }
.st-key-auth_card [data-testid="stTextInput"] label { display:block; margin:9px 0 6px; color:#424a60; font-size:11px; font-weight:700; }
.st-key-auth_card [data-testid="stTextInput"] input { width:100%; box-sizing:border-box; border:1px solid #dfe4ee; border-radius:8px; padding:11px 12px; color:#1e2539; background:#fbfcfe; font:12px 'DM Sans',sans-serif; transition:border-color .18s ease,box-shadow .18s ease,background .18s ease; }
.st-key-auth_card [data-testid="stTextInput"] input:focus { border-color:#727ce0; outline:0; background:#fff; box-shadow:0 0 0 3px rgba(104,117,224,.12); }
.st-key-auth_card [data-testid="stTextInput"] { margin-bottom:4px; }
.auth-options { display:flex; align-items:center; justify-content:space-between; margin:5px 0 16px; }
.auth-options .forgot { color:#5c63c7; font-size:10px; font-weight:700; }
.st-key-auth_card [data-testid="stCheckbox"] label { margin:0; color:#697187; font-size:10px; font-weight:500; }
.st-key-auth_card [data-testid="stCheckbox"] { gap:7px; }
.st-key-auth_card [data-testid="stCheckbox"] label > div:first-of-type { border:1px solid #cbd2e1!important; border-radius:4px!important; background:#fff!important; }
.st-key-auth_card [data-testid="stCheckbox"] label:has(input:checked) > div:first-of-type { border-color:#635fd0!important; background:#635fd0!important; }
.st-key-auth_card .stButton { width:100%; margin-top:12px; }
.st-key-auth_card .stButton p { color:inherit!important; }
.st-key-auth_card [data-testid="stElementContainer"]:has([data-testid^="stBaseButton-"]) { width:100%; }
.st-key-auth_card [data-testid="stBaseButton-secondary"] { width:100%; min-height:42px; border:1px solid #e4e7ef; border-radius:8px; color:#535d74; background:#f6f7fa; box-shadow:none; font-family:'DM Sans',sans-serif; font-size:11px; font-weight:700; transition:transform .18s ease,box-shadow .18s ease,background .18s ease; }
.st-key-auth_card [data-testid="stBaseButton-primary"] { width:100%; min-height:42px; border:0; border-radius:8px; color:#fff; background:linear-gradient(100deg,#535fce,#7655c9); box-shadow:0 8px 18px rgba(86,86,190,.2); font-family:'DM Sans',sans-serif; font-size:12px; font-weight:700; transition:transform .18s ease,box-shadow .18s ease,background .18s ease; }
.st-key-auth_card [data-testid^="stBaseButton-"]:hover { transform:translateY(-1px); border-color:#cdd3e7; background:#eef0f7; }
.st-key-auth_card [data-testid="stBaseButton-primary"]:hover { background:linear-gradient(100deg,#606cdd,#8464d6); box-shadow:0 11px 22px rgba(86,86,190,.27); }
.st-key-auth_card input[type="checkbox"] { accent-color:#635fd0; }
.st-key-auth_card [data-testid="stAlert"] { margin-top:12px; border-radius:8px; font-size:11px; }
.st-key-auth_back .stButton { margin:0 0 12px; }.st-key-auth_back [data-testid^="stBaseButton-"] { min-height:32px; border:0; padding:0; color:#68728a; background:transparent; box-shadow:none; font-size:11px; font-weight:700; }.st-key-auth_back [data-testid^="stBaseButton-"]:hover { color:#515dc6; background:transparent; }
.back-link { display:inline-block; margin:0 0 12px; color:#68728a; font-size:11px; font-weight:700; text-decoration:none; }
.back-link:hover { color:#515dc6; }
@media (max-width:800px) { [data-testid="stAppViewContainer"]:has(.st-key-auth_page_shell) .block-container { max-width:600px; padding:20px 24px 35px; }.st-key-auth_page_shell > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { grid-template-columns:1fr; }.auth-brand { min-height:0; padding:36px 38px; }.auth-brand .brand { margin-bottom:30px; }.auth-title { max-width:520px; font-size:37px; }.auth-brand p { margin:14px 0 17px; }.benefit { display:inline-flex; width:calc(50% - 8px); margin:7px 8px 0 0; font-size:10px; }.benefit span { flex-basis:25px; width:25px; height:25px; }.st-key-auth_card { min-height:0; padding:37px 38px 42px; } }
@media (max-width:520px) { [data-testid="stAppViewContainer"]:has(.st-key-auth_page_shell) .block-container { padding:12px 12px 24px; }.st-key-auth_page_shell > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { border-radius:13px; }.auth-brand { padding:27px 24px 25px; }.auth-brand .brand { margin-bottom:22px; font-size:13px; }.auth-title { font-size:31px; }.auth-brand p { margin:12px 0 14px; font-size:11px; }.benefit { width:100%; margin:6px 0; font-size:10px; }.st-key-auth_card { padding:30px 24px 34px; }.st-key-auth_card h2 { font-size:22px; } }
@media (prefers-reduced-motion:reduce) { *,*::before,*::after { transition-duration:.01ms!important; } }
</style>
"""


def render_auth():
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    apply_theme()
    with st.container(key="auth_back"):
        if st.button("← Back to Home", key="back_home", type="secondary"):
            go_to("landing")
    with st.container(key="auth_page_shell"):
        left_column, right_column = st.columns(2, gap=None)
        with left_column:
            st.markdown('<div class="auth-brand"><div class="brand"><span class="brand-mark">✦</span>AI Career Intelligence</div><h1 class="auth-title">Your Career.<br><span>Powered by Intelligence.</span></h1><p>Make your next move with a clearer view of your strengths, opportunities, and career path.</p><div class="benefit"><span>✦</span>Personalized Career Insights</div><div class="benefit"><span>⌁</span>Smart Skill Gap Analysis</div><div class="benefit"><span>◎</span>AI-Powered Job Matching</div><div class="benefit"><span>↗</span>Personalized Career Roadmap</div></div>', unsafe_allow_html=True)
        with right_column:
            with st.container(key="auth_card"):
                st.markdown('<h2>Welcome to Your AI Career Journey</h2><p>Sign in to continue or create a new account to get started.</p>', unsafe_allow_html=True)
                notice = st.session_state.pop("auth_notice", None)
                if notice:
                    st.success(notice)
                sign_up = st.session_state.get("auth_tab", "signin") == "signup"
                tab_one, tab_two = st.columns(2)
                with tab_one:
                    if st.button("Sign In", key="tab_signin", type="secondary" if sign_up else "primary", use_container_width=True):
                        st.session_state.auth_tab = "signin"
                        st.rerun()
                with tab_two:
                    if st.button("Sign Up", key="tab_signup", type="primary" if sign_up else "secondary", use_container_width=True):
                        st.session_state.auth_tab = "signup"
                        st.rerun()
                if sign_up:
                    full_name = st.text_input("Full Name", key="full_name", placeholder="Your full name")
                    signup_email = st.text_input("Email Address", key="signup_email", placeholder="you@example.com")
                    show_signup_password = st.checkbox("Show password", key="show_signup_password")
                    password_type = "default" if show_signup_password else "password"
                    signup_password = st.text_input("Password", type=password_type, key="signup_password", placeholder="Create a password")
                    confirm_password = st.text_input("Confirm Password", type=password_type, key="confirm_password", placeholder="Enter your password again")
                    if st.button("Create Account", key="create_account", type="primary", use_container_width=True):
                        result = signup_user(full_name, signup_email, signup_password, confirm_password)
                        if result["success"]:
                            st.session_state.auth_tab = "signin"
                            st.session_state.auth_notice = result["message"]
                            st.session_state.pop("signup_email", None)
                            st.session_state.pop("signup_password", None)
                            st.session_state.pop("confirm_password", None)
                            st.session_state.pop("full_name", None)
                            st.rerun()
                        else:
                            st.error(result["message"])
                    st.markdown('<div class="auth-footer">Already have an account?</div>', unsafe_allow_html=True)
                    if st.button("Sign In", key="switch_signin"):
                        st.session_state.auth_tab = "signin"
                        st.rerun()
                elif st.session_state.get("auth_tab") == "forgot":
                    st.markdown("Enter your account email and we will send a short-lived reset code if the account exists.")
                    reset_email = st.text_input("Account email", key="reset_email", placeholder="you@example.com")
                    if st.button("Send reset code", key="send_reset_code", type="primary", use_container_width=True):
                        result = request_password_reset(reset_email)
                        if result["success"]:
                            st.success(result["message"])
                        else:
                            st.error(result["message"])

                    reset_code = st.text_input("Reset code", key="reset_code", type="password")
                    new_password = st.text_input("New password", key="reset_new_password", type="password")
                    confirm_new_password = st.text_input("Confirm new password", key="reset_confirm_password", type="password")
                    if st.button("Reset password", key="submit_password_reset", type="primary", use_container_width=True):
                        result = reset_password(
                            reset_email,
                            reset_code,
                            new_password,
                            confirm_new_password,
                        )
                        if result["success"]:
                            st.session_state.auth_tab = "signin"
                            st.session_state.auth_notice = result["message"]
                            for key in ("reset_email", "reset_code", "reset_new_password", "reset_confirm_password"):
                                st.session_state.pop(key, None)
                            st.rerun()
                        else:
                            st.error(result["message"])
                    if st.button("Back to sign in", key="back_to_signin"):
                        st.session_state.auth_tab = "signin"
                        st.rerun()
                else:
                    signin_email = st.text_input("Email Address", key="signin_email", placeholder="you@example.com")
                    show_signin_password = st.checkbox("Show password", key="show_signin_password")
                    signin_password = st.text_input("Password", type="default" if show_signin_password else "password", key="signin_password", placeholder="Enter your password")
                    if st.button("Forgot password?", key="forgot_password_button"):
                        st.session_state.auth_tab = "forgot"
                        st.rerun()
                    if st.button("Sign In", key="submit_signin", type="primary", use_container_width=True):
                        user = authenticate_user(signin_email, signin_password)
                        if user is None:
                            st.error("Invalid email or password.")
                        else:
                            st.session_state.is_authenticated = True
                            st.session_state.user_id = user.id
                            st.session_state.user_name = user.full_name
                            st.session_state.pop("signin_email", None)
                            st.session_state.pop("signin_password", None)
                            requested_page = st.session_state.pop("requested_feature_page", None)
                            if requested_page in FEATURE_PAGES.values():
                                st.switch_page(requested_page)
                            st.session_state.page = "dashboard"
                            st.rerun()
                    st.markdown('<div class="auth-footer">Don\'t have an account?</div>', unsafe_allow_html=True)
                    if st.button("Create one", key="switch_signup"):
                        st.session_state.auth_tab = "signup"
                        st.rerun()


LANDING_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --pc-bg:#090d19; --pc-text:#f2f5ff; --pc-muted:#a3afca; --pc-line:rgba(164,177,220,.15); }
html { scroll-behavior:smooth; }
[data-testid="stAppViewContainer"]:has(.pc-brand) { background:linear-gradient(180deg,#090d19,#0b1020 58%,#080b17); color:var(--pc-text); }
[data-testid="stAppViewContainer"]:has(.pc-brand) .block-container { max-width:1280px; padding:24px 54px 0; }
[data-testid="stAppViewContainer"]:has(.pc-brand) [data-testid="stSidebar"] { display:none; }
[data-testid="stAppViewContainer"]:has(.pc-brand) [data-testid="stMain"] { background-image:linear-gradient(rgba(120,143,207,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(120,143,207,.035) 1px,transparent 1px); background-size:48px 48px; }
.pc-brand,.pc-nav,.pc-hero-copy,.pc-preview,.pc-section,.pc-final-cta,.pc-footer { font-family:'DM Sans',sans-serif; }
.pc-nav { display:flex; align-items:center; justify-content:space-between; gap:24px; padding:8px 0 20px; border-bottom:1px solid var(--pc-line); }
.pc-explore-link { display:block; min-height:43px; box-sizing:border-box; border:1px solid rgba(164,177,220,.24); border-radius:8px; padding:13px 14px; color:#e7ebfa!important; background:rgba(255,255,255,.045); font-size:11px; font-weight:700; line-height:17px; text-align:center; text-decoration:none!important; transition:transform .2s ease,border-color .2s ease; }
.pc-explore-link:hover { transform:translateY(-1px); border-color:rgba(164,177,220,.48); }
.pc-brand { display:flex; align-items:center; gap:10px; color:var(--pc-text)!important; font-family:'Manrope',sans-serif; font-size:15px; font-weight:800; text-decoration:none!important; white-space:nowrap; }
.pc-brand-mark { display:grid; place-items:center; width:36px; height:36px; border:1px solid rgba(164,177,220,.24); border-radius:11px; background:linear-gradient(145deg,#5276f5,#8b61ed); box-shadow:0 8px 24px rgba(87,109,245,.25); }
.pc-nav-links { display:flex; align-items:center; gap:28px; }.pc-nav-links a,.pc-nav-note { color:#aab5d0; font-size:12px; font-weight:600; text-decoration:none; }.pc-nav-links a:hover { color:white; }
.pc-nav-note { color:#c0cae1; }.pc-nav-note:before { content:''; display:inline-block; width:7px; height:7px; margin-right:9px; border-radius:50%; background:#63d8b3; box-shadow:0 0 0 4px rgba(99,216,179,.1); }
.pc-hero-copy { padding:55px 0 30px; }.pc-eyebrow,.pc-section-kicker { color:#a7b6ff; font-size:10px; font-weight:800; letter-spacing:.13em; text-transform:uppercase; }.pc-eyebrow { margin-bottom:22px; }
.pc-hero-title { max-width:650px; margin:0; color:var(--pc-text); font-family:'Manrope',sans-serif; font-size:clamp(43px,5vw,66px); font-weight:800; line-height:1.04; letter-spacing:-.03em; }
.pc-hero-title span { color:transparent; background:linear-gradient(100deg,#8ca6ff,#b49aff 55%,#76d7f0); background-clip:text; -webkit-background-clip:text; }
.pc-hero-copy p { max-width:500px; margin:22px 0; color:var(--pc-muted); font-size:14px; line-height:1.8; }.pc-value-line { display:flex; flex-wrap:wrap; gap:9px 18px; color:#8794b3; font-size:10px; font-weight:600; }.pc-value-line span:before { content:'✓'; margin-right:7px; color:#7ce0be; }
.pc-preview { margin:42px 0 30px; padding:1px; border:1px solid rgba(164,177,220,.2); border-radius:15px; background:linear-gradient(140deg,rgba(128,154,255,.3),rgba(164,177,220,.06) 38%,rgba(155,123,255,.2)); box-shadow:0 25px 65px rgba(0,0,0,.32); animation:pc-rise .7s ease both; }
.pc-preview-inner { overflow:hidden; padding:19px; border-radius:14px; background:linear-gradient(145deg,rgba(19,26,47,.97),rgba(12,17,32,.98)); backdrop-filter:blur(16px); }
.pc-preview-top,.pc-preview-heading { display:flex; align-items:center; justify-content:space-between; gap:10px; }.pc-preview-top { padding-bottom:14px; border-bottom:1px solid var(--pc-line); }.pc-window-dots { display:flex; gap:5px; }.pc-window-dots i { width:6px; height:6px; border-radius:50%; background:#64708d; }
.pc-preview-label { color:#8492b5; font-size:9px; font-weight:800; letter-spacing:.1em; text-transform:uppercase; }.pc-state { padding:5px 8px; border:1px solid var(--pc-line); border-radius:20px; color:#bac5df; font-size:8px; font-weight:700; white-space:nowrap; }
.pc-preview-heading { align-items:flex-end; padding:18px 0 14px; }.pc-preview-heading h2 { margin:4px 0 0; color:#f1f4ff; font-family:'Manrope',sans-serif; font-size:18px; }.pc-preview-heading small { color:#7886a8; font-size:9px; }
.pc-metric-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:9px; }.pc-metric { min-height:97px; padding:12px; border:1px solid rgba(164,177,220,.12); border-radius:9px; background:rgba(255,255,255,.035); }.pc-metric.wide { grid-column:span 2; min-height:68px; }
.pc-metric-label { display:block; color:#9aa7c5; font-size:9px; font-weight:600; }.pc-metric-value { display:block; margin-top:9px; color:#f4f6ff; font-family:'Manrope',sans-serif; font-size:19px; }.pc-metric-value small { color:#8794b3; font-family:'DM Sans',sans-serif; font-size:9px; font-weight:500; }
.pc-meter { height:4px; margin-top:8px; overflow:hidden; border-radius:8px; background:rgba(164,177,220,.12); }.pc-meter span { display:block; width:0; height:100%; border-radius:inherit; background:linear-gradient(90deg,#6e8eff,#9b7bff); opacity:.72; }.pc-placeholder { display:flex; align-items:center; gap:7px; margin-top:9px; color:#7f8cad; font-size:9px; }.pc-placeholder i { width:6px; height:6px; border-radius:50%; background:#8b9cff; }.pc-preview-foot { margin:11px 2px 0; color:#727f9e; font-size:8px; line-height:1.5; }
.pc-section { padding:68px 0 10px; scroll-margin-top:24px; }.pc-section-head { display:flex; align-items:flex-end; justify-content:space-between; gap:25px; margin-bottom:24px; }.pc-section-kicker { margin-bottom:9px; font-size:9px; }.pc-section h2 { max-width:600px; margin:0; color:var(--pc-text); font-family:'Manrope',sans-serif; font-size:30px; line-height:1.2; }.pc-section-head p { max-width:370px; margin:0; color:#929fbd; font-size:11px; line-height:1.7; }
.pc-feature-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }.pc-feature-card { min-height:160px; padding:20px; border:1px solid rgba(164,177,220,.14); border-radius:10px; background:linear-gradient(145deg,rgba(22,29,51,.88),rgba(14,19,35,.82)); transition:transform .2s ease,border-color .2s ease; animation:pc-rise .5s ease both; }.pc-feature-card:hover { transform:translateY(-3px); border-color:rgba(137,157,255,.42); }
.pc-feature-icon { display:grid; place-items:center; width:33px; height:33px; margin-bottom:17px; border:1px solid rgba(141,160,255,.24); border-radius:9px; color:#a9b8ff; background:rgba(118,143,255,.1); font-size:16px; }.pc-feature-card h3 { margin:0 0 7px; color:#edf1ff; font-family:'Manrope',sans-serif; font-size:13px; }.pc-feature-card p { margin:0; color:#929fbd; font-size:10px; line-height:1.65; }
.pc-steps { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); border-top:1px solid var(--pc-line); }.pc-step { padding:22px 18px 14px 0; }.pc-step:not(:last-child) { margin-right:20px; border-right:1px solid var(--pc-line); }.pc-step-number { display:block; margin-bottom:20px; color:#a7b6ff; font-family:'Manrope',sans-serif; font-size:10px; font-weight:800; }.pc-step h3 { margin:0 0 7px; color:#edf1ff; font-family:'Manrope',sans-serif; font-size:12px; }.pc-step p { max-width:205px; margin:0; color:#929fbd; font-size:10px; line-height:1.65; }
.pc-final-cta { margin:78px 0 30px; padding:30px 34px; border:1px solid rgba(173,164,255,.24); border-radius:12px; background:linear-gradient(110deg,rgba(50,67,133,.48),rgba(45,39,100,.42) 54%,rgba(20,73,104,.34)); }.pc-final-cta h2 { margin:7px 0; color:#f4f5ff; font-family:'Manrope',sans-serif; font-size:22px; }.pc-final-cta p { margin:0; color:#b0bbd8; font-size:11px; }.pc-footer { display:flex; justify-content:space-between; gap:15px; padding:20px 0 26px; border-top:1px solid var(--pc-line); color:#7e8ba9; font-size:9px; }.pc-footer-brand { color:#d5dcf2; font-family:'Manrope',sans-serif; font-size:10px; font-weight:700; }
[data-testid="stAppViewContainer"]:has(.pc-brand) footer.pc-footer { display:flex; }
.pc-meter span[style] { width:0!important; }
[data-testid="stAppViewContainer"]:has(.pc-brand) .stButton > button,[data-testid="stAppViewContainer"]:has(.pc-brand) [data-testid="stLinkButton"] a { min-height:43px; border:1px solid rgba(164,177,220,.24); border-radius:8px; padding:0 14px; color:#e7ebfa; background:rgba(255,255,255,.045); font-family:'DM Sans',sans-serif; font-size:11px; font-weight:700; box-shadow:none; transition:transform .2s ease,border-color .2s ease; }
[data-testid="stAppViewContainer"]:has(.pc-brand) .stButton > button[kind="primary"] { border-color:transparent; color:white; background:linear-gradient(100deg,#5479f5,#855de8); box-shadow:0 8px 22px rgba(77,94,226,.24); }.pc-feature-card:nth-child(2) { animation-delay:.05s; }.pc-feature-card:nth-child(3) { animation-delay:.1s; }.pc-feature-card:nth-child(4) { animation-delay:.15s; }.pc-feature-card:nth-child(5) { animation-delay:.2s; }.pc-feature-card:nth-child(6) { animation-delay:.25s; }
@keyframes pc-rise { from { opacity:0; transform:translateY(10px); } to { opacity:1; transform:translateY(0); } }
@media (max-width:900px) { [data-testid="stAppViewContainer"]:has(.pc-brand) .block-container { padding:20px 28px 0; }.pc-nav-note { display:none; }.pc-nav-links { gap:20px; }.pc-section-head { display:block; }.pc-section-head p { margin-top:10px; }.pc-feature-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width:620px) { [data-testid="stAppViewContainer"]:has(.pc-brand) .block-container { padding:15px 18px 0; }.pc-nav-links { gap:14px; }.pc-nav-links a { font-size:10px; }.pc-brand { font-size:12px; }.pc-brand-mark { width:31px; height:31px; }.pc-hero-copy { padding:39px 0 20px; }.pc-hero-title { font-size:42px; }.pc-hero-copy p { font-size:12px; }.pc-preview { margin:15px 0 24px; }.pc-preview-inner { padding:14px; }.pc-feature-grid,.pc-steps { grid-template-columns:1fr; }.pc-feature-card { min-height:0; }.pc-feature-icon { margin-bottom:12px; }.pc-section { padding-top:55px; }.pc-section h2 { font-size:26px; }.pc-step { padding:16px 0; border-right:0!important; border-bottom:1px solid var(--pc-line); margin-right:0!important; }.pc-step:last-child { border-bottom:0; }.pc-step-number { margin-bottom:11px; }.pc-final-cta { margin-top:55px; padding:22px 20px; }.pc-final-cta h2 { font-size:19px; }.pc-footer { flex-direction:column; } }
@media (prefers-reduced-motion:reduce) { html { scroll-behavior:auto; } *,*::before,*::after { animation-duration:.01ms!important; transition-duration:.01ms!important; } }
</style>
"""


def render_landing():
    st.markdown(LANDING_CSS, unsafe_allow_html=True)
    apply_theme()
    st.markdown(
        '<header class="pc-nav"><a class="pc-brand" href="#top"><span class="pc-brand-mark">✦</span>AI Career Copilot</a><nav class="pc-nav-links"><a href="#features">Platform</a><a href="#how-it-works">How It Works</a></nav><span class="pc-nav-note">Career intelligence workspace</span></header>',
        unsafe_allow_html=True,
    )

    hero_copy, preview = st.columns([1.02, 0.98], gap="large")
    with hero_copy:
        st.markdown(
            '<section class="pc-hero-copy" id="top"><div class="pc-eyebrow">AI career intelligence &amp; placement copilot</div><h1 class="pc-hero-title">Your Career.<br>Your Intelligence.<br><span>Your Future.</span></h1><p>Turn your experience into a clearer next move. Explore resume insights, role alignment, skill gaps, interview preparation and a practical career roadmap in one workspace.</p><div class="pc-value-line"><span>Resume intelligence</span><span>Role alignment</span><span>Actionable next steps</span></div></section>',
            unsafe_allow_html=True,
        )
        analyze_col, explore_col = st.columns([1.1, 1])
        with analyze_col:
            if st.button("Analyze My Resume", key="home_analyze", type="primary", use_container_width=True):
                go_to("auth")
        with explore_col:
            st.markdown('<a class="pc-explore-link" href="#features">Explore Features</a>', unsafe_allow_html=True)

    with preview:
        st.markdown(
            '<section class="pc-preview" aria-label="Career workspace preview"><div class="pc-preview-inner"><div class="pc-preview-top"><div class="pc-window-dots"><i></i><i></i><i></i></div><span class="pc-preview-label">Career intelligence / workspace</span><span class="pc-state">PROFILE NOT ANALYZED</span></div><div class="pc-preview-heading"><div><span class="pc-preview-label">YOUR CAREER OVERVIEW</span><h2>Make your next move clear.</h2></div><small>Workspace preview</small></div><div class="pc-metric-grid"><article class="pc-metric"><span class="pc-metric-label">Career Readiness Score</span><strong class="pc-metric-value">-- <small>/ 100</small></strong><div class="pc-meter"><span></span></div></article><article class="pc-metric"><span class="pc-metric-label">Resume Analysis</span><span class="pc-placeholder"><i></i>Ready when you add a resume</span><div class="pc-meter"><span style="width:34%"></span></div></article><article class="pc-metric"><span class="pc-metric-label">Job Match Percentage</span><strong class="pc-metric-value">--<small>%</small></strong><span class="pc-placeholder">Choose a target role to begin</span></article><article class="pc-metric"><span class="pc-metric-label">Skill Gap Analysis</span><span class="pc-placeholder"><i></i>Personalized to your profile</span><div class="pc-meter"><span style="width:66%"></span></div></article><article class="pc-metric wide"><span class="pc-metric-label">AI Career Recommendations</span><span class="pc-placeholder"><i></i>Your next steps appear after profile analysis</span></article></div><p class="pc-preview-foot">Preview values are intentionally empty. Your analysis is based on the profile you provide.</p></div></section>',
            unsafe_allow_html=True,
        )

    features = [
        ("▤", "Resume Intelligence", "Surface resume strengths and opportunities to make your profile clearer for your next application.", "resume"),
        ("◎", "Job Matching", "Compare your profile with target roles and understand where your experience aligns.", "jobs"),
        ("◈", "Skill Gap Analysis", "Identify relevant skills to build around the roles you want to pursue.", "skills"),
        ("⌁", "Career Roadmap", "Turn your priorities into a focused learning and career plan.", "roadmap"),
        ("◉", "Interview Preparation", "Practice role-focused questions and prepare to communicate your experience.", "interview"),
        ("↗", "Career Insights", "Keep your readiness, skills and opportunities in view as you plan your next move.", "insights"),
    ]
    feature_html = "".join(
        f'<a class="pc-feature-card" href="?feature={slug}#features" aria-label="Open {title}"><span class="pc-feature-icon" aria-hidden="true">{icon}</span><h3>{title}</h3><p>{description}</p></a>'
        for icon, title, description, slug in features
    )
    st.markdown(
        '<section class="pc-section" id="features"><div class="pc-section-head"><div><div class="pc-section-kicker">One connected workspace</div><h2>Career tools built around your next move.</h2></div><p>Bring your profile, opportunities and development priorities into one clear view.</p></div><div class="pc-feature-grid">'
        + feature_html
        + '</div></section>',
        unsafe_allow_html=True,
    )

    steps = [
        ("01", "Build your profile", "Bring together your resume and the role or direction you have in mind."),
        ("02", "Review your strengths", "Explore resume insights and see how your experience comes across."),
        ("03", "Find your next priorities", "Understand role alignment and the skills worth developing."),
        ("04", "Plan the next step", "Use your roadmap and interview preparation to move forward with focus."),
    ]
    steps_html = "".join(
        f'<article class="pc-step"><span class="pc-step-number">{number} / 04</span><h3>{title}</h3><p>{description}</p></article>'
        for number, title, description in steps
    )
    st.markdown(
        '<section class="pc-section" id="how-it-works"><div class="pc-section-head"><div><div class="pc-section-kicker">A practical path forward</div><h2>From profile to plan, one step at a time.</h2></div><p>A simple workflow that helps you turn what you know into what to do next.</p></div><div class="pc-steps">'
        + steps_html
        + '</div></section><section class="pc-final-cta" id="get-started"><div class="pc-section-kicker">Make your next move count</div><h2>Start with a clearer picture of your career.</h2><p>Sign in or create your account to explore your career workspace.</p></section>',
        unsafe_allow_html=True,
    )
    cta_left, cta_button, cta_right = st.columns([1.2, 1, 1.2])
    with cta_button:
        if st.button("Create Your Career Profile", key="home_cta", type="primary", use_container_width=True):
            go_to("auth")

    st.markdown(
        '<footer class="pc-footer"><div><div class="pc-footer-brand">✦ &nbsp; AI Career Intelligence &amp; Placement Copilot</div><div style="margin-top:5px">A focused workspace for career development.</div></div><div>Built with Python &amp; Streamlit</div></footer>',
        unsafe_allow_html=True,
    )


add_styles()
ensure_users_table()

if "page" not in st.session_state:
    st.session_state.page = "landing"
if "auth_tab" not in st.session_state:
    st.session_state.auth_tab = "signin"
if "is_authenticated" not in st.session_state:
    st.session_state.is_authenticated = False

requested_feature = st.query_params.get("feature")
if requested_feature in FEATURE_SLUGS:
    requested_page = FEATURE_PAGES[FEATURE_SLUGS[requested_feature]]
    st.session_state.requested_feature_page = requested_page
    st.query_params.pop("feature", None)
    if st.session_state.is_authenticated:
        st.switch_page(requested_page)
    st.session_state.page = "auth"

if st.session_state.get("is_authenticated"):
    if st.session_state.page != "dashboard":
        st.session_state.page = "dashboard"
    render_dashboard()
elif st.session_state.page == "auth":
    render_auth()
else:
    render_landing()