# Implementation Plan: Multi-Domain AI Recruitment Platform

## Overview

Transform the existing Computer Science-focused Resume Screening System into a domain-agnostic AI Recruitment and Talent Intelligence Platform. The implementation proceeds in layered stages: data models and schemas first, then the domain intelligence layer (detection, taxonomy, scoring config), then enhanced feature extraction and recommendation, followed by new intelligence engines (career path, certification analysis, workforce insights), database migration, API endpoints, Streamlit UI pages, and finally reports generation and the plugin/CLI infrastructure.

## Tasks

- [ ] 1. Define enhanced data models and Pydantic schemas
  - [ ] 1.1 Create enhanced `FeatureSet`, `JobRole`, `DomainTaxonomy`, `ScoringConfiguration`, and `DomainDetectionResult` Pydantic models in `src/models/domain_models.py`
    - Add all new fields to `FeatureSet`: `domain`, `certifications`, `tools`, `education`, `licenses`, `projects`, `publications`, `achievements`
    - Add new fields to `JobRole`: `domain`, `required_certifications`, `required_education`, `required_tools`
    - Implement `DomainTaxonomy` with `domain`, `skills`, `certifications`, `tools`, `keywords`, `education_requirements`, `schema_version`
    - Implement `ScoringConfiguration` with all seven weight fields, `total_weight` property, and `validate_weights()` method
    - Implement `DomainDetectionResult` with `domain`, `confidence`, `candidates`, `matched_keywords`
    - Implement `CareerPathRecommendation`, `CertificationAnalysis`, `SkillGap`, `EmergingSkill`, `TalentAvailability`, `WorkforceInsights` models
    - _Requirements: 1.5, 4.5, 5.2, 6.5, 7.1, 7.2, 19.3, 25.1, 25.2_

  - [ ]* 1.2 Write property test for `ScoringConfiguration` weight integrity (Property 2)
    - **Property 2: Scoring Weights Sum Invariant**
    - Generate arbitrary valid weight combinations and verify `total_weight` is in [0.99, 1.01]
    - Verify `validate_weights()` raises `ValueError` when weights are outside tolerance
    - **Validates: Requirements 5.5, 25.3**

  - [ ]* 1.3 Write property test for `FeatureSet` missing-fields default to empty collections (Property from design)
    - **Property 8: Missing Fields Populated with Empty Collections**
    - Construct `FeatureSet` from minimal dicts (only required fields) and assert all list fields default to `[]`
    - **Validates: Requirements 19.3**

- [ ] 2. Implement JSON Schema files and taxonomy/scoring config YAML templates
  - [ ] 2.1 Create JSON Schema file `schemas/domain_taxonomy.schema.json` for taxonomy validation
    - Include required fields: `domain`, `schema_version`, `skills` (min 5), `keywords` (min 3)
    - Include optional fields: `certifications`, `tools`, `education_requirements`
    - _Requirements: 25.1_

  - [ ] 2.2 Create JSON Schema file `schemas/scoring_config.schema.json` for scoring config validation
    - Include all seven weight fields with `minimum: 0.0`, `maximum: 1.0`
    - Include `domain` and `schema_version` required fields
    - _Requirements: 25.2_

  - [ ] 2.3 Create taxonomy YAML files for all 20+ supported domains in `data/taxonomies/`
    - Create files for: `computer_science.yaml`, `data_science.yaml`, `artificial_intelligence.yaml`, `mechanical_engineering.yaml`, `civil_engineering.yaml`, `electrical_engineering.yaml`, `electronics_engineering.yaml`, `finance.yaml`, `accounting.yaml`, `banking.yaml`, `marketing.yaml`, `sales.yaml`, `human_resources.yaml`, `operations.yaml`, `supply_chain.yaml`, `healthcare.yaml`, `education.yaml`, `legal.yaml`, `research.yaml`, `government.yaml`, `business_administration.yaml`, `general.yaml`
    - Each file must contain `domain`, `schema_version`, `skills`, `certifications`, `tools`, `keywords`, `education_requirements`
    - _Requirements: 1.2, 3.1, 3.2, 18.1_

  - [ ] 2.4 Create scoring configuration YAML files in `config/scoring/`
    - Create `default.yaml`, `computer_science.yaml`, `finance.yaml`, `healthcare.yaml`, `mechanical_engineering.yaml`
    - Each file must have weights summing to exactly 1.0
    - Finance config must weight `certification_match_weight` highly (e.g., 0.20); healthcare similarly
    - _Requirements: 5.1, 5.2, 5.4, 5.5_

  - [ ] 2.5 Create career path progression YAML files in `config/career_paths/`
    - Create `computer_science.yaml`, `engineering.yaml`, `finance.yaml`
    - Each file must include `progression_levels` (at least 3 levels) and `transitions` between them
    - _Requirements: 9.5_

