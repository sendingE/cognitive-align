<div align="center">

# cognitive-align

**Stop drowning in AI walls of text. Align every AI explanation, code review, and trade-off comparison with your personal mental model.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](#license)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20Stdlib%20Only-3776AB.svg)](#60-second-quickstart)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(SQLite%20WAL%20%2B%20FTS5)-success.svg)](#core-architecture--advantages)
[![Agent Skills Compatible](https://img.shields.io/badge/Works%20With-Claude%20Code%20%7C%20Codex%20%7C%20Cursor%20%7C%20Gemini%20CLI%20%7C%20OpenClaw-6366f1.svg)](#60-second-quickstart)

</div>

---

**`cognitive-align`** is a lightweight, zero-dependency **Agent Skill and Cognitive Ledger** built for developers running multiple parallel AI coding sessions.

When code generation becomes instant, **human comprehension bandwidth, context-switching fatigue, and comprehension debt** become the true bottleneck. Default LLMs waste your attention by lecturing on basics you already mastered, leaping over prerequisites in unfamiliar domains, drifting across inconsistent synonyms, and praising competing tools on cherry-picked marketing axes.

`cognitive-align` installs a **universal expression-alignment layer** across your coding agents—calibrating granularity to your personal knowledge topology, locking project terminology, and compiling complex multi-source evaluations into **deterministic Minto + Pugh + IBCS decision boards**.

---

## ⚡ 60-Second Quickstart

Requires **only Python 3.9+** (uses built-in `sqlite3` + `FTS5`—zero `pip install`, zero vector-DB bloat, zero runtime API keys).

### 1. Install the Skill

```bash
# Option A: Clone into the universal Agent Skills directory (or ~/.claude/skills/cognitive-align)
git clone https://github.com/sendingE/cognitive-align.git ~/.agents/skills/cognitive-align

# Option B: Install via Agent Skills CLI (if installed)
npx skills add sendingE/cognitive-align
```

### 2. Initialize Your Cognitive Ledger & Mount Global Bootloader

```bash
cd ~/.agents/skills/cognitive-align

# Initialize ~/.cognitive-align/cognitive.db and scan recent local agent transcripts (optional: add --obsidian /path/to/vault)
python3 scripts/cog.py init
python3 scripts/cog.py harvest --source auto

# Preview the reversible ~300-token global rule block across Claude Code, Codex, and Gemini/Antigravity
python3 scripts/cog.py setup --dry-run

# Apply once confirmed (cleanly removable anytime via --uninstall)
python3 scripts/cog.py setup --apply
```

### 3. Try the Deterministic HTML Decision Board

```bash
python3 scripts/cog.py render --out examples/storage-engine-board.html --open < examples/storage-engine-board.json
```

Once installed, **routine turns incur `0ms` script overhead** via your compact global Bootloader block, while cross-domain explanations and multi-option architecture comparisons automatically query `cog.py` (`<10ms`) to align with your mastered anchors and glossary.

---

## 👀 Before vs. After (10-Second Scan Test)

> **Prompt:** *"Just switched back to this terminal—our chat UI drops frames during 80 chunks/s token streaming. Should we use `startTransition`, `requestAnimationFrame` throttling, or raw DOM appends?"*

| ❌ Default Uncalibrated Agent (~340 words, ~85s read) | ✅ With `cognitive-align` (~115 words, ~18s scan) |
| :--- | :--- |
| Spends 200+ words explaining textbook definitions of React 18 Concurrent Rendering, Fiber 5ms time-slicing, and 60Hz `16.6ms` browser repaints *(concepts you already mastered)*. Buries the actual $O(N^2)$ AST re-parsing bottleneck at the bottom of four narrative paragraphs with no falsifiable verification check. | `📍 [Goal: Fix 80Hz streaming jank \| Locked: Render CPU bottleneck \| Decision: Approve rAF + block-memo]`<br><br>**Combine `rAF` buffering (~30fps) with memoized closed Markdown blocks; reject standalone `startTransition` and raw DOM appends.**<br>- **Core Invariant** - Jank comes from `80Hz × O(N) full Markdown re-parse = O(N²)`. `startTransition` only slices diffs; raw DOM appends break on retroactive code fences.<br>- **Kill Criteria** - Switch to raw DOM appends + virtualization only for unformatted plain-text logs (`>10k` lines).<br>- **Check** - Per-frame scripting stays flat (`<4ms`) from word 100 to 5,000 in Chrome Profiler. |

---

## 🧠 Core Philosophy & Advantages

### 1. Store Your *Cognitive Topology*, Not Another RAG Document Dump
Traditional PKM and RAG memory tools store *what documents exist*, which tells an LLM nothing about *what you already understand*. `cognitive-align` stores compact, high-leverage cognitive tuples in SQLite (`~/.cognitive-align/cognitive.db`):
- **`anchor` (Mastered):** Never waste words defining it; use it as a **Diff-Analogy Bridge** (`Unfamiliar Concept ≈ Your Known Anchor + ΔKey Difference`) and elect it automatically as the **`0-Baseline`** in comparison matrices.
- **`frontier` (Active Learning / Blindspot):** Slow down and supply step-by-step causal chains without unexplained jargon leaps.
- **`glossary` (Scoped Ubiquitous Language):** Enforces canonical terms (`project:<repo>` overriding `global`) to stop synonym drift (`Session` vs. `Thread` vs. `Worker Run`) across parallel chats.

### 2. `Model-as-Planner` Retrieval (`<10ms`, 100% Cross-Agent Portable)
Instead of relying on non-portable IDE lifecycle hooks or 300MB local embedding models:
- **Host Brain + Deterministic Local Engine:** The active host LLM—which already sees conversation context, resolves pronouns, and knows which candidate tools it plans to compare—executes one targeted lookup (`cog.py query --terms "problem,candidateA,candidateB"`).
- **Universal Compatibility:** Works identically in Claude Code, OpenAI Codex CLI, Cursor, Gemini CLI, Antigravity, Windsurf, and OpenClaw using only global Markdown rules + standard `SKILL.md` + Python stdlib `sqlite3`.

### 3. Three-Layer Anti-Duplication & Knowledge Evolution
Prevents synonym bloat (`"goroutine leak"` / `"leaked goroutines"` / `"unclosed goroutine"`) and stale-profile drift:
1. **Layer 1 (Zero-Token Alias Collision):** Normalized `UNIQUE(alias_norm)` foreign keys intercept known phrasings in-place.
2. **Layer 2 (4-Action Consolidation Protocol):** Enforces `NOOP | MERGE_ALIAS | UPDATE_STATE | ADD_NEW` against existing domain concepts.
3. **Layer 3 (Temporal Promotion & Decay):** Promotes `frontier → familiar → anchor` as you master concepts, splits granular sub-frontiers on edge-case questions, and applies `exp(-days / 180)` recency weighting.

### 4. Deterministic HTML Comparison Boards Locked to 5 Classic Frameworks
Free-form "Generative UI" often invents inconsistent layouts that increase extraneous cognitive load. `cog.py render` restricts the LLM to a strict JSON schema and compiles zero-CDN HTML boards governed by five proven frameworks:

| Layer | Classic Framework | Enforced Mechanism |
| :--- | :--- | :--- |
| **Macro Structure** | **Minto Pyramid Principle (BLUF + SCQA)** | Answer-first verdict + 4-cell `Situation / Complication / Question / Answer` header |
| **Memory Bounds** | **Sweller Cognitive Load & Cowan's $4 \pm 1$ Law** | Hard schema cap: `<= 5` candidates, `<= 5` primary axes, `<= 65`-char cell summaries |
| **Interaction Flow** | **Shneiderman's Mantra** (*Overview, filter, details-on-demand*) | Filter divergent axes (`Δ ≠ 0`) or click any cell to expand underlying source evidence |
| **Fair Scoring** | **Stuart Pugh `0-Baseline` Selection Matrix** | Scores every alternative (`+1 / 0 / -1`) across identical orthogonal axes relative to a known baseline |
| **Visual Grammar** | **IBCS + Edward Tufte Data-Ink Ratio** | Invariant notation separating `■ Verified Fact`, `□ Vendor Pitch`, and `▲ Single-Source Uncertain`, paired with mandatory anti-sycophancy **`Kill Criteria`** |

---

## 🔍 Problems This Skill Solves (When to Use)

`cognitive-align` is purpose-built for developers and teams searching for ways to:
- **Mitigate Comprehension Debt & Cognitive Debt** in high-velocity vibe coding and multi-agent code reviews (preserving Peter Naur's *Theory Building* via explicit system invariants and falsifiable boundary checks).
- **Eliminate Context-Switching Fatigue Across Parallel Coding Agents** using single-line `📍 Session Re-entry Capsules`.
- **Adapt AI Explanations to Personal Expertise Levels** (bridging unfamiliar domains via known engineering anchors without static "ELI5" oversimplification or dense academic walls of text).
- **Enforce Domain-Driven Design (DDD) Ubiquitous Language** and stop terminology drift across multi-session agent workflows.
- **Prevent LLM Sycophancy & Unaligned Tool Comparisons** during architecture ADRs, library selection, and deep-research synthesis.
- **Distill AI-Maintained Obsidian Vaults & Chat Logs** into an actionable user mental-model index (filtering high-centrality `[[wikilink]]` hubs from untouched web clippings).

---

## 🛠️ CLI Reference (`scripts/cog.py`)

| Command | Purpose |
| :--- | :--- |
| `cog.py init` | Initialize `~/.cognitive-align/cognitive.db` schema and default orthogonal rubrics |
| `cog.py query --cwd "$PWD" --terms "a,b,c"` | `<10ms` lookup returning mastery states, elected Pugh `0-Baseline`, 1-hop analogies, and scoped glossary |
| `cog.py upsert --action <ACTION> ...` | Deduplicated concept mutation (`NOOP \| MERGE_ALIAS \| UPDATE_STATE \| ADD_NEW`) |
| `cog.py glossary --term X --avoid "Y,Z"` | Lock canonical terminology globally or per `project:<slug>` |
| `cog.py analogy --anchor A --target B --diff D` | Bind a reusable `Target ≈ Anchor + ΔDiff` bridge |
| `cog.py harvest --source auto [--obsidian PATH]` | Incremental byte-cursor scan of local transcripts & Obsidian `[[wikilink]]` hubs |
| `cog.py lint` | Detect intra-domain near-duplicate concepts for cleanup |
| `cog.py setup [--dry-run \| --apply \| --uninstall]` | Manage the reversible `~300-token` Bootloader block in global agent instruction files |
| `cog.py render --out board.html < payload.json` | Validate JSON schema and compile a zero-CDN Minto + Pugh + IBCS HTML board |

---

## 📊 Reproducible A/B Evaluation Suite

`eval/` ships with an automated **Promptfoo** A/B benchmark harness combining deterministic Python word-budget/contract assertions with heterogeneous LLM-as-a-Judge atomic checklists across **30 real open-source benchmark items** (`WildBench`, `DeepResearch-Bench`, `PersonaMem-v2`, `PrefEval`):

```bash
# Run unit & integration tests (0 external packages, ~60ms)
python3 -m unittest discover -s tests -v

# Run automated Promptfoo A/B evaluation
cp .env.example .env   # Configure OPENAI_API_KEY (or OPENROUTER_API_KEY)
npx -y promptfoo@latest eval -c eval/promptfooconfig.yaml --env-path .env -j 4 --filter-first-n 8
npx -y promptfoo@latest view
```

---

## 📁 Repository Structure

```text
cognitive-align/
├── SKILL.md                     # Universal Agent Skill contract
├── references/                  # Lazy-loaded output laws, HTML JSON schema & onboarding protocol
├── scripts/
│   ├── cog.py                   # Zero-dependency CLI entrypoint
│   └── lib/                     # SQLite FTS5 engine, harvester, bootloader & HTML renderer
├── examples/                    # Sample JSON comparison payload & rendered HTML board
├── eval/                        # Promptfoo A/B harness, 4-domain arena & 30-item public suite
├── tests/                       # End-to-end unittest suite
└── docs/                        # Community research, architecture & lifecycle deep-dives
```

## License

[MIT](./LICENSE)
