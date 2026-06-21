# Design Document: AI-Powered Resume Screening System

## Overview

The AI-Powered Resume Screening System is a Python-based platform that automates candidate-to-role matching using NLP. It ingests raw resume documents (PDF, DOCX, TXT), runs them through a sequential preprocessing pipeline (parsing → cleaning → feature extraction), and uses trained NLP models to produce ranked job-role recommendations with explainable match rationale.

The system is exposed as an HTTP API (FastAPI) with OpenAPI 3.0 documentation and supports both single-resume and batch processing modes. Two interchangeable model backends are supported: a spaCy pipeline and a HuggingFace transformer (sentence-transformers), selectable via configuration without code changes.

### Key Design Goals

- **Modularity**: Each component (parser, cleaner, extractor, trainer, evaluator, recommender) is independently testable and replaceable.
- **Correctness**: Match scores are deterministic and bounded to [0.0, 1.0]; evaluation metrics are reproducible.
- **Performance**: Single-resume feature extraction completes within 5 seconds; matching across 1,000 roles completes within 10 seconds.
- **Extensibility**: New model backends, file formats, and skills taxonomies can be added without modifying existing components.

### Research Findings

The following findings from technical research inform the design:

- **Sentence Transformers** (e.g., `all-MiniLM-L6-v2`) produce 384-dimensional dense vectors suitable for cosine similarity matching between resume and job description text. Fine-tuned variants for resume-job matching exist on HuggingFace Hub. ([HuggingFace sentence-transformers](https://huggingface.co/sentence-transformers))
- **FAISS** (Facebook AI Similarity Search) enables sub-second approximate nearest-neighbor search over thousands of job embeddings, making it the right choice for the 1,000-role matching SLA. ([FAISS GitHub](https://github.com/facebookresearch/faiss))
- **spaCy** provides a production-grade NER pipeline for extracting persons, organizations, locations, dates, and skills. The `spacy-huggingface-pipelines` package allows HuggingFace transformer models to be used as spaCy components. ([spaCy HuggingFace integration](https://github.com/explosion/spacy-huggingface-pipelines))
- **FastAPI** with async endpoints and thread-pool offloading for synchronous NLP libraries (spaCy, PyMuPDF) avoids event-loop blocking. Background tasks handle batch processing without an external queue for the target scale. ([FastAPI document analysis patterns](https://markaicode.com/usecases/fastapi-for-document-analysis/))
- **PyMuPDF** (`fitz`) and **python-docx** are the standard libraries for PDF and DOCX text extraction respectively.

---

## Architecture

The system follows a layered architecture with clear separation between the HTTP API layer, the domain service layer, and the infrastructure/storage layer.

```mermaid
graph TD
    Client["External Client (Recruiter / Developer)"]
    API["API Layer\n(FastAPI)"]
    Pipeline["Pipeline Orchestrator"]
    Parser["Resume_Parser"]
    Cleaner["Text_Cleaner"]
    Extractor["Feature_Extractor"]
    Recommender["Recommender"]
    Trainer["Model_Trainer"]
    Evaluator["Evaluator"]
    ModelRegistry["Model Registry\n(filesystem)"]
    JobStore["Job Role Store\n(in-memory / SQLite)"]
    ResumeStore["Resume Store\n(in-memory / filesystem)"]
    FAISS["FAISS Index\n(job embeddings)"]
    NLPModel["NLP_Model\n(spaCy | HuggingFace)"]

    Client -->|HTTP| API
    API --> Pipeline
    API --> Recommender
    API --> Trainer
    API --> Evaluator
    API --> JobStore
    Pipeline --> Parser
    Pipeline --> Cleaner
    Pipeline --> Extractor
    Extractor --> NLPModel
    Recommender --> FAISS
    Recommender --> NLPModel
    Recommender --> JobStore
    Trainer --> NLPModel
    Trainer --> ModelRegistry
    Evaluator --> NLPModel
    NLPModel --> ModelRegistry
    JobStore --> FAISS
```

### Component Interaction Flow (Single Resume)

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant P as Pipeline
    participant Pa as Resume_Parser
    participant Cl as Text_Cleaner
    participant Fe as Feature_Extractor
    participant Re as Recommender

    C->>A: POST /resumes (multipart/form-data)
    A->>P: run(file)
    P->>Pa: parse(file) → raw_text, sections
    Pa-->>P: ParsedResume
    P->>Cl: clean(raw_text) → clean_text
    Cl-->>P: str
    P->>Fe: extract(clean_text) → FeatureSet
    Fe-->>P: FeatureSet
    P-->>A: FeatureSet + resume_id
    A->>Re: recommend(resume_id, top_n)
    Re-->>A: List[Recommendation]
    A-->>C: 200 JSON
```

### Batch Processing Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant B as BatchProcessor
    participant P as Pipeline

    C->>A: POST /batch (multipart/form-data, N files)
    A->>B: process_batch(files)
    B->>B: ThreadPoolExecutor(max_workers=cpu_count)
    loop For each file (concurrent)
        B->>P: run(file)
        P-->>B: FeatureSet | PipelineError
    end
    B-->>A: BatchReport
    A-->>C: 200 JSON
```

---

## Components and Interfaces

### Resume_Parser

Responsible for extracting raw text and identifying structural sections from resume files.

```python
class ParsedResume:
    file_name: str
    raw_text: str          # UTF-8 encoded full text
    sections: dict[str, str]  # e.g. {"Education": "...", "Experience": "..."}
    file_size_bytes: int

class ResumeParser:
    def parse(self, file_path: str | Path) -> ParsedResume:
        """Parse a resume file and return structured content.

        Raises:
            FileSizeError: if file exceeds 10 MB.
            UnsupportedFormatError: if format is not PDF, DOCX, or TXT.
            CorruptFileError: if file cannot be read (corrupt, password-protected).
        """
```

**Format dispatch strategy**: A `_PARSERS` registry maps file extensions to handler functions:
- `.pdf` → PyMuPDF (`fitz.open`)
- `.docx` → `python-docx` (`Document`)
- `.txt` → built-in `open` with UTF-8 encoding

**Section detection**: Regex-based heuristic matching against a canonical section header list (`EDUCATION`, `EXPERIENCE`, `SKILLS`, `SUMMARY`, `CERTIFICATIONS`, etc.) using case-insensitive matching.

---

### Text_Cleaner

Normalizes raw resume text for downstream NLP processing.

```python
class CleanerConfig:
    language: str = "en"           # determines stop-word list
    allowlist: list[str] = []      # domain tokens to preserve

class TextCleaner:
    def __init__(self, config: CleanerConfig): ...

    def clean(self, text: str) -> str:
        """Apply full cleaning pipeline: HTML removal → special char removal →
        whitespace normalization → lowercase → stop-word removal → allowlist preservation.

        This operation is idempotent: clean(clean(x)) == clean(x) for all valid x.
        """
```

**Cleaning pipeline steps** (applied in order):
1. Strip HTML tags via `re.sub(r'<[^>]+>', '', text)`
2. Remove non-printable characters via `re.sub(r'[^\x20-\x7E]', ' ', text)`
3. Collapse whitespace: `re.sub(r'\s+', ' ', text).strip()`
4. Lowercase: `text.lower()`
5. Tokenize and remove stop words (spaCy `en_core_web_sm` stop-word set)
6. Re-join, preserving allowlist tokens (checked before stop-word removal)

**Idempotency guarantee**: Steps 1–6 are all idempotent individually and compose to an idempotent function. Lowercasing and whitespace normalization are naturally idempotent; stop-word removal on already-cleaned text removes no additional tokens.

---

### Feature_Extractor

Transforms cleaned text into a structured feature set for model consumption.

```python
class FeatureSet:
    resume_id: str
    embedding: list[float]          # fixed-dim dense vector (e.g., 384-dim)
    entities: dict[str, list[str]]  # {"PERSON": [...], "ORG": [...], "SKILL": [...]}
    skills: list[str]               # matched against skills taxonomy
    years_experience: int | None    # None if not determinable

class FeatureExtractor:
    def __init__(self, embedding_model: str, spacy_model: str,
                 skills_taxonomy: list[str]): ...

    def extract(self, clean_text: str, resume_id: str) -> FeatureSet:
        """Extract all features from cleaned resume text.

        Completes within 5 seconds on 4-core CPU / 8 GB RAM.
        Logs a warning and sets years_experience=None if experience cannot be parsed.
        """
```

**Embedding**: Uses `sentence_transformers.SentenceTransformer.encode()` — produces a normalized 384-dim vector by default (`all-MiniLM-L6-v2`).

**NER**: spaCy `en_core_web_sm` pipeline with custom `SKILL` entity type added via a `PhraseMatcher` component over the skills taxonomy.

**Experience extraction**: Regex pattern matching on date ranges (e.g., `Jan 2019 – Mar 2022`, `2018-2021`) in the Experience section; sums durations in years.

**Skills taxonomy**: Loaded from a configurable JSON file; matched case-insensitively against tokens.

---

### NLP_Model (Backend Abstraction)

An abstract base class defines the model interface; concrete implementations provide spaCy and HuggingFace backends.

```python
from abc import ABC, abstractmethod

class NLPModel(ABC):
    @abstractmethod
    def encode(self, texts: list[str]) -> list[list[float]]:
        """Encode a list of texts into embedding vectors."""

    @abstractmethod
    def train(self, dataset: TrainingDataset, config: TrainingConfig) -> TrainingSummary:
        """Fine-tune or train the model on a labeled dataset."""

    @abstractmethod
    def save(self, output_dir: str | Path) -> None:
        """Persist model artifacts to disk."""

    @abstractmethod
    def load(self, model_dir: str | Path) -> None:
        """Load model artifacts from disk."""

class SpacyNLPModel(NLPModel):
    """spaCy pipeline backend using en_core_web_sm or custom trained pipeline."""

class HuggingFaceNLPModel(NLPModel):
    """HuggingFace sentence-transformers backend."""
```

**Backend selection**: Controlled by `config.yaml` key `model.backend: "spacy" | "huggingface"`. A factory function `create_model(config) -> NLPModel` instantiates the correct class.

---

### Model_Trainer

Orchestrates model training and artifact persistence.

```python
class TrainingConfig:
    backend: str              # "spacy" | "huggingface"
    output_dir: str
    epochs: int = 10
    batch_size: int = 32
    learning_rate: float = 2e-5

class TrainingSummary:
    model_id: str
    backend: str
    loss_curve: list[float]   # loss value per epoch
    final_loss: float
    duration_seconds: float
    training_examples: int

class ModelTrainer:
    def train(self, dataset: TrainingDataset,
              config: TrainingConfig) -> TrainingSummary:
        """Train or fine-tune the NLP model.

        Logs a warning if dataset contains fewer than 50 examples.
        Persists artifacts to config.output_dir on completion.
        """
```

**spaCy backend**: Uses `spacy.training.Example` objects and `nlp.update()` loop with `minibatch`.

**HuggingFace backend**: Uses `sentence_transformers.SentenceTransformer` with `CosineSimilarityLoss` and the `SentenceTransformerTrainer` API.

---

### Evaluator

Computes and reports model performance metrics.

```python
class EvaluationReport:
    model_id: str
    timestamp: str            # ISO 8601
    precision: float
    recall: float
    f1_score: float
    mrr: float                # Mean Reciprocal Rank
    k_fold_scores: list[float] | None  # per-fold F1 if k-fold was used
    below_threshold: bool     # True if F1 < configured threshold

class Evaluator:
    def __init__(self, f1_threshold: float = 0.70, k: int = 5): ...

    def evaluate(self, model: NLPModel,
                 test_dataset: LabeledDataset) -> EvaluationReport:
        """Compute Precision, Recall, F1, and MRR on the test set.

        Deterministic: same model + dataset always produces identical metrics.
        Emits a warning if F1 < f1_threshold.
        """

    def cross_validate(self, model: NLPModel,
                       dataset: LabeledDataset) -> EvaluationReport:
        """Run k-fold cross-validation and return aggregated metrics."""
```

**Determinism**: Achieved by fixing random seeds (`random.seed(42)`, `numpy.random.seed(42)`) before any shuffle operations and using scikit-learn's `StratifiedKFold` with `shuffle=False` for cross-validation splits.

**MRR computation**: For each query resume, rank all job roles by predicted score; MRR = mean of 1/rank for the first relevant result.

---

### Recommender

Generates ranked job-role recommendations for a candidate.

```python
class Recommendation:
    job_role_id: str
    title: str
    match_score: float        # in [0.0, 1.0]
    matched_skills: list[str]
    rationale: str            # natural-language explanation

class Recommender:
    def __init__(self, model: NLPModel, job_store: JobRoleStore,
                 faiss_index: FAISSIndex): ...

    def recommend(self, feature_set: FeatureSet,
                  top_n: int = 10) -> list[Recommendation]:
        """Return top-N job role recommendations ranked by match score.

        Match score combines:
          - semantic_similarity (cosine, weight 0.6)
          - skill_overlap (Jaccard, weight 0.3)
          - experience_alignment (normalized delta, weight 0.1)

        All scores are clipped to [0.0, 1.0].
        Returns results within 10 s for ≤1,000 roles; 30 s for larger catalogs.
        """
```

**Scoring formula**:
```
match_score = clip(
    0.6 * cosine_similarity(resume_embedding, job_embedding)
  + 0.3 * jaccard(resume_skills, job_required_skills)
  + 0.1 * experience_alignment(resume_years, job_min_years),
  0.0, 1.0
)
```

**FAISS integration**: Job embeddings are pre-indexed in a `faiss.IndexFlatIP` (inner product, equivalent to cosine on normalized vectors). On job role creation/update, the index is rebuilt within 30 seconds.

**Rationale generation**: Template-based string construction listing matched skills and experience alignment, e.g., `"Strong match on skills: Python, SQL. Experience (5 yrs) meets minimum requirement (3 yrs)."`.

---

### Pipeline Orchestrator

Chains the three preprocessing stages into a single callable.

```python
class PipelineResult:
    resume_id: str
    feature_set: FeatureSet | None
    error: PipelineError | None   # set if any stage failed

class PipelineError:
    stage: str                    # "parser" | "cleaner" | "extractor"
    reason: str
    file_name: str

class Pipeline:
    def __init__(self, parser: ResumeParser, cleaner: TextCleaner,
                 extractor: FeatureExtractor): ...

    def run(self, file_path: str | Path) -> PipelineResult:
        """Execute parser → cleaner → extractor in sequence.

        On any stage failure: halts, returns PipelineError, does not persist partial results.
        """

    def run_batch(self, file_paths: list[str | Path],
                  max_workers: int | None = None) -> BatchReport:
        """Process up to 100 resumes concurrently using ThreadPoolExecutor.

        Returns BatchReport with success count, failure count, and total duration.
        """
```

---

### API Layer

FastAPI application exposing all system capabilities over HTTP.

```python
# Endpoint summary
POST   /resumes                  # Upload resume (multipart/form-data) → run pipeline
GET    /resumes/{resume_id}      # Retrieve stored feature set
POST   /jobs                     # Submit job role definition
GET    /jobs/{job_id}            # Retrieve job role record
POST   /recommendations          # Get ranked recommendations for a resume
POST   /models/train             # Trigger model training
GET    /models/{model_id}/eval   # Retrieve evaluation report
POST   /batch                    # Batch resume upload and processing
GET    /docs                     # OpenAPI 3.0 specification (auto-generated)
```

**Error handling**: Pydantic validation errors → 400; missing resources → 404; unhandled exceptions → 500 (stack trace logged, generic message returned).

**Async strategy**: CPU-bound NLP operations (parsing, embedding) are offloaded to a `ThreadPoolExecutor` via `asyncio.get_event_loop().run_in_executor()` to avoid blocking the event loop.

---

## Data Models

### Job Role

```python
class JobRole:
    job_id: str                    # UUID, system-generated
    title: str                     # non-empty
    description: str               # non-empty
    required_skills: list[str]     # non-empty list
    min_years_experience: int      # >= 0
    embedding: list[float] | None  # computed on creation/update
    created_at: str                # ISO 8601
    updated_at: str                # ISO 8601
```

### Training Dataset

```python
class TrainingExample:
    resume_text: str
    job_role_id: str
    relevance_label: float   # 0.0 (not relevant) to 1.0 (highly relevant)

class TrainingDataset:
    examples: list[TrainingExample]
    metadata: dict           # source, version, creation date
```

### Batch Report

```python
class BatchReport:
    total_submitted: int
    successful: int
    failed: int
    failures: list[PipelineError]
    total_duration_seconds: float
```

### API Request / Response Models

```python
# Job role creation
class JobRoleCreateRequest:
    title: str
    description: str
    required_skills: list[str]
    min_years_experience: int

class JobRoleCreateResponse:
    job_id: str
    message: str

# Recommendation request
class RecommendationRequest:
    resume_id: str
    top_n: int = 10

class RecommendationResponse:
    resume_id: str
    recommendations: list[Recommendation]
    processing_time_seconds: float
```

### Storage

For the initial implementation, storage uses lightweight in-process backends:

| Entity | Storage | Notes |
|---|---|---|
| Job Roles | SQLite via `sqlite3` | Persisted to `data/jobs.db` |
| Resume Feature Sets | Filesystem (JSON) | Stored in `data/resumes/{resume_id}.json` |
| FAISS Index | Filesystem (`.faiss` file) | Rebuilt on job role changes |
| Model Artifacts | Filesystem | Stored in configurable `models/` directory |

The storage layer is abstracted behind repository interfaces (`JobRoleStore`, `ResumeStore`) to allow future migration to PostgreSQL or a vector database without changing domain logic.

---

## Correctness Properties


*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Resume Text Extraction Round-Trip

*For any* valid resume file (PDF, DOCX, or TXT) containing known text content, parsing the file and returning the result SHALL produce a UTF-8 encoded string that contains the original text content.

**Validates: Requirements 1.2**

---

### Property 2: Section Detection Completeness

*For any* resume file constructed with a random subset of canonical section headers (Education, Experience, Skills, Summary, Certifications), the Resume_Parser SHALL identify and label every section header that is present in the file.

**Validates: Requirements 1.3**

---

### Property 3: Invalid File Error Identification

*For any* file input that is corrupt, uses an unsupported format extension, or is password-protected, the Resume_Parser SHALL raise an error whose message identifies the file name and the specific reason for failure.

**Validates: Requirements 1.4**

---

### Property 4: File Size Boundary Enforcement

*For any* file whose size exceeds 10 MB, the Resume_Parser SHALL reject it and return an error message referencing the size limit; for any file at or below 10 MB, the parser SHALL not reject it on size grounds.

**Validates: Requirements 1.5**

---

### Property 5: Text Cleaning Output Invariants

*For any* raw text input, the Text_Cleaner output SHALL satisfy all of the following simultaneously:
- Contains no HTML tags (no `<...>` patterns)
- Contains no sequences of more than one consecutive whitespace character
- Is entirely lowercase (output equals `output.lower()`)
- Contains no tokens from the configured stop-word list
- Contains all tokens from the configured allowlist that were present in the input

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5**

---

### Property 6: Text Cleaner Idempotency

*For any* valid text input `x`, applying the Text_Cleaner twice SHALL produce the same result as applying it once: `clean(clean(x)) == clean(x)`.

**Validates: Requirements 2.6**

---

### Property 7: Embedding Dimension Consistency

*For any* cleaned resume text string (regardless of length or content), the Feature_Extractor SHALL produce an embedding vector whose dimension is equal to the configured fixed dimension (e.g., 384 for `all-MiniLM-L6-v2`).

**Validates: Requirements 3.1**

---

### Property 8: Skills Taxonomy Extraction Completeness

*For any* cleaned text constructed by embedding a random subset of skills from the configured taxonomy, the Feature_Extractor SHALL include every embedded taxonomy skill in the returned skills list.

**Validates: Requirements 3.3**

---

### Property 9: Experience Years Non-Negativity

*For any* cleaned resume text containing parseable date ranges in the Experience section, the Feature_Extractor SHALL return a `years_experience` value that is a non-negative integer.

**Validates: Requirements 3.4**

---

### Property 10: Job Role Creation Round-Trip

*For any* valid job role definition (with non-empty title, description, required skills, and non-negative min_years_experience), submitting it to the system SHALL return a unique identifier, and retrieving the record by that identifier SHALL return a record whose fields match the submitted definition exactly.

**Validates: Requirements 4.3, 4.4**

---

### Property 11: Job Role ID Uniqueness

*For any* collection of N valid job role definitions submitted to the system, all N returned job role identifiers SHALL be distinct.

**Validates: Requirements 4.3**

---

### Property 12: Match Score Range

*For any* valid candidate feature set and any active job role catalog, every Match_Score returned by the Recommender SHALL be a value in the closed interval [0.0, 1.0].

**Validates: Requirements 5.6**

---

### Property 13: Recommendation Ordering

*For any* valid candidate feature set, the recommendations returned by the Recommender SHALL be sorted in non-increasing order of Match_Score (i.e., `scores[i] >= scores[i+1]` for all consecutive pairs).

**Validates: Requirements 5.2**

---

### Property 14: Recommendation Field Completeness

*For any* recommendation result returned by the Recommender, every item in the result list SHALL contain non-null, non-empty values for: `job_role_id`, `title`, `match_score`, `matched_skills`, and `rationale`.

**Validates: Requirements 5.4**

---

### Property 15: Training Summary Completeness

*For any* valid training dataset and training configuration, a completed training run SHALL return a TrainingSummary containing: a non-empty `model_id`, a non-empty `loss_curve` list, a finite `final_loss`, and a positive `duration_seconds`.

**Validates: Requirements 6.4**

---

### Property 16: Model Artifact Persistence

*For any* valid training configuration specifying an output directory, after training completes the output directory SHALL contain at least one model artifact file.

**Validates: Requirements 6.3**

---

### Property 17: Evaluation Report Completeness and Validity

*For any* trained model and labeled test dataset, the Evaluator SHALL produce a report where: `precision`, `recall`, `f1_score`, and `mrr` are all present and in the range [0.0, 1.0]; `model_id` and `timestamp` are non-empty strings; and the report is serializable to valid JSON.

**Validates: Requirements 7.1, 7.2**

---

### Property 18: Evaluation Determinism

*For any* trained model and labeled test dataset, running the Evaluator twice on the same inputs SHALL produce identical values for `precision`, `recall`, `f1_score`, and `mrr`.

**Validates: Requirements 7.5**

---

### Property 19: API Malformed JSON Returns 400

*For any* string that is not valid JSON submitted as the request body to a JSON-accepting API endpoint, the API SHALL return an HTTP 400 response.

**Validates: Requirements 8.3**

---

### Property 20: API Non-Existent Resource Returns 404

*For any* resource identifier (resume ID or job role ID) that does not exist in the system, a GET request to the corresponding endpoint SHALL return an HTTP 404 response.

**Validates: Requirements 8.4**

---

### Property 21: API Internal Error Response Safety

*For any* internal processing error triggered during request handling, the API SHALL return an HTTP 500 response whose body does not contain stack trace details, file paths, or internal module names.

**Validates: Requirements 8.6**

---

### Property 22: Pipeline Stage Error Attribution

*For any* pipeline invocation where exactly one stage (parser, cleaner, or extractor) raises an error, the returned PipelineError SHALL identify the name of the failed stage and include a non-empty reason string.

**Validates: Requirements 9.3**

---

### Property 23: Batch Report Count Accuracy

*For any* batch of resume files (mix of valid and invalid), the BatchReport returned by the pipeline SHALL satisfy: `successful + failed == total_submitted`, and `total_duration_seconds > 0`.

**Validates: Requirements 9.5**

---

## Error Handling

### Error Taxonomy

| Error Class | HTTP Status | Trigger | Response |
|---|---|---|---|
| `FileSizeError` | 400 | File > 10 MB | `{"error": "FILE_TOO_LARGE", "detail": "File exceeds 10 MB limit"}` |
| `UnsupportedFormatError` | 400 | Non-PDF/DOCX/TXT | `{"error": "UNSUPPORTED_FORMAT", "detail": "Supported: pdf, docx, txt"}` |
| `CorruptFileError` | 400 | Unreadable file | `{"error": "CORRUPT_FILE", "detail": "<file_name>: <reason>"}` |
| `ValidationError` | 400 | Missing/empty required fields | `{"error": "VALIDATION_ERROR", "fields": {"title": "required"}}` |
| `NotFoundError` | 404 | Unknown resource ID | `{"error": "NOT_FOUND", "detail": "Resource <id> not found"}` |
| `PipelineError` | 422 | Stage failure | `{"error": "PIPELINE_FAILED", "stage": "<stage>", "reason": "<reason>"}` |
| `InternalError` | 500 | Unhandled exception | `{"error": "INTERNAL_ERROR", "detail": "An unexpected error occurred"}` |

### Error Handling Principles

1. **No internal leakage**: HTTP 500 responses never include stack traces, file paths, or module names in the response body. Full stack traces are written to the server log only.
2. **Fail-fast in pipeline**: If any stage raises an exception, the pipeline immediately halts and returns a `PipelineError`. No partial results are persisted.
3. **Structured error responses**: All error responses follow the `{"error": "<CODE>", "detail": "..."}` schema, enabling programmatic error handling by API clients.
4. **Warning vs. error distinction**: Conditions that degrade quality but do not prevent execution (< 50 training examples, F1 below threshold, unparseable experience) emit log warnings at `WARNING` level but do not raise exceptions.
5. **Logging**: All errors are logged with `logging.exception()` to capture the full traceback. Log entries include a request ID for correlation.

---

## Testing Strategy

### Overview

The testing strategy uses a dual approach: **property-based tests** for universal correctness properties and **example-based unit/integration tests** for specific behaviors, edge cases, and performance requirements.

### Property-Based Testing

**Library**: [`hypothesis`](https://hypothesis.readthedocs.io/) (Python) — the standard PBT library for Python with rich strategy support.

**Configuration**: Each property test runs a minimum of **100 iterations** (`@settings(max_examples=100)`).

**Tag format**: Each property test is annotated with:
```python
# Feature: ai-resume-screening, Property <N>: <property_text>
```

**Properties to implement** (one `@given` test per property):

| Property | Component | Key Strategy |
|---|---|---|
| P1: Resume text round-trip | Resume_Parser | `st.text()` → write to temp TXT file |
| P2: Section detection completeness | Resume_Parser | `st.lists(st.sampled_from(SECTION_HEADERS))` |
| P3: Invalid file error identification | Resume_Parser | `st.sampled_from(INVALID_EXTENSIONS)` |
| P4: File size boundary enforcement | Resume_Parser | `st.integers(min_value=0, max_value=20*1024*1024)` |
| P5: Text cleaning output invariants | Text_Cleaner | `st.text()` with HTML injection |
| P6: Text cleaner idempotency | Text_Cleaner | `st.text()` |
| P7: Embedding dimension consistency | Feature_Extractor | `st.text(min_size=1)` |
| P8: Skills taxonomy extraction | Feature_Extractor | `st.lists(st.sampled_from(TAXONOMY))` |
| P9: Experience years non-negativity | Feature_Extractor | Generated date-range strings |
| P10: Job role creation round-trip | API + JobStore | `st.builds(JobRoleCreateRequest, ...)` |
| P11: Job role ID uniqueness | API + JobStore | `st.lists(st.builds(JobRoleCreateRequest, ...), min_size=2)` |
| P12: Match score range | Recommender | `st.builds(FeatureSet, ...)` |
| P13: Recommendation ordering | Recommender | `st.builds(FeatureSet, ...)` |
| P14: Recommendation field completeness | Recommender | `st.builds(FeatureSet, ...)` |
| P15: Training summary completeness | Model_Trainer | `st.lists(st.builds(TrainingExample, ...), min_size=50)` |
| P16: Model artifact persistence | Model_Trainer | `st.builds(TrainingConfig, ...)` |
| P17: Evaluation report completeness | Evaluator | `st.lists(st.builds(LabeledExample, ...), min_size=10)` |
| P18: Evaluation determinism | Evaluator | `st.lists(st.builds(LabeledExample, ...), min_size=10)` |
| P19: API malformed JSON → 400 | API | `st.text().filter(lambda s: not is_valid_json(s))` |
| P20: API non-existent resource → 404 | API | `st.uuids()` |
| P21: API internal error response safety | API | Injected mock exceptions |
| P22: Pipeline stage error attribution | Pipeline | `st.sampled_from(["parser", "cleaner", "extractor"])` |
| P23: Batch report count accuracy | Pipeline | `st.lists(st.one_of(valid_files, invalid_files))` |

### Example-Based Unit Tests

Focus on specific behaviors not covered by properties:

- **Resume_Parser**: One test per format (PDF, DOCX, TXT) verifying successful parse.
- **Feature_Extractor**: NER extraction with known entity-containing text; performance test (< 5 s).
- **Model_Trainer**: Backend selection (spaCy, HuggingFace); small dataset warning (< 50 examples).
- **Evaluator**: k-fold cross-validation produces k fold scores; F1 threshold warning.
- **API**: Endpoint existence and correct status codes; `/docs` returns OpenAPI spec; multipart upload.
- **Pipeline**: Stage execution order (mocked stages); single-file happy path.

### Integration Tests

- Job role update triggers FAISS re-index within 30 seconds.
- End-to-end pipeline: real PDF → FeatureSet (no mocks).
- Recommender with 1,000 mock job roles completes within 10 seconds.

### Code Coverage

- Target: **≥ 80%** across all non-model-training modules, measured via `pytest-cov`.
- Model training modules (spaCy/HuggingFace fine-tuning loops) are excluded from the coverage requirement due to hardware dependency.
- Coverage report generated with: `pytest --cov=src --cov-report=term-missing --cov-fail-under=80`

### Test File Structure

```
tests/
├── unit/
│   ├── test_resume_parser.py
│   ├── test_text_cleaner.py
│   ├── test_feature_extractor.py
│   ├── test_recommender.py
│   ├── test_evaluator.py
│   ├── test_model_trainer.py
│   └── test_pipeline.py
├── property/
│   ├── test_parser_properties.py
│   ├── test_cleaner_properties.py
│   ├── test_extractor_properties.py
│   ├── test_recommender_properties.py
│   ├── test_evaluator_properties.py
│   ├── test_trainer_properties.py
│   ├── test_api_properties.py
│   └── test_pipeline_properties.py
├── integration/
│   ├── test_pipeline_e2e.py
│   ├── test_job_role_reindex.py
│   └── test_recommender_performance.py
└── conftest.py
```
