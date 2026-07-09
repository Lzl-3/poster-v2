"""Layout engine - position title/subtitle on background image."""

from typing import Optional
from pathlib import Path
from src.contracts.schemas import TypographyRender, VisualPlan
from src.contracts.errors import ErrorCode


class LayoutEngine:
    """Calculate text positions and produce TypographyRender plan."""

    def __init__(self, image_width: int = 1344, image_height: int = 768):
        self.width = image_width
        self.height = image_height
        self._safe_margin_pct = 0.10  # 10% margin from edges

    def compute_layout(
        self, candidate_id: str, title: str, subtitle: str,
        visual_plan: VisualPlan, font_name: str = "arial.ttf"
    ) -> tuple[TypographyRender, str | None]:
        """Compute layout for title and subtitle."""
        try:
            render = TypographyRender(
                candidate_id=candidate_id,
                title_text=title,
                subtitle_text=subtitle,
                font_family=font_name,
                title_position=visual_plan.title_zone,
                effects=["drop_shadow", "outer_glow"],
                rendered_path="",
            )

            # Compute font sizes based on text length
            title_len = len(title)
            if title_len <= 4:
                render.font_size_title = 96
            elif title_len <= 8:
                render.font_size_title = 72
            else:
                render.font_size_title = 56

            subtitle_len = len(subtitle)
            if subtitle_len <= 10:
                render.font_size_subtitle = 36
            elif subtitle_len <= 20:
                render.font_size_subtitle = 28
            else:
                render.font_size_subtitle = 22

            # Check overflow
            safe_width = self.width * (1 - 2 * self._safe_margin_pct)
            est_title_width = title_len * render.font_size_title * 0.7
            if est_title_width > safe_width:
                return render, ErrorCode.TITLE_OVERFLOW.value

            return render, None
        except Exception as e:
            return TypographyRender(), str(e)
