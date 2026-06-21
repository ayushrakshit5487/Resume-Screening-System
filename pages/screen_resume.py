"""Single resume screening page — ATS score, skills, gap analysis, PDF report."""

import io
import streamlit as st
from src.parser import extract_text
from src.nlp_engine import (
    compute_ats_score, extract_skills, skill_gap_analysis,
    recommend_job_roles, highlight_keywords,
)
from src.report_generator import generate_pdf_report

st.title("📄 Single Resume Screening")
st.caption("Upload a resume and paste a job description to get an instant ATS match score.")
st.divider()

col_left, col_right = st.columns([1, 1], gap="large")

# ── Left: Inputs ──────────────────────────────────────────────────────────────
with col_left:
    st.markdown('<div class="section-header">📎 Upload Resume</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "PDF or DOCX (max 10 MB)",
        type=["pdf", "docx", "txt"],
        label_visibility="collapsed",
    )
    candidate_name = st.text_input("Candidate Name (optional)", placeholder="e.g. Jane Smith")

    st.markdown('<div class="section-header">🌐 Domain</div>', unsafe_allow_html=True)
    domain_choice = st.selectbox(
        "Select domain (or auto-detect from resume content)",
        options=["🔍 Auto-detect", "💻 Tech", "🏥 Healthcare", "💰 Finance", "⚖️ Legal"],
        index=0,
        help="Auto-detect analyses the resume text and picks the best domain automatically."
    )

    # Map display label to domain_id used by the pipeline
    DOMAIN_MAP = {
        "🔍 Auto-detect": None,
        "💻 Tech":        "tech",
        "🏥 Healthcare":  "healthcare",
        "💰 Finance":     "finance",
        "⚖️ Legal":       "legal",
    }
    selected_domain_id = DOMAIN_MAP[domain_choice]

    st.markdown('<div class="section-header">📋 Job Description</div>', unsafe_allow_html=True)
    jd_text = st.text_area(
        "Paste the full job description here",
        height=220,
        value=st.session_state.get("job_description", ""),
        placeholder="Paste job description here…",
        label_visibility="collapsed",
    )
    if jd_text:
        st.session_state["job_description"] = jd_text

    job_title  = st.text_input("Job Title (optional)", placeholder="e.g. Senior Python Engineer")
    analyze_btn = st.button("🚀 Analyze Resume", type="primary", use_container_width=True)

