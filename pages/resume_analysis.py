import html
import uuid
from datetime import datetime
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from io import BytesIO

import streamlit as st

from services.ats_scorer import calculate_resume_score
from services.career_rag import answer_with_career_rag
from services.job_matcher import normalize_skills
from services.llm_provider import LLMUnavailableError
from services.resume_analyzer import (
	extract_candidate_information,
	extract_certification_information,
	extract_education_information,
	extract_experience_information,
	extract_project_information,
	detect_skills,
)
from services.resume_parser import extract_resume_text
from services.resume_nlp import extract_named_entities, extract_soft_skill_evidence
from services.semantic_engine import SemanticModelUnavailable
from services.skill_gap_analyzer import analyze_skill_gap
from utils.navigation import persist_user_result, require_authenticated_page


st.set_page_config(page_title="Resume Intelligence | AI Career Intelligence", page_icon="📄", layout="wide")
require_authenticated_page("Resume Intelligence")

MAX_UPLOAD_MB = 10
MAX_HISTORY_ITEMS = 20
HISTORY_KEY = "resume_analysis_history"
UPLOAD_VERSION_KEY = "resume_upload_version"

st.markdown(
	"""
	<style>
	[data-testid="stAppViewContainer"] { background: #f5f7fc; }
	[data-testid="stMain"] > div { padding-top: 1.3rem; }
	.ri-hero { position:relative; overflow:hidden; padding:2rem 2.2rem; border:1px solid #dfe5f4; border-radius:16px; background:linear-gradient(112deg,#111b3b 0%,#263d77 66%,#4755a3 100%); box-shadow:0 16px 36px rgba(24,38,81,.13); color:#f8faff; }
	.ri-hero:after { position:absolute; right:-70px; top:-145px; width:330px; height:330px; border:1px solid rgba(208,220,255,.16); border-radius:50%; box-shadow:0 0 0 28px rgba(208,220,255,.035),0 0 0 58px rgba(208,220,255,.025); content:""; pointer-events:none; }
	.ri-eyebrow { margin:0 0 .65rem; color:#b9c9ff; font-size:.72rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; }
	.ri-hero h1 { margin:0; color:#fff; font-size:2rem; line-height:1.2; }
	.ri-hero p { max-width:720px; margin:.65rem 0 0; color:#d5def6; font-size:.97rem; line-height:1.65; }
	.ri-section-title { margin:1.7rem 0 .25rem; color:#172343; font-size:1.28rem; font-weight:800; }
	.ri-section-copy { margin:0 0 .9rem; color:#65728c; font-size:.9rem; }
	.ri-upload-box { padding:1.35rem; border:1px dashed #9aa9cf; border-radius:13px; background:linear-gradient(135deg,#fff 0%,#f2f6ff 100%); }
	.ri-file-meta { margin:.25rem 0; color:#53617c; font-size:.88rem; }
	.ri-chip { display:inline-block; margin:.22rem .3rem .22rem 0; padding:.35rem .65rem; border:1px solid #dbe3f5; border-radius:999px; color:#334875; background:#edf2ff; font-size:.8rem; font-weight:650; }
	.ri-score-caption { color:#68748e; font-size:.84rem; line-height:1.55; }
	.ri-score-card { min-height:118px; padding:.9rem; border:1px solid #e0e6f2; border-radius:11px; background:linear-gradient(145deg,#fff,#f5f8ff); }
	.ri-score-card strong { display:block; margin-bottom:.45rem; color:#28395f; font-size:.85rem; }
	.ri-score-card span { display:block; margin-bottom:.5rem; color:#4f5f7c; font-size:1.12rem; font-weight:800; }
	.ri-result-label { margin:.35rem 0; color:#52617d; font-size:.82rem; font-weight:750; }
	.ri-empty { padding:1rem 1.1rem; border:1px solid #e0e6f2; border-radius:10px; color:#5f6b84; background:#fff; }
	.ri-note { padding:.85rem 1rem; border-left:3px solid #7888da; border-radius:7px; color:#4e5e7b; background:#eef2ff; font-size:.86rem; line-height:1.55; }
	[data-testid="stMain"] .stButton > button { border-radius:8px; font-weight:700; }
	[data-testid="stFileUploader"] section { border-radius:10px; }
	@media (max-width:640px) { .ri-hero { padding:1.35rem 1.2rem; }.ri-hero h1 { font-size:1.55rem; }.ri-hero p { font-size:.88rem; } }
	</style>
	""",
	unsafe_allow_html=True,
)


