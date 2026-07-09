"""Build ComfyUI workflow JSON from PromptBundle + VisualPlan + seed."""

import json
import copy
from pathlib import Path
from src.contracts.schemas import PromptBundle, VisualPlan
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class WorkflowBuilder:
    """Load base ComfyUI API-format workflow and inject prompt/seed/dims."""

    def __init__(self, workflow_path: Path | None = None):
        default_path = settings.WORKFLOWS_DIR / "base_cover_workflow.json"
        self._wf_path = workflow_path or default_path
        self._base: dict = {}
        self._load()

    def _load(self):
        if self._wf_path.exists():
            with open(self._wf_path, "r", encoding="utf-8") as f:
                self._base = json.load(f)

    def build(
        self, prompt_bundle: PromptBundle, visual_plan: VisualPlan, seed: int
    ) -> tuple[dict, str | None]:
        """Inject prompts, seed, dimensions into the ComfyUI API workflow.

        Returns (workflow_dict, error_or_none).
        The returned dict has string node IDs as keys and {inputs, class_type} as values.
        """
        if not self._base:
            return {}, ErrorCode.COMFYUI_UNAVAILABLE.value

        try:
            wf = copy.deepcopy(self._base)

            w = visual_plan.format == "16:9" and settings.GEN_WIDTH or 1344
            h = visual_plan.format == "16:9" and settings.GEN_HEIGHT or 768

            for node_id, node_data in wf.items():
                inputs = node_data.get("inputs", {})

                # Walk all input values and replace placeholders
                for key, val in list(inputs.items()):
                    if isinstance(val, str):
                        val = val.replace("{{positive_prompt}}", prompt_bundle.positive_prompt)
                        val = val.replace("{{negative_prompt}}", prompt_bundle.negative_prompt)
                        val = val.replace("{{seed}}", str(seed))
                        val = val.replace("{{width}}", str(w))
                        val = val.replace("{{height}}", str(h))
                        inputs[key] = val

            return wf, None
        except Exception as e:
            return {}, str(e)
