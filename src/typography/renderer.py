"""Typography renderer - Pillow-based title/subtitle compositing onto background."""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter


class TypographyRenderer:
    """Render title and subtitle text onto a background image using Pillow."""

    # Multiple font search paths on Windows
    _FONT_SEARCH = [
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/msyh.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyhbd.ttf",
        "C:/Windows/Fonts/Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]

    @classmethod
    def _find_font(cls, preferred: str = "simhei.ttf") -> str:
        """Find an available TrueType font."""
        # Try preferred name
        for path in cls._FONT_SEARCH:
            if os.path.isfile(path):
                if preferred.lower() in path.lower():
                    return path
        # Fallback: first available
        for path in cls._FONT_SEARCH:
            if os.path.isfile(path):
                return path
        return "arial.ttf"  # Last resort

    @classmethod
    def render(
        cls,
        bg_path: str,
        output_path: str,
        title: str,
        subtitle: str = "",
        title_font_size: int | None = None,
        subtitle_font_size: int | None = None,
        title_color: tuple = (255, 255, 255, 255),
        subtitle_color: tuple = (200, 200, 200, 255),
        stroke_color: tuple = (0, 0, 0, 180),
        stroke_width: int = 3,
    ) -> tuple[bool, str | None]:
        """Composite title and subtitle onto background image and save.

        Returns (success_bool, error_or_none).
        """
        try:
            if not os.path.isfile(bg_path):
                return False, f"Background image not found: {bg_path}"

            img = Image.open(bg_path).convert("RGBA")
            w, h = img.size

            # Auto font sizes based on image width
            if title_font_size is None:
                title_font_size = int(w * 0.065)  # ~87px at 1344
            if subtitle_font_size is None:
                subtitle_font_size = int(w * 0.035)  # ~45px at 1344

            # Cap sizes
            title_font_size = min(title_font_size, int(w * 0.12))
            subtitle_font_size = min(subtitle_font_size, int(w * 0.06))

            font_path = cls._find_font()
            title_font = None
            subtitle_font = None
            try:
                title_font = ImageFont.truetype(font_path, title_font_size)
                subtitle_font = ImageFont.truetype(font_path, subtitle_font_size)
            except Exception:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()

            draw = ImageDraw.Draw(img)

            # ?? Title: bottom center ??
            title_bbox = draw.textbbox((0, 0), title, font=title_font, stroke_width=0)
            tw = title_bbox[2] - title_bbox[0]
            th = title_bbox[3] - title_bbox[1]

            title_y = h - int(h * 0.18) - th
            title_x = (w - tw) // 2

            # Draw stroke then fill
            if stroke_width > 0:
                draw.text(
                    (title_x, title_y), title,
                    font=title_font, fill=title_color,
                    stroke_width=stroke_width, stroke_fill=stroke_color,
                )
            else:
                draw.text((title_x, title_y), title, font=title_font, fill=title_color)

            # ?? Subtitle: below title ??
            if subtitle:
                sub_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font, stroke_width=0)
                sw = sub_bbox[2] - sub_bbox[0]

                sub_y = title_y + th + int(h * 0.02)
                sub_x = (w - sw) // 2

                if stroke_width > 0:
                    draw.text(
                        (sub_x, sub_y), subtitle,
                        font=subtitle_font, fill=subtitle_color,
                        stroke_width=max(1, stroke_width - 1),
                        stroke_fill=stroke_color,
                    )
                else:
                    draw.text((sub_x, sub_y), subtitle, font=subtitle_font, fill=subtitle_color)

            # Save
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)

            # Save as RGB PNG (remove alpha for compatibility)
            rgb_img = Image.new("RGB", img.size, (0, 0, 0))
            rgb_img.paste(img, mask=img.split()[3] if img.mode == "RGBA" else None)
            rgb_img.save(output_path, "PNG")

            return True, None
        except Exception as e:
            return False, str(e)
