# Deep Dive: Model-as-Planner, SQLite Schema & Deduplicated Lifecycle

## 1. What Is `Model-as-Planner` (Agentic Retrieval)?

**Core Principle:** *Borrow the host LLM's brain for semantic planning; keep the local script dumb, deterministic, and instant.*

Instead of bundling 300MB embedding models, heuristic tokenizers, or extra paid LLM API calls inside the external tool script, the active host LLM—which already sees the full conversation history, resolves pronouns, and knows which candidate solutions it plans to compare—compiles a clean structured query (`cog.py query --terms "SQLite WAL,LMDB,RocksDB,DuckDB"`).

### Industry Precedents
1. **Claude Code's Pivot from Vector RAG to Agentic Search (Boris Cherny / Anthropic):** Anthropic removed Claude Code's early local vector DB RAG pipeline in favor of model-planned `ripgrep / glob` searches—eliminating index staleness, chunking artifacts, and binary dependencies while outperforming cosine similarity.
2. **UC Berkeley MemGPT / Letta (*LLMs as Operating Systems*):** The LLM explicitly decides when to page archival disk memory (`SQLite`) in and out of core prompt memory.
3. **Anthropic's *Building Effective Agents*:** Separates probabilistic semantic planning (where LLMs excel) from deterministic storage, validation, and rendering (where local scripts excel).

---

## 2. SQLite 5-Table Schema (`~/.cognitive-align/cognitive.db`)

Stores compact cognitive state tuples (a few MBs over years of usage), never raw chat walls:

- **`concepts`**: `id`, `canonical_name`, `domain`, `status` (`anchor | familiar | frontier`), `confidence`, `evidence_count`, `last_seen_at`, `history_json`
- **`concept_aliases`**: `alias_norm` (PK) -> `concept_id` (FK, 1-to-many synonym normalization)
- **`glossary`**: `scope` (`global` or `project:<slug>`), `canonical_term`, `avoid_terms`, `one_line_def`
- **`analogies`**: `anchor_concept_id` (FK) -> `target_concept`, `diff_bridge`
- **`inbox_signals` & `harvest_cursors`**: Byte-offset cursors for incremental `<1s` transcript scans + staging queue for zero-API-key host consolidation.

---

## 3. Preventing Synonym Bloat & Updating Stale Knowledge

### Three-Layer Deduplication Defense
1. **Layer 1 (Zero-Token Alias Collision):** Normalized `alias_norm` lookup intercepts known variations (`"goroutine-leak"`, `"leaked goroutines"`) before any `INSERT`, incrementing `evidence_count` in-place.
2. **Layer 2 (`Mem0`-Style 4-Action Protocol):** Host consolidation chooses strictly among `NOOP`, `MERGE_ALIAS(target_id, alias)`, `UPDATE_STATE(target_id, status)`, or `ADD_NEW` after inspecting `cog.py list-domain`.
3. **Layer 3 (`cog.py lint`):** Flags intra-domain substring/token overlaps for periodic cleanup.

### Dynamic State Evolution
- **Promotion (`frontier -> familiar -> anchor`):** Repeated fluent usage without foundational confusion promotes former blindspots into new analogy anchors.
- **Granular Sub-Frontier Split (Recency Wins):** Asking an edge-case question inside a mastered domain (e.g., `SQLite WAL Checkpoint Starvation`) records a specific `frontier` node without demoting `SQLite WAL` as a whole.
- **Recency Decay (`exp(-days / 180)`):** Active tools outrank dormant legacy stacks during `0-Baseline` election.
