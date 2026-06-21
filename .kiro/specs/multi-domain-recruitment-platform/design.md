# Design Document — Multi-Domain AI Recruitment Platform

## Overview

This design transforms the existing Computer Science-focused Resume Screening System into a domain-agnostic AI Recruitment and Talent Intelligence Platform supporting all major professional domains through a plugin-based, configuration-driven architecture.

### Goals

- **Domain Agnostic**: Support 20+ professional domains (Technology, Engineering, Finance, Healthcare, Legal, Marketing, HR, etc.) without code modifications
- **Configuration-Driven**: Add new domains by providing taxonomy and scoring configuration files only
- **Backward Compatible**: Preserve existing functionality and data during migration
- **Plugin Architecture**: Enable third-party domain contributions through formal schemas
- **Enhanced Intelligence**: Add career path analysis, certification gap detection, and workforce insights
- **Performance**: Maintain existing SLA (<2s per resume, <1s for 1000 job matches)

### Key Components

1. **Domain Intelligence Layer**: Domain detection, taxonomy management, and domain-specific scoring
2. **Enhanced Feature Extraction**: Extended resume attributes (certifications, licenses, publications, achievements)
3. **Pluggable Scoring Engine**: Domain-specific scoring weights loaded from configuration
4. **Career Path Engine**: Next-role suggestions with skill gap analysis
5. **Certification Analyzer**: Existing, missing, and recommended certifications
6. **Workforce Insights Engine**: Skill demand/supply analytics and hiring trends

## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Client Layer                                   │
│  ┌──────────────────────┐          ┌────────────────────────────────┐  │
│  │  Streamlit UI        │          │  FastAPI REST API              │  │
│  │  (app.py + pages/)   │          │  (/docs OpenAPI)               │  │
│  └──────────────────────┘          └────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      Domain Intelligence Layer (NEW)                     │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────────┐   │
│  │ DomainDetector   │  │ TaxonomyLoader   │  │ ScoringConfigLoader│   │
│  │ (NLP-based)      │  │ (YAML/JSON)      │  │ (YAML/JSON)        │   │
│  └──────────────────┘  └──────────────────┘  └────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         Core Processing Layer                            │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                    Processing Pipeline                            │  │
│  │  ResumeParser → TextCleaner → FeatureExtractor (enhanced)        │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                 Matching & Recommendation Engine                  │  │
│  │  Recommender (domain-aware) → ScoringEngine (pluggable weights) │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │              Intelligence Engines (NEW)                           │  │
│  │  CareerPathEngine │ CertificationAnalyzer │ WorkforceInsights    │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           Storage Layer                                  │
│  ┌─────────────────┐  ┌──────────────────┐  ┌─────────────────────┐   │
│  │ JobRoleStore    │  │ ResumeStore      │  │ FAISSIndex          │   │
│  │ (SQLite)        │  │ (Filesystem JSON)│  │ (Vector Search)     │   │
│  └─────────────────┘  └──────────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    Configuration & Data Files                            │
│  data/taxonomies/           config/scoring/        config/career_paths/ │
│    computer_science.yaml      computer_science.yaml    progression.yaml │
│    mechanical_eng.yaml        mechanical_eng.yaml                       │
│    finance.yaml               finance.yaml                              │
│    ...                        ...                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

### Domain Intelligence Layer Architecture

```mermaid
graph TB
    A[Resume/Job Text] --> B[DomainDetector]
    B --> C{Keyword Analysis}
    B --> D{Taxonomy Matching}
    C --> E[Confidence Scoring]
    D --> E
    E --> F{Confidence >= Threshold?}
    F -->|Yes| G[Assign Domain]
    F -->|No| H[Assign 'General' Domain]
    G --> I[TaxonomyLoader]
    H --> I
    I --> J[Load Domain Taxonomy YAML]
    J --> K[Return: Skills, Certs, Tools, Keywords]
    G --> L[ScoringConfigLoader]
    H --> L
    L --> M[Load Scoring Weights YAML]
    M --> N[Return: Weight Configuration]
```

### Dependency Injection Architecture

The system follows SOLID principles with dependency injection for all major components:

```python
# Application startup (main.py or app.py)
config = ConfigLoader.load("config.yaml")

# Domain Intelligence Layer
taxonomy_loader = TaxonomyLoader(base_path="data/taxonomies/")
scoring_loader = ScoringConfigLoader(base_path="config/scoring/")
domain_detector = DomainDetector(
    taxonomy_loader=taxonomy_loader,
    min_confidence=config.domain_detection.min_confidence
)

# Storage Layer
job_store = SQLiteJobRoleStore(db_path=config.storage.jobs_db_path)
resume_store = FilesystemResumeStore(base_dir=config.storage.resumes_dir)
faiss_index = FAISSIndex(index_path=config.storage.faiss_index_path)

# Processing Pipeline
parser = ResumeParser()
cleaner = TextCleaner(config=config.cleaner)
extractor = FeatureExtractor(
    nlp_engine=nlp_engine,
    taxonomy_loader=taxonomy_loader,
    domain_detector=domain_detector
)
pipeline = Pipeline(parser=parser, cleaner=cleaner, extractor=extractor)

# Matching Engine
recommender = Recommender(
    job_store=job_store,
    faiss_index=faiss_index,
    scoring_loader=scoring_loader
)

# Intelligence Engines
career_path_engine = CareerPathEngine(
    job_store=job_store,
    taxonomy_loader=taxonomy_loader,
    config_path="config/career_paths/"
)
certification_analyzer = CertificationAnalyzer(taxonomy_loader=taxonomy_loader)
workforce_insights = WorkforceInsightsEngine(
    job_store=job_store,
    resume_store=resume_store
)
```

## Components and Interfaces

### 1. DomainDetector

**Responsibility**: Analyze text (resume or job description) and assign a professional domain with confidence score.

**Interface**:

```python
class DomainDetector:
    """Detects professional domain from text using keyword analysis and taxonomy matching."""
    
    def __init__(
        self,
        taxonomy_loader: TaxonomyLoader,
        min_confidence: float = 0.5
    ):
        """Initialize domain detector.
        
        Args:
            taxonomy_loader: Provides domain-specific taxonomies
            min_confidence: Minimum confidence threshold (default: 0.5)
        """
        pass
    
    def detect(self, text: str, text_type: str = "resume") -> DomainDetectionResult:
        """Detect domain from text.
        
        Args:
            text: Resume or job description text
            text_type: "resume" or "job_description" for optimized detection
            
        Returns:
            DomainDetectionResult with domain, confidence, and candidates
        """
        pass
    
    def detect_batch(self, texts: List[str]) -> List[DomainDetectionResult]:
        """Batch domain detection for performance."""
        pass
```

**Algorithm**:

1. Tokenize and clean input text
2. For each domain taxonomy:
   - Count keyword matches (from taxonomy `keywords` section)
   - Count skill matches (from taxonomy `skills` section)
   - Count tool matches (from taxonomy `tools` section)
   - Calculate weighted score: `0.5 * keyword_ratio + 0.3 * skill_ratio + 0.2 * tool_ratio`
3. Rank domains by score
4. If top score >= min_confidence, assign that domain
5. Otherwise, assign "General" domain
6. Return top 3 candidates for debugging

**Dependencies**: TaxonomyLoader

**Configuration**:
```yaml
domain_detection:
  min_confidence: 0.5
  default_domain: "General"
  log_candidates: true  # Log top 3 candidates for debugging
```

### 2. TaxonomyLoader

**Responsibility**: Load and cache domain-specific taxonomies from filesystem.

**Interface**:

```python
class TaxonomyLoader:
    """Loads domain taxonomies from YAML/JSON files."""
    
    def __init__(self, base_path: str = "data/taxonomies/", user_path: Optional[str] = None):
        """Initialize taxonomy loader.
        
        Args:
            base_path: System-level taxonomy directory
            user_path: Optional user-level taxonomy directory (~/.resume_screening/taxonomies/)
        """
        pass
    
    def load(self, domain: str) -> DomainTaxonomy:
        """Load taxonomy for specific domain.
        
        Args:
            domain: Domain name (e.g., "computer_science")
            
        Returns:
            DomainTaxonomy instance
            
        Raises:
            TaxonomyNotFoundError: If taxonomy file doesn't exist
        """
        pass
    
    def list_available_domains(self) -> List[str]:
        """Return list of all available domain names."""
        pass
    
    def reload(self, domain: str) -> None:
        """Force reload taxonomy from disk (clears cache)."""
        pass
```

**Implementation Notes**:
- Uses in-memory LRU cache (max 100 taxonomies)
- Supports both YAML and JSON formats (auto-detect from extension)
- Searches system path first, then user path (allows overrides)
- Validates taxonomy structure on load using Pydantic schema
- Returns default "General" taxonomy if domain-specific file not found

### 3. ScoringConfigLoader

**Responsibility**: Load domain-specific scoring weight configurations.

**Interface**:

```python
class ScoringConfigLoader:
    """Loads domain-specific scoring configurations."""
    
    def __init__(self, base_path: str = "config/scoring/"):
        """Initialize scoring config loader.
        
        Args:
            base_path: Directory containing scoring YAML files
        """
        pass
    
    def load(self, domain: str) -> ScoringConfiguration:
        """Load scoring config for domain.
        
        Args:
            domain: Domain name
            
        Returns:
            ScoringConfiguration with validated weights
            
        Raises:
            ConfigurationError: If weights don't sum to 1.0
        """
        pass
    
    def get_default(self) -> ScoringConfiguration:
        """Return default scoring configuration."""
        pass
```

**Validation**: Ensures all weights sum to 1.0 ± 0.01 (floating point tolerance).



### 4. Enhanced FeatureExtractor

**Changes**: Inject DomainDetector and TaxonomyLoader to extract domain-specific features.

**Updated Interface**:

```python
class FeatureExtractor:
    """Extracts structured features from cleaned resume text."""
    
    def __init__(
        self,
        nlp_engine: Any,
        taxonomy_loader: TaxonomyLoader,
        domain_detector: DomainDetector
    ):
        """Initialize feature extractor with domain intelligence."""
        pass
    
    def extract(
        self,
        cleaned_text: str,
        resume_id: str,
        raw_experience_text: Optional[str] = None
    ) -> FeatureSet:
        """Extract features including domain-specific attributes.
        
        Process:
        1. Detect domain using domain_detector
        2. Load domain taxonomy
        3. Extract skills, certifications, tools using taxonomy
        4. Extract years_experience, education, projects, publications, achievements
        5. Generate embedding vector
        6. Return enhanced FeatureSet
        """
        pass
```

**Extraction Logic**:
- **Certifications**: Regex patterns + taxonomy certification list matching
- **Licenses**: Regex patterns for professional licenses (e.g., "PE", "CPA", "RN", "Bar Admission")
- **Publications**: Section headers ("Publications", "Research", "Papers") + DOI patterns
- **Achievements**: Section headers ("Awards", "Achievements", "Honors")
- **Tools**: Taxonomy tool list matching with case-insensitive fuzzy matching
- **Projects**: Section headers ("Projects", "Portfolio")

### 5. Enhanced Recommender (Domain-Aware Scoring)

**Changes**: Use ScoringConfigLoader to apply domain-specific weights.

**Updated compute_match_score**:

```python
def compute_match_score(
    resume_embedding: List[float],
    job_embedding: List[float],
    resume_skills: List[str],
    job_required_skills: List[str],
    resume_years: Optional[int],
    job_min_years: int,
    resume_certifications: List[str],
    job_required_certifications: List[str],
    resume_tools: List[str],
    job_required_tools: List[str],
    resume_education: List[str],
    job_required_education: List[str],
    resume_publications: List[str],
    scoring_config: ScoringConfiguration
) -> float:
    """Compute match score using domain-specific weights.
    
    Components:
    - semantic_similarity: cosine(resume_embedding, job_embedding)
    - skill_match: jaccard(resume_skills, job_required_skills)
    - certification_match: jaccard(resume_certs, job_required_certs)
    - experience_alignment: min(resume_years / job_min_years, 1.0)
    - education_match: 1.0 if any resume_education in job_required_education else 0.0
    - tool_match: jaccard(resume_tools, job_required_tools)
    - publication_count: min(len(resume_publications) / 5, 1.0)
    
    Score = Σ(component_i * weight_i) where weights come from scoring_config
    """
    pass
```

