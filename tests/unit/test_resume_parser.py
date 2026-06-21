"""Unit tests for the ResumeParser class."""

import os
from pathlib import Path
import pytest
import fitz  # PyMuPDF
import docx

from src.exceptions import FileSizeError, UnsupportedFormatError, CorruptFileError
from src.pipeline.parser import ResumeParser


@pytest.fixture
def temp_txt_file(tmp_path):
    """Fixture to create a temporary TXT resume."""
    text_content = (
        "SUMMARY\n"
        "Experienced software developer.\n"
        "EXPERIENCE\n"
        "Senior Developer at Tech Corp (2020-Present)\n"
        "EDUCATION\n"
        "BS in Computer Science (2016-2020)\n"
        "SKILLS\n"
        "Python, Docker, SQL\n"
        "CERTIFICATIONS\n"
        "AWS Solutions Architect"
    )
    file_path = tmp_path / "resume.txt"
    file_path.write_text(text_content, encoding="utf-8")
    return file_path


@pytest.fixture
def temp_pdf_file(tmp_path):
    """Fixture to create a temporary valid PDF resume using PyMuPDF."""
    file_path = tmp_path / "resume.pdf"
    doc = fitz.open()
    page = doc.new_page()
    
    text_content = (
        "SUMMARY\n"
        "Experienced software developer.\n"
        "EXPERIENCE\n"
        "Senior Developer at Tech Corp (2020-Present)\n"
        "EDUCATION\n"
        "BS in Computer Science (2016-2020)\n"
        "SKILLS\n"
        "Python, Docker, SQL\n"
        "CERTIFICATIONS\n"
        "AWS Solutions Architect"
    )
    # Insert text on page
    page.insert_text((50, 50), text_content)
    doc.save(file_path)
    doc.close()
    return file_path


@pytest.fixture
def temp_docx_file(tmp_path):
    """Fixture to create a temporary valid DOCX resume using python-docx."""
    file_path = tmp_path / "resume.docx"
    doc = docx.Document()
    doc.add_paragraph("SUMMARY")
    doc.add_paragraph("Experienced software developer.")
    doc.add_paragraph("EXPERIENCE")
    doc.add_paragraph("Senior Developer at Tech Corp (2020-Present)")
    doc.add_paragraph("EDUCATION")
    doc.add_paragraph("BS in Computer Science (2016-2020)")
    doc.add_paragraph("SKILLS")
    doc.add_paragraph("Python, Docker, SQL")
    doc.add_paragraph("CERTIFICATIONS")
    doc.add_paragraph("AWS Solutions Architect")
    doc.save(file_path)
    return file_path


def test_parse_txt_happy_path(temp_txt_file):
    """Test that a standard TXT resume parses correctly."""
    parser = ResumeParser()
    parsed = parser.parse(temp_txt_file)

    assert parsed.file_name == "resume.txt"
    assert "Experienced software developer." in parsed.raw_text
    assert parsed.sections["SUMMARY"] == "Experienced software developer."
    assert parsed.sections["EXPERIENCE"] == "Senior Developer at Tech Corp (2020-Present)"
    assert parsed.sections["EDUCATION"] == "BS in Computer Science (2016-2020)"
    assert parsed.sections["SKILLS"] == "Python, Docker, SQL"
    assert parsed.sections["CERTIFICATIONS"] == "AWS Solutions Architect"


def test_parse_pdf_happy_path(temp_pdf_file):
    """Test that a standard PDF resume parses correctly using PyMuPDF."""
    parser = ResumeParser()
    parsed = parser.parse(temp_pdf_file)

    assert parsed.file_name == "resume.pdf"
    assert "Experienced software developer." in parsed.raw_text
    assert parsed.sections["SUMMARY"] == "Experienced software developer."
    assert parsed.sections["EXPERIENCE"] == "Senior Developer at Tech Corp (2020-Present)"
    assert parsed.sections["EDUCATION"] == "BS in Computer Science (2016-2020)"
    assert parsed.sections["SKILLS"] == "Python, Docker, SQL"
    assert parsed.sections["CERTIFICATIONS"] == "AWS Solutions Architect"


def test_parse_docx_happy_path(temp_docx_file):
    """Test that a standard DOCX resume parses correctly using python-docx."""
    parser = ResumeParser()
    parsed = parser.parse(temp_docx_file)

    assert parsed.file_name == "resume.docx"
    assert "Experienced software developer." in parsed.raw_text
    assert parsed.sections["SUMMARY"] == "Experienced software developer."
    assert parsed.sections["EXPERIENCE"] == "Senior Developer at Tech Corp (2020-Present)"
    assert parsed.sections["EDUCATION"] == "BS in Computer Science (2016-2020)"
    assert parsed.sections["SKILLS"] == "Python, Docker, SQL"
    assert parsed.sections["CERTIFICATIONS"] == "AWS Solutions Architect"


def test_corrupt_pdf_raises_error(tmp_path):
    """Test that a corrupt/invalid PDF file raises a CorruptFileError."""
    file_path = tmp_path / "corrupt.pdf"
    file_path.write_text("NOT A REAL PDF CONTENT", encoding="utf-8")

    parser = ResumeParser()
    with pytest.raises(CorruptFileError) as exc_info:
        parser.parse(file_path)
    assert "Failed to read PDF file" in str(exc_info.value)


def test_corrupt_docx_raises_error(tmp_path):
    """Test that a corrupt DOCX file raises a CorruptFileError."""
    file_path = tmp_path / "corrupt.docx"
    file_path.write_text("NOT A REAL DOCX CONTENT", encoding="utf-8")

    parser = ResumeParser()
    with pytest.raises(CorruptFileError) as exc_info:
        parser.parse(file_path)
    assert "Failed to read DOCX file" in str(exc_info.value)


def test_unsupported_format_raises_error(tmp_path):
    """Test that an unsupported file format raises an UnsupportedFormatError."""
    file_path = tmp_path / "resume.png"
    file_path.write_text("fake image content", encoding="utf-8")

    parser = ResumeParser()
    with pytest.raises(UnsupportedFormatError) as exc_info:
        parser.parse(file_path)
    assert "Unsupported format" in str(exc_info.value)
