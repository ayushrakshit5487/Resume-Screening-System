"""NLP engine: text cleaning, TF-IDF vectorization, cosine similarity,
skill extraction, and keyword highlighting.

Uses NLTK for preprocessing and Scikit-learn for TF-IDF + cosine similarity.
spaCy is used optionally for NER-based skill extraction.
"""

import re
import logging
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ── NLTK setup ────────────────────────────────────────────────────────────────

def _ensure_nltk():
    """Download required NLTK data if not already present."""
    import nltk
    for pkg in ["stopwords", "punkt", "punkt_tab", "wordnet", "omw-1.4"]:
        try:
            nltk.data.find(f"corpora/{pkg}" if pkg not in ("punkt", "punkt_tab") else f"tokenizers/{pkg}")
        except LookupError:
            nltk.download(pkg, quiet=True)


def clean_text(text: str) -> str:
    """Clean and normalize resume/job description text.

    Steps:
        1. Lowercase
        2. Remove URLs, emails, phone numbers
        3. Remove special characters (keep alphanumeric + spaces)
        4. Remove extra whitespace
        5. Remove NLTK stopwords
        6. Lemmatize tokens

    Args:
        text: Raw input text.

    Returns:
        Cleaned, normalized string.
    """
    if not text or not text.strip():
        return ""

    _ensure_nltk()
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    from nltk.tokenize import word_tokenize

    # 1. Lowercase
    text = text.lower()

    # 2. Remove URLs, emails, phone numbers
    text = re.sub(r"http\S+|www\S+", " ", text)
    text = re.sub(r"\S+@\S+", " ", text)
    text = re.sub(r"\+?\d[\d\s\-().]{7,}\d", " ", text)

    # 3. Remove special characters
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    # 4. Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()

    # 5 & 6. Tokenize, remove stopwords, lemmatize
    stop_words = set(stopwords.words("english"))
    lemmatizer = WordNetLemmatizer()
    tokens = word_tokenize(text)
    tokens = [
        lemmatizer.lemmatize(t)
        for t in tokens
        if t.isalpha() and t not in stop_words and len(t) > 1
    ]

    return " ".join(tokens)


# ── TF-IDF + Cosine Similarity ────────────────────────────────────────────────

def compute_ats_score(resume_text: str, job_description: str) -> float:
    """Compute ATS match score using TF-IDF vectorization and cosine similarity.

    Args:
        resume_text: Raw or cleaned resume text.
        job_description: Raw or cleaned job description text.

    Returns:
        Float score in [0.0, 1.0] representing match percentage.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    cleaned_resume = clean_text(resume_text)
    cleaned_jd     = clean_text(job_description)

    if not cleaned_resume or not cleaned_jd:
        return 0.0

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True,
    )
    try:
        tfidf_matrix = vectorizer.fit_transform([cleaned_resume, cleaned_jd])
        score = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return round(float(score), 4)
    except Exception as e:
        logger.error(f"TF-IDF scoring failed: {e}")
        return 0.0


def rank_resumes(
    resumes: List[Dict],
    job_description: str,
) -> List[Dict]:
    """Rank a list of resumes against a job description by ATS score.

    Args:
        resumes: List of dicts with keys 'name' and 'text'.
        job_description: Job description text.

    Returns:
        Sorted list of dicts with added 'ats_score' and 'rank' keys.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    if not resumes or not job_description.strip():
        return resumes

    cleaned_jd = clean_text(job_description)
    cleaned_resumes = [clean_text(r["text"]) for r in resumes]

    # Build corpus: JD first, then all resumes
    corpus = [cleaned_jd] + cleaned_resumes

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True,
    )
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus)
        jd_vector = tfidf_matrix[0:1]
        resume_vectors = tfidf_matrix[1:]
        scores = cosine_similarity(jd_vector, resume_vectors)[0]
    except Exception as e:
        logger.error(f"Batch ranking failed: {e}")
        scores = [0.0] * len(resumes)

    ranked = []
    for i, resume in enumerate(resumes):
        ranked.append({**resume, "ats_score": round(float(scores[i]), 4)})

    ranked.sort(key=lambda x: x["ats_score"], reverse=True)
    for rank, item in enumerate(ranked, 1):
        item["rank"] = rank

    return ranked


# ── Skill Extraction ──────────────────────────────────────────────────────────

# Comprehensive built-in skills taxonomy (used when taxonomy file is unavailable)
BUILTIN_SKILLS: List[str] = [
    # Programming languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "kotlin", "swift", "php", "ruby", "scala", "r", "matlab", "bash", "sql",
    # Web frameworks
    "react", "angular", "vue", "next.js", "django", "flask", "fastapi",
    "spring boot", "express", "node.js", "laravel", "rails",
    # Data & ML
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras",
    "xgboost", "lightgbm", "matplotlib", "seaborn", "plotly", "nltk", "spacy",
    "hugging face", "transformers", "mlflow", "airflow",
    # Cloud & DevOps
    "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "ansible",
    "jenkins", "github actions", "ci/cd", "linux", "git",
    # Databases
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "cassandra",
    "elasticsearch", "bigquery", "redshift",
    # Data Engineering
    "apache spark", "kafka", "hadoop", "dbt", "etl",
    # Soft / domain
    "machine learning", "deep learning", "nlp", "computer vision",
    "data analysis", "data visualization", "statistics", "agile", "scrum",
    "rest api", "graphql", "microservices", "system design",
    # Tools
    "tableau", "power bi", "excel", "jira", "confluence", "figma",
]


