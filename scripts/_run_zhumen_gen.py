import sys, json, os
sys.path.insert(0, '.')

os.environ["ALLOW_HEURISTIC_FALLBACK"] = "true"

from src.orchestrator.pipeline import Pipeline
from src.orchestrator.jobs import JobStore

# Replay: we need to rebuild the pipeline state for generate_backgrounds
# First load the dry-run data
with open("data/intermediate/zhumen_dryrun.json", "r", encoding="utf-8") as f:
    dry_data = json.load(f)

job_id = dry_data["job_id"]
print(f"Job ID: {job_id}")

# Since Pipeline is stateful (in-memory jobs), we need to re-run dry_run
# to populate the job store, then call generate_backgrounds
from src.contracts.schemas import TextPackage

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
    source_id=job_id
)

# Run dry-run again to populate pipeline state
pipeline = Pipeline()
print("Re-running dry-run to populate pipeline state...")
dry_result = pipeline.dry_run(pkg, job_id, allow_degraded=True)
if dry_result.get("status") != "success":
    print("FAILED:", json.dumps(dry_result, ensure_ascii=False, indent=2))
    sys.exit(1)
print("Dry-run OK.")

# --- Generate exactly 1 image ---
print("\n========================================")
print("=== STAGE 2: Generate 1 Background ===")
print("========================================")
print("Using ComfyUI at:", pipeline.client.base_url)
print("Seed: 42 (single)")
print("This may take 2-5 minutes...")

gen_result = pipeline.generate_backgrounds(job_id, seeds=[42], allow_degraded=True)

if gen_result.get("status") != "success":
    print("GENERATION FAILED:", json.dumps(gen_result, ensure_ascii=False, indent=2))
    sys.exit(1)

print("\n--- Generation Result ---")
candidates = gen_result.get("data", {}).get("candidates", [])
for c in candidates:
    print(f"Candidate: {c.get('candidate_id')}")
    print(f"Seed: {c.get('seed')}")
    print(f"Image Path: {c.get('image_path')}")
    print(f"Dimensions: {c.get('width')}x{c.get('height')}")
    print(f"Has Text Error: {c.get('has_text')}")

# Save generation result
with open("data/intermediate/zhumen_gen_result.json", "w", encoding="utf-8") as f:
    json.dump(gen_result, f, ensure_ascii=False, indent=2)

print("\n[Generation complete. Result saved to data/intermediate/zhumen_gen_result.json]")
