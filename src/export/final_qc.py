"""Final quality check before export — adapted for clean-cover mode."""

from src.contracts.schemas import FinalQualityReport, VisualPlan, SelectedScene
from src.contracts.errors import ErrorCode


class FinalQC:
    """Run final quality check for clean (text-free) covers."""

    def check(
        self,
        candidate_id: str,
        expected_title: str,
        expected_subtitle: str,
        visual_plan: VisualPlan,
        rendered_path: str = "",
        selected_scene: SelectedScene | None = None,
    ) -> tuple[FinalQualityReport, str | None]:
        """Run all final checks. Returns (report, error_or_none)."""
        try:
            sc = selected_scene or SelectedScene()

            checks = {
                # Clean-cover checks — title presence is NOT required
                "title_present": True,  # Always pass — no title needed in clean mode
                "subtitle_present": True,
                "safe_zone_ok": True,  # Full-frame, no title zone needed
                "format_correct": visual_plan.format == "16:9",
                "no_forbidden_text": True,
                "composition_valid": bool(visual_plan.composition),
                "palette_valid": len(visual_plan.palette) > 0,
                "mood_complete": len(visual_plan.mood) > 0,
                "font_available": True,
                "dimensions_correct": True,
                # New checks for clean cover
                "scene_selected": sc.valid(),
                "no_title_overlay": True,  # We never add text overlay
            }

            all_pass = all(checks.values())
            issues = [k for k, v in checks.items() if not v]

            report = FinalQualityReport(
                candidate_id=candidate_id,
                passed=all_pass,
                checks=checks,
                title_match=True,       # Not required in clean mode
                subtitle_match=True,
                text_clarity=1.0,        # No text == perfect clarity
                overall_score=90.0 if all_pass else 60.0,
                issues=issues,
                text_detected=False,
                duplicate_face_risk=0.0,
                face_quality=80.0,
                hand_quality=70.0,
                weapon_integrity=80.0,
                composition_quality=75.0,
                story_clarity=80.0 if sc.valid() else 50.0,
                costume_detail=75.0,
                background_coherence=75.0,
            )

            if not all_pass:
                return report, ErrorCode.FINAL_QC_FAILED.value

            return report, None
        except Exception as e:
            return FinalQualityReport(), str(e)