### 6. CareerPathEngine

**Responsibility**: Suggest logical next roles based on candidate's current skills and experience.

**Interface**:

```python
class CareerPathEngine:
    """Generates career path recommendations."""
    
    def __init__(
        self,
        job_store: JobRoleStore,
        taxonomy_loader: TaxonomyLoader,
        config_path: str = "config/career_paths/"
    ):
        """Initialize career path engine."""
        pass
    
    def recommend_next_roles(
        self,
        feature_set: FeatureSet,
        target_domain: Optional[str] = None,
        top_n: int = 10
    ) -> List[CareerPathRecommendation]:
        """Recommend next career steps.
        
        Algorithm:
        1. Identify current role level based on years_experience and skills
        2. Load career progression rules for domain
        3. Find roles that are 1-2 levels above current
        4. Calculate skill gap and readiness score
        5. Return sorted list by readiness score
        """
        pass
```

**Career Progression Configuration** (`config/career_paths/computer_science.yaml`):

```yaml
domain: computer_science
progression_levels:
  - level: 1
    title_patterns: ["Junior", "Associate", "Entry"]
    min_years: 0
    max_years: 2
    
  - level: 2
    title_patterns: ["Mid-level", "Developer", "Engineer"]
    min_years: 2
    max_years: 5
    
  - level: 3
    title_patterns: ["Senior", "Lead"]
    min_years: 5
    max_years: 10
    
  - level: 4
    title_patterns: ["Staff", "Principal", "Architect"]
    min_years: 8
    max_years: 15
    
  - level: 5
    title_patterns: ["Director", "VP", "Chief"]
    min_years: 12
    
transitions:
  - from_level: 1
    to_level: 2
    typical_duration_months: 24
    required_skill_growth: 5
    
  - from_level: 2
    to_level: 3
    typical_duration_months: 36
    required_skill_growth: 8
```

### 7. CertificationAnalyzer

**Interface**:

```python
class CertificationAnalyzer:
    """Analyzes certification gaps for career advancement."""
    
    def __init__(self, taxonomy_loader: TaxonomyLoader):
        """Initialize certification analyzer."""
        pass
    
    def analyze(
        self,
        resume: FeatureSet,
        job: JobRole
    ) -> CertificationAnalysis:
        """Analyze certification alignment.
        
        Returns:
            CertificationAnalysis with:
            - obtained_certifications: List[str]
            - missing_required_certifications: List[str]
            - recommended_certifications: List[str] (from taxonomy, useful for domain)
        """
        pass
```

### 8. WorkforceInsightsEngine

**Interface**:

```python
class WorkforceInsightsEngine:
    """Generates workforce analytics and hiring insights."""
    
    def __init__(
        self,
        job_store: JobRoleStore,
        resume_store: ResumeStore
    ):
        """Initialize insights engine."""
        pass
    
    def compute_skill_gaps(self, domain: Optional[str] = None) -> List[SkillGap]:
        """Compute skills with highest demand-to-supply ratio."""
        pass
    
    def identify_emerging_skills(
        self,
        lookback_days: int = 90,
        domain: Optional[str] = None
    ) -> List[EmergingSkill]:
        """Identify skills appearing in recent jobs but rare in candidate pool."""
        pass
    
    def compute_talent_availability(self) -> Dict[str, TalentMetrics]:
        """Compute candidate count and average match score per domain."""
        pass
```

## Data Models

### Enhanced FeatureSet

```python
class FeatureSet(BaseModel):
    """Enhanced candidate feature representation with domain-specific attributes."""
    
    resume_id: str
    embedding: List[float] = Field(default_factory=list)
    entities: Dict[str, List[str]] = Field(default_factory=dict)
    skills: List[str] = Field(default_factory=list)
    years_experience: Optional[int] = None
    
    # NEW FIELDS
    domain: Optional[str] = None  # Detected professional domain
    certifications: List[str] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)  # Domain-specific tools (e.g., AutoCAD, SAP, Tableau)
    licenses: List[str] = Field(default_factory=list)  # Professional licenses (e.g., PE, CPA, RN)
    publications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
```

### Enhanced JobRole

```python
class JobRole(BaseModel):
    """Enhanced job role with domain-specific requirements."""
    
    job_id: str
    title: str
    description: str
    required_skills: List[str] = Field(default_factory=list)
    min_years_experience: int
    embedding: Optional[List[float]] = None
    created_at: str
    updated_at: str
    
    # NEW FIELDS
    domain: Optional[str] = None
    required_certifications: List[str] = Field(default_factory=list)
    required_education: List[str] = Field(default_factory=list)
    required_tools: List[str] = Field(default_factory=list)
```

### DomainTaxonomy

```python
class DomainTaxonomy(BaseModel):
    """Domain-specific knowledge representation."""
    
    domain: str
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)  # For domain detection
    education_requirements: List[str] = Field(default_factory=list)
    
    # JSON Schema version for validation
    schema_version: str = "1.0"
```

**Example Taxonomy** (`data/taxonomies/mechanical_engineering.yaml`):

```yaml
domain: mechanical_engineering
schema_version: "1.0"

skills:
  - CAD Design
  - FEA Analysis
  - HVAC Systems
  - Thermodynamics
  - Fluid Mechanics
  - Manufacturing Processes
  - GD&T
  - Design for Manufacturing
  - Product Development
  - Materials Science
  
certifications:
  - Professional Engineer (PE)
  - Certified Manufacturing Engineer (CMfgE)
  - Six Sigma Green Belt
  - Six Sigma Black Belt
  - SOLIDWORKS Certification
  
tools:
  - SolidWorks
  - AutoCAD
  - CATIA
  - ANSYS
  - MATLAB
  - Pro/ENGINEER
  - Inventor
  - Creo
  
keywords:
  - mechanical
  - engineering
  - design
  - manufacturing
  - machining
  - fabrication
  - prototyping
  - assembly
  - CAD
  - FEA
  
education_requirements:
  - Bachelor's in Mechanical Engineering
  - Master's in Mechanical Engineering
  - PhD in Mechanical Engineering
```

### ScoringConfiguration

```python
class ScoringConfiguration(BaseModel):
    """Domain-specific scoring weights."""
    
    domain: str
    semantic_similarity_weight: float = 0.4
    skill_match_weight: float = 0.25
    certification_match_weight: float = 0.1
    experience_alignment_weight: float = 0.1
    education_match_weight: float = 0.05
    tool_match_weight: float = 0.05
    publication_count_weight: float = 0.05
    
    @validator('*')
    def check_weights_sum_to_one(cls, v, values):
        """Validate that all weights sum to 1.0."""
        # Validation logic
        pass
```

**Example Scoring Config** (`config/scoring/finance.yaml`):

```yaml
domain: finance
semantic_similarity_weight: 0.35
skill_match_weight: 0.20
certification_match_weight: 0.20  # Certifications critical in finance (CFA, CPA, Series 7)
experience_alignment_weight: 0.15
education_match_weight: 0.10  # MBA often required
tool_match_weight: 0.0
publication_count_weight: 0.0
```

### DomainDetectionResult

```python
class DomainDetectionResult(BaseModel):
    """Result of domain detection."""
    
    domain: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    candidates: List[Dict[str, float]] = Field(default_factory=list)  # Top 3 alternatives
```

### CareerPathRecommendation

```python
class CareerPathRecommendation(BaseModel):
    """Career progression suggestion."""
    
    role_title: str
    domain: str
    match_score: float
    required_additional_skills: List[str]
    estimated_readiness_months: int
    current_level: int
    target_level: int
```

### CertificationAnalysis

```python
class CertificationAnalysis(BaseModel):
    """Certification gap analysis."""
    
    obtained_certifications: List[str]
    missing_required_certifications: List[str]
    recommended_certifications: List[str]
    certification_links: Dict[str, str] = Field(default_factory=dict)  # cert name -> provider URL
```

### SkillGap

```python
class SkillGap(BaseModel):
    """Skill supply-demand analytics."""
    
    skill: str
    demand_count: int  # Number of job roles requiring this skill
    supply_count: int  # Number of candidates possessing this skill
    gap_ratio: float  # demand / supply
```

### EmergingSkill

```python
class EmergingSkill(BaseModel):
    """Newly demanded skill."""
    
    skill: str
    recent_job_count: int
    candidate_count: int
    first_seen_days_ago: int
```

### TalentMetrics

```python
class TalentMetrics(BaseModel):
    """Domain-level talent availability."""
    
    domain: str
    candidate_count: int
    job_count: int
    average_match_score: float
    top_skills: List[str]
```

## Database Schema Updates

### Migration Strategy

**Phase 1: Schema Extension (Backward Compatible)**

Add new columns to existing tables with `NULL` defaults:

```sql
-- Extend resumes table (currently stored as filesystem JSON)
-- No SQL migration needed, handled in FeatureSet Pydantic model with default_factory

-- Extend jobs table
ALTER TABLE jobs ADD COLUMN domain TEXT DEFAULT NULL;
ALTER TABLE jobs ADD COLUMN required_certifications TEXT DEFAULT '[]';
ALTER TABLE jobs ADD COLUMN required_education TEXT DEFAULT '[]';
ALTER TABLE jobs ADD COLUMN required_tools TEXT DEFAULT '[]';

CREATE INDEX idx_jobs_domain ON jobs(domain);
```

**Phase 2: Data Backfill**

Run migration script on startup (first run only):

```python
def migrate_existing_data():
    """Backfill domain for existing resumes and jobs."""
    
    # Migrate resumes
    resume_store = FilesystemResumeStore("data/resumes/")
    domain_detector = DomainDetector(...)
    
    for feature_set in resume_store.list_all():
        if feature_set.domain is None:
            # Reconstruct text from entities/skills for domain detection
            text = " ".join(feature_set.skills)
            result = domain_detector.detect(text, text_type="resume")
            feature_set.domain = result.domain
            resume_store.save(feature_set)
    
    # Migrate jobs
    job_store = SQLiteJobRoleStore("data/jobs.db")
    for job in job_store.list_all():
        if job.domain is None:
            result = domain_detector.detect(job.description, text_type="job_description")
            job.domain = result.domain
            job_store.update(job)
```

**Phase 3: Index Optimization**

```sql
CREATE INDEX idx_resumes_domain ON resumes(domain);  -- If moved to SQL in future
ANALYZE;  -- Update query planner statistics
```

### Filesystem Structure

```
data/
├── taxonomies/
│   ├── computer_science.yaml
│   ├── data_science.yaml
│   ├── mechanical_engineering.yaml
│   ├── civil_engineering.yaml
│   ├── finance.yaml
│   ├── healthcare.yaml
│   ├── marketing.yaml
│   ├── legal.yaml
│   └── general.yaml  # Default fallback
├── resumes/
│   └── {resume_id}.json  # Enhanced FeatureSet
├── jobs.db  # SQLite with enhanced schema
└── skills_taxonomy.json  # Legacy, kept for backward compat

config/
├── scoring/
│   ├── computer_science.yaml
│   ├── mechanical_engineering.yaml
│   ├── finance.yaml
│   └── default.yaml
└── career_paths/
    ├── computer_science.yaml
    ├── engineering.yaml
    └── finance.yaml
```

## API Endpoint Designs

### 1. POST /domains/detect

**Request**:

```json
{
  "text": "Experienced software engineer with Python, AWS, and Docker experience...",
  "type": "resume"
}
```

**Response** (200 OK):

```json
{
  "domain": "computer_science",
  "confidence": 0.87,
  "candidates": [
    {"domain": "computer_science", "confidence": 0.87},
    {"domain": "data_science", "confidence": 0.62},
    {"domain": "artificial_intelligence", "confidence": 0.54}
  ]
}
```

**Error** (400 Bad Request):

```json
{
  "error": "Invalid request",
  "message": "Field 'text' is required and cannot be empty"
}
```

### 2. GET /domains

**Response** (200 OK):

```json
{
  "domains": [
    {
      "domain_name": "computer_science",
      "taxonomy_file_path": "data/taxonomies/computer_science.yaml",
      "candidate_count": 342,
      "job_count": 89
    },
    {
      "domain_name": "mechanical_engineering",
      "taxonomy_file_path": "data/taxonomies/mechanical_engineering.yaml",
      "candidate_count": 127,
      "job_count": 34
    }
  ]
}
```

