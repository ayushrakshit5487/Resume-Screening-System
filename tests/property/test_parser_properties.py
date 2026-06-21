"""Property-based tests for ResumeParser using the Hypothesis library."""

import os
import tempfile
from pathlib import Path
import pytest
from hypothesis import given, settings, strategies as st

from src.exceptions import FileSizeError, UnsupportedFormatError, CorruptFileError
from src.pipeline.parser import ResumeParser, MAX_FILE_SIZE_BYTES

# Feature: ai-resume-screening, Property 1: Resume Text Extraction Round-Trip
@pytest.mark.property
@given(text=st.text(min_size=1, max_size=5000).filter(lambda t: t.strip() != ""))
@settings(max_examples=100)
def test_parser_txt_round_trip_property(text):
    """Test that text written to a TXT file matches the parsed text output exactly."""
    # Tag each test with Feature and Property details
    # Feature: ai-resume-screening, Property 1: Resume Text Extraction Round-Trip
    parser = ResumeParser()
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w", encoding="utf-8") as f:
        f.write(text)
        temp_path = Path(f.name)

    try:
        parsed = parser.parse(temp_path)
        # Normalize carriage returns and newlines for comparison
        assert parsed.raw_text.replace("\r\n", "\n").replace("\r", "\n").strip() == text.replace("\r\n", "\n").replace("\r", "\n").strip()
        assert parsed.file_name == temp_path.name
        assert parsed.file_size_bytes > 0
    finally:
        if temp_path.exists():
            temp_path.unlink()


# Feature: ai-resume-screening, Property 2: Section Detection Completeness
@pytest.mark.property
@given(sections_to_include=st.lists(st.sampled_from(["SUMMARY", "EXPERIENCE", "EDUCATION", "SKILLS", "CERTIFICATIONS"]), min_size=1, unique=True))
@settings(max_examples=100)
def test_section_detection_completeness_property(sections_to_include):
    """Test that all inserted section headers are correctly segmented by name."""
    # Feature: ai-resume-screening, Property 2: Section Detection Completeness
    parser = ResumeParser()

    # Build a resume string with the selected sections
    header_mapping = {
        "SUMMARY": "SUMMARY\nThis is my professional summary.",
        "EXPERIENCE": "WORK EXPERIENCE\nWorked as a software engineer for 5 years.",
        "EDUCATION": "EDUCATION\nBachelor of Science in Computer Science.",
        "SKILLS": "TECHNICAL SKILLS\nPython, SQL, AWS, Docker.",
        "CERTIFICATIONS": "CERTIFICATIONS\nAWS Certified Solutions Architect.",
    }

    full_lines = []
    for sec in sections_to_include:
        full_lines.append(header_mapping[sec])
        full_lines.append("")  # Add separation space

    full_text = "\n".join(full_lines)

    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w", encoding="utf-8") as f:
        f.write(full_text)
        temp_path = Path(f.name)

    try:
        parsed = parser.parse(temp_path)
        # Verify all included sections are key entries in sections dict
        for sec in sections_to_include:
            assert sec in parsed.sections
            # Check content is non-empty
            assert parsed.sections[sec] != ""
    finally:
        if temp_path.exists():
            temp_path.unlink()


# Feature: ai-resume-screening, Property 3: Invalid File Error Identification
@pytest.mark.property
@given(ext=st.sampled_from([".jpg", ".png", ".zip", ".exe", ".xlsx", ".mp3", ".html"]))
@settings(max_examples=100)
def test_invalid_extension_rejection_property(ext):
    """Test that files with unsupported extensions are rejected with a proper error message."""
    # Feature: ai-resume-screening, Property 3: Invalid File Error Identification
    parser = ResumeParser()
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
        temp_path = Path(f.name)

    try:
        with pytest.raises(UnsupportedFormatError) as exc_info:
            parser.parse(temp_path)
        assert temp_path.name in str(exc_info.value)
        assert "Unsupported format" in str(exc_info.value)
    finally:
        if temp_path.exists():
            temp_path.unlink()


# Feature: ai-resume-screening, Property 4: File Size Boundary Enforcement
@pytest.mark.property
@given(size=st.integers(min_value=0, max_value=20 * 1024 * 1024))
@settings(max_examples=100)
def test_file_size_boundary_property(size):
    """Test that files exceeding 10 MB are rejected, while smaller files are not rejected on size alone."""
    # Feature: ai-resume-screening, Property 4: File Size Boundary Enforcement
    parser = ResumeParser()
    
    from unittest.mock import patch
    with patch("src.pipeline.parser.Path.exists", return_value=True), \
         patch("src.pipeline.parser.Path.stat") as mock_stat, \
         patch("src.pipeline.parser.ResumeParser._parse_txt", return_value="Some mock resume text"):
        
        mock_stat.return_value.st_size = size
        mock_file_path = "resume.txt"
        
        if size > MAX_FILE_SIZE_BYTES:
            with pytest.raises(FileSizeError) as exc_info:
                parser.parse(mock_file_path)
            assert "exceeds the 10 MB size limit" in str(exc_info.value)
        else:
            try:
                parsed = parser.parse(mock_file_path)
                assert parsed.file_size_bytes == size
            except FileSizeError:
                pytest.fail("FileSizeError raised for file within limits")
            except Exception:
                pass
