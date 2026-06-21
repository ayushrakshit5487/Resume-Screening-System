"""Interactive Analytics Dashboard — visualize ranking results and skill insights."""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from src.nlp_engine import extract_skills, skill_gap_analysis

st.title("📈 Analytics Dashboard")
st.caption("Interactive visualizations of candidate rankings, skill distributions, and ATS insights.")
st.divider()

ranked = st.session_state.get("ranked_results", [])

if not ranked:
    st.info(
        "No ranking data yet. Go to **📊 Bulk Resume Ranking**, upload resumes, "
        "and run the ranking first — then come back here."
    )

    # ── Demo mode ─────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("**📊 Demo Dashboard** *(sample data)*")
    demo_data = {
        "Candidate":  ["Alice.pdf", "Bob.pdf", "Carol.pdf", "Dave.pdf", "Eve.pdf"],
        "ATS Score":  [0.87, 0.74, 0.61, 0.45, 0.32],
        "Skills":     [12, 9, 8, 6, 4],
        "Experience": [7, 5, 4, 3, 2],
    }
    ranked = [
        {"name": n, "ats_score": s, "rank": i + 1}
        for i, (n, s) in enumerate(zip(demo_data["Candidate"], demo_data["ATS Score"]))
    ]

# ── Build DataFrame ───────────────────────────────────────────────────────────
df = pd.DataFrame([
    {
        "Rank":      r["rank"],
        "Candidate": r["name"],
        "ATS Score": round(r["ats_score"] * 100, 1),
        "Tier":      "Strong" if r["ats_score"] >= 0.7
                     else "Moderate" if r["ats_score"] >= 0.4
                     else "Weak",
    }
    for r in ranked
])

# ── Summary metrics ───────────────────────────────────────────────────────────
m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Candidates",  len(df))
m2.metric("Avg ATS Score",     f"{df['ATS Score'].mean():.1f}%")
m3.metric("Strong Matches",    len(df[df["Tier"] == "Strong"]))
m4.metric("Top Candidate",     df.iloc[0]["Candidate"] if not df.empty else "—")

st.divider()

# ── Row 1: Bar chart + Pie chart ──────────────────────────────────────────────
r1c1, r1c2 = st.columns([2, 1], gap="large")

with r1c1:
    st.markdown("**🏆 Candidate ATS Score Ranking**")
    color_map = {"Strong": "#27ae60", "Moderate": "#f39c12", "Weak": "#e74c3c"}
    fig_bar = px.bar(
        df.sort_values("ATS Score", ascending=True),
        x="ATS Score",
        y="Candidate",
        color="Tier",
        color_discrete_map=color_map,
        orientation="h",
        text="ATS Score",
        height=max(300, len(df) * 40),
    )
    fig_bar.update_traces(texttemplate="%{text}%", textposition="outside")
    fig_bar.update_layout(
        xaxis_range=[0, 110],
        margin=dict(l=10, r=60, t=10, b=10),
        showlegend=True,
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with r1c2:
    st.markdown("**📊 Candidate Tier Distribution**")
    tier_counts = df["Tier"].value_counts().reset_index()
    tier_counts.columns = ["Tier", "Count"]
    fig_pie = px.pie(
        tier_counts,
        names="Tier",
        values="Count",
        color="Tier",
        color_discrete_map=color_map,
        hole=0.4,
    )
    fig_pie.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=300)
    st.plotly_chart(fig_pie, use_container_width=True)

st.divider()

# ── Row 2: Score distribution histogram ──────────────────────────────────────
st.markdown("**📉 ATS Score Distribution**")
fig_hist = px.histogram(
    df,
    x="ATS Score",
    nbins=10,
    color_discrete_sequence=["#0f3460"],
    labels={"ATS Score": "ATS Score (%)"},
)
fig_hist.add_vline(
    x=df["ATS Score"].mean(),
    line_dash="dash",
    line_color="#e94560",
    annotation_text=f"Mean: {df['ATS Score'].mean():.1f}%",
    annotation_position="top right",
)
fig_hist.update_layout(height=280, margin=dict(t=10, b=10, l=10, r=10))
st.plotly_chart(fig_hist, use_container_width=True)

st.divider()

# ── Row 3: Score gauge for top candidate ─────────────────────────────────────
if not df.empty:
    st.markdown("**🎯 Top Candidate Score Gauge**")
    top_score = df.iloc[0]["ATS Score"]
    top_name  = df.iloc[0]["Candidate"]

    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=top_score,
        delta={"reference": 70, "valueformat": ".1f"},
        title={"text": f"{top_name}", "font": {"size": 14}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1},
            "bar":  {"color": "#0f3460"},
            "steps": [
                {"range": [0, 40],  "color": "#fdecea"},
                {"range": [40, 70], "color": "#fef9e7"},
                {"range": [70, 100],"color": "#eafaf1"},
            ],
            "threshold": {
                "line": {"color": "#e94560", "width": 3},
                "thickness": 0.75,
                "value": 70,
            },
        },
        number={"suffix": "%"},
    ))
    fig_gauge.update_layout(height=280, margin=dict(t=30, b=10, l=30, r=30))
    st.plotly_chart(fig_gauge, use_container_width=True)

st.divider()

# ── Full results table ────────────────────────────────────────────────────────
st.markdown("**📋 Full Results Table**")
st.dataframe(
    df.style.background_gradient(subset=["ATS Score"], cmap="RdYlGn"),
    use_container_width=True,
    hide_index=True,
)

# ── Download ──────────────────────────────────────────────────────────────────
st.download_button(
    "📥 Download Analytics CSV",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name="ats_analytics.csv",
    mime="text/csv",
)
