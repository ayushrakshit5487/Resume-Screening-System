"""Bulk resume ranking page — upload multiple resumes and rank by ATS score."""

import streamlit as st
import pandas as pd
from src.parser import extract_text
from src.nlp_engine import rank_resumes, extract_skills

st.title("📊 Bulk Resume Ranking")
st.caption("Upload multiple resumes and rank all candidates against a single job description.")
st.divider()

# ── Job Description ───────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📋 Job Description</div>', unsafe_allow_html=True)
jd_text = st.text_area(
    "Paste the job description",
    height=160,
    value=st.session_state.get("job_description", ""),
    placeholder="Paste the full job description here…",
    label_visibility="collapsed",
)
if jd_text:
    st.session_state["job_description"] = jd_text

# ── Upload Multiple Resumes ───────────────────────────────────────────────────
st.markdown('<div class="section-header">📎 Upload Resumes</div>', unsafe_allow_html=True)
uploaded_files = st.file_uploader(
    "Upload multiple resumes (PDF, DOCX, TXT)",
    type=["pdf", "docx", "txt"],
    accept_multiple_files=True,
    label_visibility="collapsed",
)

rank_btn = st.button("🏆 Rank All Candidates", type="primary", use_container_width=True)

if rank_btn:
    if not uploaded_files:
        st.error("Please upload at least one resume.")
        st.stop()
    if not jd_text.strip():
        st.error("Please paste a job description.")
        st.stop()

    resumes = []
    with st.spinner(f"Extracting text from {len(uploaded_files)} resume(s)…"):
        for f in uploaded_files:
            text = extract_text(f, f.name)
            if text.strip():
                resumes.append({"name": f.name, "text": text})
            else:
                st.warning(f"⚠️ Could not extract text from `{f.name}` — skipped.")

    if not resumes:
        st.error("No readable resumes found.")
        st.stop()

    with st.spinner("Computing ATS scores and ranking…"):
        ranked = rank_resumes(resumes, jd_text)

    st.session_state["ranked_results"] = ranked
    st.success(f"✅ Ranked {len(ranked)} candidates successfully!")
    st.divider()

    # ── Results Table ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🏆 Ranking Results</div>', unsafe_allow_html=True)

    df = pd.DataFrame([
        {
            "Rank":      r["rank"],
            "Candidate": r["name"],
            "ATS Score": f"{int(r['ats_score'] * 100)}%",
            "Score":     r["ats_score"],
            "Verdict":   "Strong ✅" if r["ats_score"] >= 0.7
                         else "Moderate ⚠️" if r["ats_score"] >= 0.4
                         else "Weak ❌",
        }
        for r in ranked
    ])

    # Styled display
    for r in ranked:
        score_pct = int(r["ats_score"] * 100)
        color = "#27ae60" if score_pct >= 70 else "#f39c12" if score_pct >= 40 else "#e74c3c"
        verdict = "Strong Match ✅" if score_pct >= 70 else "Moderate Match ⚠️" if score_pct >= 40 else "Weak Match ❌"

        with st.container():
            st.markdown(
                f"""<div class="rank-card">
                <b>#{r['rank']} — {r['name']}</b>
                &nbsp;&nbsp;
                <span style="color:{color};font-weight:700;font-size:1.1rem">{score_pct}%</span>
                &nbsp;·&nbsp; {verdict}
                </div>""",
                unsafe_allow_html=True,
            )
            st.progress(r["ats_score"])

    st.divider()

    # ── Download CSV ──────────────────────────────────────────────────────────
    csv_df = df[["Rank", "Candidate", "ATS Score", "Verdict"]]
    st.download_button(
        "📥 Download Rankings as CSV",
        data=csv_df.to_csv(index=False).encode("utf-8"),
        file_name="resume_rankings.csv",
        mime="text/csv",
        use_container_width=True,
    )

elif st.session_state.get("ranked_results"):
    st.info("Previous ranking results are available. Re-upload to refresh.")
