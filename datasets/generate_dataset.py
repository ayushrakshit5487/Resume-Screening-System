"""Industry-grade dataset generator for the AI-Powered Resume Screening System.

Produces reproducible, richly varied, labeled resume-job matching datasets
for model training, evaluation, and validation.

Outputs:
    datasets/processed/training_data.json   — default 500 examples
    datasets/processed/test_data.json       — default 100 examples
    datasets/processed/validation_data.json — default 50 examples

Usage:
    python datasets/generate_dataset.py
    python datasets/generate_dataset.py --train-size 1000 --test-size 200 --val-size 100
    python datasets/generate_dataset.py --output-dir datasets/processed/ --seed 42
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# 1. JOB ROLE CATALOGUE  (12 roles)
# ---------------------------------------------------------------------------

JOB_ROLES: Dict[str, dict] = {
    "job-python-backend": {
        "title": "Senior Python Backend Engineer",
        "required_skills": ["Python", "Django", "FastAPI", "PostgreSQL", "Docker", "AWS", "REST API", "Redis"],
        "min_years": 4,
    },
    "job-data-scientist": {
        "title": "Data Scientist",
        "required_skills": ["Python", "Scikit-learn", "TensorFlow", "PyTorch", "Pandas", "NumPy", "SQL", "MLflow"],
        "min_years": 3,
    },
    "job-ml-engineer": {
        "title": "Machine Learning Engineer",
        "required_skills": ["Python", "PyTorch", "TensorFlow", "MLflow", "AWS", "Scikit-learn", "Docker"],
        "min_years": 3,
    },
    "job-devops-engineer": {
        "title": "DevOps / Platform Engineer",
        "required_skills": ["Kubernetes", "Docker", "Terraform", "AWS", "CI/CD", "Linux", "Ansible", "Jenkins"],
        "min_years": 3,
    },
    "job-frontend-engineer": {
        "title": "Senior Frontend Engineer",
        "required_skills": ["React", "TypeScript", "JavaScript", "CSS", "HTML", "Next.js", "Webpack"],
        "min_years": 3,
    },
    "job-fullstack-engineer": {
        "title": "Full Stack Engineer",
        "required_skills": ["Python", "React", "TypeScript", "PostgreSQL", "Docker", "AWS", "GraphQL"],
        "min_years": 3,
    },
    "job-data-engineer": {
        "title": "Data Engineer",
        "required_skills": ["Python", "Apache Spark", "Apache Kafka", "SQL", "AWS", "Airflow", "PostgreSQL"],
        "min_years": 3,
    },
    "job-android-developer": {
        "title": "Android Developer",
        "required_skills": ["Kotlin", "Java", "Android SDK", "REST API", "Git", "Firebase"],
        "min_years": 2,
    },
    "job-security-engineer": {
        "title": "Security Engineer",
        "required_skills": ["Python", "Linux", "AWS", "Penetration Testing", "SIEM", "Firewalls", "Bash"],
        "min_years": 4,
    },
    "job-cloud-architect": {
        "title": "Cloud Solutions Architect",
        "required_skills": ["AWS", "GCP", "Azure", "Terraform", "Kubernetes", "Docker", "System Design"],
        "min_years": 6,
    },
    "job-product-manager": {
        "title": "Technical Product Manager",
        "required_skills": ["Agile", "Scrum", "Jira", "Product Roadmap", "Stakeholder Management", "SQL"],
        "min_years": 4,
    },
    "job-qa-engineer": {
        "title": "QA / SDET Engineer",
        "required_skills": ["Python", "Selenium", "pytest", "CI/CD", "REST API", "Git", "Unit Testing"],
        "min_years": 2,
    },
}

# ---------------------------------------------------------------------------
# 2. RESUME PROFILE TEMPLATES  (20 profiles × multiple variants)
# ---------------------------------------------------------------------------

# Each template uses {years} as a placeholder for years of experience.
# Variants add realistic diversity (different companies, achievements, phrasing).

RESUME_PROFILES: Dict[str, List[str]] = {

    # ── Python Backend ──────────────────────────────────────────────────────
    "python-backend-senior": [
        (
            "Senior Python Backend Engineer with {years} years of experience building "
            "high-throughput REST APIs and microservices. Expert in Python, Django, FastAPI, "
            "PostgreSQL, Redis, Docker, and Kubernetes. Led a team of 6 engineers at a Series B "
            "fintech startup. Designed event-driven architectures using Apache Kafka. "
            "Proficient in AWS (EC2, RDS, Lambda, S3) and CI/CD with GitHub Actions. "
            "Strong advocate for TDD and clean code. B.Sc. Computer Science, MIT."
        ),
        (
            "Python backend engineer with {years} years of professional experience. "
            "Built and scaled REST APIs handling 50M+ daily requests using FastAPI and PostgreSQL. "
            "Deep expertise in Docker, Kubernetes, AWS, and infrastructure-as-code with Terraform. "
            "Contributed to open-source Python libraries. Mentored junior engineers. "
            "Experienced in system design, database optimization, and distributed systems."
        ),
        (
            "Experienced Python developer with {years} years specializing in backend systems. "
            "Proficient in Django REST Framework, FastAPI, Celery, Redis, and PostgreSQL. "
            "Deployed containerized services on AWS ECS and EKS. "
            "Implemented OAuth2 authentication, rate limiting, and API versioning. "
            "Strong background in agile development, code reviews, and technical documentation."
        ),
    ],
    "python-backend-mid": [
        (
            "Python developer with {years} years of experience in web backend development. "
            "Built REST APIs using Django and Flask. Familiar with PostgreSQL, Redis, and Docker. "
            "Some experience with AWS EC2 and S3. Comfortable with Git and basic CI/CD workflows. "
            "Working knowledge of unit testing with pytest."
        ),
        (
            "Backend software engineer with {years} years of experience. "
            "Developed Python microservices using FastAPI. Worked with PostgreSQL and MongoDB. "
            "Deployed applications on AWS using Docker Compose. "
            "Familiar with message queues (RabbitMQ) and REST API design principles."
        ),
    ],
    "python-backend-junior": [
        (
            "Junior Python developer with {years} year of experience. "
            "Built small web applications using Flask and SQLite. "
            "Basic knowledge of REST APIs and Git version control. "
            "Completed online courses in Python, Django, and SQL. "
            "Eager to learn and grow in a backend engineering role."
        ),
    ],

    # ── Data Scientist ──────────────────────────────────────────────────────
    "data-scientist-senior": [
        (
            "Senior Data Scientist with {years} years of experience in machine learning and "
            "statistical modeling. Proficient in Python, Pandas, NumPy, Scikit-learn, TensorFlow, "
            "and PyTorch. Published 4 peer-reviewed ML papers. Deployed production models on "
            "AWS SageMaker serving 10M+ predictions daily. Expert in NLP, computer vision, "
            "and time series forecasting. Uses MLflow for experiment tracking and model registry."
        ),
        (
            "Data scientist with {years} years of industry experience. "
            "Led ML initiatives at a top-10 e-commerce company, improving recommendation CTR by 18%. "
            "Skilled in Python, Scikit-learn, XGBoost, LightGBM, TensorFlow, and PyTorch. "
            "Strong background in A/B testing, feature engineering, and model interpretability (SHAP). "
            "Experience with Spark for large-scale data processing and SQL for data extraction."
        ),
    ],
    "data-scientist-mid": [
        (
            "Data scientist with {years} years of experience. "
            "Built classification and regression models using Scikit-learn and XGBoost. "
            "Proficient in Python, Pandas, NumPy, and SQL. "
            "Experience with Jupyter notebooks, data visualization (Matplotlib, Seaborn), "
            "and basic deep learning with TensorFlow. Familiar with AWS S3 and SageMaker."
        ),
    ],
    "data-scientist-junior": [
        (
            "Junior data analyst with {years} years of experience. "
            "Skilled in SQL, Excel, and Tableau for data visualization and reporting. "
            "Basic Python scripting for data cleaning using Pandas. "
            "No production ML model deployment experience. "
            "Completed a data science bootcamp covering statistics and machine learning fundamentals."
        ),
    ],

    # ── ML Engineer ─────────────────────────────────────────────────────────
    "ml-engineer-senior": [
        (
            "Machine Learning Engineer with {years} years of experience. "
            "Proficient in PyTorch, TensorFlow, Scikit-learn, and MLflow. "
            "Deployed production ML models on AWS SageMaker and GCP Vertex AI. "
            "Strong background in NLP (transformers, BERT, GPT fine-tuning), computer vision, "
            "and feature engineering. Experience with model optimization, quantization, and A/B testing. "
            "Built MLOps pipelines using Kubeflow and Airflow."
        ),
        (
            "Senior ML engineer with {years} years of experience building end-to-end ML systems. "
            "Expert in PyTorch, Hugging Face Transformers, and MLflow. "
            "Designed and deployed real-time inference APIs on Kubernetes. "
            "Led model monitoring and retraining pipelines. "
            "Strong Python skills and experience with distributed training on GPU clusters."
        ),
    ],
    "ml-engineer-mid": [
        (
            "ML engineer with {years} years of experience. "
            "Built and deployed machine learning models using Scikit-learn and TensorFlow. "
            "Familiar with MLflow for experiment tracking and model versioning. "
            "Experience with Python, Pandas, and basic AWS services (S3, EC2). "
            "Working knowledge of Docker for containerizing ML workloads."
        ),
    ],

    # ── DevOps ───────────────────────────────────────────────────────────────
    "devops-senior": [
        (
            "Senior DevOps Engineer with {years} years of experience. "
            "Expert in Kubernetes, Docker, Terraform, and Ansible. "
            "Managed CI/CD pipelines for 80+ microservices on AWS and GCP. "
            "Strong Linux administration skills. Implemented GitOps workflows with ArgoCD. "
            "Experience with Jenkins, GitHub Actions, Prometheus, Grafana, and ELK stack. "
            "Reduced deployment time by 60% through pipeline automation."
        ),
        (
            "Platform engineer with {years} years of experience in cloud infrastructure. "
            "Designed and maintained Kubernetes clusters on AWS EKS and GCP GKE. "
            "Proficient in Terraform, Helm, and infrastructure-as-code best practices. "
            "Built self-service developer platforms. Strong background in security hardening, "
            "cost optimization, and SRE practices (SLOs, error budgets, incident management)."
        ),
    ],
    "devops-mid": [
        (
            "DevOps engineer with {years} years of experience. "
            "Managed Docker-based deployments on AWS EC2 and ECS. "
            "Set up CI/CD pipelines using Jenkins and GitHub Actions. "
            "Familiar with Terraform for infrastructure provisioning and basic Kubernetes operations. "
            "Experience with Linux server administration and shell scripting."
        ),
    ],

    # ── Frontend ─────────────────────────────────────────────────────────────
    "frontend-senior": [
        (
            "Senior Frontend Engineer with {years} years of experience. "
            "Expert in React, TypeScript, Next.js, and modern CSS (Tailwind, CSS Modules). "
            "Built high-performance web applications with Core Web Vitals scores in the top 10%. "
            "Experience with Webpack, Vite, testing (Jest, Cypress), and accessibility (WCAG 2.1). "
            "Contributed to design systems and component libraries used by 20+ teams."
        ),
    ],
    "frontend-mid": [
        (
            "Frontend developer with {years} years of experience. "
            "Proficient in React, JavaScript, and TypeScript. "
            "Built responsive UIs using CSS and Tailwind. "
            "Familiar with Next.js, REST API integration, and basic testing with Jest. "
            "Experience with Git, code reviews, and agile workflows."
        ),
    ],

    # ── Full Stack ────────────────────────────────────────────────────────────
    "fullstack-senior": [
        (
            "Senior Full Stack Engineer with {years} years of experience. "
            "Proficient in Python (FastAPI, Django), React, TypeScript, PostgreSQL, and Docker. "
            "Built and deployed SaaS products on AWS from scratch. "
            "Experience with GraphQL, Redis, Celery, and microservices architecture. "
            "Strong background in system design, database optimization, and CI/CD."
        ),
    ],
    "fullstack-mid": [
        (
            "Full stack engineer with {years} years of experience. "
            "Proficient in Python (FastAPI), React, TypeScript, and PostgreSQL. "
            "Built and deployed web applications on AWS using Docker. "
            "Comfortable with REST APIs, GraphQL, and agile development workflows. "
            "Experience with Git, unit testing, and basic DevOps practices."
        ),
    ],

    # ── Data Engineer ─────────────────────────────────────────────────────────
    "data-engineer-senior": [
        (
            "Senior Data Engineer with {years} years of experience building large-scale data pipelines. "
            "Proficient in Apache Spark, Kafka, Airflow, and Python. "
            "Designed ETL pipelines processing 15TB+ daily on AWS and GCP. "
            "Strong SQL skills with PostgreSQL, BigQuery, and Redshift. "
            "Experience with dbt, Delta Lake, and real-time streaming architectures."
        ),
    ],

    # ── Android ───────────────────────────────────────────────────────────────
    "android-mid": [
        (
            "Android developer with {years} years of experience. "
            "Proficient in Kotlin and Java. Published 6 production Android apps with 500K+ downloads. "
            "Experience with Android SDK, Jetpack Compose, MVVM architecture, Retrofit, Room, and Firebase. "
            "Familiar with REST API integration, unit testing, and Google Play deployment."
        ),
    ],

    # ── Security ──────────────────────────────────────────────────────────────
    "security-engineer-senior": [
        (
            "Security Engineer with {years} years of experience in application and cloud security. "
            "Proficient in penetration testing, vulnerability assessment, and SIEM tools (Splunk, QRadar). "
            "Strong Linux and Python scripting skills. Experience with AWS security services "
            "(GuardDuty, Security Hub, IAM). Led SOC incident response and threat hunting. "
            "Certified: OSCP, AWS Security Specialty."
        ),
    ],

    # ── Cloud Architect ───────────────────────────────────────────────────────
    "cloud-architect-senior": [
        (
            "Cloud Solutions Architect with {years} years of experience. "
            "Designed multi-cloud architectures on AWS, GCP, and Azure for Fortune 500 clients. "
            "Expert in Terraform, Kubernetes, Docker, and serverless architectures. "
            "Led cloud migration projects saving $2M+ annually. "
            "AWS Certified Solutions Architect Professional. Strong system design background."
        ),
    ],

    # ── QA Engineer ───────────────────────────────────────────────────────────
    "qa-engineer-mid": [
        (
            "QA / SDET Engineer with {years} years of experience. "
            "Proficient in Python, Selenium, pytest, and REST API testing. "
            "Built automated test suites integrated into CI/CD pipelines (Jenkins, GitHub Actions). "
            "Experience with performance testing (Locust, JMeter) and test management tools (Jira, TestRail). "
            "Strong understanding of software testing methodologies and quality processes."
        ),
    ],

    # ── Irrelevant profiles ───────────────────────────────────────────────────
    "marketing-specialist": [
        (
            "Digital marketing specialist with {years} years of experience. "
            "Managed Google Ads, Facebook Ads, and SEO campaigns with $500K+ annual budgets. "
            "Proficient in HubSpot, Salesforce, Google Analytics, and content management systems. "
            "No programming or software engineering background."
        ),
    ],
    "accountant": [
        (
            "Certified Public Accountant (CPA) with {years} years of experience. "
            "Expert in financial reporting, GAAP, IFRS, tax preparation, and audit compliance. "
            "Proficient in QuickBooks, SAP, and Excel. No software engineering experience."
        ),
    ],
    "graphic-designer": [
        (
            "Graphic designer with {years} years of experience in brand identity and UI/UX design. "
            "Expert in Adobe Photoshop, Illustrator, InDesign, and Figma. "
            "Created visual assets for 50+ brands. No cloud, infrastructure, or programming experience."
        ),
    ],
    "hr-manager": [
        (
            "HR Manager with {years} years of experience in talent acquisition, onboarding, "
            "performance management, and employee relations. "
            "Proficient in Workday, BambooHR, and LinkedIn Recruiter. "
            "No technical or software engineering background."
        ),
    ],
}

# ---------------------------------------------------------------------------
# 3. RELEVANCE MATRIX  (profile × job_role → label)
# ---------------------------------------------------------------------------
# Labels follow a 4-tier scale:
#   1.0 = perfect match   0.7-0.8 = strong   0.4-0.6 = partial   0.0-0.2 = no match

RELEVANCE_MATRIX: Dict[Tuple[str, str], float] = {
    # ── job-python-backend ──────────────────────────────────────────────────
    ("python-backend-senior",   "job-python-backend"): 1.0,
    ("python-backend-mid",      "job-python-backend"): 0.75,
    ("python-backend-junior",   "job-python-backend"): 0.35,
    ("fullstack-senior",        "job-python-backend"): 0.70,
    ("fullstack-mid",           "job-python-backend"): 0.50,
    ("data-scientist-senior",   "job-python-backend"): 0.25,
    ("ml-engineer-senior",      "job-python-backend"): 0.30,
    ("devops-senior",           "job-python-backend"): 0.20,
    ("qa-engineer-mid",         "job-python-backend"): 0.20,
    ("frontend-senior",         "job-python-backend"): 0.10,
    ("marketing-specialist",    "job-python-backend"): 0.0,
    ("accountant",              "job-python-backend"): 0.0,
    ("graphic-designer",        "job-python-backend"): 0.0,
    ("hr-manager",              "job-python-backend"): 0.0,

    # ── job-data-scientist ──────────────────────────────────────────────────
    ("data-scientist-senior",   "job-data-scientist"): 1.0,
    ("data-scientist-mid",      "job-data-scientist"): 0.75,
    ("data-scientist-junior",   "job-data-scientist"): 0.35,
    ("ml-engineer-senior",      "job-data-scientist"): 0.80,
    ("ml-engineer-mid",         "job-data-scientist"): 0.55,
    ("data-engineer-senior",    "job-data-scientist"): 0.40,
    ("python-backend-senior",   "job-data-scientist"): 0.20,
    ("devops-senior",           "job-data-scientist"): 0.10,
    ("accountant",              "job-data-scientist"): 0.0,
    ("marketing-specialist",    "job-data-scientist"): 0.0,
    ("hr-manager",              "job-data-scientist"): 0.0,

    # ── job-ml-engineer ─────────────────────────────────────────────────────
    ("ml-engineer-senior",      "job-ml-engineer"): 1.0,
    ("ml-engineer-mid",         "job-ml-engineer"): 0.75,
    ("data-scientist-senior",   "job-ml-engineer"): 0.80,
    ("data-scientist-mid",      "job-ml-engineer"): 0.50,
    ("python-backend-senior",   "job-ml-engineer"): 0.30,
    ("data-engineer-senior",    "job-ml-engineer"): 0.30,
    ("devops-senior",           "job-ml-engineer"): 0.15,
    ("marketing-specialist",    "job-ml-engineer"): 0.0,
    ("accountant",              "job-ml-engineer"): 0.0,

    # ── job-devops-engineer ─────────────────────────────────────────────────
    ("devops-senior",           "job-devops-engineer"): 1.0,
    ("devops-mid",              "job-devops-engineer"): 0.75,
    ("cloud-architect-senior",  "job-devops-engineer"): 0.70,
    ("python-backend-senior",   "job-devops-engineer"): 0.35,
    ("fullstack-senior",        "job-devops-engineer"): 0.25,
    ("ml-engineer-senior",      "job-devops-engineer"): 0.20,
    ("security-engineer-senior","job-devops-engineer"): 0.40,
    ("graphic-designer",        "job-devops-engineer"): 0.0,
    ("hr-manager",              "job-devops-engineer"): 0.0,
    ("accountant",              "job-devops-engineer"): 0.0,

    # ── job-frontend-engineer ───────────────────────────────────────────────
    ("frontend-senior",         "job-frontend-engineer"): 1.0,
    ("frontend-mid",            "job-frontend-engineer"): 0.75,
    ("fullstack-senior",        "job-frontend-engineer"): 0.65,
    ("fullstack-mid",           "job-frontend-engineer"): 0.50,
    ("python-backend-senior",   "job-frontend-engineer"): 0.15,
    ("android-mid",             "job-frontend-engineer"): 0.20,
    ("graphic-designer",        "job-frontend-engineer"): 0.10,
    ("marketing-specialist",    "job-frontend-engineer"): 0.0,
    ("accountant",              "job-frontend-engineer"): 0.0,

    # ── job-fullstack-engineer ──────────────────────────────────────────────
    ("fullstack-senior",        "job-fullstack-engineer"): 1.0,
    ("fullstack-mid",           "job-fullstack-engineer"): 0.80,
    ("python-backend-senior",   "job-fullstack-engineer"): 0.65,
    ("frontend-senior",         "job-fullstack-engineer"): 0.55,
    ("frontend-mid",            "job-fullstack-engineer"): 0.40,
    ("python-backend-mid",      "job-fullstack-engineer"): 0.45,
    ("android-mid",             "job-fullstack-engineer"): 0.20,
    ("devops-senior",           "job-fullstack-engineer"): 0.15,
    ("hr-manager",              "job-fullstack-engineer"): 0.0,
    ("accountant",              "job-fullstack-engineer"): 0.0,

    # ── job-data-engineer ───────────────────────────────────────────────────
    ("data-engineer-senior",    "job-data-engineer"): 1.0,
    ("data-scientist-senior",   "job-data-engineer"): 0.55,
    ("data-scientist-mid",      "job-data-engineer"): 0.40,
    ("python-backend-senior",   "job-data-engineer"): 0.45,
    ("devops-senior",           "job-data-engineer"): 0.30,
    ("ml-engineer-senior",      "job-data-engineer"): 0.35,
    ("marketing-specialist",    "job-data-engineer"): 0.0,
    ("accountant",              "job-data-engineer"): 0.0,

    # ── job-android-developer ───────────────────────────────────────────────
    ("android-mid",             "job-android-developer"): 1.0,
    ("fullstack-mid",           "job-android-developer"): 0.30,
    ("fullstack-senior",        "job-android-developer"): 0.25,
    ("frontend-senior",         "job-android-developer"): 0.20,
    ("python-backend-senior",   "job-android-developer"): 0.10,
    ("devops-senior",           "job-android-developer"): 0.05,
    ("accountant",              "job-android-developer"): 0.0,
    ("hr-manager",              "job-android-developer"): 0.0,

    # ── job-security-engineer ───────────────────────────────────────────────
    ("security-engineer-senior","job-security-engineer"): 1.0,
    ("devops-senior",           "job-security-engineer"): 0.50,
    ("cloud-architect-senior",  "job-security-engineer"): 0.45,
    ("python-backend-senior",   "job-security-engineer"): 0.25,
    ("ml-engineer-senior",      "job-security-engineer"): 0.10,
    ("marketing-specialist",    "job-security-engineer"): 0.0,
    ("accountant",              "job-security-engineer"): 0.0,

    # ── job-cloud-architect ─────────────────────────────────────────────────
    ("cloud-architect-senior",  "job-cloud-architect"): 1.0,
    ("devops-senior",           "job-cloud-architect"): 0.75,
    ("devops-mid",              "job-cloud-architect"): 0.45,
    ("python-backend-senior",   "job-cloud-architect"): 0.30,
    ("security-engineer-senior","job-cloud-architect"): 0.40,
    ("data-engineer-senior",    "job-cloud-architect"): 0.30,
    ("marketing-specialist",    "job-cloud-architect"): 0.0,
    ("accountant",              "job-cloud-architect"): 0.0,
    ("hr-manager",              "job-cloud-architect"): 0.0,

    # ── job-product-manager ─────────────────────────────────────────────────
    ("python-backend-senior",   "job-product-manager"): 0.35,
    ("fullstack-senior",        "job-product-manager"): 0.30,
    ("data-scientist-senior",   "job-product-manager"): 0.25,
    ("ml-engineer-senior",      "job-product-manager"): 0.20,
    ("marketing-specialist",    "job-product-manager"): 0.30,
    ("hr-manager",              "job-product-manager"): 0.20,
    ("accountant",              "job-product-manager"): 0.05,
    ("graphic-designer",        "job-product-manager"): 0.05,

    # ── job-qa-engineer ─────────────────────────────────────────────────────
    ("qa-engineer-mid",         "job-qa-engineer"): 1.0,
    ("python-backend-senior",   "job-qa-engineer"): 0.45,
    ("python-backend-mid",      "job-qa-engineer"): 0.40,
    ("fullstack-mid",           "job-qa-engineer"): 0.35,
    ("devops-mid",              "job-qa-engineer"): 0.30,
    ("data-scientist-mid",      "job-qa-engineer"): 0.20,
    ("marketing-specialist",    "job-qa-engineer"): 0.0,
    ("accountant",              "job-qa-engineer"): 0.0,
    ("hr-manager",              "job-qa-engineer"): 0.0,
}

# ---------------------------------------------------------------------------
# 4. GENERATION ENGINE
# ---------------------------------------------------------------------------

def _label_tier(label: float) -> str:
    if label >= 0.7:
        return "high"
    elif label >= 0.35:
        return "medium"
    return "low"


def _render(profile: str, years: int) -> str:
    """Pick a random variant for the profile and fill in {years}."""
    variants = RESUME_PROFILES[profile]
    template = random.choice(variants)
    return template.format(years=years)


def _build_weighted_pairs() -> List[Tuple[str, str, float]]:
    """Return all (profile, job_id, label) triples from the relevance matrix."""
    return [(p, j, lbl) for (p, j), lbl in RELEVANCE_MATRIX.items()]


def generate_split(
    n: int,
    seed: int,
    enforce_balance: bool = True,
) -> List[dict]:
    """Generate n labeled examples with balanced label-tier distribution.

    Args:
        n: Number of examples to generate.
        seed: Random seed for reproducibility.
        enforce_balance: If True, ensure roughly equal high/medium/low tiers.

    Returns:
        List of example dicts with resume_text, job_role_id, relevance_label.
    """
    random.seed(seed)
    all_pairs = _build_weighted_pairs()

    if enforce_balance:
        high   = [(p, j, l) for p, j, l in all_pairs if l >= 0.7]
        medium = [(p, j, l) for p, j, l in all_pairs if 0.35 <= l < 0.7]
        low    = [(p, j, l) for p, j, l in all_pairs if l < 0.35]

        per_tier = n // 3
        remainder = n - per_tier * 3

        pool: List[Tuple[str, str, float]] = []
        pool += random.choices(high,   k=per_tier + remainder)
        pool += random.choices(medium, k=per_tier)
        pool += random.choices(low,    k=per_tier)
        random.shuffle(pool)
    else:
        pool = random.choices(all_pairs, k=n)

    examples = []
    for profile, job_id, label in pool:
        years = random.randint(1, 12)
        resume_text = _render(profile, years)
        # Add ±0.05 jitter to labels (except 0.0 and 1.0) for realism
        jittered = label
        if 0.0 < label < 1.0:
            jittered = round(min(1.0, max(0.0, label + random.uniform(-0.05, 0.05))), 2)
        examples.append({
            "resume_text": resume_text,
            "job_role_id": job_id,
            "relevance_label": jittered,
        })

    return examples


def _compute_stats(examples: List[dict]) -> dict:
    """Compute label distribution and job role coverage statistics."""
    tiers = Counter(_label_tier(e["relevance_label"]) for e in examples)
    total = len(examples)
    job_counts = Counter(e["job_role_id"] for e in examples)
    return {
        "num_examples": total,
        "num_job_roles": len(job_counts),
        "label_distribution": {
            "high":   round(tiers["high"]   / total, 3),
            "medium": round(tiers["medium"] / total, 3),
            "low":    round(tiers["low"]    / total, 3),
        },
        "job_role_counts": dict(sorted(job_counts.items())),
    }


def write_dataset(examples: List[dict], path: Path, source: str, version: str) -> None:
    """Serialize examples to a JSON dataset file."""
    stats = _compute_stats(examples)
    dataset = {
        "metadata": {
            "source": source,
            "version": version,
            "created_at": str(date.today()),
            "description": (
                f"Resume-job matching dataset with {stats['num_examples']} labeled examples "
                f"across {stats['num_job_roles']} job roles. "
                f"Label distribution — high: {stats['label_distribution']['high']}, "
                f"medium: {stats['label_distribution']['medium']}, "
                f"low: {stats['label_distribution']['low']}."
            ),
            **stats,
        },
        "examples": examples,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 5. CLI ENTRY POINT
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate industry-grade resume-job matching datasets.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--train-size", type=int, default=500,
                        help="Number of training examples")
    parser.add_argument("--test-size",  type=int, default=100,
                        help="Number of test examples")
    parser.add_argument("--val-size",   type=int, default=50,
                        help="Number of validation examples")
    parser.add_argument("--output-dir", type=str, default="datasets/processed/",
                        help="Output directory for generated datasets")
    parser.add_argument("--seed",       type=int, default=42,
                        help="Base random seed (test uses seed+1, val uses seed+2)")
    parser.add_argument("--version",    type=str, default="2.0",
                        help="Dataset version tag")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)

    splits = [
        ("training_data.json",   args.train_size, args.seed,     True),
        ("test_data.json",       args.test_size,  args.seed + 1, False),
        ("validation_data.json", args.val_size,   args.seed + 2, False),
    ]

    for filename, size, seed, balance in splits:
        examples = generate_split(size, seed=seed, enforce_balance=balance)
        path = out_dir / filename
        write_dataset(examples, path, source="synthetic-generator-v2", version=args.version)
        stats = _compute_stats(examples)
        print(
            f"  {filename:<28} {size:>5} examples  "
            f"high={stats['label_distribution']['high']:.2f}  "
            f"med={stats['label_distribution']['medium']:.2f}  "
            f"low={stats['label_distribution']['low']:.2f}  "
            f"→ {path}"
        )

    print("\nDone. All datasets written to:", out_dir.resolve())


if __name__ == "__main__":
    main()
