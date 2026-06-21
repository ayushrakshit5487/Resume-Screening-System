"""Model training and evaluation page."""

import sys, os, json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.config import load_config
from src.models import TrainingDataset, TrainingExample
from src.training.trainer import ModelTrainer, TrainingConfig
from src.training.evaluator import Evaluator
from src.training.backends.nlp_model import create_model

st.title("🧠 Model Training & Evaluation")
st.caption("Fine-tune the NLP matching model and evaluate its performance.")
st.divider()

cfg = load_config()

# ── Training ──────────────────────────────────────────────────────────────────
st.subheader("Train Model")

with st.form("train_form"):
    dataset_path = st.selectbox(
        "Training Dataset",
        options=sorted(Path("datasets/processed").glob("*.json")) if Path("datasets/processed").exists() else [],
        format_func=lambda p: p.name,
    )
    backend  = st.selectbox("Model Backend", ["huggingface", "spacy"], index=0)
    epochs   = st.slider("Epochs", min_value=1, max_value=30, value=5)
    out_dir  = st.text_input("Output Directory", value="models/")
    train_btn = st.form_submit_button("🚀 Start Training", type="primary")

if train_btn and dataset_path:
    try:
        raw = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
        examples = [TrainingExample(**e) for e in raw["examples"]]
        dataset  = TrainingDataset(examples=examples, metadata=raw.get("metadata", {}))
    except Exception as e:
        st.error(f"Failed to load dataset: {e}")
        st.stop()

    with st.spinner(f"Training {backend} model for {epochs} epoch(s)…"):
        trainer = ModelTrainer()
        train_cfg = TrainingConfig(backend=backend, output_dir=out_dir, epochs=epochs)
        summary = trainer.train(dataset, train_cfg)

    st.success(f"Training complete! Model ID: `{summary.model_id}`")

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("Backend",          summary.backend)
    mc2.metric("Final Loss",       f"{summary.final_loss:.4f}")
    mc3.metric("Duration",         f"{summary.duration_seconds:.1f}s")
    mc4.metric("Training Examples", summary.training_examples)

    if summary.loss_curve:
        st.subheader("Loss Curve")
        try:
            import pandas as pd
            df_loss = pd.DataFrame({"Epoch": range(1, len(summary.loss_curve)+1),
                                    "Loss": summary.loss_curve}).set_index("Epoch")
            st.line_chart(df_loss)
        except ImportError:
            st.write(summary.loss_curve)

st.divider()

# ── Evaluation ────────────────────────────────────────────────────────────────
st.subheader("Evaluate Model")

with st.form("eval_form"):
    eval_dataset_path = st.selectbox(
        "Test / Validation Dataset",
        options=sorted(Path("datasets/processed").glob("*.json")) if Path("datasets/processed").exists() else [],
        format_func=lambda p: p.name,
        key="eval_ds",
    )
    use_kfold  = st.checkbox("Use K-Fold Cross-Validation", value=False)
    k_val      = st.slider("K (folds)", min_value=2, max_value=10, value=5, disabled=not use_kfold)
    eval_btn   = st.form_submit_button("📈 Run Evaluation", type="primary")

if eval_btn and eval_dataset_path:
    try:
        raw = json.loads(Path(eval_dataset_path).read_text(encoding="utf-8"))
        examples = [TrainingExample(**e) for e in raw["examples"]]
        dataset  = TrainingDataset(examples=examples, metadata=raw.get("metadata", {}))
    except Exception as e:
        st.error(f"Failed to load dataset: {e}")
        st.stop()

    with st.spinner("Evaluating model…"):
        model     = create_model(cfg)
        evaluator = Evaluator(f1_threshold=cfg.evaluator.f1_threshold, k=k_val)
        report    = evaluator.cross_validate(model, dataset) if use_kfold else evaluator.evaluate(model, dataset)

    status = "✅ Meets quality threshold" if not report.below_threshold else "⚠️ Below quality threshold"
    st.info(status)

    ec1, ec2, ec3, ec4 = st.columns(4)
    ec1.metric("Precision", f"{report.precision:.4f}")
    ec2.metric("Recall",    f"{report.recall:.4f}")
    ec3.metric("F1-Score",  f"{report.f1_score:.4f}",
               delta=f"{report.f1_score - cfg.evaluator.f1_threshold:+.4f} vs threshold")
    ec4.metric("MRR",       f"{report.mrr:.4f}")

    if report.k_fold_scores:
        st.subheader("Per-Fold F1 Scores")
        try:
            import pandas as pd
            df_folds = pd.DataFrame({
                "Fold": [f"Fold {i+1}" for i in range(len(report.k_fold_scores))],
                "F1":   report.k_fold_scores,
            }).set_index("Fold")
            st.bar_chart(df_folds)
        except ImportError:
            for i, s in enumerate(report.k_fold_scores, 1):
                st.write(f"Fold {i}: {s:.4f}")

    with st.expander("Full Evaluation Report (JSON)"):
        st.json(report.model_dump())
