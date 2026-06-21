# AI-Powered Resume Screening System — Complete Project Transcript

**Date:** June 6, 2026  
**Project Version:** 2.0  
**Status:** Production-Ready with Full Stack Implementation

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture Overview](#architecture-overview)
3. [Directory Structure](#directory-structure)
4. [Datasets](#datasets)
5. [Core Components](#core-components)
6. [Data Models](#data-models)
7. [API Endpoints](#api-endpoints)
8. [Streamlit User Interface](#streamlit-user-interface)
9. [Command Line Interface (CLI)](#command-line-interface-cli)
10. [Configuration System](#configuration-system)
11. [Dependencies & Tech Stack](#dependencies--tech-stack)
12. [Testing Framework](#testing-framework)
13. [Deployment Methods](#deployment-methods)
14. [Development Workflow](#development-workflow)

---

## Project Overview

### Purpose
The **AI-Powered Resume Screening System** is an end-to-end platform that automates candidate screening by:
- Ingesting raw resumes in multiple formats (PDF, DOCX, TXT)
- Extracting and normalizing text using NLP pipelines
- Computing semantic embeddings and skill matches
- Recommending suitable job roles with explainable scores
- Training and evaluating custom matching models
- Providing recruiter-facing dashboards and batch processing

### Key Features
1. **Resume Parsing** — Extracts text and structured sections from PDF, DOCX, TXT
2. **Text Cleaning & Normalization** — Removes noise, normalizes text, preserves tech skills
3. **Feature Extraction** — Generates 384-dimensional embeddings, NER entities, skill matching
4. **Hybrid Matching** — Combines semantic similarity (60%), skill overlap (30%), experience fit (10%)
5. **Job Role Management** — CRUD operations with automatic FAISS index updates
6. **Model Training** — Supports HuggingFace Transformers and spaCy backends
7. **Model Evaluation** — Computes Precision, Recall, F1, MRR with k-fold cross-validation
8. **Batch Processing** — Processes up to 100 resumes concurrently
9. **OpenAPI Docs** — Auto-generated interactive Swagger UI at `/docs`
10. **Streamlit Dashboard** — 7 recruiter-facing pages for screening, analytics, and management

---

## Architecture Overview

### High-Level Flow

```
┌─────────────────┐
│  Resume File    │  (PDF, DOCX, TXT)
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│    PIPELINE ORCHESTRATOR                │
├─────────────────────────────────────────┤
│ 1. ResumeParser     → ParsedResume      │
│ 2. TextCleaner      → Normalized Text   │
│ 3. FeatureExtractor → FeatureSet        │
│    (embeddings, skills, entities)       │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│    MATCHING & RECOMMENDATION            │
├─────────────────────────────────────────┤
│ • FAISS Index Search (for >1000 jobs)   │
│ • Hybrid Score Calculation              │
│ • Top-N Ranking                         │
│ • Rationale Generation                  │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│    STORAGE LAYER                        │
├─────────────────────────────────────────┤
│ • SQLite Job Store                      │
│ • Filesystem Resume Store (JSON)        │
│ • FAISS Vector Index                    │
└─────────────────────────────────────────┘
```

### Runtime Interfaces

1. **FastAPI Backend** (`src/api/`) — REST API with OpenAPI 3.0 documentation
2. **Streamlit UI** (`app.py` + `pages/`) — Interactive web interface for recruiters
3. **CLI** (`src/cli.py`) — Command-line tools for batch processing and model management

---

## Directory Structure

```
Resume Screening System/
│
├── 📄 CORE APPLICATION FILES
│   ├── app.py                       # Streamlit main entry point
│   ├── config.yaml                  # Centralized configuration
│   ├── pyproject.toml               # Build configuration & dependencies
│   ├── requirements.txt             # Pinned Python packages
│   ├── PROJECT_OVERVIEW.md          # Architecture documentation
│   ├── README.md                    # User documentation
│   ├── DEPLOYMENT.md                # Deployment instructions
│   ├── VIVA_QA.md                   # QA document
│   └── TRANSCRIPT.md                # This file
│
├── 📁 src/ — SOURCE CODE
│   │
│   ├── 🔧 PIPELINE STAGE COMPONENTS
│   │   ├── pipeline/
│   │   │   ├── pipeline.py          # Orchestrator (parse → clean → extract)
│   │   │   ├── parser.py            # ResumeParser (PDF/DOCX/TXT extraction)
│   │   │   ├── cleaner.py           # TextCleaner (normalization)
│   │   │   └── extractor.py         # FeatureExtractor (embeddings + NER)
│   │   │
│   │   ├── 🎯 MATCHING & SCORING
│   │   │   ├── matching/
│   │   │   │   ├── recommender.py   # Recommender service
│   │   │   │   └── scoring.py       # Hybrid scoring formula
│   │   │   │
│   │   ├── 🧠 MODEL TRAINING & EVALUATION
│   │   │   ├── training/
│   │   │   │   ├── trainer.py       # ModelTrainer orchestrator
│   │   │   │   ├── evaluator.py     # Evaluator (metrics computation)
│   │   │   │   └── backends/
│   │   │   │       └── nlp_model.py # Abstract NLPModel + implementations
│   │   │   │
│   │   ├── 💾 DATA PERSISTENCE
│   │   │   ├── storage/
│   │   │   │   ├── job_store.py     # SQLite job role repository
│   │   │   │   ├── resume_store.py  # Filesystem resume feature store
│   │   │   │   └── faiss_index.py   # FAISS vector index wrapper
│   │   │   │
│   │   ├── 🌐 REST API
│   │   │   ├── api/
│   │   │   │   ├── main.py          # FastAPI app factory + middleware
│   │   │   │   └── routes/
│   │   │   │       ├── resumes.py   # POST/GET resumes
│   │   │   │       ├── jobs.py      # POST/GET jobs
│   │   │   │       ├── recommendations.py  # POST recommendations
│   │   │   │       ├── models.py    # POST train, GET eval
│   │   │   │       └── batch.py     # POST batch processing
│   │   │   │
│   │   ├── 📦 DATA MODELS & CONFIG
│   │   │   ├── models/
│   │   │   │   ├── __init__.py      # Re-exports legacy + domain models
│   │   │   │   ├── _legacy.py       # Pydantic DTOs (ParsedResume, FeatureSet, etc.)
│   │   │   │   └── domain_models.py # Domain-specific models (DomainTaxonomy, etc.)
│   │   │   │
│   │   ├── ⚙️ UTILITIES
│   │   │   ├── config.py            # Configuration loader
│   │   │   ├── exceptions.py        # Custom exception classes
│   │   │   ├── nlp_engine.py        # NLP engine abstraction
│   │   │   ├── parser.py            # Top-level parser entry
│   │   │   ├── report_generator.py  # PDF report generation
│   │   │   └── cli.py               # CLI entry point
│   │
│   ├── 🖥️ STREAMLIT PAGES
│   ├── pages/
│   │   ├── home.py                  # Dashboard landing page
│   │   ├── screen_resume.py         # Single resume screening
│   │   ├── bulk_ranking.py          # Batch resume processing
│   │   ├── skill_gap.py             # Skill gap analysis
│   │   ├── job_recommender.py       # Job role recommendations
│   │   ├── analytics_dashboard.py   # Analytics & metrics
│   │   ├── candidate_comparison.py  # Multi-candidate comparison
│   │   ├── manage_jobs.py           # Job role CRUD
│   │   ├── model_training.py        # Train & evaluate models
│   │   ├── settings.py              # Application settings
│   │   └── analytics.py             # Analytics utilities
│
├── 📊 DATASETS
│   ├── datasets/
│   │   ├── README.md                # Dataset documentation
│   │   ├── generate_dataset.py      # Dataset generation script
│   │   │
│   │   ├── raw/
│   │   │   ├── resumes/
│   │   │   │   ├── sample_data_scientist.txt
│   │   │   │   ├── sample_python_engineer.txt
│   │   │   │   └── sample_devops_engineer.txt
│   │   │   │
│   │   │   └── job_descriptions/
│   │   │       ├── jd_data_scientist.txt
│   │   │       ├── jd_python_backend.txt
│   │   │       └── [more jobs...]
│   │   │
│   │   ├── processed/
│   │   │   ├── training_data.json      (≥500 examples)
│   │   │   ├── test_data.json          (≥100 examples)
│   │   │   └── validation_data.json    (≥50 examples)
│   │   │
│   │   └── schemas/
│   │       └── dataset_schema.json  # JSON Schema for validation
│
├── 📁 DATA
│   ├── data/
│   │   ├── jobs.db                  # SQLite job role store
│   │   ├── resumes/                 # Stored resume feature sets (JSON)
│   │   └── skills_taxonomy.json     # Skill taxonomy (40+ tech skills)
│
├── 🧪 TESTS
│   ├── tests/
│   │   ├── unit/
│   │   │   ├── test_text_cleaner.py
│   │   │   ├── test_resume_parser.py
│   │   │   ├── test_feature_extractor.py
│   │   │   ├── test_pipeline.py
│   │   │   ├── test_recommender.py
│   │   │   ├── test_model_trainer.py
│   │   │   └── test_evaluator.py
│   │   │
│   │   ├── property/
│   │   │   ├── test_cleaner_properties.py
│   │   │   ├── test_parser_properties.py
│   │   │   ├── test_extractor_properties.py
│   │   │   ├── test_pipeline_properties.py
│   │   │   ├── test_recommender_properties.py
│   │   │   ├── test_trainer_properties.py
│   │   │   ├── test_evaluator_properties.py
│   │   │   └── test_storage_properties.py
│   │   │
│   │   └── integration/
│   │       └── test_recommender_performance.py
│
├── 📋 SCHEMAS
│   ├── schemas/
│   │   ├── domain_taxonomy.schema.json
│   │   └── scoring_config.schema.json
```

---

## Datasets

### Dataset Purpose
Datasets are used for model training, validation, and evaluation. The system generates synthetic, reproducible, high-quality labeled resume-job matching data.

### Dataset Structure

**Location:** `datasets/processed/`

#### File Format (JSON)

```json
{
  "metadata": {
    "source": "string",
    "version": "2.0",
    "created_at": "YYYY-MM-DD",
    "description": "Resume-job matching dataset...",
    "num_examples": 500,
    "num_job_roles": 12,
    "label_distribution": {
      "high": 0.33,
      "medium": 0.34,
      "low": 0.33
    }
  },
  "examples": [
    {
      "resume_text": "Full resume text as single string...",
      "job_role_id": "job-python-backend",
      "relevance_label": 0.85
    }
  ]
}
```

#### Available Datasets

| Dataset | Purpose | Default Size | Location |
|---|---|---|---|
| `training_data.json` | Model training | 500 examples | `datasets/processed/` |
| `test_data.json` | Model testing | 100 examples | `datasets/processed/` |
| `validation_data.json` | Model validation | 50 examples | `datasets/processed/` |

#### Relevance Label Scale

- **1.0 (High)** — Excellent match; candidate clearly qualified
- **0.5 (Medium)** — Reasonable match; some skill gaps
- **0.0 (Low)** — Poor match; significant skill gaps

### Dataset Generation

**Script:** `datasets/generate_dataset.py`

#### Job Role Catalogue (12 Roles)

1. `job-python-backend` — Senior Python Backend Engineer (4+ years)
2. `job-data-scientist` — Data Scientist (3+ years)
3. `job-ml-engineer` — Machine Learning Engineer (3+ years)
4. `job-devops-engineer` — DevOps / Platform Engineer (3+ years)
5. `job-frontend-engineer` — Senior Frontend Engineer (3+ years)
6. `job-fullstack-engineer` — Full Stack Engineer (3+ years)
7. `job-data-engineer` — Data Engineer (3+ years)
8. `job-android-developer` — Android Developer (2+ years)
9. `job-security-engineer` — Security Engineer (4+ years)
10. `job-cloud-architect` — Cloud Solutions Architect (6+ years)
11. `job-product-manager` — Technical Product Manager (4+ years)
12. `job-qa-engineer` — QA / SDET Engineer (2+ years)

#### Resume Profile Templates (20+ Variants)

Resume profiles include:
- **Python Backend** (senior/mid/junior variants)
- **Data Scientist** (senior/mid/junior variants)
- **ML Engineer** (senior variants)
- **DevOps Engineer** (senior/mid/junior variants)
- **Frontend Engineer** (senior/mid/junior variants)
- **Full Stack Engineer** (senior/mid/junior variants)
- **Data Engineer** (senior/mid/junior variants)
- **Android Developer** (mid/junior variants)
- **Security Engineer** (senior variants)
- **Cloud Architect** (senior variants)
- **Product Manager** (mid variants)
- **QA Engineer** (mid/junior variants)

Each profile includes realistic experience, skills, certifications, and achievements.

#### Generation Command

```bash
# Generate default datasets (500 train, 100 test, 50 val)
python datasets/generate_dataset.py

# Custom sizes and seed
python datasets/generate_dataset.py \
  --train-size 1000 \
  --test-size 200 \
  --val-size 100 \
  --seed 42 \
  --output-dir datasets/processed/
```

#### Statistics Computed

- Number of examples per dataset
- Number of job roles covered
- Label distribution (high/medium/low)
- Job role coverage metrics
- Resume profile diversity

---

## Core Components

### 1. Pipeline Orchestrator (`src/pipeline/pipeline.py`)

**Purpose:** Sequences three processing stages to transform raw resume files into feature sets.

#### Flow

```
File → Parser → Cleaner → Extractor → FeatureSet
                          (or error)
```

#### Key Capabilities

- **Concurrent Batch Processing** — Up to 100 files using `ThreadPoolExecutor`
- **Error Handling** — Captures and reports per-stage failures without halting
- **Resume ID Assignment** — Generates UUID for each processed resume
- **Section Preservation** — Passes uncleaned experience text to preserve dates

#### Method Signatures

```python
class Pipeline:
    def run(self, file_path: Union[str, Path]) -> PipelineResult:
        """Process a single resume file."""
        
    def run_batch(self, file_paths: List[Union[str, Path]]) -> BatchReport:
        """Process multiple files concurrently."""
```

---

### 2. Resume Parser (`src/pipeline/parser.py`)

**Purpose:** Extracts raw text and structured sections from resume files.

#### Supported Formats

| Format | Extension | Backend | Notes |
|---|---|---|---|
| PDF | `.pdf` | PyMuPDF (fitz) | Supports encrypted PDFs |
| DOCX | `.docx` | python-docx | Preserves paragraph structure |
| Text | `.txt` | Built-in | Plain text files |

#### Canonical Sections Extracted

- **SUMMARY** — Professional summary / objective / profile
- **EXPERIENCE** — Work history with dates
- **EDUCATION** — Degrees and institutions
- **SKILLS** — Technical and soft skills
- **CERTIFICATIONS** — Professional certifications

#### Constraints

- **Max file size:** 10 MB
- **File size check:** Performed before parsing
- **Error handling:** Raises `FileSizeError`, `UnsupportedFormatError`, `CorruptFileError`

#### Output Model

```python
class ParsedResume:
    file_name: str                # Original filename
    raw_text: str                 # Full extracted text
    sections: Dict[str, str]      # Section → content mapping
    file_size_bytes: int          # File size
```

---

### 3. Text Cleaner (`src/pipeline/cleaner.py`)

**Purpose:** Normalizes and denoise resume text using multi-stage pipeline.

#### Cleaning Stages

1. **HTML Removal** — Strips HTML tags (`<tag>`, `</tag>`)
2. **Non-Printable Filtering** — Removes non-ASCII characters
3. **Lowercasing** — Converts to lowercase
4. **Stop-Word Removal** — Removes common English stop words
5. **Allowlist Preservation** — Retains tech skills and important terms

#### Tech Skills Allowlist (40+ items)

Python, SQL, AWS, Docker, Kubernetes, C++, C#, Java, JavaScript, TypeScript, React, Angular, Vue, FastAPI, Flask, Django, PyTorch, TensorFlow, Git, Bash, Linux, GCP, Azure, CI/CD, REST, GraphQL, NoSQL, PostgreSQL, MySQL, Redis, MongoDB, Scikit-learn, Pandas, NumPy, Terraform, Ansible, Spark, Hadoop, Kafka, etc.

#### Output

Cleaned, normalized text ready for feature extraction.

---

### 4. Feature Extractor (`src/pipeline/extractor.py`)

**Purpose:** Generates semantic embeddings, named entities, and skill matches from cleaned text.

#### Features Extracted

| Feature | Type | Dimension | Source |
|---|---|---|---|
| **Embedding** | Float Array | 384-dim | Sentence-Transformers (`all-MiniLM-L6-v2`) |
| **Entities** | Dict[str, List[str]] | — | spaCy NER (PERSON, ORG, DATE, etc.) |
| **Skills** | List[str] | — | Taxonomy phrase matching |
| **Years of Experience** | Optional[int] | — | Regex parsing of experience section |
| **Domain** | Optional[str] | — | Semantic similarity to known domains |
| **Certifications** | List[str] | — | Regex matching (AWS, GCP, Azure certs) |
| **Education** | List[str] | — | Institution detection |
| **Projects** | List[str] | — | Project title extraction |
| **Tools** | List[str] | — | Tool/framework identification |
| **Licenses** | List[str] | — | License detection |
| **Publications** | List[str] | — | Publication reference matching |
| **Achievements** | List[str] | — | Accomplishment extraction |

#### Output Model

```python
class FeatureSet:
    resume_id: str
    embedding: List[float]              # 384-dim vector
    entities: Dict[str, List[str]]
    skills: List[str]
    years_experience: Optional[int]
    domain: Optional[str]
    certifications: List[str]
    education: List[str]
    projects: List[str]
    tools: List[str]
    licenses: List[str]
    publications: List[str]
    achievements: List[str]
```

---

### 5. Recommender (`src/matching/recommender.py`)

**Purpose:** Generates ranked job recommendations for candidates using hybrid scoring.

#### Matching Strategy

**For catalogs ≤ 1,000 jobs:** Direct full scoring  
**For catalogs > 1,000 jobs:** FAISS pre-filter (top 500) + scoring

#### Process

1. Load all job roles from SQLite store
2. If > 1,000 jobs: Query FAISS for top 500 semantic matches
3. Calculate hybrid score for each candidate
4. Rank by score (descending)
5. Return top-N recommendations with rationales

#### Output Model

```python
class Recommendation:
    job_id: str
    job_title: str
    match_score: float              # [0.0, 1.0]
    matched_skills: List[str]
    missing_skills: List[str]
    experience_alignment: float
    rationale: str                  # Natural language explanation
```

---

### 6. Scoring Formula (`src/matching/scoring.py`)

**Hybrid Match Score Calculation**

```
match_score = clip(
    0.6 × cosine_similarity(resume_embedding, job_embedding)
  + 0.3 × jaccard(resume_skills, job_required_skills)
  + 0.1 × experience_alignment(resume_years, job_min_years),
    0.0, 1.0
)
```

#### Component Scoring

| Component | Weight | Calculation | Range |
|---|---|---|---|
| **Semantic Similarity** | 60% | Cosine of L2-normalized embeddings | [0.0, 1.0] |
| **Skill Overlap** | 30% | Jaccard index of skills | [0.0, 1.0] |
| **Experience Fit** | 10% | Min(resume_years / job_min_years, 1.0) | [0.0, 1.0] |

#### Helper Functions

```python
def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Dot product of L2-normalized vectors."""
    
def jaccard_similarity(set1: List[str], set2: List[str]) -> float:
    """Intersection / Union of skill sets."""
    
def experience_alignment(resume_years: Optional[int], 
                         job_min_years: int) -> float:
    """Proportional alignment with full score if meets minimum."""
```

---

### 7. Job Role Store (`src/storage/job_store.py`)

**Purpose:** Persistent repository for job role definitions.

#### Backend
- **Database:** SQLite (`data/jobs.db`)
- **Schema:** Stores job_id, title, description, required_skills, min_years, embedding

#### CRUD Operations

```python
class SQLiteJobRoleStore:
    def save(self, job_role: JobRole) -> None:
        """Insert new job role."""
        
    def get(self, job_id: str) -> Optional[JobRole]:
        """Retrieve job by ID."""
        
    def list_all(self) -> List[JobRole]:
        """Get all job roles."""
        
    def update(self, job_role: JobRole) -> None:
        """Update existing job role."""
        
    def delete(self, job_id: str) -> None:
        """Delete job role."""
```

#### Side Effects
- **On update/delete:** FAISS index is automatically rebuilt

---

### 8. Resume Feature Store (`src/storage/resume_store.py`)

**Purpose:** Persistent storage for extracted resume features.

#### Backend
- **Storage:** Filesystem JSON files (`data/resumes/`)
- **Format:** `<resume_id>.json`

#### Operations

```python
class FilesystemResumeStore:
    def save(self, feature_set: FeatureSet) -> None:
        """Persist feature set to disk."""
        
    def get(self, resume_id: str) -> Optional[FeatureSet]:
        """Load feature set from disk."""
        
    def list_all() -> List[str]:
        """Get all stored resume IDs."""
```

---

### 9. FAISS Vector Index (`src/storage/faiss_index.py`)

**Purpose:** High-performance semantic search via vector indexing.

#### Technology
- **FAISS** (Facebook AI Similarity Search)
- **Index Type:** Flat L2 or HNSW for scalability
- **Dimensionality:** 384 (sentence-transformer embedding size)

#### Operations

```python
class FAISSIndex:
    def build(self, embeddings: List[List[float]], 
              job_ids: List[str]) -> None:
        """Build or rebuild index from embeddings."""
        
    def search(self, query_embedding: List[float], 
               top_k: int = 500) -> List[str]:
        """Find top-k most similar job embeddings."""
        
    def save(self, path: str) -> None:
        """Persist index to disk."""
        
    def load(self, path: str) -> None:
        """Load index from disk."""
```

#### Automatic Rebuilding
Index is automatically rebuilt when job catalog changes (add/update/delete).

---

### 10. Model Trainer (`src/training/trainer.py`)

**Purpose:** Orchestrates fine-tuning of NLP models on labeled datasets.

#### Training Flow

1. **Load Configuration** — Backend selection (HuggingFace or spaCy)
2. **Create Model** — Instantiate appropriate backend
3. **Train** — Fine-tune on labeled dataset
4. **Save Artifacts** — Persist model to disk
5. **Return Summary** — Loss curve, duration, metrics

#### Configuration

```python
class TrainingConfig:
    backend: str                    # "huggingface" or "spacy"
    output_dir: str                 # Where to save model
    epochs: int                     # Default 10
    batch_size: int                 # Default 32
    learning_rate: float            # Default 2e-5
```

#### Output

```python
class TrainingSummary:
    model_id: str
    backend: str
    loss_curve: List[float]
    final_loss: float
    duration_seconds: float
    training_examples: int
```

#### Warnings
- Logs warning if dataset < 50 examples

---

### 11. Model Evaluator (`src/training/evaluator.py`)

**Purpose:** Computes classification and ranking metrics for model evaluation.

#### Metrics Computed

| Metric | Formula | Range |
|---|---|---|
| **Precision** | TP / (TP + FP) | [0.0, 1.0] |
| **Recall** | TP / (TP + FN) | [0.0, 1.0] |
| **F1-Score** | 2 × Precision × Recall / (Precision + Recall) | [0.0, 1.0] |
| **MRR** (Mean Reciprocal Rank) | Mean of 1 / rank for relevant items | [0.0, 1.0] |

#### K-Fold Cross-Validation

- **Default:** 5-fold
- **Stratified:** Uses StratifiedKFold for balanced splits
- **Output:** Per-fold F1 scores + overall average

#### Output

```python
class EvaluationReport:
    model_id: str
    timestamp: str
    precision: float
    recall: float
    f1_score: float
    mrr: float
    k_fold_scores: Optional[List[float]]
    below_threshold: bool
```

---

## Data Models

### Core Models (`src/models/_legacy.py`)

#### 1. ParsedResume
Raw parser output — extracted text, sections, file metadata.

```python
class ParsedResume:
    file_name: str
    raw_text: str
    sections: Dict[str, str]        # SUMMARY, EXPERIENCE, EDUCATION, SKILLS, CERTIFICATIONS
    file_size_bytes: int
```

#### 2. FeatureSet
Processed candidate representation — embeddings, skills, entities, experience.

```python
class FeatureSet:
    resume_id: str
    embedding: List[float]          # 384-dim
    entities: Dict[str, List[str]]  # NER entities
    skills: List[str]
    years_experience: Optional[int]
    domain: Optional[str]
    certifications: List[str]
    education: List[str]
    projects: List[str]
    tools: List[str]
    licenses: List[str]
    publications: List[str]
    achievements: List[str]
```

#### 3. JobRole
Job position definition with requirements and embedding.

```python
class JobRole:
    job_id: str
    title: str
    description: str
    required_skills: List[str]
    min_years_experience: int
    embedding: Optional[List[float]]    # Computed on creation
    created_at: str                     # ISO 8601
    updated_at: str                     # ISO 8601
```

#### 4. Recommendation
Single ranked job recommendation with score and rationale.

```python
class Recommendation:
    job_id: str
    job_title: str
    match_score: float              # [0.0, 1.0]
    matched_skills: List[str]
    missing_skills: List[str]
    experience_alignment: float
    rationale: str
```

#### 5. TrainingExample
Single training record with resume text, job ID, and relevance label.

```python
class TrainingExample:
    resume_text: str
    job_role_id: str
    relevance_label: float          # [0.0, 1.0]
```

#### 6. TrainingDataset
Collection of training examples with metadata.

```python
class TrainingDataset:
    examples: List[TrainingExample]
    metadata: Dict[str, Any]        # source, version, creation date
```

#### 7. TrainingSummary
Output summary from model training.

```python
class TrainingSummary:
    model_id: str
    backend: str
    loss_curve: List[float]
    final_loss: float
    duration_seconds: float
    training_examples: int
```

#### 8. EvaluationReport
Model performance metrics.

```python
class EvaluationReport:
    model_id: str
    timestamp: str
    precision: float
    recall: float
    f1_score: float
    mrr: float
    k_fold_scores: Optional[List[float]]
    below_threshold: bool
```

#### 9. BatchReport
Summary of batch processing.

```python
class BatchReport:
    total_submitted: int
    successful: int
    failed: int
    failures: List[PipelineError]
    total_duration_seconds: float
```

#### 10. PipelineError
Error information from a failed pipeline stage.

```python
class PipelineError:
    stage: str                      # "parser", "cleaner", or "extractor"
    reason: str
    file_name: str
```

#### 11. PipelineResult
Result of a single file processing (success or error).

```python
class PipelineResult:
    resume_id: str
    feature_set: Optional[FeatureSet]
    error: Optional[PipelineError]
```

### Request/Response Models

#### JobRoleCreateRequest
```python
class JobRoleCreateRequest:
    title: str
    description: str
    required_skills: List[str]
    min_years_experience: int
```

#### JobRoleCreateResponse
```python
class JobRoleCreateResponse:
    job_id: str
    message: str
```

#### RecommendationRequest
```python
class RecommendationRequest:
    resume_id: str
    top_n: int = 10
```

#### RecommendationResponse
```python
class RecommendationResponse:
    resume_id: str
    recommendations: List[Recommendation]
    processing_time_seconds: float
```

#### ModelTrainRequest
```python
class ModelTrainRequest:
    dataset_path: str
    backend: str                    # "huggingface" or "spacy"
    output_dir: str
    epochs: int = 10
```

---

## API Endpoints

### Base URL
```
http://localhost:8000
```

### Automatic Documentation
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Endpoints

#### Resume Management

**POST /resumes**
- **Description:** Upload and process a resume file
- **Request:** Multipart form with `file` (PDF, DOCX, TXT)
- **Response:** `FeatureSet` with extracted features
- **Status:** 201 Created

**GET /resumes/{resume_id}**
- **Description:** Retrieve stored resume feature set
- **Response:** `FeatureSet`
- **Status:** 200 OK or 404 Not Found

#### Job Management

**POST /jobs**
- **Description:** Create a new job role
- **Request:** `JobRoleCreateRequest` (JSON)
- **Response:** `JobRoleCreateResponse`
- **Status:** 201 Created
- **Side Effect:** FAISS index rebuilt automatically

**GET /jobs/{job_id}**
- **Description:** Retrieve job role by ID
- **Response:** `JobRole`
- **Status:** 200 OK or 404 Not Found

**GET /jobs**
- **Description:** List all job roles
- **Response:** List[JobRole]
- **Status:** 200 OK

**PUT /jobs/{job_id}**
- **Description:** Update existing job role
- **Request:** `JobRole` (JSON)
- **Response:** `JobRole`
- **Status:** 200 OK
- **Side Effect:** FAISS index rebuilt automatically

**DELETE /jobs/{job_id}**
- **Description:** Delete job role
- **Status:** 204 No Content
- **Side Effect:** FAISS index rebuilt automatically

#### Recommendations

**POST /recommendations**
- **Description:** Get top-N job recommendations for a candidate
- **Request:** `RecommendationRequest` (JSON with resume_id, top_n)
- **Response:** `RecommendationResponse`
- **Status:** 200 OK
- **Performance:** <1 second for 1,000 jobs

#### Model Training & Evaluation

**POST /models/train**
- **Description:** Train a model on a labeled dataset
- **Request:** `ModelTrainRequest` (JSON)
- **Response:** `TrainingSummary`
- **Status:** 202 Accepted (async)
- **Dataset Format:** JSON with examples list

**GET /models/{model_id}/eval**
- **Description:** Get evaluation report for a model
- **Response:** `EvaluationReport`
- **Status:** 200 OK or 404 Not Found

#### Batch Processing

**POST /batch**
- **Description:** Process multiple resumes concurrently
- **Request:** Multipart form with multiple `files`
- **Response:** `BatchReport`
- **Status:** 200 OK
- **Concurrency:** Up to 100 files

### Error Handling

**Status Codes:**
- 200 OK — Successful
- 201 Created — Resource created
- 202 Accepted — Async operation accepted
- 204 No Content — Successful deletion
- 400 Bad Request — Validation or processing error
- 404 Not Found — Resource not found
- 500 Internal Server Error — Unhandled exception

**Error Response Format:**
```json
{
  "error": "ERROR_CODE",
  "detail": "Human-readable error message"
}
```

---

## Streamlit User Interface

The Streamlit UI provides a recruiter-facing dashboard with 10 pages for comprehensive resume screening and analytics.

### Entry Point
```
streamlit run app.py
```

### Pages

#### 1. **Home** (`pages/home.py`)
- **Purpose:** Dashboard landing page with system overview
- **Features:**
  - System statistics (total jobs, resumes processed, average score)
  - Quick links to other pages
  - Recent processing history
  - Key metrics cards

#### 2. **Screen Resume** (`pages/screen_resume.py`)
- **Purpose:** Single resume screening and job matching
- **Features:**
  - File upload (PDF, DOCX, TXT)
  - Real-time resume parsing and feature extraction
  - Top-10 job recommendations with scores
  - Matched/missing skills visualization
  - Experience alignment display
  - Downloadable PDF report
  - Natural language rationale for recommendations

#### 3. **Bulk Ranking** (`pages/bulk_ranking.py`)
- **Purpose:** Batch process multiple resumes
- **Features:**
  - Multi-file upload (up to 100 files)
  - Concurrent processing progress bar
  - Ranking table with all candidates and scores
  - Per-candidate job recommendations
  - Export to CSV
  - Performance metrics (processing time, success rate)

#### 4. **Skill Gap Analysis** (`pages/skill_gap.py`)
- **Purpose:** Identify required skills for career advancement
- **Features:**
  - Current candidate skills display
  - Target job role selection
  - Missing skills analysis
  - Skill importance ranking
  - Learning recommendations
  - Skill acquisition roadmap

#### 5. **Job Recommender** (`pages/job_recommender.py`)
- **Purpose:** Generate personalized job recommendations
- **Features:**
  - Resume upload or resume ID selection
  - Top-N recommendations (configurable)
  - Detailed match score breakdown (semantic, skills, experience)
  - Company/role filtering
  - Recommendation export

#### 6. **Analytics Dashboard** (`pages/analytics_dashboard.py`)
- **Purpose:** Comprehensive analytics and insights
- **Features:**
  - Dataset statistics (training/test/validation)
  - Model performance metrics
  - Candidate score distribution
  - Job role demand analysis
  - Skill gap trends
  - Processing performance SLAs
  - Export reports

#### 7. **Candidate Comparison** (`pages/candidate_comparison.py`)
- **Purpose:** Compare multiple candidates side-by-side
- **Features:**
  - Multi-candidate selection
  - Parallel comparison table
  - Skill comparison matrix
  - Experience level comparison
  - Suitability scoring for target roles
  - Recommendation summary

#### 8. **Manage Jobs** (`pages/manage_jobs.py`)
- **Purpose:** CRUD operations for job roles
- **Features:**
  - Create new job role (title, description, skills, min_years)
  - Edit existing jobs
  - Delete jobs
  - View all jobs in catalog
  - Bulk import jobs
  - FAISS index rebuild trigger

#### 9. **Model Training** (`pages/model_training.py`)
- **Purpose:** Train and evaluate custom NLP models
- **Features:**
  - Dataset selection (training/test/validation)
  - Model backend selection (HuggingFace or spaCy)
  - Training hyperparameter configuration (epochs, batch size, learning rate)
  - Training progress tracking
  - Evaluation report display (Precision, Recall, F1, MRR)
  - K-fold cross-validation option
  - Loss curve visualization
  - Model artifact management

#### 10. **Settings** (`pages/settings.py`)
- **Purpose:** Application configuration and preferences
- **Features:**
  - Model backend selection
  - Embedding model selection
  - Top-N recommendation count
  - F1 threshold adjustment
  - Skills taxonomy management
  - Cache clearing
  - Export configuration

### UI Styling

- **Color Scheme:** Dark navy sidebar (#1a1a2e), light backgrounds
- **Typography:** Responsive, readable fonts
- **Components:** Metric cards, progress bars, tables, charts
- **Interactivity:** Forms, sliders, dropdowns, multi-select

### Session Management

- Uses Streamlit session state for page-to-page data sharing
- Caches computationally expensive operations (embeddings, model loads)
- Clears cache on configuration changes

---

## Command Line Interface (CLI)

### Entry Point
```
python -m src.cli [command] [options]
```

### Commands

#### 1. Process Command
Process individual resume files or batch directories.

```bash
# Process single resume
python -m src.cli process --file path/to/resume.pdf

# Process directory
python -m src.cli process --dir path/to/resumes/ --output path/to/output/

# Save features to store
python -m src.cli process --file resume.pdf --save-store
```

**Options:**
- `--file` — Single resume file path
- `--dir` — Directory containing resumes
- `--output` — Output directory for results
- `--save-store` — Save features to filesystem store

#### 2. Recommend Command
Get job recommendations for a candidate.

```bash
# Get recommendations for stored resume
python -m src.cli recommend --resume-id <uuid> --top-n 10

# Get recommendations for new resume
python -m src.cli recommend --file resume.pdf --top-n 5
```

**Options:**
- `--resume-id` — Stored resume ID
- `--file` — Resume file path
- `--top-n` — Number of recommendations (default 10)

#### 3. Train Command
Train or fine-tune the NLP model.

```bash
# Train with default settings
python -m src.cli train --dataset datasets/processed/training_data.json

# Custom training configuration
python -m src.cli train \
  --dataset datasets/processed/training_data.json \
  --backend huggingface \
  --epochs 20 \
  --batch-size 16 \
  --output models/custom_model/
```

**Options:**
- `--dataset` — Training dataset JSON path
- `--backend` — Model backend ("huggingface" or "spacy")
- `--epochs` — Number of training epochs
- `--batch-size` — Batch size
- `--output` — Output directory for model artifacts

#### 4. Evaluate Command
Evaluate model performance.

```bash
# Evaluate with test dataset
python -m src.cli evaluate --model models/my_model/ --dataset datasets/processed/test_data.json

# With k-fold cross-validation
python -m src.cli evaluate \
  --model models/my_model/ \
  --dataset datasets/processed/validation_data.json \
  --k-folds 5
```

**Options:**
- `--model` — Model directory path
- `--dataset` — Evaluation dataset JSON path
- `--k-folds` — Number of cross-validation folds (optional)

---

## Configuration System

### Configuration File
**Location:** `config.yaml`

### Structure

```yaml
# Model Configuration
model:
  backend: "huggingface"              # "spacy" | "huggingface"
  embedding_model: "all-MiniLM-L6-v2"
  spacy_model: "en_core_web_sm"
  output_dir: "models/"

# Pipeline Settings
pipeline:
  max_file_size_mb: 10
  skills_taxonomy_path: "data/skills_taxonomy.json"

# Dataset Paths
datasets:
  training_data_path: "datasets/processed/training_data.json"
  test_data_path: "datasets/processed/test_data.json"
  validation_data_path: "datasets/processed/validation_data.json"
  raw_resumes_dir: "datasets/raw/resumes/"
  raw_jobs_dir: "datasets/raw/job_descriptions/"

# Text Cleaner Settings
cleaner:
  language: "en"
  allowlist:
    - python
    - sql
    - aws
    - docker
    - kubernetes
    - c++
    - c#
    - java
    - javascript
    - typescript
    - react
    - angular
    - vue
    - fastapi
    - flask
    - django
    - pytorch
    - tensorflow
    - git
    - bash
    - linux
    - gcp
    - azure
    - ci/cd
    - rest
    - graphql
    - nosql
    - postgres
    - mysql
    - redis
    - mongodb
    - scikit-learn
    - pandas
    - numpy
    - terraform
    - ansible
    - spark
    - hadoop
    - kafka

# Recommender Settings
recommender:
  top_n: 10                           # Default number of recommendations

# Evaluator Settings
evaluator:
  f1_threshold: 0.70
  k_folds: 5

# Storage Backend
storage:
  jobs_db_path: "data/jobs.db"
  resumes_dir: "data/resumes/"
```

### Backend Switching

To switch between NLP backends, modify a single line in `config.yaml`:

```yaml
# Use HuggingFace Transformers
model:
  backend: "huggingface"

# OR use spaCy pipeline
model:
  backend: "spacy"
```

No code changes required — the system automatically adapts.

### Loading Configuration

```python
from src.config import load_config

config = load_config()

# Access nested properties
backend = config.model.backend
top_n = config.recommender.top_n
```

---

## Dependencies & Tech Stack

### Python Dependencies

**Frontend:**
- `streamlit>=1.35.0` — Web UI framework

**Resume Parsing:**
- `PyPDF2>=3.0.0` — PDF extraction
- `pdfplumber>=0.10.0` — PDF text extraction
- `python-docx>=1.1.0` — DOCX parsing

**NLP & ML:**
- `scikit-learn>=1.4.0` — Machine learning toolkit
- `pandas>=2.1.0` — Data manipulation
- `numpy>=1.26.0` — Numerical computing
- `nltk>=3.8.1` — Natural language toolkit
- `spacy>=3.7.0` — NLP pipeline
- `sentence-transformers>=2.2.2` — Dense embeddings
- `faiss-cpu>=1.7.4` — Vector indexing

**API:**
- `fastapi>=0.100.0` — REST framework
- `uvicorn>=0.22.0` — ASGI server
- `pydantic>=2.0.0` — Data validation

**Utilities:**
- `pyyaml>=6.0.1` — YAML configuration
- `reportlab>=4.1.0` — PDF generation
- `plotly>=5.20.0` — Interactive visualizations

### Development Dependencies

- `pytest>=7.3.0` — Testing framework
- `pytest-cov>=4.1.0` — Coverage reporting
- `hypothesis>=6.80.0` — Property-based testing
- `ruff>=0.0.270` — Linting
- `mypy>=1.3.0` — Type checking
- `httpx>=0.24.0` — HTTP client for testing

### System Requirements

- **Python:** 3.10+
- **Memory:** 4GB minimum (8GB recommended for batch processing)
- **Disk:** 2GB for models and data
- **OS:** Windows, macOS, Linux

---

## Testing Framework

### Test Organization

```
tests/
├── unit/                # Component-level unit tests
├── property/            # Property-based tests with Hypothesis
└── integration/         # End-to-end integration tests
```

### Unit Tests (`tests/unit/`)

| Test File | Component | Coverage |
|---|---|---|
| `test_text_cleaner.py` | TextCleaner | HTML removal, stop-word filtering, allowlist preservation |
| `test_resume_parser.py` | ResumeParser | PDF/DOCX/TXT parsing, section extraction, error handling |
| `test_feature_extractor.py` | FeatureExtractor | Embedding generation, NER, skill matching |
| `test_pipeline.py` | Pipeline | Sequential stage execution, error propagation |
| `test_recommender.py` | Recommender | Scoring, ranking, FAISS integration |
| `test_model_trainer.py` | ModelTrainer | Training workflow, artifact persistence |
| `test_evaluator.py` | Evaluator | Metric computation, k-fold validation |

### Property-Based Tests (`tests/property/`)

Uses `hypothesis` library to generate random inputs and verify invariants.

| Test File | Properties |
|---|---|
| `test_cleaner_properties.py` | Cleaning is idempotent, preserves important terms |
| `test_parser_properties.py` | Parser handles edge cases (empty files, special characters) |
| `test_extractor_properties.py` | Embeddings are normalized, skills are recognized |
| `test_pipeline_properties.py` | Pipeline handles various file formats |
| `test_recommender_properties.py` | Scores are in [0.0, 1.0], rankings are consistent |
| `test_trainer_properties.py` | Loss decreases over epochs |
| `test_evaluator_properties.py` | Metrics are well-defined |
| `test_storage_properties.py` | Store operations are reversible |

### Integration Tests (`tests/integration/`)

| Test File | Scenario |
|---|---|
| `test_recommender_performance.py` | End-to-end performance SLA (all stages <1 second for 1,000 jobs) |

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=src tests/

# Run specific test file
pytest tests/unit/test_pipeline.py

# Run property-based tests only
pytest tests/property/

# Run integration tests
pytest tests/integration/ -v
```

### Test Configuration

**File:** `pyproject.toml`

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --strict-markers"

[tool.coverage.run]
branch = true
source = ["src"]

[tool.coverage.report]
exclude_lines = ["pragma: no cover", "raise NotImplementedError"]
```

---

## Deployment Methods

### 1. Local Development

```bash
# 1. Clone repository
git clone https://github.com/your-username/resume-screening-system.git
cd resume-screening-system

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download NLP models
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt')"

# 5. Run Streamlit app
streamlit run app.py
```

**Access:** `http://localhost:8501`

### 2. API Server (FastAPI)

```bash
# Run API server
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# Or in production
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

**Access:** `http://localhost:8000/docs`

### 3. Docker Deployment

**Dockerfile:**

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY . .

RUN pip install --no-cache-dir -r requirements.txt
RUN python -m spacy download en_core_web_sm
RUN python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt')"

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

**Build and Run:**

```bash
docker build -t resume-screener .
docker run -p 8501:8501 resume-screener
```

### 4. Streamlit Cloud Deployment

1. Push to GitHub repository
2. Go to `https://share.streamlit.io`
3. Click **New app** → select repo → set **Main file path** to `app.py`
4. Add `packages.txt` for system dependencies:
   ```
   python3-dev
   ```
5. Click **Deploy**

### 5. Production Environment

**Recommended Stack:**
- **OS:** Ubuntu 20.04 LTS
- **Web Server:** Nginx (reverse proxy)
- **App Server:** Uvicorn (FastAPI) + Streamlit
- **Database:** PostgreSQL (optional, for scaling)
- **Cache:** Redis (optional, for performance)
- **Container:** Docker + Docker Compose
- **CI/CD:** GitHub Actions

**Environment Variables:**

```bash
PYTHONUNBUFFERED=1
MODEL_BACKEND=huggingface
OUTPUT_DIR=/app/models/
JOBS_DB_PATH=/data/jobs.db
RESUMES_DIR=/data/resumes/
```

---

## Development Workflow

### Project Phases & Implementation Timeline

#### Phase 1: Foundation (Completed)
- ✅ Resume parser (PDF, DOCX, TXT support)
- ✅ Text cleaner with allowlist
- ✅ Feature extractor (embeddings + NER + skills)
- ✅ Basic recommender

#### Phase 2: Core System (Completed)
- ✅ Pipeline orchestrator with batch processing
- ✅ SQLite job store
- ✅ Filesystem resume store
- ✅ FAISS vector index
- ✅ Hybrid scoring formula

#### Phase 3: ML & Training (Completed)
- ✅ Model trainer (HuggingFace + spaCy backends)
- ✅ Model evaluator (Precision, Recall, F1, MRR)
- ✅ K-fold cross-validation
- ✅ Training dataset generation

#### Phase 4: API & Integration (Completed)
- ✅ FastAPI REST endpoints
- ✅ OpenAPI 3.0 documentation
- ✅ Exception handling middleware
- ✅ Request/response validation

#### Phase 5: User Interface (Completed)
- ✅ Streamlit home dashboard
- ✅ Single resume screening page
- ✅ Bulk ranking page
- ✅ Skill gap analysis
- ✅ Analytics dashboard
- ✅ Model training interface
- ✅ Job management interface
- ✅ Candidate comparison
- ✅ Settings page

#### Phase 6: Quality Assurance (Completed)
- ✅ Unit tests (cleaner, parser, extractor, pipeline, recommender, trainer, evaluator)
- ✅ Property-based tests (Hypothesis)
- ✅ Integration tests (performance SLAs)
- ✅ Error handling and logging

#### Phase 7: Documentation & Deployment (Completed)
- ✅ README with setup instructions
- ✅ PROJECT_OVERVIEW.md with architecture
- ✅ DEPLOYMENT.md with deployment methods
- ✅ Inline code documentation
- ✅ Configuration guide
- ✅ API documentation (OpenAPI)

### Code Quality Standards

| Tool | Purpose | Config |
|---|---|---|
| **ruff** | Linting | `pyproject.toml` [tool.ruff] |
| **mypy** | Type checking | `pyproject.toml` [tool.mypy] |
| **pytest** | Testing | `pyproject.toml` [tool.pytest.ini_options] |
| **pytest-cov** | Coverage | Target 80%+ coverage |

### Coding Conventions

1. **Naming:** snake_case for functions/variables, PascalCase for classes
2. **Docstrings:** Google-style docstrings on all public functions
3. **Type Hints:** All functions should have type hints
4. **Imports:** Organized in groups (stdlib, third-party, local)
5. **Constants:** UPPERCASE_WITH_UNDERSCORES
6. **Line Length:** 88 characters (Black compatible)

### Adding New Features

1. **Create branch:** `git checkout -b feature/your-feature`
2. **Write tests:** Add unit tests in `tests/unit/`
3. **Implement:** Add functionality in appropriate `src/` module
4. **Document:** Add docstrings and update README if needed
5. **Quality check:** Run linting, type checking, tests
6. **Commit:** `git commit -m "feat: description of change"`
7. **Push:** `git push origin feature/your-feature`
8. **Pull request:** Create PR for review

### Performance Considerations

| Component | Performance Target | Technique |
|---|---|---|
| Resume parsing | <200ms per file | Streaming extraction |
| Feature extraction | <500ms per resume | Batch embedding generation |
| Recommendation (≤1K jobs) | <1 second | Direct scoring |
| Recommendation (>1K jobs) | <1 second | FAISS pre-filtering |
| Batch processing | <5 seconds for 100 files | ThreadPoolExecutor concurrency |

### Scaling Strategies

1. **Job Catalog Scaling:**
   - Use FAISS for large job catalogs (>1,000)
   - Pre-filter top 500 before scoring

2. **Resume Processing:**
   - ThreadPoolExecutor for concurrent processing (up to 100 files)
   - Consider Celery for distributed task queue

3. **Model Training:**
   - Use GPU if available (PyTorch, TensorFlow)
   - Implement checkpointing for long training runs

4. **Storage:**
   - Current: SQLite (fine for 10K+ jobs)
   - Scale to: PostgreSQL for distributed access
   - Use S3/GCS for resume storage

---

## Summary

The **AI-Powered Resume Screening System** is a comprehensive, production-ready platform that:

- **Ingests** resumes in multiple formats via robust parsing
- **Processes** text through ML-powered NLP pipeline
- **Matches** candidates to jobs using hybrid scoring
- **Recommends** roles with explainable scores
- **Trains** custom models on labeled data
- **Evaluates** performance with comprehensive metrics
- **Exposes** functionality via REST API, CLI, and web UI
- **Scales** to handle large job catalogs and concurrent requests

The system is fully tested, documented, configurable, and ready for production deployment.

---

**Generated:** June 6, 2026  
**Version:** 2.0  
**Status:** Complete ✅