### 3. GET /domains/{name}

**Response** (200 OK):

```json
{
  "domain": "mechanical_engineering",
  "skills": ["CAD Design", "FEA Analysis", ...],
  "certifications": ["Professional Engineer (PE)", ...],
  "tools": ["SolidWorks", "AutoCAD", ...],
  "keywords": ["mechanical", "engineering", ...],
  "education_requirements": ["Bachelor's in Mechanical Engineering", ...]
}
```

**Error** (404 Not Found):

```json
{
  "error": "Domain not found",
  "message": "No taxonomy found for domain 'underwater_basket_weaving'"
}
```

### 4. POST /career-path

**Request**:

```json
{
  "resume_id": "abc-123",
  "target_domain": "computer_science"
}
```

**Response** (200 OK):

```json
{
  "resume_id": "abc-123",
  "current_level": 2,
  "recommendations": [
    {
      "role_title": "Senior Software Engineer",
      "domain": "computer_science",
      "match_score": 0.78,
      "required_additional_skills": ["System Design", "Leadership", "Mentoring"],
      "estimated_readiness_months": 18,
      "current_level": 2,
      "target_level": 3
    }
  ]
}
```

### 5. POST /certification-analysis

**Request**:

```json
{
  "resume_id": "abc-123",
  "job_id": "job-456"
}
```

**Response** (200 OK):

```json
{
  "obtained_certifications": ["AWS Certified Solutions Architect"],
  "missing_required_certifications": ["Kubernetes Certified Administrator"],
  "recommended_certifications": ["Docker Certified Associate", "Terraform Associate"],
  "certification_links": {
    "Kubernetes Certified Administrator": "https://www.cncf.io/certification/cka/",
    "Docker Certified Associate": "https://training.mirantis.com/certification/dca/"
  }
}
```

### 6. POST /workforce-insights

**Request**:

```json
{
  "domain": "computer_science"
}
```

**Response** (200 OK):

```json
{
  "domain": "computer_science",
  "skill_gaps": [
    {
      "skill": "Kubernetes",
      "demand_count": 45,
      "supply_count": 12,
      "gap_ratio": 3.75
    }
  ],
  "emerging_skills": [
    {
      "skill": "Rust Programming",
      "recent_job_count": 8,
      "candidate_count": 2,
      "first_seen_days_ago": 45
    }
  ],
  "talent_availability": {
    "candidate_count": 342,
    "job_count": 89,
    "average_match_score": 0.67,
    "top_skills": ["Python", "AWS", "Docker", "Kubernetes", "React"]
  }
}
```

### 7. Enhanced POST /recommend

**Updated Request**:

```json
{
  "resume_id": "abc-123",
  "top_n": 10
}
```

**Enhanced Response** (200 OK):

```json
{
  "resume_id": "abc-123",
  "domain": "computer_science",
  "recommendations": [
    {
      "job_role_id": "job-456",
      "title": "Senior Backend Engineer",
      "match_score": 0.89,
      "matched_skills": ["Python", "AWS", "Docker"],
      "matched_certifications": ["AWS Solutions Architect"],
      "matched_tools": ["PostgreSQL", "Redis"],
      "missing_skills": ["Kubernetes", "GraphQL"],
      "rationale": "Strong match on skills: Python, AWS, Docker. Experience (5 yrs) meets minimum requirement (3 yrs). Certifications align with AWS Solutions Architect."
    }
  ],
  "processing_time_seconds": 0.24
}
```



## UI Page Designs

### 1. Domain Dashboard (`pages/domain_dashboard.py`)

**Purpose**: Visualize talent pool and job distribution across domains.

**Layout**:

```
┌────────────────────────────────────────────────────────────────┐
│ Multi-Domain AI Recruitment Platform - Domain Dashboard       │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  📊 Candidate Distribution by Domain                          │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Computer Science        ████████████████  342       │    │
│  │  Mechanical Engineering  █████████  127              │    │
│  │  Finance                 ██████  89                  │    │
│  │  Marketing               ████  54                    │    │
│  │  Healthcare              ███  41                     │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                 │
│  📋 Job Roles Distribution by Domain                          │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Computer Science        ████████████  89            │    │
│  │  Mechanical Engineering  █████  34                   │    │
│  │  Finance                 ███  23                     │    │
│  │  Marketing               ██  12                      │    │
│  │  Healthcare              █  8                        │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                 │
│  📈 Summary Table                                              │
│  ┌───────────────────┬────────────┬───────────┬─────────┐    │
│  │ Domain            │ Candidates │ Job Roles │ Ratio   │    │
│  ├───────────────────┼────────────┼───────────┼─────────┤    │
│  │ Computer Science  │    342     │    89     │  3.84   │    │
│  │ Mech Engineering  │    127     │    34     │  3.74   │    │
│  │ Finance           │     89     │    23     │  3.87   │    │
│  └───────────────────┴────────────┴───────────┴─────────┘    │
└────────────────────────────────────────────────────────────────┘
```

**Implementation**:

```python
import streamlit as st
import plotly.express as px
from src.storage.job_store import SQLiteJobRoleStore
from src.storage.resume_store import FilesystemResumeStore

def render_domain_dashboard():
    st.title("🌍 Domain Dashboard")
    
    # Load data
    job_store = SQLiteJobRoleStore("data/jobs.db")
    resume_store = FilesystemResumeStore("data/resumes/")
    
    # Aggregate by domain
    jobs = job_store.list_all()
    resumes = resume_store.list_all()
    
    domain_job_counts = {}
    domain_candidate_counts = {}
    
    for job in jobs:
        domain = job.domain or "General"
        domain_job_counts[domain] = domain_job_counts.get(domain, 0) + 1
    
    for resume in resumes:
        domain = resume.domain or "General"
        domain_candidate_counts[domain] = domain_candidate_counts.get(domain, 0) + 1
    
    # Visualization
    st.subheader("📊 Candidate Distribution by Domain")
    fig1 = px.bar(
        x=list(domain_candidate_counts.values()),
        y=list(domain_candidate_counts.keys()),
        orientation='h',
        labels={'x': 'Count', 'y': 'Domain'}
    )
    st.plotly_chart(fig1, use_container_width=True)
    
    st.subheader("📋 Job Roles Distribution by Domain")
    fig2 = px.bar(
        x=list(domain_job_counts.values()),
        y=list(domain_job_counts.keys()),
        orientation='h',
        labels={'x': 'Count', 'y': 'Domain'}
    )
    st.plotly_chart(fig2, use_container_width=True)
    
    # Summary table
    st.subheader("📈 Summary Table")
    # Build DataFrame and display
```

### 2. Career Path Recommender (`pages/career_path.py`)

**Purpose**: Suggest next career steps for candidates.

**Layout**:

```
┌────────────────────────────────────────────────────────────────┐
│ Career Path Recommender                                         │
├────────────────────────────────────────────────────────────────┤
│  Select Candidate:  [Dropdown: Resume ID or Name]   [Analyze] │
├────────────────────────────────────────────────────────────────┤
│  Current Profile:                                               │
│    Domain: Computer Science                                     │
│    Experience: 5 years                                          │
│    Current Level: Mid-Level (Level 2)                          │
│    Skills: Python, AWS, Docker, React, PostgreSQL              │
│                                                                 │
│  🎯 Recommended Next Roles:                                    │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 1. Senior Software Engineer (Level 3)                    │ │
│  │    Match Score: 0.78                                      │ │
│  │    Estimated Readiness: 18 months                        │ │
│  │    Required Additional Skills:                            │ │
│  │      • System Design & Architecture                       │ │
│  │      • Leadership & Mentoring                             │ │
│  │      • Kubernetes                                         │ │
│  │    [View Similar Roles]                                   │ │
│  ├──────────────────────────────────────────────────────────┤ │
│  │ 2. Technical Lead (Level 3)                              │ │
│  │    Match Score: 0.72                                      │ │
│  │    Estimated Readiness: 24 months                        │ │
│  │    Required Additional Skills:                            │ │
│  │      • Agile/Scrum Leadership                            │ │
│  │      • Stakeholder Management                            │ │
│  │      • CI/CD Pipeline Design                             │ │
│  │    [View Similar Roles]                                   │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
```

### 3. Certification Analysis (`pages/certification_analysis.py`)

**Purpose**: Identify certification gaps and recommendations.

**Layout**:

```
┌────────────────────────────────────────────────────────────────┐
│ Certification Gap Analysis                                      │
├────────────────────────────────────────────────────────────────┤
│  Select Candidate: [Resume Dropdown]  Target Role: [Job Drop] │
│  [Analyze]                                                      │
├────────────────────────────────────────────────────────────────┤
│  ✅ Obtained Certifications                                    │
│    • AWS Certified Solutions Architect - Associate             │
│    • Docker Certified Associate                                │
│                                                                 │
│  ❌ Missing Required Certifications                            │
│    • Kubernetes Certified Administrator (CKA)                  │
│      [🔗 Learn More] [📅 Add to Development Plan]             │
│    • Terraform Associate                                       │
│      [🔗 Learn More] [📅 Add to Development Plan]             │
│                                                                 │
│  💡 Recommended Certifications (for domain)                    │
│    • AWS Certified DevOps Engineer - Professional             │
│      Rationale: Aligns with current AWS skills and senior roles│
│      [🔗 Learn More]                                           │
│    • Certified Kubernetes Application Developer (CKAD)         │
│      Rationale: Complements CKA for full Kubernetes expertise │
│      [🔗 Learn More]                                           │
└────────────────────────────────────────────────────────────────┘
```

### 4. Workforce Insights (`pages/workforce_insights.py`)

**Purpose**: Provide hiring analytics and skill demand insights.

**Layout**:

```
┌────────────────────────────────────────────────────────────────┐
│ Workforce Insights & Analytics                                  │
├────────────────────────────────────────────────────────────────┤
│  Filter by Domain: [All Domains ▼]   Timeframe: [Last 90 days]│
├────────────────────────────────────────────────────────────────┤
│  📉 Top Skill Gaps (High Demand, Low Supply)                   │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ Skill          │ Demand │ Supply │ Gap Ratio            │ │
│  ├────────────────┼────────┼────────┼──────────────────────┤ │
│  │ Kubernetes     │   45   │   12   │ 3.75 ████████████   │ │
│  │ Rust           │   18   │    5   │ 3.60 ███████████    │ │
│  │ GraphQL        │   32   │   14   │ 2.29 ████████       │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                 │
│  🚀 Emerging Skills (Recently Added to Job Reqs)               │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ • WebAssembly (8 jobs added in last 45 days, 2 candidates)│ │
│  │ • Rust Programming (12 jobs, 5 candidates)                │ │
│  │ • Edge Computing (6 jobs, 1 candidate)                    │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                 │
│  📊 Talent Availability by Domain                              │
│  ┌────────────────┬────────────┬──────────┬─────────────────┐│
│  │ Domain         │ Candidates │ Jobs     │ Avg Match Score ││
│  ├────────────────┼────────────┼──────────┼─────────────────┤│
│  │ Comp Science   │    342     │    89    │      0.67       ││
│  │ Mech Eng       │    127     │    34    │      0.71       ││
│  │ Finance        │     89     │    23    │      0.64       ││
│  └────────────────┴────────────┴──────────┴─────────────────┘│
│                                                                 │
│  [📥 Export Report as PDF]  [📊 Export Data as CSV]           │
└────────────────────────────────────────────────────────────────┘
```

## Domain Detection Algorithm Design

### Algorithm Overview

The domain detection uses a **hybrid keyword-taxonomy matching approach** with confidence scoring:

### Pseudocode

