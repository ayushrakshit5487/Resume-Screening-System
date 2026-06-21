"""Configuration loader module for the AI-Powered Resume Screening System.

Loads config settings from `config.yaml` and maps them to Pydantic models.
"""
from src.models.domain_config import DomainConfig
from pathlib import Path
from typing import List, Optional
import yaml
from pydantic import BaseModel, Field


class ModelConfig(BaseModel):
    """Configuration settings for NLP models."""

    backend: str = "huggingface"
    embedding_model: str = "all-MiniLM-L6-v2"
    spacy_model: str = "en_core_web_sm"
    output_dir: str = "models/"


class PipelineConfig(BaseModel):
    """Configuration settings for the resume ingestion pipeline."""

    max_file_size_mb: int = 10
    skills_taxonomy_path: str = "data/skills_taxonomy.json"


class CleanerConfig(BaseModel):
    """Configuration settings for the text cleaner."""

    language: str = "en"
    allowlist: List[str] = Field(default_factory=list)


class ScoringWeightsConfig(BaseModel):
    semantic: float
    skills: float
    experience: float


class SingleDomainConfig(BaseModel):
    embedding_model: str
    scoring_weights: ScoringWeightsConfig
    skill_taxonomy: List[str]


class DomainsConfig(BaseModel):
    default: str
    tech: SingleDomainConfig
    healthcare: SingleDomainConfig
    finance: SingleDomainConfig
    legal: SingleDomainConfig

class RecommenderConfig(BaseModel):
    """Configuration settings for recommendations matching."""

    top_n: int = 10


class EvaluatorConfig(BaseModel):
    """Configuration settings for model evaluator."""

    f1_threshold: float = 0.70
    k_folds: int = 5


class StorageConfig(BaseModel):
    """Configuration settings for storage layer."""

    jobs_db_path: str = "data/jobs.db"
    resumes_dir: str = "data/resumes/"


class AppConfig(BaseModel):
    """Root application configuration model."""

    model: ModelConfig = Field(default_factory=ModelConfig)
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    cleaner: CleanerConfig = Field(default_factory=CleanerConfig)
    recommender: RecommenderConfig = Field(default_factory=RecommenderConfig)
    evaluator: EvaluatorConfig = Field(default_factory=EvaluatorConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    domains: DomainsConfig = Field(default_factory=DomainsConfig)

def load_config(config_path: Optional[str] = None) -> AppConfig:
    """Load configuration from a YAML file.

    Args:
        config_path: Path to the yaml config file. If None, search in default path.

    Returns:
        AppConfig: Typed and validated configuration object.
    """
    if config_path is None:
        # Check standard location in current directory
        config_path = "config.yaml"

    path = Path(config_path)
    if not path.exists():
        # Fallback to default values if config file is not found
        return AppConfig()

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return AppConfig.model_validate(data)







def get_domain_config(domain_id: str | None = None) -> DomainConfig:
    config = load_config()

    resolved_id = domain_id or config.domains.default

    domain_map = {
        "tech":       config.domains.tech,
        "healthcare": config.domains.healthcare,
        "finance":    config.domains.finance,
        "legal":      config.domains.legal,
    }

    if resolved_id not in domain_map:
        raise ValueError(
            f"Domain '{resolved_id}' not found. "
            f"Available: {list(domain_map.keys())}"
        )

    d = domain_map[resolved_id]

    return DomainConfig(
        domain_id=resolved_id,
        embedding_model=d.embedding_model,
        skill_taxonomy=list(d.skill_taxonomy),
        scoring_weights=(
            d.scoring_weights.semantic,
            d.scoring_weights.skills,
            d.scoring_weights.experience,
        ),
    )