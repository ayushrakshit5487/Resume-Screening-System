"""Resume parser module for extracting raw text and structure.

Accepts PDF, DOCX, and TXT files, extracts content, and segments
into canonical sections (Summary, Experience, Education, Skills, Certifications).
"""

import os
import re
from pathlib import Path
from typing import Dict, Union

import fitz  # PyMuPDF
import docx

from src.exceptions import FileSizeError, UnsupportedFormatError, CorruptFileError
from src.models import ParsedResume

# Maximum allowed file size in bytes (10 MB)
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

# Canonical sections and their regex patterns (case-insensitive, matched against stripped lines)
SECTION_PATTERNS = {
    "SUMMARY": re.compile(
        r"^(summary|professional\s+summary|profile|objective|career\s+objective|about\s+me)$",
        re.IGNORECASE,
    ),
    "EXPERIENCE": re.compile(
        r"^(experience|work\s+experience|professional\s+experience|employment\s+history|employment|work\s+history)$",
        re.IGNORECASE,
    ),
    "EDUCATION": re.compile(
        r"^(education|academic\s+background|academic\s+history|credentials|academic\s+credentials)$",
        re.IGNORECASE,
    ),
    "SKILLS": re.compile(
        r"^(skills|technical\s+skills|core\s+competencies|technologies|expertise|skills\s+&\s+technologies)$",
        re.IGNORECASE,
    ),
    "CERTIFICATIONS": re.compile(
        r"^(certifications|certificates|projects|personal\s+projects|key\s+projects|professional\s+certifications)$",
        re.IGNORECASE,
    ),
}


class ResumeParser:
    """Service to parse raw resume files into structured text content."""

    def parse(self, file_path: Union[str, Path]) -> ParsedResume:
        """Parse a resume file and extract raw text and sections.

        Args:
            file_path: Absolute or relative path to the resume file.

        Returns:
            ParsedResume: Dataclass containing filename, raw text, and section map.

        Raises:
            FileSizeError: If the file size exceeds 10 MB.
            UnsupportedFormatError: If the file extension is not pdf, docx, or txt.
            CorruptFileError: If the file is password-protected or unreadable.
        """
        path = Path(file_path)
        file_name = path.name

        # 1. Enforce file size limit
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = path.stat().st_size
        if file_size > MAX_FILE_SIZE_BYTES:
            raise FileSizeError(
                f"File '{file_name}' exceeds the 10 MB size limit (Size: {file_size} bytes)."
            )

        # 2. Check format and dispatch parser
        ext = path.suffix.lower()
        if ext == ".pdf":
            raw_text = self._parse_pdf(path)
        elif ext == ".docx":
            raw_text = self._parse_docx(path)
        elif ext == ".txt":
            raw_text = self._parse_txt(path)
        else:
            raise UnsupportedFormatError(
                f"Unsupported format '{ext}' for file '{file_name}'. Supported formats are PDF, DOCX, and TXT."
            )

        # 3. Detect sections
        sections = self._detect_sections(raw_text)

        return ParsedResume(
            file_name=file_name,
            raw_text=raw_text,
            sections=sections,
            file_size_bytes=file_size,
        )

    def _parse_pdf(self, path: Path) -> str:
        """Extract text from a PDF file using PyMuPDF."""
        try:
            doc = fitz.open(path)
            # Check if PDF is encrypted / password-protected
            if doc.is_encrypted:
                raise CorruptFileError(f"PDF file '{path.name}' is password-protected.")

            text_parts = []
            for page in doc:
                text_parts.append(page.get_text())

            full_text = "\n".join(text_parts)
            if not full_text.strip():
                raise CorruptFileError(f"PDF file '{path.name}' contains no readable text.")

            return full_text
        except Exception as e:
            if isinstance(e, CorruptFileError):
                raise
            raise CorruptFileError(f"Failed to read PDF file '{path.name}': {str(e)}") from e

    def _parse_docx(self, path: Path) -> str:
        """Extract text from a Word document using python-docx."""
        try:
            doc = docx.Document(path)
            paragraphs = [p.text for p in doc.paragraphs]
            # Include table contents if any
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        paragraphs.append(cell.text)

            full_text = "\n".join(paragraphs)
            if not full_text.strip():
                raise CorruptFileError(f"DOCX file '{path.name}' contains no readable text.")

            return full_text
        except Exception as e:
            raise CorruptFileError(f"Failed to read DOCX file '{path.name}': {str(e)}") from e

    def _parse_txt(self, path: Path) -> str:
        """Extract text from a plain text file."""
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Fallback to latin-1 encoding if UTF-8 fails
            try:
                return path.read_text(encoding="latin-1")
            except Exception as e:
                raise CorruptFileError(f"Failed to read TXT file '{path.name}': {str(e)}") from e
        except Exception as e:
            raise CorruptFileError(f"Failed to read TXT file '{path.name}': {str(e)}") from e

    def _detect_sections(self, text: str) -> Dict[str, str]:
        """Parse raw text to isolate sections based on canonical section headers."""
        lines = text.splitlines()
        sections: Dict[str, list] = {
            "SUMMARY": [],
            "EXPERIENCE": [],
            "EDUCATION": [],
            "SKILLS": [],
            "CERTIFICATIONS": [],
        }

        # Any text before the first section header goes to a default header block
        # which we can add to SUMMARY by default.
        current_section = "SUMMARY"

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            # Check if this line matches any canonical section header
            matched_header = None
            for sec_name, pattern in SECTION_PATTERNS.items():
                if pattern.match(stripped):
                    matched_header = sec_name
                    break

            if matched_header:
                current_section = matched_header
            else:
                sections[current_section].append(line)

        # Post-process list of lines to strings
        return {k: "\n".join(v).strip() for k, v in sections.items() if v}
