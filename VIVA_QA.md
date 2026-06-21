# Viva Questions & Answers
## AI-Powered Resume Screening System

---

**Q1. What is an ATS (Applicant Tracking System) and how does your system simulate it?**

An ATS is software used by recruiters to filter resumes based on keyword and skill matches with a job description. Our system simulates ATS scoring by applying **TF-IDF vectorization** to both the resume and job description, then computing **cosine similarity** between the resulting vectors. A score of 1.0 means perfect textual overlap; 0.0 means no overlap.

---

**Q2. Why did you choose TF-IDF + Cosine Similarity over other approaches?**

TF-IDF is interpretable, fast, and requires no training data or GPU. It weights terms by their importance (high frequency in document, low frequency across corpus), making it ideal for matching domain-specific keywords. Cosine similarity measures the angle between vectors, making it length-invariant — a short resume and a long one are compared fairly. Together they replicate how real ATS systems work.

---

**Q3. What is TF-IDF and how is it computed?**

- **TF (Term Frequency):** How often a term appears in a document.
- **IDF (Inverse Document Frequency):** log(N / df) — penalizes terms that appear in many documents (common words).
- **TF-IDF = TF × IDF** — high score means the term is important to this specific document.

We use `sklearn.feature_extraction.text.TfidfVectorizer` with `ngram_range=(1,2)` to capture both single words and two-word phrases.

---

**Q4. How does cosine similarity work?**

Cosine similarity = (A · B) / (||A|| × ||B||). It measures the cosine of the angle between two vectors. A value of 1.0 means identical direction (perfect match); 0.0 means orthogonal (no overlap). It is preferred over Euclidean distance because it is not affected by document length.

---

**Q5. How do you extract skills from a resume?**

We use a **phrase-matching approach** against a curated skills taxonomy (60+ skills). For single-word skills, we use regex word-boundary matching (`\bpython\b`). For multi-word skills (e.g., "machine learning"), we use substring matching on lowercased text. This avoids false positives like matching "java" inside "javascript".

---

**Q6. What is Skill Gap Analysis?**

Skill Gap Analysis computes the set difference between:
- **Matched skills:** resume_skills ∩ jd_skills
- **Missing skills:** jd_skills − resume_skills (what the candidate lacks)
- **Extra skills:** resume_skills − jd_skills (additional strengths)

This helps recruiters quickly see what training a candidate needs.

---

**Q7. How does the Job Role Recommender work?**

We maintain a dictionary of 12 job role profiles, each with a list of required skills. For each role, we compute the Jaccard-like overlap: `|candidate_skills ∩ role_skills| / |role_skills|`. Roles are ranked by this percentage. This is a rule-based recommender — no ML training required.

---

**Q8. How do you handle PDF text extraction?**

We use **pdfplumber** as the primary extractor (better layout preservation, handles tables) with **PyPDF2** as a fallback. For DOCX files we use **python-docx**, iterating over paragraphs and table cells. For TXT files we use Python's built-in `open()` with UTF-8 encoding.

---

**Q9. What NLP preprocessing steps do you apply?**

1. Lowercase conversion
2. URL, email, phone number removal (regex)
3. Special character removal
4. Whitespace normalization
5. NLTK stopword removal
6. WordNet lemmatization (reduces words to base form)

---

**Q10. How is the PDF report generated?**

We use **ReportLab** to programmatically build a PDF with: candidate info table, ATS score with color-coded verdict, skill analysis sections (matched/missing/extra), and a recommended roles table. The PDF is returned as bytes and offered as a Streamlit `download_button`.

---

**Q11. What is the difference between stemming and lemmatization? Which did you use?**

- **Stemming:** Crude rule-based truncation (e.g., "running" → "run", "studies" → "studi"). Fast but can produce non-words.
- **Lemmatization:** Dictionary-based reduction to the canonical form (e.g., "running" → "run", "studies" → "study"). Slower but accurate.

We use **lemmatization** (NLTK WordNetLemmatizer) for better quality text normalization.

---

**Q12. How would you scale this system to handle 10,000 resumes?**

- Replace TF-IDF with **sentence-transformers** (BERT embeddings) for semantic matching
- Use **FAISS** for approximate nearest-neighbor search over embeddings
- Add a **job queue** (Celery + Redis) for async batch processing
- Store results in **PostgreSQL** instead of in-memory session state
- Deploy on **Kubernetes** with horizontal pod autoscaling

---

## LinkedIn Project Post

```
🚀 Excited to share my latest project: AI-Powered Resume Screening System!

Built a complete end-to-end NLP & ML system that:
✅ Extracts text from PDF/DOCX resumes using pdfplumber & python-docx
✅ Calculates ATS match scores using TF-IDF + Cosine Similarity
✅ Performs AI skill extraction against a 60+ skill taxonomy
✅ Identifies skill gaps between candidates and job requirements
✅ Ranks multiple candidates intelligently
✅ Recommends best-fit job roles based on skill profiles
✅ Generates downloadable PDF screening reports
✅ Interactive analytics dashboard with Plotly visualizations

Tech Stack: Python · Streamlit · Scikit-learn · NLTK · Pandas · Plotly · ReportLab

🔗 GitHub: [your-link]
🌐 Live Demo: [your-streamlit-link]

#MachineLearning #NLP #Python #Streamlit #DataScience #AI #ResumeScreening
```

---

## Resume Bullet Points

- Built an **AI-powered Resume Screening System** using Python, Streamlit, TF-IDF vectorization, and cosine similarity, achieving automated ATS scoring for candidate-job matching
- Implemented **NLP preprocessing pipeline** (NLTK tokenization, stopword removal, lemmatization) and skill extraction against a 60+ skill taxonomy using regex phrase matching
- Developed **bulk resume ranking system** processing multiple PDF/DOCX resumes concurrently with intelligent candidate comparison and skill gap analysis
- Created **interactive analytics dashboard** using Plotly with score distributions, radar charts, and tier-based candidate segmentation
- Integrated **ReportLab PDF report generation** for downloadable candidate screening reports with ATS scores, skill analysis, and role recommendations
- Deployed on **Streamlit Cloud** with modular, production-ready code architecture following clean code principles