def _show_value(value: object, empty_message: str) -> None:
	if isinstance(value, str):
		if value.strip() and value.lower() not in {"not detected", "no experience detected", "no projects detected", "no certifications detected"}:
			st.write(value)
		else:
			st.caption(empty_message)
	elif isinstance(value, dict):
		if value:
			for key, item in value.items():
				st.markdown(f"**{key.replace('_', ' ').title()}**")
				if isinstance(item, (dict, list)):
					_show_value(item, "No details were detected.")
				else:
					st.write(item)
		else:
			st.caption(empty_message)
	elif isinstance(value, list) and value:
		for item in value:
			if isinstance(item, dict):
				with st.container(border=True):
					for key, item_value in item.items():
						if item_value and str(item_value).lower() != "not detected":
							st.markdown(f"**{key.replace('_', ' ').title()}:** {item_value}")
			else:
				st.write(item)
	else:
		st.caption(empty_message)


def _skill_chips(skills: object) -> None:
	if not isinstance(skills, dict):
		st.caption("No technical skills were identified by the current analyzer.")
		return

	found = False
	for category, values in skills.items():
		if isinstance(values, list) and values:
			found = True
			st.markdown(f"**{html.escape(str(category))}**")
			chips = " ".join(f'<span class="ri-chip">{html.escape(str(skill))}</span>' for skill in values)
			st.markdown(chips, unsafe_allow_html=True)
	if not found:
		st.caption("No technical skills were identified by the current analyzer.")


def _analysis_entry(
	filename: str,
	file_size: int,
	candidate_information: dict[str, str],
	profile: dict[str, object],
	score: dict[str, object],
) -> dict[str, object]:
	return {
		"id": uuid.uuid4().hex,
		"filename": filename,
		"file_size": file_size,
		"analyzed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
		"candidate_information": candidate_information,
		"profile": profile,
		"score": score,
		"role_gap": None,
		"copilot_messages": [],
	}


def _store_active_entry(entry: dict[str, object]) -> None:
	history = st.session_state.get(HISTORY_KEY, [])
	if not isinstance(history, list):
		history = []
	history = [item for item in history if isinstance(item, dict) and item.get("id") != entry["id"]]
	history.insert(0, entry)
	history = history[:MAX_HISTORY_ITEMS]
	st.session_state[HISTORY_KEY] = history
	st.session_state.active_resume_analysis_id = entry["id"]
	st.session_state.resume_intelligence = entry["profile"]
	st.session_state.resume_score_result = entry["score"]
	st.session_state.resume_candidate_information = entry["candidate_information"]
	persist_user_result(HISTORY_KEY, history)
	persist_user_result("resume_intelligence", entry["profile"])
	persist_user_result("resume_score_result", entry["score"])
	persist_user_result("resume_candidate_information", entry["candidate_information"])


