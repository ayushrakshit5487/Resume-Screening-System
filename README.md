# AI-Powered Resume Screening System

An AI-based platform that analyzes resumes and matches candidates with suitable job roles using Natural Language Processing (NLP) techniques. The system automates the screening process — from raw resume ingestion to ranked, explainable job-role recommendations — reducing manual effort and improving match quality for recruiters.

---

## Table of Contents

- [Features](#features)
- [Architecture Overview](#architecture-overview)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Starting the API Server](#starting-the-api-server)
  - [API Endpoints](#api-endpoints)
  - [CLI Usage](#cli-usage)
  - [Batch Processing](#batch-processing)
- [Model Training Workflow](#model-training-workflow)
- [Model Evaluation](#model-evaluation)
- [Running Tests](#running-tests)
- [Code Quality](#code-quality)
- [Tech Stack](#tech-stack)

---

## Features

- **Resume Parsing** — Extracts text and structured sections (Education, Experience, Skills, etc.) from PDF, DOCX, and TXT files
- **Text Cleaning & Normalization** — Removes noise (HTML, special characters, stop words) with an idempotent, configurable pipeline
- **Feature Extraction** — Produces 384-dim sentence embeddings, named entities (spaCy NER), skills matched against a taxonomy, and years of experience
- **Candidate-to-Role Matching** — Scores candidates against job roles using a weighted combination of semantic similarity, skill overlap, and experience alignment; returns ranked recommendations with natural-language rationale
- **Job Role Management** — CRUD API for job role definitions; FAISS index rebuilt automatically on updates
- **NLP Model Training** — Supports two interchangeable backends (spaCy pipeline, HuggingFace sentence-transformers) selectable via config
- **Model Evaluation** — Computes Precision, Recall, F1-Score, and MRR; supports k-fold cross-validation; produces structured JSON reports
- **Batch Processing** — Processes up to 100 resumes concurrently in a single API call
- **OpenAPI 3.0 Docs** — Auto-generated interactive documentation at `/docs`

---

## Architecture Overview

```
External Client
      │
      ▼ HTTP
┌─────────────┐
│  FastAPI    │  ← OpenAPI 3.0 docs at /docs
│  API Layer  │
└──────┬──────┘
       │
       ├──► Pipeline Orchestrator
       │         ├── Resume_Parser   (PyMuPDF / python-docx / built-in)
       │         ├── Text_Cleaner    (regex + spaCy stop words)
       │         └── Feature_Extractor (sentence-transformers + spaCy NER)
       │
       ├──► Recommender  ──► FAISS Index + NLP_Model
       ├──► Model_Trainer ──► Model Registry (filesystem)
       └──► Evaluator    ──► NLP_Model
```

**Match Score Formula:**
```
match_score = clip(
    0.6 × cosine_similarity(resume_embedding, job_embedding)
  + 0.3 × jaccard(resume_skills, job_required_skills)
  + 0.1 × experience_alignment(resume_years, job_min_years),
  0.0, 1.0
)
```

**Storage:**

| Entity | Backend |
|---|---|
| Job Roles | SQLite (`data/jobs.db`) |
| Resume Feature Sets | Filesystem JSON (`data/resumes/`) |
| FAISS Index | Filesystem (`.faiss` file) |
| Model Artifacts | Configurable directory (`models/`) |

---

## Project Structure

```
resume-screening-system/
├── src/
│   ├── api/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── routes/
│   │   │   ├── resumes.py       # POST /resumes, GET /resumes/{id}
│   │   │   ├── jobs.py          # POST /jobs, GET /jobs/{id}
│   │   │   ├── recommendations.py  # POST /recommendations
│   │   │   ├── models.py        # POST /models/train, GET /models/{id}/eval
│   │   │   └── batch.py         # POST /batch
│   │   └── models/              # Pydantic request/response schemas
│   ├── pipeline/
│   │   ├── pipeline.py          # Pipeline orchestrator
│   │   ├── parser.py            # Resume_Parser
│   │   ├── cleaner.py           # Text_Cleaner
│   │   └── extractor.py         # Feature_Extractor
│   ├── matching/
│   │   ├── recommender.py       # Recommender + FAISS integration
│   │   └── scoring.py           # Match score formula
│   ├── training/
│   │   ├── trainer.py           # Model_Trainer
│   │   ├── backends/
│   │   │   ├── spacy_model.py   # SpacyNLPModel
│   │   │   └── hf_model.py      # HuggingFaceNLPModel
│   │   └── evaluator.py         # Evaluator
│   ├── storage/
│   │   ├── job_store.py         # JobRoleStore (SQLite)
│   │   └── resume_store.py      # ResumeStore (filesystem)
│   └── config.py                # Config loader (config.yaml)
├── tests/
│   ├── unit/                    # Component-level unit tests
│   ├── property/                # Hypothesis property-based tests
│   ├── integration/             # End-to-end and performance tests
│   └── conftest.py
├── data/
│   ├── jobs.db                  # SQLite job role store (auto-created)
│   ├── resumes/                 # Stored resume feature sets (JSON)
│   └── skills_taxonomy.json     # Configurable skills taxonomy
├── models/                      # Trained model artifacts
├── config.yaml                  # Main configuration file
├── requirements.txt             # Pinned Python dependencies
├── pyproject.toml               # Build config + tool settings
└── README.md
```

---

## Requirements

- Python 3.10+
- 4-core CPU, 8 GB RAM (minimum for inference)
- ~2 GB disk space for model artifacts

---

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/your-org/resume-screening-system.git
cd resume-screening-system
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Download spaCy language model**

```bash
python -m spacy download en_core_web_sm
```

**5. (Optional) Download HuggingFace sentence-transformers model**

The model is downloaded automatically on first use. To pre-download:

```bash
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
```

**6. Initialize data directories**

```bash
mkdir -p data/resumes models
```

---

## Configuration

All runtime settings are controlled via `config.yaml`:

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
  allowlist: ["python", "sql", "aws", "docker", "kubernetes"]

recommender:
  top_n: 10

evaluator:
  f1_threshold: 0.70
  k_folds: 5

storage:
  jobs_db_path: "data/jobs.db"
  resumes_dir: "data/resumes/"
```

---

## Usage

### Starting the API Server

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

The interactive API docs are available at: `http://localhost:8000/docs`

### Starting the Streamlit UI

```bash
streamlit run app.py
```

The web UI opens at: `http://localhost:8501`

**Pages available:**
- 🏠 **Home** — dashboard with system metrics and quick start guide
- 📄 **Screen Resume** — upload a resume and get instant ranked recommendations
- 💼 **Manage Job Roles** — add, search, and delete job role definitions
- 📊 **Analytics** — skill frequency charts, experience distributions, dataset stats
- 🧠 **Model Training** — fine-tune the NLP model and run evaluation reports
- ⚙️ **Settings** — edit configuration without touching files directly

---

### API Endpoints

#### Upload a Resume

```bash
curl -X POST http://localhost:8000/resumes \
  -F "file=@/path/to/resume.pdf"
```

Response:
```json
{
  "resume_id": "a1b2c3d4-...",
  "skills": ["Python", "SQL", "Docker"],
  "years_experience": 5,
  "processing_time_seconds": 1.23
}
```

#### Create a Job Role

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Senior Data Engineer",
    "description": "Build and maintain data pipelines...",
    "required_skills": ["Python", "SQL", "Spark", "AWS"],
    "min_years_experience": 4
  }'
```

Response:
```json
{
  "job_id": "f9e8d7c6-...",
  "message": "Job role created successfully"
}
```

#### Get Recommendations for a Candidate

```bash
curl -X POST http://localhost:8000/recommendations \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "a1b2c3d4-...",
    "top_n": 5
  }'
```

Response:
```json
{
  "resume_id": "a1b2c3d4-...",
  "recommendations": [
    {
      "job_role_id": "f9e8d7c6-...",
      "title": "Senior Data Engineer",
      "match_score": 0.87,
      "matched_skills": ["Python", "SQL", "AWS"],
      "rationale": "Strong match on skills: Python, SQL, AWS. Experience (5 yrs) meets minimum requirement (4 yrs)."
    }
  ],
  "processing_time_seconds": 0.45
}
```

#### Retrieve a Job Role

```bash
curl http://localhost:8000/jobs/f9e8d7c6-...
```

#### Get Model Evaluation Report

```bash
curl http://localhost:8000/models/my-model-v1/eval
```

---

### CLI Usage

A CLI is provided for offline processing without starting the API server.

**Process a single resume:**

```bash
python -m src.cli process --file resume.pdf --output result.json
```

**Process a directory of resumes:**

```bash
python -m src.cli process --dir ./resumes/ --output results/
```

**Get recommendations for a processed resume:**

```bash
python -m src.cli recommend --resume-id a1b2c3d4 --top-n 10
```

**Train a model:**

```bash
python -m src.cli train \
  --dataset data/training_data.json \
  --backend huggingface \
  --output models/v2/
```

**Evaluate a model:**

```bash
python -m src.cli evaluate \
  --model models/v2/ \
  --test-data data/test_data.json \
  --output reports/eval_v2.json
```

---

### Batch Processing

Upload and process multiple resumes in one request (up to 100 files):

```bash
curl -X POST http://localhost:8000/batch \
  -F "files=@resume1.pdf" \
  -F "files=@resume2.docx" \
  -F "files=@resume3.txt"
```

Response:
```json
{
  "total_submitted": 3,
  "successful": 2,
  "failed": 1,
  "failures": [
    {
      "stage": "parser",
      "reason": "File is password-protected",
      "file_name": "resume3.txt"
    }
  ],
  "total_duration_seconds": 4.12
}
```

---

## Model Training Workflow

The system supports two NLP model backends. Select the backend in `config.yaml` before training.

### 1. Prepare a Training Dataset

Training data is a JSON file of resume–job role pairs with relevance labels (0.0 = not relevant, 1.0 = highly relevant):

```json
{
  "examples": [
    {
      "resume_text": "Experienced Python developer with 5 years...",
      "job_role_id": "f9e8d7c6-...",
      "relevance_label": 0.9
    },
    {
      "resume_text": "Marketing specialist with 3 years...",
      "job_role_id": "f9e8d7c6-...",
      "relevance_label": 0.1
    }
  ],
  "metadata": {
    "source": "internal",
    "version": "1.0",
    "created_at": "2026-05-27"
  }
}
```

> **Note:** A minimum of 50 labeled examples is recommended. The system will log a warning if fewer are provided.

### 2. Run Training

**Via CLI:**
```bash
python -m src.cli train \
  --dataset data/training_data.json \
  --backend huggingface \
  --epochs 10 \
  --batch-size 32 \
  --output models/v1/
```

**Via API:**
```bash
curl -X POST http://localhost:8000/models/train \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_path": "data/training_data.json",
    "backend": "huggingface",
    "epochs": 10,
    "output_dir": "models/v1/"
  }'
```

### 3. Review Training Summary

Training produces a summary with loss curve, final loss, and duration:

```json
{
  "model_id": "hf-model-20260527-143022",
  "backend": "huggingface",
  "loss_curve": [0.82, 0.61, 0.45, 0.34, 0.28],
  "final_loss": 0.28,
  "duration_seconds": 142.7,
  "training_examples": 500
}
```

### 4. Switch Backends

To switch from HuggingFace to spaCy, update `config.yaml`:

```yaml
model:
  backend: "spacy"
```

No code changes are required.

---

## Model Evaluation

Evaluate a trained model against a held-out test set:

```bash
python -m src.cli evaluate \
  --model models/v1/ \
  --test-data data/test_data.json \
  --output reports/eval_v1.json
```

The evaluation report is a structured JSON document:

```json
{
  "model_id": "hf-model-20260527-143022",
  "timestamp": "2026-05-27T15:00:00Z",
  "precision": 0.84,
  "recall": 0.79,
  "f1_score": 0.81,
  "mrr": 0.76,
  "k_fold_scores": null,
  "below_threshold": false
}
```

**K-fold cross-validation** (when no separate test split is available):

```bash
python -m src.cli evaluate \
  --model models/v1/ \
  --dataset data/all_data.json \
  --k-folds 5 \
  --output reports/eval_kfold.json
```

> A warning is emitted if F1-Score falls below the configured threshold (default: 0.70).

---

## Running Tests

**Run all tests:**

```bash
pytest
```

**Run with coverage report:**

```bash
pytest --cov=src --cov-report=term-missing --cov-fail-under=80
```

**Run only unit tests:**

```bash
pytest tests/unit/
```

**Run property-based tests:**

```bash
pytest tests/property/
```

**Run integration tests:**

```bash
pytest tests/integration/
```

**Run a specific test file:**

```bash
pytest tests/unit/test_text_cleaner.py -v
```

The test suite is organized into three layers:

| Layer | Location | Purpose |
|---|---|---|
| Unit | `tests/unit/` | Component-level tests with mocks |
| Property | `tests/property/` | Hypothesis-based correctness properties (≥100 iterations each) |
| Integration | `tests/integration/` | End-to-end flows and performance SLAs |

---

## Code Quality

**Lint with ruff:**

```bash
ruff check src/ tests/
```

**Format with ruff:**

```bash
ruff format src/ tests/
```

**Type checking with mypy:**

```bash
mypy src/
```

All public modules, classes, and functions include Google-style docstrings. Dependencies are pinned in `requirements.txt`.

---

## Tech Stack

| Component | Library |
|---|---|
| API Framework | [FastAPI](https://fastapi.tiangolo.com/) |
| PDF Parsing | [PyMuPDF](https://pymupdf.readthedocs.io/) (`fitz`) |
| DOCX Parsing | [python-docx](https://python-docx.readthedocs.io/) |
| NLP / NER | [spaCy](https://spacy.io/) (`en_core_web_sm`) |
| Embeddings | [sentence-transformers](https://www.sbert.net/) (`all-MiniLM-L6-v2`) |
| Vector Search | [FAISS](https://github.com/facebookresearch/faiss) |
| Model Training | [HuggingFace Transformers](https://huggingface.co/docs/transformers) |
| Data Validation | [Pydantic](https://docs.pydantic.dev/) |
| Testing | [pytest](https://pytest.org/) + [Hypothesis](https://hypothesis.readthedocs.io/) |
| Coverage | [pytest-cov](https://pytest-cov.readthedocs.io/) |
| Linting | [ruff](https://docs.astral.sh/ruff/) |
| Storage | SQLite + Filesystem |
