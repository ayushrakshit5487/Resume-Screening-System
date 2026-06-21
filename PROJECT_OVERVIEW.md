# Project Overview — AI-Powered Resume Screening System

---

## What It Does

An end-to-end platform that ingests raw resumes, extracts structured features using NLP, and matches candidates to job roles with ranked, explainable recommendations. Designed to reduce manual recruiter effort by automating the screening process from raw file ingestion to scored, rationale-backed job-role suggestions.

---

## Architecture

The system exposes two runtime interfaces built on top of the same core library:

- **FastAPI backend** (`src/api/`) — REST API with auto-generated OpenAPI docs at `/docs`
- **Streamlit UI** (`app.py` + `pages/`) — recruiter-facing web interface

Both share the same processing pipeline:

```
Resume File
    ↓
ResumeParser      → extracts raw text + sections from PDF / DOCX / TXT
    ↓
TextCleaner       → denoises, normalizes, removes stop words
    ↓
FeatureExtractor  → 384-dim sentence embeddings + NER + skill matching
    ↓
Recommender       → scores against all job roles, returns ranked list
```

---

## Project Structure

```
Resume Screening System/
├── app.py                        # Streamlit UI entry point
├── config.yaml                   # All runtime configuration
├── pyproject.toml                # Build config + tool settings
├── requirements.txt              # Pinned Python dependencies
│
├── src/
│   ├── models.py                 # Shared Pydantic DTOs
│   ├── config.py                 # Config loader
│   ├── exceptions.py             # Custom exceptions
│   ├── nlp_engine.py             # NLP engine abstraction
│   ├── parser.py                 # Top-level parser entry
│   ├── report_generator.py       # PDF report generation
│   ├── cli.py                    # CLI entry point
│   │
│   ├── api/
│   │   ├── main.py               # FastAPI app factory
│   │   └── routes/
│   │       ├── resumes.py        # POST /resumes, GET /resumes/{id}
│   │       ├── jobs.py           # POST /jobs, GET /jobs/{id}
│   │       ├── recommendations.py# POST /recommendations
│   │       └── models.py         # POST /models/train, GET /models/{id}/eval
│   │
│   ├── pipeline/
│   │   ├── pipeline.py           # Orchestrator (parse → clean → extract)
│   │   ├── parser.py             # ResumeParser
│   │   ├── cleaner.py            # TextCleaner
│   │   └── extractor.py          # FeatureExtractor
│   │
│   ├── matching/
│   │   ├── recommender.py        # Recommender + FAISS routing
│   │   └── scoring.py            # Hybrid match score formula
│   │
│   ├── training/
│   │   ├── trainer.py            # ModelTrainer
│   │   ├── evaluator.py          # Evaluator (Precision/Recall/F1/MRR)
│   │   └── backends/
│   │       └── nlp_model.py      # HuggingFace + spaCy backends
│   │
│   └── storage/
│       ├── job_store.py          # JobRoleStore (SQLite)
│       ├── resume_store.py       # ResumeStore (filesystem JSON)
│       └── faiss_index.py        # FAISS vector index wrapper
│
├── pages/                        # Streamlit page modules
│   ├── home.py
│   ├── screen_resume.py
│   ├── bulk_ranking.py
│   ├── skill_gap.py
│   ├── job_recommender.py
│   ├── analytics_dashboard.py
│   └── candidate_comparison.py
│
├── tests/
│   ├── unit/                     # Component-level tests with mocks
│   ├── property/                 # Hypothesis property-based tests
│   └── integration/              # End-to-end + performance SLA tests
│
├── data/
│   ├── jobs.db                   # SQLite job role store
│   ├── resumes/                  # Stored resume feature sets (JSON)
│   └── skills_taxonomy.json      # Configurable skill taxonomy
│
└── datasets/
    ├── raw/                      # Raw resumes + job descriptions
    ├── processed/                # training_data / test_data / validation_data JSON
    └── schemas/                  # Dataset JSON schema definitions
```

---

## Core Components

| Layer | Location | Responsibility |
|---|---|---|
| Pipeline | `src/pipeline/` | Sequences Parser → Cleaner → Extractor; batch-processes up to 100 files concurrently via `ThreadPoolExecutor` |
| Matching | `src/matching/` | Hybrid scoring formula; FAISS pre-filter for catalogs > 1,000 jobs |
| Storage | `src/storage/` | SQLite for job roles; filesystem JSON for resume features; FAISS index on disk |
| Training | `src/training/` | Two pluggable NLP backends (HuggingFace / spaCy), switchable via `config.yaml` |
| API | `src/api/routes/` | Resumes, Jobs, Recommendations, Model train/eval endpoints |
| UI | `pages/` | 7 Streamlit pages — single screen, bulk rank, skill gap, analytics, recommender, comparison |
| CLI | `src/cli.py` | Offline processing: `process`, `recommend`, `train`, `evaluate` subcommands |

---

## Match Score Formula

```
match_score = clip(
    0.6 × cosine_similarity(resume_embedding, job_embedding)
  + 0.3 × jaccard(resume_skills, job_required_skills)
  + 0.1 × experience_alignment(resume_years, job_min_years),
  0.0, 1.0
)
```

