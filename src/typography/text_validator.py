"""Validate that rendered text matches expected title/subtitle."""

from typing import Dict


class TextValidator:
    """Check that rendered title text is correct and not corrupted."""

    def validate(
        self, expected_title: str, expected_subtitle: str,
        rendered_title: str = "", rendered_subtitle: str = ""
    ) -> tuple[dict, str | None]:
        """
        Compare expected vs rendered text.
        Returns (validation_dict, error_or_none).
        """
        result = {
            "title_match": expected_title == rendered_title or not rendered_title,
            "subtitle_match": expected_subtitle == rendered_subtitle or not rendered_subtitle,
            "title_length_ok": len(expected_title) <= 30,
            "subtitle_length_ok": len(expected_subtitle) <= 60,
        }

        issues = []
        if not result["title_match"]:
            issues.append("expected_title != actual_title")
        if not result["subtitle_match"]:
            issues.append("expected_subtitle != actual_subtitle")
        if not result["title_length_ok"]:
            issues.append("title exceeds 30 chars")
        if not result["subtitle_length_ok"]:
            issues.append("subtitle exceeds 60 chars")

        return result, None if not issues else "; ".join(issues)
