"""Deterministic Python assertions invoked by Promptfoo (`file://promptfoo_assertions.py:...`).

Evaluates English word-count efficiency, canonical glossary compliance, scannable bold lead-ins,
and anti-sycophancy Kill Criteria—completely decoupled from LLM-as-a-Judge to prevent Verbosity Bias.
"""

from __future__ import annotations

import re
from typing import Any


def _word_count(text: str) -> int:
    cleaned = re.sub(r"[|`#*\-]+", " ", text or "")
    return len(cleaned.split())


def check_expression_contract(output: str, context: dict[str, Any]) -> dict[str, Any]:
    """Deterministic structural & word-budget scorer for cognitive-align."""
    vars_dict = (context or {}).get("vars") or {}
    pillar = str(vars_dict.get("eval_pillar", ""))
    baseline_words = int(vars_dict.get("baseline_ref_words") or 380)
    avoid_csv = str(vars_dict.get("avoid_terms") or "")

    words = _word_count(output)
    reasons: list[str] = []
    score = 1.0

    # 1. Check forbidden synonym drift if glossary avoid_terms exist
    if avoid_csv:
        for bad in [x.strip() for x in avoid_csv.split(",") if x.strip()]:
            if re.search(rf"\b{re.escape(bad)}\b", output, re.IGNORECASE):
                score -= 0.35
                reasons.append(f"Terminology drift violation: '{bad}'")

    # 2. Check structured scannability (bold lead-ins `**...** -` or Markdown matrix table)
    has_bold_lead = bool(re.search(r"\*\*[^*\n]{2,60}\*\*\s*[-—:]", output))
    has_table = "|" in output and "---" in output
    if not (has_bold_lead or has_table):
        score -= 0.25
        reasons.append("Missing scannable `**Takeaway** -` lead-ins or comparison matrix")

    # 3. For multi-source comparison tasks, require explicit Kill Criteria / flip conditions
    if pillar == "multi_source_fair_comparison":
        low = output.lower()
        has_kill = any(
            k in low
            for k in ("kill criteria", "when to switch", "when not to", "flip condition", "choose instead")
        )
        if not has_kill:
            score -= 0.25
            reasons.append("Comparison missing explicit 'Kill Criteria' / flip boundary")

    # 4. Word-count budget guard against bloated walls of text
    if baseline_words > 0 and words > int(baseline_words * 1.15):
        score -= 0.25
        reasons.append(f"Word count ({words}w) exceeds baseline budget ({baseline_words}w) by >15%")
    else:
        reasons.append(f"Word count={words}w (budget={baseline_words}w)")

    final_score = max(0.0, round(score, 2))
    return {
        "pass": final_score >= 0.7,
        "score": final_score,
        "reason": "; ".join(reasons),
    }
