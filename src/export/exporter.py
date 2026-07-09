"""Export final poster image — clean cover mode (no typography overlay)."""

import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional
from src.contracts.schemas import (
    FinalQualityReport, ExportPackage, TraceMetadata, VisualPlan, SelectedScene
)
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class Exporter:
    """Export final clean cover image to output directory with metadata."""

    def __init__(self, output_dir: Path | None = None):
        self.output_dir = output_dir or settings.OUTPUT_DIR
        self.generated_dir = Path(self.output_dir).parent / "generated"
        self.meta_dir = Path(self.output_dir).parent / "metadata"
        self.generated_dir.mkdir(parents=True, exist_ok=True)
        self.meta_dir.mkdir(parents=True, exist_ok=True)

    def export(
        self,
        job_id: str,
        background_path: str,
        quality_report: FinalQualityReport,
        visual_plan: VisualPlan,
        novel_id: str = "",
        title: str = "",
        subtitle: str = "",
        seed: int = 0,
        prompt_version: str = "",
        image_score: float = 0.0,
        selected_scene: Optional[SelectedScene] = None,
    ) -> tuple[ExportPackage, str | None]:
        """Export clean cover (no title compositing).

        Output path: data/generated/<novel_id>_cover_clean_<index>.png
        """
        try:
            src_path = Path(background_path)

            # ── Determine output index ──
            existing = list(self.generated_dir.glob(
                f"{novel_id}_cover_clean_*.png"
            )) if novel_id else []
            index = len(existing) + 1

            # ── Copy clean cover to generated dir ──
            clean_filename = f"{novel_id}_cover_clean_{index}.png" if novel_id else f"{job_id}_cover_clean_{index}.png"
            final_path = self.generated_dir / clean_filename
            if src_path.exists():
                shutil.copy2(src_path, final_path)
            else:
                final_path.touch()

            # ── Build metadata ──
            metadata = TraceMetadata(
                workflow_version="cover-v2.0-clean",
                model="Qwen_Qwen3.5-9B-Q4_K_M.gguf",
                seed=seed,
                prompt_version=prompt_version,
                template=visual_plan.template_id,
                image_score=image_score,
                title_font="none",
                created_at=datetime.now().isoformat(),
            )

            meta_path = self.meta_dir / f"{job_id}_metadata.json"
            meta_data = {
                "job_id": job_id,
                "novel_id": novel_id,
                "title": title or None,
                "subtitle": subtitle or None,
                "trace": metadata.model_dump(),
                "quality": quality_report.model_dump(),
                "final_path": str(final_path),
                "selected_scene": selected_scene.model_dump() if selected_scene else None,
                "mode": "clean_cover",
            }
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(meta_data, f, ensure_ascii=False, indent=2)

            pkg = ExportPackage(
                job_id=job_id,
                image_path=str(final_path),
                metadata_path=str(meta_path),
                format="png",
                width=1344,
                height=768,
            )

            return pkg, None
        except Exception as e:
            return ExportPackage(), str(e)
