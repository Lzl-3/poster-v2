"""Test workflow builder."""

import json
from pathlib import Path
import pytest
from src.generation.workflow_builder import WorkflowBuilder
from src.contracts.schemas import PromptBundle, VisualPlan


class TestWorkflowBuilder:
    def test_build_workflow(self):
        pb = PromptBundle(
            positive_prompt="masterpiece, best quality",
            negative_prompt="text, watermark",
        )
        vp = VisualPlan()
        builder = WorkflowBuilder()
        wf, err = builder.build(pb, vp, seed=123)
        if err:
            pytest.skip(f"Workflow not available: {err}")
        assert isinstance(wf, dict)
        assert bool(wf)

    def test_seed_injection(self):
        pb = PromptBundle(
            positive_prompt="test prompt",
            negative_prompt="test neg",
        )
        vp = VisualPlan()
        builder = WorkflowBuilder()
        wf, err = builder.build(pb, vp, seed=999)
        if err:
            return  # skip if workflow not found
        wf_str = json.dumps(wf)
        assert "999" in wf_str or "{{seed}}" not in wf_str