# ── Right: Results ────────────────────────────────────────────────────────────
with col_right:
    if analyze_btn:
        if not uploaded_file:
            st.error("Please upload a resume file.")
            st.stop()
        if not jd_text.strip():
            st.error("Please paste a job description.")
            st.stop()

        with st.spinner("Extracting text and computing ATS score…"):
            resume_text = extract_text(uploaded_file, uploaded_file.name)

        if not resume_text.strip():
            st.error("Could not extract text from the uploaded file. Try a different format.")
            st.stop()

        # ── Domain detection info ─────────────────────────────────────────────
        if selected_domain_id is None:
            from src.pipeline.domain_detector import detect_domain_with_confidence
            detected_domain, confidence = detect_domain_with_confidence(resume_text)
            st.info(
                f"🔍 Auto-detected domain: **{detected_domain.upper()}** "
                f"(confidence: {int(confidence * 100)}%)"
            )
            active_domain = detected_domain
        else:
            st.info(f"🌐 Using selected domain: **{selected_domain_id.upper()}**")
            active_domain = selected_domain_id

        # Store active domain in session for downstream use
        st.session_state["active_domain"] = active_domain

        # ── ATS Score ─────────────────────────────────────────────────────────
        ats_score = compute_ats_score(resume_text, jd_text)
        score_pct = int(ats_score * 100)
        color   = "score-high" if score_pct >= 70 else "score-medium" if score_pct >= 40 else "score-low"
        verdict = "Strong Match ✅" if score_pct >= 70 else "Moderate Match ⚠️" if score_pct >= 40 else "Weak Match ❌"

        st.markdown('<div class="section-header">🎯 ATS Match Score</div>', unsafe_allow_html=True)
        m1, m2, m3 = st.columns(3)
        m1.metric("ATS Score", f"{score_pct}%")
        m2.metric("Verdict", verdict.split()[0] + " " + verdict.split()[1])
        m3.metric("File", uploaded_file.name)

        st.progress(ats_score)
        st.markdown(
            f'<span class="score-badge {color}">{score_pct}% — {verdict}</span>',
            unsafe_allow_html=True,
        )
        st.divider()

        # ── Skill Extraction ──────────────────────────────────────────────────
        resume_skills = extract_skills(resume_text)
        jd_skills     = extract_skills(jd_text)
        gap           = skill_gap_analysis(resume_skills, jd_skills)

        st.markdown('<div class="section-header">🧠 Extracted Skills</div>', unsafe_allow_html=True)
        sc1, sc2 = st.columns(2)
        with sc1:
            st.caption(f"**Resume Skills ({len(resume_skills)})**")
            chips = " ".join(
                f'<span class="skill-chip">{s.title()}</span>' for s in resume_skills[:25]
            )
            st.markdown(chips or "_None detected_", unsafe_allow_html=True)
        with sc2:
            st.caption(f"**JD Required Skills ({len(jd_skills)})**")
            chips = " ".join(
                f'<span class="skill-chip">{s.title()}</span>' for s in jd_skills[:25]
            )
            st.markdown(chips or "_None detected_", unsafe_allow_html=True)

        st.divider()

        # ── Skill Gap ─────────────────────────────────────────────────────────
        st.markdown('<div class="section-header">🔍 Skill Gap Analysis</div>', unsafe_allow_html=True)
        gc1, gc2, gc3 = st.columns(3)
        with gc1:
            st.success(f"✅ Matched ({len(gap['matched'])})")
            st.markdown(
                " ".join(f'<span class="skill-chip-matched">{s.title()}</span>' for s in gap["matched"])
                or "_None_",
                unsafe_allow_html=True,
            )
        with gc2:
            st.error(f"❌ Missing ({len(gap['missing'])})")
            st.markdown(
                " ".join(f'<span class="skill-chip-missing">{s.title()}</span>' for s in gap["missing"])
                or "_None_",
                unsafe_allow_html=True,
            )
        with gc3:
            st.info(f"➕ Extra ({len(gap['extra'])})")
            st.markdown(
                " ".join(f'<span class="skill-chip">{s.title()}</span>' for s in gap["extra"][:15])
                or "_None_",
                unsafe_allow_html=True,
            )

        st.divider()

        # ── Keyword Highlighting ──────────────────────────────────────────────
        with st.expander("🔆 Resume with Keyword Highlights"):
            highlighted = highlight_keywords(
                resume_text[:3000],
                jd_skills + gap["matched"],
            )
            st.markdown(highlighted, unsafe_allow_html=True)

        # ── Job Role Recommendations ──────────────────────────────────────────
        st.markdown('<div class="section-header">💡 Recommended Job Roles</div>', unsafe_allow_html=True)
        roles = recommend_job_roles(resume_skills, top_n=5)
        for r in roles:
            bar_val = r["match_pct"] / 100
            rc1, rc2 = st.columns([3, 1])
            rc1.markdown(f"**{r['role']}**")
            rc2.markdown(f"`{r['match_pct']}%`")
            st.progress(bar_val)

        st.divider()

        # ── PDF Report Download ───────────────────────────────────────────────
        st.markdown('<div class="section-header">📥 Download Report</div>', unsafe_allow_html=True)
        pdf_bytes = generate_pdf_report(
            candidate_name=candidate_name or uploaded_file.name,
            ats_score=ats_score,
            matched_skills=gap["matched"],
            missing_skills=gap["missing"],
            extra_skills=gap["extra"],
            recommended_roles=roles,
            job_title=job_title or "Job Position",
        )
        if pdf_bytes:
            safe_name = (candidate_name or "candidate").replace(" ", "_").lower()
            st.download_button(
                label="📄 Download PDF Screening Report",
                data=pdf_bytes,
                file_name=f"screening_report_{safe_name}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        else:
            st.warning("PDF generation requires `reportlab`. Run: `pip install reportlab`")