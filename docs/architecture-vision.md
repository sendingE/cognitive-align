# Architecture Vision: Universal Expression Alignment Layer

## 1. Cross-Agent Portability Without Hook Lock-in

Auditing Claude Code, Antigravity, Codex, Cursor, Gemini CLI, and OpenClaw reveals that **proprietary lifecycle hooks (`PreInvocation` / `UserPromptSubmit`) and real-time private transcript paths (`state.vscdb`, custom `.jsonl` layouts) are non-portable across hosts**.

To guarantee universal compatibility, `cognitive-align` relies strictly on the **three primitives supported across 100% of coding agents**:
1. **Global Instruction File** (`CLAUDE.md`, `GEMINI.md`, `AGENTS.md`, `.cursor/rules/*.mdc`)
2. **Standard Skill Package** (`SKILL.md` + `scripts/cog.py` + `references/`)
3. **Host Shell Execution** (`python3` standard library `sqlite3`)

```mermaid
flowchart LR
    S["One-time cog.py setup"] -. "Idempotent reversible block" .-> G["Global Rules (CLAUDE.md / GEMINI.md / AGENTS.md)"]
    G -- "~300 tokens (Expression Laws + Domain Macro-Map + Trigger)" --> M["Any Host LLM"]
    U["User Prompt"] --> M
    M -- "75% Routine single-point queries (0ms overhead)" --> T["Direct calibrated Markdown output"]
    M -- "25% Cross-domain / >=3 options: Model extracts [Problem + Candidate Terms]" --> Q["python3 cog.py query (<10ms SQLite)"]
    Q -- "Returns Mastery + 0-Baseline + 1-Hop Bridges + Scoped Glossary" --> M
    M -- "Exceeds complexity threshold" --> V["cog.py render -> Zero-CDN Interactive HTML Board"]
    H["Offline cog.py harvest"] -. "Cursor-tracked batch scan" .-> DB[("SQLite cognitive.db")]
    Q <--> DB
```

---

## 2. Five Classic Frameworks Locking Deterministic HTML Boards

Letting an LLM improvise HTML/CSS layouts reintroduces visual entropy and forces the user to decode a new UI on every run. `cog.py render` locks visual communication to **five classic frameworks** while restricting the LLM to a strict JSON payload:

| Layer | Classic Framework | Enforced Rule in `render.py` | Cognitive Problem Solved |
|---|---|---|---|
| **Macro Narrative** | **Barbara Minto's Pyramid Principle (BLUF + SCQA)** | Fixed top verdict banner + 4-cell SCQA header (`Situation / Complication / Question / Answer`) | Comprehend the core decision within 3 seconds of switching windows |
| **Working-Memory Cap** | **Sweller's Cognitive Load Theory & Cowan's $4 \pm 1$ Law** | Hard schema cap: `<= 5` candidates, `<= 5` primary visible criteria, `<= 65`-char cell summaries | Eliminates overwhelming 15×8 text-wall matrices |
| **Progressive Disclosure** | **Ben Shneiderman's Mantra** (*Overview first, zoom & filter, details-on-demand*) | 3-tier UI: primary matrix overview -> filter pills (`Divergent Δ≠0`, `Verified Only`) -> click cell to expand source evidence | Balances 10-second executive scanning with deep technical verification |
| **Fair Multi-Source Scoring** | **Stuart Pugh's Concept Selection Matrix** | Elects one known user `anchor` as the **`0-Baseline`**; scores alternatives as `+1`, `0`, or `-1` across identical orthogonal rows | Prevents cherry-picked vendor praise and grounds unfamiliar tools relative to a known system |
| **Visual Semantics** | **IBCS + Edward Tufte's Data-Ink Ratio** | Zero decorative chartjunk; invariant semantic badges (`■ Verified`, `□ Vendor Pitch`, `▲ Uncertain`) | Zero legend-decoding friction across sessions |

---

## 3. Pain-Point Traceability Audit

| Community Pain Point | Primary Mechanism | Safeguard Against Edge-Case Failure |
|---|---|---|
| **Comprehension & Cognitive Debt** | Strip `anchor` boilerplate; bridge `frontier` concepts via `Unfamiliar ≈ Anchor + ΔDiff` | Enforce **Invariants & Rejected Alternatives First** + 1-sentence **Falsifiable Check** (Naur *Theory Building*) |
| **Parallel Session Switching & Walls of Text** | Bold paragraph lead-ins (`**Takeaway** - `) + Cowan cap + Shneiderman drawers | Clock-independent **Session Re-entry Capsule** (`📍 [Goal \| Locked \| Decision Needed]`) |
| **Terminology Drift & Sycophancy** | Scoped `glossary` (`project:<slug>` > `global`) + Pugh `0-Baseline` + IBCS `Pitch` vs `Verified` | Mandatory **`Kill Criteria`** row stating exact conditions where the recommended winner flips |
