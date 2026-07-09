"""TypographyEngine - comprehensive title rendering for 1920x1088 poster covers.

Supports three layout modes:
1. bottom_left_two_line - Default: two-line title at bottom-left
2. bottom_center_two_line - Two-line title centered at bottom
3. bottom_left_title_subtitle - Main title bottom-left + small subtitle below
"""

import os
from pathlib import Path
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from src.contracts.schemas import TitleCandidate, TitleRenderPlan, CollisionReport


class TypographyEngine:
    """Render title text onto 1920x1088 background with professional effects."""

    # Target canvas dimensions
    CANVAS_WIDTH = 1920
    CANVAS_HEIGHT = 1088

    # Layout constants
    LEFT_MARGIN = 120
    TITLE_Y_RANGE = (760, 820)       # Dynamic Y range for title
    TITLE_MAX_WIDTH = 700            # Max title width in pixels
    TITLE_MAX_LINES = 2              # Max lines for title

    # Font size range
    TITLE_FONT_MIN = 110
    TITLE_FONT_MAX = 135
    SUBTITLE_FONT_SIZE = 48

    # Color scheme
    COLOR_WARM_WHITE = (255, 245, 230, 255)      # Warm white
    COLOR_LIGHT_GOLD = (255, 215, 130, 255)       # Light gold
    COLOR_DARK_RED = (180, 30, 30, 255)          # Dark red for highlights
    COLOR_STROKE = (20, 15, 10, 255)             # Dark stroke
    COLOR_SHADOW = (0, 0, 0, 120)                # Shadow color

    # Effects
    STROKE_WIDTH = 10
    SHADOW_BLUR_MIN = 12
    SHADOW_BLUR_MAX = 18
    SHADOW_OFFSET = (6, 8)

    # Bottom gradient
    GRADIENT_HEIGHT = 280
    GRADIENT_START_ALPHA = 0
    GRADIENT_END_ALPHA = 160

    # Font search paths
    _FONT_SEARCH = [
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/msyh.ttf",
        "C:/Windows/Fonts/msyhbd.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/Arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]

    # Simulated safe zones (approximate, calibrated for 1920x1088)
    # These represent estimated regions where title should NOT overlap
    # For a typical poster: protagonist in center, face in upper third
    SAFE_FACE_ZONE = (600, 80, 1320, 520)        # Face zone (upper-center)
    SAFE_BODY_ZONE = (500, 250, 1420, 650)       # Upper body (center, stops before title zone)
    SAFE_WEAPON_ZONE = (650, 380, 1270, 680)     # Weapon zone (center-right, above title)

    def __init__(self):
        self._font_path = self._find_font()

    def _find_font(self) -> str:
        """Find an available Chinese TrueType font."""
        for path in self._FONT_SEARCH:
            if os.path.isfile(path):
                return path
        return "arial.ttf"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render_layouts(
        self,
        bg_path: str,
        candidate: TitleCandidate,
        output_dir: str,
    ) -> List[TitleRenderPlan]:
        """Render three layout variants and return their plans.

        Args:
            bg_path: Path to background image
            candidate: Best title candidate
            output_dir: Directory for output PNGs

        Returns:
            List of 3 TitleRenderPlan (one per layout)
        """
        os.makedirs(output_dir, exist_ok=True)
        plans: List[TitleRenderPlan] = []

        # Layout 1: Bottom-left two-line
        plan1 = self._render_bottom_left_two_line(bg_path, candidate, output_dir)
        plans.append(plan1)

        # Layout 2: Bottom-center two-line
        plan2 = self._render_bottom_center_two_line(bg_path, candidate, output_dir)
        plans.append(plan2)

        # Layout 3: Bottom-left title + small subtitle
        plan3 = self._render_bottom_left_title_subtitle(bg_path, candidate, output_dir)
        plans.append(plan3)

        return plans

    # ------------------------------------------------------------------
    # Layout 1: Bottom-left two-line
    # ------------------------------------------------------------------

    def _render_bottom_left_two_line(
        self, bg_path: str, candidate: TitleCandidate, output_dir: str
    ) -> TitleRenderPlan:
        """Default layout: title at bottom-left, max 2 lines."""
        plan = TitleRenderPlan(
            layout_name="bottom_left_two_line",
            title=candidate.title,
            highlight_text=candidate.highlight_text,
            subtitle=candidate.subtitle,
        )

        try:
            img = self._load_and_prepare(bg_path)

            # Calculate font size based on text length
            title_len = len(candidate.title)
            font_size = self._calc_title_font_size(title_len)

            # Split title into lines if needed
            lines, font_size = self._wrap_title(candidate.title, font_size)

            title_x = self.LEFT_MARGIN
            line_height = int(font_size * 1.25)
            total_height = len(lines) * line_height
            # Position at bottom of image
            title_y = self.TITLE_Y_RANGE[1] - total_height

            # Clamp Y within range
            if title_y < self.TITLE_Y_RANGE[0]:
                title_y = self.TITLE_Y_RANGE[0]

            # Render
            img = self._apply_gradient(img)
            img = self._render_title_lines(
                img, lines, candidate.highlight_text,
                title_x, title_y, font_size, line_height
            )

            # Calculate bounding box
            max_line_width = 0
            temp_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            try:
                font = ImageFont.truetype(self._font_path, font_size)
            except Exception:
                font = ImageFont.load_default()
            for line in lines:
                bbox = temp_draw.textbbox((0, 0), line, font=font)
                w = bbox[2] - bbox[0]
                if w > max_line_width:
                    max_line_width = w

            plan.title_lines = len(lines)
            plan.font_size_title = font_size
            plan.title_y = title_y
            plan.title_x = title_x
            plan.title_width_px = max_line_width
            plan.bounding_box = {
                "x": title_x, "y": title_y,
                "w": max_line_width + 20,  # padding for stroke
                "h": total_height + 20,
            }

            # Collision detection
            plan.collision_reports = self._detect_collisions(plan.bounding_box)

            # Save
            plan.rendered_path = os.path.join(output_dir, "layout_01_bottom_left_two_line.png")
            self._save_image(img, plan.rendered_path)

        except Exception as e:
            plan.rendered_path = f"ERROR: {e}"

        return plan

    # ------------------------------------------------------------------
    # Layout 2: Bottom-center two-line
    # ------------------------------------------------------------------

    def _render_bottom_center_two_line(
        self, bg_path: str, candidate: TitleCandidate, output_dir: str
    ) -> TitleRenderPlan:
        """Two-line title centered at bottom."""
        plan = TitleRenderPlan(
            layout_name="bottom_center_two_line",
            title=candidate.title,
            highlight_text=candidate.highlight_text,
            subtitle=candidate.subtitle,
        )

        try:
            img = self._load_and_prepare(bg_path)

            title_len = len(candidate.title)
            font_size = self._calc_title_font_size(title_len)
            lines, font_size = self._wrap_title(candidate.title, font_size)

            line_height = int(font_size * 1.25)
            total_height = len(lines) * line_height
            # Position at bottom of image
            title_y = self.CANVAS_HEIGHT - total_height - 120

            temp_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            try:
                font = ImageFont.truetype(self._font_path, font_size)
            except Exception:
                font = ImageFont.load_default()

            max_line_width = 0
            for line in lines:
                bbox = temp_draw.textbbox((0, 0), line, font=font)
                w = bbox[2] - bbox[0]
                if w > max_line_width:
                    max_line_width = w

            title_x = (self.CANVAS_WIDTH - max_line_width) // 2

            img = self._apply_gradient(img)
            img = self._render_title_lines(
                img, lines, candidate.highlight_text,
                title_x, title_y, font_size, line_height
            )

            plan.title_lines = len(lines)
            plan.font_size_title = font_size
            plan.title_y = title_y
            plan.title_x = title_x
            plan.title_width_px = max_line_width
            plan.bounding_box = {
                "x": title_x, "y": title_y,
                "w": max_line_width + 20,
                "h": total_height + 20,
            }
            plan.collision_reports = self._detect_collisions(plan.bounding_box)

            plan.rendered_path = os.path.join(output_dir, "layout_02_bottom_center_two_line.png")
            self._save_image(img, plan.rendered_path)

        except Exception as e:
            plan.rendered_path = f"ERROR: {e}"

        return plan

    # ------------------------------------------------------------------
    # Layout 3: Bottom-left title + small subtitle
    # ------------------------------------------------------------------

    def _render_bottom_left_title_subtitle(
        self, bg_path: str, candidate: TitleCandidate, output_dir: str
    ) -> TitleRenderPlan:
        """Main title bottom-left with small subtitle below."""
        plan = TitleRenderPlan(
            layout_name="bottom_left_title_subtitle",
            title=candidate.title,
            highlight_text=candidate.highlight_text,
            subtitle=candidate.subtitle,
        )

        try:
            img = self._load_and_prepare(bg_path)

            title_len = len(candidate.title)
            font_size = self._calc_title_font_size(title_len)
            lines, font_size = self._wrap_title(candidate.title, font_size)

            line_height = int(font_size * 1.25)
            total_height = len(lines) * line_height
            title_y = self.TITLE_Y_RANGE[0]

            img = self._apply_gradient(img)
            img = self._render_title_lines(
                img, lines, candidate.highlight_text,
                self.LEFT_MARGIN, title_y, font_size, line_height
            )

            # Render subtitle below title
            subtitle_y = title_y + total_height + 15
            # Clamp subtitle within canvas
            sub_est_height = self.SUBTITLE_FONT_SIZE * 2
            if subtitle_y + sub_est_height > self.CANVAS_HEIGHT - 20:
                subtitle_y = self.CANVAS_HEIGHT - sub_est_height - 20
            subtitle_font_size = self.SUBTITLE_FONT_SIZE
            subtitle_x = self.LEFT_MARGIN

            if candidate.subtitle:
                try:
                    sub_font = ImageFont.truetype(self._font_path, subtitle_font_size)
                except Exception:
                    sub_font = ImageFont.load_default()

                draw = ImageDraw.Draw(img)

                # Shadow
                shadow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
                shadow_draw = ImageDraw.Draw(shadow_layer)
                shadow_draw.text(
                    (subtitle_x + self.SHADOW_OFFSET[0], subtitle_y + self.SHADOW_OFFSET[1]),
                    candidate.subtitle,
                    font=sub_font, fill=self.COLOR_SHADOW,
                )
                shadow_layer = shadow_layer.filter(
                    ImageFilter.GaussianBlur(radius=14)
                )
                img = Image.alpha_composite(img, shadow_layer)

                draw = ImageDraw.Draw(img)

                # Stroke
                draw.text(
                    (subtitle_x, subtitle_y), candidate.subtitle,
                    font=sub_font, fill=self.COLOR_LIGHT_GOLD,
                    stroke_width=6, stroke_fill=self.COLOR_STROKE,
                )

                # Calculate subtitle dimensions
                sub_bbox = draw.textbbox((0, 0), candidate.subtitle, font=sub_font)
                sub_w = sub_bbox[2] - sub_bbox[0]
                sub_h = sub_bbox[3] - sub_bbox[1]
            else:
                sub_w = 0
                sub_h = 0

            # Calculate title-only bounding box for collision detection
            temp_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            try:
                font = ImageFont.truetype(self._font_path, font_size)
            except Exception:
                font = ImageFont.load_default()

            max_line_width = 0
            for line in lines:
                bbox = temp_draw.textbbox((0, 0), line, font=font)
                w = bbox[2] - bbox[0]
                if w > max_line_width:
                    max_line_width = w

            total_h_title_only = total_height  # Title only for collision

            plan.title_lines = len(lines)
            plan.font_size_title = font_size
            plan.font_size_subtitle = subtitle_font_size
            plan.title_y = title_y
            plan.title_x = self.LEFT_MARGIN
            plan.subtitle_x = subtitle_x
            plan.subtitle_y = subtitle_y
            plan.title_width_px = max_line_width
            plan.bounding_box = {
                "x": self.LEFT_MARGIN, "y": title_y,
                "w": max_line_width + 20,
                "h": total_h_title_only + 20,
            }
            plan.collision_reports = self._detect_collisions(plan.bounding_box)

            plan.rendered_path = os.path.join(output_dir, "layout_03_bottom_left_title_subtitle.png")
            self._save_image(img, plan.rendered_path)

        except Exception as e:
            plan.rendered_path = f"ERROR: {e}"

        return plan

    # ------------------------------------------------------------------
    # Core rendering helpers
    # ------------------------------------------------------------------

    def _load_and_prepare(self, bg_path: str) -> Image.Image:
        """Load background and resize to 1920x1088."""
        img = Image.open(bg_path).convert("RGBA")
        if img.size != (self.CANVAS_WIDTH, self.CANVAS_HEIGHT):
            img = img.resize((self.CANVAS_WIDTH, self.CANVAS_HEIGHT), Image.LANCZOS)
        return img

    def _calc_title_font_size(self, char_count: int) -> int:
        """Calculate optimal font size based on character count."""
        if char_count <= 8:
            return self.TITLE_FONT_MAX
        elif char_count <= 10:
            return 128
        elif char_count <= 12:
            return 120
        else:
            return self.TITLE_FONT_MIN

    def _wrap_title(self, title: str, font_size: int) -> Tuple[List[str], int]:
        """Wrap title into max 2 lines, adjusting font size if needed."""
        try:
            font = ImageFont.truetype(self._font_path, font_size)
        except Exception:
            font = ImageFont.load_default()

        temp_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))

        # Try single line
        bbox = temp_draw.textbbox((0, 0), title, font=font)
        w = bbox[2] - bbox[0]

        if w <= self.TITLE_MAX_WIDTH:
            return [title], font_size

        # Need to wrap: find split point
        mid = len(title) // 2
        # Prefer to split at even halves
        for split_at in range(mid, 2, -1):
            line1 = title[:split_at]
            line2 = title[split_at:]
            bbox1 = temp_draw.textbbox((0, 0), line1, font=font)
            bbox2 = temp_draw.textbbox((0, 0), line2, font=font)
            w1 = bbox1[2] - bbox1[0]
            w2 = bbox2[2] - bbox2[0]
            if w1 <= self.TITLE_MAX_WIDTH and w2 <= self.TITLE_MAX_WIDTH:
                return [line1, line2], font_size

        # Fallback: reduce font size and keep single line
        reduced_size = font_size - 10
        if reduced_size >= self.TITLE_FONT_MIN:
            return self._wrap_title(title, reduced_size)

        # Last resort: force split
        return [title[:mid], title[mid:]], font_size

    def _render_title_lines(
        self, img: Image.Image, lines: List[str],
        highlight_text: str, x: int, y: int, font_size: int, line_height: int
    ) -> Image.Image:
        """Render title lines with stroke, shadow, and highlight colors."""

        try:
            font = ImageFont.truetype(self._font_path, font_size)
        except Exception:
            font = ImageFont.load_default()

        draw = ImageDraw.Draw(img)

        for i, line in enumerate(lines):
            line_x = x
            line_y = y + i * line_height

            # Create shadow layer
            shadow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            shadow_draw = ImageDraw.Draw(shadow_layer)

            # Render full line shadow
            shadow_draw.text(
                (line_x + self.SHADOW_OFFSET[0], line_y + self.SHADOW_OFFSET[1]),
                line, font=font, fill=self.COLOR_SHADOW,
            )
            shadow_layer = shadow_layer.filter(
                ImageFilter.GaussianBlur(radius=16)
            )
            img = Image.alpha_composite(img, shadow_layer)
            draw = ImageDraw.Draw(img)

            if highlight_text and highlight_text in line:
                # Split line around highlight
                parts = line.split(highlight_text, 1)
                cursor_x = line_x

                for pi, part in enumerate(parts):
                    if part:
                        # Normal text with stroke
                        draw.text(
                            (cursor_x, line_y), part,
                            font=font, fill=self.COLOR_WARM_WHITE,
                            stroke_width=self.STROKE_WIDTH,
                            stroke_fill=self.COLOR_STROKE,
                        )
                        bbox = draw.textbbox((0, 0), part, font=font)
                        cursor_x += bbox[2] - bbox[0]

                    if pi < len(parts) - 1:
                        # Highlight text in dark red
                        draw.text(
                            (cursor_x, line_y), highlight_text,
                            font=font, fill=self.COLOR_DARK_RED,
                            stroke_width=self.STROKE_WIDTH,
                            stroke_fill=self.COLOR_STROKE,
                        )
                        bbox = draw.textbbox((0, 0), highlight_text, font=font)
                        cursor_x += bbox[2] - bbox[0]
            else:
                # No highlight: render entire line in warm white
                draw.text(
                    (line_x, line_y), line,
                    font=font, fill=self.COLOR_WARM_WHITE,
                    stroke_width=self.STROKE_WIDTH,
                    stroke_fill=self.COLOR_STROKE,
                )

        return img

    def _apply_gradient(self, img: Image.Image) -> Image.Image:
        """Apply a transparent gradient dark layer at the bottom.

        Uses a smooth alpha gradient (not a hard rectangular bar).
        """
        gradient = Image.new("RGBA", (self.CANVAS_WIDTH, self.GRADIENT_HEIGHT))
        pixels = gradient.load()

        for y in range(self.GRADIENT_HEIGHT):
            # Smooth ease-in-out gradient
            ratio = y / self.GRADIENT_HEIGHT
            # Use a smooth curve for alpha transition
            alpha = int(self.GRADIENT_END_ALPHA * (ratio ** 1.8))
            # Dark brown-black tint
            color = (8, 6, 4, alpha)
            for x in range(self.CANVAS_WIDTH):
                pixels[x, y] = color

        # Paste gradient at the bottom
        gradient_y = self.CANVAS_HEIGHT - self.GRADIENT_HEIGHT
        img.paste(gradient, (0, gradient_y), gradient)

        return img

    def _detect_collisions(self, bbox: dict) -> List[CollisionReport]:
        """Detect if the title bounding box overlaps with safe zones.

        Returns list of CollisionReport for face, body, and weapon zones.
        """
        bx, by = bbox["x"], bbox["y"]
        bw, bh = bbox["w"], bbox["h"]

        zones = [
            ("face", self.SAFE_FACE_ZONE),
            ("body", self.SAFE_BODY_ZONE),
            ("weapon", self.SAFE_WEAPON_ZONE),
        ]

        reports = []
        for name, (zx, zy, zw, zh) in zones:
            # Calculate overlap
            overlap_x = max(0, min(bx + bw, zx + zw) - max(bx, zx))
            overlap_y = max(0, min(by + bh, zy + zh) - max(by, zy))
            overlap_area = overlap_x * overlap_y
            zone_area = (zw - zx) * (zh - zy)

            if zone_area > 0:
                overlap_pct = overlap_area / zone_area * 100
            else:
                overlap_pct = 0.0

            if overlap_pct > 20:
                severity = "high"
            elif overlap_pct > 10:
                severity = "medium"
            elif overlap_pct > 2:
                severity = "low"
            else:
                severity = "none"

            reports.append(CollisionReport(
                zone_name=name,
                overlapped=overlap_pct > 2,
                overlap_pct=round(overlap_pct, 1),
                severity=severity,
            ))

        return reports

    def _save_image(self, img: Image.Image, path: str):
        """Save RGBA image as RGB PNG."""
        rgb_img = Image.new("RGB", img.size, (0, 0, 0))
        if img.mode == "RGBA":
            rgb_img.paste(img, mask=img.split()[3])
        else:
            rgb_img.paste(img)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        rgb_img.save(path, "PNG")