def _render_analysis(entry: dict[str, object]) -> None:
	profile = entry.get("profile", {})
	score_result = entry.get("score", {})
	candidate = entry.get("candidate_information", {})
	if not isinstance(profile, dict) or not isinstance(score_result, dict):
		st.error("This saved analysis is incomplete and cannot be displayed.")
		return

	st.markdown('<div class="ri-section-title">Resume analysis</div>', unsafe_allow_html=True)
	st.markdown(f'<p class="ri-section-copy">Results for <strong>{html.escape(str(entry.get("filename", "Resume")))}</strong></p>', unsafe_allow_html=True)
	metric_columns = st.columns(3)
	with metric_columns[0]:
		st.metric("Overall resume score", f"{score_result.get('total_score', 0)}/100")
		st.progress(max(0, min(100, int(score_result.get("total_score", 0)))) / 100)
	with metric_columns[1]:
		st.metric("Skills identified", sum(len(values) for values in profile.get("detected_skills", {}).values() if isinstance(values, list)) if isinstance(profile.get("detected_skills"), dict) else 0)
		st.caption("Recognized technical skills")
	with metric_columns[2]:
		st.metric("Career readiness", "Not assessed")
		st.caption("The current analyzer scores resume completeness, not overall career readiness.")

	breakdown = score_result.get("breakdown", {})
	if isinstance(breakdown, dict):
		st.markdown("#### Rule-based resume score breakdown")
		st.caption("This transparent rubric is not a guaranteed ATS score. Category weights and total are calculated by the existing scorer.")
		breakdown_items = [
			(section, values)
			for section, values in breakdown.items()
			if isinstance(values, dict) and values.get("max")
		]
		for start in range(0, len(breakdown_items), 4):
			for column, (section, values) in zip(st.columns(4), breakdown_items[start:start + 4]):
				with column:
					with st.container(border=True):
						st.markdown(f"**{section}**")
						st.metric("Category score", f"{values['score']}/{values['max']}", label_visibility="collapsed")
						st.progress(values["score"] / values["max"])

	skills = profile.get("detected_skills", {})
	left_column, right_column = st.columns([1.2, 1], gap="large")
	with left_column:
		with st.container(border=True):
			st.markdown("#### Technical skills")
			_skill_chips(skills)
		with st.container(border=True):
			st.markdown("#### Education")
			_show_value(profile.get("education_information"), "No education details were detected.")
		with st.container(border=True):
			st.markdown("#### Projects")
			_show_value(profile.get("project_information"), "No projects were detected.")
	with right_column:
		with st.container(border=True):
			st.markdown("#### Candidate details")
			_show_value(candidate, "No contact details were detected.")
			entities = profile.get("named_entities", {})
			if isinstance(entities, dict):
				if entities.get("status") == "available":
					with st.expander("Optional NER entities"):
						_show_value(entities.get("entities"), "No supported named entities were detected.")
				elif entities.get("status") == "model_unavailable":
					st.caption(
						f"Optional spaCy NER is not active ({entities.get('model', 'model')} unavailable). "
						"Rule-based extraction remains in use."
					)
		with st.container(border=True):
			st.markdown("#### Work experience")
			_show_value(profile.get("experience_information"), "No work experience was detected.")
		with st.container(border=True):
			st.markdown("#### Soft skills")
			soft_skills = profile.get("soft_skill_evidence", [])
			if soft_skills:
				for item in soft_skills:
					if isinstance(item, dict):
						st.markdown(f"**{item.get('skill', 'Skill')}**")
						st.caption(item.get("evidence", ""))
			else:
				st.caption("No explicit soft-skill mentions with supporting resume text were found.")
		with st.container(border=True):
			st.markdown("#### Certifications")
			_show_value(profile.get("certification_information"), "No certifications were detected.")

	strength_column, improvement_column = st.columns(2, gap="large")
	with strength_column:
		with st.container(border=True):
			st.markdown("#### Strengths detected by the score rubric")
			_show_value(score_result.get("strengths"), "No scored strengths were generated.")
	with improvement_column:
		with st.container(border=True):
			st.markdown("#### Areas for improvement")
			_show_value(score_result.get("improvements"), "No score-based improvements were generated.")

	st.markdown('<div class="ri-section-title">Resume recommendations</div>', unsafe_allow_html=True)
	st.markdown('<p class="ri-section-copy">Suggestions below are derived from the existing score rubric and detected resume structure.</p>', unsafe_allow_html=True)
	recommendation_columns = st.columns(2, gap="large")
	with recommendation_columns[0]:
		with st.container(border=True):
			st.markdown("#### ATS keyword coverage")
			keyword_feedback = score_result.get("ats_keyword_feedback", {})
			if isinstance(keyword_feedback, dict):
				matched = keyword_feedback.get("matched", [])
				missing = keyword_feedback.get("recommended", [])
				st.caption(f"Matched {len(matched)} of {len(matched) + len(missing)} terms in the current ATS rubric.")
				if matched:
					st.markdown("**Found**")
					st.write(", ".join(matched))
				if missing:
					st.markdown("**Consider including where accurate**")
					st.write(", ".join(missing))
				st.caption("These are general rubric terms, not job-specific keywords. Only use terms that accurately describe your experience.")
			else:
				st.caption("ATS keyword detail is unavailable for this saved result.")
		with st.container(border=True):
			st.markdown("#### Content and formatting")
			improvements = score_result.get("improvements", [])
			if improvements:
				for suggestion in improvements:
					st.markdown(f"- {suggestion}")
			else:
				st.caption("The score rubric did not produce additional content suggestions.")
	with recommendation_columns[1]:
		with st.container(border=True):
			st.markdown("#### Project description review")
			projects = profile.get("project_information")
			if isinstance(projects, list) and projects:
				for project in projects:
					if not isinstance(project, dict):
						continue
					name = html.escape(str(project.get("name", "Project")))
					missing_fields = [field for field in ("technologies", "description") if not project.get(field) or str(project.get(field)).lower() == "not detected"]
					if missing_fields:
						st.markdown(f"**{name}:** Add {', '.join(missing_fields)} to the project entry.")
					else:
						st.markdown(f"**{name}:** Technologies and a description were detected. The current analyzer does not assess their quality.")
			else:
				st.caption("No project descriptions were available to review.")
		with st.container(border=True):
			st.markdown("#### Missing skills")
			role_gap = entry.get("role_gap")
			if isinstance(role_gap, dict):
				missing_skills = role_gap.get("missing_skills", [])
				st.caption(f"Target role: {role_gap.get('target_role', 'Not specified')}")
				st.progress(role_gap.get("match_percentage", 0) / 100, text=f"Target requirement match: {role_gap.get('match_percentage', 0)}%")
				st.write(", ".join(item.get("skill", "") for item in missing_skills if isinstance(item, dict)) or "No missing skills in the supplied requirements.")
			else:
				st.caption("No target-role requirements have been supplied for skill-gap comparison.")

	st.markdown('<div class="ri-section-title">Compare against a target role</div>', unsafe_allow_html=True)
	st.markdown('<p class="ri-section-copy">Use the existing skill-gap analyzer with requirements you provide. No role data is guessed.</p>', unsafe_allow_html=True)
	with st.container(border=True):
		role_column, requirements_column = st.columns([1, 2], gap="large")
		with role_column:
			target_role = st.text_input("Target role", key="resume_target_role", placeholder="e.g. Data Analyst")
		with requirements_column:
			required_skills_text = st.text_input("Required skills", key="resume_required_skills", placeholder="Python, SQL, Pandas")
		if st.button("Compare skills", key="resume_compare_skills", type="primary"):
			required_skills = [skill.strip() for skill in required_skills_text.split(",") if skill.strip()]
			if not target_role.strip() or not required_skills:
				st.warning("Enter a target role and at least one required skill.")
			else:
				try:
					gap = analyze_skill_gap(normalize_skills(skills), required_skills=required_skills)
					entry["role_gap"] = {**gap, "target_role": target_role.strip()}
					_store_active_entry(entry)
					st.rerun()
				except (TypeError, ValueError, AttributeError) as error:
					st.error(f"Could not compare these skills: {error}")
		role_gap = entry.get("role_gap")
		if isinstance(role_gap, dict):
			st.divider()
			st.markdown(f"**Comparison for {html.escape(str(role_gap.get('target_role', 'target role')))}**")
			match_column, gap_column = st.columns(2)
			with match_column:
				st.metric("Match percentage", f"{role_gap.get('match_percentage', 0)}%")
				st.progress(role_gap.get("match_percentage", 0) / 100)
			with gap_column:
				st.metric("Skill gap percentage", f"{role_gap.get('skill_gap_percentage', 0)}%")
				st.progress(role_gap.get("skill_gap_percentage", 0) / 100)
			matched_column, missing_column = st.columns(2)
			with matched_column:
				st.markdown('<div class="ri-result-label">Matched skills</div>', unsafe_allow_html=True)
				st.write(", ".join(role_gap.get("matched_skills", [])) or "No entered requirements matched.")
			with missing_column:
				st.markdown('<div class="ri-result-label">Missing skills</div>', unsafe_allow_html=True)
				st.write(", ".join(item.get("skill", "") for item in role_gap.get("missing_skills", []) if isinstance(item, dict)) or "No missing skills in the entered requirements.")

	st.markdown('<div class="ri-section-title">Ask Career Copilot about this resume</div>', unsafe_allow_html=True)
	st.markdown('<p class="ri-section-copy">Uses your per-user retrieved career context and configured LLM. If AI is not configured or available, no generated response is shown.</p>', unsafe_allow_html=True)
	messages = entry.get("copilot_messages", [])
	if not isinstance(messages, list):
		messages = []
	for message in messages:
		if not isinstance(message, dict) or message.get("role") not in {"user", "assistant"}:
			continue
		with st.chat_message(message["role"]):
			if message["role"] == "user":
				st.write(message.get("content", ""))
			else:
				content = message.get("content", "")
				if isinstance(content, dict):
					st.caption("Legacy saved rule-based guidance; not LLM-generated.")
					for label, value in content.items():
						with st.expander(label.replace("_", " ").title(), expanded=True):
							_show_value(value, "No matching resume detail was available.")
				else:
					st.write(content)
				if message.get("sources"):
					st.caption("Retrieved sources: " + ", ".join(message["sources"]))
				if message.get("model"):
					st.caption(f"Generated by {message['model']}")

	def ask_resume_copilot(question: str) -> None:
		if not question.strip():
			return
		career_data = {
			"resume_intelligence": profile,
			"ai_resume_score": score_result,
			"job_matching": st.session_state.get("job_match_result", {}),
			"skill_gap_analysis": st.session_state.get("skill_gap_result", {}),
			"career_roadmap": st.session_state.get("career_roadmap_result", {}),
			"interview_preparation": st.session_state.get("interview_prep_result", {}),
		}
		extracted_texts = st.session_state.get("resume_extracted_text_by_id", {})
		if isinstance(extracted_texts, dict):
			resume_text = extracted_texts.get(entry.get("id"))
			if isinstance(resume_text, str) and resume_text.strip():
				career_data["resume_text"] = resume_text
		try:
			response = answer_with_career_rag(
				question=question,
				career_data=career_data,
				user_id=int(st.session_state.user_id),
			)
		except (LLMUnavailableError, SemanticModelUnavailable, RuntimeError, ValueError) as error:
			st.warning(f"AI response was not generated: {error}")
			return
		messages.append({"role": "user", "content": question.strip()})
		messages.append({
			"role": "assistant",
			"content": response["answer"],
			"sources": response["sources"],
			"model": response["model"],
		})
		entry["copilot_messages"] = messages[-20:]
		_store_active_entry(entry)

	question_columns = st.columns(3)
	example_questions = (
		"What are my strongest skills?",
		"Which skills should I improve?",
		"Which job roles match my profile?",
		"How can I improve my resume?",
		"What are my resume's weaknesses?",
	)
	for index, example in enumerate(example_questions):
		with question_columns[index % 3]:
			if st.button(example, key=f"resume_question_{entry.get('id')}_{index}", width="stretch"):
				ask_resume_copilot(example)
				st.rerun()
	question = st.chat_input("Ask a question about this resume", key=f"resume_chat_{entry.get('id')}")
	if question:
		ask_resume_copilot(question)
		st.rerun()


