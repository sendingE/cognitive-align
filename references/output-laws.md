# Output Laws & Deduplicated Upsert Protocol

## 1. Cognitive Calibration Matrix

When `cog.py query` returns concept states and glossary bindings:

| State in `cognitive.db` | Mandatory Expression Behavior | Forbidden Anti-Pattern |
|---|---|---|
| `anchor` (Mastered, high confidence) | Skip introductory definitions completely. Use as a **Bridge Analogy** (`Unfamiliar Y ≈ Known Anchor A, except Dimension D changes to Z`) or **Pugh `0-Baseline`**. | Explaining textbook basics of `A` ("SQLite WAL is a write-ahead log mode that..."). |
| `familiar` (Working knowledge) | State conclusions and edge-case mechanics directly; include a 1-clause reminder only if subtle. | Full beginner tutorials or cryptic unexplained edge-case jargon. |
| `frontier` (Active learning / prior gap) | Build a 2-3 step causal chain from an `anchor` to the `frontier` concept; explain why the mechanism exists before naming internal jargon. | Dropping 4 unfamiliar acronyms in one sentence. |
| `unknown` (Unseen in DB) | Check the user's **Domain Macro-Map**; borrow an analogy from their strongest `anchor` domain. | Assuming deep mastery in an unfamiliar domain. |

## 2. Four-Action Anti-Duplication Upsert Protocol (`Mem0`-Style)

**NEVER blindly insert raw phrases into `concepts`.** Before adding or updating knowledge from conversation signals or `inbox_signals`, inspect existing domain concepts via `cog.py list-domain --domain <domain>` (or let `cog.py upsert` surface alias collisions) and choose **exactly one** operation:

1. **`NOOP`** — Concept and mastery status already match `cognitive.db`. Do nothing.
2. **`MERGE_ALIAS`** — Same underlying concept phrased differently (e.g., `"leaked goroutines"`, `"unclosed go routine"` -> existing `Goroutine Leak`). Run:
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" upsert --action MERGE_ALIAS --target-id <ID> --name "<new_alias>"
   ```
3. **`UPDATE_STATE`** — Existing concept whose mastery evolved (e.g., user now applies a former `frontier` fluently -> promote to `familiar` or `anchor`; or user hit a subtle sub-bug -> add granular `frontier`). Run:
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" upsert --action UPDATE_STATE --target-id <ID> --status <anchor|familiar|frontier> --reason "<why>"
   ```
4. **`ADD_NEW`** — Genuinely distinct concept absent from the domain list. Run:
   ```bash
   python3 "$SKILL_DIR/scripts/cog.py" upsert --action ADD_NEW --name "<Canonical Name>" --domain "<domain>" --status <status> --aliases "alias1,alias2" --note "<1-line context>"
   ```

## 3. Terminology Alignment (`glossary`)

- `project:<workspace_slug>` scope always overrides `global` scope (DDD Bounded Context).
- When summarizing external docs/repos that use an alias listed in `avoid_terms`, normalize to `canonical_term` immediately and annotate **once** on first appearance: `Canonical Term (termed "Alias" in source)`.
