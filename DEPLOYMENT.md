# Deployment Guide — AI-Powered Resume Screening System

## Local Setup

```bash
# 1. Clone the repository
git clone https://github.com/your-username/resume-screening-system.git
cd resume-screening-system

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download NLTK data (one-time)
python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('wordnet')"

# 5. Download spaCy model (one-time)
python -m spacy download en_core_web_sm

# 6. Run the app
streamlit run app.py
```

Open: http://localhost:8501

---

## Streamlit Cloud Deployment

1. Push the project to a public GitHub repository.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **New app** → select your repo → set **Main file path** to `app.py`.
4. Add a `packages.txt` file in the root with:
   ```
   python3-dev
   ```
5. Click **Deploy**. Streamlit Cloud installs `requirements.txt` automatically.

> **Note:** Add NLTK downloads to a `setup.py` or use `nltk.download()` calls
> inside the app (already handled in `src/nlp_engine.py`).

---

## Docker Deployment

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY . .

RUN pip install --no-cache-dir -r requirements.txt
RUN python -m spacy download en_core_web_sm
RUN python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('wordnet')"

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

```bash
docker build -t resume-screener .
docker run -p 8501:8501 resume-screener
```

---

## GitHub Setup

```bash
git init
git add .
git commit -m "feat: AI-Powered Resume Screening System v2.0"
git branch -M main
git remote add origin https://github.com/your-username/resume-screening-system.git
git push -u origin main
```

Add a `.gitignore`:
```
__pycache__/
*.pyc
.venv/
data/resumes/
data/jobs.db
data/faiss.index
models/
*.egg-info/
```