st.markdown(
	'<section class="ri-hero"><div class="ri-eyebrow">Career intelligence workspace</div><h1>📄 Resume Intelligence</h1><p>Turn your PDF or DOCX into a clear, evidence-based profile. Review the skills and experience the analyzer found, understand the score rubric, and identify practical next improvements.</p></section>',
	unsafe_allow_html=True,
)

st.markdown('<div class="ri-section-title">Upload your resume</div>', unsafe_allow_html=True)
st.markdown('<p class="ri-section-copy">PDF and DOCX files up to 10 MB. Scanned PDFs use OCR when pytesseract and the Tesseract engine are configured.</p>', unsafe_allow_html=True)

st.session_state.setdefault(UPLOAD_VERSION_KEY, 0)
if st.session_state.pop("clear_resume_upload", False):
	old_upload_key = f"resume_upload_{st.session_state[UPLOAD_VERSION_KEY]}"
	st.session_state.pop(old_upload_key, None)
	st.session_state[UPLOAD_VERSION_KEY] += 1

upload_key = f"resume_upload_{st.session_state[UPLOAD_VERSION_KEY]}"
with st.container(border=True):
	st.markdown('<div class="ri-upload-box">Drag and drop your resume here, or browse to choose a file.</div>', unsafe_allow_html=True)
	uploaded_resume = st.file_uploader(
		"Choose a resume file",
		type=["pdf", "docx"],
		max_upload_size=MAX_UPLOAD_MB,
		key=upload_key,
		help=f"PDF or DOCX, up to {MAX_UPLOAD_MB} MB.",
	)

