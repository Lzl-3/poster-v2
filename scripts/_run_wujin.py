import sys, json, os
from datetime import datetime
sys.path.insert(0, '.')

# Qwen is up — use LLM extraction
os.environ["ALLOW_HEURISTIC_FALLBACK"] = "true"

from src.contracts.schemas import TextPackage, JobRecord, JobStatus
from src.orchestrator.pipeline import Pipeline

# --- Load novel ---
novel_path = r"D:/wechat-file/xwechat_files/wxid_qhlsxx8zn6dl22_b692/msg/file/2026-07/开局一家五金店，顾客问我买航母_20260121_001751(1).txt"
with open(novel_path, "r", encoding="utf-8") as f:
    full_text = f.read()

print(f">>> Loaded {len(full_text)} chars")

lines = full_text.strip().split("\n")
title = lines[0].strip()[:40]
subtitle = ""
for line in lines[1:15]:
    line = line.strip()
    if line and len(line) > 5 and not line.startswith("第") and "章" not in line and "作者" not in line and "简介" not in line:
        subtitle = line[:80]
        break

print(f"Title: {title}")
print(f"Subtitle: {subtitle}")

pkg = TextPackage(
    book_title=title,
    subtitle=subtitle,
    genre="urban_system",
    intro=full_text[:8000],
    chapters=[full_text[8000:24000]],
    source_id="wujin-v1"
)

# --- Pipeline ---
pipeline = Pipeline()
job_id = "wujin-v1"
now = datetime.now().isoformat()
pipeline.jobs._jobs[job_id] = JobRecord(
    job_id=job_id, status=JobStatus.pending,
    created_at=now, updated_at=now
)

# STAGE 1: Dry Run
print("\n" + "=" * 50)
print("=== STAGE 1: Dry Run (LLM Extraction) ===")
print("=" * 50)
dry_result = pipeline.dry_run(pkg, job_id, allow_degraded=True)

if dry_result.get("status") != "success":
    print("DRY RUN FAILED:", json.dumps(dry_result, ensure_ascii=False, indent=2))
    sys.exit(1)

data = dry_result["data"]
print(f"\nExtraction: status={data.get('extraction_status')}, source={data.get('extraction_source')}, schema_valid={data.get('schema_valid')}, confidence={data.get('confidence')}")

facts = data["facts"]
proto = facts.get("protagonist", {})
print(f"Protagonist: {proto.get('name')} ({proto.get('gender')}, {proto.get('age_group')})")
print(f"Identity: {proto.get('identity')}")
print(f"Appearance: {proto.get('appearance', '')[:120]}")
print(f"Conflict: {facts.get('conflict')}")
print(f"Setting: {facts.get('setting')}")
print(f"Visual Symbols: {facts.get('visual_symbols')}")
print(f"Female Roles: {facts.get('female_roles')}")

strategy = data["strategy"]
print(f"\nStrategy: type={strategy.get('strategy_type')}, main={strategy.get('main_character')}, scene={strategy.get('main_scene')}")

vp = data["visual_plan"]
print(f"\nVisual Plan: template={vp.get('template_id')}, camera={vp.get('camera')}, lighting={vp.get('lighting')}")
print(f"Palette: {vp.get('palette')}, Mood: {vp.get('mood')}")

pb = data["prompt_bundle"]
print("\n" + "=" * 50)
print("=== POSITIVE PROMPT ===")
print("=" * 50)
print(pb.get("positive_prompt", ""))
print("\n" + "=" * 50)
print("=== NEGATIVE PROMPT ===")
print("=" * 50)
print(pb.get("negative_prompt", ""))
print("\n[Dry run complete. Proceeding to generation...]")

# STAGE 2: Generate 1 image
print("\n" + "=" * 50)
print("=== STAGE 2: Generate 1 Background (seed=42) ===")
print("=" * 50)
print(f"ComfyUI: {pipeline.client.base_url}")

gen_result = pipeline.generate_backgrounds(job_id, seeds=[42], allow_degraded=True)

if gen_result.get("status") != "success":
    print("GENERATION FAILED:", json.dumps(gen_result, ensure_ascii=False, indent=2))
    sys.exit(1)

gen_data = gen_result.get("data", {})
candidates = gen_data.get("candidates", [])
for c in candidates:
    print(f"\nGenerated: {c.get('candidate_id')}")
    print(f"  Seed: {c.get('seed')}, Path: {c.get('image_path')}, Size: {c.get('width')}x{c.get('height')}")

# Save everything
output = {
    "job_id": job_id,
    "title": title,
    "subtitle": subtitle,
    "extraction": {
        "status": data.get("extraction_status"),
        "source": data.get("extraction_source"),
        "confidence": data.get("confidence"),
        "schema_valid": data.get("schema_valid"),
    },
    "facts": facts,
    "strategy": strategy,
    "visual_plan": vp,
    "positive_prompt": pb.get("positive_prompt"),
    "negative_prompt": pb.get("negative_prompt"),
    "generation": gen_result.get("data"),
}
with open("data/intermediate/wujin_result.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n[DONE] Full results saved to data/intermediate/wujin_result.json")
