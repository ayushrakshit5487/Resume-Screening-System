"""Integration performance tests for Recommender systems."""

import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path
import pytest

from src.models import FeatureSet, JobRole
from src.storage.job_store import SQLiteJobRoleStore
from src.storage.faiss_index import FAISSIndex
from src.matching.recommender import Recommender


@pytest.mark.integration
def test_recommender_catalog_1000_performance_sla():
    """Verify that recommender scores a catalog of 1,000 active job roles in under 10 seconds."""
    # 1. Create a temporary database and store 1,000 job roles
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "perf_jobs.db"
        faiss_path = Path(tmp_dir) / "perf_faiss.index"
        
        job_store = SQLiteJobRoleStore(str(db_path))
        faiss_index = FAISSIndex(str(faiss_path))

        # Generate 1,000 mock job roles
        now_iso = datetime.utcnow().isoformat()
        job_roles = []
        for i in range(1000):
            job_id = f"job_uuid_{i}"
            job_role = JobRole(
                job_id=job_id,
                title=f"Developer Position {i}",
                description=f"This is the detailed description of position {i}. Required skills include python, git, and sql.",
                required_skills=["python", "sql", "git"],
                min_years_experience=3,
                embedding=[0.01 * (i % 10)] * 384,  # mock 384-dim vector
                created_at=now_iso,
                updated_at=now_iso
            )
            job_store.save(job_role)
            job_roles.append(job_role)

        # 2. Build the FAISS Index
        start_build = time.time()
        faiss_index.build(job_roles)
        faiss_index.save()
        build_duration = time.time() - start_build
        
        # Build index must complete in under 30 seconds
        assert build_duration < 30.0

        # 3. Query recommendation scoring
        recommender = Recommender(job_store, faiss_index)
        
        candidate_features = FeatureSet(
            resume_id="candidate_perf_id",
            embedding=[0.05] * 384,
            entities={"SKILL": ["python", "sql"]},
            skills=["python", "sql"],
            years_experience=4
        )

        start_recommend = time.time()
        recs = recommender.recommend(candidate_features, top_n=10)
        recommend_duration = time.time() - start_recommend

        # Recommendations must complete in under 10 seconds
        assert recommend_duration < 10.0
        assert len(recs) == 10
        assert recs[0].match_score >= 0.0
