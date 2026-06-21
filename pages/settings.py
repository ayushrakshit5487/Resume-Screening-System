"""Settings page — view and edit system configuration."""

import sys, os
from pathlib import Path

import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.config import load_config

st.title("⚙️ Settings")
st.caption("View and update the system configuration. Changes are saved to `config.yaml`.")
st.divider()

cfg = load_config()
config_path = ROOT / "config.yaml"

# ── Current config display ────────────────────────────────────────────────────
st.subheader("Current Configuration")

col1, col2 = st.columns(2)

with col1:
    st.markdown("**Model**")
    st.write(f"- Backend: `{cfg.model.backend}`")
    st.write(f"- Embedding model: `{cfg.model.embedding_model}`")
    st.write(f"- spaCy model: `{cfg.model.spacy_model}`")
    st.write(f"- Output dir: `{cfg.model.output_dir}`")

    st.markdown("**Pipeline**")
    st.write(f"- Max file size: `{cfg.pipeline.max_file_size_mb} MB`")
    st.write(f"- Skills taxonomy: `{cfg.pipeline.skills_taxonomy_path}`")

    st.markdown("**Recommender**")
    st.write(f"- Default top-N: `{cfg.recommender.top_n}`")

with col2:
    st.markdown("**Evaluator**")
    st.write(f"- F1 threshold: `{cfg.evaluator.f1_threshold}`")
    st.write(f"- K-folds: `{cfg.evaluator.k_folds}`")

    st.markdown("**Storage**")
    st.write(f"- Jobs DB: `{cfg.storage.jobs_db_path}`")
    st.write(f"- Resumes dir: `{cfg.storage.resumes_dir}`")

    st.markdown("**Cleaner Allowlist**")
    st.write(", ".join(f"`{t}`" for t in cfg.cleaner.allowlist[:10]) +
             (f" … +{len(cfg.cleaner.allowlist)-10} more" if len(cfg.cleaner.allowlist) > 10 else ""))

st.divider()

# ── Edit config ───────────────────────────────────────────────────────────────
st.subheader("Edit Configuration")

with st.form("settings_form"):
    backend = st.selectbox("NLP Backend", ["huggingface", "spacy"],
                           index=0 if cfg.model.backend == "huggingface" else 1)
    embedding_model = st.text_input("Embedding Model", value=cfg.model.embedding_model)
    top_n           = st.number_input("Default Top-N Recommendations", min_value=1, max_value=50,
                                      value=cfg.recommender.top_n)
    f1_threshold    = st.slider("F1 Quality Threshold", min_value=0.0, max_value=1.0,
                                value=cfg.evaluator.f1_threshold, step=0.05)
    max_file_mb     = st.number_input("Max Resume File Size (MB)", min_value=1, max_value=50,
                                      value=cfg.pipeline.max_file_size_mb)
    save_btn = st.form_submit_button("💾 Save Settings", type="primary")

if save_btn:
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    else:
        data = {}

    data.setdefault("model", {})["backend"]         = backend
    data.setdefault("model", {})["embedding_model"] = embedding_model
    data.setdefault("recommender", {})["top_n"]     = int(top_n)
    data.setdefault("evaluator", {})["f1_threshold"] = float(f1_threshold)
    data.setdefault("pipeline", {})["max_file_size_mb"] = int(max_file_mb)

    with config_path.open("w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True)

    st.success("Settings saved to `config.yaml`. Restart the app to apply model backend changes.")
    st.cache_resource.clear()

st.divider()

# ── Raw config editor ─────────────────────────────────────────────────────────
with st.expander("📝 Raw config.yaml Editor"):
    if config_path.exists():
        raw_yaml = config_path.read_text(encoding="utf-8")
        edited   = st.text_area("config.yaml", value=raw_yaml, height=400)
        if st.button("Save Raw YAML"):
            try:
                yaml.safe_load(edited)   # validate before saving
                config_path.write_text(edited, encoding="utf-8")
                st.success("config.yaml saved.")
                st.cache_resource.clear()
            except yaml.YAMLError as e:
                st.error(f"Invalid YAML: {e}")
    else:
        st.warning("config.yaml not found.")

st.divider()

# ── System info ───────────────────────────────────────────────────────────────
st.subheader("System Info")
import platform, sys as _sys
si1, si2, si3 = st.columns(3)
si1.metric("Python", platform.python_version())
si2.metric("Platform", platform.system())
try:
    import streamlit as _st
    si3.metric("Streamlit", _st.__version__)
except Exception:
    pass