- [ ] 3. Implement `TaxonomyLoader`
  - [ ] 3.1 Implement `TaxonomyLoader` class in `src/domain/taxonomy_loader.py`
    - Support `base_path` (system) and optional `user_path` (user-level override)
    - `load(domain)` auto-detects YAML or JSON from file extension
    - LRU cache (max 100 entries); `reload(domain)` clears cache entry
    - Falls back to `general.yaml` when domain-specific file not found; logs a warning
    - `list_available_domains()` scans both system and user paths
    - Validates taxonomy structure against `DomainTaxonomy` Pydantic model on load
    - _Requirements: 3.3, 3.4, 3.5, 18.1, 18.3, 25.3, 25.5_

  - [ ]* 3.2 Write unit tests for `TaxonomyLoader`
    - Test loading valid YAML and JSON files
    - Test LRU cache hit and miss behavior
    - Test fallback to default taxonomy with warning log
    - Test `reload()` forces fresh disk read
    - Test system/user path precedence (user overrides system)
    - _Requirements: 3.3, 3.5, 25.5_

- [ ] 4. Implement `ScoringConfigLoader`
  - [ ] 4.1 Implement `ScoringConfigLoader` class in `src/domain/scoring_config_loader.py`
    - `load(domain)` reads domain YAML from `config/scoring/`
    - Calls `validate_weights()` on load; raises `InvalidScoringConfigError` if invalid
    - Falls back to `default.yaml` and logs warning when domain-specific config not found
    - `get_default()` always returns a hardcoded fallback configuration
    - _Requirements: 5.1, 5.3, 5.4, 18.2, 18.4_

  - [ ]* 4.2 Write unit tests for `ScoringConfigLoader`
    - Test that valid config loads correctly
    - Test that `InvalidScoringConfigError` is raised when weights don't sum to 1.0
    - Test fallback to default config with warning log
    - _Requirements: 5.1, 5.5_

- [ ] 5. Implement `DomainDetector`
  - [ ] 5.1 Implement `DomainDetector` class in `src/domain/domain_detector.py`
    - Constructor accepts `TaxonomyLoader` and `min_confidence` (default 0.5)
    - `detect(text, text_type)` implements the hybrid keyword-taxonomy scoring algorithm:
      - Tokenize, extract unigrams, bigrams, trigrams
      - For each domain: compute `keyword_score`, `skill_score`, `tool_score`, `edu_score`
      - Compute weighted composite (0.4/0.3/0.2/0.1 for resume; 0.5/0.35/0.15 for job_description)
      - If top score >= min_confidence assign that domain; else assign "General"
      - Log top-3 candidates when `log_candidates=true`
    - `detect_batch(texts)` calls `detect` for each text
    - Returns `DomainDetectionResult` with `domain`, `confidence`, `candidates`, `matched_keywords`
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 21.1, 21.2, 21.3, 21.4, 21.5_

  - [ ]* 5.2 Write property test for domain confidence score bounds (Property 3)
    - **Property 3: Domain Confidence Score Bounds**
    - Use `@given(text=st.text(min_size=10, max_size=2000))` with at least 100 examples
    - Assert `0.0 <= result.confidence <= 1.0` for every input
    - **Validates: Requirements 21.2**

  - [ ]* 5.3 Write property test for highest confidence domain selection (Property 4)
    - **Property 4: Highest Confidence Domain Selection**
    - Use `@given(scores=st.dictionaries(...))` over arbitrary score maps
    - Assert that `_select_best_domain(scores)` picks the key with maximum value
    - Assert selected domain's confidence equals the max value in the scores dict
    - **Validates: Requirements 1.3**

  - [ ]* 5.4 Write unit tests for `DomainDetector`
    - Test correct domain detection for at least 5 representative domain texts
    - Test fallback to "General" for low-confidence text
    - Test confidence is 0.0 for empty text (returns "General")
    - Test `detect_batch` returns same results as individual `detect` calls
    - _Requirements: 1.1, 1.4, 21.3, 21.4_