def load_skills_taxonomy(taxonomy_path: str = "data/skills_taxonomy.json") -> List[str]:
    """Load skills from taxonomy JSON file, falling back to built-in list.

    Args:
        taxonomy_path: Path to skills_taxonomy.json.

    Returns:
        List of skill strings (lowercase).
    """
    import json
    from pathlib import Path
    path = Path(taxonomy_path)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            skills = data.get("skills", [])
            if skills:
                return [s.lower() for s in skills]
        except Exception:
            pass
    return BUILTIN_SKILLS


def extract_skills(text: str, taxonomy_path: str = "data/skills_taxonomy.json") -> List[str]:
    """Extract skills from resume/JD text by matching against the skills taxonomy.

    Uses multi-word phrase matching (case-insensitive).

    Args:
        text: Input text (resume or job description).
        taxonomy_path: Path to skills taxonomy JSON.

    Returns:
        Sorted list of matched skill strings (original casing from taxonomy).
    """
    if not text:
        return []

    taxonomy = load_skills_taxonomy(taxonomy_path)
    text_lower = text.lower()
    found: List[str] = []

    for skill in taxonomy:
        # Use word-boundary matching for single words, substring for phrases
        if " " in skill:
            if skill in text_lower:
                found.append(skill)
        else:
            pattern = r"\b" + re.escape(skill) + r"\b"
            if re.search(pattern, text_lower):
                found.append(skill)

    # Deduplicate preserving order
    seen: Set[str] = set()
    unique: List[str] = []
    for s in found:
        if s not in seen:
            seen.add(s)
            unique.append(s)

    return sorted(unique)


def skill_gap_analysis(
    resume_skills: List[str],
    jd_skills: List[str],
) -> Dict[str, List[str]]:
    """Compute skill gap between candidate skills and job requirements.

    Args:
        resume_skills: Skills extracted from resume.
        jd_skills: Skills extracted from job description.

    Returns:
        Dict with keys 'matched', 'missing', 'extra'.
    """
    resume_set = {s.lower() for s in resume_skills}
    jd_set     = {s.lower() for s in jd_skills}

    matched = sorted(resume_set & jd_set)
    missing = sorted(jd_set - resume_set)
    extra   = sorted(resume_set - jd_set)

    return {"matched": matched, "missing": missing, "extra": extra}


# ── Keyword Highlighting ──────────────────────────────────────────────────────

def highlight_keywords(text: str, keywords: List[str]) -> str:
    """Wrap matched keywords in HTML <mark> tags for Streamlit rendering.

    Args:
        text: Plain text to highlight.
        keywords: List of keywords/phrases to highlight.

    Returns:
        HTML string with matched keywords wrapped in <mark> tags.
    """
    if not text or not keywords:
        return text

    # Sort by length descending so longer phrases match first
    sorted_kw = sorted(keywords, key=len, reverse=True)

    for kw in sorted_kw:
        pattern = re.compile(r"(?i)\b" + re.escape(kw) + r"\b")
        text = pattern.sub(
            lambda m: f'<mark style="background:#ffd700;border-radius:3px;padding:1px 3px">'
                      f'{m.group()}</mark>',
            text,
        )
    return text


# ── Job Role Recommendation ───────────────────────────────────────────────────

JOB_ROLE_PROFILES: Dict[str, List[str]] = {
    "Python Backend Engineer":    ["python", "django", "fastapi", "flask", "postgresql", "rest api", "docker"],
    "Data Scientist":             ["python", "machine learning", "pandas", "numpy", "scikit-learn", "tensorflow", "statistics"],
    "Machine Learning Engineer":  ["python", "pytorch", "tensorflow", "mlflow", "docker", "aws", "deep learning"],
    "DevOps Engineer":            ["docker", "kubernetes", "terraform", "aws", "ci/cd", "linux", "ansible"],
    "Frontend Engineer":          ["react", "typescript", "javascript", "css", "next.js", "html"],
    "Full Stack Engineer":        ["python", "react", "typescript", "postgresql", "docker", "rest api"],
    "Data Engineer":              ["apache spark", "kafka", "python", "sql", "aws", "etl", "airflow"],
    "Cloud Architect":            ["aws", "gcp", "azure", "terraform", "kubernetes", "system design"],
    "Android Developer":          ["kotlin", "java", "android", "rest api", "git"],
    "QA / SDET Engineer":         ["python", "selenium", "pytest", "ci/cd", "rest api"],
    "NLP Engineer":               ["python", "nlp", "spacy", "nltk", "transformers", "hugging face"],
    "Data Analyst":               ["sql", "python", "pandas", "tableau", "power bi", "excel", "statistics"],
}


def recommend_job_roles(resume_skills: List[str], top_n: int = 5) -> List[Dict]:
    """Recommend job roles based on skill overlap with role profiles.

    Args:
        resume_skills: Skills extracted from the resume.
        top_n: Number of top recommendations to return.

    Returns:
        List of dicts with 'role', 'match_pct', 'matched_skills', 'missing_skills'.
    """
    resume_set = {s.lower() for s in resume_skills}
    results = []

    for role, required in JOB_ROLE_PROFILES.items():
        req_set = set(required)
        matched = resume_set & req_set
        missing = req_set - resume_set
        pct = len(matched) / len(req_set) if req_set else 0.0
        results.append({
            "role":           role,
            "match_pct":      round(pct * 100, 1),
            "matched_skills": sorted(matched),
            "missing_skills": sorted(missing),
        })

    results.sort(key=lambda x: x["match_pct"], reverse=True)
    return results[:top_n]
