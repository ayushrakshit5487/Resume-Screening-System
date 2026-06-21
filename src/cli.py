"""Command Line Interface (CLI) for the AI-Powered Resume Screening System.

Exposes operations to process resumes, get recommendations, train models,
and evaluate performance metrics from the command line.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List

from src.config import load_config
from src.exceptions import ResumeScreeningError
from src.pipeline.cleaner import TextCleaner
from src.pipeline.extractor import FeatureExtractor
from src.pipeline.parser import ResumeParser
from src.pipeline.pipeline import Pipeline
from src.storage.faiss_index import FAISSIndex
from src.storage.job_store import SQLiteJobRoleStore
from src.storage.resume_store import FilesystemResumeStore
from src.matching.recommender import Recommender
from src.training.backends.nlp_model import create_model
from src.training.trainer import ModelTrainer, TrainingConfig
from src.training.evaluator import Evaluator
from src.models import TrainingDataset, TrainingExample


def setup_pipeline(config):
    """Orchestrate pipeline construction using active configuration settings."""
    parser = ResumeParser()
    cleaner = TextCleaner(config.cleaner)
    
    # Instantiate NLPModel for FeatureExtractor
    model = create_model(config)
    extractor = FeatureExtractor(
        nlp_model=model,
        spacy_model_name=config.model.spacy_model,
        skills_taxonomy_path=config.pipeline.skills_taxonomy_path,
    )
    return Pipeline(parser, cleaner, extractor), model


def handle_process(args, config):
    """Handle processing single resume file or a directory of resumes."""
    pipeline, _ = setup_pipeline(config)
    resume_store = FilesystemResumeStore(config.storage.resumes_dir)

    # Mode 1: Directory processing
    if args.dir:
        dir_path = Path(args.dir)
        if not dir_path.is_dir():
            print(f"Error: Directory '{args.dir}' does not exist.", file=sys.stderr)
            sys.exit(1)

        file_paths = []
        for ext in [".pdf", ".docx", ".txt"]:
            file_paths.extend(list(dir_path.glob(f"*{ext}")))
            file_paths.extend(list(dir_path.glob(f"*{ext.upper()}")))

        if not file_paths:
            print(f"No PDF, DOCX, or TXT resumes found in '{args.dir}'.")
            return

        print(f"Batch processing {len(file_paths)} resumes concurrently...")
        report = pipeline.run_batch(file_paths)
        print(f"Successful: {report.successful}, Failed: {report.failed}")
        print(f"Duration: {report.total_duration_seconds} seconds")

        # Save results to output directory if specified
        if args.output:
            out_dir = Path(args.output)
            out_dir.mkdir(parents=True, exist_ok=True)
            
            # Since run_batch returns counts, we re-run run on successes to persist to resume_store,
            # or in a real pipeline run() automatically saves. Let's make sure we run pipeline and save:
            for path in file_paths:
                result = pipeline.run(path)
                if result.feature_set:
                    resume_store.save(result.feature_set)
                    # Also write to local individual json file in output folder
                    with (out_dir / f"{result.resume_id}.json").open("w", encoding="utf-8") as f:
                        json.dump(result.feature_set.model_dump(), f, indent=2)

    # Mode 2: Single file processing
    elif args.file:
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"Error: File '{args.file}' does not exist.", file=sys.stderr)
            sys.exit(1)

        result = pipeline.run(file_path)
        if result.error:
            print(f"Pipeline Failed at stage '{result.error.stage}': {result.error.reason}", file=sys.stderr)
            sys.exit(1)

        feature_set = result.feature_set
        resume_store.save(feature_set)

        output_data = feature_set.model_dump()
        print(json.dumps(output_data, indent=2))

        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with out_path.open("w", encoding="utf-8") as f:
                json.dump(output_data, f, indent=2)
            print(f"Result saved to {args.output}")
    else:
        print("Error: Specify either --file or --dir to process.", file=sys.stderr)
        sys.exit(1)


def handle_recommend(args, config):
    """Handle retrieving ranked recommendations for a candidate."""
    resume_store = FilesystemResumeStore(config.storage.resumes_dir)
    job_store = SQLiteJobRoleStore(config.storage.jobs_db_path)
    
    faiss_index = FAISSIndex()
    # Populate FAISS index from stored jobs
    all_jobs = job_store.list_all()
    faiss_index.build(all_jobs)

    recommender = Recommender(job_store, faiss_index)

    feature_set = resume_store.get(args.resume_id)
    if not feature_set:
        print(f"Error: Resume ID '{args.resume_id}' not found in store.", file=sys.stderr)
        sys.exit(1)

    top_n = args.top_n or config.recommender.top_n
    recs = recommender.recommend(feature_set, top_n=top_n)

    output_recs = [r.model_dump() for r in recs]
    print(json.dumps(output_recs, indent=2))


def handle_train(args, config):
    """Handle model training loops."""
    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        print(f"Error: Labeled training dataset '{args.dataset}' does not exist.", file=sys.stderr)
        sys.exit(1)

    with dataset_path.open("r", encoding="utf-8") as f:
        raw_data = json.load(f)

    # Parse dataset
    examples = []
    for ex in raw_data.get("examples", []):
        examples.append(
            TrainingExample(
                resume_text=ex["resume_text"],
                job_role_id=ex["job_role_id"],
                relevance_label=ex["relevance_label"]
            )
        )
    dataset = TrainingDataset(examples=examples, metadata=raw_data.get("metadata", {}))

    backend = args.backend or config.model.backend
    output_dir = args.output or config.model.output_dir

    train_config = TrainingConfig(
        backend=backend,
        output_dir=output_dir,
        epochs=args.epochs or 10,
        batch_size=args.batch_size or 32
    )

    trainer = ModelTrainer()
    print(f"Training NLP model using backend '{backend}' for {train_config.epochs} epochs...")
    summary = trainer.train(dataset, train_config)

    print("Model Training completed successfully!")
    print(json.dumps(summary.model_dump(), indent=2))


def handle_evaluate(args, config):
    """Handle model evaluation reports."""
    # Build model using config
    model = create_model(config)
    if args.model:
        # Load from specific custom directory
        model.load(args.model)

    evaluator = Evaluator(f1_threshold=config.evaluator.f1_threshold, k=args.k_folds or config.evaluator.k_folds)

    # Check if we are running k-fold cross validation or standard evaluation
    if args.dataset and args.k_folds:
        # Cross validation mode
        dataset_path = Path(args.dataset)
        if not dataset_path.exists():
            print(f"Error: Dataset '{args.dataset}' not found.", file=sys.stderr)
            sys.exit(1)
        with dataset_path.open("r", encoding="utf-8") as f:
            raw_data = json.load(f)
        examples = [TrainingExample(**ex) for ex in raw_data.get("examples", [])]
        dataset = TrainingDataset(examples=examples)

        print(f"Running deterministic {args.k_folds}-fold cross validation...")
        report = evaluator.cross_validate(model, dataset)
    elif args.test_data:
        # Standard hold-out test set evaluation
        test_path = Path(args.test_data)
        if not test_path.exists():
            print(f"Error: Test dataset '{args.test_data}' not found.", file=sys.stderr)
            sys.exit(1)
        with test_path.open("r", encoding="utf-8") as f:
            raw_data = json.load(f)
        examples = [TrainingExample(**ex) for ex in raw_data.get("examples", [])]
        dataset = TrainingDataset(examples=examples)

        print("Evaluating model against test dataset...")
        report = evaluator.evaluate(model, dataset)
    else:
        print("Error: Specify either --test-data for evaluation or both --dataset and --k-folds for cross validation.", file=sys.stderr)
        sys.exit(1)

    output_report = report.model_dump()
    print(json.dumps(output_report, indent=2))

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(output_report, f, indent=2)
        print(f"Evaluation report saved to {args.output}")


def main():
    """CLI root entry point."""
    config = load_config()

    parser = argparse.ArgumentParser(
        description="CLI utility for the AI-Powered Resume Screening System."
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # 1. Process command
    parser_proc = subparsers.add_parser("process", help="Process and parse resume files")
    parser_proc.add_argument("--file", help="Path to single resume PDF, DOCX, or TXT")
    parser_proc.add_argument("--dir", help="Path to directory containing resumes")
    parser_proc.add_argument("--output", help="Save extracted features JSON to file/directory path")

    # 2. Recommend command
    parser_rec = subparsers.add_parser("recommend", help="Get ranked job recommendations for a candidate")
    parser_rec.add_argument("--resume-id", required=True, help="Unique string identifier of processed resume")
    parser_rec.add_argument("--top-n", type=int, help="Limit recommended job role results (default: 10)")

    # 3. Train command
    parser_train = subparsers.add_parser("train", help="Train/fine-tune NLP matching model backend")
    parser_train.add_argument("--dataset", required=True, help="Path to JSON training dataset file")
    parser_train.add_argument("--backend", choices=["huggingface", "spacy"], help="Backend type (huggingface|spacy)")
    parser_train.add_argument("--epochs", type=int, help="Training epochs")
    parser_train.add_argument("--batch-size", type=int, help="Mini-batch size")
    parser_train.add_argument("--output", help="Output directory path for saved artifacts")

    # 4. Evaluate command
    parser_eval = subparsers.add_parser("evaluate", help="Evaluate NLP model against test sets")
    parser_eval.add_argument("--model", help="Path to trained model directory")
    parser_eval.add_argument("--test-data", help="Path to test dataset JSON split")
    parser_eval.add_argument("--dataset", help="Path to combined dataset JSON for cross validation")
    parser_eval.add_argument("--k-folds", type=int, help="K value split for cross validation")
    parser_eval.add_argument("--output", help="Save evaluation report JSON to file path")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    try:
        if args.command == "process":
            handle_process(args, config)
        elif args.command == "recommend":
            handle_recommend(args, config)
        elif args.command == "train":
            handle_train(args, config)
        elif args.command == "evaluate":
            handle_evaluate(args, config)
    except ResumeScreeningError as e:
        print(f"System Error: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
