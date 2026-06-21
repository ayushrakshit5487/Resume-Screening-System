"""Candidate-to-role match scoring algorithms.

Provides helper functions to calculate:
1. Cosine similarity between embedding vectors.
2. Jaccard similarity between candidate skills and required skills.
3. Experience alignment scoring based on years of work experience.
4. Combined hybrid match score — domain-aware weights via DomainConfig.
"""

from typing import List, Optional
from src.models.domain_config import DomainConfig


# ── Default weights used when no DomainConfig is provided ────────────────────
# Keeps full backward compatibility with existing code that calls compute_match_score
# without a domain_config argument.

DEFAULT_SEMANTIC_WEIGHT   = 0.6
DEFAULT_SKILL_WEIGHT      = 0.3
DEFAULT_EXPERIENCE_WEIGHT = 0.1


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Calculate the cosine similarity between two float vectors.

    Assumes the vectors are already L2-normalized. Thus, cosine similarity is
    the dot product.

    Args:
        v1: First vector.
        v2: Second vector.

    Returns:
        float: Cosine similarity in range [-1.0, 1.0] (usually [0.0, 1.0] for embeddings).
    """
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0

    dot_product = sum(a * b for a, b in zip(v1, v2))
    return float(dot_product)


def jaccard_similarity(set1: List[str], set2: List[str]) -> float:
    """Calculate the Jaccard similarity index between two lists of skills.

    Defined as: |set1 ∩ set2| / |set1 ∪ set2|.

    Args:
        set1: First list of skills.
        set2: Second list of skills.

    Returns:
        float: Jaccard similarity in range [0.0, 1.0].
    """
    s1 = {s.lower().strip() for s in set1 if s.strip()}
    s2 = {s.lower().strip() for s in set2 if s.strip()}

    if not s1 and not s2:
        return 1.0

    intersection = s1 & s2
    union = s1 | s2

    if not union:
        return 0.0

    return len(intersection) / len(union)


def experience_alignment(resume_years: Optional[int], job_min_years: int) -> float:
    """Calculate alignment score for years of experience.

    If resume_years meets or exceeds job_min_years, returns 1.0.
    Otherwise, returns a proportional fraction.

    Args:
        resume_years: Candidate's years of experience (can be None).
        job_min_years: Minimum years of experience required for job role.

    Returns:
        float: Alignment score in range [0.0, 1.0].
    """
    if job_min_years <= 0:
        return 1.0

    if resume_years is None:
        return 0.0

    if resume_years >= job_min_years:
        return 1.0

    return float(resume_years / job_min_years)


def compute_match_score(
    resume_embedding: List[float],
    job_embedding: List[float],
    resume_skills: List[str],
    job_required_skills: List[str],
    resume_years: Optional[int],
    job_min_years: int,
    domain_config: Optional[DomainConfig] = None,
) -> float:
    """Compute the combined hybrid candidate-to-role match score.

    When domain_config is provided, scoring weights are loaded from it.
    When domain_config is None, falls back to default weights (0.6 / 0.3 / 0.1)
    so all existing callers continue to work without any changes.

    Formula:
      match_score = w_semantic   * cosine_similarity(resume_embedding, job_embedding)
                  + w_skills     * jaccard(resume_skills, job_required_skills)
                  + w_experience * experience_alignment(resume_years, job_min_years)

    The score is clipped to the closed interval [0.0, 1.0].

    Args:
        resume_embedding:   Dense embedding list of resume text.
        job_embedding:      Dense embedding list of job description.
        resume_skills:      Extracted candidate skills.
        job_required_skills: Required skills listed in job role.
        resume_years:       Parsed candidate years of experience.
        job_min_years:      Min years required for job.
        domain_config:      Optional DomainConfig carrying domain-specific weights.

    Returns:
        float: Match score bounded to [0.0, 1.0].
    """
    # Resolve weights — domain-aware if config provided, default otherwise
    if domain_config is not None:
        w_semantic   = domain_config.semantic_weight
        w_skills     = domain_config.skill_weight
        w_experience = domain_config.experience_weight
    else:
        w_semantic   = DEFAULT_SEMANTIC_WEIGHT
        w_skills     = DEFAULT_SKILL_WEIGHT
        w_experience = DEFAULT_EXPERIENCE_WEIGHT

    # 1. Cosine similarity — clip negatives to 0
    cos_sim = cosine_similarity(resume_embedding, job_embedding)
    cos_sim = max(0.0, min(1.0, cos_sim))

    # 2. Skill Jaccard similarity
    skill_sim = jaccard_similarity(resume_skills, job_required_skills)

    # 3. Experience alignment
    exp_align = experience_alignment(resume_years, job_min_years)

    # 4. Combined weighted score
    score = (w_semantic * cos_sim) + (w_skills * skill_sim) + (w_experience * exp_align)

    # Final safety clip
    return max(0.0, min(1.0, score))