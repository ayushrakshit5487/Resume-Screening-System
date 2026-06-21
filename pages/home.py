"""Home page — project overview and quick start."""

import streamlit as st

st.title("🎯 AI-Powered Resume Screening System")
st.markdown(
    "**NLP & Machine Learning** powered platform that analyzes resumes, "
    "calculates ATS match scores, and ranks candidates intelligently."
)
st.divider()

# ── Feature cards ─────────────────────────────────────────────────────────────
st.subheader("✨ Key Features")
c1, c2, c3, c4, c5 = st.columns(5)
c1.success("**ATS Score**\n\nTF-IDF + Cosine Similarity match scoring")
c2.info("**Skill Extraction**\n\nAI-powered skill detection from resumes")
c3.warning("**Skill Gap**\n\nIdentify missing skills vs job requirements")
c4.success("**Bulk Ranking**\n\nRank multiple candidates simultaneously")
c5.info("**PDF Report**\n\nDownloadable screening report per candidate")

st.divider()

# ── How it works ──────────────────────────────────────────────────────────────
st.subheader("🔄 How It Works")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown("""
    **Step 1 — Upload**
    Upload resume(s) in PDF or DOCX format
    """)
with col2:
    st.markdown("""
    **Step 2 — Parse**
    Extract text using pdfplumber / python-docx
    """)
with col3:
    st.markdown("""
    **Step 3 — Analyze**
    TF-IDF vectorization + cosine similarity scoring
    """)
with col4:
    st.markdown("""
    **Step 4 — Results**
    ATS score, skill gap, recommendations & PDF report
    """)

st.divider()

# ── Tech stack ────────────────────────────────────────────────────────────────
st.subheader("🛠️ Tech Stack")
tc1, tc2, tc3, tc4 = st.columns(4)
tc1.markdown("**NLP & ML**\n- Scikit-learn\n- NLTK\n- TF-IDF\n- Cosine Similarity")
tc2.markdown("**Parsing**\n- pdfplumber\n- PyPDF2\n- python-docx")
tc3.markdown("**Visualization**\n- Plotly\n- Streamlit Charts")
tc4.markdown("**Backend**\n- Python 3.10+\n- Pandas\n- NumPy\n- ReportLab")

st.divider()

# ── Quick start ───────────────────────────────────────────────────────────────
st.subheader("🚀 Quick Start")
st.markdown("""
1. Navigate to **📄 Single Resume Screen** to analyze one resume against a job description
2. Use **📊 Bulk Resume Ranking** to rank multiple candidates at once
3. Explore **🔍 Skill Gap Analysis** to see what skills a candidate is missing
4. Check **💡 Job Role Recommender** for best-fit role suggestions
5. Visit **📈 Analytics Dashboard** for visual insights
6. Use **⚖️ Candidate Comparison** to compare two candidates side-by-side
""")

st.info("💡 **Tip:** Paste a detailed job description for more accurate ATS scoring.")
