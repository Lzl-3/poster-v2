#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2E verify: novel -> facts -> strategy -> visual -> ComfyUI -> rank -> typeset -> export."""
import sys, os, json, time, re
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.contracts.schemas import TextPackage
from src.novel.text_cleaner import TextCleaner
from src.novel.fact_extractor import FactExtractor
from src.strategy.cover_strategy import CoverStrategist
from src.visual.template_registry import TemplateRegistry
from src.visual.visual_director import VisualDirector
from src.prompts.prompt_compiler import PromptCompiler
from src.generation.comfy_client import ComfyUIClient
from src.generation.workflow_builder import WorkflowBuilder
from src.generation.batch_generator import BatchGenerator
from src.ranking.image_ranker import ImageRanker
from src.typography.layout_engine import LayoutEngine
from src.typography.renderer import TypographyRenderer
from src.export.exporter import Exporter
from src.export.final_qc import FinalQC
from src.config.settings import settings

print('='*60)
print('E2E VERIFY - poster-v2')
print('='*60)

JOB_ID = 'e2e_' + datetime.now().strftime('%Y%m%d_%H%M%S')
# Auto-detect novel file
import glob
_novels = glob.glob(r'D:/Work-AI/AIGC-T2V/.worktrees/novel-to-shortdrama/data/novels/*.txt')
NOVEL_PATH = _novels[0] if _novels else sys.argv[1] if len(sys.argv) > 1 else ''
del _novels
if len(sys.argv) > 1:
    NOVEL_PATH = sys.argv[1]

print(f'[0/10] Loading: {NOVEL_PATH}')
with open(NOVEL_PATH, 'r', encoding='utf-8', errors='replace') as f:
    full_text = f.read()
print(f'  Loaded {len(full_text)} chars')
text_sample = full_text[:8000]
raw_lines = full_text.strip().split(chr(10))
TITLE = raw_lines[0].strip()[:30] if raw_lines else 'Novel'
SUBTITLE = raw_lines[1].strip()[:60] if len(raw_lines) > 1 else ''
print(f'  Title: {TITLE}')
print(f'  Subtitle: {SUBTITLE}')
pkg = TextPackage(book_title=TITLE, subtitle=SUBTITLE, genre='fantasy', intro=text_sample, chapters=[text_sample], source_id=JOB_ID)

print(chr(10)+'[1/10] Text cleaning')
t0 = time.time()
pkg, err = TextCleaner.process(pkg)
print(f'  OK' if not err else f'  WARN: {err}')

print(chr(10)+'[2/10] Fact extraction (Qwen API)')
print(f'  API: {settings.QWEN_BASE_URL}')
print(f'  Model: {settings.QWEN_MODEL_NAME}')
t1 = time.time()
extraction = FactExtractor().extract(pkg)
facts = extraction.facts
err = extraction.error if extraction.status.value == "failed" else None
dt1 = time.time() - t1
print(f'  Elapsed: {dt1:.1f}s')
print(f'  Protagonist: {facts.protagonist.name} ({facts.protagonist.gender.value})')
print(f'  Identity: {facts.protagonist.identity}')
print(f'  Conflict: {facts.conflict}')
print(f'  Setting: {facts.setting}')
print(f'  Female roles: {facts.female_roles}')
print(f'  Visual symbols: {facts.visual_symbols}')
print(f'  Forbidden: {facts.visual_forbidden}')
if facts.protagonist.name.startswith('ERROR'):
    print(f'  ** WARNING: Bad protagonist name!')

print(chr(10)+'[3/10] Cover strategy')
strategy, err = CoverStrategist().determine(facts)
print(f'  Strategy: {strategy.strategy_type.value}')
print(f'  Hook: {strategy.single_hook}')
print(f'  Main scene: {strategy.main_scene}')
print(f'  Primary symbol: {strategy.primary_symbol}')

