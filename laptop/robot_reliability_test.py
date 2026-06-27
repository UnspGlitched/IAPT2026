"""
Manual robot-command reliability test.

This script sends each command several times and asks you to type whether the
robot performed the correct movement. It creates a CSV you can use for your
evaluation section.

Usage:
  python robot_reliability_test.py --trials 10 --seconds 1
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from datetime import datetime

from robot_client import RobotClient


COMMANDS = [
    ("F", "forward"),
    ("B", "backward"),
    ("L", "left"),
    ("R", "right"),
    ("S", "stop"),
]


def send_for_duration(client: RobotClient, command: str, seconds: float) -> bool:
    deadline = time.perf_counter() + seconds
    ok = True
    while time.perf_counter() < deadline:
        ok = client.send_command(command) and ok
        time.sleep(0.25)
    client.send_command("S")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=10)
    parser.add_argument("--seconds", type=float, default=1.0)
    parser.add_argument("--output", default="results/robot_reliability_test.csv")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)

    client = RobotClient()

    print("Lift the robot wheels first, then press Enter.")
    input()
    print("For each trial, type y if the robot performed the expected action, otherwise n.")

    rows = []
    trial_number = 0

    for command, expected in COMMANDS:
        for _ in range(args.trials):
            trial_number += 1
            print(f"\nTrial {trial_number}: expected {expected} ({command})")
            http_ok = send_for_duration(client, command, args.seconds)
            response = input("Correct? [y/n]: ").strip().lower()
            correct = response.startswith("y")

            rows.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "trial": trial_number,
                "command": command,
                "expected": expected,
                "http_ok": http_ok,
                "correct": correct,
            })

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    correct = sum(1 for r in rows if r["correct"])
    print(f"\nRobot command reliability: {correct}/{total} = {correct / total:.2%}")
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
