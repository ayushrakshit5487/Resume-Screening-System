# Requirements Document

## Introduction

The AI-Powered Resume Screening System is a Python application combining a Streamlit UI and a FastAPI backend for automated candidate-to-role matching using NLP. A comprehensive audit across 15 phases identified broken components, incomplete features, security vulnerabilities, architectural duplication, and missing production-readiness infrastructure. This document captures all requirements needed to fix every broken item, complete every partially-implemented feature, resolve all security issues, achieve ≥90% test coverage, and deliver a fully production-ready, recruiter-ready system.

---

## Glossary

- **System**: The AI-Powered Resume Screening System as a whole (Streamlit UI + FastAPI backend).
- **UI**: The Streamlit-based front-end application (`app.py` and `pages/`).
- **API**: The FastAPI back-end service in `src/api/`.
- **Pipeline**: The sequential processing chain in `src/pipeline/` (parser → cleaner → extractor).
- **NLP_Engine**: The TF-IDF/NLTK component in `src/nlp_engine.py` used exclusively by the UI.
- **Recommender**: The candidate-to-role matching engine in `src/matching/recommender.py`.
- **Scorer**: The hybrid scoring functions in `src/matching/scoring.py`.
- **FAISS_Index**: The vector index in `src/storage/faiss_index.py`.
- **Job_Store**: The SQLite-backed job role repository in `src/storage/job_store.py`.
- **Resume_Store**: The file-backed resume repository in `src/storage/resume_store.py`.
- **Domain_Detector**: The (to-be-implemented) domain classification component.
- **Taxonomy_Loader**: The (to-be-implemented) domain taxonomy file loader.
- **Career_Path_Engine**: The (to-be-implemented) career progression recommendation engine.
- **Certification_Analyzer**: The (to-be-implemented) certification gap analysis component.
- **Workforce_Insights_Engine**: The (to-be-implemented) workforce analytics aggregator.
- **Page_Router**: The module-import-based Streamlit page routing mechanism replacing the `exec()` pattern.
- **Batch_Processor**: The bulk resume processing component covering both the API route and UI.
- **Report_Generator**: The ReportLab-based PDF report component in `src/report_generator.py`.
- **Trainer**: The model training backend in `src/training/trainer.py`.
- **Evaluator**: The model evaluation backend in `src/training/evaluator.py`.
- **CLI**: The command-line interface in `src/cli.py`.
- **Settings_Manager**: The YAML configuration management component in `pages/settings.py`.
- **Health_Endpoint**: The `/health` API endpoint returning system liveness and readiness status.
- **Candidate**: A person whose resume is processed by the System.
- **Recruiter**: A user operating the System to screen and rank candidates.

---

## Requirements

### Requirement 1: Fix API Startup — Create Missing Batch Route

**User Story:** As a developer, I want the FastAPI application to start without errors, so that all API endpoints are available immediately after deployment.

#### Acceptance Criteria

1. THE System SHALL provide a `src/api/routes/batch.py` module that is importable without errors, eliminating the current `ImportError` caused by the missing file.
2. WHEN `src/api/main.py` is imported, THE API SHALL register all five routers (resumes, jobs, recommendations, models, batch) without raising any exception.
3. WHEN a `POST /batch/process` request is received with one or more resume files, THE Batch_Processor SHALL process each file through the Pipeline and return a `BatchReport` response containing `total_submitted`, `successful`, `failed`, `failures`, and `total_duration_seconds`.
4. WHEN a resume file in a batch request fails to parse, THE Batch_Processor SHALL record a `PipelineError` for that file and continue processing the remaining files without terminating the entire batch.
5. IF a batch request contains zero files, THEN THE API SHALL return a 400 error with a descriptive message.
6. THE Batch_Processor SHALL process batches of up to 50 resume files per request.

---

### Requirement 2: Fix Page Routing — Replace exec() with Module Imports

**User Story:** As a developer, I want Streamlit page routing to use proper Python module imports, so that the application is secure, testable, and free from arbitrary code execution vulnerabilities.

#### Acceptance Criteria

