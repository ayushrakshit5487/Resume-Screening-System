"""Property-based tests for Evaluator using the Hypothesis library."""

import pytest
from hypothesis import given, settings, strategies as st

from src.models import TrainingExample, TrainingDataset
from src.training.evaluator import Evaluator
from src.training.backends.nlp_model import NLPModel


class MockNLPModel(NLPModel):
    """Fast Mock NLPModel that returns deterministic embeddings based on text length."""

    def encode(self, texts):
        # We return a deterministic vector so evaluation remains stable
        return [[(len(text) % 10) / 10.0] * 384 for text in texts]

    def train(self, dataset, config):
        pass

    def save(self, output_dir):
        pass

    def load(self, model_dir):
        pass


training_example_strategy = st.builds(
    TrainingExample,
    resume_text=st.text(min_size=1, max_size=200).filter(lambda t: t.strip() != ""),
    job_role_id=st.text(min_size=1, max_size=10).filter(lambda t: t.strip() != ""),
    relevance_label=st.floats(min_value=0.0, max_value=1.0)
)


# Feature: ai-resume-screening, Property 17: Evaluation Report Completeness and Validity
@pytest.mark.property
@given(examples=st.lists(training_example_strategy, min_size=5, max_size=20))
@settings(max_examples=100)
def test_evaluation_report_completeness_property(examples):
    """Test that evaluator output fields are correctly formed and within proper numerical bounds."""
    # Feature: ai-resume-screening, Property 17: Evaluation Report Completeness and Validity
    model = MockNLPModel()
    evaluator = Evaluator(f1_threshold=0.70, k=3)
    dataset = TrainingDataset(examples=examples, metadata={"version": "1.0"})

    report = evaluator.evaluate(model, dataset)

    assert report.model_id != ""
    assert report.timestamp != ""
    assert 0.0 <= report.precision <= 1.0
    assert 0.0 <= report.recall <= 1.0
    assert 0.0 <= report.f1_score <= 1.0
    assert 0.0 <= report.mrr <= 1.0
    assert isinstance(report.below_threshold, bool)


# Feature: ai-resume-screening, Property 18: Evaluation Determinism
@pytest.mark.property
@given(examples=st.lists(training_example_strategy, min_size=5, max_size=20))
@settings(max_examples=100)
def test_evaluation_determinism_property(examples):
    """Test that evaluating the same model and dataset twice produces identical metrics."""
    # Feature: ai-resume-screening, Property 18: Evaluation Determinism
    model = MockNLPModel()
    evaluator = Evaluator(f1_threshold=0.70, k=3)
    dataset = TrainingDataset(examples=examples, metadata={"version": "1.0"})

    report1 = evaluator.evaluate(model, dataset)
    report2 = evaluator.evaluate(model, dataset)

    assert report1.precision == report2.precision
    assert report1.recall == report2.recall
    assert report1.f1_score == report2.f1_score
    assert report1.mrr == report2.mrr
