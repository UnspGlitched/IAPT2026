"""
Checks whether the laptop Python environment has the packages needed by gesture_control.py.
Run this inside the activated .venv:
  python check_install.py
"""

import importlib

packages = ["cv2", "mediapipe", "requests", "numpy"]

for name in packages:
    try:
        mod = importlib.import_module(name)
        version = getattr(mod, "__version__", "version unknown")
        print(f"OK: {name} {version}")
    except Exception as exc:
        print(f"ERROR: could not import {name}: {exc}")

try:
    import mediapipe as mp
    print(f"mediapipe has mp.solutions: {hasattr(mp, 'solutions')}")
    if not hasattr(mp, "solutions"):
        print()
        print("Fix:")
        print("  python -m pip uninstall mediapipe -y")
        print("  python -m pip install mediapipe==0.10.21")
except Exception:
    pass
