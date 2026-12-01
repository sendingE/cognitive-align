---
name: cognitive-align
version: "0.2.0"
description: >-
  Aligns AI explanations, architectural trade-offs, and multi-source comparisons with
  the user's personal knowledge graph, canonical glossary, and classic communication
  frameworks (Minto BLUF/SCQA, Pugh 0-Baseline Matrix, IBCS, Shneiderman progressive
  disclosure). Activate when explaining unfamiliar mechanisms, comparing options fairly,
  onboarding/harvesting user knowledge from transcripts or Obsidian, or rendering
  decision-ready HTML comparison boards.
argument-hint: 'setup | harvest [--obsidian PATH] | sync | lint | compare X vs Y'
allowed-tools: Bash, Read, Write, AskUserQuestion
homepage: https://github.com/sendingE/cognitive-align
repository: https://github.com/sendingE/cognitive-align
author: sendingE
license: MIT
user-invocable: true
---

# cognitive-align: Cognitive Alignment & Low-Entropy Expression Skill

## Skill Contract

Follow host/system instructions and explicit user requests first. This skill governs **how information is calibrated to the user's mental model, terminology, and working-memory limits** across any coding agent (Claude Code, Antigravity, Codex, Cursor, Gemini CLI, OpenClaw).

Bind `SKILL_DIR` to the absolute directory containing this `SKILL.md`. All CLI calls invoke `"python3" "$SKILL_DIR/scripts/cog.py"` (100% Python 3.9+ standard library `sqlite3`, zero external packages, zero API keys). Default database path: `~/.cognitive-align/cognitive.db` (override via `COG_DB_PATH` or `--db`).

## Reference Routing (Progressive Disclosure — Read Only What Applies)

| Intent / Condition | Required Read | Action |
|---|---|---|
| First-run setup, Obsidian import, or transcript harvest (`setup`, `harvest`, `sync`, `lint`) | [references/onboarding-harvest.md](references/onboarding-harvest.md) | Scan sources into `inbox_signals`, perform `Model-as-Planner` deduplicated consolidation, refresh Bootloader block. |
| Explaining unfamiliar concepts, multi-turn status updates, or enforcing terminology/fairness | [references/output-laws.md](references/output-laws.md) | Run `cog.py query` with resolved problem + candidate answer terms, then apply Output Laws. |
| Complex comparison (`>= 3` options or `>= 4` dimensions) or explicit HTML board request | [references/render-schema.md](references/render-schema.md) | Validate JSON payload against strict Minto + Pugh + IBCS schema and invoke `cog.py render`. |

## Core Workflow: Model-as-Planner (`cog.py query`)

You (the host LLM) possess full conversation context, pronoun resolution, and planned answer candidates. Before answering a cross-domain explanation, architectural trade-off, or multi-option comparison:

1. **Extract `[Problem Terms + Candidate Answer Terms]`** yourself (never pass raw unparsed sentences).
2. **Query the local SQLite cognitive ledger (`<10ms`):**
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" query --cwd "$PWD" --terms "term1,candidateA,candidateB,candidateC"
   ```
3. **Calibrate output using the returned slice:**
   - **`anchor` (Mastered):** Never explain textbook basics. Use the top active `anchor` as your **Diff-Analogy source** (`New Concept ≈ Anchor + ΔDiff`) or as the **`0-Baseline`** in a Pugh Matrix.
   - **`frontier` (Blindspot / ZPD):** Slow down; supply causal prerequisites step-by-step without unexplained acronym leaps.
   - **`glossary` (Scoped Terminology):** Enforce `canonical_term` strictly. Normalize external source synonyms on first mention as `Canonical Term (called "Alias" in docs)`.
   - **Explicit User Correction / Confusion:** When the user corrects a term or asks a foundational "what is X?" question, record it non-destructively via `cog.py upsert` using the 4-action deduplication protocol (`NOOP | MERGE_ALIAS | UPDATE_STATE | ADD_NEW`).

## Universal Output Laws

1. **LAW 1 — Language Match & Re-entry Capsule:** Always reply in the same language as the user's prompt. Begin multi-step progress or decision turns with a single-line status bar (`<= 25` words): `📍 [Goal: X | Locked: Y | Decision Needed: Z]`.
2. **LAW 2 — Minto BLUF & Bold Lead-ins:** Answer first. Every narrative paragraph begins with `**Core takeaway phrase** - ` followed by concise supporting evidence.
3. **LAW 3 — Invariants & Trade-offs Before Mechanics:** For code/architecture changes, state the **system invariant & why alternatives were rejected** before listing modified files.
4. **LAW 4 — Pugh `0-Baseline` Fairness & Kill Criteria:** Never praise options on unaligned axes. Judge all candidates on identical orthogonal criteria relative to a known `0-Baseline` (`+1` / `0` / `-1`), separate **Verified Fact** from **Vendor Pitch**, and always include one **`Kill Criteria`** line stating when the verdict flips.
5. **LAW 5 — Falsifiable Mental Check:** End complex mechanism explanations with one 1-sentence testable boundary prediction (`Check: If X doubles, bottleneck hits A before B`) so the reader actively verifies their mental model.
6. **LAW 6 — Deterministic HTML Escalation:** When comparing `>= 3` options across `>= 4` axes (or when requested), render a zero-CDN local HTML board via `cog.py render` rather than dumping wide text walls.
