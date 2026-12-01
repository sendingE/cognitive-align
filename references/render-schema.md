# Deterministic HTML Board Schema (Minto + Cowan + Shneiderman + Pugh + IBCS)

Never write raw ad-hoc HTML/CSS when comparing complex options. Output a JSON object conforming strictly to the schema below and pipe it via stdin to `cog.py render`:

```bash
python3 "$SKILL_DIR/scripts/cog.py" render --out "<output_html_path>" <<'JSON_EOF'
{ ... }
JSON_EOF
```

## Theoretical Constraints Enforced by the Renderer

The Python renderer validates and rejects payloads violating cognitive load limits:

1. **Minto SCQA + BLUF Header (Required):**
   - `title`: `<= 80` chars.
   - `verdict`: One-sentence decision-first takeaway (`<= 180` chars).
   - `scqa`: `{ "situation": "...", "complication": "...", "question": "...", "answer": "..." }`.
   - `reentry`: `{ "goal": "...", "locked": "...", "pending_decision": "..." }`.
2. **Cowan Working-Memory Cap ($4 \pm 1$ Chunks):**
   - `candidates`: `2` to `5` options max (including 1 `is_baseline: true` option).
   - `dimensions`: Primary visible orthogonal criteria capped at `5` (`is_primary: true`); secondary criteria (`is_primary: false`, up to `5` more) fold into the **Shneiderman Details-on-Demand** drawer.
   - Cell `summary` length: `<= 65` chars so the Pugh grid scans in `<10` seconds; longer reasoning belongs in `detail` (revealed on click).
3. **Pugh `0-Baseline` Fairness & IBCS Evidence Notation:**
   - Exactly **one** candidate must have `"is_baseline": true` (preferably an `anchor` from `cog.py query`). Its scores across all dimensions must be `0`.
   - Non-baseline cells score `+1` (better than baseline), `0` (comparable), or `-1` (worse than baseline).
   - Every cell carries `"evidence_tier"`:
     - `"verified"` -> IBCS solid badge (benchmark, source code, or reproduced production evidence)
     - `"pitch"` -> IBCS dashed outline badge (vendor claim / docs pitch, unverified)
     - `"uncertain"` -> Amber warning badge (single-source or thin evidence)
4. **Anti-Sycophancy & Theory Building Footer (Required):**
   - `kill_criteria`: Array of `1` to `4` concrete conditions under which the recommended winner flips to a runner-up.
   - `mental_check`: One falsifiable boundary prediction.
   - `analogies`: Optional `0` to `3` bridge cards (`{ "target": "...", "anchor": "...", "diff": "..." }`).

## Canonical JSON Payload Example

```json
{
  "title": "Local Knowledge Retrieval Engine Selection",
  "verdict": "Adopt SQLite WAL + FTS5 + normalized alias table as the zero-dependency default; drop bundled vector stores.",
  "reentry": {
    "goal": "Select cross-agent storage engine",
    "locked": "Zero pip dependencies, <15ms cold lookup",
    "pending_decision": "Confirm optional vector extension boundary"
  },
  "scqa": {
    "situation": "Personal cognitive nodes across dozens of domains must be recalled in <10ms per turn",
    "complication": "Local embedding libraries add 300MB+ weights and break zero-install portability",
    "question": "Under Model-as-Planner, which local engine maximizes signal-to-noise and portability?",
    "answer": "Let the host LLM expand synonyms/candidates; let stdlib SQLite FTS5 handle exact lookup"
  },
  "candidates": [
    {"id": "sqlite", "name": "SQLite WAL + FTS5", "is_baseline": true, "tag": "⚡ Known Anchor (0-Baseline)"},
    {"id": "duckdb", "name": "DuckDB FTS", "is_baseline": false, "tag": "Embedded OLAP"},
    {"id": "lancedb", "name": "LanceDB", "is_baseline": false, "tag": "Embedded Vector DB"}
  ],
  "dimensions": [
    {
      "id": "deps",
      "name": "Zero-Dependency Portability",
      "weight": "Hard Gate",
      "is_primary": true,
      "cells": {
        "sqlite": {"score": 0, "evidence_tier": "verified", "summary": "Bundled in Python stdlib everywhere", "detail": "Ships natively with Python 3.9+ across macOS, Linux, and Windows"},
        "duckdb": {"score": -1, "evidence_tier": "verified", "summary": "Requires binary wheel + extension fetch", "detail": "Offline sandboxes block runtime FTS extension downloads"},
        "lancedb": {"score": -1, "evidence_tier": "verified", "summary": "Requires PyArrow + embedding weights", "detail": "300MB+ footprint violates drop-in skill portability"}
      }
    }
  ],
  "analogies": [
    {"target": "LanceDB IVF-PQ Index", "anchor": "SQLite B-Tree Page Index", "diff": "Replaces exact ordered key splits with quantized vector Voronoi buckets for fuzzy recall"}
  ],
  "kill_criteria": [
    "Switch to LanceDB or sqlite-vec if queries must run in a headless UI without an active host LLM to expand colloquial phrasing."
  ],
  "mental_check": "Check: Concurrent upserts across 4 parallel coding sessions stay lock-free under SQLite WAL while UNIQUE(alias_norm) prevents duplicate rows."
}
```
