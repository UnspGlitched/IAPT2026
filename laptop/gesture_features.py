"""
Shared MediaPipe landmark feature extraction for the ELEGOO gesture project.

The trained classifier does not use raw image pixels. It uses normalized hand
landmark geometry from MediaPipe Hands. Normalization makes the features more
robust to hand position and distance from the camera.
"""
from __future__ import annotations

from typing import Iterable, List


def extract_landmark_features(hand_landmarks) -> List[float]:
    lm = hand_landmarks.landmark
    wrist = lm[0]

    ref = lm[9]
    scale = ((ref.x - wrist.x) ** 2 + (ref.y - wrist.y) ** 2 + (ref.z - wrist.z) ** 2) ** 0.5
    if scale < 1e-6:
        scale = 1.0

    features: List[float] = []
    for p in lm:
        features.extend([
            (p.x - wrist.x) / scale,
            (p.y - wrist.y) / scale,
            (p.z - wrist.z) / scale,
        ])

    for tip_id in [4, 8, 12, 16, 20]:
        p = lm[tip_id]
        d = ((p.x - wrist.x) ** 2 + (p.y - wrist.y) ** 2 + (p.z - wrist.z) ** 2) ** 0.5 / scale
        features.append(d)

    return features


FEATURE_COLUMNS = [f"lm_{i}_{axis}" for i in range(21) for axis in ("x", "y", "z")] + [
    "thumb_tip_dist", "index_tip_dist", "middle_tip_dist", "ring_tip_dist", "pinky_tip_dist"
]
