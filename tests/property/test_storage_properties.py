"""Property-based tests for storage layers using the Hypothesis library."""

import tempfile
import uuid
from datetime import datetime
from pathlib import Path
import pytest
from hypothesis import given, settings, strategies as st

from src.models import JobRole, JobRoleCreateRequest
from src.storage.job_store import SQLiteJobRoleStore


# Custom strategies to generate valid JobRoleCreateRequest objects
job_role_create_strategy = st.builds(
    JobRoleCreateRequest,
    title=st.text(min_size=1, max_size=50).filter(lambda t: t.strip() != ""),
    description=st.text(min_size=1, max_size=200).filter(lambda t: t.strip() != ""),
    required_skills=st.lists(st.text(min_size=1, max_size=15).filter(lambda t: t.strip() != ""), min_size=1, max_size=5, unique=True),
    min_years_experience=st.integers(min_value=0, max_value=25)
)


# Feature: ai-resume-screening, Property 10: Job Role Creation Round-Trip
@pytest.mark.property
@given(req=job_role_create_strategy)
@settings(max_examples=100, deadline=None)
def test_job_role_creation_round_trip_property(req):
    """Test that a saved job role can be retrieved with identical field values."""
    # Feature: ai-resume-screening, Property 10: Job Role Creation Round-Trip
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test_jobs.db"
        store = SQLiteJobRoleStore(str(db_path))

        job_id = str(uuid.uuid4())
        now_iso = datetime.utcnow().isoformat()
        
        job_role = JobRole(
            job_id=job_id,
            title=req.title,
            description=req.description,
            required_skills=req.required_skills,
            min_years_experience=req.min_years_experience,
            embedding=[0.1] * 384,  # mock embedding
            created_at=now_iso,
            updated_at=now_iso
        )

        store.save(job_role)
        retrieved = store.get(job_id)

        assert retrieved is not None
        assert retrieved.job_id == job_role.job_id
        assert retrieved.title == job_role.title
        assert retrieved.description == job_role.description
        assert retrieved.required_skills == job_role.required_skills
        assert retrieved.min_years_experience == job_role.min_years_experience
        assert retrieved.embedding == job_role.embedding
        assert retrieved.created_at == job_role.created_at
        assert retrieved.updated_at == job_role.updated_at


# Feature: ai-resume-screening, Property 11: Job Role ID Uniqueness
@pytest.mark.property
@given(req_list=st.lists(job_role_create_strategy, min_size=2, max_size=10))
@settings(max_examples=100, deadline=None)
def test_job_role_id_uniqueness_property(req_list):
    """Test that all saved job roles are assigned distinct, unique identifiers."""
    # Feature: ai-resume-screening, Property 11: Job Role ID Uniqueness
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test_jobs.db"
        store = SQLiteJobRoleStore(str(db_path))

        job_ids = []
        now_iso = datetime.utcnow().isoformat()

        for req in req_list:
            job_id = str(uuid.uuid4())
            job_ids.append(job_id)
            
            job_role = JobRole(
                job_id=job_id,
                title=req.title,
                description=req.description,
                required_skills=req.required_skills,
                min_years_experience=req.min_years_experience,
                embedding=[0.2] * 384,
                created_at=now_iso,
                updated_at=now_iso
            )
            store.save(job_role)

        # Assert all saved IDs are unique and list matches exactly
        all_jobs = store.list_all()
        retrieved_ids = [j.job_id for j in all_jobs]
        
        assert len(retrieved_ids) == len(req_list)
        assert len(set(retrieved_ids)) == len(req_list)