upload_error = None
if uploaded_resume is not None:
	filename = Path(uploaded_resume.name).name
	extension = Path(filename).suffix.lower()
	file_content = uploaded_resume.getvalue()
	if extension not in {".pdf", ".docx"}:
		upload_error = "Unsupported format. Choose a PDF or DOCX file."
	elif len(file_content) > MAX_UPLOAD_MB * 1024 * 1024:
		upload_error = f"The file exceeds the {MAX_UPLOAD_MB} MB upload limit."
	elif not file_content:
		upload_error = "The selected file is empty. Choose a non-empty resume."
	elif extension == ".pdf" and not file_content.lstrip().startswith(b"%PDF-"):
		upload_error = "This file does not appear to be a valid PDF. Check the file and try again."
	elif extension == ".docx":
		try:
			with ZipFile(BytesIO(file_content)) as archive:
				if "word/document.xml" not in archive.namelist():
					upload_error = "This file does not appear to be a valid DOCX document."
		except BadZipFile:
			upload_error = "This file does not appear to be a valid DOCX document."

	if upload_error:
		st.error(upload_error)
	else:
		size_mb = len(file_content) / (1024 * 1024)
		st.markdown(f'<p class="ri-file-meta"><strong>{html.escape(filename)}</strong> · {size_mb:.2f} MB · Ready to analyze</p>', unsafe_allow_html=True)
		remove_column, replace_column, analyze_column = st.columns([1, 1, 1.2])
		with remove_column:
			if st.button("Remove Resume", key="remove_resume"):
				st.session_state.clear_resume_upload = True
				st.rerun()
		with replace_column:
			if st.button("Replace Resume", key="replace_resume"):
				st.session_state.clear_resume_upload = True
				st.rerun()
		with analyze_column:
			analyze_clicked = st.button("Analyze My Resume", key="analyze_resume", type="primary", width="stretch")
