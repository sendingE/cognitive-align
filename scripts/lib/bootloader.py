"""Generates and manages the ~300-token universal Bootloader block across coding agents."""

from __future__ import annotations

import collections
import pathlib
import sqlite3
from typing import Any

MARKER_START = "<!-- COGNITIVE-ALIGN:START -->"
MARKER_END = "<!-- COGNITIVE-ALIGN:END -->"


def build_bootloader_block(conn: sqlite3.Connection, skill_dir: pathlib.Path) -> str:
    rows = conn.execute(
        "SELECT domain, status, canonical_name FROM concepts ORDER BY confidence DESC, evidence_count DESC;"
    ).fetchall()

    by_status_domain: dict[str, dict[str, list[str]]] = {
        "anchor": collections.defaultdict(list),
        "familiar": collections.defaultdict(list),
        "frontier": collections.defaultdict(list),
    }
    for r in rows:
        bucket = by_status_domain.get(r["status"])
        if bucket is not None and len(bucket[r["domain"]]) < 4:
            bucket[r["domain"]].append(r["canonical_name"])

    def _fmt_tier(tier: str, empty_msg: str) -> str:
        doms = by_status_domain[tier]
        if not doms:
            return empty_msg
        parts = [f"{dom} ({', '.join(items)})" for dom, items in list(doms.items())[:5]]
        return "; ".join(parts)

    anchors_line = _fmt_tier("anchor", "pending initialization via cog.py setup / harvest")
    familiar_line = _fmt_tier("familiar", "pending initialization")
    frontier_line = _fmt_tier("frontier", "none recorded yet")

    gloss_rows = conn.execute(
        "SELECT canonical_term, avoid_terms FROM glossary WHERE scope = 'global' LIMIT 6;"
    ).fetchall()
    gloss_str = (
        "; ".join(f'use "{g["canonical_term"]}" instead of ({g["avoid_terms"]})' for g in gloss_rows)
        if gloss_rows
        else "enforce one canonical term per concept within each bounded context"
    )

    cog_cmd = f'python3 "{skill_dir / "scripts" / "cog.py"}"'

    lines = [
        MARKER_START,
        "## Cognitive Alignment Contract (Auto-Managed)",
        "- **Expression Laws**: (1) Always reply in the exact same language as the user's prompt. Lead with the answer (Minto BLUF) and start every narrative paragraph with `**Core takeaway** - `. (2) On multi-step progress or decision turns, emit `📍 [Goal: X | Locked: Y | Decision Needed: Z]` on line 1. (3) State system invariants & why alternatives were rejected before listing file mechanics. (4) Every option comparison must align on orthogonal criteria, include `Kill Criteria` (when the recommendation flips), and end complex mechanism explanations with a 1-sentence falsifiable `Check:`.",
        f"- **Mastered Domains (skip basic definitions; use as analogy source & Pugh 0-Baseline)**: {anchors_line}",
        f"- **Familiar Domains**: {familiar_line}",
        f"- **Frontier / Learning Domains (supply step-by-step causal chains; no jargon leaps)**: {frontier_line}",
        f"- **Terminology Locks**: {gloss_str}",
        f'- **Lookup & Board Escalation**: Answer routine single-point questions directly (0 script calls). Before cross-domain explanations, >=3-option comparisons, or uncertain mastery topics, run `{cog_cmd} query --cwd "$PWD" --terms "problem_term,candidateA,candidateB"`. Escalate >=3 options x >=4 axes comparisons to a local HTML board via the `cognitive-align` skill.',
        MARKER_END,
    ]
    return "\n".join(lines)


def detect_agent_rule_targets() -> list[tuple[str, pathlib.Path]]:
    home = pathlib.Path.home()
    candidates = [
        ("claude-code", home / ".claude" / "CLAUDE.md"),
        ("gemini-or-antigravity", home / ".gemini" / "GEMINI.md"),
        ("codex", home / ".codex" / "AGENTS.md"),
    ]
    existing: list[tuple[str, pathlib.Path]] = []
    for name, path in candidates:
        if path.exists() or path.parent.exists():
            existing.append((name, path))
    return existing


def sync_bootloader_to_targets(
    block: str,
    targets: list[tuple[str, pathlib.Path]] | None = None,
    apply: bool = False,
    uninstall: bool = False,
) -> dict[str, Any]:
    resolved_targets = targets if targets is not None else detect_agent_rule_targets()
    results: list[dict[str, Any]] = []

    for agent_name, path in resolved_targets:
        existed = path.exists()
        old_text = path.read_text(encoding="utf-8") if existed else ""
        has_marker = MARKER_START in old_text and MARKER_END in old_text

        if uninstall:
            if not has_marker:
                results.append({"agent": agent_name, "path": str(path), "status": "not_installed"})
                continue
            s_idx = old_text.index(MARKER_START)
            e_idx = old_text.index(MARKER_END) + len(MARKER_END)
            new_text = (old_text[:s_idx].rstrip() + "\n\n" + old_text[e_idx:].lstrip()).strip() + "\n"
            if apply:
                path.write_text(new_text, encoding="utf-8")
            results.append(
                {"agent": agent_name, "path": str(path), "status": "removed" if apply else "would_remove"}
            )
            continue

        if has_marker:
            s_idx = old_text.index(MARKER_START)
            e_idx = old_text.index(MARKER_END) + len(MARKER_END)
            new_text = old_text[:s_idx] + block + old_text[e_idx:]
            action_label = "updated" if apply else "would_update"
        else:
            sep = "\n\n" if old_text.strip() else ""
            new_text = old_text.rstrip() + sep + block + "\n"
            action_label = "appended" if apply else "would_append"

        if apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new_text, encoding="utf-8")
        results.append({"agent": agent_name, "path": str(path), "status": action_label})

    return {
        "apply": apply,
        "uninstall": uninstall,
        "approx_tokens": max(1, len(block) // 4),
        "targets": results,
        "block_preview": block,
    }