```
function detect_domain(text: str, text_type: str) -> DomainDetectionResult:
    # Step 1: Text preprocessing
    tokens = tokenize_and_clean(text)
    bigrams = extract_bigrams(tokens)
    trigrams = extract_trigrams(tokens)
    
    # Step 2: Load all available taxonomies
    taxonomies = taxonomy_loader.list_available_domains()
    
    domain_scores = {}
    
    # Step 3: Score each domain
    for domain in taxonomies:
        taxonomy = taxonomy_loader.load(domain)
        
        # Keyword matching (unigrams, bigrams, trigrams)
        keyword_matches = count_matches(tokens + bigrams + trigrams, taxonomy.keywords)
        keyword_score = min(keyword_matches / 10, 1.0)  # Normalize to [0, 1]
        
        # Skill matching
        skill_matches = count_matches(tokens + bigrams + trigrams, taxonomy.skills)
        skill_score = min(skill_matches / 15, 1.0)
        
        # Tool matching
        tool_matches = count_matches(tokens + bigrams + trigrams, taxonomy.tools)
        tool_score = min(tool_matches / 10, 1.0)
        
        # Education keyword matching (if text_type == "resume")
        if text_type == "resume":
            edu_matches = count_matches(tokens + bigrams, taxonomy.education_requirements)
            edu_score = min(edu_matches / 3, 1.0)
        else:
            edu_score = 0.0
        
        # Weighted composite score
        if text_type == "resume":
            composite_score = (
                0.4 * keyword_score +
                0.3 * skill_score +
                0.2 * tool_score +
                0.1 * edu_score
            )
        else:  # job_description
            composite_score = (
                0.5 * keyword_score +
                0.35 * skill_score +
                0.15 * tool_score
            )
        
        domain_scores[domain] = composite_score
    
    # Step 4: Rank and select
    sorted_domains = sort_by_score_desc(domain_scores)
    top_domain, top_score = sorted_domains[0]
    
    # Step 5: Apply confidence threshold
    if top_score >= MIN_CONFIDENCE_THRESHOLD:
        selected_domain = top_domain
    else:
        selected_domain = "General"
    
    # Step 6: Return result with top 3 candidates for debugging
    return DomainDetectionResult(
        domain=selected_domain,
        confidence=top_score,
        candidates=sorted_domains[:3]
    )
```

### Tokenization and Matching Logic

```python
def tokenize_and_clean(text: str) -> List[str]:
    """Tokenize text and clean for matching."""
    # Lowercase, remove punctuation, split
    tokens = re.findall(r'\b[a-z0-9+#]+\b', text.lower())
    return tokens

def extract_bigrams(tokens: List[str]) -> List[str]:
    """Extract bigrams (e.g., 'machine learning', 'software engineer')."""
    return [f"{tokens[i]} {tokens[i+1]}" for i in range(len(tokens) - 1)]

def extract_trigrams(tokens: List[str]) -> List[str]:
    """Extract trigrams (e.g., 'bachelor of science')."""
    return [f"{tokens[i]} {tokens[i+1]} {tokens[i+2]}" for i in range(len(tokens) - 2)]

def count_matches(tokens: List[str], taxonomy_terms: List[str]) -> int:
    """Count how many taxonomy terms appear in tokens."""
    taxonomy_set = {term.lower() for term in taxonomy_terms}
    matches = sum(1 for token in tokens if token in taxonomy_set)
    return matches
```

### Configuration

```yaml
domain_detection:
  min_confidence: 0.5
  default_domain: "General"
  log_candidates: true
  normalization_factors:
    keyword_max: 10
    skill_max: 15
    tool_max: 10
    education_max: 3
```

## Sequence Diagrams

### 1. Domain Detection Flow

```mermaid
sequenceDiagram
    participant U as User/API
    participant P as Pipeline
    participant FE as FeatureExtractor
    participant DD as DomainDetector
    participant TL as TaxonomyLoader
    participant FS as FilesystemStore
    
    U->>P: Upload Resume
    P->>FE: extract(cleaned_text, resume_id)
    FE->>DD: detect(text, type="resume")
    DD->>TL: list_available_domains()
    TL-->>DD: ["computer_science", "finance", ...]
    
    loop For each domain
        DD->>TL: load(domain)
        TL-->>DD: DomainTaxonomy
        DD->>DD: compute_score(text, taxonomy)
    end
    
    DD->>DD: rank_domains_by_score()
    DD->>DD: apply_confidence_threshold()
    DD-->>FE: DomainDetectionResult(domain, confidence)
    
    FE->>TL: load(detected_domain)
    TL-->>FE: DomainTaxonomy
    FE->>FE: extract_skills(text, taxonomy)
    FE->>FE: extract_certifications(text, taxonomy)
    FE->>FE: extract_tools(text, taxonomy)
    FE-->>P: FeatureSet (with domain)
    P->>FS: save(feature_set)
    P-->>U: PipelineResult(resume_id, feature_set)
```

### 2. Multi-Domain Matching Flow

```mermaid
sequenceDiagram
    participant U as User/API
    participant R as Recommender
    participant SC as ScoringConfigLoader
    participant JS as JobStore
    participant FI as FAISSIndex
    participant Scoring as ScoringEngine
    
    U->>R: recommend(feature_set, top_n=10)
    R->>JS: list_all()
    JS-->>R: List[JobRole]
    
    alt Job count > 1000
        R->>FI: search(embedding, top_k=500)
        FI-->>R: List[job_ids]
        R->>JS: get_batch(job_ids)
        JS-->>R: List[JobRole] (filtered)
    end
    
    loop For each job
        R->>SC: load(job.domain)
        SC-->>R: ScoringConfiguration
        
        R->>Scoring: compute_match_score(
            resume, job, scoring_config)
        Scoring->>Scoring: cosine_similarity(embeddings)
        Scoring->>Scoring: jaccard_similarity(skills)
        Scoring->>Scoring: jaccard_similarity(certifications)
        Scoring->>Scoring: jaccard_similarity(tools)
        Scoring->>Scoring: experience_alignment(years)
        Scoring->>Scoring: education_match(degrees)
        Scoring->>Scoring: apply_weights(components, config)
        Scoring-->>R: match_score
        
        R->>R: generate_rationale(matched_skills, matched_certs)
    end
    
    R->>R: sort_by_score_descending()
    R-->>U: List[Recommendation][:top_n]
```

### 3. Career Path Recommendation Flow

```mermaid
sequenceDiagram
    participant U as User/API
    participant CPE as CareerPathEngine
    participant CF as CareerConfigLoader
    participant JS as JobStore
    participant TL as TaxonomyLoader
    
    U->>CPE: recommend_next_roles(feature_set, target_domain)
    CPE->>CF: load(target_domain)
    CF-->>CPE: CareerProgressionConfig
    
    CPE->>CPE: identify_current_level(
        years_exp, skills, progression_levels)
    
    CPE->>JS: list_all(domain=target_domain)
    JS-->>CPE: List[JobRole]
    
    loop For each job
        CPE->>CPE: identify_job_level(job.title, levels)
        
        alt job_level in [current_level+1, current_level+2]
            CPE->>TL: load(job.domain)
            TL-->>CPE: DomainTaxonomy
            
            CPE->>CPE: compute_skill_gap(
                current_skills, job.required_skills)
            CPE->>CPE: estimate_readiness(
                skill_gap, transitions, current_level)
            CPE->>CPE: compute_match_score(feature_set, job)
            
            CPE->>CPE: create_recommendation(
                job, match_score, skill_gap, readiness)
        end
    end
    
    CPE->>CPE: sort_by_readiness_and_match_score()
    CPE-->>U: List[CareerPathRecommendation][:top_n]
```



## Configuration File Structures

### Taxonomy Configuration Schema

**JSON Schema for Validation** (`schemas/domain_taxonomy.schema.json`):

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DomainTaxonomy",
  "type": "object",
  "required": ["domain", "schema_version", "skills", "keywords"],
  "properties": {
    "domain": {
      "type": "string",
      "pattern": "^[a-z_]+$",
      "description": "Domain identifier in snake_case"
    },
    "schema_version": {
      "type": "string",
      "pattern": "^[0-9]+\\.[0-9]+$",
      "description": "Schema version (e.g., '1.0')"
    },
    "skills": {
      "type": "array",
      "items": {"type": "string"},
      "minItems": 5,
      "description": "Domain-specific skills"
    },
    "certifications": {
      "type": "array",
      "items": {"type": "string"},
      "default": []
    },
    "tools": {
      "type": "array",
      "items": {"type": "string"},
      "default": []
    },
    "keywords": {
      "type": "array",
      "items": {"type": "string"},
      "minItems": 3,
      "description": "Keywords for domain detection"
    },
    "education_requirements": {
      "type": "array",
      "items": {"type": "string"},
      "default": []
    }
  }
}
```

**Example Taxonomy: Finance** (`data/taxonomies/finance.yaml`):

```yaml
domain: finance
schema_version: "1.0"

skills:
  - Financial Modeling
  - Risk Management
  - Portfolio Management
  - Derivatives Trading
  - Quantitative Analysis
  - Credit Analysis
  - Valuation
  - M&A Advisory
  - Investment Banking
  - Asset Management
  - Financial Reporting
  - GAAP
  - IFRS
  - Treasury Management
  - Capital Markets
  - Private Equity
  - Hedge Fund Strategy
  - Fixed Income Analysis
  - Equity Research
  - Corporate Finance

certifications:
  - Chartered Financial Analyst (CFA)
  - Certified Public Accountant (CPA)
  - Financial Risk Manager (FRM)
  - Chartered Alternative Investment Analyst (CAIA)
  - Series 7
  - Series 63
  - Series 65
  - CFA Level I
  - CFA Level II
  - CFA Level III
  - Certified Management Accountant (CMA)

tools:
  - Bloomberg Terminal
  - FactSet
  - Reuters Eikon
  - Excel
  - Python
  - R
  - MATLAB
  - SQL
  - Tableau
  - Power BI
  - SAP
  - Oracle Financials
  - QuickBooks
  - Capital IQ

keywords:
  - finance
  - financial
  - investment
  - banking
  - accounting
  - portfolio
  - trading
  - analyst
  - equity
  - fixed income
  - derivatives
  - risk management
  - valuation
  - M&A
  - capital markets

education_requirements:
  - Bachelor's in Finance
  - Master's in Finance
  - MBA
  - Bachelor's in Accounting
  - Master's in Accounting
  - Bachelor's in Economics
  - Master's in Economics
  - Bachelor's in Business Administration
```

### Scoring Configuration Schema

**YAML Schema** (`config/scoring/default.yaml`):

```yaml
domain: default
schema_version: "1.0"

# All weights must sum to 1.0
semantic_similarity_weight: 0.40
skill_match_weight: 0.25
certification_match_weight: 0.10
experience_alignment_weight: 0.10
education_match_weight: 0.05
tool_match_weight: 0.05
publication_count_weight: 0.05

# Optional: component-specific parameters
experience_scaling: linear  # linear | sqrt | log
skill_matching: jaccard  # jaccard | weighted | fuzzy
```

**Domain-Specific Example** (`config/scoring/healthcare.yaml`):

```yaml
domain: healthcare
schema_version: "1.0"

semantic_similarity_weight: 0.30
skill_match_weight: 0.20
certification_match_weight: 0.25  # Critical in healthcare (RN, MD, etc.)
experience_alignment_weight: 0.10
education_match_weight: 0.10  # Medical degrees required
tool_match_weight: 0.03
publication_count_weight: 0.02  # Research important but not primary
```

### Career Progression Configuration

**Schema** (`config/career_paths/engineering.yaml`):

```yaml
domain: engineering
schema_version: "1.0"

progression_levels:
  - level: 1
    title_patterns: ["Junior", "Associate", "Entry", "Engineer I"]
    min_years: 0
    max_years: 3
    typical_skills_count: 5
    
  - level: 2
    title_patterns: ["Engineer", "Engineer II", "Mid-Level"]
    min_years: 3
    max_years: 6
    typical_skills_count: 10
    
  - level: 3
    title_patterns: ["Senior", "Lead", "Engineer III", "Staff"]
    min_years: 6
    max_years: 12
    typical_skills_count: 15
    
  - level: 4
    title_patterns: ["Principal", "Architect", "Distinguished"]
    min_years: 10
    max_years: 20
    typical_skills_count: 20
    
  - level: 5
    title_patterns: ["Director", "VP", "Chief", "Fellow"]
    min_years: 15
    typical_skills_count: 25

