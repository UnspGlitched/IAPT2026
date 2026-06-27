"""
Train a supervised machine-learning classifier for hand gestures.

Usage:
  python train_gesture_classifier.py --dataset data/gesture_dataset.csv --model models/gesture_classifier.joblib

Outputs:
  - trained model .joblib
  - metrics JSON file
  - confusion matrix CSV
"""
from __future__ import annotations

import argparse
import json
import os

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from gesture_features import FEATURE_COLUMNS


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/gesture_dataset.csv")
    parser.add_argument("--model", default="models/gesture_classifier.joblib")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--random-state", type=int, default=42)
    args = parser.parse_args()

    df = pd.read_csv(args.dataset)
    missing = [c for c in ["label"] + FEATURE_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing columns: {missing}")

    df = df.dropna(subset=["label"] + FEATURE_COLUMNS)
    if df["label"].nunique() < 2:
        raise ValueError("Need at least two gesture classes to train a classifier.")

    X = df[FEATURE_COLUMNS]
    y = df["label"]

    stratify = y if y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=args.test_size,
        random_state=args.random_state,
        stratify=stratify,
    )

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(
            n_estimators=250,
            random_state=args.random_state,
            class_weight="balanced",
            min_samples_leaf=2,
        )),
    ])
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    labels = sorted(y.unique())
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    os.makedirs(os.path.dirname(args.model) or ".", exist_ok=True)
    joblib.dump({"model": model, "labels": labels, "feature_columns": FEATURE_COLUMNS}, args.model)

    metrics_path = os.path.splitext(args.model)[0] + "_metrics.json"
    cm_path = os.path.splitext(args.model)[0] + "_confusion_matrix.csv"

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump({
            "accuracy": accuracy,
            "labels": labels,
            "num_samples": int(len(df)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "classification_report": report,
        }, f, indent=2)

    pd.DataFrame(cm, index=labels, columns=labels).to_csv(cm_path)

    print(f"Accuracy: {accuracy:.3f}")
    print(f"Saved model: {args.model}")
    print(f"Saved metrics: {metrics_path}")
    print(f"Saved confusion matrix: {cm_path}")


if __name__ == "__main__":
    main()
