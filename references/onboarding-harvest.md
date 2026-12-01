# Onboarding, Obsidian Distillation & Transcript Harvest

## 1. First-Run Setup (`/cognitive-align setup`)

1. Initialize database if absent:
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" init
   ```
2. Run offline cursor-tracked harvest across local agent transcripts (and optional Obsidian vault path if supplied):
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" harvest --source auto [--obsidian "/path/to/vault"]
   ```
   - `harvest` never modifies agent source files, never calls external APIs, and records file byte cursors in `harvest_cursors` so incremental runs finish in `<1s`.
   - For Obsidian vaults, `harvest` ranks notes by **incoming `[[wikilink]]` in-degree centrality** to separate genuine user knowledge anchors from isolated AI web-clippings.
3. Consolidate pending `inbox_signals` using **your host reasoning** (`sync` workflow below), present a **1-screen calibration summary** to the user for confirmation, then preview the Bootloader:
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" setup --dry-run
   ```
4. Only after explicit user confirmation, run `cog.py setup --apply` to write the reversible `<!-- COGNITIVE-ALIGN:START -->` block (`~300` tokens) into detected agent global instruction files (`CLAUDE.md`, `GEMINI.md`, `AGENTS.md`).

## 2. Two-Phase `sync` & `lint` Workflow (Zero API Keys)

1. Pull pending candidate observations:
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" inbox --limit 30
   ```
2. Compare candidates against existing domain concepts (`cog.py list-domain`) and apply deduplicated updates via `cog.py upsert` (`NOOP | MERGE_ALIAS | UPDATE_STATE | ADD_NEW`), then mark inbox items processed via `cog.py ack-inbox --ids all`.
3. Refresh the **Domain Macro-Map** inside global instruction files via `cog.py setup --apply`.
