# Requirements Document

## Introduction

This feature refactors the existing Computer Science–focused AI-Powered Resume Screening System into a fully domain-agnostic Multi-Domain AI Recruitment and Talent Intelligence Platform. The Platform must support candidate evaluation and job matching across all major professional domains including Computer Science/IT, Data Science, AI, Mechanical Engineering, Civil Engineering, Electrical Engineering, Electronics Engineering, Finance, Accounting, Banking, Marketing, Sales, HR, Operations, Supply Chain, Healthcare, Education, Legal, Research, Government, and Business Administration. The architecture must not assume technology-related skills anywhere in the core pipeline, while preserving full backward compatibility with existing technology-domain resumes and job roles.

---

## Glossary

- **Platform**: The refactored Multi-Domain AI Recruitment and Talent Intelligence Platform (the system under specification).
- **Domain**: A professional field (e.g., `computer_science`, `finance`, `mechanical_engineering`) that groups related skills, certifications, tools, and keywords.
- **DomainManager**: The orchestration component responsible for loading and routing domain configuration.
- **TaxonomyLoader**: The component responsible for loading and validating domain taxonomy files from `data/taxonomies/`.
- **RoleClassifier**: The component that assigns a Domain to a JobRole based on its title and description.
- **DomainDetector**: The component that assigns a Domain to a candidate's resume text by scoring keyword matches against all loaded taxonomies.
- **Taxonomy**: A per-domain JSON file containing `skills`, `certifications`, `tools`, `keywords`, and `education_requirements` arrays.
- **ScoringConfiguration**: A per-domain YAML/JSON configuration file specifying the seven scoring weights used by the Recommender.
- **FeatureSet**: The Pydantic model representing extracted candidate features including domain, certifications, tools, education, licenses, projects, publications, and achievements.
- **JobRole**: The Pydantic model representing a job position, extended to include domain, required_certifications, required_education, and required_tools.
- **Recommender**: The matching component that scores candidates against job roles using domain-specific weights.
- **ExplainabilityEngine**: The component that generates domain-specific natural-language rationale for each recommendation.
- **CareerPathEngine**: The component that suggests next career roles based on a candidate's current skills and domain.
- **CertificationAnalyzer**: The component that identifies obtained, missing, and recommended certifications for a candidate.
- **WorkforceInsightsEngine**: The component that aggregates supply-demand analytics across domains.
- **Plugin**: A new domain added by dropping a taxonomy file and scoring config file into the designated directories, with no code modifications required.
- **Backward Compatibility**: Existing `computer_science` resumes and job roles continue to produce correct results after the refactor.
- **EARS**: Easy Approach to Requirements Syntax — the pattern language used for all acceptance criteria.

---

## Requirements

### Requirement 1: Domain Intelligence Layer

**User Story:** As a Platform administrator, I want the Platform to automatically detect the professional domain of any resume or job description, so that domain-appropriate processing rules are applied without manual configuration.

#### Acceptance Criteria

1. WHEN a resume text is provided to the DomainDetector, THE DomainDetector SHALL assign the most probable Domain and return a confidence score in the range [0.0, 1.0]; IF two or more domains share the highest keyword match count, THE DomainDetector SHALL select the Domain whose name is lexicographically first as the tiebreaker.
2. IF multiple domains have keyword-match scores within 0.05 of the top score, THEN THE DomainDetector SHALL return all such domains (up to three) with their individual scores in the DomainDetectionResult `candidates` list, with the primary assigned Domain appearing as the first entry.
3. WHEN a job description text is provided to the RoleClassifier, THE RoleClassifier SHALL assign a Domain to the corresponding JobRole; IF no loaded Taxonomy yields a keyword-match score above 0.0 for the text, THE RoleClassifier SHALL assign `"unknown"` and still persist the JobRole.
4. WHEN the DomainManager is initialised, THE DomainManager SHALL load all Taxonomy files present in `data/taxonomies/` and make them available to the DomainDetector without requiring code modification; IF the `data/taxonomies/` directory is empty, THE DomainManager SHALL initialise successfully with zero loaded Domains.
5. IF a resume text contains no recognisable domain keywords, THEN THE DomainDetector SHALL return the Domain value `"unknown"` with a confidence score of 0.0.
6. THE DomainManager SHALL expose a list of all currently loaded Domain names via a `get_available_domains()` method that returns a list of strings sorted alphabetically.

