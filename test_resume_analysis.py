from io import BytesIO

import pymupdf
from docx import Document

from services.ats_scorer import get_ats_keyword_feedback
from services.resume_analyzer import detect_skills
from services.resume_parser import extract_resume_text


class NamedResume(BytesIO):
    def __init__(self, filename: str, content: bytes) -> None:
        super().__init__(content)
        self.name = filename


def test_docx_resume_extraction_and_skill_detection() -> None:
    document = Document()
    document.add_paragraph("Experience building Python and SQL applications.")
    output = BytesIO()
    document.save(output)

    text = extract_resume_text(NamedResume("resume.docx", output.getvalue()))
    skills = detect_skills(text)

    assert "Python" in skills["Programming"]
    assert "SQL" in skills["Data"]


def test_pdf_resume_extraction() -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Software Engineer with Python and REST API experience")
    content = document.tobytes()
    document.close()

    text = extract_resume_text(NamedResume("resume.pdf", content))

    assert "Software Engineer" in text
    assert "Python" in text


def test_ats_keyword_feedback_uses_existing_rubric_terms() -> None:
    feedback = get_ats_keyword_feedback(
        "Experience with projects, developed and implemented software."
    )

    assert feedback["matched"] == ["experience", "projects", "developed", "implemented"]
    assert "education" in feedback["recommended"]
    assert "skills" in feedback["recommended"]