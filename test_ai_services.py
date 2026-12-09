import json
from types import SimpleNamespace

import numpy as np
import pytest

from google import genai
from google.genai import errors as gemini_errors

from services import ai_career_assist, career_rag, job_catalog, job_intelligence
from services import llm_provider, readiness_baseline, semantic_engine
from services.llm_provider import LLMUnavailableError, invoke_llm, validate_llm_configuration
from services.resume_nlp import extract_soft_skill_evidence
from services.recommendation_engine import build_hybrid_skill_recommendations
from services.skill_semantics import find_semantically_related_skills


class FakeEncoder:
    def encode(self, texts, **kwargs):
        vectors = {
            "resume": [1.0, 0.0],
            "job": [0.8, 0.6],
            "similar": [0.9, 0.1],
            "unrelated": [0.0, 1.0],
            "python": [1.0, 0.0],
            "python developer": [0.9, 0.1],
            "cooking": [0.0, 1.0],
        }
        matrix = np.asarray([vectors[text.lower()] for text in texts], dtype=np.float32)
        return matrix / np.linalg.norm(matrix, axis=1, keepdims=True)


def install_fake_encoder(monkeypatch):
    monkeypatch.setattr(semantic_engine, "_load_encoder", lambda _: FakeEncoder())


def configure_fake_gemini(monkeypatch, response_text="Gemini generated response", error=None):
    calls = []

    class FakeModels:
        def generate_content(self, *, model, contents, config):
            calls.append({
                "model": model,
                "contents": contents,
                "config": config,
            })
            if error is not None:
                raise error
            return SimpleNamespace(text=response_text)

    class FakeClient:
        def __init__(self, *, api_key):
            assert api_key == "test-key"
            self.models = FakeModels()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(llm_provider, "_load_environment", lambda: None)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
    return calls


def test_semantic_similarity_and_job_ranking_use_cosine(monkeypatch):
    install_fake_encoder(monkeypatch)

    assert semantic_engine.cosine_similarity("resume", "job") == pytest.approx(0.8)
    ranked = semantic_engine.rank_texts(
        "resume",
        [
            {"title": "Unrelated", "text": "unrelated"},
            {"title": "Related", "text": "similar"},
        ],
    )

    assert [item["title"] for item in ranked] == ["Related", "Unrelated"]
    assert ranked[0]["similarity_score"] == 99.4


def test_related_skill_is_suggested_but_not_counted_as_exact(monkeypatch):
    install_fake_encoder(monkeypatch)
    result = find_semantically_related_skills(
        {"Programming": ["Python"]},
        ["Python Developer"],
        threshold=0.8,
    )

    assert result["related"] == [{
        "target_skill": "python developer",
        "candidate_skill": "python",
        "cosine_similarity": 0.9939,
    }]
    assert "do not count as exact matches" in result["note"]


def test_hybrid_recommendations_explain_priority_and_transferable_skills(monkeypatch):
    install_fake_encoder(monkeypatch)
    recommendations = build_hybrid_skill_recommendations(
        [{"skill": "Python Developer", "priority": "High"}],
        {"Programming": ["Python"]},
    )

    assert recommendations[0]["skill"] == "Python Developer"
    assert recommendations[0]["recommendation_score"] > 90
    assert any("semantically related" in item for item in recommendations[0]["reasons"])


def test_job_compatibility_exposes_separate_rule_and_semantic_components(monkeypatch):
    monkeypatch.setattr(
        job_intelligence,
        "semantic_job_match",
        lambda resume, description: {"similarity_score": 80.0, "cosine_similarity": 0.8},
    )
    result = job_intelligence.evaluate_job_description(
        resume_text="resume",
        candidate_skills={"Programming": ["Python"]},
        candidate_education={},
        candidate_experience=[],
        candidate_projects=[],
        candidate_information={},
        candidate_certifications=[],
        job_title="Python developer",
        job_description="job",
        required_skills=["Python"],
        preferred_skills=[],
    )

    assert result["semantic_relevance"]["similarity_score"] == 80.0
    assert result["job_specific_keyword_coverage"] == 100
    assert result["rule_based_fit_score"] >= 40
    components = result["ats_score_components"]
    assert result["ats_compatibility_score"] == round(
        sum(item["weight"] * item["score"] for item in components.values())
        / sum(item["weight"] for item in components.values())
    )
    assert "not an employer ATS result" in result["ats_score_disclaimer"]


def test_job_match_does_not_award_skill_points_when_no_job_skills_were_supplied():
    from services.job_matcher import calculate_job_match_score

    result = calculate_job_match_score(
        candidate_skills={"Programming": ["Python"]},
        candidate_education={},
        candidate_experience=[],
        job_title="Unspecified target",
    )

    assert result["breakdown"]["Required skills"]["score"] == 0
    assert result["breakdown"]["Preferred skills"]["score"] == 0


def test_readiness_baseline_is_untrained_and_uses_only_available_scores():
    empty = readiness_baseline.calculate_readiness_baseline({})
    result = readiness_baseline.calculate_readiness_baseline({
        "resume_score": 80,
        "job_match_score": 60,
        "skill_gap_score": None,
        "interview_score": 100,
    })

    assert empty["score"] is None
    assert empty["trained_model"] is False
    assert result["score"] == 80
    assert result["category"] == "Strong"
    assert len(result["factors"]) == 3


def test_soft_skill_evidence_requires_text_evidence():
    result = extract_soft_skill_evidence(
        "Led a team project. Demonstrated collaboration with analysts."
    )

    assert result == [{
        "skill": "Collaboration",
        "evidence": "Demonstrated collaboration with analysts.",
    }]