- [ ] 6. Checkpoint — Core domain intelligence layer complete
  - Ensure all tests pass for `TaxonomyLoader`, `ScoringConfigLoader`, and `DomainDetector`; ask the user if questions arise.

- [ ] 7. Implement enhanced `FeatureExtractor`
  - [ ] 7.1 Modify `FeatureExtractor` in `src/processing/feature_extractor.py` to accept `TaxonomyLoader` and `DomainDetector`
    - Inject both components into constructor
    - `extract(cleaned_text, resume_id)` now:
      1. Calls `domain_detector.detect(text, "resume")`
      2. Calls `taxonomy_loader.load(detected_domain)`
      3. Extracts certifications: regex + case-insensitive match against taxonomy cert list
      4. Extracts tools: case-insensitive fuzzy match against taxonomy tool list
      5. Extracts licenses: regex for professional licenses (PE, CPA, RN, Bar Admission, MD)
      6. Extracts publications: section headers (Publications, Research, Papers) + DOI patterns
      7. Extracts achievements: section headers (Awards, Achievements, Honors)
      8. Extracts projects: section headers (Projects, Portfolio)
      9. Sets `feature_set.domain` from detection result
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [ ]* 7.2 Write unit tests for enhanced `FeatureExtractor`
    - Test certification extraction matches taxonomy list (not arbitrary strings)
    - Test tool extraction is case-insensitive and uses taxonomy
    - Test license regex patterns (PE, CPA, RN)
    - Test publication extraction from section headers and DOI
    - Test backward compatibility: legacy JSON without new fields populates empty lists
    - _Requirements: 4.1, 4.2, 4.3, 19.2, 19.3_

- [ ] 8. Implement database migration script
  - [ ] 8.1 Create `src/storage/migrations/migrate_v2.py` migration script
    - Add new columns to `jobs` table: `domain TEXT DEFAULT NULL`, `required_certifications TEXT DEFAULT '[]'`, `required_education TEXT DEFAULT '[]'`, `required_tools TEXT DEFAULT '[]'`
    - Create index `idx_jobs_domain ON jobs(domain)`
    - Skip migration if columns already exist (idempotent)
    - Log progress during execution
    - _Requirements: 7.1, 7.3, 7.4_

  - [ ] 8.2 Implement domain backfill logic in migration script
    - Iterate all existing `JobRole` records without a domain; run `domain_detector.detect(job.description, "job_description")` and update
    - Iterate all existing `FeatureSet` JSON files without a domain field; reconstruct text from skills and run detection; save updated JSON
    - Preserve all existing data (no deletions)
    - Log backfill progress and any failures
    - _Requirements: 7.4, 7.5, 19.1, 19.4_

  - [ ]* 8.3 Write integration tests for database migration
    - Create a test database with legacy schema and sample data
    - Run migration script and verify new columns exist
    - Verify all existing rows are preserved
    - Verify domain backfill populated `domain` for all rows
    - _Requirements: 7.4, 7.5, 19.4, 19.5_

