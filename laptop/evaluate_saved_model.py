"""
Evaluate a saved gesture classifier against a labelled CSV dataset.

Usage:
  python evaluate_saved_model.py --dataset data/gesture_dataset.csv --model models/gesture_classifier.joblib

Outputs:
  - results/evaluation_metrics.json
  - results/evaluation_confusion_matrix.csv
  - results/evaluation_predictions.csv
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from gesture_features import FEATURE_COLUMNS


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/gesture_dataset.csv")
    parser.add_argument("--model", default="models/gesture_classifier.joblib")
    parser.add_argument("--output-dir", default="results")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    payload = joblib.load(args.model)
    model = payload["model"]
    feature_columns = payload.get("feature_columns", FEATURE_COLUMNS)

    df = pd.read_csv(args.dataset)
    missing = [c for c in ["label"] + feature_columns if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing columns: {missing}")

    df = df.dropna(subset=["label"] + feature_columns)
    X = df[feature_columns]
    y_true = df["label"]

    y_pred = model.predict(X)
    labels = sorted(y_true.unique())
    accuracy = accuracy_score(y_true, y_pred)
    report = classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)

    pred_df = df.copy()
    pred_df["predicted_label"] = y_pred
    pred_df["correct"] = pred_df["label"] == pred_df["predicted_label"]

    if hasattr(model, "predict_proba"):
        try:
            proba = model.predict_proba(X)
            pred_df["confidence"] = proba.max(axis=1)
        except Exception:
            pred_df["confidence"] = None

    metrics = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "dataset": args.dataset,
        "model": args.model,
        "num_samples": int(len(df)),
        "accuracy": float(accuracy),
        "labels": [int(x) if str(x).isdigit() else str(x) for x in labels],
        "classification_report": report,
    }

    metrics_path = os.path.join(args.output_dir, "evaluation_metrics.json")
    cm_path = os.path.join(args.output_dir, "evaluation_confusion_matrix.csv")
    pred_path = os.path.join(args.output_dir, "evaluation_predictions.csv")

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    pd.DataFrame(cm, index=labels, columns=labels).to_csv(cm_path)
    pred_df.to_csv(pred_path, index=False)

    print(f"Accuracy: {accuracy:.3f}")
    print(f"Saved: {metrics_path}")
    print(f"Saved: {cm_path}")
    print(f"Saved: {pred_path}")


if __name__ == "__main__":
    main()
