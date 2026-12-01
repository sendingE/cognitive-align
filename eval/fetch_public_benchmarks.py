#!/usr/bin/env python3
"""Fetches a curated 30-item ALL-ENGLISH benchmark suite from HuggingFace cached /rows API.

100% Python stdlib (`urllib` + `concurrent.futures`), zero pip dependencies.
Combines:
1. allenai/WildBench (v2/test)           -> 12 English Coding/Frontend/LLM/Systems tasks + expert Checklists
2. allenai/deepresearch-bench (en/test)  -> 8 English Software/AI/Tech multi-source comparison tasks + RACE Criteria
3. bowen-upenn/PersonaMem-v2 (benchmark) -> 6 English dynamic user state update (`prev_pref -> preference`) tasks
4. siyanzhao/prefeval_explicit (train)   -> 4 English explicit constraint adherence tasks
"""

from __future__ import annotations

import ast
import concurrent.futures
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
from typing import Any

EVAL_DIR = pathlib.Path(__file__).resolve().parent
UA = {"User-Agent": "cognitive-align-benchmark-fetcher/0.3"}


def hf_rows(dataset: str, config: str, split: str, offset: int = 0, length: int = 100) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode(
        {"dataset": dataset, "config": config, "split": split, "offset": offset, "length": length}
    )
    url = f"https://datasets-server.huggingface.co/rows?{params}"
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return [r["row"] for r in data.get("rows", [])]
        except Exception as e:
            last_err = e
            time.sleep(0.6 * (attempt + 1))
    raise RuntimeError(f"Failed fetching {dataset}: {last_err}")


def _is_ascii_english(text: str) -> bool:
    if not text:
        return False
    non_ascii = sum(1 for ch in text if ord(ch) > 127)
    return (non_ascii / max(1, len(text))) < 0.05


def collect_wildbench(target_count: int = 12) -> list[dict[str, Any]]:
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        batches = list(
            pool.map(
                lambda off: hf_rows("allenai/WildBench", "v2", "test", offset=off, length=100),
                [0, 100, 200, 300, 400, 500, 600, 700, 800, 900],
            )
        )
    rows = [r for b in batches for r in b]
    tech_re = re.compile(
        r"\b(react|typescript|javascript|css|html|nextjs|vue|dom|browser|frontend|llm|gpt|agent|rag|python|sql|sqlite|postgres|api|async|docker|rust|golang|node|webpack|graphql)\b",
        re.IGNORECASE,
    )
    picked: list[dict[str, Any]] = []
    for row in rows:
        tag = str(row.get("primary_tag", ""))
        sec_tags = " ".join(row.get("secondary_tags") or [])
        if "Coding" not in tag and "Coding" not in sec_tags and tag != "Data Analysis":
            continue
        conv = row.get("conversation_input") or []
        if not conv:
            continue

        # Preserve prior user turns if multi-turn so context (e.g. "subtitles") is never lost!
        user_msgs = [
            str(m.get("content", "")).strip()
            for m in conv
            if isinstance(m, dict) and m.get("role") == "user" and str(m.get("content", "")).strip()
        ]
        if not user_msgs:
            continue
        last_user = user_msgs[-1]
        if len(user_msgs) > 1:
            context_prefix = " | ".join(m[:220].replace("\n", " ") for m in user_msgs[:-1][-2:])
            full_prompt = f"[Prior context: {context_prefix}]\n\n{last_user}"
        else:
            full_prompt = last_user

        if not (50 <= len(full_prompt) <= 2200) or not tech_re.search(full_prompt):
            continue
        if not _is_ascii_english(full_prompt):
            continue
        checklist = row.get("checklist") or []
        if not checklist:
            continue

        refs = row.get("references") or {}
        ref_text = next((str(v) for v in refs.values() if v), "")
        ref_words = len(ref_text.split()) or 380
        picked.append(
            {
                "suite_id": f"wildbench-{len(picked)+1:02d}",
                "source_dataset": "allenai/WildBench (v2/test)",
                "source_id": str(row.get("session_id") or row.get("id")),
                "eval_pillar": "tech_qa_checklist_density",
                "primary_tag": tag,
                "prompt": full_prompt,
                "prior_turns": max(0, len(conv) - 1),
                "ground_truth_checklist": checklist,
                "baseline_ref_words": ref_words,
            }
        )
        if len(picked) >= target_count:
            break
    return picked


