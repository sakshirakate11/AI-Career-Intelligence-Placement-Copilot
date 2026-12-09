"""Deterministic interview preparation generation from candidate and job data."""

import re
from collections.abc import Mapping, Sequence

from services.job_matcher import normalize_skills


EASY = "Easy"
MEDIUM = "Medium"
HARD = "Hard"
DIFFICULTIES = (EASY, MEDIUM, HARD)
DIFFICULTY_LABELS = {
    EASY: "🟢 Easy",
    MEDIUM: "🟡 Medium",
    HARD: "🔴 Hard",
}

_ROLE_RULES = (
    (
        ("data analyst", "data scientist", "analytics"),
        ("SQL", "data cleaning", "statistics", "data visualization", "experimentation"),
    ),
    (
        ("machine learning", "ml engineer", "ai engineer", "data scientist"),
        ("model evaluation", "feature engineering", "machine learning", "data pipelines", "deployment"),
    ),
    (
        ("frontend", "full stack", "web developer"),
        ("browser fundamentals", "responsive interfaces", "API integration", "testing", "accessibility"),
    ),
    (
        ("backend", "software engineer", "software development engineer"),
        ("API design", "data modeling", "error handling", "testing", "scalability"),
    ),
    (
        ("devops", "site reliability", "platform engineer"),
        ("CI/CD", "containers", "observability", "infrastructure", "reliability"),
    ),
)

_GENERAL_TECHNICAL_TOPICS = (
    "problem solving",
    "testing",
    "debugging",
    "security basics",
)


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _is_resume_value(value: object) -> bool:
    return bool(_text(value)) and _text(value).lower() not in {
        "not detected",
        "no experience detected",
        "no projects detected",
        "no certifications detected",
    }


def _entries(value: object) -> list[Mapping[str, object]]:
    if isinstance(value, Mapping):
        return [value]
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return [entry for entry in value if isinstance(entry, Mapping)]
    return []


def _role_topics(target_role: object) -> list[str]:
    role = _text(target_role).lower()
    for role_terms, topics in _ROLE_RULES:
        if any(term in role for term in role_terms):
            return list(topics)
    return list(_GENERAL_TECHNICAL_TOPICS)


def _missing_skill_names(missing_skills: object) -> list[str]:
    if isinstance(missing_skills, Mapping):
        values: list[object] = []
        for group in missing_skills.values():
            values.extend(group if isinstance(group, Sequence) and not isinstance(group, (str, bytes)) else [group])
        missing_skills = values

    names: list[object] = []
    if isinstance(missing_skills, Sequence) and not isinstance(missing_skills, (str, bytes)):
        for item in missing_skills:
            names.append(item.get("skill") if isinstance(item, Mapping) else item)
    else:
        names.append(missing_skills)
    return normalize_skills(names)


def classify_difficulty(
    question: str = "",
    topic: str = "",
    target_role: object = "",
    missing: bool = False,
) -> str:
    """Classify complexity using transparent question and topic rules."""
    combined_text = f"{question} {topic}".lower()
    role = _text(target_role).lower()
    advanced_role = any(term in role for term in ("senior", "lead", "architect", "research"))
    complex_terms = (
        "tradeoff", "revisit", "measure", "scalability", "architecture",
        "deploy", "optimize", "debug", "design", "impact",
    )
    basic_terms = ("communication", "motivation", "what is", "basics", "fundamentals")
    if missing or advanced_role or any(term in combined_text for term in complex_terms):
        return HARD
    if any(term in combined_text for term in basic_terms):
        return EASY
    if question or topic or role:
        return MEDIUM
    return EASY


def _question(question: str, difficulty: str, source: str, topic: str) -> dict[str, str]:
    return {
        "question": question,
        "difficulty": difficulty,
        "source": source,
        "topic": topic,
    }


