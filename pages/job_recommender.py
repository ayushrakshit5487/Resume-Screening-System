"""Job Role Recommender page — suggest best-fit roles based on resume skills."""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from src.parser import extract_text
from src.nlp_engine import extract_skills, recommend_job_roles

st.title("💡 Job Role Recommender")
st.caption("Upload a resume to discover the best-fit job roles based on your skill profile.")
st.divider()

# ── Input ─────────────────────────────────────────────────────────────────────
col1, col2 = st.columns([1, 2], gap="large")

with col1:
    st.markdown("**📎 Upload Resume**")
    uploaded = st.file_uploader(
        "Resume (PDF, DOCX, TXT)",
        type=["pdf", "docx", "txt"],
        key="rec_resume",
        label_visibility="collapsed",
    )
    top_n = st.slider("Number of recommendations", 3, 10, 5)
    rec_btn = st.button("💡 Get Recommendations", type="primary", use_container_width=True)

with col2:
    st.markdown("**Or paste resume text directly:**")
    pasted_text = st.text_area(
        "Resume text",
        height=200,
        placeholder="Paste resume text here as an alternative to uploading…",
        label_visibility="collapsed",
        key="rec_text",
    )

if rec_btn:
    resume_text = ""
    if uploaded:
        with st.spinner("Extracting text…"):
            resume_text = extract_text(uploaded, uploaded.name)
    elif pasted_text.strip():
        resume_text = pasted_text.strip()
    else:
        st.error("Please upload a resume or paste resume text.")
        st.stop()

    if not resume_text.strip():
        st.error("Could not extract text from the file.")
        st.stop()

    with st.spinner("Analyzing skills and generating recommendations…"):
        skills = extract_skills(resume_text)
        roles  = recommend_job_roles(skills, top_n=top_n)

    st.divider()

    # ── Detected skills ───────────────────────────────────────────────────────
    st.markdown(f"**🧠 Detected Skills ({len(skills)})**")
    chips = " ".join(
        f'<span class="skill-chip">{s.title()}</span>' for s in skills[:30]
    )
    st.markdown(chips or "_No skills detected_", unsafe_allow_html=True)
    st.divider()

    # ── Recommendations ───────────────────────────────────────────────────────
    st.markdown("**🏆 Top Job Role Recommendations**")

    # Horizontal bar chart
    df_roles = pd.DataFrame(roles)
    fig = px.bar(
        df_roles,
        x="match_pct",
        y="role",
        orientation="h",
        color="match_pct",
        color_continuous_scale=["#e74c3c", "#f39c12", "#27ae60"],
        range_color=[0, 100],
        labels={"match_pct": "Match %", "role": "Job Role"},
        height=max(300, top_n * 50),
        text="match_pct",
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(
        coloraxis_showscale=False,
        margin=dict(l=10, r=60, t=10, b=10),
        yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Detailed cards ────────────────────────────────────────────────────────
    for i, r in enumerate(roles, 1):
        color = "#27ae60" if r["match_pct"] >= 70 else "#f39c12" if r["match_pct"] >= 40 else "#e74c3c"
        with st.container():
            hc1, hc2 = st.columns([4, 1])
            hc1.markdown(f"**#{i} — {r['role']}**")
            hc2.markdown(
                f"<span style='color:{color};font-weight:700;font-size:1.2rem'>"
                f"{r['match_pct']}%</span>",
                unsafe_allow_html=True,
            )
            st.progress(r["match_pct"] / 100)

            dc1, dc2 = st.columns(2)
            with dc1:
                if r["matched_skills"]:
                    st.caption("✅ You have:")
                    st.markdown(
                        " ".join(f'<span class="skill-chip-matched">{s.title()}</span>'
                                 for s in r["matched_skills"]),
                        unsafe_allow_html=True,
                    )
            with dc2:
                if r["missing_skills"]:
                    st.caption("❌ You need:")
                    st.markdown(
                        " ".join(f'<span class="skill-chip-missing">{s.title()}</span>'
                                 for s in r["missing_skills"]),
                        unsafe_allow_html=True,
                    )
            st.markdown("---")