1. THE Page_Router SHALL route all navigation selections by calling a dedicated `render()` function imported from each page module, replacing all seven `exec(open(...).read())` calls in `app.py`.
2. THE System SHALL expose all eleven page modules (home, screen_resume, bulk_ranking, skill_gap, job_recommender, analytics_dashboard, analytics, candidate_comparison, manage_jobs, model_training, settings) as importable Python modules each exporting a `render()` function.
3. WHEN a page module raises an unhandled exception during rendering, THE UI SHALL display a user-facing error message and log the full traceback without crashing the entire Streamlit process.
4. THE System SHALL NOT use `exec()`, `eval()`, or `__import__` with dynamic string construction for page routing.
5. THE Page_Router SHALL preserve the current navigation radio button state so that the selected page does not reset on re-run.

---

### Requirement 3: Fix Streamlit Navigation — Expose All Pages

**User Story:** As a Recruiter, I want access to every feature of the application from the sidebar, so that I can manage jobs, configure settings, train models, and view all analytics without navigating outside the main app.

#### Acceptance Criteria

1. THE UI SHALL include "Manage Jobs", "Model Training", "Settings", and "Analytics" as selectable navigation items in the sidebar alongside the existing seven items.
2. WHEN the Recruiter selects "Manage Jobs", THE UI SHALL render the manage_jobs page.
3. WHEN the Recruiter selects "Model Training", THE UI SHALL render the model_training page.
4. WHEN the Recruiter selects "Settings", THE UI SHALL render the settings page.
5. WHEN the Recruiter selects "Analytics", THE UI SHALL render the analytics page.
6. THE UI SHALL resolve the naming conflict between `analytics.py` and `analytics_dashboard.py` by either consolidating them into a single module or clearly distinguishing their navigation labels.

---

### Requirement 4: Fix Settings Manager — Eliminate YAML Merge Bug

**User Story:** As a Recruiter, I want to save configuration changes without corrupting nested settings, so that my configuration persists correctly across sessions.

#### Acceptance Criteria

1. WHEN the Settings_Manager writes updated configuration to `config.yaml`, THE Settings_Manager SHALL merge updates into the existing configuration tree without overwriting unrelated sibling or nested keys.
2. THE Settings_Manager SHALL NOT call `setdefault("model", {})` on an already-loaded configuration dict that already contains a `"model"` key, preventing nested dict replacement.
3. WHEN a Recruiter saves a partial update (e.g., changing only `model.backend`), THE Settings_Manager SHALL preserve all other existing keys at the same nesting level.
4. IF `config.yaml` is missing or unreadable, THEN THE Settings_Manager SHALL create it with default values and display a warning to the Recruiter.
5. WHEN the raw YAML editor is used, THE Settings_Manager SHALL validate the submitted YAML is well-formed and matches the expected top-level schema keys before persisting; IF validation fails, THEN THE Settings_Manager SHALL display an error and NOT overwrite the existing file.

---

### Requirement 5: Fix API Missing Endpoints — Jobs CRUD Completion

**User Story:** As a developer, I want complete CRUD operations for job roles through the API, so that all job management operations go through the abstraction layer rather than direct database access.

#### Acceptance Criteria

1. THE API SHALL expose a `DELETE /jobs/{job_id}` endpoint that removes the specified job role from the Job_Store and returns a 204 No Content response on success.
2. THE API SHALL expose a `GET /jobs` endpoint that returns a paginated list of all job roles from the Job_Store.
3. WHEN `GET /jobs` is called with `page` and `page_size` query parameters, THE API SHALL return the corresponding slice of results along with `total`, `page`, and `page_size` metadata.
4. WHEN `DELETE /jobs/{job_id}` is called with a non-existent `job_id`, THE API SHALL return a 404 response with a `NOT_FOUND` error code.
5. THE `manage_jobs.py` Streamlit page SHALL delete job roles via the Job_Store abstraction rather than executing direct SQLite DELETE statements.

---

### Requirement 6: Fix FAISS Index — Eliminate Per-Request Rebuilding

**User Story:** As a developer, I want the FAISS index to be built once and reused across requests, so that recommendation response times do not degrade with catalog size.

#### Acceptance Criteria

