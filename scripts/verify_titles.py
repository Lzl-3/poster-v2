#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify TitleEngine and TypographyEngine against an existing background image.

Tests three layout modes:
1. bottom_left_two_line
2. bottom_center_two_line
3. bottom_left_title_subtitle

Outputs:
- Three preview PNGs in data/output/verify_titles/
- Per-layout report: bbox, font size, line count, collision results
"""

import sys
import os
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.contracts.schemas import (
    StoryFactTable, Protagonist, Gender, AgeGroup,
    TitleCandidate, TitleRenderPlan, CollisionReport,
)
from src.typography.title_engine import TitleEngine
from src.typography.typography_engine import TypographyEngine


def build_facts_from_trace(trace_path: str) -> StoryFactTable:
    """Reconstruct StoryFactTable from e2e trace JSON."""
    with open(trace_path, "r", encoding="utf-8") as f:
        trace = json.load(f)

    facts_data = trace.get("facts", {})
    proto_data = facts_data.get("protagonist", {})

    protagonist = Protagonist(
        name=proto_data.get("name", ""),
        gender=Gender(proto_data.get("gender", "unknown")),
        age_group=AgeGroup(proto_data.get("age_group", "unknown")),
        identity=proto_data.get("identity", ""),
        appearance=proto_data.get("appearance", ""),
        temperament=proto_data.get("temperament", ""),
        abilities=proto_data.get("abilities", []),
    )

    return StoryFactTable(
        protagonist=protagonist,
        female_roles=facts_data.get("female_roles", []),
        conflict=facts_data.get("conflict", ""),
        setting=facts_data.get("setting", ""),
        visual_symbols=facts_data.get("visual_symbols", []),
        visual_forbidden=facts_data.get("visual_forbidden", []),
    )


def main():
    print("=" * 70)
    print("TITLE & TYPOGRAPHY VERIFICATION")
    print("=" * 70)

    # Paths
    base_dir = Path(__file__).resolve().parent.parent
    trace_path = base_dir / "data" / "metadata" / "e2e_20260708_154338_trace.json"
    bg_path = base_dir / "data" / "output" / "backgrounds" / "e2e_20260708_154338_seed182736.png"
    output_dir = base_dir / "data" / "output" / "verify_titles"

    print(f"\n[Setup]")
    print(f"  Trace: {trace_path}  exists={trace_path.exists()}")
    print(f"  Background: {bg_path}  exists={bg_path.exists()}")
    print(f"  Output: {output_dir}")

    if not bg_path.exists():
        print("\n  ERROR: Background image not found!")
        sys.exit(1)

    # Step 1: Build facts
    print(f"\n[1/4] Building StoryFactTable from trace...")
    if trace_path.exists():
        facts = build_facts_from_trace(str(trace_path))
    else:
        # Fallback: hardcoded facts from known novel
        facts = StoryFactTable(
            protagonist=Protagonist(
                name="林天",
                gender=Gender.male,
                age_group=AgeGroup.teen,
                identity="cultivator, prisoner",
                appearance="pale face, bloodless, arms and legs nailed to ground with chains",
                temperament="resilient, determined, vengeful",
                abilities=["Cultivation", "Sword Mastery"],
            ),
            female_roles=["安澜"],
            conflict="revenge",
            setting="xianxia",
            visual_symbols=["sword", "coffin", "chains", "blood", "runes"],
            visual_forbidden=["modern buildings", "technology", "logo", "watermark"],
        )

    print(f"  Protagonist: {facts.protagonist.name} ({facts.protagonist.identity})")
    print(f"  Conflict: {facts.conflict}")
    print(f"  Setting: {facts.setting}")
    print(f"  Visual Symbols: {facts.visual_symbols}")
    print(f"  Female Roles: {facts.female_roles}")

    # Step 2: Generate titles
    print(f"\n[2/4] Generating title candidates via TitleEngine...")
    engine = TitleEngine()
    candidates = engine.generate(facts)

    print(f"  Generated {len(candidates)} candidates:")
    for i, c in enumerate(candidates):
        hl = f" (highlight: [{c.highlight_text}])" if c.highlight_text else ""
        print(f"    #{i+1}: [{c.title}] score={c.score:.0f}{hl}")
        print(f"         {c.reason}")
        print(f"         scores: {json.dumps(c.scores)}")

    # Validate candidate titles
    print(f"\n  Validation checks:")
    for c in candidates:
        issues = []
        if "·" in c.title:
            issues.append("CONTAINS MIDDLE DOT '·'")
        if len(c.title) < 8:
            issues.append(f"TOO SHORT ({len(c.title)} chars, need 8-14)")
        if len(c.title) > 14:
            issues.append(f"TOO LONG ({len(c.title)} chars, need 8-14)")
        status = "PASS" if not issues else f"FAIL: {'; '.join(issues)}"
        print(f"    [{c.title}] -> {status}")

    if not candidates:
        print("  ERROR: No title candidates generated!")
        sys.exit(1)

    # Step 3: Pick best candidate
    best = candidates[0]
    print(f"\n[3/4] Best candidate: [{best.title}] score={best.score:.0f}")
    print(f"  Highlight: [{best.highlight_text}]")
    print(f"  Subtitle: [{best.subtitle}]")
    print(f"  Reason: {best.reason}")

    # Step 4: Render three layouts
    print(f"\n[4/4] Rendering three layout variants...")
    typo = TypographyEngine()
    plans = typo.render_layouts(str(bg_path), best, str(output_dir))

    print(f"\n{'='*70}")
    print("LAYOUT RESULTS")
    print(f"{'='*70}")

    for i, plan in enumerate(plans):
        print(f"\n--- Layout {i+1}: {plan.layout_name} ---")
        print(f"  Title: [{plan.title}]")
        print(f"  Font size: {plan.font_size_title}px")
        print(f"  Lines: {plan.title_lines}")
        print(f"  Position: ({plan.title_x}, {plan.title_y})")
        print(f"  Title width: {plan.title_width_px}px")
        print(f"  Bounding box: {plan.bounding_box}")
        print(f"  Subtitle font: {plan.font_size_subtitle}px at ({plan.subtitle_x}, {plan.subtitle_y})")
        print(f"  Rendered: {plan.rendered_path}")
        print(f"  File exists: {os.path.isfile(plan.rendered_path) if plan.rendered_path else False}")

        if plan.rendered_path and os.path.isfile(plan.rendered_path):
            sz = os.path.getsize(plan.rendered_path)
            print(f"  File size: {sz:,} bytes")

        # Collision report
        print(f"  Collision Detection:")
        if plan.collision_reports:
            for cr in plan.collision_reports:
                icon = {None: "??", "none": "??", "low": "??", "medium": "??", "high": "??"}
                status = icon.get(cr.severity, "??")
                print(f"    {status} {cr.zone_name:8s}: overlap={cr.overlap_pct:.1f}% severity={cr.severity}")
        else:
            print(f"    (no collision report)")

    # Summary
    print(f"\n{'='*70}")
    print("VERIFICATION SUMMARY")
    print(f"{'='*70}")

    print("  NOTE: Collision detection uses simulated safe zones (approximate).")
    print("        Centered layouts may show higher collision due to protagonist position.")
    all_pass = True
    for i, plan in enumerate(plans):
        path_ok = plan.rendered_path and os.path.isfile(plan.rendered_path)
        font_ok = plan.font_size_title >= 110
        lines_ok = plan.title_lines <= 2

        # Collision: check for face zone collisions only (most critical)
        face_collisions_high = any(
            cr.severity in ("medium", "high") and cr.zone_name == "face"
            for cr in (plan.collision_reports or [])
        )

        if path_ok and font_ok and lines_ok and not face_collisions_high:
            # Collision warnings are informational
            body_warnings = [cr for cr in (plan.collision_reports or []) if cr.severity in ("medium","high") and cr.zone_name in ("body","weapon")]
            if body_warnings:
                zones = ", ".join(f"{cr.zone_name}({cr.severity})" for cr in body_warnings)
                print(f"  Layout {i+1} ({plan.layout_name}): PASS (collision note: {zones})")
            else:
                print(f"  Layout {i+1} ({plan.layout_name}): PASS")
        else:
            all_pass = False
            issues = []
            if not path_ok:
                issues.append("NO_OUTPUT")
            if not font_ok:
                issues.append(f"FONT_TOO_SMALL({plan.font_size_title}px)")
            if not lines_ok:
                issues.append(f"TOO_MANY_LINES({plan.title_lines})")
            if face_collisions_high:
                issues.append("FACE_COLLISION")
            print(f"  Layout {i+1} ({plan.layout_name}): FAIL - {', '.join(issues)}")

    if all_pass:
        print(f"\n  ALL LAYOUTS PASSED")
    else:
        print(f"\n  SOME LAYOUTS FAILED - check above")
        sys.exit(1)

    print(f"\n  Preview files in: {output_dir}")
    print(f"  Done!")


if __name__ == "__main__":
    main()
