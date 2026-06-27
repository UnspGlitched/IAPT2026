"""
Simple Wi-Fi command tester.

Examples:
  python test_send_command.py F
  python test_send_command.py L --seconds 1.5
  python test_send_command.py S

Put the robot on a stand before testing movement commands.
"""

import argparse
import time
from urllib.parse import urljoin

import requests

from config import ROBOT_BASE_URL, COMMAND_HEARTBEAT_SECONDS, HTTP_TIMEOUT_SECONDS

VALID_COMMANDS = {"F", "B", "L", "R", "S"}


def send_command(command: str) -> bool:
    command = command.upper()
    url = urljoin(ROBOT_BASE_URL, f"/cmd?move={command}")
    try:
        response = requests.get(url, timeout=HTTP_TIMEOUT_SECONDS)
        print(response.status_code, response.text)
        return response.ok
    except requests.RequestException as exc:
        print(f"Request failed: {exc}")
        return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=sorted(VALID_COMMANDS))
    parser.add_argument("--seconds", type=float, default=1.0)
    args = parser.parse_args()

    command = args.command.upper()

    if command == "S":
        send_command("S")
        return

    print(f"Sending {command} for {args.seconds:.1f}s, then S")
    end_time = time.time() + args.seconds
    while time.time() < end_time:
        send_command(command)
        time.sleep(COMMAND_HEARTBEAT_SECONDS)

    send_command("S")


if __name__ == "__main__":
    main()
