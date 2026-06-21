"""Property-based tests for Pipeline orchestrator using the Hypothesis library."""

import pytest
from hypothesis import given, settings, strategies as st

from src.models import ParsedResume, FeatureSet, PipelineResult
from src.exceptions import ResumeScreeningError
from src.pipeline.parser import ResumeParser
from src.pipeline.cleaner import TextCleaner
from src.pipeline.extractor import FeatureExtractor
from src.pipeline.pipeline import Pipeline


class ProgrammableParser(ResumeParser):
    def __init__(self, should_fail=False, fail_reason=""):
        self.should_fail = should_fail
        self.fail_reason = fail_reason

    def parse(self, file_path):
        if self.should_fail:
            raise ValueError(self.fail_reason)
        return ParsedResume(
            file_name="resume.txt",
            raw_text="parsed text",
            sections={},
            file_size_bytes=100
        )


class ProgrammableCleaner(TextCleaner):
    def __init__(self, should_fail=False, fail_reason=""):
        self.should_fail = should_fail
        self.fail_reason = fail_reason

    def clean(self, text):
        if self.should_fail:
            raise ValueError(self.fail_reason)
        return "cleaned text"


class ProgrammableExtractor(FeatureExtractor):
    def __init__(self, should_fail=False, fail_reason=""):
        self.should_fail = should_fail
        self.fail_reason = fail_reason

    def extract(self, clean_text, resume_id, raw_experience_text=None):
        if self.should_fail:
            raise ValueError(self.fail_reason)
        return FeatureSet(
            resume_id=resume_id,
            embedding=[0.0] * 384,
            entities={},
            skills=[],
            years_experience=0
        )


# Feature: ai-resume-screening, Property 22: Pipeline Stage Error Attribution
@pytest.mark.property
@given(
    failed_stage=st.sampled_from(["parser", "cleaner", "extractor"]),
    reason=st.text(min_size=1, max_size=50).filter(lambda t: t.strip() != "")
)
@settings(max_examples=100)
def test_pipeline_error_attribution_property(failed_stage, reason):
    """Test that when a single pipeline stage fails, the returned PipelineError identifies it correctly."""
    # Feature: ai-resume-screening, Property 22: Pipeline Stage Error Attribution
    parser = ProgrammableParser(should_fail=(failed_stage == "parser"), fail_reason=reason)
    cleaner = ProgrammableCleaner(should_fail=(failed_stage == "cleaner"), fail_reason=reason)
    extractor = ProgrammableExtractor(should_fail=(failed_stage == "extractor"), fail_reason=reason)

    pipeline = Pipeline(parser, cleaner, extractor)
    result = pipeline.run("resume.txt")

    assert result.error is not None
    assert result.error.stage == failed_stage
    assert reason in result.error.reason
    assert result.feature_set is None


# Feature: ai-resume-screening, Property 23: Batch Report Count Accuracy
@pytest.mark.property
@given(
    stages_to_fail=st.lists(st.sampled_from(["success", "parser_fail", "cleaner_fail"]), min_size=1, max_size=20)
)
@settings(max_examples=100)
def test_batch_report_count_accuracy_property(stages_to_fail):
    """Test that in batch runs, successful + failed runs always equals total_submitted."""
    # Feature: ai-resume-screening, Property 23: Batch Report Count Accuracy
    
    # We will simulate a batch processing of multiple files.
    # We subclass the Pipeline to map each file index to its failure mode
    class ProgrammablePipeline(Pipeline):
        def __init__(self, failure_modes):
            self.failure_modes = failure_modes
            
        def run(self, file_path):
            idx = int(str(file_path).split("_")[-1])
            mode = self.failure_modes[idx]
            
            if mode == "success":
                return PipelineResult(
                    resume_id=f"res_{idx}",
                    feature_set=FeatureSet(resume_id=f"res_{idx}", embedding=[], entities={}, skills=[], years_experience=0)
                )
            elif mode == "parser_fail":
                from src.models import PipelineError
                return PipelineResult(
                    resume_id=f"res_{idx}",
                    error=PipelineError(stage="parser", reason="Parser failed", file_name=f"file_{idx}")
                )
            else:
                from src.models import PipelineError
                return PipelineResult(
                    resume_id=f"res_{idx}",
                    error=PipelineError(stage="cleaner", reason="Cleaner failed", file_name=f"file_{idx}")
                )

    pipeline = ProgrammablePipeline(stages_to_fail)
    
    # Generate dummy file paths matching indexes
    file_paths = [f"file_{i}" for i in range(len(stages_to_fail))]
    
    report = pipeline.run_batch(file_paths, max_workers=2)
    
    assert report.total_submitted == len(stages_to_fail)
    assert report.successful + report.failed == report.total_submitted
    assert len(report.failures) == report.failed