---

### Requirement 2: Domain Taxonomy Files

**User Story:** As a Platform administrator, I want each professional domain to have its own taxonomy file, so that skill matching and extraction are domain-accurate and not biased toward technology.

#### Acceptance Criteria

1. THE TaxonomyLoader SHALL attempt to load a Taxonomy for each of the following domains from `data/taxonomies/`: `technology`, `finance`, `accounting`, `marketing`, `sales`, `hr`, `mechanical`, `civil`, `electrical`, `healthcare`, `legal`, `education`, `research`; IF any of these mandatory domain files is absent at startup, THE TaxonomyLoader SHALL log a WARNING identifying the missing domain name and continue loading the remaining files.
2. WHEN a Taxonomy file is loaded, THE TaxonomyLoader SHALL validate it against the JSON Schema at `schemas/domain_taxonomy.schema.json`; IF validation fails, THE TaxonomyLoader SHALL log a WARNING identifying the file path and the validation failure reason, skip loading that Domain, and continue loading remaining files without raising a fatal error.
3. WHEN the TaxonomyLoader loads a Taxonomy file successfully, THE TaxonomyLoader SHALL emit a structured log entry at INFO level containing the domain name and the count of skills, certifications, tools, and keywords loaded.
4. WHEN a new Taxonomy file is placed in `data/taxonomies/` and the Platform is restarted, THE TaxonomyLoader SHALL load it without any code modification.
5. THE Platform SHALL expose the `data/taxonomies/` directory as the single authoritative source for domain knowledge; no domain-specific skill, keyword, certification, or tool lists SHALL exist as literals in Python source code or in `config.yaml`.

---

### Requirement 3: Enhanced Feature Extraction

**User Story:** As a recruiter, I want the Platform to extract domain-specific candidate attributes beyond skills, so that candidates in non-technology domains are evaluated on the attributes relevant to their field.

#### Acceptance Criteria

1. WHEN a resume is processed, THE FeatureExtractor SHALL populate the `domain` field of the FeatureSet using the DomainDetector; IF the DomainDetector raises an exception, THE FeatureExtractor SHALL set `domain` to `"unknown"` and continue processing without propagating the exception.
2. WHEN a resume is processed, THE FeatureExtractor SHALL attempt to extract `certifications`, `tools`, `education`, `licenses`, `projects`, `publications`, and `achievements` fields; IF extraction finds no content for a field, THE FeatureExtractor SHALL leave that field as an empty list and continue processing.
3. WHEN extracting skills, THE FeatureExtractor SHALL use only the Taxonomy for the detected Domain; IF no Taxonomy is loaded for the detected Domain (other than `"unknown"`), THE FeatureExtractor SHALL fall back to the `technology` Taxonomy and log a WARNING with the detected domain name.
4. WHEN a resume text is processed, THE FeatureExtractor SHALL attempt to extract total years of experience using the existing regex-based date-range approach; IF no date ranges are found, THE FeatureExtractor SHALL set `years_experience` to `None` and continue processing.
5. IF the detected Domain is `"unknown"`, THEN THE FeatureExtractor SHALL fall back to the `technology` Taxonomy for skill extraction to preserve backward compatibility.

---

### Requirement 4: Multi-Domain Scoring Engine

**User Story:** As a recruiter, I want the match score between a candidate and a job to reflect domain-specific priorities, so that a Finance candidate is not penalised for lacking GitHub contributions and a Research candidate is rewarded for publications.

#### Acceptance Criteria