1. THE API SHALL initialise the FAISS_Index as an application-level singleton at startup, not per recommendation request.
2. WHEN a new job role is added via `POST /jobs`, THE API SHALL update the FAISS_Index singleton by adding the new job's embedding without fully rebuilding the index.
3. WHEN a job role is deleted via `DELETE /jobs/{job_id}`, THE API SHALL remove the corresponding entry from the FAISS_Index singleton or mark it as deleted and trigger a rebuild on the next scheduled maintenance window.
4. WHILE the FAISS_Index is being rebuilt, THE Recommender SHALL fall back to direct catalog scoring to ensure uninterrupted service.
5. THE Recommender SHALL respond to recommendation requests for a catalog of 1,000 job roles within 2 seconds.

---

### Requirement 7: Fix ML Model Loading — Singleton Dependency Injection

**User Story:** As a developer, I want ML models loaded once at API startup rather than per request, so that endpoint latency is acceptable and memory usage is bounded.

#### Acceptance Criteria

1. THE API SHALL use FastAPI's `lifespan` context manager or equivalent application startup event to load all ML models (sentence-transformer embedding model, spaCy NLP model) once into memory before accepting requests.
2. WHEN an API endpoint requires an ML model, THE API SHALL inject the pre-loaded singleton via FastAPI's dependency injection system.
3. THE API SHALL NOT instantiate a new ML model object inside a per-request route handler.
4. IF the ML model fails to load at startup, THEN THE API SHALL log the error and exit with a non-zero status code rather than serving requests with a broken model.
5. THE API startup time SHALL complete model loading within 60 seconds on standard hardware.

---

### Requirement 8: Implement Domain Detector

**User Story:** As a Recruiter, I want resumes and job descriptions automatically classified into professional domains (e.g., software engineering, finance, healthcare), so that matching and scoring can be domain-aware.

#### Acceptance Criteria

1. THE Domain_Detector SHALL accept a text string and return a `DomainDetectionResult` containing `domain`, `confidence`, `candidates`, and `matched_keywords`.
2. WHEN classifying text, THE Domain_Detector SHALL compare the text against keyword lists from all loaded `DomainTaxonomy` objects and assign the domain with the highest keyword overlap score.
3. WHEN the highest confidence score is below 0.3, THE Domain_Detector SHALL return `"unknown"` as the domain value.
4. THE Domain_Detector SHALL be deterministic: given identical input text and identical taxonomy data, THE Domain_Detector SHALL return identical results.
5. THE Taxonomy_Loader SHALL load `DomainTaxonomy` objects from YAML or JSON files located in the `data/taxonomies/` directory.
6. WHEN a taxonomy file fails schema validation, THE Taxonomy_Loader SHALL raise a descriptive error identifying the file and the failing field.
7. THE System SHALL ship with at least three built-in domain taxonomy files: `computer_science.yaml`, `finance.yaml`, and `healthcare.yaml`.
8. FOR ALL valid non-empty text inputs to the Domain_Detector, the returned `confidence` SHALL be in the range [0.0, 1.0].

---

### Requirement 9: Implement Domain-Aware Recommender

**User Story:** As a Recruiter, I want match scores to use domain-specific scoring weights rather than a fixed formula, so that importance of certifications, education, or publications is correctly weighted for the relevant professional field.

#### Acceptance Criteria

1. THE Recommender SHALL accept an optional `ScoringConfiguration` parameter; WHEN provided, THE Recommender SHALL compute match scores using the seven weights defined in that configuration instead of the hardcoded 60/30/10 formula.
2. WHEN no `ScoringConfiguration` is provided, THE Recommender SHALL default to the existing hybrid scoring formula (cosine 0.6, skill Jaccard 0.3, experience 0.1) to preserve backward compatibility.
3. WHEN both resume and job role have an identified domain, THE Recommender SHALL automatically select the `ScoringConfiguration` registered for that domain.
4. THE Scorer SHALL compute a seven-component score using: semantic similarity, skill match, certification match, experience alignment, education match, tool match, and publication count.
5. THE Scorer SHALL clip the final combined score to [0.0, 1.0].
6. WHEN `ScoringConfiguration.validate_weights()` raises a `ValueError`, THE Recommender SHALL propagate the error rather than silently using invalid weights.
7. FOR ALL `ScoringConfiguration` instances where the seven weights sum to 1.0 ± 0.01, the resulting match score SHALL remain in [0.0, 1.0].

---

### Requirement 10: Implement Career Path Engine

**User Story:** As a Candidate, I want to receive career progression suggestions showing the next roles I could realistically reach and what skills I need to get there, so that I can plan my professional development.

