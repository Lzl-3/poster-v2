"""Test prompt compiler."""

import pytest
from src.prompts.prompt_compiler import PromptCompiler
from src.contracts.schemas import (
    VisualPlan, StoryFactTable, CoverStrategyResult, Protagonist, Gender,
    CameraAngle, LightingStyle
)


class TestPromptCompiler:
    def test_compile_basic(self):
        vp = VisualPlan(
            template_id="T01",
            composition="heroic triangle",
            camera=CameraAngle.low_angle,
            lighting=LightingStyle.cinematic,
            palette=["gold", "black"],
            mood=["power", "dominance"],
            background="Xianxia world",
        )
        facts = StoryFactTable(
            protagonist=Protagonist(name="Lin Feng", gender=Gender.male, identity="swordsman"),
            visual_symbols=["sword", "dragon"],
        )
        strategy = CoverStrategyResult(main_scene="Battlefield", single_hook="revenge")

        compiler = PromptCompiler()
        bundle, err = compiler.compile(vp, facts, strategy, "Wind Revenge", "The Return")
        assert err is None
        assert len(bundle.positive_prompt) > 50
        assert "masterpiece" in bundle.positive_prompt
        assert "text" in bundle.negative_prompt
        assert "Wind Revenge" in bundle.forbidden_text_terms

    def test_compile_fallback_protagonist(self):
        vp = VisualPlan()
        facts = StoryFactTable()
        strategy = CoverStrategyResult()

        compiler = PromptCompiler()
        bundle, err = compiler.compile(vp, facts, strategy)
        assert err is None
        assert len(bundle.positive_prompt) > 0
