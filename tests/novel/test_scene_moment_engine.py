"""Test Scene Moment Engine."""

import pytest
from src.novel.scene_moment_engine import SceneMomentEngine
from src.contracts.schemas import (
    TextPackage, SceneMoment, MomentEmotion, ActionType
)


class TestSceneMomentEngine:
    """Unit tests for SceneMomentEngine."""

    # --- Heuristic-only tests (no network) ---

    def test_extract_basic_chinese(self):
        text = (
            "林风站在悬崖边，怒火中燃。他要复仇！"
            "对面是背叛他的师兄。"
            "月光洒在他的脸上，他感到一阵希望。"
        )
        pkg = TextPackage(book_title="Test", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        assert len(moments) > 0

    def test_extract_english(self):
        text = (
            "John stood with rage. His ally had betrayed him completely. "
            "Moonlight spilled as hope flickered in his heart. "
        )
        pkg = TextPackage(book_title="Sword", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        assert len(moments) > 0

    def test_extract_empty_text(self):
        pkg = TextPackage(book_title="Empty", intro="Short.", chapters=[])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        assert isinstance(moments, list)

    def test_max_moments_limit(self):
        text = (
            "rage betrayal. hope confrontation. despair discovery. "
            "fear awakening. triumph battle. determination sacrifice."
        )
        pkg = TextPackage(book_title="Many", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=3)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        assert len(moments) <= 3

    def test_schema_validity(self):
        text = "rage and betrayal scene. confrontation with determination."
        pkg = TextPackage(book_title="Val", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        for m in moments:
            assert isinstance(m, SceneMoment)
            assert m.moment_id != ""
            assert m.scene_title != ""
            assert isinstance(m.primary_emotion, MomentEmotion)
            assert isinstance(m.action_type, ActionType)
            assert 1 <= m.importance_rank <= 5

    def test_moments_serializable(self):
        text = "rage and betrayal. battle climax."
        pkg = TextPackage(book_title="Test", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        for m in moments:
            d = m.model_dump()
            assert "moment_id" in d
            assert "scene_title" in d

    def test_integration_with_compiler(self):
        from src.prompts.prompt_compiler import PromptCompiler
        from src.contracts.schemas import (
            VisualPlan, StoryFactTable, CoverStrategyResult,
            Protagonist, Gender, CameraAngle, LightingStyle
        )
        text = "rage and betrayal. The battle climax approaches. hope discovery."
        pkg = TextPackage(book_title="Wind", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None

        vp = VisualPlan(
            template_id="T01", composition="heroic",
            camera=CameraAngle.low_angle,
            lighting=LightingStyle.cinematic,
            palette=["gold"], mood=["power"], background="world"
        )
        facts = StoryFactTable(
            protagonist=Protagonist(name="Lin", gender=Gender.male),
            visual_symbols=["sword"]
        )
        strategy = CoverStrategyResult(main_scene="Field")

        compiler = PromptCompiler()
        bundle_no, _ = compiler.compile(vp, facts, strategy, "Wind")
        bundle_with, _ = compiler.compile(vp, facts, strategy, "Wind", scene_moments=moments)
        assert len(bundle_with.positive_prompt) >= len(bundle_no.positive_prompt)

    # --- Character extraction precision ---

    def test_character_extraction_no_noise(self):
        text = (
            "林风站在悬崖边，怒火中燃。"
            "对面是背叛他的师兄。"
            "月光洒在他的脸上，他感到一阵希望。"
            "这一刻，他决定离开宗门。"
        )
        pkg = TextPackage(book_title="Test", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None

        noise = [
            "是背叛", "一阵", "一阵希",
            "光洒在", "踏上新", "感到",
            "这一刻", "悬崖边",
        ]
        for m in moments:
            for n in noise:
                assert n not in m.characters_involved, f"Noise '{n}'"
        all_chars = set()
        for m in moments:
            all_chars.update(m.characters_involved)
        assert "林风" in all_chars, f"Missing Lin Feng: {all_chars}"

    # --- Qwen path tests (mocked) ---

    def test_fallback_when_qwen_unavailable(self, monkeypatch):
        import requests
        def mock_post(*a, **kw):
            raise requests.exceptions.ConnectionError("offline")
        monkeypatch.setattr(requests, "post", mock_post)

        text = "rage betrayal. hope discovery. battle climax."
        pkg = TextPackage(book_title="Fb", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract(pkg)
        assert err is None
        assert len(moments) > 0

    def test_llm_path_does_not_crash(self, monkeypatch):
        import requests
        def mock_post(*a, **kw):
            raise requests.exceptions.ConnectionError("offline")
        monkeypatch.setattr(requests, "post", mock_post)

        text = "A dramatic scene unfolds. confrontation and sacrifice."
        pkg = TextPackage(book_title="Cr", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract(pkg)
        assert err is None
        assert isinstance(moments, list)

    def test_extract_heuristic_only_api(self):
        text = "rage. confrontation. betrayal scene with John."
        pkg = TextPackage(book_title="Heu", intro=text, chapters=[text])
        engine = SceneMomentEngine(max_moments=5)
        moments, err = engine.extract_heuristic_only(pkg)
        assert err is None
        assert len(moments) > 0
