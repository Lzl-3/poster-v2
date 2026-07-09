"""Batch generate background images from multiple seeds and save to disk."""

import time
from typing import List
from pathlib import Path
from src.contracts.schemas import (
    PromptBundle, VisualPlan, ComfyUICandidate
)
from src.contracts.errors import ErrorCode
from src.config.settings import settings
from src.generation.comfy_client import ComfyUIClient
from src.generation.workflow_builder import WorkflowBuilder


class BatchGenerator:
    """Generate multiple image candidates with different seeds."""

    def __init__(
        self,
        client: ComfyUIClient | None = None,
        builder: WorkflowBuilder | None = None,
    ):
        self.client = client or ComfyUIClient()
        self.builder = builder or WorkflowBuilder()
        self.output_dir = settings.OUTPUT_DIR / "backgrounds"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        prompt_bundle: PromptBundle,
        visual_plan: VisualPlan,
        job_id: str,
        seeds: List[int] | None = None,
    ) -> tuple[List[ComfyUICandidate], str | None]:
        """Generate images for seeds. Returns (candidates, error_or_none)."""
        if seeds is None:
            seeds = settings.DEFAULT_SEEDS

        candidates: List[ComfyUICandidate] = []
        errors: List[str] = []

        for i, seed in enumerate(seeds):
            t_start = time.time()
            try:
                wf, err = self.builder.build(prompt_bundle, visual_plan, seed)
                if err:
                    errors.append(f"seed={seed}: {err}")
                    continue

                # Submit + wait
                result, gen_err = self.client.generate(wf)

                candidate = ComfyUICandidate(
                    candidate_id=f"{job_id}_{visual_plan.template_id}_seed{seed}_{prompt_bundle.prompt_version}",
                    template_id=visual_plan.template_id,
                    seed=seed,
                    prompt_version=prompt_bundle.prompt_version,
                    image_path="",
                    has_text=False,
                    width=settings.GEN_WIDTH,
                    height=settings.GEN_HEIGHT,
                    workflow_version="cover-v1.0",
                )

                if gen_err or not result:
                    candidate.has_text = True
                    errors.append(f"seed={seed}: gen_error={gen_err}")
                    candidates.append(candidate)
                    continue

                # Download image
                save_path = str(self.output_dir / f"{job_id}_seed{seed}.png")
                ok, dl_err = self.client.download_image(result, save_path)
                if ok:
                    candidate.image_path = save_path
                    candidate.has_text = False
                    print(f"  [OK] seed={seed} saved to {save_path} ({time.time()-t_start:.1f}s)")
                else:
                    candidate.has_text = True
                    errors.append(f"seed={seed}: download_error={dl_err}")
                    print(f"  [FAIL] seed={seed}: {dl_err}")

                candidates.append(candidate)

            except Exception as e:
                errors.append(f"seed={seed}: {str(e)}")
                print(f"  [ERR] seed={seed}: {e}")

        if not candidates:
            return [], ErrorCode.NO_CANDIDATES.value

        return candidates, None
