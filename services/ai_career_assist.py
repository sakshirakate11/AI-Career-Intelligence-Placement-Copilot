"""Optional LLM assistance for roadmap refinements and text interview practice."""

import json
from collections.abc import Mapping

from services.llm_provider import invoke_llm


def refine_roadmap_with_llm(roadmap: Mapping[str, object]) -> tuple[str, str]:
    role = roadmap.get("target_role", "unspecified role")
    skills = roadmap.get("skills_to_learn", [])
    strengths = roadmap.get("current_strengths", [])
    projects = roadmap.get("project_recommendations", [])
    user_prompt = (
        f"Target role: {role}\n"
        f"Current strengths from the profile: {json.dumps(strengths, ensure_ascii=True)}\n"
        f"Missing skills from the supplied requirements: {json.dumps(skills, ensure_ascii=True)}\n"
        f"Existing project recommendations: {json.dumps(projects, ensure_ascii=True)}\n\n"
        "Suggest beginner, intermediate, and advanced milestones grounded in these facts. "
        "Give project and portfolio ideas only for the listed skill gaps. If a phase lacks "
        "enough evidence, state that. Do not invent job requirements or course links."
    )
    return invoke_llm(
        "You are a career planning assistant. Treat supplied profile and requirement data as "
        "the only facts. Distinguish your suggestions from verified job requirements.",
        user_prompt,
    )


def evaluate_interview_answer_with_llm(
    *,
    question: str,
    answer: str,
    target_role: str,
) -> tuple[str, str]:
    if not question.strip() or not answer.strip():
        raise ValueError("Both the interview question and answer are required.")
    user_prompt = (
        f"Target role: {target_role}\n"
        f"Interview question: {question}\n"
        f"Candidate's written answer: {answer}\n\n"
        "Evaluate this written answer only. Do not infer spoken delivery, confidence, tone, "
        "or non-verbal communication. Use these headings: Correctness (1-5, with evidence), "
        "Relevance (1-5, with evidence), Clarity (1-5, with evidence), Strengths, "
        "Improvements, Suggested improved answer, and One follow-up question. If the "
        "question lacks a definitive technical answer, state your uncertainty."
    )
    return invoke_llm(
        "You are an interview practice evaluator. Use a consistent rubric and never claim "
        "to assess speech or communication that was not provided as text.",
        user_prompt,
    )


def generate_interview_questions_with_llm(
    *,
    target_role: str,
    candidate_skills: object,
    missing_skills: object,
    difficulty: str,
) -> tuple[str, str]:
    user_prompt = (
        f"Target role: {target_role}\n"
        f"Candidate skills from resume analysis: {json.dumps(candidate_skills, ensure_ascii=True)}\n"
        f"Missing skills from user-provided job requirements: {json.dumps(missing_skills, ensure_ascii=True)}\n"
        f"Requested difficulty: {difficulty}\n\n"
        "Generate role-specific technical and HR interview questions. Label each question "
        "with its mode and difficulty. Base technical questions only on the supplied role "
        "and skill evidence; do not imply that missing skills are already possessed."
    )
    return invoke_llm(
        "You create interview practice content. Questions are practice suggestions, not "
        "predictions of an employer's interview.",
        user_prompt,
    )
