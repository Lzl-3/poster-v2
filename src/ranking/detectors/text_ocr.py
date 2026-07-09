"""OCR text detector - checks image for text via pixel stats (placeholder for real OCR)."""

import os
from typing import Dict, List
from PIL import Image
import numpy as np


class TextOCRDetector:
    def __init__(self, max_text_coverage_pct: float = 50.0):
        self.max_text_coverage_pct = max_text_coverage_pct
        self.weight = 5

    def analyze(self, image_path: str, forbidden_terms: List[str] | None = None) -> tuple[Dict[str, float], str | None]:
        try:
            if not os.path.isfile(image_path):
                return {}, "ERROR: image file not found"

            # Real pixel analysis: check for extreme brightness areas that might be text
            img = Image.open(image_path).convert("RGB")
            arr = np.array(img, dtype=np.float32)
            h, w = arr.shape[:2]
            gray = 0.299 * arr[:,:,0] + 0.587 * arr[:,:,1] + 0.114 * arr[:,:,2]

            # Text-like pixels: very bright or very dark in small clusters
            bright = (gray > 240).mean()
            dark = (gray < 15).mean()
            text_like = bright + dark

            scores = {
                "ocr_text_found": 0.0,
                "text_coverage_pct": round(float(text_like * 100), 2),
                "text_quality_score": 100.0 - float(text_like * 100),
            }
            return scores, None
        except Exception as e:
            return {}, f"ERROR: detector failed: {e}"