#### Acceptance Criteria

1. THE Career_Path_Engine SHALL accept a `FeatureSet` and a target domain, and return a list of up to five `CareerPathRecommendation` objects sorted by `match_score` descending.
2. WHEN computing `estimated_readiness_months`, THE Career_Path_Engine SHALL derive the estimate from the count of `required_additional_skills` using a configurable months-per-skill factor (default: 3 months per skill).
3. WHEN the candidate already possesses all skills required by a suggested role, THE Career_Path_Engine SHALL set `estimated_readiness_months` to 0 and `required_additional_skills` to an empty list.
4. THE Career_Path_Engine SHALL NOT suggest roles where `target_level` is less than `current_level`.
5. WHEN no matching career paths exist for the given domain, THE Career_Path_Engine SHALL return an empty list rather than raising an exception.
6. THE UI SHALL display career path recommendations on the Skill Gap Analysis page, listing each suggestion's title, match score, required skills, and estimated readiness.

---

### Requirement 11: Implement Certification Analyzer

**User Story:** As a Recruiter, I want to see which required certifications a candidate is missing and which additional certifications are recommended for their domain, so that I can make informed hiring and development decisions.

#### Acceptance Criteria

1. THE Certification_Analyzer SHALL accept a `FeatureSet` and a `JobRole`, and return a `CertificationAnalysis` object.
2. THE Certification_Analyzer SHALL populate `obtained_certifications` with certifications present in `FeatureSet.certifications`.
3. THE Certification_Analyzer SHALL populate `missing_required_certifications` with certifications present in `JobRole.required_certifications` but absent from `FeatureSet.certifications`, using case-insensitive comparison.
4. THE Certification_Analyzer SHALL populate `recommended_certifications` with domain-relevant certifications from the active `DomainTaxonomy` that are not in `FeatureSet.certifications` and not already in `missing_required_certifications`.
5. WHEN `certification_links` are configured in the `DomainTaxonomy`, THE Certification_Analyzer SHALL include them in the returned `CertificationAnalysis.certification_links` dict.
6. THE UI SHALL display certification analysis results on the Single Resume Screen and Candidate Comparison pages.

---

### Requirement 12: Implement Workforce Insights Engine

**User Story:** As a Recruiter, I want aggregated workforce analytics showing skill demand/supply gaps, emerging skills, and talent availability by domain, so that I can identify hiring priorities and report on market trends.

#### Acceptance Criteria

1. THE Workforce_Insights_Engine SHALL aggregate data from all stored resumes and job roles in the Job_Store and Resume_Store and return a `WorkforceInsights` object.
2. THE Workforce_Insights_Engine SHALL compute each `SkillGap.gap_ratio` as `demand_count / max(supply_count, 1)` for every skill appearing in at least one job role.
3. THE Workforce_Insights_Engine SHALL identify `EmergingSkill` entries as skills appearing in job roles created within the last 90 days whose `candidate_count` in the resume pool is fewer than 10% of their `recent_job_count`.
4. THE Workforce_Insights_Engine SHALL compute `TalentAvailability` for each detected domain using candidate and job counts from the respective stores.
5. WHEN the resume store is empty, THE Workforce_Insights_Engine SHALL return a `WorkforceInsights` object with empty `skill_gaps`, `emerging_skills`, and `talent_availability` rather than raising an exception.
6. THE UI SHALL expose workforce insights on the Analytics Dashboard page with charts for top skill gaps, emerging skills, and talent availability by domain.

---

### Requirement 13: Eliminate Dual NLP Pipeline Duplication

**User Story:** As a developer, I want the Streamlit UI and the FastAPI backend to share a single NLP pipeline implementation, so that there is one source of truth for text processing and feature extraction.

#### Acceptance Criteria

1. THE System SHALL consolidate all PDF/DOCX/TXT parsing through the `src/pipeline/parser.py` module, removing the duplicate top-level `src/parser.py` file.
2. THE System SHALL consolidate all NLP feature extraction through the `src/pipeline/extractor.py` module, removing the duplicate `src/nlp_engine.py` file.
3. WHEN the UI pages (screen_resume, bulk_ranking, skill_gap, job_recommender, candidate_comparison) require text parsing or feature extraction, THE UI SHALL import from `src/pipeline/` rather than `src/nlp_engine.py` or `src/parser.py`.
4. THE System SHALL remove or archive `src/models/_legacy.py` by moving all actively used models into `src/models/__init__.py` or well-named submodules and updating all imports accordingly.
5. AFTER consolidation, the combined unit and integration test suite SHALL pass without modification to any test file that was passing before consolidation.

