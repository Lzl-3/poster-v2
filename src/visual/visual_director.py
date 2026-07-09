"""Map story facts + strategy into a concrete VisualPlan.
Also selects ONE definitive scene moment for the cover image."""

from typing import List, Optional
from src.contracts.schemas import (
    StoryFactTable, CoverStrategyResult, VisualPlan, SelectedScene,
    StrategyType, CameraAngle, LightingStyle, SceneMoment
)
from src.contracts.errors import ErrorCode
from src.visual.template_registry import TemplateRegistry


class VisualDirector:
    """Produce a VisualPlan from story facts and cover strategy.
    Also select exactly ONE scene moment for the final prompt."""

    # Strategy -> Template mapping
    STRATEGY_TEMPLATE = {
        StrategyType.male_power_group: "T01_male_power_group",
        StrategyType.male_female_confrontation: "T02_male_female_confrontation",
        StrategyType.counterattack_battle: "T03_counterattack_battle",
        StrategyType.identity_contrast: "T01_male_power_group",
    }

    def __init__(self, registry: TemplateRegistry | None = None):
        self._registry = registry or TemplateRegistry()

    def plan(
        self, facts: StoryFactTable, strategy: CoverStrategyResult
    ) -> tuple[VisualPlan, str | None]:
        """Create a VisualPlan from facts and strategy."""
        try:
            vp = VisualPlan()

            # Map strategy to template
            template_id = self.STRATEGY_TEMPLATE.get(
                strategy.strategy_type, "T01_male_power_group"
            )
            vp.template_id = template_id

            # Load template and apply defaults
            tmpl, _ = self._registry.get(template_id)
            if tmpl:
                vp.format = tmpl.get("format", "16:9")
                vp.composition = tmpl.get("composition", "")
                vp.camera = CameraAngle(tmpl.get("camera", "eye_level"))
                vp.protagonist_scale = tmpl.get("protagonist_scale", 0.55)
                vp.protagonist_position = tmpl.get("protagonist_position", "center")
                vp.lighting = LightingStyle(tmpl.get("lighting", "cinematic"))
                vp.palette = tmpl.get("palette", [])
                vp.title_zone = tmpl.get("title_zone", "none")
                vp.mood = tmpl.get("mood", [])

            # Determine supporting character count (max 1 for clean cover)
            sc_count = min(len(facts.female_roles), 1)
            if tmpl:
                sc_count = min(sc_count, 1)
            vp.supporting_characters = sc_count

            # Background from setting + symbols
            bg_parts = [facts.setting]
            if facts.visual_symbols:
                bg_parts.extend(facts.visual_symbols[:2])
            vp.background = ", ".join(bg_parts)

            return vp, None
        except Exception as e:
            return VisualPlan(), str(e)

    # ── Scene selection ──────────────────────────────────────────────────

    def select_scene(
        self,
        facts: StoryFactTable,
        scene_moments: Optional[List[SceneMoment]] = None,
    ) -> SelectedScene:
        """Pick exactly ONE scene moment for the cover.

        Priority:
        1. Highest importance_rank scene from scene_moments
        2. Fallback: build from facts.protagonist + facts.conflict
        """
        selected = SelectedScene()

        if scene_moments:
            # Pick the single most important scene moment
            sorted_moments = sorted(scene_moments, key=lambda m: m.importance_rank)
            best = sorted_moments[0] if sorted_moments else None

            if best:
                selected = self._build_from_moment(best, facts)

        # Fallback: build from facts if nothing selected
        if not selected.valid():
            selected = self._build_from_facts(facts)

        return selected

    @staticmethod
    def _build_from_moment(moment: SceneMoment, facts: StoryFactTable) -> SelectedScene:
        """Convert a SceneMoment into a SelectedScene."""
        proto = facts.protagonist
        secondary = ""
        if moment.characters_involved:
            # First non-protagonist character as secondary
            for ch in moment.characters_involved:
                if proto.name not in ch:
                    secondary = ch
                    break

        return SelectedScene(
            protagonist=f"{proto.appearance[:80]}" if proto.appearance else proto.name,
            secondary_character=secondary,
            action=moment.action_type.value,
            conflict=facts.conflict[:120],
            environment=f"{facts.setting}, {moment.scene_title}",
            emotion=moment.primary_emotion.value,
            foreground=moment.description[:100] if moment.description else "",
            midground=(
                f"{proto.identity} in {moment.action_type.value} stance"
                if proto.identity else ""
            ),
            background=", ".join(moment.visual_keywords[:3]) if moment.visual_keywords else "",
            camera="cinematic wide shot",
            lighting="dramatic cinematic lighting",
        )

    @staticmethod
    def _build_from_facts(facts: StoryFactTable) -> SelectedScene:
        """Build fallback SelectedScene from facts alone."""
        proto = facts.protagonist
        return SelectedScene(
            protagonist=f"{proto.appearance[:80]}" if proto.appearance else proto.name,
            secondary_character=(
                facts.female_roles[0] if facts.female_roles else ""
            ),
            action="dramatic confrontation",
            conflict=facts.conflict[:120],
            environment=facts.setting,
            emotion="tension",
            foreground=f"{proto.identity} in dynamic pose" if proto.identity else "",
            midground="cinematic composition with depth",
            background=", ".join(facts.visual_symbols[:3]) if facts.visual_symbols else "",
            camera="cinematic wide shot, eye level",
            lighting="dramatic cinematic lighting",
        )