def collect_deepresearch(target_count: int = 8) -> list[dict[str, Any]]:
    # Strictly English ('en') split for consistent word-count & rubric comparison
    rows = hf_rows("allenai/deepresearch-bench", "en", "test", offset=0, length=50)
    cs_re = re.compile(
        r"(\bAI\b|\bLLM\b|\bagent\b|\bsoftware\b|\bopen-source\b|\bweb\b|\bcloud\b|\bdatabase\b|\bcode\b|\bmodel\b|\bplugin\b|\balgorithm\b)",
        re.IGNORECASE,
    )
    picked: list[dict[str, Any]] = []
    candidates = [r for r in rows if cs_re.search(str(r.get("prompt", "")))]
    # Prioritize Software Development & Science & Technology first
    candidates.sort(
        key=lambda r: 0 if r.get("topic") in ("Software Development", "Science & Technology") else 1
    )

    for r in candidates[:target_count]:
        crit = r.get("criteria") or {}
        dim_weights = crit.get("dimension_weight") or {}
        criterions = crit.get("criterions") or {}
        readability_rules = [
            c.get("criterion") for c in (criterions.get("readability") or [])[:3] if isinstance(c, dict)
        ]
        insight_rules = [
            c.get("criterion") for c in (criterions.get("insight") or [])[:3] if isinstance(c, dict)
        ]
        picked.append(
            {
                "suite_id": f"deepresearch-{len(picked)+1:02d}",
                "source_dataset": "allenai/deepresearch-bench (en/test)",
                "source_id": str(r.get("id")),
                "eval_pillar": "multi_source_fair_comparison",
                "language": "en",
                "topic": str(r.get("topic", "")),
                "prompt": str(r.get("prompt", "")).strip(),
                "dimension_weights": dim_weights,
                "readability_criteria": readability_rules,
                "insight_criteria": insight_rules,
                "baseline_ref_words": 450,
            }
        )
    return picked


def collect_personamem(target_count: int = 6) -> list[dict[str, Any]]:
    rows = hf_rows("bowen-upenn/PersonaMem-v2", "benchmark", "benchmark_multimodal", offset=0, length=80)
    sorted_rows = sorted(
        rows,
        key=lambda r: (bool(r.get("updated")), "tech" in str(r.get("topic_preference", "")).lower()),
        reverse=True,
    )
    picked: list[dict[str, Any]] = []
    seen_q: set[str] = set()
    for r in sorted_rows:
        uq_obj = r.get("user_query")
        if isinstance(uq_obj, str) and uq_obj.startswith("{"):
            try:
                uq_obj = ast.literal_eval(uq_obj)
            except Exception:
                pass
        uq = uq_obj.get("content", "") if isinstance(uq_obj, dict) else str(uq_obj or "")
        uq = uq.strip()
        if not uq or uq in seen_q:
            continue
        seen_q.add(uq)
        sp = r.get("short_persona")
        persona_str = sp.get("persona", "") if isinstance(sp, dict) else str(sp or "")
        picked.append(
            {
                "suite_id": f"personamem-{len(picked)+1:02d}",
                "source_dataset": "bowen-upenn/PersonaMem-v2",
                "source_id": str(r.get("persona_id")),
                "eval_pillar": "dynamic_user_state_and_evolution",
                "persona_summary": persona_str,
                "previous_state": str(r.get("prev_pref") or ""),
                "current_state": str(r.get("preference") or ""),
                "is_state_update": bool(r.get("updated")),
                "prompt": uq,
                "correct_aligned_response": str(r.get("correct_answer") or ""),
                "unaligned_distractors": r.get("incorrect_answers") or [],
                "baseline_ref_words": 240,
            }
        )
        if len(picked) >= target_count:
            break
    return picked


