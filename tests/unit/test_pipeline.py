"""Unit tests for the Pipeline orchestrator class."""

import pytest

from src.models import ParsedResume, FeatureSet, PipelineResult
from src.pipeline.parser import ResumeParser
from src.pipeline.cleaner import TextCleaner
from src.pipeline.extractor import FeatureExtractor
from src.pipeline.pipeline import Pipeline


class MockResumeParser(ResumeParser):
    def parse(self, file_path):
        return ParsedResume(
            file_name="resume.txt",
            raw_text="Alice CV Experience: 2018-2022",
            sections={"EXPERIENCE": "2018-2022"},
            file_size_bytes=100
        )


class MockTextCleaner(TextCleaner):
    def __init__(self):
        pass
    def clean(self, text):
        return "alice cv experience 2018-2022"


class MockFeatureExtractor(FeatureExtractor):
    def __init__(self):
        pass
    def extract(self, clean_text, resume_id, raw_experience_text=None):
        return FeatureSet(
            resume_id=resume_id,
            embedding=[0.5] * 384,
            entities={"PERSON": ["Alice"]},
            skills=[],
            years_experience=4
        )


def test_pipeline_happy_path():
    """Test that a happy path run successfully chains parser, cleaner, and extractor."""
    parser = MockResumeParser()
    cleaner = MockTextCleaner()
    extractor = MockFeatureExtractor()

    pipeline = Pipeline(parser, cleaner, extractor)
    result = pipeline.run("resume.txt")

    assert result.error is None
    assert result.resume_id != ""
    
    feature_set = result.feature_set
    assert feature_set is not None
    assert feature_set.resume_id == result.resume_id
    assert feature_set.embedding == [0.5] * 384
    assert feature_set.entities == {"PERSON": ["Alice"]}
    assert feature_set.years_experience == 4


def test_pipeline_parser_failure():
    """Test that if the parser stage fails, pipeline execution halts and reports the failure."""
    class FailingParser(ResumeParser):
        def parse(self, file_path):
            raise IOError("Parser error description")

    parser = FailingParser()
    cleaner = MockTextCleaner()
    extractor = MockFeatureExtractor()

    pipeline = Pipeline(parser, cleaner, extractor)
    result = pipeline.run("resume.txt")

    assert result.feature_set is None
    assert result.error is not None
    assert result.error.stage == "parser"
    assert "Parser error description" in result.error.reason
