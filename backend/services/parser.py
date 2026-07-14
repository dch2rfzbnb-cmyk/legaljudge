import io
import logging

import pdfplumber
import fitz  # pymupdf
import docx

logger = logging.getLogger(__name__)


def parse_pdf(data: bytes, filename: str = "") -> str:
    """Extract text from PDF. pdfplumber primary, pymupdf fallback."""
    text = _parse_with_pdfplumber(data)
    if not text or len(text.strip()) < 100:
        logger.warning("pdfplumber returned empty/short text for %s, trying pymupdf", filename)
        text = _parse_with_pymupdf(data)
    if not text or len(text.strip()) < 50:
        raise ValueError(f"Could not extract text from PDF: {filename}")
    return text.strip()


def _parse_with_pdfplumber(data: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages)
    except Exception as e:
        logger.warning("pdfplumber failed: %s", e)
        return ""


def _parse_with_pymupdf(data: bytes) -> str:
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        pages = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(pages)
    except Exception as e:
        logger.warning("pymupdf failed: %s", e)
        return ""


def parse_docx(data: bytes, filename: str = "") -> str:
    """Extract text from DOCX file."""
    try:
        doc = docx.Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        if len(text.strip()) < 50:
            raise ValueError(f"Could not extract text from DOCX: {filename}")
        return text.strip()
    except Exception as e:
        logger.warning("docx parsing failed for %s: %s", filename, e)
        raise ValueError(f"Could not extract text from DOCX: {filename}") from e


def parse_text(content: str) -> str:
    """Validate and clean plain text input."""
    text = content.strip()
    if len(text) < 50:
        raise ValueError("Document text is too short")
    return text
