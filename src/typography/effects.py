"""Text effects - drop shadow, glow, outline for title rendering."""

from typing import Dict, Any


class TextEffects:
    """Define and apply text visual effects for titles."""

    EFFECTS_MAP = {
        "drop_shadow": {
            "shadow_offset": (4, 4),
            "shadow_color": (0, 0, 0, 128),
            "shadow_blur": 8,
        },
        "outer_glow": {
            "glow_color": (255, 255, 255, 60),
            "glow_radius": 12,
            "glow_spread": 6,
        },
        "stroke": {
            "stroke_width": 3,
            "stroke_color": (0, 0, 0, 200),
        },
        "gradient_fill": {
            "gradient_start": (255, 215, 0),
            "gradient_end": (255, 140, 0),
        },
    }

    @classmethod
    def get_effect(cls, name: str) -> Dict[str, Any]:
        """Get effect parameters by name."""
        return cls.EFFECTS_MAP.get(name, {})

    @classmethod
    def list_effects(cls) -> list:
        return list(cls.EFFECTS_MAP.keys())

    @classmethod
    def apply(
        cls, effect_names: list, title_color: str = "#FFFFFF"
    ) -> Dict[str, Any]:
        """Apply multiple effects and return combined params."""
        params = {}
        for name in effect_names:
            if name in cls.EFFECTS_MAP:
                params[name] = cls.EFFECTS_MAP[name]
        return params
