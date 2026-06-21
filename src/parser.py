"""Resume text extraction from PDF, DOCX, and TXT files.

Uses pdfplumber (primary) with PyPDF2 fallback for PDFs,
and python-docx for Word documents.
"""

import io
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file) -> str:
    """Extract text from a PDF file object using pdfplumber with PyPDF2 fallback.

    Args:
        file: File-like object or path string.

    Returns:
        Extracted text as a single string.
    """
    text = ""

    # Primary: pdfplumber (better layout preservation)
    try:
        import pdfplumber
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        if text.strip():
            return text.strip()
    except Exception as e:
        logger.warning(f"pdfplumber failed: {e}. Trying PyPDF2...")

    # Fallback: PyPDF2
    try:
        import PyPDF2
        # Reset file pointer if possible
        if hasattr(file, "seek"):
            file.seek(0)
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        logger.error(f"PyPDF2 also failed: {e}")

    return text.strip()


def extract_text_from_docx(file) -> str:
    """Extract text from a DOCX file object.

    Args:
        file: File-like object or path string.

    Returns:
        Extracted text as a single string.
    """
    try:
        from docx import Document
        doc = Document(file)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # Also extract table content
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())
        return "\n".join(paragraphs)
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""


def extract_text_from_txt(file) -> str:
    """Extract text from a plain text file.

    Args:
        file: File-like object.

    Returns:
        Extracted text as a string.
    """
    try:
        if hasattr(file, "read"):
            content = file.read()
            if isinstance(content, bytes):
                return content.decode("utf-8", errors="ignore")
            return content
        return Path(file).read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        logger.error(f"TXT extraction failed: {e}")
        return ""


def extract_text(file, filename: str) -> str:
    """Dispatch text extraction based on file extension.

    Args:
        file: Uploaded file object (Streamlit UploadedFile or path).
        filename: Original filename with extension.

    Returns:
        Extracted plain text.
    """
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file)
    elif ext == ".docx":
        return extract_text_from_docx(file)
    elif ext == ".txt":
        return extract_text_from_txt(file)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use PDF, DOCX, or TXT.")
