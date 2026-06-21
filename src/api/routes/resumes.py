"""FastAPI routes for resume processing and feature store lookup."""

import asyncio
import tempfile
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, File, Query, UploadFile, Depends
import time

from src.config import load_config
from src.exceptions import NotFoundError
from src.models import FeatureSet
from src.pipeline.cleaner import TextCleaner
from src.pipeline.extractor import FeatureExtractor
from src.pipeline.parser import ResumeParser
from src.pipeline.pipeline import Pipeline
from src.storage.resume_store import FilesystemResumeStore
from src.training.backends.nlp_model import create_model

router = APIRouter()


# Dependency injection helpers
def get_pipeline():
    """Build and inject Pipeline instance with nlp_model for domain-aware processing."""
    config = load_config()
    parser = ResumeParser()
    cleaner = TextCleaner(config.cleaner)
    model = create_model(config)
    extractor = FeatureExtractor(
        nlp_model=model,
        spacy_model_name=config.model.spacy_model,
        skills_taxonomy_path=config.pipeline.skills_taxonomy_path,
    )
    # Pass nlp_model so pipeline can build domain-aware extractor per resume
    return Pipeline(parser, cleaner, extractor, nlp_model=model)


def get_resume_store():
    """Build and inject ResumeStore instance."""
    config = load_config()
    return FilesystemResumeStore(config.storage.resumes_dir)


@router.post("/resumes", status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    domain_id: Optional[str] = Query(
        default=None,
        description="Optional domain override: 'tech', 'healthcare', 'finance', 'legal'. "
                    "If omitted, domain is auto-detected from resume content."
    ),
    pipeline: Pipeline = Depends(get_pipeline),
    store: FilesystemResumeStore = Depends(get_resume_store),
):
    """Upload a resume file, parse it, clean it, extract features, and persist.

    Supports PDF, DOCX, and TXT formats up to 10 MB.

    Optional query param `domain_id` overrides auto-detection.
    Example: POST /resumes?domain_id=healthcare
    """
    start_time = time.time()

    suffix = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        # Pass domain_id into pipeline — None means auto-detect
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            None, lambda: pipeline.run(tmp_path, domain_id=domain_id)
        )

        if result.error:
            from src.exceptions import FileSizeError, UnsupportedFormatError, CorruptFileError
            if result.error.stage == "parser":
                if "exceeds" in result.error.reason:
                    raise FileSizeError(result.error.reason)
                elif "Unsupported" in result.error.reason:
                    raise UnsupportedFormatError(result.error.reason)
                else:
                    raise CorruptFileError(result.error.reason)
            elif result.error.stage == "cleaner":
                raise CorruptFileError(f"Cleaner stage failed: {result.error.reason}")
            else:
                raise CorruptFileError(f"Extractor stage failed: {result.error.reason}")

        feature_set = result.feature_set
        store.save(feature_set)

        duration = time.time() - start_time

        return {
            "resume_id": feature_set.resume_id,
            "skills": feature_set.skills,
            "years_experience": feature_set.years_experience,
            "domain_id": feature_set.domain_id,        # ← now returned in response
            "processing_time_seconds": round(duration, 2),
        }
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


@router.get("/resumes/{resume_id}", response_model=FeatureSet)
async def get_resume(
    resume_id: str,
    store: FilesystemResumeStore = Depends(get_resume_store),
):
    """Retrieve the stored features of a processed resume by its unique ID."""
    feature_set = store.get(resume_id)
    if not feature_set:
        raise NotFoundError(f"Resume with ID '{resume_id}' not found.")
    return feature_set