transitions:
  - from_level: 1
    to_level: 2
    typical_duration_months: 30
    required_skill_growth: 5
    certifications_recommended: []
    
  - from_level: 2
    to_level: 3
    typical_duration_months: 36
    required_skill_growth: 8
    certifications_recommended: ["Professional Engineer (PE)"]
    
  - from_level: 3
    to_level: 4
    typical_duration_months: 48
    required_skill_growth: 10
    certifications_recommended: ["Professional Engineer (PE)", "PMP"]
    
  - from_level: 4
    to_level: 5
    typical_duration_months: 60
    required_skill_growth: 10
    certifications_recommended: ["PMP", "Executive Leadership"]
```

### System Configuration

**Main Config** (`config.yaml`) - Extended:

```yaml
model:
  backend: "huggingface"
  embedding_model: "all-MiniLM-L6-v2"
  spacy_model: "en_core_web_sm"
  output_dir: "models/"

pipeline:
  max_file_size_mb: 10
  skills_taxonomy_path: "data/skills_taxonomy.json"  # Legacy

# NEW: Domain Intelligence Configuration
domain_intelligence:
  taxonomy_base_path: "data/taxonomies/"
  taxonomy_user_path: "~/.resume_screening/taxonomies/"
  scoring_config_path: "config/scoring/"
  career_paths_config_path: "config/career_paths/"
  
  domain_detection:
    min_confidence: 0.5
    default_domain: "General"
    log_candidates: true
    normalization_factors:
      keyword_max: 10
      skill_max: 15
      tool_max: 10
      education_max: 3
  
  supported_domains:
    - computer_science
    - data_science
    - artificial_intelligence
    - mechanical_engineering
    - civil_engineering
    - electrical_engineering
    - electronics_engineering
    - finance
    - accounting
    - banking
    - marketing
    - sales
    - human_resources
    - operations
    - supply_chain
    - healthcare
    - education
    - legal
    - research
    - government
    - business_administration

datasets:
  training_data_path: "datasets/processed/training_data.json"
  test_data_path: "datasets/processed/test_data.json"
  validation_data_path: "datasets/processed/validation_data.json"
  raw_resumes_dir: "datasets/raw/resumes/"
  raw_jobs_dir: "datasets/raw/job_descriptions/"

cleaner:
  language: "en"
  allowlist: []  # Now loaded from domain taxonomies dynamically

recommender:
  top_n: 10
  use_faiss_threshold: 1000  # Use FAISS pre-filtering if jobs > threshold

evaluator:
  f1_threshold: 0.70
  k_folds: 5

storage:
  jobs_db_path: "data/jobs.db"
  resumes_dir: "data/resumes/"
  faiss_index_path: "data/faiss_index.bin"

performance:
  max_resume_processing_seconds: 2
  max_recommendation_seconds: 1
  batch_processing_max_workers: 8
```

## Plugin Architecture Design

### Overview

The plugin architecture enables third-party developers to contribute domain definitions without modifying core code. Plugins consist of validated configuration files following formal schemas.

### Plugin Structure

```
~/.resume_screening/plugins/
└── my_custom_domain/
    ├── plugin.yaml          # Plugin metadata
    ├── taxonomy.yaml        # Domain taxonomy
    ├── scoring.yaml         # Scoring configuration
    └── career_paths.yaml    # Career progression (optional)
```

### Plugin Metadata Format

**`plugin.yaml`**:

```yaml
plugin_name: "Underwater Basket Weaving"
plugin_id: "underwater_basket_weaving"
version: "1.0.0"
author: "Third Party Developer"
author_email: "developer@example.com"
description: "Taxonomy and scoring for underwater basket weaving professionals"
schema_version: "1.0"

files:
  taxonomy: "taxonomy.yaml"
  scoring: "scoring.yaml"
  career_paths: "career_paths.yaml"  # Optional

compatibility:
  min_system_version: "2.0.0"
  max_system_version: "3.0.0"
```

### Plugin Discovery and Loading

```python
class PluginManager:
    """Manages third-party domain plugins."""
    
    def __init__(
        self,
        system_plugin_path: str = "data/taxonomies/",
        user_plugin_path: str = "~/.resume_screening/plugins/"
    ):
        """Initialize plugin manager."""
        self.system_path = Path(system_plugin_path)
        self.user_path = Path(user_plugin_path).expanduser()
    
    def discover_plugins(self) -> List[PluginMetadata]:
        """Scan directories for valid plugins."""
        plugins = []
        
        for plugin_dir in self.user_path.iterdir():
            if plugin_dir.is_dir():
                metadata_file = plugin_dir / "plugin.yaml"
                if metadata_file.exists():
                    try:
                        metadata = self._load_and_validate_plugin(plugin_dir)
                        plugins.append(metadata)
                    except ValidationError as e:
                        logger.warning(f"Invalid plugin at {plugin_dir}: {e}")
        
        return plugins
    
    def _load_and_validate_plugin(self, plugin_dir: Path) -> PluginMetadata:
        """Load and validate plugin files against schemas."""
        # Load plugin.yaml
        with open(plugin_dir / "plugin.yaml") as f:
            plugin_meta = yaml.safe_load(f)
        
        # Validate taxonomy
        taxonomy_path = plugin_dir / plugin_meta["files"]["taxonomy"]
        with open(taxonomy_path) as f:
            taxonomy_data = yaml.safe_load(f)
        validate_taxonomy_schema(taxonomy_data)  # Raises ValidationError if invalid
        
        # Validate scoring config
        scoring_path = plugin_dir / plugin_meta["files"]["scoring"]
        with open(scoring_path) as f:
            scoring_data = yaml.safe_load(f)
        validate_scoring_schema(scoring_data)
        
        # Check weight sum
        weight_sum = sum([
            scoring_data.get("semantic_similarity_weight", 0),
            scoring_data.get("skill_match_weight", 0),
            scoring_data.get("certification_match_weight", 0),
            scoring_data.get("experience_alignment_weight", 0),
            scoring_data.get("education_match_weight", 0),
            scoring_data.get("tool_match_weight", 0),
            scoring_data.get("publication_count_weight", 0),
        ])
        
        if not (0.99 <= weight_sum <= 1.01):
            raise ValidationError(f"Scoring weights sum to {weight_sum}, must equal 1.0")
        
        return PluginMetadata(**plugin_meta)
    
    def install_plugin(self, plugin_dir: Path) -> None:
        """Validate and install plugin to system."""
        # Validation logic
        # Copy to system path or user path
        pass
```

### CLI for Plugin Management

```bash
# Validate plugin structure
$ python -m src.cli validate-plugin ~/.resume_screening/plugins/my_domain/

# List installed plugins
$ python -m src.cli list-plugins

# Install plugin
$ python -m src.cli install-plugin ~/.resume_screening/plugins/my_domain/

# Test plugin (dry-run domain detection and scoring)
$ python -m src.cli test-plugin my_domain --sample-text "Resume text here..."
```

### Plugin Validation Rules

1. **Taxonomy Requirements**:
   - Minimum 5 skills
   - Minimum 3 keywords
   - Valid schema_version
   - Domain name in snake_case

2. **Scoring Configuration Requirements**:
   - All weights sum to 1.0 ± 0.01
   - All weights >= 0.0
   - Valid schema_version

3. **Career Paths (Optional)**:
   - At least 2 progression levels
   - Non-overlapping year ranges per level
   - Valid transitions between adjacent levels

4. **Plugin Metadata Requirements**:
   - Valid semantic versioning
   - Compatibility version range specified
   - All referenced files exist

## Error Handling

### Domain Detection Errors

**Scenario**: No taxonomy files found

```python
class TaxonomyNotFoundError(Exception):
    """Raised when no taxonomy files are available."""
    pass

# Handling
try:
    taxonomies = taxonomy_loader.list_available_domains()
    if not taxonomies:
        raise TaxonomyNotFoundError("No taxonomy files found in configured paths")
except TaxonomyNotFoundError as e:
    logger.error(f"Taxonomy loading failed: {e}")
    # Fall back to general domain
    return DomainDetectionResult(domain="General", confidence=0.0)
```

**Scenario**: Domain confidence below threshold

```python
# Not an error - graceful fallback to "General" domain
if detection_result.confidence < min_confidence:
    logger.info(f"Low confidence ({detection_result.confidence}) for domain detection, using 'General'")
    feature_set.domain = "General"
```

### Scoring Configuration Errors

**Scenario**: Weights don't sum to 1.0

```python
class InvalidScoringConfigError(Exception):
    """Raised when scoring weights are invalid."""
    pass

def validate_scoring_config(config: ScoringConfiguration):
    """Validate scoring configuration."""
    weight_sum = (
        config.semantic_similarity_weight +
        config.skill_match_weight +
        config.certification_match_weight +
        config.experience_alignment_weight +
        config.education_match_weight +
        config.tool_match_weight +
        config.publication_count_weight
    )
    
    if not (0.99 <= weight_sum <= 1.01):
        raise InvalidScoringConfigError(
            f"Scoring weights sum to {weight_sum}, must equal 1.0"
        )
```

**Handling**:

```python
try:
    scoring_config = scoring_loader.load(job.domain)
    validate_scoring_config(scoring_config)
except InvalidScoringConfigError as e:
    logger.warning(f"Invalid scoring config for {job.domain}: {e}, using default")
    scoring_config = scoring_loader.get_default()
```

### Feature Extraction Errors

**Scenario**: Missing domain-specific fields in legacy resumes

```python
def load_feature_set(resume_id: str) -> FeatureSet:
    """Load feature set with backward compatibility."""
    with open(f"data/resumes/{resume_id}.json") as f:
        data = json.load(f)
    
    # Provide defaults for new fields
    feature_set = FeatureSet(
        resume_id=data["resume_id"],
        embedding=data.get("embedding", []),
        skills=data.get("skills", []),
        years_experience=data.get("years_experience"),
        
        # NEW FIELDS with backward-compatible defaults
        domain=data.get("domain", None),
        certifications=data.get("certifications", []),
        education=data.get("education", []),
        projects=data.get("projects", []),
        tools=data.get("tools", []),
        licenses=data.get("licenses", []),
        publications=data.get("publications", []),
        achievements=data.get("achievements", [])
    )
    
    return feature_set
```

### API Error Responses

**Standardized Error Format**:

```python
class ErrorResponse(BaseModel):
    """Standard API error response."""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: str

# Example usage
@app.post("/domains/detect")
async def detect_domain_endpoint(request: DomainDetectionRequest):
    try:
        result = domain_detector.detect(request.text, request.type)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                error="InvalidRequest",
                message=str(e),
                timestamp=datetime.utcnow().isoformat()
            ).dict()
        )
    except Exception as e:
        logger.exception("Unexpected error in domain detection")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="InternalServerError",
                message="An unexpected error occurred",
                timestamp=datetime.utcnow().isoformat()
            ).dict()
        )
```

### Graceful Degradation Strategy

1. **Missing Taxonomy**: Fall back to "General" domain and default taxonomy
2. **Missing Scoring Config**: Use default scoring weights
3. **Invalid Plugin**: Log warning, skip plugin, continue with system taxonomies
4. **Domain Detection Failure**: Assign "General" domain, process normally
5. **FAISS Index Corruption**: Fall back to direct catalog scoring (slower but correct)



## Data Models

This section defines the core data structures used throughout the system.

### DomainTaxonomy

Represents a domain-specific knowledge base loaded from YAML/JSON files.

```python
from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class DomainTaxonomy(BaseModel):
    """Domain-specific taxonomy defining skills, certifications, tools, and keywords."""
    
    domain: str = Field(description="Domain name (e.g., 'computer_science')")
    skills: List[str] = Field(default_factory=list, description="Domain-specific skills")
    certifications: List[str] = Field(default_factory=list, description="Recognized certifications")
    tools: List[str] = Field(default_factory=list, description="Common tools and technologies")
    keywords: List[str] = Field(default_factory=list, description="Domain keywords for detection")
    education_requirements: Optional[Dict[str, List[str]]] = Field(
        default=None,
        description="Common degree requirements by role level"
    )
```

**Example YAML**:

```yaml
domain: computer_science
skills:
  - Python
  - Java
  - AWS
  - Docker
  - Kubernetes
certifications:
  - AWS Certified Solutions Architect
  - Kubernetes Certified Administrator
  - Docker Certified Associate
tools:
  - Git
  - Jenkins
  - PostgreSQL
  - Redis
