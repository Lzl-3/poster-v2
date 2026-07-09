"""Test layout engine."""

import pytest
from src.typography.layout_engine import LayoutEngine
from src.contracts.schemas import VisualPlan


class TestLayoutEngine:
    def test_short_title(self):
        engine = LayoutEngine()
        vp = VisualPlan()
        render, err = engine.compute_layout("c1", "??", "", vp)
        assert err is None
        assert render.font_size_title >= 72

    def test_long_title(self):
        engine = LayoutEngine()
        vp = VisualPlan()
        render, err = engine.compute_layout("c1", "??????????", "", vp)
        assert err is None
        assert render.font_size_title <= 96

    def test_subtitle_sizing(self):
        engine = LayoutEngine()
        vp = VisualPlan()
        render, err = engine.compute_layout("c1", "Title", "A very long subtitle line here", vp)
        assert err is None
        assert render.font_size_subtitle > 0
