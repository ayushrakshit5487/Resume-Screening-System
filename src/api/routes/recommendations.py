"""FastAPI routes for candidate recommendation matching."""

import time
from fastapi import APIRouter, Depends

from src.config import load_config
from src.exceptions import NotFoundError
from src.models import RecommendationRequest, RecommendationResponse
from src.storage.faiss_index import FAISSIndex
from src.storage.job_store import SQLiteJobRoleStore
from src.storage.resume_store import FilesystemResumeStore
from src.matching.recommender import Recommender

router = APIRouter()


# Dependency injections
def get_resume_store():
    """Build and inject ResumeStore instance."""
    config = load_config()
    return FilesystemResumeStore(config.storage.resumes_dir)


def get_recommender():
    """Build and inject Recommender instance."""
    config = load_config()
    job_store = SQLiteJobRoleStore(config.storage.jobs_db_path)
    
    faiss_index = FAISSIndex()
    # Populate index from active job catalog
    all_jobs = job_store.list_all()
    faiss_index.build(all_jobs)

    return Recommender(job_store, faiss_index)


@router.post("/recommendations", response_model=RecommendationResponse)
async def get_recommendations(
    request: RecommendationRequest,
    resume_store: FilesystemResumeStore = Depends(get_resume_store),
    recommender: Recommender = Depends(get_recommender),
):
    """Retrieve ranked, explainable job matches for a processed candidate resume."""
    start_time = time.time()

    # Get candidate feature set
    feature_set = resume_store.get(request.resume_id)
    if not feature_set:
        raise NotFoundError(f"Candidate resume with ID '{request.resume_id}' not found.")

    # Generate recommendations
    recommendations = recommender.recommend(feature_set, top_n=request.top_n)

    duration = time.time() - start_time

    return RecommendationResponse(
        resume_id=request.resume_id,
        recommendations=recommendations,
        processing_time_seconds=round(duration, 2),
    )
