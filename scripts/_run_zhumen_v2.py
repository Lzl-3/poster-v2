import sys, json, os
from datetime import datetime
sys.path.insert(0, '.')

os.environ["ALLOW_HEURISTIC_FALLBACK"] = "true"

from src.contracts.schemas import TextPackage, JobRecord, JobStatus
from src.orchestrator.pipeline import Pipeline

# --- Load novel ---
novel_path = r"Z:\朱门春闺\朱门春闺.txt"
with open(novel_path, "r", encoding="utf-8") as f:
    full_text = f.read()

lines = full_text.strip().split("\n")
title = lines[0].strip()[:40]
subtitle = ""
for line in lines[1:10]:
    line = line.strip()
    if line and len(line) > 5 and not line.startswith("第") and "章" not in line:
        subtitle = line[:80]
        break

chapter_text = full_text[8000:24000]
pkg = TextPackage(
    book_title=title,
    subtitle=subtitle,
    genre="ancient_romance",
    intro=full_text[:8000],
    chapters=[chapter_text],
    source_id="zhumen-v1"
)

# --- Pipeline ---
pipeline = Pipeline()

# Manually create job in store
job_id = "zhumen-v1"
now = datetime.now().isoformat()
pipeline.jobs._jobs[job_id] = JobRecord(
    job_id=job_id, status=JobStatus.pending,
    created_at=now, updated_at=now
)

# Dry run
print("Running dry-run...")
dry_result = pipeline.dry_run(pkg, job_id, allow_degraded=True)
if dry_result.get("status") != "success":
    print("DRY RUN FAILED:", json.dumps(dry_result, ensure_ascii=False, indent=2))
    sys.exit(1)

# Verify job has prompt_bundle
rec, err = pipeline.jobs.get(job_id)
print(f"Job check: err={err}, has_prompt={rec.prompt_bundle is not None if rec else False}")

# --- Generate 1 image ---
print("\n========================================")
print("=== Generate 1 Background (seed=42) ===")
print("========================================")
print(f"ComfyUI: {pipeline.client.base_url}")
print("This may take 2-5 minutes...")

gen_result = pipeline.generate_backgrounds(job_id, seeds=[42], allow_degraded=True)

if gen_result.get("status") != "success":
    print("GENERATION FAILED:", json.dumps(gen_result, ensure_ascii=False, indent=2))
    sys.exit(1)

data = gen_result.get("data", {})
candidates = data.get("candidates", [])
print(f"\nGenerated {len(candidates)} candidate(s):")
for c in candidates:
    print(f"  ID: {c.get('candidate_id')}")
    print(f"  Seed: {c.get('seed')}")
    print(f"  Path: {c.get('image_path')}")
    print(f"  Size: {c.get('width')}x{c.get('height')}")
    print(f"  Has Text: {c.get('has_text')}")

with open("data/intermediate/zhumen_gen.json", "w", encoding="utf-8") as f:
    json.dump(gen_result, f, ensure_ascii=False, indent=2)

print("\n[DONE]")
