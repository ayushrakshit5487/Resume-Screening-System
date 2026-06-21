"""Pipeline orchestrator for end-to-end resume processing.

Sequences ResumeParser, TextCleaner, and FeatureExtractor. Supports high-concurrency
batch execution using a thread pool.
"""

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Optional, Union

from src.config import load_config
from src.models import BatchReport, PipelineError, PipelineResult
from src.models.domain_config import DomainConfig
from src.pipeline.cleaner import TextCleaner
from src.pipeline.domain_detector import resolve_domain_config
from src.pipeline.extractor import FeatureExtractor
from src.pipeline.parser import ResumeParser
from src.training.backends.nlp_model import NLPModel


class Pipeline:
    """Orchestrator class chaining parsing, cleaning, and feature extraction."""

    def __init__(
        self,
        parser: ResumeParser,
        cleaner: TextCleaner,
        extractor: FeatureExtractor,
        nlp_model: Optional[NLPModel] = None,
    ):
        """Initialize the pipeline with its stages.

        Args:
            parser:    ResumeParser stage instance.
            cleaner:   TextCleaner stage instance.
            extractor: FeatureExtractor stage instance.
            nlp_model: NLPModel instance used to build domain-aware extractors.
                       Required for domain-aware runs. Optional for legacy runs.
        """
        self.parser = parser
        self.cleaner = cleaner
        self.extractor = extractor
        self.nlp_model = nlp_model
        self.config = load_config()

    def run(
        self,
        file_path: Union[str, Path],
        domain_id: Optional[str] = None,
    ) -> PipelineResult:
        """Run parser -> cleaner -> extractor in sequence for a single file.

        Domain detection flow:
          - If domain_id is passed explicitly, that domain is used (API/UI override).
          - If domain_id is None, domain is auto-detected from raw resume text.
          - If nlp_model is not set, falls back to original single-domain behaviour.

        Args:
            file_path: Local path to the resume file.
            domain_id: Optional domain override e.g. "healthcare", "finance".

        Returns:
            PipelineResult: The final FeatureSet or PipelineError.
        """
        path = Path(file_path)
        file_name = path.name
        resume_id = str(uuid.uuid4())

        # Stage 1: Resume Parsing
        try:
            parsed = self.parser.parse(path)
        except Exception as e:
            return PipelineResult(
                resume_id=resume_id,
                error=PipelineError(stage="parser", reason=str(e), file_name=file_name),
            )

        # Resolve domain config from raw text (or explicit override)
        # Only runs if nlp_model is available — otherwise falls back to original extractor
        active_extractor = self.extractor
        active_cleaner = self.cleaner

        if self.nlp_model is not None:
            try:
                domain_config: DomainConfig = resolve_domain_config(
                    parsed.raw_text, domain_id=domain_id
                )

                # Build domain-aware cleaner with merged taxonomy
                active_cleaner = TextCleaner(
                    self.config.cleaner,
                    skill_taxonomy=domain_config.skill_taxonomy,
                )

                # Build domain-aware extractor with correct taxonomy + model
                active_extractor = FeatureExtractor(
                    self.nlp_model,
                    domain_config=domain_config,
                )

            except Exception as e:
                # Non-fatal — fall back to original cleaner and extractor
                active_cleaner = self.cleaner
                active_extractor = self.extractor

        # Stage 2: Text Cleaning
        try:
            cleaned_text = active_cleaner.clean(parsed.raw_text)
        except Exception as e:
            return PipelineResult(
                resume_id=resume_id,
                error=PipelineError(stage="cleaner", reason=str(e), file_name=file_name),
            )

        # Stage 3: Feature Extraction
        try:
            raw_exp = parsed.sections.get("EXPERIENCE")
            feature_set = active_extractor.extract(
                cleaned_text, resume_id, raw_experience_text=raw_exp
            )
        except Exception as e:
            return PipelineResult(
                resume_id=resume_id,
                error=PipelineError(
                    stage="extractor", reason=str(e), file_name=file_name
                ),
            )

        return PipelineResult(resume_id=resume_id, feature_set=feature_set)

    def run_batch(
        self,
        file_paths: List[Union[str, Path]],
        max_workers: Optional[int] = None,
        domain_id: Optional[str] = None,
    ) -> BatchReport:
        """Process up to 100 resumes concurrently in a thread pool.

        Args:
            file_paths:  List of local paths to resume files.
            max_workers: Concurrent worker count. Defaults to None (CPU bound optimal).
            domain_id:   Optional domain override applied to all resumes in the batch.
                         If None, each resume is auto-detected individually.

        Returns:
            BatchReport: Summary of processed counts, failures, and time duration.
        """
        start_time = time.time()

        sliced_paths = list(file_paths)[:100]
        if not sliced_paths:
            return BatchReport(
                total_submitted=0,
                successful=0,
                failed=0,
                failures=[],
                total_duration_seconds=0.0,
            )

        failures = []
        success_count = 0

        # Wrap run() to pass domain_id into each threaded call
        def _run_with_domain(fp):
            return self.run(fp, domain_id=domain_id)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(_run_with_domain, sliced_paths))

        for res in results:
            if res.error is not None:
                failures.append(res.error)
            else:
                success_count += 1

        duration = time.time() - start_time

        return BatchReport(
            total_submitted=len(sliced_paths),
            successful=success_count,
            failed=len(failures),
            failures=failures,
            total_duration_seconds=round(duration, 2),
        )