import sys, json, os
sys.path.insert(0, '.')

# Force heuristic fallback since Qwen LLM is not reachable
os.environ["ALLOW_HEURISTIC_FALLBACK"] = "true"

from src.contracts.schemas import TextPackage
from src.orchestrator.pipeline import Pipeline
from src.config.settings import settings

# --- Load novel ---
novel_path = r"Z:\朱门春闺\朱门春闺.txt"
with open(novel_path, "r", encoding="utf-8") as f:
    full_text = f.read()

print(f">>> Loaded {len(full_text)} chars")

# Extract title from first line
lines = full_text.strip().split("\n")
title = lines[0].strip()[:40]
subtitle = ""
for line in lines[1:10]:
    line = line.strip()
    if line and len(line) > 5 and not line.startswith("第") and "章" not in line:
        subtitle = line[:80]
        break

print(f"Title: {title}")
print(f"Subtitle: {subtitle}")

# --- Build TextPackage ---
chapter_text = full_text[8000:24000]
pkg = TextPackage(
    book_title=title,
    subtitle=subtitle,
    genre="ancient_romance",
    intro=full_text[:8000],
    chapters=[chapter_text],
    source_id="zhumen-chungui-v1"
)

# --- Run pipeline ---
pipeline = Pipeline()
job_id = "zhumen-chungui-v1"

print("\n========================================")
print("=== STAGE 1: Dry Run (Text Analysis) ===")
print("========================================")
result = pipeline.dry_run(pkg, job_id, allow_degraded=True)

if result.get("status") != "success":
    print("DRY RUN FAILED:", json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(1)

data = result["data"]

print(f"\n--- Extraction Info ---")
print(f"Status: {data.get('extraction_status')}")
print(f"Source: {data.get('extraction_source')}")
print(f"Schema Valid: {data.get('schema_valid')}")
print(f"Confidence: {data.get('confidence')}")

print(f"\n--- Facts ---")
facts = data["facts"]
proto = facts.get("protagonist", {})
print(f"Protagonist: {proto.get('name')} ({proto.get('gender')}, {proto.get('age_group')})")
print(f"Identity: {proto.get('identity')}")
print(f"Appearance: {proto.get('appearance', '')[:120]}")
print(f"Conflict: {facts.get('conflict')}")
print(f"Setting: {facts.get('setting')}")
print(f"Visual Symbols: {facts.get('visual_symbols')}")
print(f"Female Roles: {facts.get('female_roles')}")

print(f"\n--- Strategy ---")
strategy = data["strategy"]
print(f"Type: {strategy.get('strategy_type')}")
print(f"Main Character: {strategy.get('main_character')}")
print(f"Scene: {strategy.get('main_scene')}")

print(f"\n--- Visual Plan ---")
vp = data["visual_plan"]
print(f"Template: {vp.get('template_id')}")
print(f"Format: {vp.get('format')}")
print(f"Composition: {vp.get('composition', '')[:200]}")
print(f"Camera: {vp.get('camera')}")
print(f"Lighting: {vp.get('lighting')}")
print(f"Background: {vp.get('background', '')[:200]}")
print(f"Palette: {vp.get('palette')}")
print(f"Mood: {vp.get('mood')}")

# --- Save intermediate data for next stage ---
pb = data["prompt_bundle"]
positive_prompt = pb.get("positive_prompt", "")
negative_prompt = pb.get("negative_prompt", "")

print("\n========================================")
print("=== PROMPTS ===")
print("========================================")
print("\n--- POSITIVE PROMPT ---")
print(positive_prompt)
print("\n--- NEGATIVE PROMPT ---")
print(negative_prompt[:500])

# Save for next stage
with open("data/intermediate/zhumen_dryrun.json", "w", encoding="utf-8") as f:
    json.dump({
        "job_id": job_id,
        "facts": facts,
        "strategy": strategy,
        "visual_plan": vp,
        "positive_prompt": positive_prompt,
        "negative_prompt": negative_prompt,
    }, f, ensure_ascii=False, indent=2)

print("\n[Dry run complete. Data saved to data/intermediate/zhumen_dryrun.json]")
