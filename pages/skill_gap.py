"""Skill Gap Analysis page — deep dive into what a candidate is missing."""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from src.parser import extract_text
from src.nlp_engine import extract_skills, skill_gap_analysis, highlight_keywords

st.title("🔍 Skill Gap Analysis")
st.caption("Identify exactly which skills a candidate has, lacks, and exceeds for a given role.")
st.divider()

# ── Inputs ────────────────────────────────────────────────────────────────────
col1, col2 = st.columns(2, gap="large")

with col1:
    st.markdown("**📎 Upload Resume**")
    uploaded = st.file_uploader(
        "Resume (PDF, DOCX, TXT)",
        type=["pdf", "docx", "txt"],
        key="gap_resume",
        label_visibility="collapsed",
    )

with col2:
    st.markdown("**📋 Job Description**")
    jd_text = st.text_area(
        "Paste job description",
        height=160,
        value=st.session_state.get("job_description", ""),
        placeholder="Paste the full job description…",
        label_visibility="collapsed",
        key="gap_jd",
    )
    if jd_text:
        st.session_state["job_description"] = jd_text

analyze_btn = st.button("🔍 Run Skill Gap Analysis", type="primary", use_container_width=True)

if analyze_btn:
    if not uploaded:
        st.error("Please upload a resume.")
        st.stop()
    if not jd_text.strip():
        st.error("Please paste a job description.")
        st.stop()

    with st.spinner("Analyzing skills…"):
        resume_text   = extract_text(uploaded, uploaded.name)
        resume_skills = extract_skills(resume_text)
        jd_skills     = extract_skills(jd_text)
        gap           = skill_gap_analysis(resume_skills, jd_skills)

    matched = gap["matched"]
    missing = gap["missing"]
    extra   = gap["extra"]

    total_jd = len(jd_skills) if jd_skills else 1
    coverage = round(len(matched) / total_jd * 100, 1)

    st.divider()

    # ── Summary metrics ───────────────────────────────────────────────────────
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("JD Skills Required",  len(jd_skills))
    m2.metric("Skills Matched ✅",   len(matched))
    m3.metric("Skills Missing ❌",   len(missing))
    m4.metric("Coverage",            f"{coverage}%")

    st.divider()

    # ── Donut chart ───────────────────────────────────────────────────────────
    st.markdown("**📊 Skill Coverage Overview**")
    fig_donut = go.Figure(data=[go.Pie(
        labels=["Matched", "Missing"],
        values=[len(matched), len(missing)],
        hole=0.55,
        marker_colors=["#27ae60", "#e74c3c"],
        textinfo="label+percent",
    )])
    fig_donut.update_layout(
        showlegend=True,
        height=300,
        margin=dict(t=20, b=20, l=20, r=20),
        annotations=[dict(text=f"{coverage}%", x=0.5, y=0.5,
                          font_size=22, showarrow=False, font_color="#1a1a2e")],
    )
    st.plotly_chart(fig_donut, use_container_width=True)

    st.divider()

    # ── Skill columns ─────────────────────────────────────────────────────────
    gc1, gc2, gc3 = st.columns(3)

    with gc1:
        st.success(f"✅ Matched Skills ({len(matched)})")
        for s in matched:
            st.markdown(
                f'<span class="skill-chip-matched">✓ {s.title()}</span>',
                unsafe_allow_html=True,
            )

    with gc2:
        st.error(f"❌ Missing Skills ({len(missing)})")
        for s in missing:
            st.markdown(
                f'<span class="skill-chip-missing">✗ {s.title()}</span>',
                unsafe_allow_html=True,
            )
        if missing:
            st.caption("💡 These are the skills to focus on for this role.")

    with gc3:
        st.info(f"➕ Additional Skills ({len(extra)})")
        for s in extra[:20]:
            st.markdown(
                f'<span class="skill-chip">{s.title()}</span>',
                unsafe_allow_html=True,
            )

    st.divider()

    # ── Horizontal bar chart: skill presence ──────────────────────────────────
    if jd_skills:
        st.markdown("**📋 JD Skills — Candidate Coverage**")
        bar_data = pd.DataFrame({
            "Skill": [s.title() for s in jd_skills[:20]],
            "Present": [1 if s in matched else 0 for s in jd_skills[:20]],
        })
        bar_data["Status"] = bar_data["Present"].map({1: "✅ Has Skill", 0: "❌ Missing"})
        fig_bar = px.bar(
            bar_data,
            x="Present",
            y="Skill",
            color="Status",
            orientation="h",
            color_discrete_map={"✅ Has Skill": "#27ae60", "❌ Missing": "#e74c3c"},
            height=max(300, len(jd_skills[:20]) * 28),
        )
        fig_bar.update_layout(
            xaxis=dict(tickvals=[0, 1], ticktext=["Missing", "Present"]),
            margin=dict(l=10, r=10, t=10, b=10),
            showlegend=True,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()

    # ── Highlighted resume ────────────────────────────────────────────────────
    with st.expander("🔆 Resume with Matched Keywords Highlighted"):
        highlighted = highlight_keywords(resume_text[:3000], matched + missing)
        st.markdown(highlighted, unsafe_allow_html=True)