keywords:
  - software
  - programming
  - backend
  - frontend
  - fullstack
education_requirements:
  entry_level:
    - Bachelor's in Computer Science
    - Bachelor's in Software Engineering
  senior_level:
    - Master's in Computer Science
```


### ScoringConfiguration

Defines domain-specific weights for match score computation.

```python
class ScoringConfiguration(BaseModel):
    """Domain-specific scoring weights for candidate-job matching."""
    
    domain: str = Field(description="Domain this configuration applies to")
    semantic_similarity_weight: float = Field(ge=0.0, le=1.0)
    skill_match_weight: float = Field(ge=0.0, le=1.0)
    certification_match_weight: float = Field(ge=0.0, le=1.0)
    experience_alignment_weight: float = Field(ge=0.0, le=1.0)
    education_match_weight: float = Field(ge=0.0, le=1.0)
    publication_count_weight: float = Field(ge=0.0, le=1.0, default=0.0)
    tool_match_weight: float = Field(ge=0.0, le=1.0, default=0.0)
    
    @property
    def total_weight(self) -> float:
        """Sum of all weights (must equal 1.0)."""
        return (
            self.semantic_similarity_weight +
            self.skill_match_weight +
            self.certification_match_weight +
            self.experience_alignment_weight +
            self.education_match_weight +
            self.publication_count_weight +
            self.tool_match_weight
        )
    
    def validate_weights(self) -> None:
        """Validate that all weights sum to 1.0."""
        total = self.total_weight
        if not (0.99 <= total <= 1.01):  # Allow floating point tolerance
            raise ValueError(f"Weights must sum to 1.0, got {total}")
```

**Example YAML**:

```yaml
domain: computer_science
semantic_similarity_weight: 0.30
skill_match_weight: 0.35
certification_match_weight: 0.10
experience_alignment_weight: 0.15
education_match_weight: 0.05
publication_count_weight: 0.00
tool_match_weight: 0.05
```


### DomainDetectionResult

Result object returned by DomainDetector.

```python
class DomainDetectionResult(BaseModel):
    """Result of domain detection from text analysis."""
    
    domain: str = Field(description="Detected primary domain")
    confidence: float = Field(ge=0.0, le=1.0, description="Detection confidence score")
    candidates: List[Dict[str, float]] = Field(
        default_factory=list,
        description="Top 3 candidate domains with scores"
    )
    matched_keywords: List[str] = Field(
        default_factory=list,
        description="Keywords that contributed to detection"
    )
```

### FeatureSet (Enhanced)

Extended candidate profile including domain-specific attributes.

```python
class FeatureSet(BaseModel):
    """Enhanced candidate feature set with multi-domain support."""
    
    resume_id: str
    domain: str = Field(description="Detected professional domain")
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    education: List[Dict[str, str]] = Field(default_factory=list)
    licenses: List[str] = Field(default_factory=list)
    projects: List[Dict[str, str]] = Field(default_factory=list)
    publications: List[Dict[str, str]] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    years_of_experience: float = Field(ge=0.0)
    embedding: Optional[List[float]] = Field(default=None)
    created_at: str
    updated_at: str
```


### JobRole (Enhanced)

Extended job role definition with domain-specific requirements.

```python
class JobRole(BaseModel):
    """Enhanced job role definition with multi-domain support."""
    
    job_id: str
    title: str
    description: str
    domain: str = Field(description="Target professional domain")
    required_skills: List[str] = Field(default_factory=list)
    required_certifications: List[str] = Field(default_factory=list)
    required_tools: List[str] = Field(default_factory=list)
    required_education: List[str] = Field(default_factory=list)
    min_years_experience: float = Field(ge=0.0)
    max_years_experience: Optional[float] = Field(default=None)
    embedding: Optional[List[float]] = Field(default=None)
    created_at: str
    updated_at: str
```

### CareerPathRecommendation

Career progression suggestion with skill gap analysis.

```python
class CareerPathRecommendation(BaseModel):
    """Suggested next career step for a candidate."""
    
    role_title: str
    domain: str
    match_score: float = Field(ge=0.0, le=1.0)
    required_additional_skills: List[str] = Field(default_factory=list)
    estimated_readiness_months: int = Field(ge=0)
    rationale: str
```

### CertificationAnalysis

Certification gap analysis result.

```python
class CertificationAnalysis(BaseModel):
    """Analysis of candidate certifications against job requirements."""
    
    obtained_certifications: List[str] = Field(default_factory=list)
    missing_required_certifications: List[str] = Field(default_factory=list)
    recommended_certifications: List[str] = Field(default_factory=list)
    certification_links: Dict[str, str] = Field(
        default_factory=dict,
        description="External links to certification providers"
    )
```


### WorkforceInsights

Aggregated hiring analytics and skill demand metrics.

```python
class SkillGap(BaseModel):
    """Skill demand vs supply analysis."""
    skill: str
    demand_count: int = Field(ge=0, description="Number of jobs requiring this skill")
    supply_count: int = Field(ge=0, description="Number of candidates with this skill")
    gap_ratio: float = Field(ge=0.0, description="Demand/supply ratio")

class EmergingSkill(BaseModel):
    """Recently appearing skill with low candidate coverage."""
    skill: str
    recent_job_count: int = Field(ge=0)
    candidate_count: int = Field(ge=0)
    first_seen_days_ago: int = Field(ge=0)

class TalentAvailability(BaseModel):
    """Domain-specific talent pool metrics."""
    candidate_count: int = Field(ge=0)
    job_count: int = Field(ge=0)
    average_match_score: float = Field(ge=0.0, le=1.0)
    top_skills: List[str] = Field(default_factory=list)

class WorkforceInsights(BaseModel):
    """Aggregated workforce analytics."""
    domain: Optional[str] = Field(default=None)
    skill_gaps: List[SkillGap] = Field(default_factory=list)
    emerging_skills: List[EmergingSkill] = Field(default_factory=list)
    talent_availability_by_domain: Dict[str, TalentAvailability] = Field(default_factory=dict)
```


## Testing Strategy

### Overview

The testing strategy combines **unit tests** for component-level correctness, **property-based tests** for universal invariants, **integration tests** for end-to-end workflows, and **performance tests** for SLA compliance.

### Unit Testing

**Scope**: Individual components and functions

**Coverage Targets**:
- **Domain Detection**: 90%+ coverage
- **Feature Extraction**: 85%+ coverage  
- **Scoring Engine**: 95%+ coverage
- **API Endpoints**: 90%+ coverage

**Key Unit Test Areas**:

1. **DomainDetector**:
   - Test detection for each supported domain with representative text
   - Test confidence threshold behavior
   - Test fallback to "General" domain
   - Test edge cases (empty text, single word, non-English)

2. **TaxonomyLoader**:
   - Test loading valid YAML/JSON files
   - Test caching behavior
   - Test fallback to default taxonomy
   - Test invalid file handling
   - Test system/user path precedence

3. **ScoringConfigLoader**:
   - Test loading valid configurations
   - Test weight validation (sum to 1.0)
   - Test fallback to default config

4. **Enhanced FeatureExtractor**:
   - Test certification extraction
   - Test license extraction
   - Test publication extraction
   - Test tool extraction
   - Test backward compatibility with legacy resumes

5. **Scoring Components**:
   - Test individual scoring functions (skill_match, certification_match, tool_match, etc.)
   - Test composite scoring with various weight configurations
   - Test boundary conditions (empty lists, null values)

6. **CareerPathEngine**:
   - Test level identification
   - Test next role recommendations
   - Test skill gap calculation
   - Test readiness estimation

7. **CertificationAnalyzer**:
   - Test obtained certification identification
   - Test missing certification detection
   - Test recommendation logic

8. **WorkforceInsightsEngine**:
   - Test skill gap calculation
   - Test emerging skill identification
   - Test talent availability metrics

**Example Unit Tests**:

```python
def test_domain_detector_computer_science():
    """Test domain detection for computer science resume."""
    text = "Software engineer with Python, AWS, Docker, and Kubernetes experience. Built microservices and REST APIs."
    result = domain_detector.detect(text, "resume")
    
    assert result.domain == "computer_science"
    assert result.confidence >= 0.7
    assert len(result.candidates) == 3

def test_domain_detector_low_confidence_fallback():
    """Test fallback to General domain when confidence is low."""
    text = "Generic work experience."
    result = domain_detector.detect(text, "resume")
    
    assert result.domain == "General"
    assert result.confidence < 0.5

def test_scoring_config_validation_rejects_invalid_weights():
    """Test that scoring config with weights != 1.0 is rejected."""
    config = ScoringConfiguration(
        domain="test",
        semantic_similarity_weight=0.5,
        skill_match_weight=0.3,
        # Sum = 0.8, not 1.0
    )
    
    with pytest.raises(InvalidScoringConfigError):
        validate_scoring_config(config)

def test_feature_extraction_with_domain_specific_fields():
    """Test enhanced feature extraction with certifications and tools."""
    text = """
    Software Engineer with AWS Certified Solutions Architect certification.
    Proficient in Python, Docker, Kubernetes, and Terraform.
    Published paper: "Scalable Microservices Architecture" in IEEE 2023.
    """
    
    feature_set = extractor.extract(text, "test-resume-id")
    
    assert "computer_science" in feature_set.domain.lower() or feature_set.domain == "data_science"
    assert "AWS Certified Solutions Architect" in feature_set.certifications
    assert "Docker" in feature_set.tools
    assert "Kubernetes" in feature_set.tools
    assert len(feature_set.publications) >= 1
```

### Property-Based Testing

**Framework**: Hypothesis (Python)

**Configuration**: Minimum 100 iterations per property test

**Testable Properties**:

The system includes several universal properties suitable for property-based testing:

1. **Match Score Bounds**: For all domain configurations and candidate-job pairs, match scores must be in [0.0, 1.0]
2. **Scoring Weight Consistency**: For all valid scoring configurations, applying weights to normalized components produces valid scores
3. **Domain Detection Determinism**: For any text, repeated domain detection returns the same result
4. **Taxonomy Loading Idempotence**: Loading a taxonomy multiple times returns equivalent objects
5. **Skill Matching Symmetry**: Jaccard similarity is symmetric (jaccard(A, B) == jaccard(B, A))
6. **Recommendation Ordering**: Recommendations are always sorted by match_score descending

**Property Tests Implementation**:

```python
from hypothesis import given, strategies as st

@given(
    resume_skills=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=50),
    job_skills=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=50),
    resume_years=st.integers(min_value=0, max_value=50) | st.none(),
    job_min_years=st.integers(min_value=0, max_value=30),
    resume_certs=st.lists(st.text(min_size=1), min_size=0, max_size=20),
    job_certs=st.lists(st.text(min_size=1), min_size=0, max_size=20),
    resume_tools=st.lists(st.text(min_size=1), min_size=0, max_size=30),
    job_tools=st.lists(st.text(min_size=1), min_size=0, max_size=30),
    resume_education=st.lists(st.text(min_size=1), min_size=0, max_size=5),
    job_education=st.lists(st.text(min_size=1), min_size=0, max_size=5),
    resume_pubs=st.lists(st.text(min_size=1), min_size=0, max_size=10),
)
def test_property_match_score_bounded(
    resume_skills, job_skills, resume_years, job_min_years,
    resume_certs, job_certs, resume_tools, job_tools,
    resume_education, job_education, resume_pubs
):
    """
    Property: Match scores are always bounded to [0.0, 1.0]
    
    For any valid inputs (skills, experience, certifications, tools, education, publications),
    the computed match score must be in the range [0.0, 1.0].
    
    Feature: multi-domain-recruitment-platform, Property 1: Match score bounds
    """
    # Create dummy embeddings
    resume_embedding = [0.5] * 384
    job_embedding = [0.6] * 384
    
    # Load default scoring config
    scoring_config = ScoringConfiguration(
        domain="test",
        semantic_similarity_weight=0.4,
        skill_match_weight=0.25,
        certification_match_weight=0.1,
        experience_alignment_weight=0.1,
        education_match_weight=0.05,
        tool_match_weight=0.05,
        publication_count_weight=0.05,
    )
    
    score = compute_match_score(
        resume_embedding=resume_embedding,
        job_embedding=job_embedding,
        resume_skills=resume_skills,
        job_required_skills=job_skills,
        resume_years=resume_years,
        job_min_years=job_min_years,
        resume_certifications=resume_certs,
        job_required_certifications=job_certs,
        resume_tools=resume_tools,
        job_required_tools=job_tools,
        resume_education=resume_education,
        job_required_education=job_education,
        resume_publications=resume_pubs,
        scoring_config=scoring_config
    )
    
    assert 0.0 <= score <= 1.0, f"Match score {score} out of bounds"