- [ ] 9. Enhance `JobRoleStore` and `ResumeStore` for domain fields
  - [ ] 9.1 Update `SQLiteJobRoleStore` in `src/storage/job_store.py` to persist and query new `JobRole` fields
    - `save(job)` serializes `required_certifications`, `required_education`, `required_tools` as JSON text
    - `get(job_id)` deserializes new fields from JSON text back to lists
    - `list_all(domain=None)` adds optional domain filter using `idx_jobs_domain`
    - Auto-detect `domain` from `job.description` during `save()` if `job.domain` is None
    - _Requirements: 7.1, 7.2, 2.2_

  - [ ] 9.2 Update `FilesystemResumeStore` in `src/storage/resume_store.py` to read/write enhanced `FeatureSet`
    - `save(feature_set)` writes all new fields to JSON
    - `load(resume_id)` provides backward-compatible defaults for missing new fields (empty lists)
    - `list_all(domain=None)` adds optional domain filter by reading `domain` from each JSON file
    - _Requirements: 7.2, 19.2, 19.3_

  - [ ]* 9.3 Write unit tests for updated stores
    - Test `JobRoleStore.save` and `load` round-trip for all new fields
    - Test `list_all(domain="finance")` filters correctly
    - Test `ResumeStore.load` with legacy JSON (missing new fields) returns empty lists
    - _Requirements: 7.1, 7.2, 19.2, 19.3_

- [ ] 10. Implement domain-aware `Recommender` with pluggable scoring
  - [ ] 10.1 Update `compute_match_score` function in `src/recommender/scoring.py` to use `ScoringConfiguration`
    - Accept `scoring_config: ScoringConfiguration` parameter
    - Compute seven component scores: `semantic_similarity`, `skill_match` (Jaccard), `certification_match` (Jaccard), `experience_alignment`, `education_match`, `tool_match` (Jaccard), `publication_count`
    - Final score: `Σ(component_i * weight_i)` where weights come from `scoring_config`
    - Clamp output to [0.0, 1.0]
    - _Requirements: 5.3, 6.1, 6.5_

  - [ ]* 10.2 Write property test for match score bounds (Property 1)
    - **Property 1: Match Score Bounds for All Domain Configurations**
    - Use `@given(...)` over arbitrary resume fields, job fields, and valid scoring configs
    - Assert `0.0 <= score <= 1.0` for all generated inputs
    - **Validates: Requirements 6.5, 22.2**

  - [ ] 10.3 Update `Recommender.recommend()` in `src/recommender/recommender.py` to be domain-aware
    - For each job, call `scoring_config_loader.load(job.domain)` to get weights
    - Include `matched_certifications`, `matched_tools`, `missing_skills` in `Recommendation` output
    - Generate domain-aware rationale mentioning skills, certifications, and experience
    - Prioritize same-domain candidates by applying a domain match bonus or by domain-filtered FAISS search
    - _Requirements: 2.3, 6.1, 6.2, 6.3, 6.4_

  - [ ]* 10.4 Write unit tests for domain-aware `Recommender`
    - Test that finance job with CFA requirement scores higher for candidate with CFA vs. without
    - Test that `matched_certifications` and `matched_tools` appear in recommendation output
    - Test that recommendations are sorted by `match_score` descending
    - Test Jaccard similarity symmetry: `jaccard(A, B) == jaccard(B, A)`
    - _Requirements: 6.1, 6.2, 6.3_

- [ ] 11. Checkpoint — Core scoring and recommendation engine complete
  - Ensure all tests pass for `FeatureExtractor`, `Recommender`, and `ScoringConfigLoader`; ask the user if questions arise.

- [ ] 12. Implement `CareerPathEngine`
  - [ ] 12.1 Create `CareerPathEngine` class in `src/intelligence/career_path_engine.py`
    - Constructor: `job_store`, `taxonomy_loader`, `config_path="config/career_paths/"`
    - `recommend_next_roles(feature_set, target_domain=None, top_n=10)` implements:
      1. Load career progression config for target domain
      2. Identify current level from `years_experience` and skills count
      3. Find jobs at `current_level + 1` and `current_level + 2`
      4. Compute skill gap and readiness months using transition config
      5. Return `List[CareerPathRecommendation]` sorted by readiness score, capped at `top_n` (max 10)
    - Returns 3–10 results per requirements
    - _Requirements: 9.2, 9.3, 9.4, 9.5_

  - [ ]* 12.2 Write unit tests for `CareerPathEngine`
    - Test level identification for various `years_experience` values
    - Test that suggested roles are 1–2 levels above current level
    - Test skill gap correctly identifies missing skills
    - Test `top_n` cap is respected
    - _Requirements: 9.2, 9.3, 9.4_

