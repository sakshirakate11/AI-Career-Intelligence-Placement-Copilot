"""Evidence-first resume signals with optional spaCy named-entity extraction."""

from collections.abc import Mapping
import os
import re
from functools import lru_cache


SOFT_SKILL_TERMS = (
    "communication",
    "collaboration",
    "leadership",
    "mentoring",
    "problem solving",
    "critical thinking",
    "time management",
    "adaptability",
    "teamwork",
    "presentation",
)


@lru_cache(maxsize=2)
def _load_ner_model(model_name: str):
    import spacy

    return spacy.load(model_name)


def extract_soft_skill_evidence(resume_text: str) -> list[dict[str, str]]:
    """Return only explicit soft-skill mentions with their containing sentence."""
    evidence: list[dict[str, str]] = []
    sentences = re.split(r"(?<=[.!?])\s+|\n+", resume_text)
    for term in SOFT_SKILL_TERMS:
        pattern = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)
        for sentence in sentences:
            cleaned_sentence = sentence.strip()
            if cleaned_sentence and pattern.search(cleaned_sentence):
                evidence.append({"skill": term.title(), "evidence": cleaned_sentence})
                break
    return evidence


def extract_named_entities(resume_text: str) -> dict[str, object]:
    """Use a configured trained spaCy model when installed; never infer missing facts."""
    model_name = os.getenv("SPACY_MODEL", "en_core_web_sm").strip()
    if not model_name:
        return {"status": "not_configured", "model": None, "entities": []}
    try:
        nlp = _load_ner_model(model_name)
    except (ImportError, OSError) as error:
        return {
            "status": "model_unavailable",
            "model": model_name,
            "message": str(error),
            "entities": [],
        }

    document = nlp(resume_text)
    entities = [
        {"text": entity.text, "label": entity.label_}
        for entity in document.ents
        if entity.label_ in {"PERSON", "ORG", "GPE", "DATE", "DEGREE"}
    ]
    return {"status": "available", "model": model_name, "entities": entities}


def build_semantic_resume_text(
    resume_text: str,
    profile: Mapping[str, object],
) -> str:
    """Build matching text from extracted resume facts without adding new claims."""
    fragments = [resume_text.strip()] if resume_text.strip() else []
    for field in ("detected_skills", "education_information", "experience_information", "project_information"):
        value = profile.get(field)
        if value:
            fragments.append(f"{field.replace('_', ' ')}: {value}")
    return "\n".join(fragments)