| Component | Weight | Description |
|---|---|---|
| Semantic similarity | 60% | Cosine similarity of L2-normalized 384-dim sentence embeddings |
| Skill overlap | 30% | Jaccard index between candidate skills and job required skills |
| Experience fit | 10% | Proportional alignment — full score if candidate meets minimum years |

---

## Data Models (`src/models.py`)

| Model | Purpose |
|---|---|
| `ParsedResume` | Raw parser output — text, sections, file metadata |
| `FeatureSet` | Processed candidate representation — embedding, skills, entities, years |
| `JobRole` | Job position definition — title, description, required skills, min experience, embedding |
| `Recommendation` | Single ranked result — score, matched skills, natural-language rationale |
| `TrainingDataset` | Resume–job pairs with relevance labels (0.0–1.0) for model training |
| `TrainingSummary` | Post-training output — loss curve, final loss, duration |
| `EvaluationReport` | Model metrics — Precision, Recall, F1, MRR, optional k-fold scores |
| `BatchReport` | Batch processing summary — counts, failures, total duration |
| `PipelineResult` | Single-file pipeline output — FeatureSet or PipelineError |

---

## Storage Backends

| Entity | Backend | Location |
|---|---|---|
| Job Roles | SQLite | `data/jobs.db` |
| Resume Feature Sets | Filesystem JSON | `data/resumes/` |
| FAISS Vector Index | Filesystem `.faiss` | Configurable |
| Trained Model Artifacts | Filesystem | `models/` |

---

## Configuration (`config.yaml`)

```yaml
model:
  backend: "huggingface"          # "spacy" | "huggingface"
  embedding_model: "all-MiniLM-L6-v2"
  spacy_model: "en_core_web_sm"
  output_dir: "models/"

pipeline:
  max_file_size_mb: 10
  skills_taxonomy_path: "data/skills_taxonomy.json"

cleaner:
  language: "en"
  allowlist: [python, sql, aws, docker, kubernetes, ...]  # 40+ tech skills

recommender:
  top_n: 10

evaluator:
  f1_threshold: 0.70
  k_folds: 5

storage:
  jobs_db_path: "data/jobs.db"
  resumes_dir: "data/resumes/"
```

Switching NLP backend requires only a one-line change — no code modifications needed.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/resumes` | Upload and process a resume file |
| `GET` | `/resumes/{id}` | Retrieve stored resume features |
| `POST` | `/jobs` | Create a job role definition |
| `GET` | `/jobs/{id}` | Retrieve a job role |
| `POST` | `/recommendations` | Get ranked job matches for a candidate |
| `POST` | `/models/train` | Trigger NLP model training |
| `GET` | `/models/{id}/eval` | Retrieve model evaluation report |
| `POST` | `/batch` | Batch-process up to 100 resumes |

Interactive docs: `http://localhost:8000/docs`

---

## Streamlit UI Pages

| Page | Description |
|---|---|
| 🏠 Home | Dashboard with system metrics and quick-start guide |
| 📄 Single Resume Screen | Upload one resume, get instant ATS score + ranked recommendations |
| 📊 Bulk Resume Ranking | Upload multiple resumes, rank all against a job description |
| 🔍 Skill Gap Analysis | Visualize missing vs. matched skills against a target role |
| 💡 Job Role Recommender | Suggest roles from the job catalog for a given candidate |
| 📈 Analytics Dashboard | Skill frequency charts, experience distributions, dataset stats |
| ⚖️ Candidate Comparison | Side-by-side comparison of two or more candidates |

Run: `streamlit run app.py` → opens at `http://localhost:8501`

---

## Test Suite

```
tests/
├── unit/          # 7 files — component-level tests with mocks
├── property/      # 8 files — Hypothesis property-based tests (≥100 iterations each)
└── integration/   # 1 file  — end-to-end flow + performance SLA tests
```

| Command | Purpose |
|---|---|
| `pytest` | Run all tests |
| `pytest --cov=src --cov-fail-under=80` | Run with 80% coverage gate |
| `pytest tests/unit/` | Unit tests only |
| `pytest tests/property/` | Property-based tests only |
| `pytest tests/integration/` | Integration tests only |

---

## Tech Stack

| Component | Library |
|---|---|
| API Framework | FastAPI |
| UI Framework | Streamlit |
| PDF Parsing | PyMuPDF (`fitz`) |
| DOCX Parsing | python-docx |
| NLP / NER | spaCy `en_core_web_sm` |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` |
| Vector Search | FAISS (`faiss-cpu`) |
| Model Training | HuggingFace Transformers |
| Data Validation | Pydantic v2 |
| Testing | pytest + Hypothesis |
| Coverage | pytest-cov |
| Linting / Formatting | ruff |
| Type Checking | mypy (strict) |
| Storage | SQLite + Filesystem |

---

## System Requirements

- Python 3.10+
- 4-core CPU, 8 GB RAM (minimum for inference)
- ~2 GB disk space for model artifacts

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download spaCy model
python -m spacy download en_core_web_sm

# 3. Start the Streamlit UI
streamlit run app.py

# 4. Or start the API server
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```
