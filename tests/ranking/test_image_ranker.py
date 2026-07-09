"""Test image ranker."""

import pytest
import tempfile
from PIL import Image
from src.ranking.image_ranker import ImageRanker
from src.contracts.schemas import ComfyUICandidate


def _make_test_image():
    """Create a small valid test image."""
    img = Image.new("RGB", (200, 100), color=(128, 128, 128))
    f = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(f.name, "PNG")
    return f.name


class TestImageRanker:
    def test_rank_empty(self):
        ranker = ImageRanker()
        scores, err = ranker.rank([])
        assert err is not None
        assert scores == []

    def test_rank_single(self):
        img_path = _make_test_image()
        c = ComfyUICandidate(
            candidate_id="test_c1",
            template_id="T01",
            seed=42,
            prompt_version="pv1",
            image_path=img_path,
        )
        ranker = ImageRanker()
        scores, err = ranker.rank([c])
        assert err is None or err == "ALL_REJECTED"
        assert len(scores) == 1
        assert scores[0].candidate_id == "test_c1"
        assert isinstance(scores[0].total_score, float)

    def test_top_n(self):
        img_path = _make_test_image()
        c = ComfyUICandidate(
            candidate_id="test_c1",
            template_id="T01",
            seed=42,
            prompt_version="pv1",
            image_path=img_path,
        )
        ranker = ImageRanker()
        best, err = ranker.top_n([c], n=1)
        # May be rejected if QC thresholds too strict for test image
        if err:
            assert err in ("ALL_REJECTED",)
        else:
            assert best is not None
            assert best.accepted is True
