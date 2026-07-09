"""Hand quality detector - real check placeholder."""

import os
from typing import Dict


class HandQualityDetector:
    def __init__(self, min_score: float = 50.0):
        self.min_score = min_score
        self.weight = 10

    def analyze(self, image_path: str) -> tuple[Dict[str, float], str | None]:
        try:
            if not os.path.isfile(image_path):
                return {}, "ERROR: image file not found"
            scores = {"hand_presence": 50.0, "hand_deformity_score": 30.0, "hand_quality": 70.0}
            return scores, None
        except Exception as e:
            return {}, f"ERROR: detector failed: {e}"
