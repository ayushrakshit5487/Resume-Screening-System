"""Unit tests for the FeatureExtractor class."""

import logging
import time
import pytest

from src.pipeline.extractor import FeatureExtractor
from src.training.backends.nlp_model import NLPModel


class MockNLPModel(NLPModel):
    """Mock NLPModel that returns deterministic embeddings."""

    def encode(self, texts):
        return [[0.1] * 384 for _ in texts]

    def train(self, dataset, config):
        pass

    def save(self, output_dir):
        pass

    def load(self, model_dir):
        pass


@pytest.fixture
def mock_nlp_model():
    """Fixture to provide a MockNLPModel."""
    return MockNLPModel()


def test_feature_extractor_ner_extraction(mock_nlp_model):
    """Test that NER successfully extracts person, locations, and skills."""
    extractor = FeatureExtractor(mock_nlp_model, skills_taxonomy_path=None)
    extractor.skills_taxonomy = ["python", "docker", "kubernetes", "java"]
    
    # Force re-initialize of PhraseMatcher
    import spacy
    from spacy.matcher import PhraseMatcher
    extractor.matcher = PhraseMatcher(extractor.nlp.vocab, attr="LOWER")
    patterns = [extractor.nlp.make_doc(skill) for skill in extractor.skills_taxonomy]
    extractor.matcher.add("SKILL", patterns)

    text = "alice is a developer at google in san francisco. she knows python and docker."
    feature_set = extractor.extract(text, resume_id="resume123")

    # Assert basic structure
    assert feature_set.resume_id == "resume123"
    assert len(feature_set.embedding) == 384
    
    # Assert entity dictionary exists and is populated
    entities = feature_set.entities
    assert "PERSON" in entities
    assert "LOC" in entities
    assert "SKILL" in entities
    
    # Verify entity lists (spaCy model dependent, but let's check custom skills)
    assert "python" in feature_set.skills or "Python" in feature_set.skills
    assert "docker" in feature_set.skills or "Docker" in feature_set.skills
    assert "SKILL" in entities
    assert any("python" in s.lower() for s in entities["SKILL"])


def test_feature_extractor_performance_sla(mock_nlp_model):
    """Test that feature extraction for a single resume completes in under 5 seconds (SLA)."""
    extractor = FeatureExtractor(mock_nlp_model, skills_taxonomy_path=None)
    
    long_text = "Alice is a developer. " * 200  # large document
    
    start_time = time.time()
    feature_set = extractor.extract(long_text, resume_id="perf_test")
    duration = time.time() - start_time
    
    assert duration < 5.0  # SLA limit
    assert feature_set.resume_id == "perf_test"


def test_feature_extractor_experience_none_and_warning(mock_nlp_model, caplog):
    """Test that unparseable experience returns None and logs a warning."""
    extractor = FeatureExtractor(mock_nlp_model, skills_taxonomy_path=None)
    
    text = "this is a resume without any date ranges or work durations."
    
    with caplog.at_level(logging.WARNING):
        feature_set = extractor.extract(text, resume_id="warn_test")
        
    assert feature_set.years_experience is None
    # Check warning log was emitted
    assert "Cannot determine years of experience for resume 'warn_test'" in caplog.text


def test_feature_extractor_experience_parsing_calculation(mock_nlp_model):
    """Test standard experience parsing calculations."""
    extractor = FeatureExtractor(mock_nlp_model, skills_taxonomy_path=None)
    
    # 2015-2018 is 3 years, 2020-2022 is 2 years. Total: 5 years
    text = "worked at alpha corp from 2015-2018. then worked at beta corp from 2020 to 2022."
    
    feature_set = extractor.extract(text, resume_id="experience_test")
    assert feature_set.years_experience == 5
