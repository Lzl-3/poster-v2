"""Compile VisualPlan + facts into structured ComfyUI prompts — clean cover (no text)."""

from typing import List, Optional
from src.contracts.schemas import (
    StoryFactTable, VisualPlan, PromptBundle, CoverStrategyResult, SceneMoment, SelectedScene
)
from src.contracts.errors import ErrorCode


# ── Quality anchor prompt (uniform across all covers) ──────────────────────
QUALITY_ANCHOR = (
    "masterpiece, best quality, highly detailed, 8k, "
    "high-end Chinese costume drama still, "
    "cinematic live-action realism, "
    "realistic human anatomy, "
    "natural facial proportions, "
    "detailed skin texture, "
    "individual hair strands, "
    "layered fabric materials, "
    "fine embroidery, "
    "natural cloth folds, "
    "physically accurate metal reflections, "
    "realistic weapon structure, "
    "controlled cinematic lighting, "
    "foreground midground background separation, "
    "subtle film grain, "
    "coherent color grading, "
    "premium streaming drama key visual, "
    "single decisive story moment, "
    "full-frame composition, "
    "no reserved text area"
)

# ── Base negative prompts (always applied) ─────────────────────────────────
BASE_NEGATIVE = [
    # -- no text/watermark --
    "text", "title", "subtitle", "caption", "letters", "words", "typography",
    "Chinese characters", "English letters", "logo", "watermark", "signature",
    "poster text", "UI elements", "frame", "border",
    "speech bubble", "menu bar",
    # -- no duplicate characters --
    "duplicate person", "cloned face", "same face", "repeated character",
    "character lineup", "character sheet", "triptych", "collage", "split screen",
    "anime", "manga", "cartoon", "game character selection screen",
    # -- anatomy & quality --
    "plastic skin", "wax figure", "fake CGI",
    "bad anatomy", "deformed hands", "extra fingers", "missing fingers",
    "deformed", "disfigured", "poorly drawn",
    "extra limbs", "fused fingers", "mutated",
    "low quality", "blurry", "jpeg artifacts", "grainy",
    # -- weapons & costume --
    "malformed weapon", "bent sword", "floating weapon",
    "messy costume texture", "random glowing patterns",
    "fake blood splash",
    # -- empty zones --
    "empty bottom area", "blank title area",
    # -- safety --
    "nsfw", "nude", "naked",
]


class PromptCompiler:
    """Build positive and negative prompts for image generation — clean covers only."""

    def compile(
        self,
        visual_plan: VisualPlan,
        facts: StoryFactTable,
        strategy: CoverStrategyResult,
        book_title: str = "",
        subtitle: str = "",
        scene_moments: Optional[List[SceneMoment]] = None,
        selected_scene: Optional[SelectedScene] = None,
    ) -> tuple[PromptBundle, str | None]:
        """Compile visual plan into prompt bundle for clean (text-free) cover."""
        try:
            bundle = PromptBundle()

            # ═══════════════════ Positive prompt ═══════════════════
            parts = []

            # (1) Quality anchor — always prepended
            parts.append(QUALITY_ANCHOR)

            # (2) Composition from visual plan
            if visual_plan.composition:
                parts.append(visual_plan.composition)

            # (3) Lighting
            if visual_plan.lighting:
                parts.append(
                    f"{visual_plan.lighting.value} lighting, "
                    "volumetric lighting, cinematic rim light"
                )

            # (4) Selected scene (primary) — exactly ONE story moment
            if selected_scene and selected_scene.valid():
                self._append_selected_scene(parts, selected_scene)
            else:
                # fallback: legacy protagonist + scene description
                self._append_protagonist(parts, facts)
                if strategy.main_scene:
                    parts.append(strategy.main_scene)

            # (5) Background
            if visual_plan.background:
                parts.append(f"background: {visual_plan.background}")

            # (6) Palette
            if visual_plan.palette:
                parts.append(
                    f"color palette: {', '.join(visual_plan.palette)}"
                )

            # (7) Mood
            if visual_plan.mood:
                parts.append(f"mood: {', '.join(visual_plan.mood)}")

            # (8) Symbols
            if facts.visual_symbols:
                parts.append(
                    f"visual symbols: {', '.join(facts.visual_symbols[:3])}"
                )

            # (9) Format — full-frame, no reserved text area
            parts.append(
                f"{visual_plan.format} aspect ratio, cinematic wide shot, "
                "full-frame composition, no empty space for text"
            )

            # (10) Narrative tension hint (no multiple scenes)
            parts.append("narrative tension, dramatic atmosphere")

            bundle.positive_prompt = ", ".join(parts)

            # ═══════════════════ Negative prompt ═══════════════════
            neg_parts = list(BASE_NEGATIVE)
            neg_parts.extend(facts.visual_forbidden)
            bundle.negative_prompt = ", ".join(neg_parts)

            # Forbidden text terms (book title etc should NOT appear in image)
            forbidden = [book_title, subtitle] if book_title else []
            forbidden = [t for t in forbidden if t]
            bundle.forbidden_text_terms = forbidden

            bundle.prompt_version = "prompt-v2-clean"

            return bundle, None
        except Exception as e:
            return PromptBundle(), str(e)

    # ── helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _append_protagonist(parts: list, facts: StoryFactTable) -> None:
        """Append protagonist description (legacy fallback)."""
        proto = facts.protagonist
        if proto.name and not proto.name.startswith("ERROR"):
            gender_str = "male" if proto.gender.value == "male" else "female"
            if proto.age_group.value != "unknown":
                parts.append(f"{proto.age_group.value} {gender_str}")
            if proto.identity:
                parts.append(proto.identity)
            if proto.appearance:
                parts.append(proto.appearance[:100])

    @staticmethod
    def _append_selected_scene(parts: list, scene: SelectedScene) -> None:
        """Build prompt from a single selected_scene."""
        if scene.protagonist:
            parts.append(f"protagonist: {scene.protagonist}")
        if scene.secondary_character:
            parts.append(f"secondary: {scene.secondary_character}")
        if scene.action:
            parts.append(f"action: {scene.action}")
        if scene.conflict:
            parts.append(f"conflict: {scene.conflict}")
        if scene.environment:
            parts.append(f"environment: {scene.environment}")
        if scene.emotion:
            parts.append(f"emotion: {scene.emotion}")
        if scene.foreground:
            parts.append(f"foreground: {scene.foreground}")
        if scene.midground:
            parts.append(f"midground: {scene.midground}")
        if scene.background:
            parts.append(f"background detail: {scene.background}")
        if scene.camera:
            parts.append(f"camera: {scene.camera}")
        if scene.lighting:
            parts.append(f"lighting detail: {scene.lighting}")