def generate_technical_topics(
    target_role: object,
    candidate_skills: object = None,
    missing_skills: object = None,
) -> list[dict[str, object]]:
    """Build technical topics from role rules, observed skills, and skill gaps."""
    topics = _role_topics(target_role)
    candidate_skill_names = normalize_skills(candidate_skills)
    missing_names = _missing_skill_names(missing_skills)
    for skill in candidate_skill_names + missing_names:
        if skill not in topics:
            topics.append(skill)

    return [
        {
            "topic": topic,
            "difficulty": classify_difficulty(
                topic=topic,
                target_role=target_role,
                missing=topic in missing_names,
            ),
            "source": "target_role" if topic in _role_topics(target_role) else "candidate_data",
        }
        for topic in topics
    ]


def generate_hr_topics(
    target_role: object,
    has_experience: bool = False,
    has_projects: bool = False,
) -> list[dict[str, object]]:
    """Build behavioral topics without assuming experience that was not supplied."""
    topics = [
        "motivation for the target role",
        "communication and collaboration",
        "handling feedback and learning gaps",
    ]
    if has_experience:
        topics.append("impact and decisions in prior experience")
    if has_projects:
        topics.append("ownership and tradeoffs in completed projects")
    return [
        {
            "topic": topic,
            "difficulty": classify_difficulty(topic=topic, target_role=target_role),
            "source": "candidate_data" if (has_experience or has_projects) else "target_role",
        }
        for topic in topics
    ]


def generate_skill_questions(
    target_role: object,
    candidate_skills: object = None,
    missing_skills: object = None,
) -> list[dict[str, str]]:
    """Create questions only for skills present in the candidate data."""
    missing_names = set(_missing_skill_names(missing_skills))
    questions = []
    for skill in normalize_skills(candidate_skills):
        questions.append(
            _question(
                f"How have you used {skill} in a project or work task, and what tradeoff did you make?",
                classify_difficulty(
                    question=f"How have you used {skill} in a project or work task, and what tradeoff did you make?",
                    topic=skill,
                    target_role=target_role,
                    missing=skill in missing_names,
                ),
                "candidate_skills",
                skill,
            )
        )
    return questions


def generate_technical_questions(
    target_role: object,
    candidate_skills: object = None,
) -> list[dict[str, str]]:
    """Create technical questions from skills actually detected in the resume."""
    return [
        _question(
            f"For a {target_role or 'target'} role, explain how you would use {skill} and validate that your solution works.",
            classify_difficulty(
                question=f"For a {target_role or 'target'} role, explain how you would use {skill} and validate that your solution works.",
                topic=skill,
                target_role=target_role,
            ),
            "candidate_skills",
            skill,
        )
        for skill in normalize_skills(candidate_skills)
    ]


def generate_project_questions(
    target_role: object,
    project_information: object = None,
) -> list[dict[str, str]]:
    """Create project questions only from supplied project records."""
    questions = []
    for project in _entries(project_information):
        name = _text(project.get("name"))
        if not name or name.lower() in {"not detected", "no projects detected"}:
            continue
        questions.extend(
            (
                _question(
                    f"What problem did {name} solve, based on the project description in your resume, and how did you measure the result?",
                    classify_difficulty(
                        question=f"What problem did {name} solve, based on the project description in your resume, and how did you measure the result?",
                        topic=name,
                        target_role=target_role,
                    ),
                    "project_information",
                    name,
                ),
                _question(
                    f"Which technology or technical decision listed for {name} was most important, and what would you revisit?",
                    classify_difficulty(
                        question=f"Which technology or technical decision listed for {name} was most important, and what would you revisit?",
                        topic=name,
                        target_role=target_role,
                    ),
                    "project_information",
                    name,
                ),
            )
        )
    return questions