@given(text=st.text(min_size=10, max_size=5000))
def test_property_domain_detection_deterministic(text):
    """
    Property: Domain detection is deterministic
    
    For any text input, repeated calls to domain detection return the same domain.
    
    Feature: multi-domain-recruitment-platform, Property 2: Domain detection determinism
    """
    result1 = domain_detector.detect(text, "resume")
    result2 = domain_detector.detect(text, "resume")
    
    assert result1.domain == result2.domain
    assert abs(result1.confidence - result2.confidence) < 0.0001


@given(
    skills_a=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=30),
    skills_b=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=30),
)
def test_property_skill_matching_symmetric(skills_a, skills_b):
    """
    Property: Jaccard similarity is symmetric
    
    For any two skill sets A and B, jaccard(A, B) == jaccard(B, A).
    
    Feature: multi-domain-recruitment-platform, Property 3: Skill matching symmetry
    """
    similarity_ab = jaccard_similarity(skills_a, skills_b)
    similarity_ba = jaccard_similarity(skills_b, skills_a)
    
    assert abs(similarity_ab - similarity_ba) < 0.0001
```

### Integration Testing

**Scope**: End-to-end workflows across multiple components

**Key Integration Tests**:

1. **Resume Processing Pipeline (Multi-Domain)**:
   - Upload resumes from 5 different domains
   - Verify domain detection accuracy
   - Verify domain-specific field extraction
   - Verify storage with enhanced schema

2. **Multi-Domain Matching**:
   - Create jobs in 3 different domains
   - Upload candidates in same domains
   - Verify recommendations use correct scoring configs
   - Verify cross-domain matching penalties

3. **Career Path Recommendations**:
   - Create candidate with known profile
   - Verify next role suggestions
   - Verify skill gap identification
   - Verify readiness estimation

4. **Certification Analysis**:
   - Create candidate and job with known certifications
   - Verify obtained/missing/recommended classification

5. **Workforce Insights**:
   - Create dataset with known skill distribution
   - Verify skill gap calculations
   - Verify emerging skill identification

6. **Plugin System**:
   - Install test plugin
   - Verify plugin discovery
   - Verify plugin validation
   - Verify domain detection with plugin taxonomy
   - Verify scoring with plugin configuration

7. **API Endpoints**:
   - Test all new endpoints with valid and invalid inputs
   - Verify error handling
   - Verify response formats

8. **Database Migration**:
   - Run migration script on sample legacy data
   - Verify domain backfilling
   - Verify data integrity
   - Verify indexes created

**Example Integration Test**:

```python
def test_integration_multi_domain_resume_processing():
    """Test end-to-end resume processing for multiple domains."""
    
    test_resumes = [
        ("computer_science_resume.pdf", "computer_science"),
        ("mechanical_engineering_resume.pdf", "mechanical_engineering"),
        ("finance_resume.pdf", "finance"),
        ("marketing_resume.pdf", "marketing"),
        ("healthcare_resume.pdf", "healthcare"),
    ]
    
    for resume_path, expected_domain in test_resumes:
        # Process resume through pipeline
        result = pipeline.run(f"test_data/{resume_path}")
        
        assert result.error is None
        assert result.feature_set is not None
        assert result.feature_set.domain == expected_domain
        
        # Verify domain-specific extraction
        if expected_domain == "finance":
            assert len(result.feature_set.certifications) > 0
            assert any("CFA" in cert or "CPA" in cert for cert in result.feature_set.certifications)
        
        if expected_domain == "mechanical_engineering":
            assert len(result.feature_set.tools) > 0
            assert any("CAD" in tool or "SolidWorks" in tool for tool in result.feature_set.tools)


def test_integration_domain_specific_scoring():
    """Test that domain-specific scoring weights are applied correctly."""
    
    # Create finance job requiring CFA certification
    job = JobRole(
        job_id="finance-001",
        title="Investment Analyst",
        description="Seeking CFA charterholder for portfolio management",
        required_skills=["Financial Modeling", "Portfolio Management"],
        required_certifications=["CFA"],
        min_years_experience=3,
        domain="finance"
    )
    job_store.save(job)
    
    # Create candidate with CFA
    resume_with_cfa = FeatureSet(
        resume_id="candidate-001",
        domain="finance",
        skills=["Financial Modeling", "Portfolio Management"],
        certifications=["CFA Level III"],
        years_experience=5
    )
    
    # Create candidate without CFA
    resume_without_cfa = FeatureSet(
        resume_id="candidate-002",
        domain="finance",
        skills=["Financial Modeling", "Portfolio Management"],
        certifications=[],
        years_experience=5
    )
    
    # Get recommendations
    recs_with_cfa = recommender.recommend(resume_with_cfa, top_n=1)
    recs_without_cfa = recommender.recommend(resume_without_cfa, top_n=1)
    
    # Verify certification weight impact (finance config has 0.20 cert weight)
    assert recs_with_cfa[0].match_score > recs_without_cfa[0].match_score + 0.15
```

### Performance Testing

**SLA Requirements**:
- Single resume processing: < 2 seconds
- 1000-job recommendation: < 1 second
- 100-resume batch: < 60 seconds
- Domain detection: < 200 milliseconds

**Performance Test Suite**:

```python
def test_performance_single_resume_processing():
    """Verify single resume processing meets < 2s SLA."""
    
    start = time.time()
    result = pipeline.run("test_data/sample_resume.pdf")
    duration = time.time() - start
    
    assert result.error is None
    assert duration < 2.0, f"Resume processing took {duration}s, exceeds 2s SLA"


def test_performance_recommendation_with_1000_jobs():
    """Verify recommendation with 1000 jobs meets < 1s SLA."""
    
    # Create 1000 test jobs
    for i in range(1000):
        job = JobRole(
            job_id=f"job-{i}",
            title=f"Test Role {i}",
            description="Test description",
            required_skills=["Skill1", "Skill2"],
            min_years_experience=3,
            domain="computer_science"
        )
        job_store.save(job)
    
    feature_set = FeatureSet(
        resume_id="test-candidate",
        domain="computer_science",
        skills=["Skill1", "Skill2", "Skill3"],
        years_experience=5
    )
    
    start = time.time()
    recommendations = recommender.recommend(feature_set, top_n=10)
    duration = time.time() - start
    
    assert len(recommendations) == 10
    assert duration < 1.0, f"Recommendation took {duration}s, exceeds 1s SLA"


def test_performance_domain_detection_latency():
    """Verify domain detection adds < 200ms latency."""
    
    text = "Software engineer with Python and AWS experience"
    
    start = time.time()
    result = domain_detector.detect(text, "resume")
    duration = time.time() - start
    
    assert duration < 0.2, f"Domain detection took {duration}s, exceeds 200ms limit"


def test_performance_batch_processing_100_resumes():
    """Verify 100-resume batch processing meets < 60s SLA."""
    
    resume_paths = [f"test_data/resume_{i}.pdf" for i in range(100)]
    
    start = time.time()
    report = pipeline.run_batch(resume_paths, max_workers=8)
    duration = time.time() - start
    
    assert report.successful == 100
    assert duration < 60.0, f"Batch processing took {duration}s, exceeds 60s SLA"
```

### Test Coverage Goals

- **Overall Coverage**: 85%+
- **Domain Intelligence Layer**: 90%+
- **Critical Path (Pipeline, Recommender)**: 95%+
- **API Endpoints**: 90%+

### Test Data Requirements

**Minimum Test Data**:
- 5 sample resumes per domain (100+ resumes total)
- 3 sample job descriptions per domain (60+ jobs total)
- 10 sample taxonomies (covering all 20+ domains)
- 10 sample scoring configurations
- 5 sample career progression configurations

**Test Data Location**:
```
tests/
├── fixtures/
│   ├── resumes/
│   │   ├── computer_science/
│   │   ├── mechanical_engineering/
│   │   ├── finance/
│   │   └── ...
│   ├── jobs/
│   │   ├── computer_science/
│   │   └── ...
│   ├── taxonomies/
│   ├── scoring_configs/
│   └── career_paths/
└── integration/
    └── sample_database.db
```

### Continuous Integration

**CI Pipeline** (GitHub Actions / GitLab CI):

```yaml
name: CI Pipeline

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.9
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov hypothesis
      
      - name: Run unit tests
        run: pytest tests/unit/ -v --cov=src --cov-report=xml
      
      - name: Run property-based tests
        run: pytest tests/property/ -v --hypothesis-profile=ci
      
      - name: Run integration tests
        run: pytest tests/integration/ -v
      
      - name: Run performance tests
        run: pytest tests/performance/ -v --benchmark
      
      - name: Check coverage
        run: |
          coverage report --fail-under=85
      
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

### Manual Testing Checklist

- [ ] Upload resume in each of 20+ supported domains
- [ ] Verify domain detection accuracy across domains
- [ ] Create jobs in 5 different domains and verify matching
- [ ] Test career path recommendations for 3 different levels
- [ ] Test certification analysis with various cert combinations
- [ ] Test workforce insights with filtered and unfiltered views
- [ ] Install test plugin and verify recognition
- [ ] Test all API endpoints with Postman/curl
- [ ] Verify UI pages render correctly for all domains
- [ ] Test migration script on copy of production database
- [ ] Performance test with 1000+ jobs and 500+ resumes



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Domain Detection Produces Valid Confidence Scores

*For any* resume or job description text, the Domain_Detector SHALL assign a confidence score in the range [0.0, 1.0].

**Validates: Requirements 1.1, 21.2**

### Property 2: Match Scores Remain Bounded

*For any* candidate-job pair and any valid domain-specific scoring configuration, the computed match score SHALL remain in the interval [0.0, 1.0].

**Validates: Requirements 6.5, 22.2**

### Property 3: Scoring Configuration Weights Sum to Unity

*For any* valid ScoringConfiguration, the sum of all weight fields SHALL equal 1.0 within a tolerance of ±0.01.

**Validates: Requirements 5.5**

### Property 4: Highest Confidence Domain Selected

*For any* domain detection result with multiple candidate domains, the assigned primary domain SHALL be the candidate with the highest confidence score.

**Validates: Requirements 1.3**

### Property 5: Fallback to Default Domain on Low Confidence

*For any* text where domain detection confidence falls below the configured threshold, the system SHALL assign the default "General" domain.

**Validates: Requirements 1.4**


### Property 6: Scoring Weights Influence Match Results

*For any* candidate-job pair, modifying the scoring configuration weights SHALL produce a different match score (unless all component scores are identical).

**Validates: Requirements 6.1**

### Property 7: Legacy Resume Processing with Domain Assignment

*For any* FeatureSet without a domain field, processing through the system SHALL result in a valid domain being assigned via the Domain_Detector.

**Validates: Requirements 19.1**

### Property 8: Missing Fields Populated with Empty Collections

*For any* FeatureSet or JobRole with missing optional list fields (certifications, licenses, publications, etc.), the system SHALL populate them with empty lists rather than null values.

**Validates: Requirements 19.3**

### Property 9: Taxonomy-Based Certification Extraction

*For any* resume text containing certification mentions, the Feature_Extractor SHALL only extract certifications that appear in the domain-specific taxonomy's certification list.

**Validates: Requirements 4.2**


## Error Handling

This section defines error handling strategies across the system.

### Error Categories

#### 1. Configuration Errors

**Scenario**: Invalid taxonomy or scoring configuration files

**Handling**:
- Validate all configuration files on system startup
- Log detailed validation errors (missing fields, invalid weights, schema violations)
- Fall back to default configuration when domain-specific config is invalid
- Return HTTP 500 with descriptive error message for API requests
- Display user-friendly error in UI with actionable guidance

