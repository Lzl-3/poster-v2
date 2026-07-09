"""Font registry - manage available fonts for title rendering."""

from pathlib import Path
from typing import Optional, List
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class FontRegistry:
    """Load and manage fonts from FONT_DIR."""

    FALLBACK_FONTS = ["Arial", "SimHei", "Microsoft YaHei", "Noto Sans SC"]

    def __init__(self, font_dir: Path | None = None):
        self._dir = font_dir or settings.FONT_DIR
        self._fonts: dict = {}

    def scan(self) -> List[str]:
        """Scan font directory and return list of font filenames."""
        if not self._dir.exists():
            return []
        fonts = []
        for ext in (".ttf", ".otf", ".ttc"):
            for f in self._dir.glob(f"*{ext}"):
                fonts.append(f.name)
        return fonts

    def get(self, name: str) -> tuple[Optional[str], Optional[str]]:
        """Get font path by name. Returns (path_str, error_or_none)."""
        font_path = self._dir / name
        if font_path.exists():
            return str(font_path), None
        return None, ErrorCode.FONT_NOT_FOUND.value

    def list_fonts(self) -> List[str]:
        return self.scan()
