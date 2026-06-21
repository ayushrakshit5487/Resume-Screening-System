"""Candidate Comparison page — compare two candidates side-by-side."""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from src.parser import extract_text
from src.nlp_engine import (
    compute_ats_score, extract_skills, skill_gap_analysis,
    recommend_job_roles,
)
from src.report_generator import generate_pdf_report

st.title("⚖️ Candidate Comparison")
st.caption("Compare two candidates side-by-side against the same job description.")
st.divider()

# ── Job Description ───────────────────────────────────────────────────────────
st.markdown("**📋 Job Description (shared)**")
jd_text = st.text_area(
    "Paste the job description",
    height=130,
    value=st.session_state.get("job_description", ""),
    placeholder="Paste the full job description here…",
    label_visibility="collapsed",
    key="cmp_jd",
)
if jd_text:
    st.session_state["job_description"] = jd_text

st.divider()

# ── Upload two resumes ────────────────────────────────────────────────────────
col_a, col_b = st.columns(2, gap="large")

with col_a:
    st.markdown("**👤 Candidate A**")
    file_a    = st.file_uploader("Resume A", type=["pdf", "docx", "txt"],
                                  key="cmp_a", label_visibility="collapsed")
    name_a    = st.text_input("Name A", placeholder="e.g. Alice", key="name_a")

with col_b:
    st.markdown("**👤 Candidate B**")
    file_b    = st.file_uploader("Resume B", type=["pdf", "docx", "txt"],
                                  key="cmp_b", label_visibility="collapsed")
    name_b    = st.text_input("Name B", placeholder="e.g. Bob", key="name_b")

compare_btn = st.button("⚖️ Compare Candidates", type="primary", use_container_width=True)

