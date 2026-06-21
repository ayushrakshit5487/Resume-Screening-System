"""Unit tests for domain detection and DomainConfig loading."""

import pytest
from src.pipeline.domain_detector import (
    detect_domain,
    detect_domain_with_confidence,
    resolve_domain_config,
)
from src.config import get_domain_config
from src.models.domain_config import DomainConfig


# ── detect_domain ─────────────────────────────────────────────────────────────

class TestDetectDomain:

    def test_detects_tech_from_keywords(self):
        text = "Python developer with AWS Docker Kubernetes and React experience"
        assert detect_domain(text) == "tech"

    def test_detects_healthcare_from_keywords(self):
        text = "Registered nurse with 5 years EMR HIPAA and clinical trials experience"
        assert detect_domain(text) == "healthcare"

    def test_detects_finance_from_keywords(self):
        text = "CFA charterholder with AML risk management Bloomberg and financial modeling"
        assert detect_domain(text) == "finance"

    def test_detects_legal_from_keywords(self):
        text = "Attorney specializing in litigation contract law and due diligence westlaw"
        assert detect_domain(text) == "legal"

    def test_returns_default_on_empty_string(self):
        result = detect_domain("")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_returns_default_on_whitespace_only(self):
        result = detect_domain("   ")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_returns_default_on_no_signal(self):
        text = "This resume has absolutely no domain specific keywords at all"
        result = detect_domain(text)
        assert isinstance(result, str)

    def test_case_insensitive_detection(self):
        text = "PYTHON DEVELOPER WITH AWS AND DOCKER EXPERIENCE"
        assert detect_domain(text) == "tech"

    def test_stronger_signal_wins(self):
        # More healthcare keywords than tech keywords
        text = (
            "nurse hipaa emr fhir icd-10 clinical trials patient care "
            "medical coding epic cerner python"
        )
        assert detect_domain(text) == "healthcare"


# ── detect_domain_with_confidence ────────────────────────────────────────────

class TestDetectDomainWithConfidence:

    def test_returns_tuple(self):
        text = "Python developer with AWS and Docker"
        result = detect_domain_with_confidence(text)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_confidence_between_0_and_1(self):
        text = "Nurse with HIPAA EMR and clinical experience"
        domain, confidence = detect_domain_with_confidence(text)
        assert 0.0 <= confidence <= 1.0

    def test_confidence_is_zero_on_empty(self):
        domain, confidence = detect_domain_with_confidence("")
        assert confidence == 0.0

    def test_high_confidence_on_strong_signal(self):
        # Resume with only healthcare terms — confidence should be high
        text = (
            "nurse hipaa emr fhir icd-10 cpt clinical nursing "
            "pharmacology patient care medical coding epic meditech"
        )
        domain, confidence = detect_domain_with_confidence(text)
        assert domain == "healthcare"
        assert confidence >= 0.5

    def test_domain_matches_detect_domain(self):
        text = "CFA AML KYC IFRS Basel financial modeling portfolio"
        domain1 = detect_domain(text)
        domain2, _ = detect_domain_with_confidence(text)
        assert domain1 == domain2


# ── resolve_domain_config ─────────────────────────────────────────────────────

class TestResolveDomainConfig:

    def test_returns_domain_config_instance(self):
        text = "Python AWS Docker Kubernetes"
        result = resolve_domain_config(text)
        assert isinstance(result, DomainConfig)

    def test_explicit_domain_id_overrides_detection(self):
        # Text looks like tech but we force healthcare
        text = "Python developer with AWS and Docker"
        result = resolve_domain_config(text, domain_id="healthcare")
        assert result.domain_id == "healthcare"

    def test_auto_detects_when_no_domain_id(self):
        text = "Registered nurse HIPAA EMR clinical hospital patient"
        result = resolve_domain_config(text)
        assert result.domain_id == "healthcare"

    def test_resolved_config_has_correct_taxonomy(self):
        text = "CFA AML Bloomberg financial modeling"
        result = resolve_domain_config(text)
        assert result.domain_id == "finance"
        assert "cfa" in result.skill_taxonomy or "aml" in result.skill_taxonomy

    def test_resolved_config_has_valid_weights(self):
        text = "Python developer AWS Docker"
        result = resolve_domain_config(text)
        total = sum(result.scoring_weights)
        assert 0.99 <= total <= 1.01


# ── get_domain_config ─────────────────────────────────────────────────────────

class TestGetDomainConfig:

    def test_loads_tech_config(self):
        cfg = get_domain_config("tech")
        assert cfg.domain_id == "tech"
        assert "python" in cfg.skill_taxonomy
        assert cfg.scoring_weights == (0.6, 0.3, 0.1)

    def test_loads_healthcare_config(self):
        cfg = get_domain_config("healthcare")
        assert cfg.domain_id == "healthcare"
        assert "hipaa" in cfg.skill_taxonomy
        assert cfg.scoring_weights == (0.5, 0.4, 0.1)

    def test_loads_finance_config(self):
        cfg = get_domain_config("finance")
        assert cfg.domain_id == "finance"
        assert "cfa" in cfg.skill_taxonomy
        assert cfg.scoring_weights == (0.5, 0.35, 0.15)

    def test_loads_legal_config(self):
        cfg = get_domain_config("legal")
        assert cfg.domain_id == "legal"
        assert "litigation" in cfg.skill_taxonomy

    def test_loads_default_config(self):
        cfg = get_domain_config()
        assert cfg.domain_id == "tech"

    def test_raises_on_unknown_domain(self):
        with pytest.raises(ValueError):
            get_domain_config("unknown_domain_xyz")

    def test_weights_sum_to_one(self):
        for domain in ["tech", "healthcare", "finance", "legal"]:
            cfg = get_domain_config(domain)
            total = sum(cfg.scoring_weights)
            assert 0.99 <= total <= 1.01, f"{domain} weights do not sum to 1.0"

    def test_skill_taxonomy_is_lowercased(self):
        for domain in ["tech", "healthcare", "finance", "legal"]:
            cfg = get_domain_config(domain)
            for skill in cfg.skill_taxonomy:
                assert skill == skill.lower(), f"Skill '{skill}' is not lowercase"

    def test_embedding_model_is_string(self):
        for domain in ["tech", "healthcare", "finance", "legal"]:
            cfg = get_domain_config(domain)
            assert isinstance(cfg.embedding_model, str)
            assert len(cfg.embedding_model) > 0