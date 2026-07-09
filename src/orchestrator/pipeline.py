"""Main pipeline orchestrator for poster generation."""

from typing import Optional
from src.contracts.schemas import (
    TextPackage, StoryFactTable, CoverStrategyResult,
    VisualPlan, PromptBundle, ComfyUICandidate, ImageScore,
    TypographyRender, FinalQualityReport, ExportPackage,
    JobRecord, JobStatus, ExtractionResult, ExtractionStatus
)
from src.contracts.responses import success, error
from src.contracts.errors import ErrorCode
from src.config.settings import settings
from src.novel.text_cleaner import TextCleaner
from src.novel.fact_extractor import FactExtractor
from src.novel.scene_moment_engine import SceneMomentEngine
from src.strategy.cover_strategy import CoverStrategist
from src.visual.template_registry import TemplateRegistry
from src.visual.visual_director import VisualDirector
from src.prompts.prompt_compiler import PromptCompiler
from src.generation.comfy_client import ComfyUIClient
from src.generation.workflow_builder import WorkflowBuilder
from src.generation.batch_generator import BatchGenerator
from src.ranking.image_ranker import ImageRanker
from src.typography.font_registry import FontRegistry
from src.typography.text_validator import TextValidator
from src.typography.layout_engine import LayoutEngine
from src.export.exporter import Exporter
from src.export.final_qc import FinalQC
from src.orchestrator.jobs import JobStore


