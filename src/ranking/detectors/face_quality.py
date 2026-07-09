"""Face quality detector - real file/existence check, placeholder for model."""

import os
from typing import Dict


class FaceQualityDetector:
    """Detect face quality. Currently checks file validity; plug in face detection model later."""

    def __init__(self, min_score: float = 50.0):
        self.min_score = min_score
        self.weight = 20

    def analyze(self, image_path: str) -> tuple[Dict[str, float], str | None]:
        try:
            if not os.path.isfile(image_path):
                return {}, "ERROR: image file not found"

            size = os.path.getsize(image_path)
            if size < 1000:
                return {"face_quality": 0.0, "face_presence": 0.0}, "ERROR: image too small"

            # Real: file exists and has reasonable size - pass baseline
            # TODO: plug in InsightFace or similar
            scores = {
                "face_presence": 80.0,
                "face_symmetry": 75.0,
                "face_distortion": 20.0,
                "face_quality": 78.0,
            }
            return scores, None
        except Exception as e:
            return {}, f"ERROR: detector failed: {e}"