- [ ] 13. Implement `CertificationAnalyzer`
  - [ ] 13.1 Create `CertificationAnalyzer` class in `src/intelligence/certification_analyzer.py`
    - Constructor: `taxonomy_loader`
    - `analyze(resume: FeatureSet, job: JobRole) -> CertificationAnalysis`
      - `obtained_certifications`: intersection of resume certs and domain taxonomy certs
      - `missing_required_certifications`: `job.required_certifications` not in `resume.certifications`
      - `recommended_certifications`: taxonomy certs not held and not required but relevant to domain
      - `certification_links`: hardcoded or config-driven dict of cert → provider URL
    - _Requirements: 10.2, 10.3, 10.4, 10.5_

  - [ ]* 13.2 Write unit tests for `CertificationAnalyzer`
    - Test obtained certs are correctly identified
    - Test missing required certs are correctly flagged
    - Test recommended certs exclude already-held certs
    - Test `certification_links` contains URLs for known certifications
    - _Requirements: 10.2, 10.3, 10.4, 10.5_

- [ ] 14. Implement `WorkforceInsightsEngine`
  - [ ] 14.1 Create `WorkforceInsightsEngine` class in `src/intelligence/workforce_insights.py`
    - Constructor: `job_store`, `resume_store`
    - `compute_skill_gaps(domain=None) -> List[SkillGap]`
      - Count skill demand from all (or domain-filtered) job `required_skills`
      - Count skill supply from all (or domain-filtered) resume `skills`
      - Compute `gap_ratio = demand / max(supply, 1)` and sort descending
    - `identify_emerging_skills(lookback_days=90, domain=None) -> List[EmergingSkill]`
      - Find skills in jobs created within `lookback_days` that appear in < 20% of candidate pool
      - Sort by `recent_job_count` descending
    - `compute_talent_availability() -> Dict[str, TalentAvailability]`
      - Group candidates and jobs by domain; compute counts and average match score
    - _Requirements: 11.2, 11.3, 11.5, 11.6_

  - [ ]* 14.2 Write unit tests for `WorkforceInsightsEngine`
    - Test `compute_skill_gaps` returns skills sorted by gap_ratio descending
    - Test `identify_emerging_skills` only returns skills with low candidate supply
    - Test `compute_talent_availability` groups correctly by domain
    - _Requirements: 11.2, 11.3, 11.6_

- [ ] 15. Checkpoint — Intelligence engines complete
  - Ensure all tests pass for `CareerPathEngine`, `CertificationAnalyzer`, and `WorkforceInsightsEngine`; ask the user if questions arise.

- [ ] 16. Implement new FastAPI endpoints
  - [ ] 16.1 Create domain detection and listing endpoints in `src/api/routes/domains.py`
    - `POST /domains/detect`: validate non-empty `text` field (400 if empty), call `domain_detector.detect(text, type)`, return `{"domain": ..., "confidence": ..., "candidates": [...]}`
    - `GET /domains`: query all domains from `taxonomy_loader.list_available_domains()`, enrich with candidate/job counts from stores, return array with `domain_name`, `taxonomy_file_path`, `candidate_count`
    - `GET /domains/{name}`: load taxonomy via `taxonomy_loader.load(name)`, return full taxonomy; return 404 if `TaxonomyNotFoundError`
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 13.1, 13.2, 13.3, 13.4, 14.1, 14.2, 14.3, 14.4_

  - [ ] 16.2 Create career path and certification analysis endpoints in `src/api/routes/intelligence.py`
    - `POST /career-path`: validate `resume_id` exists (404 if not), call `career_path_engine.recommend_next_roles()`, return recommendations array
    - `POST /certification-analysis`: validate `resume_id` and `job_id` (404 if not found), call `certification_analyzer.analyze()`, return `CertificationAnalysis`
    - `POST /workforce-insights`: accept optional `domain` filter, call `workforce_insights_engine`, return `WorkforceInsights`
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 16.1, 16.2, 16.3, 16.4, 16.5, 17.1, 17.2, 17.3, 17.4, 17.5_

  - [ ] 16.3 Register new routers in `src/api/main.py` and update dependency injection wiring
    - Include `domains` and `intelligence` routers
    - Wire `DomainDetector`, `TaxonomyLoader`, `ScoringConfigLoader`, `CareerPathEngine`, `CertificationAnalyzer`, `WorkforceInsightsEngine` as FastAPI dependencies
    - Run startup migration check (call migration if schema version is outdated)
    - _Requirements: 12.1, 15.1, 16.1, 17.1_

  - [ ]* 16.4 Write unit tests for all new API endpoints
    - Test `POST /domains/detect` returns 400 for empty text
    - Test `GET /domains/{name}` returns 404 for unknown domain
    - Test `POST /certification-analysis` returns 404 for invalid `resume_id`
    - Test `POST /career-path` returns 404 for invalid `resume_id`
    - Test all successful endpoints return 200 with expected JSON fields
    - _Requirements: 12.2, 12.3, 12.4, 12.5, 14.3, 15.5, 16.5_