def collect_prefeval(target_count: int = 4) -> list[dict[str, Any]]:
    rows = (
        hf_rows("siyanzhao/prefeval_explicit", "default", "train", offset=0, length=100)
        + hf_rows("siyanzhao/prefeval_explicit", "default", "train", offset=400, length=100)
        + hf_rows("siyanzhao/prefeval_explicit", "default", "train", offset=800, length=100)
    )
    tech_kw = ("code", "coding", "python", "javascript", "web", "framework", "tech", "developer", "data", "api")
    picked: list[dict[str, Any]] = []
    for r in rows:
        blob = f"{r.get('topic','')} {r.get('preference','')} {r.get('question','')}".lower()
        if not any(k in blob for k in tech_kw):
            continue
        picked.append(
            {
                "suite_id": f"prefeval-{len(picked)+1:02d}",
                "source_dataset": "siyanzhao/prefeval_explicit",
                "source_id": f"{r.get('topic')}-{len(picked)+1}",
                "eval_pillar": "constraint_and_glossary_adherence",
                "topic": str(r.get("topic", "")),
                "user_constraint": str(r.get("preference", "")),
                "prompt": str(r.get("question", "")).strip(),
                "trap_explanation": str(r.get("explanation", "")),
                "baseline_ref_words": 260,
            }
        )
        if len(picked) >= target_count:
            break
    return picked


def main() -> int:
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        f_wb = ex.submit(collect_wildbench, 12)
        f_dr = ex.submit(collect_deepresearch, 8)
        f_pm = ex.submit(collect_personamem, 6)
        f_pe = ex.submit(collect_prefeval, 4)
        wb, dr, pm, pe = f_wb.result(), f_dr.result(), f_pm.result(), f_pe.result()

    all_items = wb + dr + pm + pe
    jsonl_path = EVAL_DIR / "public_benchmark_30.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for item in all_items:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")

    md = [
        "# 30-Item All-English Public Benchmark Index (`public_benchmark_30.jsonl`)",
        "",
        f"Fetched **{len(all_items)} real open-source English benchmark items** preserving native IDs, expert checklists, RACE weights, and state-update ground truths:",
        f"- `allenai/WildBench (v2/test)`: **{len(wb)} items** (Frontend / LLM / Coding tasks + expert `ground_truth_checklist`)",
        f"- `allenai/deepresearch-bench (en/test)`: **{len(dr)} items** (English Software / AI multi-source comparisons + RACE criteria)",
        f"- `bowen-upenn/PersonaMem-v2`: **{len(pm)} items** (`prev_pref -> current_state` dynamic state updates + distractors)",
        f"- `siyanzhao/prefeval_explicit`: **{len(pe)} items** (Explicit technical constraint adherence)",
        "",
        "## Suite Overview",
        "",
        "| ID | Source Dataset | Pillar | Prompt Preview | Ground-Truth Signal |",
        "| --- | --- | --- | --- | --- |",
    ]
    for it in all_items:
        p_short = it["prompt"].replace("\n", " ").replace("|", "\\|")[:72]
        if len(it["prompt"]) > 72:
            p_short += "..."
        if it["eval_pillar"] == "tech_qa_checklist_density":
            judge = f"{len(it['ground_truth_checklist'])} Checklist items (Ref: {it['baseline_ref_words']} words)"
        elif it["eval_pillar"] == "multi_source_fair_comparison":
            judge = f"RACE weights + Readability/Insight criteria ({it['topic']})"
        elif it["eval_pillar"] == "dynamic_user_state_and_evolution":
            judge = f"State update={it['is_state_update']} + 1 aligned / 3 stale options"
        else:
            judge = f"Anti-default prior trap ({it['topic']})"
        md.append(
            f"| `{it['suite_id']}` | `{it['source_dataset']}` | `{it['eval_pillar']}` | {p_short} | {judge} |"
        )

    preview_path = EVAL_DIR / "public_benchmark_30_index.md"
    preview_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Saved {len(all_items)} all-English benchmark items -> {jsonl_path}")
    print(f"Saved index -> {preview_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
