"""Composition quality detector."""

import os
from typing import Dict
from PIL import Image
import numpy as np


class CompositionDetector:
    def __init__(self, min_score: float = 50.0):
        self.min_score = min_score
        self.weight = 10

    def analyze(self, image_path: str) -> tuple[Dict[str, float], str | None]:
        try:
            if not os.path.isfile(image_path):
                return {}, "ERROR: image file not found"

            img = Image.open(image_path).convert("RGB")
            arr = np.array(img, dtype=np.float32)

            # Rule-of-thirds balance check
            h3, w3 = arr.shape[0] // 3, arr.shape[1] // 3
            quadrants = [
                arr[:h3, :w3].mean(),
                arr[:h3, w3:2*w3].mean(),
                arr[:h3, 2*w3:].mean(),
                arr[h3:2*h3, :w3].mean(),
                arr[h3:2*h3, w3:2*w3].mean(),
                arr[h3:2*h3, 2*w3:].mean(),
                arr[2*h3:, :w3].mean(),
                arr[2*h3:, w3:2*w3].mean(),
                arr[2*h3:, 2*w3:].mean(),
            ]
            q_std = np.std(quadrants)

            # More variety across zones = more interesting composition
            balance = max(0, min(100, q_std / 2))
            focal = min(100, max(0, 50 + (arr[h3:2*h3, w3:2*w3].mean() - arr.mean()) / 2))

            scores = {
                "composition_score": round(float(balance + 40), 1),
                "balance_score": round(float(balance), 1),
                "focal_point_score": round(float(focal), 1),
                "composition": round(float((balance + focal + 40) / 2), 1),
            }
            return scores, None
        except Exception as e:
            return {}, f"ERROR: detector failed: {e}"
