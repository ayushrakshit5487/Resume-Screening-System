# Implementation Plan: AI-Powered Resume Screening System

## Overview

Implement the AI-Powered Resume Screening System in Python using a layered architecture: a FastAPI HTTP layer, domain service components (parser, cleaner, extractor, trainer, evaluator, recommender), a pipeline orchestrator, and a lightweight storage layer (SQLite + filesystem). Property-based tests use Hypothesis; unit and integration tests use pytest with a minimum 80% coverage target.

## Task Dependency Graph

```
1 (project setup)
├── 2 (Resume_Parser)
│   └── 3 (Text_Cleaner)
│       └── 4 (NLP_Model + Feature_Extractor)
│           └── 5 (storage layer)
│               └── 6 (checkpoint)
│                   ├── 7 (Recommender)
│                   ├── 8 (Model_Trainer)
│                   └── 9 (Evaluator)
│                       └── 10 (Pipeline Orchestrator)
│                           └── 11 (API Layer)
│                               └── 12 (integration tests + coverage)
│                                   └── 13 (documentation + linting)
```

## Tasks

- [ ] 1. Set up project structure, configuration system, and shared data models
  - Create the directory layout: `src/`, `src/api/`, `src/api/routes/`, `src/pipeline/`, `src/matching/`, `src/training/`, `src/training/backends/`, `src/storage/`, `tests/unit/`, `tests/property/`, `tests/integration/`, `data/`, `models/`
  - Write `pyproject.toml` with pinned versions for: `fastapi`, `uvicorn`, `pydantic`, `pymupdf`, `python-docx`, `spacy`, `sentence-transformers`, `faiss-cpu`, `scikit-learn`, `numpy`, `hypothesis`, `pytest`, `pytest-cov`, `ruff`, `pyyaml`
  - Implement `src/config.py`: load `config.yaml` via PyYAML; expose typed `AppConfig` dataclass with fields for `model.backend`, `model.embedding_model`, `model.spacy_model`, `skills_taxonomy_path`, `storage.jobs_db`, `storage.resumes_dir`, `evaluator.f1_threshold`, `evaluator.k_folds`
  - Write `config.yaml` with defaults: `backend: huggingface`, `embedding_model: all-MiniLM-L6-v2`, `spacy_model: en_core_web_sm`, `top_n: 10`, `f1_threshold: 0.70`, `k_folds: 5`
  - Implement all shared dataclasses in `src/models/`: `ParsedResume`, `FeatureSet`, `JobRole`, `Recommendation`, `TrainingExample`, `TrainingDataset`, `TrainingSummary`, `EvaluationReport`, `PipelineResult`, `PipelineError`, `BatchReport`, and all API request/response models
  - Implement custom exception classes in `src/exceptions.py`: `FileSizeError`, `UnsupportedFormatError`, `CorruptFileError`, `NotFoundError`
  - Create `data/skills_taxonomy.json` with a starter list of 50+ common technical skills
  - _Requirements: 1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1, 9.1, 10.3_

- [ ] 2. Implement Resume_Parser
  - [ ] 2.1 Implement `src/pipeline/parser.py` with `ResumeParser.parse()`
    - Implement `_PARSERS` dispatch dict mapping `.pdf` → PyMuPDF (`fitz.open`), `.docx` → `python-docx`, `.txt` → built-in `open`
    - Enforce 10 MB file size limit; raise `FileSizeError` with size-limit message
    - Raise `UnsupportedFormatError` for unrecognized extensions; raise `CorruptFileError` for unreadable/password-protected files
    - Implement regex-based section detection against canonical header list (`EDUCATION`, `EXPERIENCE`, `SKILLS`, `SUMMARY`, `CERTIFICATIONS`) using case-insensitive matching; populate `ParsedResume.sections`
    - Return `ParsedResume` with `file_name`, `raw_text` (UTF-8), `sections`, `file_size_bytes`
    - Add Google-style docstrings to all public methods
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

  - [ ]* 2.2 Write property tests for Resume_Parser (P1–P4)
    - **Property 1: Resume Text Extraction Round-Trip** — `st.text()` → write to temp TXT file, assert `raw_text` contains original content
    - **Property 2: Section Detection Completeness** — `st.lists(st.sampled_from(SECTION_HEADERS))` → build TXT with those headers, assert all detected
    - **Property 3: Invalid File Error Identification** — `st.sampled_from(INVALID_EXTENSIONS)` → assert error message contains file name and reason
    - **Property 4: File Size Boundary Enforcement** — `st.integers(min_value=0, max_value=20*1024*1024)` → assert rejection iff size > 10 MB
    - Use `@settings(max_examples=100)` and tag each test with `# Feature: ai-resume-screening, Property N: ...`
    - Write to `tests/property/test_parser_properties.py`
    - **Validates: Requirements 1.2, 1.3, 1.4, 1.5**

  - [ ]* 2.3 Write unit tests for Resume_Parser
    - One test per format (PDF, DOCX, TXT) verifying successful parse with known content
    - Test corrupt file raises `CorruptFileError`; unsupported extension raises `UnsupportedFormatError`
    - Write to `tests/unit/test_resume_parser.py`
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [ ] 3. Implement Text_Cleaner
  - [ ] 3.1 Implement `src/pipeline/cleaner.py` with `TextCleaner.clean()`
    - Implement `CleanerConfig` dataclass with `language` and `allowlist` fields
    - Apply the six-step pipeline in order: HTML tag removal, non-printable char removal, whitespace collapse, lowercase, stop-word removal (spaCy `en_core_web_sm`), allowlist preservation
    - Ensure idempotency: `clean(clean(x)) == clean(x)` for all valid inputs
    - Add Google-style docstrings
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_

  - [ ]* 3.2 Write property tests for Text_Cleaner (P5–P6)
    - **Property 5: Text Cleaning Output Invariants** — `st.text()` with injected HTML; assert no HTML tags, no multi-space, all lowercase, no stop words, allowlist tokens preserved
    - **Property 6: Text Cleaner Idempotency** — `st.text()` → assert `clean(clean(x)) == clean(x)`
    - Use `@settings(max_examples=100)`; write to `tests/property/test_cleaner_properties.py`
    - **Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6**

  - [ ]* 3.3 Write unit tests for Text_Cleaner
    - Test each cleaning step in isolation with known inputs/outputs
    - Test allowlist preservation with domain tokens (e.g., `Python`, `SQL`)
    - Write to `tests/unit/test_text_cleaner.py`
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_

