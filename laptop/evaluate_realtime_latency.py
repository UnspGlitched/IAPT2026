"""
Measure real-time camera + MediaPipe + classifier latency without moving the robot.

Usage:
  python evaluate_realtime_latency.py --model models/gesture_classifier.joblib --seconds 30

Outputs:
  - results/realtime_latency_log.csv
  - results/realtime_latency_summary.json
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import Counter
from datetime import datetime

import cv2
import joblib
import mediapipe as mp
import numpy as np
import pandas as pd

from config import CAMERA_INDEX
from gesture_features import FEATURE_COLUMNS, extract_landmark_features

try:
    from config import MIN_DETECTION_CONFIDENCE, MIN_TRACKING_CONFIDENCE
except ImportError:
    MIN_DETECTION_CONFIDENCE = 0.65
    MIN_TRACKING_CONFIDENCE = 0.65


GESTURE_NAMES = {
    0: "fist",
    1: "forward",
    2: "backward",
    3: "left",
    4: "right",
    5: "stop",
    "0": "fist",
    "1": "forward",
    "2": "backward",
    "3": "left",
    "4": "right",
    "5": "stop",
    "fist": "fist",
    "forward": "forward",
    "backward": "backward",
    "left": "left",
    "right": "right",
    "stop": "stop",
}


def require_legacy_mediapipe() -> None:
    """
    The current project uses the older mp.solutions.hands API.
    """
    if not hasattr(mp, "solutions"):
        version = getattr(mp, "__version__", "unknown")
        raise RuntimeError(
            f"Installed mediapipe version {version} does not provide mp.solutions. "
            "Install mediapipe==0.10.21 in the active virtual environment."
        )


def label_to_name(label) -> str:
    return GESTURE_NAMES.get(label, GESTURE_NAMES.get(str(label), str(label)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/gesture_classifier.joblib")
    parser.add_argument("--seconds", type=float, default=30.0)
    parser.add_argument("--output-dir", default="results")
    args = parser.parse_args()

    require_legacy_mediapipe()
    os.makedirs(args.output_dir, exist_ok=True)

    payload = joblib.load(args.model)
    model = payload["model"]
    feature_columns = payload.get("feature_columns", FEATURE_COLUMNS)

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {CAMERA_INDEX}")

    rows = []
    start_time = time.perf_counter()

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
    ) as hands:
        while True:
            now = time.perf_counter()

            if now - start_time >= args.seconds:
                break

            frame_start = time.perf_counter()

            ok, frame = cap.read()
            if not ok:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            detection_start = time.perf_counter()
            result = hands.process(rgb)
            detection_end = time.perf_counter()

            predicted = None
            predicted_name = "none"
            confidence = None
            classifier_ms = None

            if result.multi_hand_landmarks:
                hand_landmarks = result.multi_hand_landmarks[0]

                features = extract_landmark_features(hand_landmarks)
                X = pd.DataFrame([features], columns=feature_columns)

                classifier_start = time.perf_counter()
                predicted = model.predict(X)[0]
                predicted_name = label_to_name(predicted)

                if hasattr(model, "predict_proba"):
                    try:
                        confidence = float(np.max(model.predict_proba(X)))
                    except Exception:
                        confidence = None

                classifier_end = time.perf_counter()
                classifier_ms = (classifier_end - classifier_start) * 1000.0

                mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                )

            frame_end = time.perf_counter()

            total_frame_ms = (frame_end - frame_start) * 1000.0
            mediapipe_ms = (detection_end - detection_start) * 1000.0

            rows.append(
                {
                    "timestamp_seconds": now - start_time,
                    "total_frame_ms": total_frame_ms,
                    "mediapipe_ms": mediapipe_ms,
                    "classifier_ms": classifier_ms,
                    "predicted_label": predicted,
                    "predicted_name": predicted_name,
                    "confidence": confidence,
                    "hand_detected": result.multi_hand_landmarks is not None,
                }
            )

            label = "No hand"
            if predicted is not None:
                label = predicted_name
                if confidence is not None:
                    label += f" ({confidence:.2f})"

            cv2.putText(
                frame,
                label,
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (0, 255, 0),
                2,
            )

            cv2.putText(
                frame,
                "Latency test only - robot not controlled. Press q to quit.",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2,
            )

            cv2.imshow("Realtime latency evaluation", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()

    df = pd.DataFrame(rows)

    if len(df) == 0:
        raise RuntimeError("No frames were processed.")

    log_path = os.path.join(args.output_dir, "realtime_latency_log.csv")
    summary_path = os.path.join(args.output_dir, "realtime_latency_summary.json")

    df.to_csv(log_path, index=False)

    duration_seconds = max(float(df["timestamp_seconds"].max()), 0.001)
    estimated_fps = len(df) / duration_seconds

    classifier_series = df["classifier_ms"].dropna()
    prediction_counts = Counter(df["predicted_name"].dropna().tolist())

    summary = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "duration_seconds": duration_seconds,
        "frames_processed": int(len(df)),
        "estimated_fps": float(estimated_fps),
        "mean_total_frame_ms": float(df["total_frame_ms"].mean()),
        "median_total_frame_ms": float(df["total_frame_ms"].median()),
        "mean_mediapipe_ms": float(df["mediapipe_ms"].mean()),
        "median_mediapipe_ms": float(df["mediapipe_ms"].median()),
        "mean_classifier_ms": (
            float(classifier_series.mean()) if len(classifier_series) else None
        ),
        "median_classifier_ms": (
            float(classifier_series.median()) if len(classifier_series) else None
        ),
        "hand_detection_rate": float(df["hand_detected"].mean()),
        "prediction_counts": dict(prediction_counts),
    }

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"Frames: {len(df)}")
    print(f"Estimated FPS: {estimated_fps:.2f}")
    print(f"Mean frame latency: {summary['mean_total_frame_ms']:.2f} ms")
    print(f"Mean MediaPipe latency: {summary['mean_mediapipe_ms']:.2f} ms")

    if summary["mean_classifier_ms"] is not None:
        print(f"Mean classifier latency: {summary['mean_classifier_ms']:.2f} ms")

    print(f"Saved: {log_path}")
    print(f"Saved: {summary_path}")


if __name__ == "__main__":
    main()