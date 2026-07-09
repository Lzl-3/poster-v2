"""Title zone detector - checks bottom center area cleanliness."""

import os
from typing import Dict
from PIL import Image
import numpy as np


class TitleZoneDetector:
    def __init__(self, min_score: float = 50.0):
        self.min_score = min_score
        self.weight = 15

    def analyze(self, image_path: str) -> tuple[Dict[str, float], str | None]:
        try:
            if not os.path.isfile(image_path):
                return {}, "ERROR: image file not found"

            img = Image.open(image_path).convert("L")
            arr = np.array(img, dtype=np.float32)
            h, w = arr.shape

            # Bottom 25% of image = title zone
            zone = arr[int(h * 0.75):, int(w * 0.1):int(w * 0.9)]
            if zone.size == 0:
                return {"title_zone_clean": 100.0, "title_clutter_score": 0.0, "title_contrast_ratio": 50.0}, None

            z_mean = zone.mean()
            z_std = zone.std()

            # Clean zone = uniform area (low std), not too bright or dark
            cleanliness = max(0, 100 - z_std * 2)
            contrast = min(100, max(0, abs(z_mean - 128) / 1.28))

            scores = {
                "title_zone_clean": round(float(cleanliness), 1),
                "title_clutter_score": round(float(z_std * 2), 1),
                "title_contrast_ratio": round(float(contrast), 1),
            }
            return scores, None
        except Exception as e:
            return {}, f"ERROR: detector failed: {e}"
