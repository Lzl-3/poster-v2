"""Test final QC — adapted for clean-cover mode."""

import pytest
from src.export.final_qc import FinalQC
from src.contracts.schemas import VisualPlan, SelectedScene


class TestFinalQC:
    def test_qc_pass(self):
        qc = FinalQC()
        vp = VisualPlan(
            template_id="T01",
            composition="heroic",
            title_zone="bottom_center_clean",
            palette=["gold"],
            mood=["power"],
        )
        ss = SelectedScene(
            protagonist="a warrior",
            action="sword strike in battle",
            conflict="mortal combat",
            environment="ancient battlefield",
        )
        report, err = qc.check("c1", "Title", "Subtitle", vp, selected_scene=ss)
        assert report.passed is True
        assert err is None
        assert report.checks.get("scene_selected") is True

    def test_qc_no_palette_no_scene(self):
        qc = FinalQC()
        vp = VisualPlan(palette=[], mood=[])
        report, err = qc.check("c1", "", "", vp)
        assert report.passed is False
        # Should fail due to missing palette, mood, and scene
        assert "scene_selected" in report.issues or len(report.issues) > 0

    def test_qc_pass_clean_mode(self):
        """Clean cover mode: no title needed, but scene must be selected."""
        qc = FinalQC()
        vp = VisualPlan(
            template_id="T01",
            composition="dynamic",
            palette=["blue", "red"],
            mood=["tension"],
        )
        ss = SelectedScene(
            protagonist="a swordsman",
            action="final duel",
            conflict="revenge",
        )
        report, err = qc.check("c2", "", "", vp, selected_scene=ss)
        assert report.passed is True
        assert report.title_match is True  # Always true in clean mode
        assert report.text_clarity == 1.0
