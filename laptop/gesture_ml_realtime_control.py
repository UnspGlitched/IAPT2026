"""
Real-time ML gesture control for the ELEGOO robot car.

Run after training:
  python gesture_ml_realtime_control.py --model models/gesture_classifier.joblib
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from collections import deque
from typing import Deque, Optional
from urllib.parse import urljoin

import cv2
import joblib
import mediapipe as mp
import requests

from config import CAMERA_INDEX, COMMAND_HEARTBEAT_SECONDS, HTTP_TIMEOUT_SECONDS, ROBOT_BASE_URL, STABLE_FRAMES_REQUIRED
from gesture_features import extract_landmark_features

LABEL_TO_COMMAND = {
    "fist": "S",
    "forward": "F",
    "backward": "B",
    "left": "L",
    "right": "R",
    "stop": "S",
}

COMMAND_LABELS = {"F": "FORWARD", "B": "BACKWARD", "L": "LEFT", "R": "RIGHT", "S": "STOP"}
VALID_COMMANDS = set(COMMAND_LABELS)


class RobotCommandSender:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.last_sent_command = "S"
        self.last_send_time = 0.0
        self.last_error = ""

    def send(self, command: str, force: bool = False) -> bool:
        command = command.upper()
        if command not in VALID_COMMANDS:
            command = "S"
        now = time.time()
        heartbeat_due = now - self.last_send_time >= COMMAND_HEARTBEAT_SECONDS
        changed = command != self.last_sent_command
        if not force and not changed and not heartbeat_due:
            return True
        try:
            response = requests.get(urljoin(self.base_url + "/", f"cmd?move={command}"), timeout=HTTP_TIMEOUT_SECONDS)
            response.raise_for_status()
            self.last_sent_command = command
            self.last_send_time = now
            self.last_error = ""
            return True
        except requests.RequestException as exc:
            self.last_error = str(exc)
            return False


def require_legacy_mediapipe() -> None:
    if not hasattr(mp, "solutions"):
        version = getattr(mp, "__version__", "unknown")
        raise RuntimeError(
            f"Installed mediapipe version {version} does not provide mp.solutions. "
            "Install mediapipe==0.10.21 in the active virtual environment."
        )


def stable_majority(history: Deque[str], required: int) -> Optional[str]:
    if len(history) < required:
        return None
    values = list(history)[-required:]
    first = values[0]
    if all(v == first for v in values):
        return first
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/gesture_classifier.joblib")
    parser.add_argument("--log", default="logs/realtime_latency_log.csv")
    parser.add_argument("--min-confidence", type=float, default=0.55)
    args = parser.parse_args()

    require_legacy_mediapipe()
    bundle = joblib.load(args.model)
    model = bundle["model"]

    os.makedirs(os.path.dirname(args.log) or ".", exist_ok=True)
    log_exists = os.path.exists(args.log)
    log_file = open(args.log, "a", newline="", encoding="utf-8")
    logger = csv.writer(log_file)
    if not log_exists:
        logger.writerow(["timestamp", "predicted_label", "confidence", "command", "latency_ms", "wifi_ok"])

    sender = RobotCommandSender(ROBOT_BASE_URL)
    sender.send("S", force=True)

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {CAMERA_INDEX}")

    label_history: Deque[str] = deque(maxlen=max(10, STABLE_FRAMES_REQUIRED))
    active_command = "S"
    fps_t0 = time.time()
    fps_frames = 0
    fps = 0.0

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.65,
        min_tracking_confidence=0.65,
    ) as hands:
        try:
            while True:
                start = time.perf_counter()
                ok, frame = cap.read()
                if not ok:
                    sender.send("S", force=True)
                    break

                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                results = hands.process(rgb)
                rgb.flags.writeable = True

                label = "stop"
                confidence = 1.0

                if results.multi_hand_landmarks:
                    hand_landmarks = results.multi_hand_landmarks[0]
                    features = [extract_landmark_features(hand_landmarks)]
                    label = str(model.predict(features)[0])
                    if hasattr(model, "predict_proba"):
                        probs = model.predict_proba(features)[0]
                        confidence = float(max(probs))
                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )
                else:
                    label = "stop"
                    confidence = 1.0

                if confidence < args.min_confidence:
                    label = "stop"

                label_history.append(label)
                stable_label = stable_majority(label_history, STABLE_FRAMES_REQUIRED)
                if stable_label is not None:
                    active_command = LABEL_TO_COMMAND.get(stable_label, "S")

                wifi_ok = sender.send(active_command)
                latency_ms = (time.perf_counter() - start) * 1000.0
                logger.writerow([time.time(), label, f"{confidence:.3f}", active_command, f"{latency_ms:.2f}", wifi_ok])

                fps_frames += 1
                if time.time() - fps_t0 >= 1.0:
                    fps = fps_frames / (time.time() - fps_t0)
                    fps_frames = 0
                    fps_t0 = time.time()

                cv2.rectangle(frame, (0, 0), (frame.shape[1], 130), (0, 0, 0), -1)
                cv2.putText(frame, f"ML label: {label} ({confidence:.2f})", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
                cv2.putText(frame, f"Command: {COMMAND_LABELS[active_command]} | Wi-Fi: {'OK' if wifi_ok else 'ERROR'}", (15, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
                cv2.putText(frame, f"Latency: {latency_ms:.1f} ms | FPS: {fps:.1f} | q=quit x=stop", (15, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
                if sender.last_error:
                    cv2.putText(frame, sender.last_error[:90], (15, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

                cv2.imshow("ELEGOO ML Real-Time Gesture Control", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("x"):
                    active_command = "S"
                    sender.send("S", force=True)
        finally:
            sender.send("S", force=True)
            log_file.close()
            cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