class Pipeline:
    """Full poster generation pipeline."""

    def __init__(self):
        self.cleaner = TextCleaner()
        self.extractor = FactExtractor()
        self.moments = SceneMomentEngine(max_moments=5)
        self.strategist = CoverStrategist()
        self.registry = TemplateRegistry()
        self.director = VisualDirector(self.registry)
        self.compiler = PromptCompiler()
        self.client = ComfyUIClient()
        self.builder = WorkflowBuilder()
        self.generator = BatchGenerator(self.client, self.builder)
        self.ranker = ImageRanker()
        self.fonts = FontRegistry()
        self.validator = TextValidator()
        self.layout = LayoutEngine()
        self.exporter = Exporter()
        self.qc = FinalQC()
        self.jobs = JobStore()

        # Track extraction status for blocking
        self._extraction_result: Optional[ExtractionResult] = None

    # ==================================================================
    # Generation blocking check
    # ==================================================================

    def _check_extraction_ok(self, allow_degraded: bool = False) -> tuple[bool, str]:
        """Check if extraction is valid enough to proceed to image generation.

        Returns (ok, reason).
        """
        if self._extraction_result is None:
            return False, "No extraction result available"

        er = self._extraction_result

        if er.status == ExtractionStatus.failed:
            return False, f"Extraction failed: {er.error or 'unknown error'}"

        if not er.schema_valid:
            return False, f"Schema invalid: missing {er.missing_fields}"

        if er.source != "llm" and not allow_degraded:
            return False, (
                f"Extraction source is '{er.source}', not 'llm'. "
                "Set allow_degraded_generation=true to override."
            )

        if er.fallback_triggered and not allow_degraded:
            return False, "Heuristic fallback triggered. Set allow_degraded_generation=true to override."

        return True, ""

    # ------------------------------------------------------------------
    # Dry-run
    # ------------------------------------------------------------------

    def dry_run(self, pkg: TextPackage, job_id: str, allow_degraded: bool = False) -> dict:
        """Run understanding + visual planning only. No image generation."""
        try:
            # Stage 1: Clean
            pkg, err = self.cleaner.process(pkg)
            if err:
                return error(err)

            # Stage 2: Extract facts (returns ExtractionResult now)
            extraction = self.extractor.extract(pkg)
            self._extraction_result = extraction

            # Log extraction details
            self.jobs.update(job_id, facts=extraction.facts, stage="facts_done")
            self.jobs._store_extraction_meta(job_id, extraction)

            if extraction.status == ExtractionStatus.failed:
                return error(f"Fact extraction failed: {extraction.error or 'unknown'}")

            if extraction.source != "llm":
                msg = f"Fact extraction source={extraction.source} (not llm). "
                msg += "Heuristic/degraded mode is NOT default. "
                if not allow_degraded:
                    msg += "Pipeline blocked. Set ALLOW_HEURISTIC_FALLBACK=true or pass allow_degraded=true."
                    return error(msg)

            # Stage 3: Strategy
            strategy, err = self.strategist.determine(extraction.facts)
            if err:
                self.jobs.update(job_id, strategy=strategy, stage="strategy_failed", error_message=err)
                return error(err)
            self.jobs.update(job_id, strategy=strategy, stage="strategy_done")

            # Stage 4: Visual plan
            visual_plan, err = self.director.plan(extraction.facts, strategy)
            if err:
                self.jobs.update(job_id, visual_plan=visual_plan, stage="visual_failed", error_message=err)
                return error(err)
            self.jobs.update(job_id, visual_plan=visual_plan, stage="visual_done")

            # Stage 4.5: Scene Moment Extraction (non-blocking)
            scene_moments_list = []
            try:
                scene_moments_list, _ = self.moments.extract(pkg)
                self.jobs.update(job_id, scene_moments=scene_moments_list, stage="scene_moments_done")
            except Exception:
                pass

            # Stage 5: Prompts
            prompt_bundle, err = self.compiler.compile(
                visual_plan, extraction.facts, strategy, pkg.book_title, pkg.subtitle,
                scene_moments=scene_moments_list if scene_moments_list else None
            )
            if err:
                self.jobs.update(job_id, prompt_bundle=prompt_bundle, stage="prompt_failed", error_message=err)
                return error(err)
            self.jobs.update(job_id, prompt_bundle=prompt_bundle, stage="prompt_done")

            return success({
                "job_id": job_id,
                "extraction_status": extraction.status.value,
                "extraction_source": extraction.source,
                "extraction_confidence": extraction.confidence,
                "schema_valid": extraction.schema_valid,
                "missing_fields": extraction.missing_fields,
                "evidence_count": len(extraction.evidence),
                "facts": extraction.facts.model_dump(),
                "strategy": strategy.model_dump(),
                "visual_plan": visual_plan.model_dump(),
                "prompt_bundle": prompt_bundle.model_dump(),
            })

        except Exception as e:
            return error(str(e))

    # ------------------------------------------------------------------
    # Full-run steps
    # ------------------------------------------------------------------

    def generate_backgrounds(self, job_id: str, seeds: list | None = None, allow_degraded: bool = False) -> dict:
        """Generate background images from stored plan."""
        # Pre-generation block
        ok, reason = self._check_extraction_ok(allow_degraded=allow_degraded)
        if not ok:
            return error(f"Generation blocked: {reason}")

        rec, err = self.jobs.get(job_id)
        if err:
            return error(err)
        if not rec or not rec.prompt_bundle or not rec.visual_plan:
            return error("No prompt/visual plan. Run dry-run first.")

        self.jobs.set_status(job_id, JobStatus.running)

        candidates, err = self.generator.generate(
            rec.prompt_bundle, rec.visual_plan, job_id, seeds
        )
        if err:
            self.jobs.set_status(job_id, JobStatus.failed, err)
            return error(err)

        self.jobs.update(job_id, candidates=candidates, stage="generation_done")
        return success({
            "job_id": job_id,
            "candidates": [c.model_dump() for c in candidates],
        })

    def rank_backgrounds(self, job_id: str) -> dict:
        """Rank and filter generated candidates."""
        rec, err = self.jobs.get(job_id)
        if err:
            return error(err)
        if not rec or not rec.candidates:
            return error("No candidates. Run generate-backgrounds first.")

        scores, err = self.ranker.rank(rec.candidates)
        if err:
            self.jobs.set_status(job_id, JobStatus.failed, err)
            return error(err)

        self.jobs.update(job_id, scores=scores, stage="ranking_done")
        accepted = [s for s in scores if s.accepted]
        return success({
            "job_id": job_id,
            "best_score": accepted[0].model_dump() if accepted else None,
            "all_scores": [s.model_dump() for s in scores],
            "accepted_count": len(accepted),
            "rejected_count": len(scores) - len(accepted),
        })

    def render_title(self, job_id: str) -> dict:
        """Render title on best background."""
        rec, err = self.jobs.get(job_id)
        if err:
            return error(err)

        pkg = rec.input_snapshot
        if not pkg:
            return error("No input snapshot.")

        best_score = None
        for s in (rec.scores or []):
            if s.accepted:
                best_score = s
                break
        if not best_score:
            return error("No accepted candidates.")

        if not rec.visual_plan:
            return error("No visual plan.")

        typography, err = self.layout.compute_layout(
            best_score.candidate_id, pkg.book_title, pkg.subtitle,
            rec.visual_plan, "arial.ttf"
        )
        if err:
            return error(err)

        self.jobs.update(job_id, typography=typography, stage="typography_done")
        return success({"job_id": job_id, "typography": typography.model_dump()})

    def final_qc(self, job_id: str) -> dict:
        """Run final quality check."""
        rec, err = self.jobs.get(job_id)
        if err:
            return error(err)

        pkg = rec.input_snapshot
        if not pkg or not rec.visual_plan:
            return error("No plan data.")

        report, err = self.qc.check(
            job_id, pkg.book_title, pkg.subtitle,
            rec.visual_plan
        )
        if err:
            self.jobs.update(job_id, quality_report=report, stage="qc_failed", error_message=err)
            return error(err)

        self.jobs.update(job_id, quality_report=report, stage="qc_done")
        return success({"job_id": job_id, "quality_report": report.model_dump()})

    def export(self, job_id: str) -> dict:
        """Export final poster with metadata."""
        rec, err = self.jobs.get(job_id)
        if err:
            return error(err)

        pkg = rec.input_snapshot
        if not pkg:
            return error("No input snapshot.")

        best_score = next((s for s in (rec.scores or []) if s.accepted), None)
        best_candidate = next(
            (c for c in (rec.candidates or []) if c.candidate_id == (best_score.candidate_id if best_score else "")),
            None
        )

        bg_path = best_candidate.image_path if best_candidate else ""
        typo = rec.typography or TypographyRender()
        qr = rec.quality_report or FinalQualityReport()
        vp = rec.visual_plan or VisualPlan()

        export_pkg, err = self.exporter.export(
            job_id, bg_path, typo, qr, vp,
            title=pkg.book_title, subtitle=pkg.subtitle,
            seed=best_candidate.seed if best_candidate else 0,
            prompt_version=best_candidate.prompt_version if best_candidate else "",
            image_score=best_score.total_score if best_score else 0.0,
        )
        if err:
            return error(err)

        self.jobs.update(job_id, export_package=export_pkg, stage="export_done")
        self.jobs.set_status(job_id, JobStatus.succeeded)
        return success({"job_id": job_id, "export": export_pkg.model_dump()})

    def get_extraction_result(self) -> Optional[ExtractionResult]:
        """Return the last extraction result for inspection."""
        return self._extraction_result