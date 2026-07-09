"""Load and manage visual templates from config/templates/."""

import json
from pathlib import Path
from typing import Dict, Optional
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class TemplateRegistry:
    """Registry of visual templates loaded from JSON config files."""

    def __init__(self, templates_dir: Path | None = None):
        self._dir = templates_dir or settings.TEMPLATES_DIR
        self._templates: Dict[str, dict] = {}
        self._load_all()

    def _load_all(self):
        """Load all JSON files from the templates directory."""
        if not self._dir.exists():
            return
        for fpath in self._dir.glob("*.json"):
            try:
                with open(fpath, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                tid = data.get("template_id", fpath.stem)
                self._templates[tid] = data
            except (json.JSONDecodeError, KeyError):
                continue

    def get(self, template_id: str) -> tuple[Optional[dict], Optional[str]]:
        """Get template by ID. Returns (template_dict, error_or_none)."""
        tmpl = self._templates.get(template_id)
        if tmpl is None:
            return None, ErrorCode.UNKNOWN_TEMPLATE.value
        return tmpl, None

    def list_ids(self) -> list:
        """Return all registered template IDs."""
        return list(self._templates.keys())

    def all(self) -> Dict[str, dict]:
        """Return all templates."""
        return dict(self._templates)

    def count(self) -> int:
        return len(self._templates)
