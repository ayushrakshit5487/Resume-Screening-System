"""Unit tests for the Evaluator class."""

import logging
import pytest

from src.models import TrainingDataset, TrainingExample
from src.training.evaluator import Evaluator
from src.training.backends.nlp_model import NLPModel


class MockNLPModel(NLPModel):
    """Mock model with deterministic similarity mappings."""

    def encode(self, texts):
        # Return unique vector coordinates per text for basic similarity matching
        vectors = []
        for text in texts:
            if "relevant" in text or "python" in text:
                vectors.append([1.0] + [0.0] * 383)
            else:
                vectors.append([0.0] + [1.0] + [0.0] * 382)
        return vectors

    def train(self, dataset, config):
        pass

    def save(self, output_dir):
        pass

    def load(self, model_dir):
        pass


def test_evaluator_happy_path():
    """Test that standard metrics (Precision, Recall, F1, MRR) are calculated correctly."""
    model = MockNLPModel()
    evaluator = Evaluator(f1_threshold=0.50)

    # 4 examples:
    # 1. actual positive (0.8), pred positive (emb matches 'relevant') -> TP
    # 2. actual positive (0.9), pred positive (emb matches 'python') -> TP
    # 3. actual negative (0.1), pred negative (emb matches 'other') -> TN
    # 4. actual positive (0.7), pred negative (emb matches 'other') -> FN
    examples = [
        TrainingExample(resume_text="relevant candidate", job_role_id="relevant", relevance_label=0.8),
        TrainingExample(resume_text="python skills", job_role_id="python", relevance_label=0.9),
        TrainingExample(resume_text="other skills", job_role_id="relevant", relevance_label=0.1),
        TrainingExample(resume_text="other candidate", job_role_id="relevant", relevance_label=0.7),
    ]
    dataset = TrainingDataset(examples=examples)

    report = evaluator.evaluate(model, dataset)

    # TP = 2, FP = 0, FN = 1, TN = 1
    # Precision = 2 / 2 = 1.0
    # Recall = 2 / 3 = 0.6667
    # F1 = 2 * (1.0 * 0.6667) / (1.0 + 0.6667) = 0.8
    assert report.precision == 1.0
    assert report.recall == 0.6667
    assert report.f1_score == 0.8
    assert report.mrr > 0.0
    assert report.below_threshold is False


def test_evaluator_threshold_warning(caplog):
    """Test that Evaluator logs a warning when F1 score is below f1_threshold."""
    model = MockNLPModel()
    evaluator = Evaluator(f1_threshold=0.90)  # high threshold to force warning

    examples = [
        TrainingExample(resume_text="other skills", job_role_id="relevant", relevance_label=0.1),
    ]
    dataset = TrainingDataset(examples=examples)

    with caplog.at_level(logging.WARNING):
        evaluator.evaluate(model, dataset)

    assert "below threshold" in caplog.text


def test_evaluator_cross_validate():
    """Test that K-Fold cross-validation computes k individual fold scores."""
    model = MockNLPModel()
    # Let's run a 3-fold cross validation
    evaluator = Evaluator(f1_threshold=0.50, k=3)

    # Need at least 6 examples for StratifiedKFold with k=3 (each class must have >= k members)
    examples = [
        # Class 1 (relevance >= 0.5)
        TrainingExample(resume_text="relevant candidate 1", job_role_id="relevant", relevance_label=0.8),
        TrainingExample(resume_text="relevant candidate 2", job_role_id="relevant", relevance_label=0.9),
        TrainingExample(resume_text="relevant candidate 3", job_role_id="relevant", relevance_label=0.7),
        # Class 0 (relevance < 0.5)
        TrainingExample(resume_text="other skills 1", job_role_id="relevant", relevance_label=0.1),
        TrainingExample(resume_text="other skills 2", job_role_id="relevant", relevance_label=0.2),
        TrainingExample(resume_text="other skills 3", job_role_id="relevant", relevance_label=0.3),
    ]
    dataset = TrainingDataset(examples=examples)

    report = evaluator.cross_validate(model, dataset)

    assert report.k_fold_scores is not None
    assert len(report.k_fold_scores) == 3
    assert report.f1_score >= 0.0