---

### Requirement 14: Fix Dependency Management — Unified Requirements

**User Story:** As a developer, I want a single, consistent set of declared dependencies, so that installation is reproducible and there are no conflicts between `requirements.txt` and `pyproject.toml`.

#### Acceptance Criteria

1. THE System SHALL maintain a single authoritative dependency list in `requirements.txt` with pinned minimum versions for all production dependencies.
2. THE System SHALL NOT specify conflicting PDF parsing libraries: either PyPDF2+pdfplumber OR pymupdf SHALL be used, not both across different files.
3. WHEN a developer runs `pip install -r requirements.txt`, THE System SHALL install all dependencies required to run both the UI and the API without error.
4. THE System SHALL add `fastapi>=0.111.0`, `uvicorn[standard]>=0.30.0`, `httpx>=0.27.0`, `sentence-transformers>=2.7.0`, `faiss-cpu>=1.8.0`, and `pymupdf>=1.24.0` to `requirements.txt` if they are used by `src/api/` or `src/pipeline/`.
5. THE System SHALL include `hypothesis>=6.100.0` and `pytest>=8.0.0` and `pytest-asyncio>=0.23.0` in a `requirements-dev.txt` for development and testing.

---

### Requirement 15: File Upload Security — Validation and Sanitization

**User Story:** As a developer, I want all uploaded files validated before processing, so that malicious files, oversized uploads, and unexpected formats cannot compromise the system.

#### Acceptance Criteria

1. WHEN a file is uploaded via the API or UI, THE System SHALL validate the file extension against an allowlist of `[".pdf", ".docx", ".txt"]` before reading any file content.
2. WHEN a file is uploaded via the API or UI, THE System SHALL reject files exceeding the configured `pipeline.max_file_size_mb` limit with a descriptive error message.
3. WHEN a file is uploaded via the API, THE System SHALL sanitize the filename by stripping path separators and non-alphanumeric characters (except `.`, `-`, `_`) before storing or logging it.
4. IF an uploaded file has a valid extension but its content does not match the expected binary signature (e.g., a PDF not starting with `%PDF`), THEN THE System SHALL return a `CorruptFileError` rather than attempting to parse it.
5. THE API SHALL validate the `Content-Type` header for file upload endpoints and reject requests where it does not match a supported MIME type.

---

### Requirement 16: Fix Model Evaluation — Remove Hardcoded Mock Metrics

**User Story:** As a developer, I want model evaluation to return real computed metrics when test data is available, so that I can accurately assess model performance.

#### Acceptance Criteria

1. WHEN the `POST /models/{model_id}/eval` endpoint is called and a valid test dataset is available, THE API SHALL compute and return real precision, recall, F1, and MRR metrics using the Evaluator.
2. WHEN the `POST /models/{model_id}/eval` endpoint is called and no test data path is configured, THE API SHALL return a 422 error with a clear message stating that test data is required for evaluation.
3. THE API SHALL NOT return hardcoded or placeholder metric values in any production code path.
4. WHEN `Evaluator.evaluate()` is called with a dataset below the minimum size for k-fold cross-validation, THE Evaluator SHALL perform a single train/test split at 80/20 ratio instead and include a warning in the `EvaluationReport`.

---

### Requirement 17: Add API Authentication — API Key Support

**User Story:** As a developer, I want API endpoints protected by API key authentication, so that only authorized clients can access or modify resume and job data.

#### Acceptance Criteria

1. THE API SHALL support API key authentication via the `X-API-Key` HTTP request header.
2. WHEN a request is received without a valid `X-API-Key` header and API key enforcement is enabled, THE API SHALL return a 401 Unauthorized response.
3. WHEN API key enforcement is disabled (e.g., `AUTH_ENABLED=false` environment variable), THE API SHALL allow all requests through without key validation, enabling local development without configuration.
4. THE System SHALL load valid API keys from an environment variable `API_KEYS` containing a comma-separated list of key values, not from a hardcoded value in source code.
5. THE Health_Endpoint (`GET /health`) SHALL be exempt from API key authentication and respond to unauthenticated requests.

