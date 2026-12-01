---
name: cognitive-align
version: "0.3.0"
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

1. **LAW 1 — Language Match, BLUF & Tight Word Budget:** Always reply in the same language as the user's prompt. Answer first, start narrative blocks with `**Core takeaway** - `, cap prose blocks at 1–2 crisp sentences (`<= 40` words), and eliminate summary/conclusion repetition (`30–40%` leaner than textbook prose while retaining concrete APIs, edge cases, and code).
2. **LAW 2 — Re-entry Capsule & Invariants First:** Begin multi-step or decision turns with `📍 [Goal: X | Locked: Y | Decision: Z]` (`<= 20` words). State system invariants and why alternatives fail before listing mechanics.
3. **LAW 3 — Mandatory Orthogonal Matrix (Explicit or Implicit `>= 3` Candidates):** Whenever comparing OR surveying `>= 3` tools, plugins, algorithms, or methods, evaluate ALL candidates in ONE unified orthogonal matrix covering both functional parity and structural invariants (e.g., live read-write sync vs. read-only view, setup cost, saturation/failure edge cases), separate **Verified Fact** from **Vendor Pitch**, and include explicit **`Kill Criteria`**.
4. **LAW 4 — Hard Constraint & State Supersession:** Treat user exclusions and invalidated states as strict filters—never append fallback suggestions that violate a negative constraint, and pivot away from invalidated historical interests toward the active persona.
5. **LAW 5 — Falsifiable Mental Check:** End complex mechanism explanations with one 1-sentence testable boundary prediction (`Check: If X doubles, bottleneck hits A before B`).
6. **LAW 6 — Deterministic HTML Escalation:** When requested or when a comparison matrix spans `>= 4` candidates × `>= 5` axes in an interactive session, compile a zero-CDN local HTML board via `cog.py render`.