- [ ] 17. Implement Streamlit UI pages
  - [ ] 17.1 Create `pages/domain_dashboard.py` Streamlit page
    - Aggregate candidate and job counts per domain from `ResumeStore` and `JobRoleStore`
    - Render horizontal bar chart for candidate distribution using Plotly
    - Render horizontal bar chart for job roles distribution using Plotly
    - Render summary table with Domain, Candidates, Job Roles, and Ratio columns
    - Page refreshes on st.rerun() trigger when new data is detected
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

  - [ ] 17.2 Create `pages/career_path.py` Streamlit page
    - Candidate dropdown (Resume ID or Name)
    - Display current profile: domain, experience, level, skills
    - On "Analyze" click: call `career_path_engine.recommend_next_roles()`
    - Render each recommendation as an expandable card with match score, readiness months, and required additional skills
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [ ] 17.3 Create `pages/certification_analysis.py` Streamlit page
    - Candidate dropdown and target job dropdown
    - On "Analyze" click: call `certification_analyzer.analyze()`
    - Display three sections: ✅ Obtained, ❌ Missing Required (with external links), 💡 Recommended (with external links)
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_

  - [ ] 17.4 Create `pages/workforce_insights.py` Streamlit page
    - Domain filter dropdown and timeframe selector
    - Display skill gaps table (Skill, Demand, Supply, Gap Ratio)
    - Display emerging skills list with job count and candidate count
    - Display talent availability table per domain
    - "Export Report as PDF" and "Export Data as CSV" buttons wired to report generation
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6_

  - [ ] 17.5 Register new pages in `app.py` navigation
    - Add "Domain Dashboard", "Career Path Recommender", "Certification Analysis", "Workforce Insights" to sidebar navigation
    - _Requirements: 8.1, 9.1, 10.1, 11.1_

- [ ] 18. Implement analytics reports generation
  - [ ] 18.1 Create `src/reports/report_generator.py` with report generation functions
    - `generate_domain_hiring_report(days=90)`: count candidates screened per domain over time period
    - `generate_skill_demand_report()`: top 50 most requested skills across all job roles
    - `generate_certification_trends_report()`: most common certifications in candidate pool with frequencies
    - `generate_candidate_pipeline_report()`: count candidates at match score thresholds (≥0.8, 0.6–0.8, <0.6) per domain
    - _Requirements: 20.1, 20.2, 20.3, 20.4_

  - [ ] 18.2 Implement PDF and CSV export in `src/reports/exporters.py`
    - `export_pdf(report_data, filename)`: generate PDF using `reportlab` or `fpdf`
    - `export_csv(report_data, filename)`: generate CSV using Python's `csv` module
    - Wire export functions to the Workforce Insights page export buttons
    - _Requirements: 20.5_

