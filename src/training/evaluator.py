import logging
import random
from datetime import datetime
from typing import Dict, List

import numpy as np
from sklearn.model_selection import StratifiedKFold

from src.models import EvaluationReport, TrainingDataset
from src.matching.scoring import cosine_similarity
from src.training.backends.nlp_model import NLPModel

logger = logging.getLogger(__name__)


class Evaluator:
    """Evaluate NLP resume-job matching models."""

    def __init__(self, f1_threshold: float = 0.70, k: int = 5):
        self.f1_threshold = f1_threshold
        self.k = k

    def evaluate(
        self,
        model: NLPModel,
        dataset: TrainingDataset,
    ) -> EvaluationReport:

        random.seed(42)
        np.random.seed(42)

        if not dataset.examples:
            return self._empty_report()

        # -----------------------------
        # Batch Encode (Performance Fix)
        # -----------------------------
        resume_texts = [ex.resume_text for ex in dataset.examples]
        job_texts = [ex.job_role_id for ex in dataset.examples]

        resume_embeddings = model.encode(resume_texts)
        job_embeddings = model.encode(job_texts)

        tp = fp = tn = fn = 0

        query_groups: Dict[str, List] = {}

        for idx, ex in enumerate(dataset.examples):

            score = cosine_similarity(
                resume_embeddings[idx],
                job_embeddings[idx],
            )

            score = float(np.clip(score, 0.0, 1.0))

            actual = int(ex.relevance_label >= 0.5)
            predicted = int(score >= 0.5)

            # Confusion matrix
            if actual == 1 and predicted == 1:
                tp += 1
            elif actual == 0 and predicted == 1:
                fp += 1
            elif actual == 0 and predicted == 0:
                tn += 1
            else:
                fn += 1

            # Group for MRR
            query_groups.setdefault(ex.resume_text, []).append(
                (score, actual)
            )

        precision = tp / (tp + fp) if (tp + fp) else 0.0

        recall = tp / (tp + fn) if (tp + fn) else 0.0

        f1_score = (
            2 * precision * recall / (precision + recall)
            if (precision + recall)
            else 0.0
        )

        # -----------------------------
        # MRR Calculation
        # -----------------------------
        reciprocal_ranks = []

        for _, items in query_groups.items():

            ranked_items = sorted(
                items,
                key=lambda x: x[0],
                reverse=True,
            )

            rr = 0.0

            for rank, (_, label) in enumerate(ranked_items, start=1):
                if label == 1:
                    rr = 1.0 / rank
                    break

            reciprocal_ranks.append(rr)

        mrr = float(np.mean(reciprocal_ranks)) if reciprocal_ranks else 0.0

        below_threshold = f1_score < self.f1_threshold

        if below_threshold:
            logger.warning(
                "F1-score %.4f below threshold %.4f",
                f1_score,
                self.f1_threshold,
            )

        return EvaluationReport(
            model_id=getattr(model, "model_name", "nlp-model"),
            timestamp=datetime.utcnow().isoformat(),
            precision=round(precision, 4),
            recall=round(recall, 4),
            f1_score=round(f1_score, 4),
            mrr=round(mrr, 4),
            below_threshold=below_threshold,
        )

    def cross_validate(
        self,
        model: NLPModel,
        dataset: TrainingDataset,
    ) -> EvaluationReport:

        if len(dataset.examples) < self.k:
            raise ValueError(
                f"Dataset size {len(dataset.examples)} "
                f"is smaller than k={self.k}"
            )

        random.seed(42)
        np.random.seed(42)

        y = np.array([
            int(ex.relevance_label >= 0.5)
            for ex in dataset.examples
        ])

        X = np.array(dataset.examples, dtype=object)

        skf = StratifiedKFold(
            n_splits=self.k,
            shuffle=True,
            random_state=42,
        )

        precision_scores = []
        recall_scores = []
        f1_scores = []
        mrr_scores = []

        for _, test_idx in skf.split(X, y):

            test_examples = X[test_idx].tolist()

            test_fold = TrainingDataset(
                examples=test_examples,
                metadata=dataset.metadata,
            )

            report = self.evaluate(model, test_fold)

            precision_scores.append(report.precision)
            recall_scores.append(report.recall)
            f1_scores.append(report.f1_score)
            mrr_scores.append(report.mrr)

        avg_precision = float(np.mean(precision_scores))
        avg_recall = float(np.mean(recall_scores))
        avg_f1 = float(np.mean(f1_scores))
        avg_mrr = float(np.mean(mrr_scores))

        return EvaluationReport(
            model_id=getattr(model, "model_name", "nlp-model"),
            timestamp=datetime.utcnow().isoformat(),
            precision=round(avg_precision, 4),
            recall=round(avg_recall, 4),
            f1_score=round(avg_f1, 4),
            mrr=round(avg_mrr, 4),
            k_fold_scores=f1_scores,
            below_threshold=avg_f1 < self.f1_threshold,
        )

    def _empty_report(self) -> EvaluationReport:

        return EvaluationReport(
            model_id="empty-model",
            timestamp=datetime.utcnow().isoformat(),
            precision=0.0,
            recall=0.0,
            f1_score=0.0,
            mrr=0.0,
            below_threshold=True,
        )