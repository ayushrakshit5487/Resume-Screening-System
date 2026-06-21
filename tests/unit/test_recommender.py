"""Unit tests for the Recommender class."""

import pytest

from src.models import FeatureSet, JobRole
from src.matching.recommender import Recommender
from src.storage.job_store import JobRoleStore
from src.storage.faiss_index import FAISSIndex


class MockJobStore(JobRoleStore):
    """Simple in-memory job store mock."""

    def __init__(self, job_roles):
        self.job_roles = job_roles

    def save(self, job_role):
        pass

    def get(self, job_id):
        return next((j for j in self.job_roles if j.job_id == job_id), None)

    def list_all(self):
        return self.job_roles

    def update(self, job_role):
        pass


class MockFAISSIndex(FAISSIndex):
    """Simple FAISS index mock."""

    def __init__(self, job_ids):
        super().__init__()
        self.job_ids = job_ids

    def search(self, query_vector, top_k=10):
        return self.job_ids[:top_k]


@pytest.fixture
def mock_job_roles():
    """Fixture returning sample Job Roles."""
    return [
        JobRole(
            job_id="job_py",
            title="Senior Python Developer",
            description="Write clean code, build backend apps.",
            required_skills=["Python", "FastAPI", "SQL"],
            min_years_experience=4,
            embedding=[1.0] + [0.0] * 383,
            created_at="2026-01-01T00:00:00",
            updated_at="2026-01-01T00:00:00"
        ),
        JobRole(
            job_id="job_mkt",
            title="Marketing Lead",
            description="Run ad campaigns, social media promotion.",
            required_skills=["SEO", "Writing", "Analytics"],
            min_years_experience=3,
            embedding=[0.0] + [1.0] + [0.0] * 382,
            created_at="2026-01-01T00:00:00",
            updated_at="2026-01-01T00:00:00"
        )
    ]


def test_recommender_happy_path(mock_job_roles):
    """Test that recommendations are ranked and returned with correct values."""
    job_store = MockJobStore(mock_job_roles)
    faiss_index = MockFAISSIndex(["job_py", "job_mkt"])
    recommender = Recommender(job_store, faiss_index)

    # Candidate with Python skills and experience
    candidate_features = FeatureSet(
        resume_id="resume1",
        embedding=[1.0] + [0.0] * 383,  # identical to Python developer embedding
        entities={"SKILL": ["Python", "FastAPI"]},
        skills=["Python", "FastAPI"],
        years_experience=5
    )

    recs = recommender.recommend(candidate_features, top_n=5)

    assert len(recs) == 2
    
    # Python job should rank first due to embedding match and skill match
    best_match = recs[0]
    assert best_match.job_role_id == "job_py"
    assert best_match.title == "Senior Python Developer"
    assert best_match.match_score > 0.8
    assert "Python" in best_match.matched_skills
    assert "FastAPI" in best_match.matched_skills
    assert "Experience (5 yrs) meets minimum requirement (4 yrs)" in best_match.rationale


def test_recommender_experience_penalty(mock_job_roles):
    """Test that recommendation scores are lower if experience is below minimum."""
    job_store = MockJobStore(mock_job_roles)
    faiss_index = MockFAISSIndex(["job_py", "job_mkt"])
    recommender = Recommender(job_store, faiss_index)

    # Candidate with matching skills but only 2 years experience (requires 4)
    candidate_features = FeatureSet(
        resume_id="resume1",
        embedding=[1.0] + [0.0] * 383,
        entities={"SKILL": ["Python", "FastAPI"]},
        skills=["Python", "FastAPI"],
        years_experience=2
    )

    recs = recommender.recommend(candidate_features, top_n=5)
    best_match = recs[0]
    
    assert best_match.job_role_id == "job_py"
    assert "is below minimum requirement (4 yrs)" in best_match.rationale
