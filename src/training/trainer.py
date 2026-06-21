"""Model training service orchestrating model fine-tuning and persistence.

Provides ModelTrainer to train or fine-tune spaCy and HuggingFace models on labeled datasets.
"""

import logging
from pathlib import Path
from typing import Optional

from src.config import AppConfig, ModelConfig
from src.models import TrainingDataset, TrainingSummary
from src.training.backends.nlp_model import create_model

logger = logging.getLogger(__name__)


class TrainingConfig:
    """Configuration parameters for model training."""

    def __init__(
        self,
        backend: str,
        output_dir: str = "models/",
        epochs: int = 10,
        batch_size: int = 32,
        learning_rate: float = 2e-5,
        domain_id: Optional[str] = None,    # ← new
    ):
        """Initialize training parameters.

        Args:
            backend:      Model backend — 'huggingface' or 'spacy'.
            output_dir:   Base output directory for model artifacts.
            epochs:       Number of training epochs.
            batch_size:   Batch size per step.
            learning_rate: Learning rate for optimizer.
            domain_id:    Optional domain — if set, model is saved to
                          output_dir/domain_id/ instead of output_dir/.
                          This keeps per-domain models separate.
        """
        self.backend       = backend
        self.output_dir    = output_dir
        self.epochs        = epochs
        self.batch_size    = batch_size
        self.learning_rate = learning_rate
        self.domain_id     = domain_id

    @property
    def resolved_output_dir(self) -> str:
        """
        Returns the actual save path.
        If domain_id is set:  models/healthcare/
        If domain_id is None: models/
        """
        if self.domain_id:
            return str(Path(self.output_dir) / self.domain_id)
        return self.output_dir


class ModelTrainer:
    """Service to manage NLP model training workflows."""

    def train(self, dataset: TrainingDataset, config: TrainingConfig) -> TrainingSummary:
        """Fine-tune or train the NLP model on a labeled dataset.

        If config.domain_id is set, only examples matching that domain are used
        for training. This produces a domain-specific model saved to its own
        subdirectory under output_dir.

        Args:
            dataset: TrainingDataset containing training examples.
            config:  TrainingConfig parameters.

        Returns:
            TrainingSummary: Emitted loss curve, duration, and final loss.
        """
        # 1. Filter examples by domain if domain_id is specified
        if config.domain_id:
            domain_examples = [
                ex for ex in dataset.examples
                if ex.domain_id == config.domain_id
            ]
            if not domain_examples:
                logger.warning(
                    f"ModelTrainer: No examples found for domain '{config.domain_id}'. "
                    f"Training on full dataset instead."
                )
            else:
                logger.info(
                    f"ModelTrainer: Training on {len(domain_examples)} examples "
                    f"for domain '{config.domain_id}' "
                    f"(filtered from {len(dataset.examples)} total)."
                )
                from src.models import TrainingDataset as TD
                dataset = TD(
                    examples=domain_examples,
                    metadata={**dataset.metadata, "domain_id": config.domain_id},
                )

        # 2. Warn if dataset is too small
        if len(dataset.examples) < 50:
            logger.warning(
                f"ModelTrainer: Training dataset contains only {len(dataset.examples)} examples. "
                "A minimum of 50 labeled examples is recommended."
            )

        # 3. Instantiate correct model backend
        app_config = AppConfig(
            model=ModelConfig(
                backend=config.backend,
                output_dir=config.resolved_output_dir,
            )
        )
        model = create_model(app_config)

        # 4. Train
        summary = model.train(dataset, config)

        # 5. Save to domain-scoped directory
        save_path = config.resolved_output_dir
        model.save(save_path)
        logger.info(f"ModelTrainer: Model saved to '{save_path}'.")

        return summary