print(chr(10)+'[4/10] Visual plan')
reg = TemplateRegistry()
vp, err = VisualDirector(reg).plan(facts, strategy)
print(f'  Template: {vp.template_id}')
print(f'  Composition: {vp.composition}')
print(f'  Camera: {vp.camera.value}')
print(f'  Lighting: {vp.lighting.value}')
print(f'  Palette: {vp.palette}')
print(f'  Mood: {vp.mood}')
print(f'  Title zone: {vp.title_zone}')

print(chr(10)+'[5/10] Prompt compilation')
pb, err = PromptCompiler().compile(vp, facts, strategy, TITLE, SUBTITLE)
print(f'  Positive ({len(pb.positive_prompt)} chars):')
print(f'    {pb.positive_prompt[:250]}...')
print(f'  Negative ({len(pb.negative_prompt)} chars):')
print(f'    {pb.negative_prompt[:200]}...')
print(f'  Forbidden text terms: {pb.forbidden_text_terms}')

print(chr(10)+'[6/10] ComfyUI generation')
print(f'  URL: {settings.COMFYUI_BASE_URL}')
print(f'  Workflow: base_cover_workflow.json')
print(f'  Checkpoint: RealVisXL V5.0_V5.0 (BakedVAE).safetensors')
print(f'  Size: {settings.GEN_WIDTH}x{settings.GEN_HEIGHT}')
print(f'  Seeds: {settings.DEFAULT_SEEDS}')
t2 = time.time()
candidates, err = BatchGenerator(ComfyUIClient(), WorkflowBuilder()).generate(pb, vp, JOB_ID, settings.DEFAULT_SEEDS)
dt2 = time.time() - t2
print(f'  Elapsed: {dt2:.1f}s')
valid = [c for c in candidates if not c.has_text and os.path.isfile(c.image_path)]
print(f'  Valid images: {len(valid)}/{len(candidates)}')
for c in candidates:
    ex = os.path.isfile(c.image_path)
    sz = os.path.getsize(c.image_path) if ex else 0
    print(f'    seed={c.seed}: {c.image_path} exists={ex} size={sz} has_text={c.has_text}')
if not valid:
    print(chr(10)+'*** FATAL: No valid images generated. ***')
    sys.exit(1)

print(chr(10)+'[7/10] Image ranking')
print(f'  Thresholds: total>={settings.QC_MIN_TOTAL_SCORE} face>={settings.QC_MIN_FACE_SCORE}')
scores, err = ImageRanker().rank(candidates)
for s in scores:
    st = 'PASS' if s.accepted else 'REJECT'
    print(f'    {s.candidate_id}: {s.total_score:.1f} {st} {s.reject_reasons}')
acc = [s for s in scores if s.accepted]
best_score = acc[0] if acc else None
if best_score:
    print(f'  Best: {best_score.candidate_id} score={best_score.total_score}')
else:
    print('  ** WARNING: No images passed QC thresholds')

print(chr(10)+'[8/10] Typography rendering')
FINAL_TITLE = '武道长生'
FINAL_SUB = '从大离第一縨绔开始'
print(f'  Title: {FINAL_TITLE}')
print(f'  Subtitle: {FINAL_SUB}')
fp = TypographyRenderer._find_font()
print(f'  Font: {fp}')
typo, err = LayoutEngine().compute_layout(JOB_ID, FINAL_TITLE, FINAL_SUB, vp, fp)
print(f'  Title font size: {typo.font_size_title}px')
print(f'  Subtitle font size: {typo.font_size_subtitle}px')

bc = next((c for c in candidates if c.candidate_id == best_score.candidate_id), None) if best_score else None
final_dir = settings.OUTPUT_DIR / 'final'
final_dir.mkdir(parents=True, exist_ok=True)
final_path = str(final_dir / f'{JOB_ID}_final.png')
if bc and os.path.isfile(bc.image_path):
    ok, re_err = TypographyRenderer.render(bc.image_path, final_path, FINAL_TITLE, FINAL_SUB, typo.font_size_title, typo.font_size_subtitle)
    print(f'  Render: {"OK" if ok else "FAIL"} -> {final_path}')
    if re_err:
        print(f'  Error: {re_err}')