1. THE Recommender SHALL compute a match score using the formula: `score = w_semantic × cosine_similarity + w_skill × jaccard(skills) + w_cert × jaccard(certifications) + w_exp × experience_alignment + w_edu × education_match + w_tool × jaccard(tools) + w_pub × publication_score`, where all seven weights are loaded from the ScoringConfiguration for the job's Domain and each component value is independently clamped to [0.0, 1.0] before multiplication.
2. WHEN no ScoringConfiguration file exists for a given Domain, THE Recommender SHALL use the default ScoringConfiguration with the weights: semantic=0.4, skill=0.25, certification=0.1, experience=0.1, education=0.05, tool=0.05, publication=0.05.
3. THE ScoringConfiguration for a Domain SHALL be read from `data/scoring_configs/{domain}.yaml`; no scoring weights SHALL be hardcoded in application source code.
4. WHEN a ScoringConfiguration is loaded, THE Platform SHALL validate that the seven weights sum to 1.0 (±0.01); IF the validation fails, THEN THE Platform SHALL raise a `ScoringConfigValidationError` and refuse to start.
5. THE Recommender SHALL clip the final match score to the closed interval [0.0, 1.0] after applying the weighted sum.
6. WHEN the `technology` ScoringConfiguration specifies semantic=0.5, skill=0.3, experience=0.1, certification=0.1, education=0.0, tool=0.0, publication=0.0, and the candidate FeatureSet has no certifications, tools, or publications, THE Recommender SHALL produce a match score that equals the result of `0.6×semantic + 0.3×skill + 0.1×experience` within a tolerance of 0.05 for a given set of component values.

---

### Requirement 5: Job Role Classification

**User Story:** As a recruiter, I want job roles to be automatically classified into their professional domain, so that domain-specific scoring is applied automatically without manual tagging.

#### Acceptance Criteria

1. WHEN a JobRole is created via the API, THE RoleClassifier SHALL assign a Domain to the JobRole and persist it in the `domain` field; IF no loaded Taxonomy yields a keyword-match score above 0.0 for the combined title and description text, THE RoleClassifier SHALL persist the JobRole with `domain` set to `"unknown"`.
2. WHEN a JobRole title contains a recognised role name (e.g., "Software Engineer", "Financial Analyst", "Mechanical Design Engineer"), THE RoleClassifier SHALL assign the corresponding Domain with a confidence score ≥ 0.7.
3. WHEN a JobRole domain cannot be determined from the title alone (confidence < 0.7), THE RoleClassifier SHALL also analyse the `description` field to assign a Domain.
4. IF a JobRole domain cannot be determined from either the title or the description, THEN THE RoleClassifier SHALL assign `"unknown"` and the Recommender SHALL apply the default ScoringConfiguration.
5. THE RoleClassifier SHALL store its domain assignment and confidence score in the JobRole record in the database.

---

### Requirement 6: Explainable AI Recommendations

**User Story:** As a candidate or recruiter, I want each recommendation to include a domain-specific natural-language explanation, so that the score is interpretable and actionable.

#### Acceptance Criteria

