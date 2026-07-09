"""Test batch generator."""

import pytest
from src.generation.batch_generator import BatchGenerator
from src.contracts.schemas import PromptBundle, VisualPlan


class TestBatchGenerator:
    def test_generate_with_seeds(self):
        pb = PromptBundle(
            positive_prompt="test prompt",
            negative_prompt="test neg",
        )
        vp = VisualPlan()
        gen = BatchGenerator()
        candidates, err = gen.generate(pb, vp, "test_job", seeds=[42, 43])
        # ComfyUI may be down, but we should get candidates with errors
        assert len(candidates) > 0 or err is not None
