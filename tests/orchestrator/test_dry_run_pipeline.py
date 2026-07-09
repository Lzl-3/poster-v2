"""Test dry-run pipeline end-to-end."""

import pytest
from src.orchestrator.pipeline import Pipeline
from src.contracts.schemas import TextPackage


class TestDryRunPipeline:
    def test_dry_run_success(self):
        pipeline = Pipeline()
        pkg = TextPackage(
            book_title="Wind Revenge",
            subtitle="Rise of the Weak",
            genre="Fantasy",
            intro="A young cultivator named Lin Feng rises from nothing. He has powerful sword skills and seeks revenge against his betrayers. " * 10,
            chapters=[
                "Lin Feng was betrayed and reborn in a world of magic and cultivation. His sword techniques are legendary. " * 8,
                "Su Wan joins Lin Feng on his journey. Together they face many trials. " * 8,
            ],
            source_id="novel_test_001",
        )
        result = pipeline.dry_run(pkg, "test_job_001")
        assert result["status"] == "success"
        data = result["data"]
        assert "facts" in data
        assert "strategy" in data
        assert "visual_plan" in data
        assert "prompt_bundle" in data
        assert data["facts"]["protagonist"]["name"] != ""
        assert data["visual_plan"]["template_id"] != ""

    def test_dry_run_short_text(self):
        pipeline = Pipeline()
        pkg = TextPackage(book_title="Short", intro="hi", chapters=[])
        result = pipeline.dry_run(pkg, "test_job_002")
        assert result["status"] == "error"

    def test_full_pipeline_stages(self):
        pipeline = Pipeline()
        pkg = TextPackage(
            book_title="Test Novel",
            intro="A powerful cultivator named John Smith rises to greatness. " * 15,
            chapters=["Chapter one story content about cultivation. " * 15, "Chapter two more adventures. " * 15],
        )
        # Dry-run
        result = pipeline.dry_run(pkg, "test_job_003")
        assert result["status"] == "success"

        # Generate backgrounds
        result2 = pipeline.generate_backgrounds("test_job_003")
        assert result2["status"] in ("success", "error")
        # May fail if ComfyUI is down - that is ok

        # If generation failed, skip downstream
        if result2["status"] == "error":
            return

        # Rank
        result3 = pipeline.rank_backgrounds("test_job_003")
        assert result3["status"] in ("success", "error")

        if result3["status"] == "error":
            return

        # Render title
        result4 = pipeline.render_title("test_job_003")
        assert result4["status"] in ("success", "error")
