"""
Checks the ESP32 Wi-Fi bridge status endpoint.
Run while connected to the robot Wi-Fi:
  python check_robot_status.py
"""

from urllib.parse import urljoin
import requests
from config import ROBOT_BASE_URL, HTTP_TIMEOUT_SECONDS

url = urljoin(ROBOT_BASE_URL.rstrip('/') + '/', 'status')
try:
    r = requests.get(url, timeout=HTTP_TIMEOUT_SECONDS)
    print(r.status_code, r.text)
except requests.RequestException as exc:
    print(f"Could not reach robot: {exc}")
