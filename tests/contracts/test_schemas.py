"""Test all schema models."""

import pytest
from src.contracts.schemas import (
    TextPackage, StoryFactTable, CoverStrategyResult,
    VisualPlan, PromptBundle, ComfyUICandidate, ImageScore,
    TypographyRender, FinalQualityReport, ExportPackage,
    TraceMetadata, JobRecord, Protagonist, Gender, AgeGroup,
    StrategyType, CameraAngle, LightingStyle, JobStatus, ModelName
)


class TestTextPackage:
    def test_create_minimal(self):
        pkg = TextPackage(book_title="Test Novel")
        assert pkg.book_title == "Test Novel"
        assert pkg.subtitle == ""
        assert pkg.chapters == []

    def test_create_full(self):
        pkg = TextPackage(
            book_title="Sword Art",
            subtitle="The Return",
            genre="Fantasy",
            intro="A great story begins.",
            chapters=["Chapter 1", "Chapter 2"],
            source_id="novel_001"
        )
        assert pkg.genre == "Fantasy"
        assert len(pkg.chapters) == 2
        assert pkg.source_id == "novel_001"

    def test_serialize(self):
        pkg = TextPackage(book_title="Test", subtitle="Sub")
        d = pkg.model_dump()
        assert d["book_title"] == "Test"
        assert d["subtitle"] == "Sub"


class TestStoryFactTable:
    def test_defaults(self):
        facts = StoryFactTable()
        assert facts.protagonist.name.startswith("ERROR")
        assert facts.female_roles == []
        assert facts.conflict == ""

    def test_full_facts(self):
        p = Protagonist(name="Lin Feng", gender=Gender.male, age_group=AgeGroup.young_adult)
        facts = StoryFactTable(
            protagonist=p,
            female_roles=["Su Wan", "Qin Xue"],
            conflict="revenge",
            setting="Xianxia World",
            visual_symbols=["sword", "dragon"],
            visual_forbidden=["modern buildings"],
        )
        assert facts.protagonist.name == "Lin Feng"
        assert len(facts.female_roles) == 2
        assert facts.conflict == "revenge"


class TestCoverStrategyResult:
    def test_defaults(self):
        cs = CoverStrategyResult()
        assert cs.strategy_type == StrategyType.identity_contrast
        assert cs.main_character == ""

    def test_complete(self):
        cs = CoverStrategyResult(
            strategy_type=StrategyType.counterattack_battle,
            main_character="Lin Feng",
            single_hook="????",
            main_scene="Battlefield",
            relationship_group="Lin + Su + Qin",
            primary_symbol="sword",
            excluded_elements=["text", "logo"],
        )
        assert cs.strategy_type == StrategyType.counterattack_battle


class TestVisualPlan:
    def test_defaults(self):
        vp = VisualPlan()
        assert vp.template_id == "T01_male_power_group"
        assert vp.format == "16:9"
        assert vp.camera == CameraAngle.eye_level

    def test_complete(self):
        vp = VisualPlan(
            template_id="T02_male_female_confrontation",
            composition="diagonal split",
            camera=CameraAngle.low_angle,
            palette=["red", "black", "gold"],
            title_zone="bottom_center_clean",
            mood=["tension", "power"],
        )
        assert vp.camera == CameraAngle.low_angle
        assert len(vp.palette) == 3
        assert vp.title_zone == "bottom_center_clean"


class TestPromptBundle:
    def test_create(self):
        pb = PromptBundle(
            positive_prompt="masterpiece, best quality",
            negative_prompt="text, watermark",
            prompt_version="prompt-v1",
        )
        assert pb.prompt_version == "prompt-v1"
        assert "masterpiece" in pb.positive_prompt


class TestComfyUICandidate:
    def test_create(self):
        c = ComfyUICandidate(
            candidate_id="job001_T01_seed123",
            template_id="T01",
            seed=123,
            prompt_version="prompt-v1",
            image_path="/tmp/img.png",
            width=1344, height=768,
        )
        assert c.seed == 123
        assert c.width == 1344


class TestImageScore:
    def test_accepted(self):
        s = ImageScore(
            candidate_id="c1",
            accepted=True,
            total_score=91.5,
            scores={"face_quality": 90},
        )
        assert s.accepted is True
        assert s.total_score == 91.5

    def test_rejected(self):
        s = ImageScore(
            candidate_id="c2",
            accepted=False,
            total_score=60.0,
            reject_reasons=["low_face_quality"],
        )
        assert s.accepted is False
        assert len(s.reject_reasons) == 1


class TestFinalQualityReport:
    def test_passed(self):
        r = FinalQualityReport(
            candidate_id="c1",
            passed=True,
            checks={"title_present": True},
            overall_score=95.0,
        )
        assert r.passed is True

    def test_failed(self):
        r = FinalQualityReport(
            candidate_id="c2",
            passed=False,
            overall_score=50.0,
            issues=["title_missing"],
        )
        assert r.passed is False


class TestExportPackage:
    def test_create(self):
        ep = ExportPackage(
            job_id="job001",
            image_path="/out/img.png",
            metadata_path="/out/meta.json",
            format="png",
            width=1344,
            height=768,
        )
        assert ep.format == "png"
        assert ep.job_id == "job001"


class TestTraceMetadata:
    def test_create(self):
        tm = TraceMetadata(
            workflow_version="cover-v1.0",
            model="qwen-local",
            seed=182736,
            template="T01_male_power_group",
            image_score=91.5,
            title_font="arial.ttf",
        )
        assert tm.seed == 182736
        assert tm.template == "T01_male_power_group"


class TestJobRecord:
    def test_create(self):
        jr = JobRecord(job_id="j001")
        assert jr.status == JobStatus.pending
        assert jr.job_id == "j001"

    def test_update_status(self):
        jr = JobRecord(job_id="j002")
        jr.status = JobStatus.running
        assert jr.status == JobStatus.running


class TestEnums:
    def test_gender(self):
        assert Gender.male.value == "male"

    def test_strategy_type(self):
        assert StrategyType.identity_contrast.value == "identity_contrast"

    def test_model_name(self):
        assert ModelName.gpt.value == "gpt"
        assert ModelName.qwen.value == "qwen"
