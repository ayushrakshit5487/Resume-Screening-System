"""Property-based tests for FeatureExtractor using the Hypothesis library."""

import pytest
from hypothesis import given, settings, strategies as st

from src.models import TrainingExample
from src.pipeline.extractor import FeatureExtractor
from src.training.backends.nlp_model import NLPModel


class MockNLPModel(NLPModel):
    """Fast, deterministic Mock NLP model for testing extractor properties."""

    def encode(self, texts):
        # Always return a list of 384-dim lists of zeros (matching all-MiniLM-L6-v2 dim)
        return [[0.0] * 384 for _ in texts]

    def train(self, dataset, config):
        pass

    def save(self, output_dir):
        pass

    def load(self, model_dir):
        pass


TAXONOMY = ["python", "sql", "aws", "docker", "kubernetes", "java", "react", "fastapi"]


# Feature: ai-resume-screening, Property 7: Embedding Dimension Consistency
@pytest.mark.property
@given(text=st.text(min_size=1, max_size=1000).filter(lambda t: t.strip() != ""))
@settings(max_examples=100, deadline=None)
def test_embedding_dimension_consistency_property(text):
    """Test that FeatureExtractor always produces embeddings of configured dimension (384)."""
    # Feature: ai-resume-screening, Property 7: Embedding Dimension Consistency
    mock_model = MockNLPModel()
    extractor = FeatureExtractor(mock_model, skills_taxonomy_path=None)
    
    # Force skills taxonomy to be our fixed TAXONOMY list
    extractor.skills_taxonomy = TAXONOMY
    
    feature_set = extractor.extract(text, resume_id="test_id")
    assert len(feature_set.embedding) == 384


# Feature: ai-resume-screening, Property 8: Skills Taxonomy Extraction Completeness
@pytest.mark.property
@given(skills_subset=st.lists(st.sampled_from(TAXONOMY), min_size=1, unique=True))
@settings(max_examples=100, deadline=None)
def test_skills_taxonomy_extraction_property(skills_subset):
    """Test that all skills embedded in clean text are correctly matched by FeatureExtractor."""
    # Feature: ai-resume-screening, Property 8: Skills Taxonomy Extraction Completeness
    mock_model = MockNLPModel()
    extractor = FeatureExtractor(mock_model, skills_taxonomy_path=None)
    
    # Ensure taxonomy matches our subset
    extractor.skills_taxonomy = TAXONOMY
    # Re-initialize PhraseMatcher with the custom taxonomy
    import spacy
    from spacy.matcher import PhraseMatcher
    extractor.matcher = PhraseMatcher(extractor.nlp.vocab, attr="LOWER")
    patterns = [extractor.nlp.make_doc(skill) for skill in TAXONOMY]
    extractor.matcher.add("SKILL", patterns)

    # Embed the selected skills into a mock resume text
    text_content = f"this candidate knows " + " and ".join(skills_subset) + " very well."
    
    feature_set = extractor.extract(text_content, resume_id="test_id")
    
    # Assert all embedded skills are matched (case-insensitive check)
    matched_lower = {s.lower() for s in feature_set.skills}
    for skill in skills_subset:
        assert skill.lower() in matched_lower


# Feature: ai-resume-screening, Property 9: Experience Years Non-Negativity
@pytest.mark.property
@given(
    start_year=st.integers(min_value=1980, max_value=2025),
    end_year_offset=st.integers(min_value=0, max_value=20),
    is_present=st.booleans()
)
@settings(max_examples=100, deadline=None)
def test_experience_years_non_negativity_property(start_year, end_year_offset, is_present):
    """Test that extracted experience years is always a non-negative integer for valid ranges."""
    # Feature: ai-resume-screening, Property 9: Experience Years Non-Negativity
    mock_model = MockNLPModel()
    extractor = FeatureExtractor(mock_model, skills_taxonomy_path=None)

    # Generate a range string
    if is_present:
        range_str = f"worked from {start_year} to present"
        expected_min = 2026 - start_year
    else:
        end_year = start_year + end_year_offset
        range_str = f"worked from {start_year} to {end_year}"
        expected_min = end_year - start_year

    feature_set = extractor.extract(range_str, resume_id="test_id")
    
    assert feature_set.years_experience is not None
    assert feature_set.years_experience >= 0
    assert feature_set.years_experience == expected_min