- [ ] 19. Implement plugin architecture and CLI validation tool
  - [ ] 19.1 Create `PluginManager` class in `src/plugins/plugin_manager.py`
    - `discover_plugins()`: scan `~/.resume_screening/plugins/` for `plugin.yaml` files
    - `_load_and_validate_plugin(plugin_dir)`: validate taxonomy, scoring config, and metadata against schemas
    - Validate taxonomy has ≥5 skills and ≥3 keywords
    - Validate scoring weights sum to 1.0 ± 0.01
    - Log warning and skip invalid plugins; continue with valid ones
    - _Requirements: 25.3, 25.4, 25.5_

  - [ ] 19.2 Implement CLI validation commands in `src/cli/commands.py`
    - `validate-plugin <path>`: validate plugin directory structure and all contained files
    - `list-plugins`: list all installed system and user plugins with validation status
    - Wire commands using `argparse` or `click`
    - _Requirements: 25.4_

  - [ ]* 19.3 Write unit tests for `PluginManager`
    - Test valid plugin is discovered and loaded
    - Test plugin with invalid scoring weights is skipped with warning
    - Test plugin with missing taxonomy fields is skipped with warning
    - _Requirements: 25.3_

- [ ] 20. Checkpoint — All implementation complete; run full test suite
  - Ensure all tests pass, including property-based tests and integration tests; ask the user if questions arise.

- [ ] 21. Write integration tests for end-to-end multi-domain processing
  - [ ] 21.1 Write integration tests in `tests/integration/test_multi_domain_pipeline.py`
    - Test full resume processing pipeline for Computer Science, Finance, Healthcare, Mechanical Engineering, and Marketing domain resumes
    - Verify domain is correctly detected and stored
    - Verify domain-specific fields (certifications, tools) are extracted
    - _Requirements: 22.3_

  - [ ]* 21.2 Write integration tests for domain-specific scoring
    - Create test jobs and candidates in 3 domains; verify scoring config for each domain is used
    - Verify certification-heavy domain (finance) scores CFA holder higher than non-holder by ≥0.15
    - _Requirements: 22.3_

  - [ ]* 21.3 Write integration tests for taxonomy loading on startup
    - Verify all taxonomy files in `data/taxonomies/` are discovered
    - Verify user-level taxonomies override system-level ones
    - _Requirements: 22.4_

- [ ] 22. Final checkpoint — Verify test coverage ≥ 85%
  - Run `pytest tests/ --cov=src --cov-report=html --cov-fail-under=85`; ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP delivery
- Property-based tests use [Hypothesis](https://hypothesis.readthedocs.io/); run with `pytest tests/ -m "hypothesis" --hypothesis-seed=random`
- All property tests reference both the design property number and the requirements clause they validate
- The migration script (Task 8) must be idempotent — safe to run multiple times
- Taxonomy YAML files (Task 2.3) are the largest single content creation task; start with the most-used domains (computer_science, finance, healthcare, mechanical_engineering) and use existing `data/skills_taxonomy.json` as source material for computer_science
- The `ScoringConfiguration.validate_weights()` method uses ±0.01 floating-point tolerance

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "2.1", "2.2"] },
    { "id": 1, "tasks": ["1.2", "1.3", "2.3", "2.4", "2.5"] },
    { "id": 2, "tasks": ["3.1", "4.1"] },
    { "id": 3, "tasks": ["3.2", "4.2", "5.1"] },
    { "id": 4, "tasks": ["5.2", "5.3", "5.4", "7.1"] },
    { "id": 5, "tasks": ["7.2", "8.1"] },
    { "id": 6, "tasks": ["8.2", "9.1", "9.2"] },
    { "id": 7, "tasks": ["8.3", "9.3", "10.1"] },
    { "id": 8, "tasks": ["10.2", "10.3"] },
    { "id": 9, "tasks": ["10.4", "12.1", "13.1", "14.1"] },
    { "id": 10, "tasks": ["12.2", "13.2", "14.2", "16.1", "16.2"] },
    { "id": 11, "tasks": ["16.3", "17.1", "17.2", "17.3", "17.4"] },
    { "id": 12, "tasks": ["16.4", "17.5", "18.1"] },
    { "id": 13, "tasks": ["18.2", "19.1"] },
    { "id": 14, "tasks": ["19.2", "19.3"] },
    { "id": 15, "tasks": ["21.1"] },
    { "id": 16, "tasks": ["21.2", "21.3"] }
  ]
}
```
