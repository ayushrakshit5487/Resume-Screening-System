"""Candidate-to-role recommender system.

Exposes the Recommender service to generate ranked job recommendations for a
candidate, with high-performance FAISS indexing and template-based rationales.
"""

from typing import List, Optional

from src.config import get_domain_config
from src.models import FeatureSet, Recommendation
from src.models.domain_config import DomainConfig
from src.storage.faiss_index import FAISSIndex
from src.storage.job_store import JobRoleStore
from src.matching.scoring import compute_match_score

# Minimum number of same-domain jobs required before domain filtering is applied.
# If fewer than this exist, fall back to scoring all jobs regardless of domain.
MIN_DOMAIN_JOBS = 5


class Recommender:
    """Service to recommend job roles for candidate resumes."""

    def __init__(self, job_store: JobRoleStore, faiss_index: FAISSIndex):
        """Initialize the Recommender.

        Args:
            job_store:   SQLiteJobRoleStore repository.
            faiss_index: FAISSIndex query system.
        """
        self.job_store = job_store
        self.faiss_index = faiss_index

    def recommend(
        self,
        feature_set: FeatureSet,
        top_n: int = 10,
        domain_config: Optional[DomainConfig] = None,
    ) -> List[Recommendation]:
        """Generate ranked job recommendations based on hybrid matching score.

        Domain-aware flow:
          1. Load all jobs from the store.
          2. Filter to same-domain jobs using feature_set.domain_id.
          3. If fewer than MIN_DOMAIN_JOBS same-domain jobs exist, fall back to
             scoring all jobs (cross-domain fallback).
          4. Score each job using domain-specific weights from domain_config.
          5. If domain_config is None, resolve it from feature_set.domain_id.
             If domain_id is also None, use default weights (full backward compat).

        Uses direct catalog scoring for <= 1,000 jobs, FAISS pre-filter for larger.

        Args:
            feature_set:  Extracted candidate features including embedding and skills.
            top_n:        Number of recommendations to return.
            domain_config: Optional DomainConfig carrying domain-specific weights.
                           Auto-resolved from feature_set.domain_id if not provided.

        Returns:
            List[Recommendation]: Sorted list of recommendations.
        """
        # Load all jobs
        all_jobs = self.job_store.list_all()
        if not all_jobs:
            return []

        # ── Resolve domain config ─────────────────────────────────────────────
        # Priority: explicit argument → feature_set.domain_id → None (default weights)
        if domain_config is None and feature_set.domain_id:
            try:
                domain_config = get_domain_config(feature_set.domain_id)
            except ValueError:
                domain_config = None

        # ── Domain filtering ──────────────────────────────────────────────────
        # Filter jobs to same domain as the resume.
        # Fall back to all jobs if not enough same-domain jobs exist.
        if feature_set.domain_id:
            domain_jobs = [
                j for j in all_jobs
                if (j.domain_id or j.domain) == feature_set.domain_id
            ]
            jobs_to_score = domain_jobs if len(domain_jobs) >= MIN_DOMAIN_JOBS else all_jobs

            if len(domain_jobs) < MIN_DOMAIN_JOBS:
                # Cross-domain fallback — domain_config weights still applied
                pass
        else:
            # No domain detected — score everything
            jobs_to_score = all_jobs

        # ── FAISS pre-filter for large catalogs ───────────────────────────────
        if len(jobs_to_score) > 1000:
            top_job_ids = self.faiss_index.search(feature_set.embedding, top_k=500)
            id_set = set(top_job_ids)
            jobs_to_score = [j for j in jobs_to_score if j.job_id in id_set]

        # ── Score each job ────────────────────────────────────────────────────
        recommendations = []
        candidate_skills_lower = {s.lower().strip() for s in feature_set.skills}

        for job in jobs_to_score:
            if job.embedding is None:
                continue

            score = compute_match_score(
                resume_embedding=feature_set.embedding,
                job_embedding=job.embedding,
                resume_skills=feature_set.skills,
                job_required_skills=job.required_skills,
                resume_years=feature_set.years_experience,
                job_min_years=job.min_years_experience,
                domain_config=domain_config,        # ← domain-aware weights
            )

            # ── Build rationale ───────────────────────────────────────────────
            matched_skills = [
                s for s in job.required_skills
                if s.lower().strip() in candidate_skills_lower
            ]

            strength = (
                "Strong match" if score >= 0.8
                else "Moderate match" if score >= 0.5
                else "Weak match"
            )

            if matched_skills:
                skills_str = ", ".join(matched_skills[:5])
                if len(matched_skills) > 5:
                    skills_str += ", etc."
                skills_part = f"on skills: {skills_str}"
            else:
                skills_part = "with no matching required skills"

            years = feature_set.years_experience
            min_years = job.min_years_experience
            if years is None:
                exp_part = f"Experience unverified (requires {min_years} yrs)."
            elif years >= min_years:
                exp_part = f"Experience ({years} yrs) meets minimum requirement ({min_years} yrs)."
            else:
                exp_part = f"Experience ({years} yrs) is below minimum requirement ({min_years} yrs)."

            # Include domain info in rationale if cross-domain fallback was used
            domain_note = ""
            if feature_set.domain_id and (j_domain := (job.domain_id or job.domain)):
                if j_domain != feature_set.domain_id:
                    domain_note = f" [Cross-domain match: {j_domain}]"

            rationale = f"{strength} {skills_part}. {exp_part}{domain_note}"

            recommendations.append(
                Recommendation(
                    job_role_id=job.job_id,
                    title=job.title,
                    match_score=round(score, 4),
                    matched_skills=matched_skills,
                    rationale=rationale,
                )
            )

        # Sort by score descending, title alphabetically for determinism
        recommendations.sort(key=lambda r: (-r.match_score, r.title))

        return recommendations[:top_n]