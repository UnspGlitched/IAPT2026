"""
Sequence-control version using the trained ML gesture classifier.


Gesture labels expected from the model:
  fist, forward, backward, left, right, stop
"""
from __future__ import annotations

import argparse
import time
from collections import deque
from typing import Deque, List, Optional
from urllib.parse import urljoin

import cv2
import joblib
import mediapipe as mp
import requests

from config import CAMERA_INDEX, COMMAND_HEARTBEAT_SECONDS, HTTP_TIMEOUT_SECONDS, ROBOT_BASE_URL, STABLE_FRAMES_REQUIRED
from gesture_features import extract_landmark_features

LABEL_TO_COMMAND = {
    "forward": "F",
    "backward": "B",
    "left": "L",
    "right": "R",
    "stop": "S",
}
COMMAND_LABELS = {"F": "FORWARD", "B": "BACKWARD", "L": "LEFT", "R": "RIGHT", "S": "STOP"}
VALID_COMMANDS = set(COMMAND_LABELS)
SEQUENCE_LENGTH = 5
COMMAND_DURATION_SECONDS = 1.0
CAPTURE_COOLDOWN_SECONDS = 0.55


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


def execute_sequence(sender: RobotCommandSender, sequence: List[str]) -> None:
    for command in sequence:
        end_time = time.time() + COMMAND_DURATION_SECONDS
        while time.time() < end_time:
            sender.send(command, force=True)
            time.sleep(COMMAND_HEARTBEAT_SECONDS)
    sender.send("S", force=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/gesture_classifier.joblib")
    parser.add_argument("--min-confidence", type=float, default=0.55)
    args = parser.parse_args()

    require_legacy_mediapipe()
    bundle = joblib.load(args.model)
    model = bundle["model"]

    sender = RobotCommandSender(ROBOT_BASE_URL)
    sender.send("S", force=True)

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {CAMERA_INDEX}")

    history: Deque[str] = deque(maxlen=max(10, STABLE_FRAMES_REQUIRED))
    mode = "IDLE"
    recorded: List[str] = []
    ready_to_capture = False
    last_capture_time = 0.0
    message = "Show fist to start recording."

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

                label = "stop"
                confidence = 1.0
                if results.multi_hand_landmarks:
                    hand_landmarks = results.multi_hand_landmarks[0]
                    features = [extract_landmark_features(hand_landmarks)]
                    label = str(model.predict(features)[0])
                    if hasattr(model, "predict_proba"):
                        confidence = float(max(model.predict_proba(features)[0]))
                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )

                if confidence < args.min_confidence:
                    label = "stop"

                history.append(label)
                stable_label = stable_majority(history, STABLE_FRAMES_REQUIRED)

                sender.send("S")
                now = time.time()

                if mode == "IDLE":
                    if stable_label == "fist":
                        mode = "RECORDING"
                        recorded.clear()
                        ready_to_capture = False
                        last_capture_time = now
                        message = "Recording started. Use fist/no hand between commands."
                    else:
                        message = "Show fist to start recording."

                elif mode == "RECORDING":
                    if stable_label in (None, "fist"):
                        ready_to_capture = True
                        message = f"Recording {len(recorded)}/{SEQUENCE_LENGTH}. Show next command gesture."
                    elif stable_label in LABEL_TO_COMMAND:
                        cooldown = now - last_capture_time >= CAPTURE_COOLDOWN_SECONDS
                        if ready_to_capture and cooldown:
                            command = LABEL_TO_COMMAND[stable_label]
                            recorded.append(command)
                            ready_to_capture = False
                            last_capture_time = now
                            message = f"Captured {COMMAND_LABELS[command]}. {len(recorded)}/{SEQUENCE_LENGTH}."
                            if len(recorded) >= SEQUENCE_LENGTH:
                                mode = "EXECUTING"
                                message = f"Executing: {' '.join(recorded)}"
                                execute_sequence(sender, recorded)
                                mode = "IDLE"
                                recorded.clear()
                                ready_to_capture = False
                                message = "Sequence complete. Show fist to record again."
                        else:
                            message = "Hold steady, then show fist/no hand before next command."

                cv2.rectangle(frame, (0, 0), (frame.shape[1], 145), (0, 0, 0), -1)
                cv2.putText(frame, f"Mode: {mode} | Label: {label} ({confidence:.2f})", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2)
                cv2.putText(frame, f"Stable: {stable_label} | Sequence: {' '.join(recorded) or '-'}", (15, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 1)
                cv2.putText(frame, message[:95], (15, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
                cv2.putText(frame, "q=quit c=clear x=emergency stop", (15, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                cv2.imshow("ELEGOO ML Sequence Control", frame)

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("x"):
                    sender.send("S", force=True)
                    mode = "IDLE"
                    recorded.clear()
                    message = "Emergency stop."
                if key == ord("c"):
                    mode = "IDLE"
                    recorded.clear()
                    ready_to_capture = False
                    message = "Cleared. Show fist to start again."
        finally:
            sender.send("S", force=True)
            cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