def test_job_catalog_requires_real_titles_and_descriptions(tmp_path):
    catalog = tmp_path / "jobs.json"
    catalog.write_text(json.dumps([{"title": "Analyst", "description": "Build reports"}]))

    assert job_catalog.load_configured_jobs(str(catalog))[0]["title"] == "Analyst"
    catalog.write_text(json.dumps([{"title": "Analyst"}]))

    with pytest.raises(ValueError, match="missing a description"):
        job_catalog.load_configured_jobs(str(catalog))


def test_llm_requires_explicit_provider_configuration(monkeypatch):
    monkeypatch.setattr(llm_provider, "_load_environment", lambda: None)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)

    with pytest.raises(LLMUnavailableError, match="No LLM is configured"):
        validate_llm_configuration()


def test_gemini_requires_key_and_model(monkeypatch):
    monkeypatch.setattr(llm_provider, "_load_environment", lambda: None)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(LLMUnavailableError, match="GEMINI_API_KEY is required"):
        validate_llm_configuration()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    with pytest.raises(LLMUnavailableError, match="GEMINI_MODEL is required"):
        validate_llm_configuration()


def test_gemini_provider_uses_mocked_official_sdk(monkeypatch):
    calls = configure_fake_gemini(monkeypatch, "A real mocked Gemini response")

    answer, model_name = invoke_llm("Use supplied facts.", "Suggest next steps.")

    assert answer == "A real mocked Gemini response"
    assert model_name == "gemini-test-model"
    assert calls[0]["model"] == "gemini-test-model"
    assert calls[0]["contents"] == "Suggest next steps."
    assert calls[0]["config"].system_instruction == "Use supplied facts."
    assert calls[0]["config"].temperature == 0.2


def test_gemini_rate_limit_is_reported_without_provider_error_details(monkeypatch):
    configure_fake_gemini(
        monkeypatch,
        error=gemini_errors.APIError(429, {"message": "sensitive provider detail"}),
    )

    with pytest.raises(LLMUnavailableError, match="rate limit or quota") as error:
        invoke_llm("System", "Question")

    assert "sensitive provider detail" not in str(error.value)


def test_gemini_model_unavailable_is_reported(monkeypatch):
    configure_fake_gemini(
        monkeypatch,
        error=gemini_errors.APIError(404, {"message": "model not found"}),
    )

    with pytest.raises(LLMUnavailableError, match="GEMINI_MODEL"):
        invoke_llm("System", "Question")


def test_gemini_generates_contextual_roadmap_and_interview_responses(monkeypatch):
    calls = configure_fake_gemini(monkeypatch)

    roadmap, roadmap_model = ai_career_assist.refine_roadmap_with_llm({
        "target_role": "Data Scientist",
        "current_strengths": ["Python"],
        "skills_to_learn": ["Statistics"],
        "project_recommendations": ["Build an analysis project"],
    })
    questions, questions_model = ai_career_assist.generate_interview_questions_with_llm(
        target_role="Data Scientist",
        candidate_skills=["Python"],
        missing_skills=["Statistics"],
        difficulty="Beginner",
    )
    feedback, feedback_model = ai_career_assist.evaluate_interview_answer_with_llm(
        question="Explain a train-test split.",
        answer="I separate data before evaluating.",
        target_role="Data Scientist",
    )

    assert roadmap == questions == feedback == "Gemini generated response"
    assert roadmap_model == questions_model == feedback_model == "gemini-test-model"
    assert "Data Scientist" in calls[0]["contents"]
    assert "Statistics" in calls[0]["contents"]
    assert "Data Scientist" in calls[1]["contents"]
    assert "Beginner" in calls[1]["contents"]
    assert "train-test split" in calls[2]["contents"]
    assert "Correctness" in calls[2]["contents"]


def test_rag_collections_keep_user_contexts_separate(monkeypatch, tmp_path):
    calls = configure_fake_gemini(monkeypatch, "Gemini RAG answer")
    knowledge_dir = tmp_path / "knowledge"
    knowledge_dir.mkdir()
    (knowledge_dir / "career-guide.md").write_text(
        "Career guide: verify a role's published requirements.",
        encoding="utf-8",
    )
    monkeypatch.setenv("CHROMA_PERSIST_DIRECTORY", str(tmp_path / "chroma"))
    monkeypatch.setenv("CAREER_KNOWLEDGE_DIR", str(knowledge_dir))
    monkeypatch.setattr(
        career_rag,
        "encode_texts",
        lambda texts: np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1)),
    )

    first = career_rag.answer_with_career_rag(
        "What is in my profile?",
        {"resume_intelligence": {"private_marker": "USER_ONE_ONLY"}},
        101,
    )
    career_rag.answer_with_career_rag(
        "What is in my profile?",
        {"resume_intelligence": {"private_marker": "USER_TWO_ONLY"}},
        202,
    )

    assert first["answer"] == "Gemini RAG answer"
    assert first["model"] == "gemini-test-model"
    assert "USER_ONE_ONLY" in calls[0]["contents"]
    assert "USER_TWO_ONLY" not in calls[0]["contents"]
    assert "USER_TWO_ONLY" in calls[1]["contents"]
    assert "USER_ONE_ONLY" not in calls[1]["contents"]
    assert "Knowledge: career-guide.md" in first["sources"]
    assert "Knowledge: career-guide.md" in calls[0]["contents"]