**Example**:
```python
class ConfigurationError(Exception):
    """Raised when configuration validation fails."""
    pass

def load_scoring_config(domain: str) -> ScoringConfiguration:
    try:
        config = yaml.safe_load(Path(f"config/scoring/{domain}.yaml").read_text())
        scoring = ScoringConfiguration(**config)
        scoring.validate_weights()
        return scoring
    except FileNotFoundError:
        logger.warning(f"No scoring config found for domain '{domain}', using default")
        return ScoringConfiguration.get_default()
    except (yaml.YAMLError, ValueError) as e:
        logger.error(f"Invalid scoring config for domain '{domain}': {e}")
        raise ConfigurationError(f"Invalid scoring configuration for {domain}: {e}")
```

#### 2. Domain Detection Failures

**Scenario**: Unable to confidently detect domain from text

**Handling**:
- Assign "General" domain as fallback
- Log detection confidence scores for debugging
- Return detection metadata in API responses for transparency
- Allow users to manually override detected domain in UI

**Example**:
```python
def detect_domain(text: str, min_confidence: float = 0.5) -> DomainDetectionResult:
    scores = compute_domain_scores(text)
    top_domain, confidence = max(scores.items(), key=lambda x: x[1])
    
    if confidence < min_confidence:
        logger.info(f"Low confidence ({confidence:.2f}) for domain detection, using 'General'")
        return DomainDetectionResult(
            domain="General",
            confidence=confidence,
            candidates=[{"domain": k, "score": v} for k, v in sorted(scores.items(), key=lambda x: -x[1])[:3]]
        )
    
    return DomainDetectionResult(domain=top_domain, confidence=confidence, candidates=[])
```


#### 3. Taxonomy Not Found

**Scenario**: Domain detected but no taxonomy file exists

**Handling**:
- Log a warning with the missing domain name
- Fall back to default "General" taxonomy
- Continue processing without interruption
- Track missing taxonomies for reporting

**API Response**: Include `"taxonomy_fallback": true` field in response metadata

#### 4. Resume Parsing Failures

**Scenario**: Resume file is corrupted, unsupported format, or empty

**Handling**:
- Catch file format errors (PDF corruption, encoding issues) and return 400 status
- Return descriptive error message listing supported formats
- Log the resume_id and error type for debugging
- Do not store partial/failed extractions

**API Response**:
```json
{
  "error": "PARSE_FAILED",
  "message": "Could not extract text from the uploaded file. Ensure the file is a valid PDF, DOCX, or plain text document.",
  "resume_id": null
}
```

#### 5. Invalid ID References

**Scenario**: resume_id or job_id not found in storage

**Handling**:
- Return HTTP 404 with structured error body
- Include suggested actions (re-upload resume, verify job ID)

**API Response**:
```json
{
  "error": "NOT_FOUND",
  "message": "Resume with id 'xyz' was not found.",
  "code": 404
}
```

#### 6. API Input Validation Errors

**Scenario**: API request body is malformed or missing required fields

**Handling**:
- FastAPI's Pydantic integration handles automatic request validation
- Return HTTP 400 with field-level error details
- Empty or whitespace-only `text` fields return 400 for the domain detection endpoint

**API Response**:
```json
{
  "error": "VALIDATION_ERROR",
  "detail": [
    {"loc": ["body", "text"], "msg": "field required", "type": "value_error.missing"}
  ]
}
```

#### 7. Performance Degradation

**Scenario**: Batch operations exceed time SLA

**Handling**:
- Log a warning when processing exceeds SLA thresholds
- Return partial results with a warning field for batch operations
- Trigger FAISS index rebuild asynchronously if index staleness is detected

### Error Logging Strategy

All errors are logged with:
- Timestamp and severity level
- Component name that raised the error
- Contextual data (domain, resume_id, job_id where applicable)
- Stack trace for unexpected exceptions

Structured logging format:

```python
import structlog

log = structlog.get_logger()

log.warning(
    "taxonomy_not_found",
    domain=domain,
    fallback="General",
    taxonomy_path=f"data/taxonomies/{domain}.yaml"
)
```


## Testing Strategy

### Overview

This feature uses a dual testing approach: property-based tests for universal correctness invariants and unit/integration tests for specific behaviors. Property-based testing is well-suited here because domain detection, scoring computation, and data transformation are pure functions with large input spaces.

### Property-Based Testing

**Library**: [Hypothesis](https://hypothesis.readthedocs.io/) (Python)

Each property-based test targets one of the Correctness Properties defined above and runs a minimum of 100 iterations per execution. Each test is tagged with a comment referencing the design property.

**Configuration**:
```python
from hypothesis import given, settings, HealthCheck
import hypothesis.strategies as st

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
```

**Tag format**: `# Feature: multi-domain-recruitment-platform, Property {N}: {property_text}`

#### PBT 1: Domain Confidence Score Bounds

```python
# Feature: multi-domain-recruitment-platform, Property 1: Domain detection produces valid confidence scores
@given(text=st.text(min_size=10, max_size=2000))
@settings(max_examples=100)
def test_domain_detection_confidence_bounded(text):
    result = detector.detect(text)
    assert 0.0 <= result.confidence <= 1.0
```

#### PBT 2: Match Score Bounds

```python
# Feature: multi-domain-recruitment-platform, Property 2: Match scores remain bounded
@given(
    resume=st.builds(FeatureSet, ...),
    job=st.builds(JobRole, ...),
    scoring_config=st.builds(ScoringConfiguration, ...)
)
@settings(max_examples=100)
def test_match_score_bounded(resume, job, scoring_config):
    score = recommender.compute_score(resume, job, scoring_config)
    assert 0.0 <= score <= 1.0
```

#### PBT 3: Scoring Configuration Weight Integrity

```python
# Feature: multi-domain-recruitment-platform, Property 3: Scoring configuration weights sum to unity
@given(config=st.builds(ScoringConfiguration, ...))
@settings(max_examples=100)
def test_scoring_weights_sum_to_one(config):
    assert abs(config.total_weight - 1.0) <= 0.01
```

#### PBT 4: Highest Confidence Domain Is Selected

```python
# Feature: multi-domain-recruitment-platform, Property 4: Highest confidence domain selected
@given(scores=st.dictionaries(st.text(min_size=3), st.floats(0.0, 1.0), min_size=2))
@settings(max_examples=100)
def test_top_domain_selected(scores):
    result = detector._select_best_domain(scores, min_confidence=0.0)
    expected = max(scores, key=scores.get)
    assert result.domain == expected
```

#### PBT 5: Missing Optional Fields Default to Empty List

```python
# Feature: multi-domain-recruitment-platform, Property 8: Missing fields populated with empty collections
@given(raw_data=st.fixed_dictionaries({"resume_id": st.text(), "domain": st.text(), "years_of_experience": st.floats(0, 50)}))
@settings(max_examples=100)
def test_missing_fields_default_to_empty(raw_data):
    feature_set = FeatureSet(**raw_data)
    assert feature_set.certifications == []
    assert feature_set.licenses == []
    assert feature_set.publications == []
    assert feature_set.achievements == []
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

The following properties were derived from prework analysis of all acceptance criteria. Properties were selected where input variation meaningfully exercises the logic and where running 100+ iterations provides genuine coverage beyond a few concrete examples.

**Property Reflection**: After analysis, properties 1 and 2 are related but non-redundant — property 1 verifies score bounds for all input combinations, while property 2 specifically verifies that domain-specific weight configurations (which can vary arbitrarily) always produce bounded scores. Property 3 (confidence bounds) is kept separate because it tests a different component (DomainDetector) from properties 1-2 (ScoringEngine). Properties 1 and 4 are combined: verifying the max-confidence selection naturally subsumes verifying that scores are in [0.0, 1.0]. After reflection: keep all 4 distinct properties as they test different aspects of the system.

### Property 1: Match Score Bounds for All Domain Configurations

*For any* candidate feature set, job role, and valid domain scoring configuration (where weights sum to 1.0), the computed match score SHALL be in the closed interval [0.0, 1.0].

**Validates: Requirements 6.5, 22.2**

This is the most critical property. The scoring engine combines multiple normalized sub-scores (cosine similarity, Jaccard similarity, experience alignment, certification match, tool match, education match, publication count) using domain-specific weights. Any implementation error in weighting or clamping could produce out-of-bounds scores. This property must hold for all valid input combinations including empty skill lists, null experience values, and edge cases in each sub-component.

### Property 2: Scoring Weights Sum Invariant

*For any* loaded scoring configuration file (from any domain's `config/scoring/` file), the sum of all weight fields SHALL be in the range [0.99, 1.01] (floating-point tolerance).

**Validates: Requirements 5.5, 25.3**

The scoring system relies on weights summing to 1.0 to produce meaningful scores. If a configuration violates this constraint, scores become unpredictable. This property should hold for all configurations, both system-level and user-supplied plugins.

### Property 3: Domain Confidence Score Bounds

*For any* non-empty text input and any configured text type ("resume" or "job_description"), the confidence score returned by the Domain_Detector SHALL be in the closed interval [0.0, 1.0].

**Validates: Requirements 21.2**

The confidence score is a normalized signal derived from keyword/taxonomy matching ratios. Input variation (different texts, lengths, vocabularies, domains) exercises the normalization logic. Running 100+ iterations catches edge cases like texts with very few tokens, texts that perfectly match a taxonomy, or texts with special characters.

### Property 4: Highest Confidence Domain Selection

*For any* text input, when the Domain_Detector returns a DomainDetectionResult, the selected domain SHALL have a confidence score greater than or equal to all other candidate domains in the result.

**Validates: Requirements 1.3**

This is an ordering invariant: the domain reported as the "winner" must actually be the highest-scoring candidate. Running with many different inputs verifies the ranking logic holds even when confidence scores are close.



### Unit Tests

Unit tests focus on concrete examples, edge cases, and component-level behavior:

**Domain Detection Unit Tests**:
- Detect correct domain for 20+ representative resume samples (one per domain)
- Return "General" domain for empty text input
- Return "General" domain when confidence is below configured threshold
- Correctly log top 3 candidate domains when `log_candidates=true`
- Batch detection produces the same results as individual calls

**Taxonomy Loader Unit Tests**:
- Loads correct taxonomy for each supported domain name
- Falls back to default taxonomy when domain-specific file does not exist
- Raises `TaxonomyNotFoundError` appropriately when fallback is disabled
- LRU cache prevents redundant disk reads for repeated calls
- `reload()` forces a fresh read from disk

**Scoring Configuration Unit Tests**:
- Raises `ConfigurationError` when weights don't sum to 1.0
- Returns default configuration when no domain-specific config exists
- Loads all fields correctly from a valid YAML file

**Feature Extraction Unit Tests**:
- Extracts certifications only from domain taxonomy's certification list
- Extracts tools only from domain taxonomy's tool list
- Correctly parses years of experience from various text formats
- Populates empty lists for missing optional fields

**Recommendation Engine Unit Tests**:
- Produces ranked results in descending match score order
- Includes `matched_skills`, `matched_certifications`, `missing_skills` in output
- Cross-domain candidates rank lower than same-domain candidates by default

**API Endpoint Unit Tests**:
- `POST /domains/detect` returns 400 when text field is empty
- `GET /domains/{name}` returns 404 for unknown domain names
- `POST /certification-analysis` returns 404 when resume_id is invalid
- `POST /career-path` returns 404 when resume_id is invalid
- All successful responses return 200 with expected JSON fields

### Integration Tests

Integration tests verify end-to-end processing for representative domains:

- Full resume processing pipeline for Computer Science, Finance, Healthcare, Mechanical Engineering, and Marketing domains
- Database migration preserves existing data and backfills domain fields
- FAISS index search returns correct candidates under 1-second SLA for 1000+ jobs
- Taxonomy files from `data/taxonomies/` directory are discovered and loaded on startup
- User-level taxonomy files override system-level files correctly

### Coverage Requirements

- Overall test coverage must remain at or above **85%** (Requirement 22.5)
- All 20+ domain detection paths must be covered
- All API endpoints must have at least one success test and one failure test

### Running Tests

```bash
# Run unit tests with coverage report
pytest tests/ --cov=src --cov-report=html --cov-fail-under=85

# Run property-based tests only
pytest tests/ -m "hypothesis" --hypothesis-seed=random

# Run integration tests
pytest tests/integration/ -v

# Run all tests
pytest tests/ -v
```
