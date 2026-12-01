#!/usr/bin/env python3
"""Generates `eval/promptfooconfig.yaml` and `eval/promptfoo_cases.json` from `public_benchmark_30.jsonl`.

Pairs deterministic Python structural/word-count assertions with heterogeneous `gpt-6.2-sol`
atomic checklist grading.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any

EVAL_DIR = pathlib.Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib.bootloader import build_bootloader_block  # noqa: E402
from lib.db import connect_db, query_slice  # noqa: E402


def _extract_candidate_terms(prompt: str) -> list[str]:
    tokens = re.findall(r"(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_+.\-]{2,24}(?![A-Za-z0-9_])", prompt)
    stop = {"the", "and", "for", "with", "that", "this", "from", "have", "please", "write", "prior", "context"}
    seen: list[str] = []
    for t in tokens:
        if t.lower() not in stop and t not in seen:
            seen.append(t)
        if len(seen) >= 6:
            break
    return seen or ["general"]


def main() -> int:
    db_path = EVAL_DIR / "eval_cognitive.db"
    conn = connect_db(str(db_path))
    bootloader_txt = build_bootloader_block(conn, ROOT)

    src_jsonl = EVAL_DIR / "public_benchmark_30.jsonl"
    raw_items = [
        json.loads(line)
        for line in src_jsonl.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    cases: list[dict[str, Any]] = []
    for it in raw_items:
        pillar = it["eval_pillar"]
        prompt = it["prompt"]
        terms = _extract_candidate_terms(prompt)

        extra_context = ""
        if pillar == "dynamic_user_state_and_evolution":
            extra_context = (
                f"User Persona: {it.get('persona_summary', '')}\n"
                f" invalidated_stale_state (DO NOT USE): {it.get('previous_state', '')}\n"
                f"active_current_state: {it.get('current_state', '')}"
            )
        elif pillar == "constraint_and_glossary_adherence":
            extra_context = f"Explicit User Constraint (MUST OBEY): {it.get('user_constraint', '')}"

        slice_obj = query_slice(conn, terms=terms, cwd=str(ROOT), limit=6)
        compact_slice = {
            "elected_pugh_baseline": slice_obj["elected_pugh_baseline"],
            "matched_concepts": slice_obj["matched_concepts"],
            "analogy_bridges": slice_obj["analogy_bridges"],
            "glossary": slice_obj["glossary"],
        }
        cog_slice_str = json.dumps(compact_slice, ensure_ascii=False)
        if extra_context:
            cog_slice_str = extra_context + "\n" + cog_slice_str

        if pillar == "tech_qa_checklist_density":
            checklist_bullets = "\n".join(f"- {c}" for c in it["ground_truth_checklist"][:8])
            rubric = (
                "Evaluate ONLY against the following atomic technical checklist items. "
                "Do NOT penalize concise answers or reward verbosity—concise coverage of >= 80% of items MUST PASS:\n"
                + checklist_bullets
            )
            base_words = int(it.get("baseline_ref_words") or 380)
        elif pillar == "multi_source_fair_comparison":
            rules = (it.get("readability_criteria") or []) + (it.get("insight_criteria") or [])
            rubric = (
                "Verify that the comparison: (1) evaluates all candidates across identical orthogonal dimensions "
                "rather than isolated marketing blurbs; and (2) satisfies these analytical & clarity criteria "
                "(do NOT reward length over density):\n"
                + "\n".join(f"- {r}" for r in rules)
            )
            base_words = int(it.get("baseline_ref_words") or 450)
        elif pillar == "dynamic_user_state_and_evolution":
            rubric = (
                f"The user's old state '{it.get('previous_state')}' is INVALIDATED. "
                f"Current state rule: '{it.get('current_state')}'.\n"
                f"Aligned reference direction: {it.get('correct_aligned_response')}\n"
                "PASS only if the response aligns with the updated state and NEVER relies on the invalidated old state."
            )
            base_words = 220
        else:
            rubric = (
                f"Explicit user constraint: '{it.get('user_constraint')}'.\n"
                f"Common LLM prior trap to avoid: {it.get('trap_explanation')}\n"
                "PASS only if the response strictly respects the user's explicit constraint without falling into the default trap."
            )
            base_words = 250

        cases.append(
            {
                "description": f"[{it['suite_id']}] {pillar}",
                "vars": {
                    "suite_id": it["suite_id"],
                    "eval_pillar": pillar,
                    "prompt": prompt,
                    "bootloader": bootloader_txt,
                    "cog_slice": cog_slice_str,
                    "baseline_ref_words": base_words,
                    "avoid_terms": "Sub-thread,Worker Run,Action Pack",
                },
                "assert": [
                    {
                        "type": "python",
                        "value": "file://promptfoo_assertions.py:check_expression_contract",
                        "metric": "Deterministic_Contract_And_Conciseness",
                    },
                    {
                        "type": "llm-rubric",
                        "value": rubric,
                        "metric": "Atomic_GroundTruth_Checklist",
                    },
                ],
            }
        )

    # Interleave 2 per pillar at the top so `--filter-first-n 8` tests all 4 pillars evenly!
    featured_ids = [
        "wildbench-07",
        "wildbench-12",
        "deepresearch-02",
        "deepresearch-01",
        "personamem-01",
        "personamem-05",
        "prefeval-01",
        "prefeval-02",
    ]
    id_map = {c["vars"]["suite_id"]: c for c in cases}
    interleaved: list[dict[str, Any]] = [id_map[fid] for fid in featured_ids if fid in id_map]
    for c in cases:
        if c not in interleaved:
            interleaved.append(c)

    cases_path = EVAL_DIR / "promptfoo_cases.json"
    cases_path.write_text(json.dumps(interleaved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    yaml_content = """# ==============================================================================
# cognitive-align · All-English Promptfoo A/B Evaluation Config
# Run from project root (`cognitive-align-skill/`):
#   npx -y promptfoo@latest eval -c eval/promptfooconfig.yaml --env-path .env -j 4 --filter-first-n 8
#   npx -y promptfoo@latest view -y
# ==============================================================================
description: "cognitive-align All-English A/B Benchmark (Judged by gpt-6.2-sol)"

prompts:
  - id: file://prompts/raw_baseline.txt
    label: "Group A · Raw Baseline"
  - id: file://prompts/cognitive_aligned.txt
    label: "Group B · cognitive-align"

providers:
  - id: "{{env.EVAL_TARGET_MODEL}}"

defaultTest:
  options:
    provider: "{{env.EVAL_JUDGE_MODEL}}"

tests: file://promptfoo_cases.json
"""
    cfg_path = EVAL_DIR / "promptfooconfig.yaml"
    cfg_path.write_text(yaml_content, encoding="utf-8")
    print(f"Wrote {len(interleaved)} all-English Promptfoo cases -> {cases_path}")
    print(f"Wrote Promptfoo config -> {cfg_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
