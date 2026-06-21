# Datasets

This directory contains all datasets used by the AI-Powered Resume Screening System for model training, evaluation, and validation.

## Directory Structure

```
datasets/
├── raw/                        # Source data before any processing
│   ├── resumes/                # Raw resume text files (.txt) for pipeline testing
│   └── job_descriptions/       # Raw job description text files
├── processed/                  # Datasets ready for model consumption
│   ├── training_data.json      # Labeled training set  (≥500 examples)
│   ├── test_data.json          # Held-out test set     (≥100 examples)
│   └── validation_data.json    # Validation set        (≥50 examples)
├── schemas/
│   └── dataset_schema.json     # JSON Schema for dataset format validation
├── generate_dataset.py         # Reproducible dataset generation script
└── README.md                   # This file
```

## Dataset Format

All processed datasets follow this JSON schema:

```json
{
  "metadata": {
    "source": "string",
    "version": "string",
    "created_at": "YYYY-MM-DD",
    "description": "string",
    "num_examples": 500,
    "num_job_roles": 12,
    "label_distribution": { "high": 0.33, "medium": 0.34, "low": 0.33 }
  },
  "examples": [
    {
      "resume_text": "Full resume text as a single string...",
      "job_role_id": "job-python-backend",
      "relevance_label": 0.9
    }
  ]
}
```

### Field Definitions

| Field | Type | Description |
|---|---|---|
| `resume_text` | `string` | Full resume text (cleaned or raw) |
| `job_role_id` | `string` | Identifier matching a job role in the system |
| `relevance_label` | `float [0.0–1.0]` | Human-annotated relevance score |

### Relevance Label Scale

| Range | Meaning |
|---|---|
| `0.9 – 1.0` | Strong match — candidate is highly qualified |
| `0.6 – 0.8` | Moderate match — candidate meets most requirements |
| `0.3 – 0.5` | Weak match — candidate meets some requirements |
| `0.0 – 0.2` | No match — candidate is unqualified for this role |

## Generating Datasets

Run the generator script to produce all three splits:

```bash
# Default: 500 train / 100 test / 50 validation
python datasets/generate_dataset.py

# Custom sizes
python datasets/generate_dataset.py --train-size 1000 --test-size 200 --val-size 100

# Specific output directory
python datasets/generate_dataset.py --output-dir datasets/processed/
```

## Job Role Coverage

The datasets cover 12 job roles across the tech industry:

| Job Role ID | Title |
|---|---|
| `job-python-backend` | Senior Python Backend Engineer |
| `job-data-scientist` | Data Scientist |
| `job-ml-engineer` | Machine Learning Engineer |
| `job-devops-engineer` | DevOps / Platform Engineer |
| `job-frontend-engineer` | Senior Frontend Engineer |
| `job-fullstack-engineer` | Full Stack Engineer |
| `job-data-engineer` | Data Engineer |
| `job-android-developer` | Android Developer |
| `job-security-engineer` | Security Engineer |
| `job-cloud-architect` | Cloud Solutions Architect |
| `job-product-manager` | Technical Product Manager |
| `job-qa-engineer` | QA / SDET Engineer |

## Resume Profile Coverage

18 distinct resume profiles are used, ranging from highly relevant to completely irrelevant for each role:

- `python-backend-senior`, `python-backend-mid`, `python-backend-junior`
- `data-scientist-senior`, `data-scientist-mid`, `data-scientist-junior`
- `ml-engineer-senior`, `ml-engineer-mid`
- `devops-senior`, `devops-mid`
- `frontend-senior`, `frontend-mid`
- `fullstack-senior`, `fullstack-mid`
- `data-engineer-senior`
- `android-mid`
- `marketing-specialist`, `accountant`, `graphic-designer`, `hr-manager`

## Data Quality Notes

- All resume texts are synthetic but modeled on real-world resume patterns
- Relevance labels are deterministic (same seed → same dataset)
- Label distribution is balanced across high/medium/low relevance tiers
- Each job role has at least 5 positive examples (label ≥ 0.7) in the training set
- Negative examples (label ≤ 0.1) represent 30% of the training set
