"""FastAPI routes for job role management and FAISS vector indexing."""

import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from src.config import load_config
from src.exceptions import NotFoundError
from src.models import JobRole, JobRoleCreateRequest, JobRoleCreateResponse
from src.storage.faiss_index import FAISSIndex
from src.storage.job_store import SQLiteJobRoleStore
from src.training.backends.nlp_model import create_model

router = APIRouter()


# Dependency injections
def get_job_store():
    """Build and inject JobRoleStore instance."""
    config = load_config()
    return SQLiteJobRoleStore(config.storage.jobs_db_path)


def get_faiss_index():
    """Build and inject FAISSIndex instance."""
    return FAISSIndex()


def get_nlp_model():
    """Build and inject NLPModel instance."""
    config = load_config()
    return create_model(config)


@router.post("/jobs", response_model=JobRoleCreateResponse, status_code=201)
async def create_job(
    request: JobRoleCreateRequest,
    store: SQLiteJobRoleStore = Depends(get_job_store),
    faiss_index: FAISSIndex = Depends(get_faiss_index),
    model=Depends(get_nlp_model),
):
    """Create a new job role definition.

    The request body accepts an optional `domain_id` field:
      - "tech" (default)
      - "healthcare"
      - "finance"
      - "legal"

    Generates semantic embedding for the job description and rebuilds FAISS index.
    """
    job_id = str(uuid.uuid4())
    now_iso = datetime.utcnow().isoformat()

    # 1. Compute embedding for the description
    description_text = f"{request.title} {request.description}"
    embeddings = model.encode([description_text])
    embedding = embeddings[0] if embeddings else None

    # 2. Resolve domain_id — use request value or default to "tech"
    domain_id = request.domain_id or "tech"

    # 3. Create JobRole model — domain stored in both domain and domain_id fields
    job_role = JobRole(
        job_id=job_id,
        title=request.title,
        description=request.description,
        required_skills=request.required_skills,
        min_years_experience=request.min_years_experience,
        embedding=embedding,
        created_at=now_iso,
        updated_at=now_iso,
        domain=domain_id,           # legacy field — keep for backward compat
        domain_id=domain_id,        # new field — used by recommender filtering
    )

    # 4. Save to database
    try:
        store.save(job_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 5. Rebuild FAISS index
    all_jobs = store.list_all()
    faiss_index.build(all_jobs)
    faiss_index.save()

    return JobRoleCreateResponse(
        job_id=job_id,
        message=f"Job role created successfully in domain '{domain_id}'",
    )


@router.get("/jobs/{job_id}", response_model=JobRole)
async def get_job(
    job_id: str,
    store: SQLiteJobRoleStore = Depends(get_job_store),
):
    """Retrieve details of a job role by its unique ID."""
    job_role = store.get(job_id)
    if not job_role:
        raise NotFoundError(f"Job role with ID '{job_id}' not found.")
    return job_role


@router.get("/jobs", response_model=list[JobRole])
async def list_jobs(
    domain_id: Optional[str] = Query(
        default=None,
        description="Filter jobs by domain: 'tech', 'healthcare', 'finance', 'legal'. "
                    "If omitted, all jobs are returned."
    ),
    store: SQLiteJobRoleStore = Depends(get_job_store),
):
    """List all job roles, optionally filtered by domain.

    Example: GET /jobs?domain_id=healthcare
    """
    all_jobs = store.list_all()
    if domain_id:
        all_jobs = [
            j for j in all_jobs
            if (j.domain_id or j.domain) == domain_id
        ]
    return all_jobs