"""Property-based tests for ModelTrainer using the Hypothesis library."""

import os
import tempfile
from pathlib import Path
import pytest
from hypothesis import given, settings, strategies as st

from src.models import TrainingExample, TrainingDataset
from src.training.trainer import ModelTrainer, TrainingConfig
from src.training.backends.nlp_model import NLPModel


class MockNLPModel(NLPModel):
    """Fast mock NLPModel for training property testing."""

    def __init__(self, backend="huggingface"):
        self.backend = backend

    def encode(self, texts):
        return [[0.0] * 384 for _ in texts]

    def train(self, dataset, config):
        from src.models import TrainingSummary
        return TrainingSummary(
            model_id="mock-model-123",
            backend=self.backend,
            loss_curve=[0.5, 0.4, 0.3],
            final_loss=0.3,
            duration_seconds=1.5,
            training_examples=len(dataset.examples)
        )

    def save(self, output_dir):
        # Write dummy model artifact
        path = Path(output_dir)
        path.mkdir(parents=True, exist_ok=True)
        (path / "model.bin").write_text("dummy model content")

    def load(self, model_dir):
        pass


# Custom strategy for TrainingExample
training_example_strategy = st.builds(
    TrainingExample,
    resume_text=st.text(min_size=1, max_size=500).filter(lambda t: t.strip() != ""),
    job_role_id=st.uuids().map(str),
    relevance_label=st.floats(min_value=0.0, max_value=1.0)
)


# Feature: ai-resume-screening, Property 15: Training Summary Completeness
@pytest.mark.property
@given(examples=st.lists(training_example_strategy, min_size=50, max_size=60))
@settings(max_examples=10)  # keep iteration count low since we do disk IO
def test_training_summary_completeness_property(examples):
    """Test that completed training returns a complete and structured summary report."""
    # Feature: ai-resume-screening, Property 15: Training Summary Completeness
    trainer = ModelTrainer()
    
    # We will temporarily patch create_model to return our MockNLPModel
    import src.training.trainer as trainer_module
    original_create = trainer_module.create_model
    
    try:
        trainer_module.create_model = lambda cfg: MockNLPModel(backend=cfg.model.backend)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = TrainingConfig(
                backend="huggingface",
                output_dir=tmp_dir,
                epochs=3,
                batch_size=16
            )
            dataset = TrainingDataset(examples=examples, metadata={"version": "1.0"})
            
            summary = trainer.train(dataset, config)
            
            assert summary.model_id != ""
            assert len(summary.loss_curve) == 3
            assert summary.final_loss == 0.3
            assert summary.duration_seconds > 0.0
            assert summary.training_examples == len(examples)
            assert summary.backend == "huggingface"
    finally:
        trainer_module.create_model = original_create


# Feature: ai-resume-screening, Property 16: Model Artifact Persistence
@pytest.mark.property
@given(examples=st.lists(training_example_strategy, min_size=5, max_size=10))
@settings(max_examples=10)
def test_model_artifact_persistence_property(examples):
    """Test that model training successfully persists files in the configured output directory."""
    # Feature: ai-resume-screening, Property 16: Model Artifact Persistence
    trainer = ModelTrainer()
    
    import src.training.trainer as trainer_module
    original_create = trainer_module.create_model
    
    try:
        trainer_module.create_model = lambda cfg: MockNLPModel(backend=cfg.model.backend)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = TrainingConfig(
                backend="huggingface",
                output_dir=tmp_dir,
                epochs=1,
                batch_size=16
            )
            dataset = TrainingDataset(examples=examples, metadata={"version": "1.0"})
            
            trainer.train(dataset, config)
            
            # Check output dir contains at least one artifact
            out_path = Path(tmp_dir)
            files = list(out_path.glob("*"))
            assert len(files) >= 1
            assert (out_path / "model.bin").exists()
    finally:
        trainer_module.create_model = original_create
