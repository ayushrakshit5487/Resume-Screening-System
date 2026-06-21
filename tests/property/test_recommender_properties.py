"""Property-based tests for Recommender matching using the Hypothesis library."""

import pytest
from hypothesis import given, settings, strategies as st

from src.models import FeatureSet, JobRole, Recommendation
from src.storage.faiss_index import FAISSIndex
from src.storage.job_store import JobRoleStore
from src.matching.recommender import Recommender


class MockJobStore(JobRoleStore):
    """Mock Job Store returning a fixed set of Job Roles for testing."""

    def __init__(self, job_roles):
        self.job_roles = job_roles

    def save(self, job_role):
        pass

    def get(self, job_id):
        for j in self.job_roles:
            if j.job_id == job_id:
                return j
        return None

    def list_all(self):
        return self.job_roles

    def update(self, job_role):
        pass


class MockFAISSIndex(FAISSIndex):
    """Mock FAISS Index that returns job IDs in fixed order."""

    def __init__(self, job_ids):
        super().__init__()
        self.job_ids = job_ids

    def search(self, query_vector, top_k=10):
        return self.job_ids[:top_k]


# Define some standard mock JobRoles
mock_jobs = [
    JobRole(
        job_id="job_1",
        title="Software Engineer",
        description="Write Python code.",
        required_skills=["python", "sql", "git"],
        min_years_experience=2,
        embedding=[0.1] * 384,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00"
    ),
    JobRole(
        job_id="job_2",
        title="Data Scientist",
        description="Build machine learning models.",
        required_skills=["python", "scikit-learn", "pandas"],
        min_years_experience=4,
        embedding=[0.2] * 384,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00"
    ),
    JobRole(
        job_id="job_3",
        title="Product Manager",
        description="Lead product lifecycle.",
        required_skills=["agile", "scrum", "jira"],
        min_years_experience=5,
        embedding=[0.3] * 384,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00"
    )
]

# Custom strategy for FeatureSet
features_strategy = st.builds(
    FeatureSet,
    resume_id=st.uuids().map(str),
    embedding=st.lists(st.floats(min_value=-1.0, max_value=1.0), min_size=384, max_size=384),
    entities=st.dictionaries(st.just("SKILL"), st.lists(st.text(), max_size=5)),
    skills=st.lists(st.sampled_from(["python", "sql", "git", "scikit-learn", "pandas", "agile", "scrum", "jira"]), max_size=5, unique=True),
    years_experience=st.one_of(st.none(), st.integers(min_value=0, max_value=10))
)


# Feature: ai-resume-screening, Property 12: Match Score Range
@pytest.mark.property
@given(feat=features_strategy)
@settings(max_examples=100)
def test_match_score_range_property(feat):
    """Test that all calculated match scores lie strictly in the closed interval [0.0, 1.0]."""
    # Feature: ai-resume-screening, Property 12: Match Score Range
    store = MockJobStore(mock_jobs)
    index = MockFAISSIndex(["job_1", "job_2", "job_3"])
    recommender = Recommender(store, index)

    recs = recommender.recommend(feat, top_n=10)
    for rec in recs:
        assert 0.0 <= rec.match_score <= 1.0


# Feature: ai-resume-screening, Property 13: Recommendation Ordering
@pytest.mark.property
@given(feat=features_strategy)
@settings(max_examples=100)
def test_recommendation_ordering_property(feat):
    """Test that recommendations are returned in descending order of match_score."""
    # Feature: ai-resume-screening, Property 13: Recommendation Ordering
    store = MockJobStore(mock_jobs)
    index = MockFAISSIndex(["job_1", "job_2", "job_3"])
    recommender = Recommender(store, index)

    recs = recommender.recommend(feat, top_n=10)
    for i in range(len(recs) - 1):
        assert recs[i].match_score >= recs[i+1].match_score


# Feature: ai-resume-screening, Property 14: Recommendation Field Completeness
@pytest.mark.property
@given(feat=features_strategy)
@settings(max_examples=100)
def test_recommendation_field_completeness_property(feat):
    """Test that every recommendation record has all non-null, non-empty fields populated."""
    # Feature: ai-resume-screening, Property 14: Recommendation Field Completeness
    store = MockJobStore(mock_jobs)
    index = MockFAISSIndex(["job_1", "job_2", "job_3"])
    recommender = Recommender(store, index)

    recs = recommender.recommend(feat, top_n=10)
    for rec in recs:
        assert rec.job_role_id in ["job_1", "job_2", "job_3"]
        assert rec.title != ""
        assert rec.match_score >= 0.0
        assert isinstance(rec.matched_skills, list)
        assert rec.rationale != ""
