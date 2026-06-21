"""Job role management page — create, view, and delete job roles."""

import sys, os, uuid
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.config import load_config
from src.models import JobRole
from src.storage.job_store import SQLiteJobRoleStore
from src.storage.faiss_index import FAISSIndex
from src.training.backends.nlp_model import create_model

st.title("💼 Manage Job Roles")
st.caption("Add, view, and remove job role definitions used for candidate matching.")
st.divider()

cfg       = load_config()
job_store = SQLiteJobRoleStore(cfg.storage.jobs_db_path)

# Domain options shown in the UI
DOMAIN_OPTIONS = {
    "💻 Tech":       "tech",
    "🏥 Healthcare": "healthcare",
    "💰 Finance":    "finance",
    "⚖️ Legal":      "legal",
}

@st.cache_resource(show_spinner="Loading embedding model…")
def get_model():
    return create_model(load_config())

# ── Add new job role ──────────────────────────────────────────────────────────
with st.expander("➕ Add New Job Role", expanded=True):
    with st.form("add_job_form", clear_on_submit=True):
        title       = st.text_input("Job Title *", placeholder="e.g. Senior Python Backend Engineer")
        description = st.text_area("Job Description *", height=120,
                                   placeholder="Describe the role, responsibilities, and requirements…")
        skills_raw  = st.text_input("Required Skills * (comma-separated)",
                                    placeholder="Python, FastAPI, PostgreSQL, Docker, AWS")
        min_years   = st.number_input("Minimum Years of Experience *", min_value=0, max_value=30, value=3)

        # ── Domain selector ───────────────────────────────────────────────────
        domain_label = st.selectbox(
            "Domain *",
            options=list(DOMAIN_OPTIONS.keys()),
            index=0,
            help="Select the industry domain this job belongs to. "
                 "Used for domain-aware candidate matching."
        )

        submitted = st.form_submit_button("Add Job Role", type="primary")

    if submitted:
        if not title.strip() or not description.strip() or not skills_raw.strip():
            st.error("Title, description, and skills are required.")
        else:
            skills    = [s.strip() for s in skills_raw.split(",") if s.strip()]
            now       = datetime.now(timezone.utc).isoformat()
            model     = get_model()
            domain_id = DOMAIN_OPTIONS[domain_label]

            with st.spinner("Computing job embedding…"):
                emb = model.encode([f"{title} {description}"])[0]

            job = JobRole(
                job_id=str(uuid.uuid4()),
                title=title.strip(),
                description=description.strip(),
                required_skills=skills,
                min_years_experience=int(min_years),
                embedding=emb,
                created_at=now,
                updated_at=now,
                domain=domain_id,       # legacy field
                domain_id=domain_id,    # new field for domain-aware matching
            )
            try:
                job_store.save(job)
                faiss_idx = FAISSIndex()
                faiss_idx.build(job_store.list_all())
                faiss_idx.save()
                st.success(
                    f"Job role **{title}** added successfully in domain "
                    f"**{domain_label}**! ID: `{job.job_id}`"
                )
                st.cache_resource.clear()
            except ValueError as e:
                st.error(str(e))

st.divider()

# ── Existing job roles ────────────────────────────────────────────────────────
all_jobs = job_store.list_all()
st.subheader(f"Active Job Roles ({len(all_jobs)})")

if not all_jobs:
    st.info("No job roles yet. Add one above to get started.")
else:
    # ── Filter bar ────────────────────────────────────────────────────────────
    fc1, fc2 = st.columns([2, 1])
    with fc1:
        search = st.text_input("🔍 Search by title or skill", placeholder="e.g. Python, DevOps…")
    with fc2:
        domain_filter = st.selectbox(
            "Filter by domain",
            options=["All domains"] + list(DOMAIN_OPTIONS.keys()),
            index=0,
        )

    # Apply filters
    filtered = all_jobs
    if search:
        filtered = [
            j for j in filtered
            if search.lower() in j.title.lower()
            or any(search.lower() in s.lower() for s in j.required_skills)
        ]
    if domain_filter != "All domains":
        target_domain = DOMAIN_OPTIONS[domain_filter]
        filtered = [
            j for j in filtered
            if (j.domain_id or j.domain) == target_domain
        ]

    st.caption(f"Showing {len(filtered)} of {len(all_jobs)} roles")

    for job in filtered:
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 1, 1])
            c1.markdown(f"**{job.title}**")
            c2.markdown(f"`{job.min_years_experience}+ yrs`")
            # Show domain badge
            job_domain = job.domain_id or job.domain or "tech"
            domain_emoji = {
                "tech": "💻", "healthcare": "🏥",
                "finance": "💰", "legal": "⚖️"
            }.get(job_domain, "🌐")
            c3.markdown(f"{domain_emoji} `{job_domain}`")

            st.caption(job.description[:200] + ("…" if len(job.description) > 200 else ""))
            st.markdown("**Skills:** " + " · ".join(f"`{s}`" for s in job.required_skills))
            st.caption(f"ID: `{job.job_id}` · Created: {job.created_at[:10]}")

            if st.button("🗑 Delete", key=f"del_{job.job_id}"):
                import sqlite3
                conn = sqlite3.connect(cfg.storage.jobs_db_path)
                conn.execute("DELETE FROM jobs WHERE job_id = ?", (job.job_id,))
                conn.commit()
                conn.close()
                faiss_idx = FAISSIndex()
                faiss_idx.build(job_store.list_all())
                faiss_idx.save()
                st.success(f"Deleted **{job.title}**")
                st.rerun()