"""Unit tests for the ModelTrainer class."""

import logging
import pytest

from src.models import TrainingDataset, TrainingExample
from src.training.trainer import ModelTrainer, TrainingConfig


class MockNLPModel:
    """Mock model that tracks training arguments."""

    def __init__(self, backend):
        self.backend = backend
        self.trained = False
        self.saved = False

    def train(self, dataset, config):
        from src.models import TrainingSummary
        self.trained = True
        return TrainingSummary(
            model_id="mock-model",
            backend=self.backend,
            loss_curve=[0.5],
            final_loss=0.5,
            duration_seconds=1.0,
            training_examples=len(dataset.examples)
        )

    def save(self, output_dir):
        self.saved = True

    def load(self, model_dir):
        pass


def test_model_trainer_happy_path():
    """Test that model trainer invokes training steps and saves the model."""
    trainer = ModelTrainer()
    
    import src.training.trainer as trainer_module
    original_create = trainer_module.create_model
    
    mock_model = MockNLPModel(backend="huggingface")
    
    try:
        trainer_module.create_model = lambda cfg: mock_model
        
        config = TrainingConfig(backend="huggingface", output_dir="models/v1", epochs=1)
        examples = [
            TrainingExample(resume_text="python dev", job_role_id="job1", relevance_label=0.8)
            for _ in range(60)  # >= 50 to avoid warnings
        ]
        dataset = TrainingDataset(examples=examples)
        
        summary = trainer.train(dataset, config)
        
        assert mock_model.trained is True
        assert mock_model.saved is True
        assert summary.model_id == "mock-model"
        assert summary.training_examples == 60
    finally:
        trainer_module.create_model = original_create


def test_model_trainer_small_dataset_warning(caplog):
    """Test that model trainer emits a warning when dataset has fewer than 50 examples."""
    trainer = ModelTrainer()
    
    import src.training.trainer as trainer_module
    original_create = trainer_module.create_model
    
    mock_model = MockNLPModel(backend="spacy")
    
    try:
        trainer_module.create_model = lambda cfg: mock_model
        
        config = TrainingConfig(backend="spacy", output_dir="models/v1", epochs=1)
        examples = [
            TrainingExample(resume_text="python dev", job_role_id="job1", relevance_label=0.8)
            for _ in range(10)  # < 50 examples
        ]
        dataset = TrainingDataset(examples=examples)
        
        with caplog.at_level(logging.WARNING):
            trainer.train(dataset, config)
            
        assert "A minimum of 50 labeled examples is recommended" in caplog.text
    finally:
        trainer_module.create_model = original_create