---

### Requirement 18: Add Health Check Endpoint

**User Story:** As a developer, I want a `/health` endpoint on the API, so that load balancers, Docker health checks, and monitoring systems can verify the service is operational.

#### Acceptance Criteria

1. THE API SHALL expose a `GET /health` endpoint that returns a 200 response with at minimum `{"status": "ok", "version": "<version_string>"}`.
2. WHEN the Job_Store is unreachable, THE Health_Endpoint SHALL return a 503 response with `{"status": "degraded", "detail": "database_unavailable"}`.
3. THE Health_Endpoint SHALL respond within 500ms under normal operating conditions.
4. THE Health_Endpoint SHALL NOT require API key authentication.

---

### Requirement 19: Add Structured Logging and Error Observability

**User Story:** As a developer, I want structured, levelled logging throughout the application, so that errors are traceable in production environments.

#### Acceptance Criteria

1. THE API SHALL emit structured log entries in JSON format when the `LOG_FORMAT=json` environment variable is set.
2. WHEN a request results in a 5xx error, THE API SHALL log the full exception traceback at ERROR level, including the request path and method.
3. WHEN a file upload is received, THE API SHALL log the sanitized filename, file size, and content type at INFO level.
4. THE UI SHALL log pipeline errors to the Python root logger at ERROR level rather than silently discarding them.
5. THE System SHALL NOT log full raw resume text content, preserving candidate privacy in log output.

---

### Requirement 20: Add Docker and Deployment Infrastructure

**User Story:** As a developer, I want Docker and docker-compose configuration for the system, so that it can be deployed reproducibly in any environment.

#### Acceptance Criteria

1. THE System SHALL provide a `Dockerfile` that builds a production image running the FastAPI application via `uvicorn` on port 8000.
2. THE System SHALL provide a `docker-compose.yml` that defines two services: `api` (the FastAPI service) and `ui` (the Streamlit service on port 8501).
3. THE System SHALL provide a `.env.example` file listing all required and optional environment variables with descriptions and safe default values.
4. THE System SHALL provide a `.gitignore` file that excludes `.env`, `__pycache__/`, `*.pyc`, `models/`, `data/resumes/`, and `.hypothesis/` from version control.
5. WHEN the `api` Docker container starts, THE Health_Endpoint SHALL respond with 200 within 30 seconds, suitable for use as a Docker `HEALTHCHECK` command.
6. THE Dockerfile SHALL use a multi-stage build to separate dependency installation from application code, keeping the final image under 2 GB.

---

### Requirement 21: Add conftest.py and Test Infrastructure

**User Story:** As a developer, I want shared test fixtures and a properly configured test runner, so that all test files can share setup code and run reliably in CI.

#### Acceptance Criteria

1. THE System SHALL provide a `conftest.py` at the project root that defines pytest fixtures for: a temporary SQLite database, a mock `Job_Store`, a mock `Resume_Store`, sample `ParsedResume`, `FeatureSet`, `JobRole`, and `Recommendation` objects.
2. THE System SHALL provide `tests/__init__.py`, `tests/unit/__init__.py`, `tests/property/__init__.py`, and `tests/integration/__init__.py` files so pytest discovers all tests correctly.
3. THE System SHALL provide a `pytest.ini` or `pyproject.toml` `[tool.pytest.ini_options]` section that configures `testpaths`, `asyncio_mode = "auto"`, and `filterwarnings`.
4. WHEN `pytest` is run from the project root, THE System SHALL discover and run all tests in `tests/unit/`, `tests/property/`, and `tests/integration/` without any import errors.

---

### Requirement 22: Achieve ≥90% Test Coverage

**User Story:** As a developer, I want test coverage at or above 90% for all source modules, so that regressions are caught before they reach production.

#### Acceptance Criteria