if compare_btn:
    if not file_a or not file_b:
        st.error("Please upload both resumes.")
        st.stop()
    if not jd_text.strip():
        st.error("Please paste a job description.")
        st.stop()

    with st.spinner("Analyzing both candidates…"):
        text_a = extract_text(file_a, file_a.name)
        text_b = extract_text(file_b, file_b.name)

        score_a = compute_ats_score(text_a, jd_text)
        score_b = compute_ats_score(text_b, jd_text)

        skills_a = extract_skills(text_a)
        skills_b = extract_skills(text_b)
        jd_skills = extract_skills(jd_text)

        gap_a = skill_gap_analysis(skills_a, jd_skills)
        gap_b = skill_gap_analysis(skills_b, jd_skills)

        roles_a = recommend_job_roles(skills_a, top_n=3)
        roles_b = recommend_job_roles(skills_b, top_n=3)

    label_a = name_a or file_a.name
    label_b = name_b or file_b.name

    st.divider()

    # ── Score comparison ──────────────────────────────────────────────────────
    st.markdown("**🎯 ATS Score Comparison**")
    sc1, sc2, sc3 = st.columns([2, 1, 2])

    def score_color(s):
        return "#27ae60" if s >= 0.7 else "#f39c12" if s >= 0.4 else "#e74c3c"

    with sc1:
        pct_a = int(score_a * 100)
        st.markdown(
            f"<div style='text-align:center'>"
            f"<div style='font-size:2.5rem;font-weight:700;color:{score_color(score_a)}'>{pct_a}%</div>"
            f"<div style='font-size:1rem;color:#555'>{label_a}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.progress(score_a)

    with sc2:
        winner = label_a if score_a >= score_b else label_b
        st.markdown(
            f"<div style='text-align:center;padding-top:20px'>"
            f"<div style='font-size:1.5rem'>🏆</div>"
            f"<div style='font-size:0.85rem;color:#555'>Winner</div>"
            f"<div style='font-weight:700;color:#1a1a2e'>{winner}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    with sc3:
        pct_b = int(score_b * 100)
        st.markdown(
            f"<div style='text-align:center'>"
            f"<div style='font-size:2.5rem;font-weight:700;color:{score_color(score_b)}'>{pct_b}%</div>"
            f"<div style='font-size:1rem;color:#555'>{label_b}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.progress(score_b)

    st.divider()

    # ── Radar chart ───────────────────────────────────────────────────────────
    st.markdown("**📡 Skill Profile Radar**")
    categories = ["Matched Skills", "Total Skills", "ATS Score", "Skill Coverage", "Extra Skills"]

    total_jd = max(len(jd_skills), 1)
    vals_a = [
        len(gap_a["matched"]),
        min(len(skills_a), 20),
        int(score_a * 20),
        int(len(gap_a["matched"]) / total_jd * 20),
        min(len(gap_a["extra"]), 20),
    ]
    vals_b = [
        len(gap_b["matched"]),
        min(len(skills_b), 20),
        int(score_b * 20),
        int(len(gap_b["matched"]) / total_jd * 20),
        min(len(gap_b["extra"]), 20),
    ]

    fig_radar = go.Figure()
    fig_radar.add_trace(go.Scatterpolar(
        r=vals_a + [vals_a[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name=label_a,
        line_color="#0f3460",
        fillcolor="rgba(15,52,96,0.2)",
    ))
    fig_radar.add_trace(go.Scatterpolar(
        r=vals_b + [vals_b[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name=label_b,
        line_color="#e94560",
        fillcolor="rgba(233,69,96,0.2)",
    ))
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 20])),
        showlegend=True,
        height=380,
        margin=dict(t=30, b=30, l=30, r=30),
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    st.divider()

    # ── Side-by-side skill breakdown ──────────────────────────────────────────
    st.markdown("**🧠 Skill Breakdown**")
    bc1, bc2 = st.columns(2, gap="large")

    def render_skills(gap, label):
        st.markdown(f"**{label}**")
        st.metric("Matched", len(gap["matched"]))
        st.metric("Missing", len(gap["missing"]))
        st.metric("Extra",   len(gap["extra"]))
        if gap["matched"]:
            st.caption("✅ Matched:")
            st.markdown(
                " ".join(f'<span class="skill-chip-matched">{s.title()}</span>'
                         for s in gap["matched"][:12]),
                unsafe_allow_html=True,
            )
        if gap["missing"]:
            st.caption("❌ Missing:")
            st.markdown(
                " ".join(f'<span class="skill-chip-missing">{s.title()}</span>'
                         for s in gap["missing"][:12]),
                unsafe_allow_html=True,
            )

    with bc1:
        render_skills(gap_a, label_a)
    with bc2:
        render_skills(gap_b, label_b)

    st.divider()

    # ── Recommended roles comparison ──────────────────────────────────────────
    st.markdown("**💡 Top Recommended Roles**")
    rc1, rc2 = st.columns(2, gap="large")
    with rc1:
        st.caption(f"**{label_a}**")
        for r in roles_a:
            st.markdown(f"`{r['match_pct']}%` — {r['role']}")
    with rc2:
        st.caption(f"**{label_b}**")
        for r in roles_b:
            st.markdown(f"`{r['match_pct']}%` — {r['role']}")

    st.divider()

    # ── Download reports ──────────────────────────────────────────────────────
    st.markdown("**📥 Download Reports**")
    dl1, dl2 = st.columns(2)
    with dl1:
        pdf_a = generate_pdf_report(
            candidate_name=label_a, ats_score=score_a,
            matched_skills=gap_a["matched"], missing_skills=gap_a["missing"],
            extra_skills=gap_a["extra"], recommended_roles=roles_a,
        )
        if pdf_a:
            st.download_button(
                f"📄 Report — {label_a}",
                data=pdf_a,
                file_name=f"report_{label_a.replace(' ','_').lower()}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
    with dl2:
        pdf_b = generate_pdf_report(
            candidate_name=label_b, ats_score=score_b,
            matched_skills=gap_b["matched"], missing_skills=gap_b["missing"],
            extra_skills=gap_b["extra"], recommended_roles=roles_b,
        )
        if pdf_b:
            st.download_button(
                f"📄 Report — {label_b}",
                data=pdf_b,
                file_name=f"report_{label_b.replace(' ','_').lower()}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