else:
	analyze_clicked = False
	st.caption("No file selected yet.")

if uploaded_resume is not None and not upload_error and analyze_clicked:
	try:
		with st.status("Analyzing resume", expanded=True) as analysis_status:
			st.write("Extracting document text…")
			uploaded_resume.seek(0)
			extracted_text = extract_resume_text(uploaded_resume)
			if not extracted_text.strip():
				raise ValueError("No readable text was found. Scanned image-only resumes are not supported.")
			st.write("Identifying profile details and skills…")
			candidate_information = extract_candidate_information(extracted_text)
			education_information = extract_education_information(extracted_text)
			experience_information = extract_experience_information(extracted_text)
			project_information = extract_project_information(extracted_text)
			certification_information = extract_certification_information(extracted_text)
			detected_skills = detect_skills(extracted_text)
			soft_skill_evidence = extract_soft_skill_evidence(extracted_text)
			named_entities = extract_named_entities(extracted_text)
			st.write("Scoring resume completeness…")
			score_result = calculate_resume_score(
				resume_text=extracted_text,
				candidate_information=candidate_information,
				education_information=education_information,
				skills_by_category=detected_skills,
				experience_information=experience_information,
				project_information=project_information,
				certification_information=certification_information,
			)
			profile = {
				"detected_skills": detected_skills,
				"education_information": education_information,
				"experience_information": experience_information,
				"project_information": project_information,
				"certification_information": certification_information,
				"soft_skill_evidence": soft_skill_evidence,
				"named_entities": named_entities,
			}
			entry = _analysis_entry(filename, len(file_content), candidate_information, profile, score_result)
			st.session_state.setdefault("resume_extracted_text_by_id", {})[entry["id"]] = extracted_text
			_store_active_entry(entry)
			analysis_status.update(label="Resume analysis complete", state="complete", expanded=False)
		st.success("Resume analyzed. Results are saved to your account history.")
	except (ValueError, OSError, RuntimeError) as error:
		st.error(f"Resume analysis could not be completed: {error}")
	except Exception:
		st.error("We couldn't process this file. Verify that it is a readable PDF or DOCX and try again.")