1. THE System SHALL achieve ≥90% line coverage across all modules in `src/` as measured by `pytest-cov` with `--cov=src`.
2. THE System SHALL provide unit tests for: `src/api/routes/batch.py`, `src/api/routes/jobs.py`, `src/api/routes/resumes.py`, `src/api/routes/recommendations.py`, `src/api/routes/models.py`, `src/nlp_engine.py` (or its replacement), `src/parser.py` (or its replacement), `src/report_generator.py`, `src/cli.py`.
3. THE System SHALL provide API endpoint tests using FastAPI `TestClient` (via `httpx`) that cover the happy path and at least one error path for every route.
4. THE System SHALL provide property-based tests (Hypothesis) for: `src/matching/scoring.py`, `src/pipeline/cleaner.py`, `src/pipeline/extractor.py`, and the Domain_Detector.
5. THE System SHALL provide integration tests that start the full Pipeline and verify that a known sample resume file produces a non-empty `FeatureSet` with at least one skill extracted.

---

### Requirement 23: Property-Based Testing — Scoring Invariants

**User Story:** As a developer, I want property-based tests for all scoring functions, so that mathematical invariants are validated across a wide range of inputs.

#### Acceptance Criteria

1. FOR ALL pairs of valid embedding vectors `(v1, v2)` of equal length, `cosine_similarity(v1, v2)` SHALL return a value in `[-1.0, 1.0]`.
2. FOR ALL pairs of skill lists `(s1, s2)`, `jaccard_similarity(s1, s2)` SHALL return a value in `[0.0, 1.0]`.
3. FOR ALL values of `resume_years >= job_min_years > 0`, `experience_alignment(resume_years, job_min_years)` SHALL return `1.0`.
4. FOR ALL valid combinations of scoring inputs, `compute_match_score(...)` SHALL return a value in `[0.0, 1.0]`.
5. FOR ALL `ScoringConfiguration` instances where weights sum to 1.0 ± 0.01, a domain-aware match score computed by THE Scorer SHALL remain in `[0.0, 1.0]`.

---

### Requirement 24: Property-Based Testing — Pipeline Round-Trip

**User Story:** As a developer, I want property-based tests that verify the text processing pipeline handles arbitrary inputs without crashing and produces structurally valid output, so that edge cases in real resumes do not cause silent failures.

#### Acceptance Criteria

1. FOR ALL non-empty string inputs, `src/pipeline/cleaner.py`'s cleaning function SHALL return a string (possibly empty) and SHALL NOT raise an exception.
2. FOR ALL non-empty string inputs that represent plausible resume text, THE Pipeline's feature extractor SHALL return a `FeatureSet` where all list fields are lists and `years_experience` is either `None` or a non-negative integer.
3. FOR ALL valid `DomainTaxonomy` objects that can be serialized to JSON and back, the deserialized object SHALL equal the original (round-trip property).
4. FOR ALL `ScoringConfiguration` objects that can be serialized to JSON and back, the deserialized object SHALL equal the original, and `validate_weights()` SHALL not raise an exception (round-trip property).
5. FOR ALL `JobRole` objects with non-empty `required_skills`, `jaccard_similarity(required_skills, required_skills)` SHALL return `1.0` (identity property).

---

### Requirement 25: UI Loading States and Session Persistence

**User Story:** As a Recruiter, I want visual loading indicators during long NLP operations and persistent session state between page navigations, so that the application is responsive and retains my work.

#### Acceptance Criteria

1. WHEN a resume upload triggers NLP processing, THE UI SHALL display a spinner or progress indicator until processing completes.
2. WHEN bulk ranking processes multiple files, THE UI SHALL display a progress bar showing the number of files processed out of the total.
3. THE UI SHALL persist the following values in `st.session_state` across page navigations: `job_description`, `ranked_results`, `uploaded_resume_text`, `selected_job_id`.
4. WHEN the Recruiter navigates away from a page and returns, THE UI SHALL restore the previously entered job description and any previously computed results without requiring re-upload.
5. WHEN the UI encounters an exception during page rendering, THE UI SHALL display a styled error message (not a raw Python traceback) and offer a "Reset Session" button.

---

### Requirement 26: Resolve sys.path Manipulation in Page Files

**User Story:** As a developer, I want all page modules to import `src` packages without runtime `sys.path` hacks, so that the application is importable as a proper Python package.

#### Acceptance Criteria

