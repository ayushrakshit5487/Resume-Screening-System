from typing import Optional
from src.models.domain_config import DomainConfig
from src.config import get_domain_config


# ── Keyword signals per domain ────────────────────────────────────────────────
# Add more keywords here any time to improve detection accuracy.

DOMAIN_SIGNALS = {
    "tech": [
        "python", "java", "javascript", "typescript", "react", "angular", "vue",
        "node", "django", "fastapi", "flask", "docker", "kubernetes", "aws",
        "gcp", "azure", "ci/cd", "devops", "backend", "frontend", "fullstack",
        "machine learning", "deep learning", "tensorflow", "pytorch", "api",
        "microservices", "sql", "nosql", "mongodb", "redis", "kafka", "spark",
        "git", "linux", "bash", "terraform", "ansible",
    ],
    "healthcare": [
        "hipaa", "ehr", "emr", "fhir", "hl7", "icd-10", "cpt", "clinical",
        "nursing", "nurse", "physician", "doctor", "patient", "hospital",
        "pharmacology", "pharmacy", "medical", "diagnosis", "triage",
        "radiology", "pathology", "surgery", "oncology", "cardiology",
        "pediatrics", "neurology", "epic", "meditech", "cerner",
        "medical billing", "medical coding", "healthcare",
    ],
    "finance": [
        "cfa", "frm", "cpa", "aml", "kyc", "ifrs", "gaap", "basel",
        "equity", "derivatives", "portfolio", "hedge fund", "private equity",
        "investment banking", "credit", "fixed income", "quantitative",
        "bloomberg", "financial modeling", "risk management", "compliance",
        "audit", "taxation", "treasury", "forex", "trading", "fintech",
        "accounting", "financial analysis",
    ],
    "legal": [
        "litigation", "contract law", "legal research", "westlaw", "lexisnexis",
        "corporate law", "intellectual property", "mergers", "acquisitions",
        "due diligence", "arbitration", "mediation", "tax law", "employment law",
        "data privacy", "gdpr", "ccpa", "paralegal", "attorney", "lawyer",
        "counsel", "regulatory", "compliance", "drafting", "brief",
    ],
}


# ── Core detection function ───────────────────────────────────────────────────

def detect_domain(raw_text: str) -> str:
    """
    Detects domain from raw resume text using keyword counting.

    Steps:
      1. Lowercase the text.
      2. Count how many domain keywords appear in the text.
      3. Return the domain with the highest count.
      4. If no keywords match at all, return the default from config.yaml.

    Returns:
        domain_id string e.g. "tech", "healthcare", "finance", "legal"
    """
    if not raw_text or not raw_text.strip():
        return _get_default_domain()

    text = raw_text.lower()

    scores = {domain: 0 for domain in DOMAIN_SIGNALS}

    for domain, keywords in DOMAIN_SIGNALS.items():
        for keyword in keywords:
            if keyword in text:
                scores[domain] += 1

    best_domain = max(scores, key=scores.get)
    best_score = scores[best_domain]

    # If nothing matched at all, fall back to default
    if best_score == 0:
        return _get_default_domain()

    return best_domain


def detect_domain_with_confidence(raw_text: str) -> tuple[str, float]:
    """
    Same as detect_domain() but also returns a confidence score between 0.0 and 1.0.
    Useful for logging and debugging.

    Returns:
        (domain_id, confidence)  e.g. ("healthcare", 0.82)
    """
    if not raw_text or not raw_text.strip():
        return _get_default_domain(), 0.0

    text = raw_text.lower()

    scores = {domain: 0 for domain in DOMAIN_SIGNALS}

    for domain, keywords in DOMAIN_SIGNALS.items():
        for keyword in keywords:
            if keyword in text:
                scores[domain] += 1

    total = sum(scores.values())

    if total == 0:
        return _get_default_domain(), 0.0

    best_domain = max(scores, key=scores.get)
    confidence = round(scores[best_domain] / total, 2)

    return best_domain, confidence


def resolve_domain_config(
    raw_text: str,
    domain_id: Optional[str] = None
) -> DomainConfig:
    """
    Main entry point used by the pipeline.

    If domain_id is explicitly passed (e.g. from API or UI), use it directly.
    Otherwise auto-detect from raw resume text.

    Returns:
        A fully loaded DomainConfig object ready to use.
    """
    if domain_id:
        # Explicit override — trust the caller
        return get_domain_config(domain_id)

    detected_id = detect_domain(raw_text)
    return get_domain_config(detected_id)


# ── Internal helper ───────────────────────────────────────────────────────────

def _get_default_domain() -> str:
    """Returns the default domain_id from config.yaml."""
    from src.config import load_config
    config = load_config()
    return config.domains.default