history = st.session_state.get(HISTORY_KEY, [])
if not isinstance(history, list):
	history = []
active_id = st.session_state.get("active_resume_analysis_id")
active_entry = next((item for item in history if isinstance(item, dict) and item.get("id") == active_id), None)
if active_entry is None and history:
	active_entry = history[0]
	st.session_state.active_resume_analysis_id = active_entry.get("id")
	st.session_state.resume_intelligence = active_entry.get("profile", {})
	st.session_state.resume_score_result = active_entry.get("score", {})
	st.session_state.resume_candidate_information = active_entry.get("candidate_information", {})

if active_entry:
	_render_analysis(active_entry)
	active_text = st.session_state.get("resume_extracted_text_by_id", {}).get(active_entry.get("id"), "")
	if active_text:
		with st.expander("View extracted resume text", expanded=False):
			st.text(active_text)
elif st.session_state.get("resume_intelligence"):
	st.info("A previous resume profile is available, but no named analysis history has been saved yet. Upload and analyze a resume to create history.")
else:
	st.markdown('<div class="ri-empty">Your analysis will appear here after you upload and analyze a resume.</div>', unsafe_allow_html=True)


st.markdown('<div class="ri-section-title">Previous resume analyses</div>', unsafe_allow_html=True)
if history:
	for item in history:
		if not isinstance(item, dict):
			continue
		with st.container(border=True):
			info_column, view_column, delete_column = st.columns([3, 1, 1], vertical_alignment="center")
			with info_column:
				st.markdown(f"**{html.escape(str(item.get('filename', 'Resume')))}**")
				date_label = str(item.get("analyzed_at", "Date unavailable")).replace("T", " ")
				item_score = item.get("score", {})
				score_value = item_score.get("total_score", "—") if isinstance(item_score, dict) else "—"
				st.caption(f"Analyzed {date_label} · Score {score_value}/100")
			with view_column:
				if st.button("View analysis", key=f"view_resume_{item.get('id')}"):
					st.session_state.active_resume_analysis_id = item.get("id")
					st.session_state.resume_intelligence = item.get("profile", {})
					st.session_state.resume_score_result = item.get("score", {})
					st.session_state.resume_candidate_information = item.get("candidate_information", {})
					st.rerun()
			with delete_column:
				if st.button("Delete", key=f"delete_resume_{item.get('id')}"):
					st.session_state.confirm_delete_resume_id = item.get("id")
					st.rerun()

	delete_id = st.session_state.get("confirm_delete_resume_id")
	if delete_id:
		st.warning("Delete this saved analysis from your account history?")
		confirm_column, cancel_column = st.columns(2)
		with confirm_column:
			if st.button("Confirm delete", key="confirm_delete_resume", type="primary"):
				history = [item for item in history if not isinstance(item, dict) or item.get("id") != delete_id]
				st.session_state[HISTORY_KEY] = history
				st.session_state.pop("confirm_delete_resume_id", None)
				persist_user_result(HISTORY_KEY, history)
				if st.session_state.get("active_resume_analysis_id") == delete_id:
					if history:
						latest = history[0]
						st.session_state.active_resume_analysis_id = latest.get("id")
						st.session_state.resume_intelligence = latest.get("profile", {})
						st.session_state.resume_score_result = latest.get("score", {})
						st.session_state.resume_candidate_information = latest.get("candidate_information", {})
						persist_user_result("resume_intelligence", latest.get("profile", {}))
						persist_user_result("resume_score_result", latest.get("score", {}))
						persist_user_result("resume_candidate_information", latest.get("candidate_information", {}))
					else:
						st.session_state.pop("active_resume_analysis_id", None)
						st.session_state.resume_intelligence = {}
						st.session_state.resume_score_result = {}
						st.session_state.resume_candidate_information = {}
						persist_user_result("resume_intelligence", {})
						persist_user_result("resume_score_result", {})
						persist_user_result("resume_candidate_information", {})
				st.success("Saved analysis deleted.")
				st.rerun()
		with cancel_column:
			if st.button("Keep analysis", key="cancel_delete_resume"):
				st.session_state.pop("confirm_delete_resume_id", None)
				st.rerun()
else:
	st.caption("Your analyzed resumes will appear here. History is private to your signed-in account.")
