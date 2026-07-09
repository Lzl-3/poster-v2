"""Test template registry and templates."""

import json
from pathlib import Path
import pytest
from src.visual.template_registry import TemplateRegistry


class TestTemplateRegistry:
    def test_load_templates(self):
        reg = TemplateRegistry()
        count = reg.count()
        assert count >= 3, f"Expected at least 3 templates, got {count}"

    def test_get_valid_template(self):
        reg = TemplateRegistry()
        tmpl, err = reg.get("T01_male_power_group")
        assert err is None
        assert tmpl is not None
        assert "template_id" in tmpl
        assert tmpl["format"] == "16:9"

    def test_get_invalid_template(self):
        reg = TemplateRegistry()
        tmpl, err = reg.get("NONEXISTENT")
        assert err is not None
        assert tmpl is None

    def test_list_ids(self):
        reg = TemplateRegistry()
        ids = reg.list_ids()
        assert len(ids) >= 3

    def test_all(self):
        reg = TemplateRegistry()
        all_t = reg.all()
        assert len(all_t) >= 3
