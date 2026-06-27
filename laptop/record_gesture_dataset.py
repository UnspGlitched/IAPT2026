"""
Collect labelled training data for the gesture classifier.

Run this before training:
  python record_gesture_dataset.py --output data/gesture_dataset.csv
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from typing import Optional

import cv2
import mediapipe as mp

from config import CAMERA_INDEX
from gesture_features import FEATURE_COLUMNS, extract_landmark_features

LABELS = {
    ord("0"): "fist",
    ord("1"): "forward",
    ord("2"): "backward",
    ord("3"): "left",
    ord("4"): "right",
    ord("5"): "stop",
}


def require_legacy_mediapipe() -> None:
    if not hasattr(mp, "solutions"):
        version = getattr(mp, "__version__", "unknown")
        raise RuntimeError(
            f"Installed mediapipe version {version} does not provide mp.solutions. "
            "Install mediapipe==0.10.21 in the active virtual environment."
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/gesture_dataset.csv")
    args = parser.parse_args()

    require_legacy_mediapipe()
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)

    file_exists = os.path.exists(args.output)
    csv_file = open(args.output, "a", newline="", encoding="utf-8")
    writer = csv.writer(csv_file)
    if not file_exists:
        writer.writerow(["label", "timestamp"] + FEATURE_COLUMNS)

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {CAMERA_INDEX}")

    current_label: Optional[str] = None
    counts = {label: 0 for label in LABELS.values()}

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.65,
        min_tracking_confidence=0.65,
    ) as hands:
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break

                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                results = hands.process(rgb)
                rgb.flags.writeable = True

                have_hand = False
                if results.multi_hand_landmarks:
                    have_hand = True
                    hand_landmarks = results.multi_hand_landmarks[0]
                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )
                    if current_label is not None:
                        features = extract_landmark_features(hand_landmarks)
                        writer.writerow([current_label, time.time()] + features)
                        counts[current_label] += 1

                status = f"Recording: {current_label or 'none'} | hand: {have_hand}"
                cv2.rectangle(frame, (0, 0), (frame.shape[1], 120), (0, 0, 0), -1)
                cv2.putText(frame, status, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
                cv2.putText(frame, "Keys: 0=fist 1=F 2=B 3=L 4=R 5=S space=pause q=quit", (15, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
                cv2.putText(frame, str(counts), (15, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1)
                cv2.imshow("Record Gesture Dataset", frame)

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord(" "):
                    current_label = None
                elif key in LABELS:
                    current_label = LABELS[key]
        finally:
            csv_file.close()
            cap.release()
            cv2.destroyAllWindows()

    print(f"Saved dataset to {args.output}")
    print(counts)


if __name__ == "__main__":
    main()
