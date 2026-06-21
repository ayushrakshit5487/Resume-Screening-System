"""Domain-specific Pydantic models for the Multi-Domain AI Recruitment Platform.

Extends the base models in src/models/_legacy.py with domain-aware schemas for
taxonomy management, configurable scoring, domain detection, career path analysis,
certification gap analysis, and workforce analytics.

Requirements: 1.5, 4.5, 5.2, 6.5, 7.1, 7.2, 19.3, 25.1, 25.2
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# Domain taxonomy (Requirements 3.2, 25.1)
# ---------------------------------------------------------------------------

class DomainTaxonomy(BaseModel):
    """Domain-specific knowledge representation loaded from YAML/JSON files.

    Used by TaxonomyLoader to provide skills, certifications, tools, and
    detection keywords for a given professional domain.

    Schema version is included so the plugin architecture can validate files
    against the correct schema generation (Requirement 25.1, 25.2).
    """

    domain: str
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    education_requirements: List[str] = Field(default_factory=list)

    # JSON Schema version for validation (Requirement 25.1)
    schema_version: str = "1.0"


# ---------------------------------------------------------------------------
# Scoring configuration (Requirements 5.2, 5.5, 25.2)
# ---------------------------------------------------------------------------

class ScoringConfiguration(BaseModel):
    """Domain-specific scoring weights used by the Recommender.

    All seven weights must sum to 1.0 (±0.01 floating-point tolerance).
    Call validate_weights() explicitly, or it is called automatically on
    construction via the model validator.

    Default values reproduce the existing Computer Science scoring profile so
    existing behaviour is preserved (Requirement 19.5).
    """

    semantic_similarity_weight: float = Field(default=0.4, ge=0.0, le=1.0)
    skill_match_weight: float = Field(default=0.25, ge=0.0, le=1.0)
    certification_match_weight: float = Field(default=0.1, ge=0.0, le=1.0)
    experience_alignment_weight: float = Field(default=0.1, ge=0.0, le=1.0)
    education_match_weight: float = Field(default=0.05, ge=0.0, le=1.0)
    tool_match_weight: float = Field(default=0.05, ge=0.0, le=1.0)
    publication_count_weight: float = Field(default=0.05, ge=0.0, le=1.0)

    @property
    def total_weight(self) -> float:
        """Return the sum of all seven weight fields."""
        return (
            self.semantic_similarity_weight
            + self.skill_match_weight
            + self.certification_match_weight
            + self.experience_alignment_weight
            + self.education_match_weight
            + self.tool_match_weight
            + self.publication_count_weight
        )

    def validate_weights(self) -> None:
        """Raise ValueError if the seven weights do not sum to 1.0 ± 0.01.

        Raises:
            ValueError: When abs(total_weight - 1.0) > 0.01.
        """
        total = self.total_weight
        if abs(total - 1.0) > 0.01:
            raise ValueError(
                f"ScoringConfiguration weights must sum to 1.0 (±0.01), "
                f"got {total:.6f}."
            )

    @model_validator(mode="after")
    def _auto_validate_weights(self) -> "ScoringConfiguration":
        """Validate weights automatically on model construction."""
        self.validate_weights()
        return self


# ---------------------------------------------------------------------------
# Domain detection result (Requirements 1.1–1.4, 21.2)
# ---------------------------------------------------------------------------

class DomainDetectionResult(BaseModel):
    """Result returned by DomainDetector.detect().

    Attributes:
        domain: Assigned professional domain (e.g. "computer_science").
        confidence: Confidence score in [0.0, 1.0] (Requirement 21.2).
        candidates: Top candidate domains with their scores, for debugging
                    (Requirement 21.4).  Each item is a dict like
                    {"domain": "finance", "score": 0.42}.
        matched_keywords: Keywords from the winning domain taxonomy that were
                          found in the input text.
    """

    domain: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    candidates: List[Dict] = Field(default_factory=list)
    matched_keywords: List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Career path models (Requirements 9.2, 9.3, 9.4, 15.3)
# ---------------------------------------------------------------------------

class CareerPathRecommendation(BaseModel):
    """A single career progression suggestion from CareerPathEngine.

    Attributes:
        role_title: Title of the suggested next role.
        domain: Professional domain of the suggested role.
        match_score: How well the candidate fits the suggested role (0–1).
        required_additional_skills: Skills the candidate still needs.
        estimated_readiness_months: Estimated months to reach readiness.
        current_level: Candidate's current career level (integer).
        target_level: Target career level for this suggestion.
    """

    role_title: str
    domain: str
    match_score: float = Field(..., ge=0.0, le=1.0)
    required_additional_skills: List[str] = Field(default_factory=list)
    estimated_readiness_months: int = Field(..., ge=0)
    current_level: int = Field(..., ge=1)
    target_level: int = Field(..., ge=1)


# ---------------------------------------------------------------------------
# Certification analysis (Requirements 10.2–10.5, 16.3)
# ---------------------------------------------------------------------------

class CertificationAnalysis(BaseModel):
    """Result of CertificationAnalyzer.analyze().

    Attributes:
        obtained_certifications: Certifications the candidate already holds.
        missing_required_certifications: Certifications required by the job
            that the candidate does not yet have.
        recommended_certifications: Domain-relevant certifications the
            candidate does not hold but are not strictly required.
        certification_links: Mapping of certification name to provider URL
            for external links in the UI (Requirement 10.5).
    """

    obtained_certifications: List[str] = Field(default_factory=list)
    missing_required_certifications: List[str] = Field(default_factory=list)
    recommended_certifications: List[str] = Field(default_factory=list)
    certification_links: Dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Workforce insights models (Requirements 11.2–11.6, 17.3)
# ---------------------------------------------------------------------------

class SkillGap(BaseModel):
    """Supply-demand analytics for a single skill.

    Attributes:
        skill: Name of the skill.
        demand_count: Number of job roles requiring this skill.
        supply_count: Number of candidates possessing this skill.
        gap_ratio: demand_count / max(supply_count, 1) — higher means scarcer.
    """

    skill: str
    demand_count: int = Field(..., ge=0)
    supply_count: int = Field(..., ge=0)
    gap_ratio: float = Field(..., ge=0.0)


class EmergingSkill(BaseModel):
    """A skill appearing in recently posted jobs but rare in the candidate pool.

    Attributes:
        skill: Name of the emerging skill.
        recent_job_count: How many recent job postings require this skill.
        candidate_count: How many candidates in the pool have this skill.
        first_seen_days_ago: Approximate number of days since first observed
            in job postings.
    """

    skill: str
    recent_job_count: int = Field(..., ge=0)
    candidate_count: int = Field(..., ge=0)
    first_seen_days_ago: int = Field(..., ge=0)


class TalentAvailability(BaseModel):
    """Domain-level talent availability metrics."""

    domain: str
    candidate_count: int = Field(..., ge=0)
    job_count: int = Field(..., ge=0)
    average_match_score: float = Field(default=0.0, ge=0.0, le=1.0)
    top_skills: List[str] = Field(default_factory=list)


class WorkforceInsights(BaseModel):
    """Aggregated workforce analytics returned by WorkforceInsightsEngine.

    Combines skill gap data, emerging skill data, and talent availability
    metrics into a single response object for the API and UI.
    """

    skill_gaps: List[SkillGap] = Field(
        default_factory=list,
        description="Skills sorted by gap_ratio descending.",
    )
    emerging_skills: List[EmergingSkill] = Field(
        default_factory=list,
        description="Recently demanded skills rare in the current candidate pool.",
    )
    talent_availability: Dict[str, TalentAvailability] = Field(
        default_factory=dict,
        description="Domain name to TalentAvailability metrics.",
    )