1. WHEN the Recommender produces a Recommendation, THE ExplainabilityEngine SHALL generate a rationale that lists: the names of matched skills, the names of matched certifications, the names of missing required skills (present in the job's Taxonomy skills but absent from the FeatureSet), the names of missing required certifications, and the experience gap in years (job required minus candidate years_experience, or 0 if candidate meets or exceeds).
2. WHEN the candidate Domain matches the job Domain, THE ExplainabilityEngine SHALL reference at least one domain-specific noun from the job Domain's Taxonomy `keywords` list in the rationale; IF the Domain's Taxonomy `keywords` list is empty, THE ExplainabilityEngine SHALL omit domain-specific terminology without error.
3. WHEN the candidate Domain does not match the job Domain, THE ExplainabilityEngine SHALL include a cross-domain note of the form "Note: candidate domain is {candidate_domain}, role requires {job_domain}" in the rationale; WHEN the candidate Domain matches the job Domain, THE ExplainabilityEngine SHALL omit any domain alignment commentary.
4. THE Recommendation model SHALL include `matched_certifications`, `missing_skills`, `missing_certifications`, and `domain_match` fields (where `domain_match` is a boolean: `True` if candidate and job domains are equal and neither is `"unknown"`) in addition to the existing `matched_skills` and `rationale` fields.
5. THE ExplainabilityEngine SHALL produce rationale strings of no more than 500 characters; IF the generated rationale exceeds 500 characters, THE ExplainabilityEngine SHALL truncate it at 497 characters and append `"..."`.

---

### Requirement 7: Plugin Architecture for New Domains

**User Story:** As a Platform administrator, I want to add a new professional domain by adding two files, so that the Platform can support any future domain without code changes.

#### Acceptance Criteria

1. THE Platform SHALL load a new Domain when a Taxonomy file is placed in `data/taxonomies/{domain}.json` and a ScoringConfiguration file is placed in `data/scoring_configs/{domain}.yaml` and the Platform is restarted.
2. THE Platform SHALL NOT require any source code modification to support a new Domain; the set of domain names that the Platform recognises SHALL be derived solely from the files present in `data/taxonomies/` at startup.
3. WHEN a Plugin Domain is loaded, THE DomainManager SHALL make it available to the DomainDetector, RoleClassifier, FeatureExtractor, and Recommender automatically without any registration step.
4. THE TaxonomyLoader SHALL emit a structured log entry at INFO level for each Domain loaded successfully, including the domain name and the count of skills, certifications, tools, and keywords loaded.
5. IF a Taxonomy file is malformed (unparseable JSON) or fails schema validation, THEN THE Platform SHALL log an ERROR with the file path and skip loading that Domain without terminating the startup sequence; IF all Taxonomy files are malformed or absent, THE Platform SHALL still start successfully with zero loaded Domains and log a single WARNING noting that no domains are available.

---

### Requirement 8: Database Schema Enhancements

**User Story:** As a data engineer, I want the database to store all extended candidate and job attributes, so that analytics and filtering across domains are fully supported.

#### Acceptance Criteria

1. THE Platform SHALL store the following candidate attributes in the resume feature store: `domain` (TEXT, default `"technology"`), `certifications` (JSON array), `licenses` (JSON array), `publications` (JSON array), `awards` (JSON array), `career_stage` (TEXT).
2. THE Platform SHALL store the following job attributes in the jobs database: `domain` (TEXT, default `"technology"`), `required_certifications` (JSON array), `required_education` (TEXT), `required_tools` (JSON array).
3. WHEN a new column is added to an existing SQLite table, THE Platform SHALL apply the schema change via a migration wrapped in a single transaction that does not drop or truncate existing rows; IF the transaction fails, THE Platform SHALL roll back all changes made within that transaction so the table's row count and column values are identical to the pre-migration state.
4. THE Platform SHALL create database indexes on the `domain` column for both the job and resume tables to support domain-filtered queries; WHEN an index already exists, THE migration SHALL use `CREATE INDEX IF NOT EXISTS` to avoid an error.
5. WHEN reading a legacy record that has `domain` set to NULL or has no `domain` column, THE Platform SHALL treat the value as `"technology"` for all read operations without modifying the stored record.

---

### Requirement 9: Domain Dashboard UI Page

**User Story:** As a recruiter, I want a dedicated dashboard page showing domain-level hiring metrics, so that I can understand talent supply and demand across professional domains at a glance.

#### Acceptance Criteria

1. THE Platform SHALL provide a Streamlit page at `pages/domain_dashboard.py` that displays the count of candidates and job roles per Domain as a bar chart or table.
2. WHEN a recruiter selects a Domain in the dashboard, THE Platform SHALL display the top 10 skills with the highest demand count (number of job roles in that Domain requiring each skill) and the top 5 certifications with the highest demand count for that Domain.
3. WHEN a recruiter selects a Domain in the dashboard, THE Platform SHALL display the average match score across all candidate-job recommendation pairs in that Domain; WHEN no candidates or job roles exist for the selected Domain, THE Platform SHALL display 0.0 as the average match score.
4. THE domain dashboard page SHALL load within 5 seconds when the candidate and job stores contain up to 1,000 records each, measured from the time the user selects a Domain to the time all widgets are rendered.

---

### Requirement 10: Career Path UI Page

**User Story:** As a candidate, I want to see suggested next career roles based on my current profile, so that I can plan my professional development.

#### Acceptance Criteria

1. THE Platform SHALL provide a Streamlit page at `pages/career_path.py` that accepts a resume upload and returns a list of up to 5 suggested next roles, ranked by readiness score descending.
2. WHEN a career path recommendation is computed, THE CareerPathEngine SHALL identify, for each suggested role, the skills present in the role's Taxonomy that are absent from the candidate's FeatureSet `skills` list, and display them as the gap list.
3. WHEN a career path recommendation is computed, THE CareerPathEngine SHALL estimate the candidate's readiness in months using the formula `ceil(missing_skill_count / 2)`; WHEN the candidate already has all required skills for a target role, THE CareerPathEngine SHALL return a readiness estimate of 0 months.
4. THE career path page SHALL display the candidate's current Domain and career level, where career level is derived from `years_experience` as: 0–2 years → "Junior", 3–5 years → "Mid-level", 6–10 years → "Senior", >10 years → "Principal"; WHEN `years_experience` is `None`, THE page SHALL display "Unknown" for career level.

---

### Requirement 11: Certification Analysis UI Page

**User Story:** As a candidate, I want to see which certifications I already have, which I am missing for a target role, and which are recommended for my domain, so that I can prioritise my certification study plan.

#### Acceptance Criteria

1. THE Platform SHALL provide a Streamlit page at `pages/certification_analysis.py` that accepts a resume upload and a target job role selection as inputs.
2. WHEN certification analysis is requested, THE CertificationAnalyzer SHALL identify certifications that appear in both the candidate's `certifications` list and the job's `required_certifications` list using case-insensitive string equality, and report them as matched.
3. WHEN certification analysis is requested, THE CertificationAnalyzer SHALL list certifications that are in the job's `required_certifications` list but absent from the candidate's `certifications` list (case-insensitive) as missing.
4. WHEN certification analysis is requested, THE CertificationAnalyzer SHALL recommend additional certifications from the job Domain's Taxonomy `certifications` array that are not in the candidate's `certifications` list (case-insensitive) and not already in the `required_certifications` list.
5. WHEN a certification has a `provider_url` key specified in the Taxonomy file, THE CertificationAnalyzer SHALL include that URL in the `certification_links` map keyed by certification name; WHEN no `provider_url` is specified for a certification in the Taxonomy file, THE CertificationAnalyzer SHALL omit that certification from `certification_links`.

---

### Requirement 12: Workforce Insights UI Page

**User Story:** As an HR analyst, I want to see supply-demand analytics for skills across domains, so that I can identify skill gaps in the candidate pipeline and plan targeted outreach.

#### Acceptance Criteria

1. THE Platform SHALL provide a Streamlit page at `pages/workforce_insights.py` that displays skill gap data across all Domains; WHEN the Domain filter is set to a Domain that has no associated jobs or candidates, THE page SHALL display an empty table with the column headers intact rather than an error.
2. WHEN workforce insights are loaded, THE WorkforceInsightsEngine SHALL compute for each skill: the demand count (number of distinct job roles whose `required_tools` or Taxonomy skill list includes the skill), the supply count (number of distinct candidates whose `skills` list includes the skill), and the gap ratio defined as `demand_count / max(supply_count, 1)`.
3. WHEN workforce insights are loaded, THE WorkforceInsightsEngine SHALL classify a skill as emerging IF it appears in the `required_tools` or skill list of at least one job role created within the last 30 calendar days AND is present in fewer than 10% of all candidate FeatureSets stored at the time of the query; a skill with zero appearances in jobs created in the last 30 days SHALL NOT be classified as emerging regardless of candidate supply.
4. THE workforce insights page SHALL allow the recruiter to filter the skill gap and emerging skills views by Domain using a selectbox; selecting "All Domains" SHALL aggregate data across all Domains.
5. THE WorkforceInsightsEngine SHALL return results within 10 seconds for datasets containing up to 5,000 resumes and 1,000 job roles, measured from the time the query is initiated to the time results are available for rendering.

---

### Requirement 13: New API Endpoints

**User Story:** As an API consumer, I want dedicated endpoints for domain management, career path, certification analysis, and workforce insights, so that external systems can integrate with the Platform's intelligence features.

#### Acceptance Criteria

1. WHEN a `POST /domains/detect` request is received with a `text` field containing a non-empty string of up to 50,000 characters, THE Platform SHALL return HTTP 200 with a DomainDetectionResult containing `domain`, `confidence`, and `candidates` fields.
2. WHEN a `GET /domains` request is received, THE Platform SHALL return HTTP 200 with a JSON array of all currently loaded Domain names as strings.
3. WHEN a `GET /domains/{name}` request is received and the named Domain is loaded, THE Platform SHALL return HTTP 200 with the full Taxonomy object; WHEN the named Domain is not loaded, THE Platform SHALL return HTTP 404 with a `NOT_FOUND` error body conforming to the existing error schema.
4. WHEN a `POST /career-path` request is received with a `resume_id` that exists in the resume store, THE Platform SHALL return HTTP 200 with an array of up to 5 CareerPathRecommendation objects; WHEN the `resume_id` does not exist, THE Platform SHALL return HTTP 404 with a `NOT_FOUND` error body.
5. WHEN a `POST /certification-analysis` request is received with a `resume_id` and `job_id` that both exist, THE Platform SHALL return HTTP 200 with a CertificationAnalysis object; WHEN either ID does not exist, THE Platform SHALL return HTTP 404 with a `NOT_FOUND` error body.
6. WHEN a `POST /workforce-insights` request is received with an optional `domain` filter, THE Platform SHALL return HTTP 200 with a WorkforceInsights object; WHEN the `domain` filter value is provided but does not match any loaded Domain, THE Platform SHALL return HTTP 404 with a `NOT_FOUND` error body.
7. WHEN any new endpoint receives a request with a missing required field, THE Platform SHALL return HTTP 400 with a `VALIDATION_ERROR` body conforming to the existing error schema; THE Platform SHALL NOT return HTTP 200 with validation error details embedded in the response body.

---

### Requirement 14: Configuration-Driven Domain Settings

**User Story:** As a Platform administrator, I want all domain-specific settings to reside in configuration files, so that domain behaviour can be changed without modifying or redeploying application code.

#### Acceptance Criteria

1. THE Platform SHALL read all domain scoring weights exclusively from files in `data/scoring_configs/`; no scoring weight values SHALL appear as numeric literals assigned to weight variables in Python source files.
2. THE Platform SHALL read all domain skill, certification, tool, and keyword lists exclusively from files in `data/taxonomies/`; no domain-specific lists SHALL be present as literals in Python source code or in `config.yaml`.
3. WHEN the `config.yaml` `pipeline.skills_taxonomy_path` key is present, THE Platform SHALL use its value as the file path for the `technology` domain Taxonomy, overriding the default `data/taxonomies/technology.json` path; this legacy override SHALL be honoured whenever the key exists in `config.yaml` regardless of any other configuration state.
4. WHEN the Platform starts, THE Platform SHALL validate all taxonomy files against `schemas/domain_taxonomy.schema.json` and all scoring config files against `schemas/scoring_config.schema.json`; IF any file fails validation, THE Platform SHALL log an error identifying the file path and the specific validation failure reason as a string.

---

### Requirement 15: Backward Compatibility

**User Story:** As an existing user of the technology-domain screening system, I want all previously stored resumes and job roles to continue working correctly after the refactor, so that there is no disruption to ongoing recruitment workflows.

#### Acceptance Criteria

1. WHEN a FeatureSet stored before the refactor is read from the resume store and its `domain` field is absent or NULL, THE Platform SHALL treat it as `"technology"` for all downstream processing without modifying the stored record.
2. WHEN a JobRole stored before the refactor is read from the job store and its `domain` field is absent or NULL, THE Platform SHALL treat it as `"technology"` for all downstream processing without modifying the stored record.
3. WHEN the `technology` ScoringConfiguration specifies semantic=0.5, skill=0.3, experience=0.1, certification=0.1, education=0.0, tool=0.0, publication=0.0, and the candidate FeatureSet has no certifications, tools, or publications, THE Recommender SHALL produce a match score that differs by no more than 0.05 from the result of `0.6×semantic + 0.3×skill + 0.1×experience` for the same component values.
4. THE Platform SHALL process all existing Streamlit pages (home, screen_resume, bulk_ranking, skill_gap, job_recommender, analytics_dashboard, candidate_comparison, manage_jobs, settings, analytics, model_training) without modification to those page files.
5. THE existing API endpoints (`POST /resumes`, `GET /resumes/{id}`, `POST /jobs`, `GET /jobs/{id}`, `POST /recommendations`, `POST /batch`, `POST /models/train`, `GET /models/{id}/eval`) SHALL remain functional and return responses conforming to their existing GET response model schemas.

---

### Requirement 16: Domain Detection — Round-Trip Consistency

**User Story:** As a quality engineer, I want the domain detection output to be deterministic and consistent, so that repeated calls with the same input always return the same domain.

#### Acceptance Criteria

1. FOR ALL valid resume texts (defined as a non-null string of 1–50,000 characters), calling the DomainDetector with the same text twice in the same process lifetime SHALL return the same `domain` value and `confidence` score.
2. FOR ALL valid resume texts, the `confidence` score returned by the DomainDetector SHALL be in the closed interval [0.0, 1.0].
3. FOR ALL DomainDetectionResult objects, the sum of scores in the `candidates` list SHALL be less than or equal to the number of taxonomy keywords that appear in the input text (counting each keyword occurrence once).
4. WHEN the DomainDetector assigns a Domain with confidence ≥ 0.5, THE assigned Domain SHALL appear as the first entry in the `candidates` list.

---

### Requirement 17: Taxonomy Round-Trip Validity

**User Story:** As a quality engineer, I want the taxonomy serialisation and deserialisation to be loss-free, so that loaded taxonomies match their source files exactly.

#### Acceptance Criteria

1. FOR ALL Taxonomy objects loaded by the TaxonomyLoader, serialising the object to JSON and re-loading it via the TaxonomyLoader SHALL produce a DomainTaxonomy object whose `skills`, `certifications`, `tools`, and `keywords` sets are equal to those of the original (order-insensitive set equality).
2. FOR ALL Taxonomy files in `data/taxonomies/`, the TaxonomyLoader SHALL produce a DomainTaxonomy whose `skills` list length equals the number of distinct skill entries in the source file (duplicates excluded).
3. WHEN the TaxonomyLoader loads a Taxonomy file successfully, it SHALL be possible to retrieve the loaded Taxonomy from the DomainManager by its `domain` name and receive the same object.

---

### Requirement 18: Scoring Weight Validation

**User Story:** As a quality engineer, I want all scoring configurations to be validated at load time, so that misconfigured weight files do not silently produce incorrect scores.

#### Acceptance Criteria

1. FOR ALL ScoringConfiguration objects loaded at startup, the seven weight fields SHALL sum to 1.0 ± 0.01.
2. WHEN a ScoringConfiguration file whose weights do not sum to 1.0 ± 0.01 is placed in `data/scoring_configs/`, THE Platform SHALL raise a `ScoringConfigValidationError` on startup and log the file path and the actual computed sum.
3. WHEN a ScoringConfiguration file contains a weight value outside [0.0, 1.0], THE Platform SHALL raise a `ScoringConfigValidationError` specifying the field name and the invalid value.
4. WHEN a ScoringConfiguration file is unparseable (invalid YAML syntax or missing required weight fields), THE Platform SHALL raise a `ScoringConfigValidationError` specifying the file path and the parse error message.
5. FOR ALL valid ScoringConfiguration objects (weights sum to 1.0 ± 0.01, each weight in [0.0, 1.0]), computing the match score with the Recommender SHALL return a value in [0.0, 1.0] regardless of the individual weight distribution.

---

### Requirement 19: Analytics and Reporting

**User Story:** As an HR analyst, I want the Platform to generate domain-level hiring reports, so that stakeholders can review hiring pipeline health across professional domains.

#### Acceptance Criteria

1. THE Platform SHALL provide an analytics report that shows the count of candidates per detected Domain, delivered as a JSON response or Streamlit chart.
2. THE Platform SHALL provide an analytics report that shows the top 10 skills with the highest demand count (number of job roles requiring each skill) per Domain.
3. THE Platform SHALL provide an analytics report that shows certification trends per Domain: the top 10 certifications most frequently held by candidates versus the top 10 most frequently listed in job `required_certifications`.
4. THE Platform SHALL provide a candidate pipeline analytics view showing, per Domain, the count of candidates at each match-score band: [0.0, 0.3) low, [0.3, 0.7) medium, [0.7, 1.0] high.
5. WHEN an analytics report is requested for a Domain that has no candidates, THE Platform SHALL return an empty data structure (empty array or object with zero counts) rather than an error.

---

### Requirement 20: Test Coverage

**User Story:** As a quality engineer, I want at minimum 85% test coverage across all new modules, so that regressions are caught before deployment.

#### Acceptance Criteria

1. THE Platform SHALL include unit tests for DomainDetector covering: correct domain assignment for technology, finance, mechanical, and healthcare resume texts; the `"unknown"` domain for an empty string and a string containing no taxonomy keywords; and that `confidence` is always in [0.0, 1.0].
2. THE Platform SHALL include unit tests for TaxonomyLoader covering: successful load of a valid taxonomy file, schema validation failure (file skipped, WARNING logged), and a missing file (WARNING logged, no exception raised).
3. THE Platform SHALL include unit tests for the multi-domain Recommender covering: correct weighted score computation for technology (semantic=0.5, skill=0.3, exp=0.1, cert=0.1), finance (skill=0.4, cert=0.2, exp=0.2, semantic=0.2), and research (pub=0.3, skill=0.25, exp=0.2, semantic=0.15, citations=0.1) scoring profiles; and that the output score is clamped to [0.0, 1.0].
4. THE Platform SHALL include property-based tests for the Recommender verifying: FOR ALL valid ScoringConfiguration objects (seven weights summing to 1.0 ± 0.01, each in [0.0, 1.0]) and all valid candidate-job input pairs (non-null FeatureSet and JobRole with all numeric component values in [0.0, 1.0]), the match score lies in [0.0, 1.0].
5. THE Platform SHALL include property-based tests for the DomainDetector verifying: FOR ALL non-empty strings of 1–50,000 characters, the confidence score lies in [0.0, 1.0] and the returned domain is a non-empty string.
6. THE Platform SHALL include taxonomy validation tests that verify: FOR ALL Taxonomy files in `data/taxonomies/`, the file conforms to `schemas/domain_taxonomy.schema.json` and the `skills` list is non-empty.
7. WHEN the test suite is run with `pytest --cov=src --cov-fail-under=85`, THE Platform SHALL not report coverage below 85%.