- [ ] 4. Implement NLP_Model abstraction, backends, and Feature_Extractor
  - [ ] 4.1 Implement `src/training/backends/nlp_model.py` with `NLPModel` ABC and both backends
    - Define abstract base class `NLPModel` with abstract methods: `encode(texts)`, `train(dataset, config)`, `save(output_dir)`, `load(model_dir)`
    - Implement `SpacyNLPModel(NLPModel)` using `en_core_web_sm`; `encode()` uses spaCy `doc.vector`
    - Implement `HuggingFaceNLPModel(NLPModel)` using `sentence_transformers.SentenceTransformer`; `encode()` returns normalized 384-dim vectors
    - Implement `create_model(config: AppConfig) -> NLPModel` factory reading `config.model.backend`
    - Add Google-style docstrings to all public methods
    - _Requirements: 6.2_

  - [ ] 4.2 Implement `src/pipeline/extractor.py` with `FeatureExtractor.extract()`
    - Load skills taxonomy from configurable JSON file; build spaCy `PhraseMatcher` for `SKILL` entity type
    - Produce fixed-dim embedding via configured `NLPModel.encode()`
    - Run spaCy NER pipeline to extract `PERSON`, `ORG`, `LOC`, `DATE`, `SKILL` entities into `FeatureSet.entities`
    - Match tokens against skills taxonomy (case-insensitive) to populate `FeatureSet.skills`
    - Extract `years_experience` via regex on date ranges (e.g., `Jan 2019 – Mar 2022`, `2018-2021`); sum durations; log `WARNING` and return `None` if unparseable
    - Ensure single-resume extraction completes within 5 seconds on standard hardware
    - Add Google-style docstrings
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

  - [ ]* 4.3 Write property tests for Feature_Extractor (P7–P9)
    - **Property 7: Embedding Dimension Consistency** — `st.text(min_size=1)` → assert `len(embedding) == configured_dim`
    - **Property 8: Skills Taxonomy Extraction Completeness** — `st.lists(st.sampled_from(TAXONOMY))` → embed skills in text, assert all appear in `skills`
    - **Property 9: Experience Years Non-Negativity** — generated date-range strings → assert `years_experience >= 0`
    - Use `@settings(max_examples=100)`; write to `tests/property/test_extractor_properties.py`
    - **Validates: Requirements 3.1, 3.3, 3.4**

  - [ ]* 4.4 Write unit tests for Feature_Extractor
    - NER extraction with known entity-containing text; verify entities dict keys and values
    - Performance test: assert single-resume extraction completes in < 5 seconds
    - Test `years_experience=None` and warning log when no date ranges present
    - Write to `tests/unit/test_feature_extractor.py`
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

- [ ] 5. Implement storage layer
  - [ ] 5.1 Implement `src/storage/job_store.py` with `JobRoleStore`
    - Define `JobRoleStore` abstract interface: `save(job_role)`, `get(job_id) -> JobRole | None`, `list_all() -> list[JobRole]`, `update(job_role)`
    - Implement `SQLiteJobRoleStore(JobRoleStore)` backed by `sqlite3`; persist to `data/jobs.db`; create table on first use; serialize `required_skills` and `embedding` as JSON columns
    - Generate UUID `job_id` on creation; set `created_at` and `updated_at` as ISO 8601 strings
    - _Requirements: 4.3, 4.4, 4.5_

  - [ ] 5.2 Implement `src/storage/resume_store.py` with `ResumeStore`
    - Define `ResumeStore` abstract interface: `save(feature_set)`, `get(resume_id) -> FeatureSet | None`
    - Implement `FilesystemResumeStore(ResumeStore)` serializing `FeatureSet` to JSON at `data/resumes/{resume_id}.json`
    - _Requirements: 9.1_

  - [ ] 5.3 Implement `src/storage/faiss_index.py` with `FAISSIndex`
    - Implement `FAISSIndex` wrapping `faiss.IndexFlatIP`; methods: `build(job_roles)`, `search(query_vector, top_k) -> list[str]` (returns job_ids), `save(path)`, `load(path)`
    - Rebuild index from all job roles whenever a job role is created or updated; persist to `data/faiss.index`; rebuild must complete within 30 seconds
    - _Requirements: 4.5, 5.5_

  - [ ]* 5.4 Write property tests for storage layer (P10–P11)
    - **Property 10: Job Role Creation Round-Trip** — `st.builds(JobRoleCreateRequest, ...)` → submit, retrieve by ID, assert fields match exactly
    - **Property 11: Job Role ID Uniqueness** — `st.lists(st.builds(JobRoleCreateRequest, ...), min_size=2)` → assert all returned IDs are distinct
    - Use `@settings(max_examples=100)`; write to `tests/property/test_storage_properties.py`
    - **Validates: Requirements 4.3, 4.4**

- [ ] 6. Checkpoint — Ensure core data layer tests pass
  - Run `pytest tests/unit/ tests/property/` and confirm all tests pass
  - Fix any failures before proceeding; ask the user if questions arise
  - _Requirements: all above_