1. THE System SHALL provide a `setup.py` or `pyproject.toml` with a `[project]` section so that the project root is installable as a Python package via `pip install -e .`.
2. WHEN installed in editable mode, all eleven page modules in `pages/` SHALL import from `src.*` without any `sys.path.insert()` call.
3. THE System SHALL remove `sys.path` manipulation from all page files in `pages/` and from `src/cli.py` after the package is installable.
4. THE `app.py` entry point SHALL remain executable via `streamlit run app.py` from the project root without requiring any environment pre-configuration beyond `pip install -e .`.

---

### Requirement 27: Complete CLI Test Coverage

**User Story:** As a developer, I want the CLI (`src/cli.py`) covered by automated tests, so that command-line operations for batch processing, training, and evaluation are verifiable.

#### Acceptance Criteria

1. THE System SHALL provide unit tests for each CLI command: `process`, `recommend`, `train`, and `evaluate`.
2. WHEN `process` is called with a valid file path, THE CLI SHALL exit with code 0 and print a summary to stdout.
3. WHEN `process` is called with a non-existent file path, THE CLI SHALL exit with a non-zero exit code and print a descriptive error message to stderr.
4. WHEN `train` is called with a valid dataset path, THE CLI SHALL invoke `Trainer.train()` and print the `TrainingSummary` to stdout.
5. WHEN `evaluate` is called, THE CLI SHALL invoke `Evaluator.evaluate()` and print the `EvaluationReport` metrics to stdout.

---

### Requirement 28: Report Generator Testing and Completeness

**User Story:** As a Recruiter, I want the PDF report generator tested and able to produce complete reports including domain analysis and certification data, so that downloadable reports reflect the full candidate assessment.

#### Acceptance Criteria

1. THE System SHALL provide unit tests for `src/report_generator.py` that verify a `ReportLab` PDF is produced without error for a given `FeatureSet`, `JobRole`, and list of `Recommendation` objects.
2. WHEN `Report_Generator` is called with certification analysis data, THE Report_Generator SHALL include a "Certifications" section in the generated PDF.
3. WHEN `Report_Generator` is called with career path recommendations, THE Report_Generator SHALL include a "Career Path" section in the generated PDF.
4. THE generated PDF SHALL include the candidate's name or file name, match scores, matched skills, missing skills, and overall recommendation.
5. IF `Report_Generator` encounters an error building the PDF, THEN THE Report_Generator SHALL raise a descriptive exception rather than returning an empty or partial file.

---

### Requirement 29: Domain Taxonomy Plugin Architecture

**User Story:** As a developer, I want to add new domain taxonomies by dropping a YAML file into a directory, so that the system can be extended to new professional domains without code changes.

#### Acceptance Criteria

1. THE Taxonomy_Loader SHALL discover and load all `*.yaml` and `*.json` files in the configured `data/taxonomies/` directory at startup.
2. WHEN a new domain taxonomy file is added to `data/taxonomies/` and the application is restarted, THE Domain_Detector SHALL automatically include the new domain in its classification without any code modification.
3. THE Taxonomy_Loader SHALL validate each loaded file against the `DomainTaxonomy` Pydantic schema and log a warning (not crash) for files that fail validation.
4. THE System SHALL ship with taxonomy files for at least three domains: `computer_science.yaml`, `finance.yaml`, and `healthcare.yaml`, each containing at minimum 20 `skills`, 5 `certifications`, 10 `tools`, and 15 `keywords`.
5. WHEN two taxonomy files define the same `domain` value, THE Taxonomy_Loader SHALL raise a `ValueError` identifying the duplicate and halt startup.

---

### Requirement 30: End-to-End Integration Test

**User Story:** As a developer, I want at least one end-to-end integration test that exercises the full pipeline from file upload to recommendation output, so that all components are verified to work together correctly.

#### Acceptance Criteria

1. THE System SHALL provide an integration test that uploads a sample PDF resume via the FastAPI `TestClient`, processes it through the full Pipeline, and asserts that a `FeatureSet` with at least one skill is returned.
2. THE integration test SHALL also post a sample job role, call `POST /recommendations` with the processed resume ID, and assert that at least one `Recommendation` is returned with a `match_score` in `[0.0, 1.0]`.
3. THE integration test SHALL verify that `DELETE /jobs/{job_id}` removes the test job role and that a subsequent `GET /jobs` response does not contain the deleted job.
4. THE integration test SHALL use an in-memory or temporary SQLite database isolated from the production data store.
5. THE integration test SHALL run in under 120 seconds on standard developer hardware.