def generate_resume_questions(
    target_role: object,
    education_information: object = None,
    experience_information: object = None,
    certification_information: object = None,
) -> list[dict[str, str]]:
    """Create questions only from supplied education, experience, and certification data."""
    questions: list[dict[str, str]] = []
    if isinstance(education_information, Mapping):
        degree = _text(education_information.get("degree"))
        field = _text(education_information.get("field_or_specialization"))
        if _is_resume_value(degree):
            questions.append(
                _question(
                    f"How has your {degree} prepared you for a {target_role or 'this role'} position?",
                    classify_difficulty(
                        question=f"How has your {degree} prepared you for a {target_role or 'this role'} position?",
                        topic=degree,
                        target_role=target_role,
                    ),
                    "education_information",
                    degree,
                )
            )
        if _is_resume_value(field):
            questions.append(
                _question(
                    f"Which part of your {field} background is most relevant to this target role?",
                    classify_difficulty(
                        question=f"Which part of your {field} background is most relevant to this target role?",
                        topic=field,
                        target_role=target_role,
                    ),
                    "education_information",
                    field,
                )
            )

    for experience in _entries(experience_information):
        role = _text(experience.get("role"))
        if not _is_resume_value(role):
            continue
        company = _text(experience.get("company"))
        label = f"{role} at {company}" if _is_resume_value(company) else role
        questions.append(
            _question(
                f"What was your contribution as {label}, and what result are you most prepared to discuss?",
                classify_difficulty(
                    question=f"What was your contribution as {label}, and what result are you most prepared to discuss?",
                    topic=label,
                    target_role=target_role,
                ),
                "experience_information",
                label,
            )
        )

    for certification in _entries(certification_information):
        name = _text(certification.get("name"))
        if not _is_resume_value(name):
            continue
        questions.append(
            _question(
                f"What practical knowledge from your {name} certification would you apply in this target role?",
                classify_difficulty(
                    question=f"What practical knowledge from your {name} certification would you apply in this target role?",
                    topic=name,
                    target_role=target_role,
                ),
                "certification_information",
                name,
            )
        )
    return questions


def generate_interview_preparation(
    target_role: object = "",
    candidate_skills: object = None,
    missing_skills: object = None,
    experience_information: object = None,
    project_information: object = None,
    education_information: object = None,
    certification_information: object = None,
) -> dict[str, object]:
    """Generate structured, rule-based interview preparation data."""
    experiences = _entries(experience_information)
    projects = _entries(project_information)
    technical_topics = generate_technical_topics(target_role, candidate_skills, missing_skills)
    return {
        "target_role": _text(target_role) or "Unspecified role",
        "technical_interview_topics": technical_topics,
        "technical_questions": generate_technical_questions(target_role, candidate_skills),
        "hr_interview_topics": generate_hr_topics(target_role, bool(experiences), bool(projects)),
        "skill_based_questions": generate_skill_questions(target_role, candidate_skills, missing_skills),
        "project_based_questions": generate_project_questions(target_role, project_information),
        "resume_based_questions": generate_resume_questions(
            target_role,
            education_information,
            experience_information,
            certification_information,
        ),
        "difficulty_level": max(
            (item["difficulty"] for item in technical_topics),
            key=DIFFICULTIES.index,
            default=EASY,
        ),
    }


