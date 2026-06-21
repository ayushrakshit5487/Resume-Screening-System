"""Analytics page — match score distributions, skill coverage, and dataset stats."""

import sys, os, json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.config import load_config
from src.storage.job_store import SQLiteJobRoleStore
from src.storage.resume_store import FilesystemResumeStore
from src.models import FeatureSet

st.title("📊 Analytics")
st.caption("Explore match score distributions, skill coverage, and dataset statistics.")
st.divider()

cfg       = load_config()
job_store = SQLiteJobRoleStore(cfg.storage.jobs_db_path)
all_jobs  = job_store.list_all()

resume_dir = Path(cfg.storage.resumes_dir)
resume_files = list(resume_dir.glob("*.json")) if resume_dir.exists() else []

# ── Summary metrics ───────────────────────────────────────────────────────────
c1, c2, c3 = st.columns(3)
c1.metric("Total Job Roles",    len(all_jobs))
c2.metric("Processed Resumes",  len(resume_files))
c3.metric("NLP Backend",        cfg.model.backend.capitalize())
st.divider()

# ── Job role skill frequency ──────────────────────────────────────────────────
if all_jobs:
    st.subheader("Most Required Skills Across All Job Roles")
    from collections import Counter
    skill_counts = Counter(
        s for job in all_jobs for s in job.required_skills
    )
    top_skills = dict(skill_counts.most_common(20))

    try:
        import pandas as pd
        df_skills = pd.DataFrame(
            {"Skill": list(top_skills.keys()), "Count": list(top_skills.values())}
        ).sort_values("Count", ascending=True)
        st.bar_chart(df_skills.set_index("Skill"))
    except ImportError:
        for skill, count in top_skills.items():
            st.write(f"`{skill}` — {count}")

    st.divider()

    # ── Experience distribution ───────────────────────────────────────────────
    st.subheader("Minimum Experience Requirements")
    try:
        import pandas as pd
        exp_data = [{"Title": j.title, "Min Years": j.min_years_experience} for j in all_jobs]
        df_exp = pd.DataFrame(exp_data).sort_values("Min Years", ascending=False)
        st.bar_chart(df_exp.set_index("Title"))
    except ImportError:
        for job in sorted(all_jobs, key=lambda j: j.min_years_experience, reverse=True):
            st.write(f"**{job.title}** — {job.min_years_experience}+ yrs")

    st.divider()

# ── Processed resume skill distribution ──────────────────────────────────────
if resume_files:
    st.subheader("Candidate Skill Distribution")
    from collections import Counter
    all_candidate_skills = Counter()
    years_list = []

    for rf in resume_files:
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
            fs = FeatureSet.model_validate(data)
            all_candidate_skills.update(fs.skills)
            if fs.years_experience is not None:
                years_list.append(fs.years_experience)
        except Exception:
            continue

    if all_candidate_skills:
        top_candidate_skills = dict(all_candidate_skills.most_common(20))
        try:
            import pandas as pd
            df_cs = pd.DataFrame(
                {"Skill": list(top_candidate_skills.keys()),
                 "Count": list(top_candidate_skills.values())}
            ).sort_values("Count", ascending=True)
            st.bar_chart(df_cs.set_index("Skill"))
        except ImportError:
            for s, c in top_candidate_skills.items():
                st.write(f"`{s}` — {c}")

    if years_list:
        st.divider()
        st.subheader("Candidate Experience Distribution")
        try:
            import pandas as pd
            df_yrs = pd.DataFrame({"Years of Experience": years_list})
            st.bar_chart(df_yrs["Years of Experience"].value_counts().sort_index())
        except ImportError:
            from collections import Counter
            for yr, cnt in sorted(Counter(years_list).items()):
                st.write(f"{yr} years — {cnt} candidates")

    st.divider()

# ── Dataset stats ─────────────────────────────────────────────────────────────
st.subheader("Dataset Statistics")
dataset_dir = Path("datasets/processed")
if dataset_dir.exists():
    for ds_file in sorted(dataset_dir.glob("*.json")):
        try:
            data = json.loads(ds_file.read_text(encoding="utf-8"))
            meta = data.get("metadata", {})
            with st.container(border=True):
                st.markdown(f"**{ds_file.name}**")
                mc1, mc2, mc3 = st.columns(3)
                mc1.metric("Examples",   meta.get("num_examples", len(data.get("examples", []))))
                mc2.metric("Job Roles",  meta.get("num_job_roles", "—"))
                dist = meta.get("label_distribution", {})
                mc3.metric("High / Med / Low",
                           f"{dist.get('high',0):.0%} / {dist.get('medium',0):.0%} / {dist.get('low',0):.0%}")
                st.caption(meta.get("description", ""))
        except Exception:
            st.warning(f"Could not read {ds_file.name}")
else:
    st.info("No processed datasets found. Run `python datasets/generate_dataset.py` to generate them.")
