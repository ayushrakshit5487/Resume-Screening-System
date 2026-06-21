"""Shared data models for the AI-Powered Resume Screening System.

Defines all core data transfer objects (DTOs) and request/response models
validated using Pydantic.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


class ParsedResume(BaseModel):
    """Raw resume parser extraction results."""

    file_name: str
    raw_text: str
    sections: Dict[str, str] = Field(default_factory=dict)
    file_size_bytes: int


class FeatureSet(BaseModel):
    """Cleaned and processed feature representations of a candidate resume."""

    resume_id: str
    embedding: List[float] = Field(default_factory=list)
    entities: Dict[str, List[str]] = Field(default_factory=dict)
    skills: List[str] = Field(default_factory=list)
    years_experience: Optional[int] = None
    domain: Optional[str] = None
    domain_id: Optional[str] = None
    certifications: List[str] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    licenses: List[str] = Field(default_factory=list)
    publications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)


class JobRole(BaseModel):
    """A defined job position structure."""

    job_id: str
    title: str
    description: str
    required_skills: List[str] = Field(default_factory=list)
    min_years_experience: int
    embedding: Optional[List[float]] = None
    created_at: str
    updated_at: str
    domain: Optional[str] = None
    domain_id: Optional[str] = None
    required_certifications: List[str] = Field(default_factory=list)
    required_education: List[str] = Field(default_factory=list)
    required_tools: List[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    """Recommendation result details matching a candidate with a specific job."""

    job_role_id: str
    title: str
    match_score: float
    matched_skills: List[str] = Field(default_factory=list)
    rationale: str


class TrainingExample(BaseModel):
    """A single training record consisting of resume text and associated job relevance."""

    resume_text: str
    job_role_id: str
    relevance_label: float = Field(..., ge=0.0, le=1.0)
    domain_id: Optional[str] = None


class TrainingDataset(BaseModel):
    """Dataset format expected for model training."""

    examples: List[TrainingExample]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TrainingSummary(BaseModel):
    """Output summary emitted when an NLP model completes training."""

    model_id: str
    backend: str
    loss_curve: List[float] = Field(default_factory=list)
    final_loss: float
    duration_seconds: float
    training_examples: int


class EvaluationReport(BaseModel):
    """Evaluation metrics detailing performance of an NLP model."""

    model_id: str
    timestamp: str
    precision: float
    recall: float
    f1_score: float
    mrr: float
    k_fold_scores: Optional[List[float]] = None
    below_threshold: bool = False


class PipelineError(BaseModel):
    """Error information collected if any pipeline stage fails."""

    stage: str
    reason: str
    file_name: str


class PipelineResult(BaseModel):
    """Result of running a single resume file through the sequential pipeline."""

    resume_id: str
    feature_set: Optional[FeatureSet] = None
    error: Optional[PipelineError] = None


class BatchReport(BaseModel):
    """Overall report generated from batch processing of resumes."""

    total_submitted: int
    successful: int
    failed: int
    failures: List[PipelineError] = Field(default_factory=list)
    total_duration_seconds: float


# API Request / Response Models

class JobRoleCreateRequest(BaseModel):
    """API request model for job role creation."""

    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    required_skills: List[str] = Field(..., min_length=1)
    min_years_experience: int = Field(..., ge=0)
    domain: Optional[str] = None
    domain_id: Optional[str] = None
    required_certifications: List[str] = Field(default_factory=list)
    required_education: List[str] = Field(default_factory=list)


class JobRoleCreateResponse(BaseModel):
    """API response model for job role creation."""

    job_id: str
    message: str


class RecommendationRequest(BaseModel):
    """API request model for retrieving job matches."""

    resume_id: str
    top_n: int = Field(10, ge=1)


class RecommendationResponse(BaseModel):
    """API response model for job recommendations."""

    resume_id: str
    recommendations: List[Recommendation]
    processing_time_seconds: float


class ModelTrainRequest(BaseModel):
    """API request model to start training."""

    dataset_path: str
    backend: str = Field(..., pattern="^(huggingface|spacy)$")
    epochs: int = Field(10, ge=1)
    output_dir: str = "models/"