def _answer_words(answer: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#]+", answer.lower()))


def _question_keywords(question: str, topic: str = "") -> set[str]:
    stop_words = {
        "a", "an", "and", "are", "did", "for", "from", "how", "in", "is",
        "it", "of", "on", "or", "the", "this", "to", "what", "which", "would",
        "you", "your",
    }
    return {
        word
        for word in re.findall(r"[a-z0-9+#]+", f"{question} {topic}".lower())
        if len(word) > 2 and word not in stop_words
    }


def analyze_answer(
    question: str,
    answer: str,
    topic: str = "",
    relevant_keywords: object = None,
) -> dict[str, object]:
    """Score an answer with transparent length, relevance, explanation, and detail rules."""
    answer_text = _text(answer)
    words = answer_text.split()
    word_count = len(words)
    answer_word_set = _answer_words(answer_text)
    if isinstance(relevant_keywords, Sequence) and not isinstance(relevant_keywords, (str, bytes)):
        keywords = {word.lower() for word in relevant_keywords if isinstance(word, str) and word.strip()}
    else:
        keywords = _question_keywords(question, topic)

    matched_keywords = sorted(keyword for keyword in keywords if keyword in answer_word_set)
    if word_count == 0:
        length_points = 0
    elif word_count < 10:
        length_points = 8
    elif word_count < 40:
        length_points = 18
    elif word_count < 100:
        length_points = 25
    else:
        length_points = 30
    relevance_points = min(30, len(matched_keywords) * 10)
    explanation_markers = ("because", "so that", "therefore", "by", "which")
    has_explanation = any(marker in answer_text.lower() for marker in explanation_markers)
    explanation_points = 20 if has_explanation else 0
    detail_markers = ("for example", "for instance", "specifically", "project", "result", "metric")
    has_details = any(marker in answer_text.lower() for marker in detail_markers) or bool(re.search(r"\d", answer_text))
    detail_points = 20 if has_details else 0
    score = min(100, length_points + relevance_points + explanation_points + detail_points)

    strengths: list[str] = []
    improvements: list[str] = []
    if length_points >= 18:
        strengths.append("The answer provides enough detail to evaluate the response.")
    else:
        improvements.append("Add more context and specific detail to make the answer complete.")
    if matched_keywords:
        strengths.append(f"It addresses relevant terms: {', '.join(matched_keywords)}.")
    else:
        improvements.append("Connect the response more directly to the question's topic.")
    if has_explanation:
        strengths.append("It includes reasoning or an explanation.")
    else:
        improvements.append("Explain why you chose the approach, decision, or result.")
    if has_details:
        strengths.append("It includes an example, result, metric, or other concrete detail.")
    else:
        improvements.append("Add a concrete example, result, metric, or specific situation.")

    return {
        "score": score,
        "word_count": word_count,
        "matched_keywords": matched_keywords,
        "has_explanation": has_explanation,
        "has_details": has_details,
        "strengths": strengths,
        "improvements": improvements,
    }


def build_mock_interview_questions(preparation: Mapping[str, object]) -> list[dict[str, str]]:
    """Assemble a mixed mock interview from already generated question data."""
    question_groups = [
        ("technical", preparation.get("technical_questions", [])),
        ("hr", preparation.get("hr_interview_topics", [])),
        ("project", preparation.get("project_based_questions", [])),
        ("skill", preparation.get("skill_based_questions", [])),
    ]
    normalized_groups: list[tuple[str, list[dict[str, str]]]] = []
    for category, values in question_groups:
        normalized: list[dict[str, str]] = []
        if isinstance(values, Sequence) and not isinstance(values, (str, bytes)):
            for value in values:
                if not isinstance(value, Mapping):
                    continue
                if category == "hr":
                    topic = _text(value.get("topic"))
                    question = f"Tell me about your approach to {topic}."
                    source = "hr_interview_topics"
                else:
                    question = _text(value.get("question"))
                    topic = _text(value.get("topic"))
                    source = _text(value.get("source")) or f"{category}_questions"
                if question:
                    normalized.append(
                        {
                            "question": question,
                            "topic": topic or category,
                            "difficulty": _text(value.get("difficulty")) or MEDIUM,
                            "source": source,
                            "category": category,
                        }
                    )
        normalized_groups.append((category, normalized))

    mixed_questions: list[dict[str, str]] = []
    position = 0
    while True:
        added_question = False
        for _, group in normalized_groups:
            if position < len(group):
                mixed_questions.append(group[position])
                added_question = True
        if not added_question:
            return mixed_questions
        position += 1


def calculate_interview_readiness(
    questions: object,
    submitted_results: object,
) -> dict[str, object]:
    """Calculate a normalized readiness score from submitted mock answers."""
    question_list = [
        question
        for question in questions
        if isinstance(question, Mapping)
    ] if isinstance(questions, Sequence) and not isinstance(questions, (str, bytes)) else []
    results = submitted_results if isinstance(submitted_results, Mapping) else {}
    valid_results = {
        int(index): result
        for index, result in results.items()
        if str(index).isdigit()
        and 0 <= int(index) < len(question_list)
        and isinstance(result, Mapping)
    }
    total_questions = len(question_list)
    attempted = len(valid_results)
    attempt_score = round(attempted / total_questions * 100) if total_questions else 0
    answer_scores = [
        result.get("score", 0)
        for result in valid_results.values()
        if isinstance(result.get("score", 0), (int, float))
    ]
    answer_quality = round(sum(answer_scores) / len(answer_scores)) if answer_scores else 0

    category_labels = (
        ("Technical performance", "technical", 15),
        ("HR performance", "hr", 10),
        ("Project / skill performance", "project_skill", 15),
    )
    category_scores: dict[str, tuple[int, int]] = {}
    for _, category, _ in category_labels:
        category_results = []
        for index, result in valid_results.items():
            question_category = _text(question_list[index].get("category"))
            if category == "project_skill":
                matches_category = question_category in {"project", "skill"}
            else:
                matches_category = question_category == category
            if matches_category and isinstance(result.get("score", 0), (int, float)):
                category_results.append(result["score"])
        available_count = sum(
            1
            for question in question_list
            if _text(question.get("category")) in (
                {"project", "skill"} if category == "project_skill" else {category}
            )
        )
        category_scores[category] = (
            round(sum(category_results) / len(category_results)) if category_results else 0,
            available_count,
        )

    components = [
        {
            "component": "Questions attempted",
            "score": attempt_score,
            "weight": 20,
            "detail": f"{attempted} of {total_questions} question(s) submitted.",
            "assessed": total_questions > 0,
        },
        {
            "component": "Answer quality",
            "score": answer_quality,
            "weight": 40,
            "detail": "Average rule-based answer quality across submitted answers.",
            "assessed": bool(answer_scores),
        },
    ]
    for label, category, weight in category_labels:
        score, available_count = category_scores[category]
        components.append(
            {
                "component": label,
                "score": score,
                "weight": weight,
                "detail": (
                    f"Average of {category} answer(s)."
                    if available_count
                    else "No questions in this category were available."
                ),
                "assessed": available_count > 0 and any(
                    _text(question_list[index].get("category")) in (
                        {"project", "skill"} if category == "project_skill" else {category}
                    )
                    for index in valid_results
                ),
            }
        )

    active_weight = sum(component["weight"] for component in components if component["assessed"])
    readiness_score = round(
        sum(component["score"] * component["weight"] for component in components if component["assessed"])
        / active_weight
    ) if active_weight else 0

    strengths = []
    improvements = []
    if attempt_score >= 80:
        strengths.append("You attempted most of the available mock-interview questions.")
    else:
        improvements.append("Attempt more questions to build broader interview readiness evidence.")
    if answer_quality >= 70:
        strengths.append("Your submitted answers show solid rule-based quality signals.")
    elif answer_scores:
        improvements.append("Add clearer explanations, relevant keywords, and concrete examples to answers.")
    else:
        improvements.append("Submit answers to establish answer-quality evidence.")
    for label, category, _ in category_labels:
        score, available_count = category_scores[category]
        if not available_count:
            continue
        if score >= 70:
            strengths.append(f"{label} is currently strong based on submitted answers.")
        elif not any(
            _text(question_list[index].get("category")) in ({"project", "skill"} if category == "project_skill" else {category})
            for index in valid_results
        ):
            improvements.append(f"Submit answers in {label.lower()} to assess this area.")
        else:
            improvements.append(f"Strengthen {label.lower()} with more specific and structured answers.")

    return {
        "score": max(0, min(100, readiness_score)),
        "attempted": attempted,
        "total_questions": total_questions,
        "components": components,
        "strengths": strengths,
        "improvements": improvements,
    }


def generate_interview_improvement_plan(
    questions: object,
    submitted_results: object,
) -> list[dict[str, str]]:
    """Identify practice priorities from actual submitted mock-interview answers."""
    question_list = [
        question
        for question in questions
        if isinstance(question, Mapping)
    ] if isinstance(questions, Sequence) and not isinstance(questions, (str, bytes)) else []
    results = submitted_results if isinstance(submitted_results, Mapping) else {}
    valid_results = {
        int(index): result
        for index, result in results.items()
        if str(index).isdigit()
        and 0 <= int(index) < len(question_list)
        and isinstance(result, Mapping)
    }

    def category_results(categories: set[str]) -> list[Mapping[str, object]]:
        return [
            result
            for index, result in valid_results.items()
            if _text(question_list[index].get("category")) in categories
        ]

    def average_score(category_values: list[Mapping[str, object]]) -> int | None:
        scores = [
            result["score"]
            for result in category_values
            if isinstance(result.get("score"), (int, float))
        ]
        return round(sum(scores) / len(scores)) if scores else None

    def priority(score: int | None, available: bool) -> str:
        if not available or score is None:
            return "Medium"
        if score < 50:
            return "High"
        if score < 75:
            return "Medium"
        return "Low"

    technical = category_results({"technical"})
    hr = category_results({"hr"})
    projects = category_results({"project"})
    all_results = list(valid_results.values())
    explanations = [result for result in all_results if result.get("has_explanation") is True]
    details = [result for result in all_results if result.get("has_details") is True]

    plan = []
    technical_score = average_score(technical)
    plan.append(
        {
            "area": "Technical knowledge",
            "priority": priority(technical_score, bool(technical) or any(_text(question.get("category")) == "technical" for question in question_list)),
            "reason": (
                f"Technical answers average {technical_score}/100."
                if technical_score is not None
                else "No technical answers have been submitted yet."
            ),
            "suggested_practice_activity": "Practice explaining the technical approach, validation steps, and tradeoffs for each technical question.",
        }
    )

    communication_score = round(len(explanations) / len(all_results) * 100) if all_results else None
    plan.append(
        {
            "area": "Communication",
            "priority": priority(communication_score, bool(all_results)),
            "reason": (
                f"{len(explanations)} of {len(all_results)} submitted answers contain an explanation marker."
                if all_results
                else "No submitted answers are available to assess explanation clarity."
            ),
            "suggested_practice_activity": "Answer aloud using a clear situation, approach, and result structure, and explain why you made each key decision.",
        }
    )

    completeness_score = round(len(details) / len(all_results) * 100) if all_results else None
    plan.append(
        {
            "area": "Answer completeness",
            "priority": priority(completeness_score, bool(all_results)),
            "reason": (
                f"{len(details)} of {len(all_results)} submitted answers include an example, result, metric, or other concrete detail."
                if all_results
                else "No submitted answers are available to assess completeness."
            ),
            "suggested_practice_activity": "Add one concrete example and one measurable or observable result to each practice answer.",
        }
    )

    project_score = average_score(projects)
    project_available = bool(projects) or any(_text(question.get("category")) == "project" for question in question_list)
    plan.append(
        {
            "area": "Project explanation",
            "priority": priority(project_score, project_available),
            "reason": (
                f"Project answers average {project_score}/100."
                if project_score is not None
                else "Project questions are available, but no project answers have been submitted."
                if project_available
                else "No project questions were available in this interview session."
            ),
            "suggested_practice_activity": "Practice explaining the problem, your contribution, technical decisions, and outcome for each supplied project.",
        }
    )

    hr_score = average_score(hr)
    hr_available = bool(hr) or any(_text(question.get("category")) == "hr" for question in question_list)
    plan.append(
        {
            "area": "HR preparation",
            "priority": priority(hr_score, hr_available),
            "reason": (
                f"HR answers average {hr_score}/100."
                if hr_score is not None
                else "HR questions are available, but no HR answers have been submitted."
                if hr_available
                else "No HR questions were available in this interview session."
            ),
            "suggested_practice_activity": "Practice concise responses about motivation, collaboration, feedback, and learning gaps using evidence from your resume.",
        }
    )
    return plan