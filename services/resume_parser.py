from io import BytesIO
from pathlib import Path
from typing import BinaryIO
import os

import pymupdf
from docx import Document


class OCRUnavailableError(RuntimeError):
    """Raised when an image-based PDF needs OCR that is not configured."""


def _clean_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _ocr_pdf(document: pymupdf.Document) -> str:
    try:
        import pytesseract
        from PIL import Image
    except ImportError as error:
        raise OCRUnavailableError(
            "This PDF appears to be scanned. Install pytesseract and the Tesseract OCR "
            "engine, then try again."
        ) from error

    max_pages = max(1, int(os.getenv("OCR_MAX_PAGES", "10")))
    extracted_pages = []
    for page in document[:max_pages]:
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
        image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
        try:
            extracted_pages.append(pytesseract.image_to_string(image))
        except (OSError, RuntimeError) as error:
            raise OCRUnavailableError(
                "Tesseract OCR could not process this PDF. Check that the Tesseract "
                "engine is installed and available on PATH."
            ) from error
    return _clean_text("\n".join(extracted_pages))


def extract_text_from_pdf(file_content: bytes) -> str:
    if not file_content:
        return ""

    try:
        document = pymupdf.open(stream=file_content, filetype="pdf")
        with document:
            text = "\n".join(page.get_text("text") for page in document)
            cleaned_text = _clean_text(text)
            if len(cleaned_text) >= 40:
                return cleaned_text
            return _ocr_pdf(document)
    except OCRUnavailableError:
        raise
    except Exception:
        return ""


def extract_text_from_docx(file_content: bytes) -> str:
    if not file_content:
        return ""

    try:
        document = Document(BytesIO(file_content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        table_cells = [
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        ]
        return _clean_text("\n".join(paragraphs + table_cells))
    except Exception:
        return ""


def extract_resume_text(uploaded_file: BinaryIO) -> str:
    file_name = Path(getattr(uploaded_file, "name", "")).name
    file_extension = Path(file_name).suffix.lower()

    try:
        file_content = uploaded_file.read()
    except Exception:
        return ""

    if file_extension == ".pdf":
        return extract_text_from_pdf(file_content)
    if file_extension == ".docx":
        return extract_text_from_docx(file_content)
    return ""


def extract_text_from_document(filename: str, file_content: bytes) -> str:
    """Extract text from a supplied PDF, DOCX, or plain-text job document."""
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        return extract_text_from_pdf(file_content)
    if extension == ".docx":
        return extract_text_from_docx(file_content)
    if extension in {".txt", ".md"}:
        return _clean_text(file_content.decode("utf-8", errors="replace"))
    raise ValueError("Supported document formats are PDF, DOCX, TXT, and Markdown.")