else:
    print('  Cannot render: no valid background')
    ok = False

print(chr(10)+'[9/10] Final QC')
report, err = FinalQC().check(JOB_ID, FINAL_TITLE, FINAL_SUB, vp)
print(f'  Passed: {report.passed}')
print(f'  Overall score: {report.overall_score}')
print(f'  Issues: {report.issues}')
print(f'  Checks: {report.checks}')

print(chr(10)+'[10/10] Export')
ep, err = Exporter().export(JOB_ID, bc.image_path if bc else '', typo, report, vp, FINAL_TITLE, FINAL_SUB, bc.seed if bc else 0, pb.prompt_version, best_score.total_score if best_score else 0)
print(f'  Final image: {ep.image_path}')
print(f'  Metadata: {ep.metadata_path}')

trace = {
    'run_id': JOB_ID,
    'started_at': datetime.now().isoformat(),
    'qwen_api': settings.QWEN_BASE_URL,
    'qwen_model': settings.QWEN_MODEL_NAME,
    'comfyui_api': settings.COMFYUI_BASE_URL,
    'workflow': 'config/workflows/base_cover_workflow.json',
    'checkpoint': 'RealVisXL V5.0_V5.0 (BakedVAE).safetensors',
    'template_id': vp.template_id,
    'positive_prompt': pb.positive_prompt,
    'negative_prompt': pb.negative_prompt,
    'seeds': settings.DEFAULT_SEEDS,
    'facts': facts.model_dump(),
    'strategy': strategy.model_dump(),
    'visual_plan': vp.model_dump(),
    'candidates': [c.model_dump() for c in candidates],
    'scores': [s.model_dump() for s in scores] if 'scores' in dir() else [],
    'best_score': best_score.total_score if best_score else 0,
    'best_candidate_id': best_score.candidate_id if best_score else None,
    'final_path': str(final_path),
    'metadata_path': str(ep.metadata_path),
    'font': fp,
}
md = settings.OUTPUT_DIR.parent / 'metadata'
md.mkdir(parents=True, exist_ok=True)
trace['ended_at'] = datetime.now().isoformat()
tp = md / f'{JOB_ID}_trace.json'
with open(tp, 'w', encoding='utf-8') as f:
    json.dump(trace, f, ensure_ascii=False, indent=2, default=str)
print(f'  Trace: {tp}')

total_t = time.time() - t0
print(chr(10)+'='*60)
print('END-TO-END VERIFICATION REPORT')
print('='*60)
print(f'  Run ID:          {JOB_ID}')
print(f'  Total elapsed:   {total_t:.1f}s')
print(f'  Qwen API:        {settings.QWEN_BASE_URL} ({settings.QWEN_MODEL_NAME})')
print(f'  ComfyUI:         {settings.COMFYUI_BASE_URL}')
print(f'  Workflow:        base_cover_workflow.json')
print(f'  Checkpoint:      RealVisXL V5.0 (BakedVAE)')
print(f'  Template:        {vp.template_id}')
print(f'  Positive prompt: {pb.positive_prompt[:150]}...')
print(f'  Negative prompt: {pb.negative_prompt[:120]}...')
print(f'  Seeds:           {settings.DEFAULT_SEEDS}')
print(f'  Generated:       {len(candidates)} images')
print(f'  Valid:           {len(valid)} images')
if 'scores' in dir():
    for s in scores:
        print(f'    {s.candidate_id}: {s.total_score:.1f}')
if best_score:
    print(f'  Best image:      {best_score.candidate_id} (score={best_score.total_score})')
if bc:
    print(f'  Best path:       {bc.image_path}')
print(f'  Final output:    {ep.image_path}')
print(f'  Metadata:        {ep.metadata_path}')
print(f'  Trace:           {tp}')
