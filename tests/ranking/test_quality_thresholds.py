"""Test quality thresholds."""

import pytest
from src.ranking.image_ranker import ImageRanker
from src.contracts.schemas import ComfyUICandidate
from src.config.settings import settings


class TestQualityThresholds:
    def test_default_thresholds(self):
        ranker = ImageRanker()
        assert ranker.min_total == settings.QC_MIN_TOTAL_SCORE
        assert ranker.min_face == settings.QC_MIN_FACE_SCORE
        assert ranker.max_text == settings.QC_MAX_TEXT_COVERAGE_PCT

    def test_score_range(self):
        import tempfile
        from PIL import Image as PILImage
        img = PILImage.new("RGB", (200, 100), color=(128, 128, 128))
        f = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        img.save(f.name, "PNG")
        c = ComfyUICandidate(candidate_id="t1", template_id="T01", seed=1, prompt_version="v1", image_path=f.name)
        ranker = ImageRanker()
        scores, err = ranker.rank([c])
        assert err is None or err == "ALL_REJECTED"
        assert 0 <= scores[0].total_score <= 100
