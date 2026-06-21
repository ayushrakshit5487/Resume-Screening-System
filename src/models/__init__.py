"""Package init for src.models.

Re-exports all public symbols from the original flat ``src/models.py`` module
(now accessible as ``src.models._legacy``) **and** from the new
``src.models.domain_models`` module so that existing imports such as

    from src.models import FeatureSet, JobRole

continue to work without modification, while new domain-specific models are
also reachable from the same namespace:

    from src.models import DomainTaxonomy, ScoringConfiguration
"""

# ---------------------------------------------------------------------------
# Legacy models (originally in src/models.py)
# Re-imported here so ``from src.models import X`` still resolves correctly.
# ---------------------------------------------------------------------------
from src.models._legacy import (  # noqa: F401
    ParsedResume,
    FeatureSet,
    JobRole,
    Recommendation,
    TrainingExample,
    TrainingDataset,
    TrainingSummary,
    EvaluationReport,
    PipelineError,
    PipelineResult,
    BatchReport,
    JobRoleCreateRequest,
    JobRoleCreateResponse,
    RecommendationRequest,
    RecommendationResponse,
    ModelTrainRequest,
)
from src.models.domain_config import DomainConfig

# ---------------------------------------------------------------------------
# New domain-specific models
# ---------------------------------------------------------------------------
from src.models.domain_models import (  # noqa: F401
    DomainTaxonomy,
    ScoringConfiguration,
    DomainDetectionResult,
    CareerPathRecommendation,
    CertificationAnalysis,
    SkillGap,
    EmergingSkill,
    TalentAvailability,
    WorkforceInsights,
)

__all__ = [
    # Legacy
    "ParsedResume",
    "FeatureSet",
    "JobRole",
    "Recommendation",
    "TrainingExample",
    "TrainingDataset",
    "TrainingSummary",
    "EvaluationReport",
    "PipelineError",
    "PipelineResult",
    "BatchReport",
    "JobRoleCreateRequest",
    "JobRoleCreateResponse",
    "RecommendationRequest",
    "RecommendationResponse",
    "ModelTrainRequest",
    # Domain-specific
    "DomainTaxonomy",
    "ScoringConfiguration",
    "DomainDetectionResult",
    "CareerPathRecommendation",
    "CertificationAnalysis",
    "SkillGap",
    "EmergingSkill",
    "TalentAvailability",
    "WorkforceInsights",
]
