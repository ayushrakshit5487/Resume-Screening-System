"""AI-Powered Resume Screening System — Streamlit Application.

Run with:
    streamlit run app.py

Features:
    1.  ATS Resume Match Score
    2.  Intelligent Resume Ranking System
    3.  AI Skill Extraction
    4.  Skill Gap Analysis
    5.  Job Role Recommendation
    6.  Resume Keyword Highlighting
    7.  Interactive Analytics Dashboard
    8.  Candidate Comparison System
    9.  Downloadable PDF Report
    10. Modern Streamlit UI
"""

import sys
import os
from pathlib import Path

# ── Path setup ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import streamlit as st

# ── Page config (MUST be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="AI Resume Screener",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Main background */
.main { background-color: #f0f2f6; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 60%, #0f3460 100%);
}
[data-testid="stSidebar"] * { color: #e0e0e0 !important; }
[data-testid="stSidebar"] .stRadio label { color: #ffffff !important; }

/* Metric cards */
[data-testid="metric-container"] {
    background: white;
    border: 1px solid #e0e0e0;
    border-radius: 10px;
    padding: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

/* Score badge */
.score-badge {
    display: inline-block;
    padding: 6px 18px;
    border-radius: 20px;
    font-weight: 700;
    font-size: 1.1rem;
    color: white;
}
.score-high   { background: #27ae60; }
.score-medium { background: #f39c12; }
.score-low    { background: #e74c3c; }

/* Section headers */
.section-header {
    font-size: 1.2rem;
    font-weight: 700;
    color: #1a1a2e;
    border-left: 4px solid #e94560;
    padding-left: 10px;
    margin: 16px 0 8px 0;
}

/* Skill chips */
.skill-chip {
    display: inline-block;
    background: #e8f4fd;
    color: #1a5276;
    border: 1px solid #aed6f1;
    border-radius: 12px;
    padding: 2px 10px;
    margin: 2px;
    font-size: 0.82rem;
}
.skill-chip-missing {
    background: #fdecea;
    color: #922b21;
    border-color: #f1948a;
}
.skill-chip-matched {
    background: #eafaf1;
    color: #1e8449;
    border-color: #82e0aa;
}

/* Rank card */
.rank-card {
    background: white;
    border-radius: 10px;
    padding: 14px 18px;
    margin: 8px 0;
    border-left: 5px solid #e94560;
    box-shadow: 0 2px 6px rgba(0,0,0,0.07);
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎯 AI Resume Screener")
    st.markdown("*NLP & Machine Learning*")
    st.divider()

    page = st.radio(
        "Navigation",
        [
            "🏠  Home",
            "📄  Single Resume Screen",
            "📊  Bulk Resume Ranking",
            "🔍  Skill Gap Analysis",
            "💡  Job Role Recommender",
            "📈  Analytics Dashboard",
            "⚖️  Candidate Comparison",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Built with Streamlit · TF-IDF · Cosine Similarity")
    st.caption("v2.0.0 · Industry Level")

# ── Shared job description input (persisted in session state) ─────────────────
if "job_description" not in st.session_state:
    st.session_state["job_description"] = ""
if "ranked_results" not in st.session_state:
    st.session_state["ranked_results"] = []

# ── Page routing ──────────────────────────────────────────────────────────────
if "Home" in page:
    exec(open("pages/home.py", encoding="utf-8").read())
elif "Single Resume" in page:
    exec(open("pages/screen_resume.py", encoding="utf-8").read())
elif "Bulk Resume" in page:
    exec(open("pages/bulk_ranking.py", encoding="utf-8").read())
elif "Skill Gap" in page:
    exec(open("pages/skill_gap.py", encoding="utf-8").read())
elif "Job Role" in page:
    exec(open("pages/job_recommender.py", encoding="utf-8").read())
elif "Analytics" in page:
    exec(open("pages/analytics_dashboard.py", encoding="utf-8").read())
elif "Comparison" in page:
    exec(open("pages/candidate_comparison.py", encoding="utf-8").read())
