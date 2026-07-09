"""Test text validator."""

import pytest
from src.typography.text_validator import TextValidator


class TestTextValidator:
    def test_match(self):
        v = TextValidator()
        result, err = v.validate("Title", "Subtitle", "Title", "Subtitle")
        assert result["title_match"] is True
        assert result["subtitle_match"] is True
        assert err is None

    def test_mismatch(self):
        v = TextValidator()
        result, err = v.validate("Title", "Sub", "Wrong", "Sub")
        assert result["title_match"] is False
        assert err is not None

    def test_title_too_long(self):
        v = TextValidator()
        result, err = v.validate("A" * 31, "Sub")
        assert result["title_length_ok"] is False
