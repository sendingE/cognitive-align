"""Zero-dependency SQLite3 + FTS5 cognitive ledger engine.

Implements:
- 5 core tables + FTS5 index (with graceful LIKE fallback) + cursors & session touch tracking
- 3-layer deduplication (deterministic alias collision + 4-action Mem0-style upsert + domain lint)
- <10ms Model-as-Planner slice retrieval with recency decay, 1-hop analogy expansion,
  scoped DDD glossary resolution, and automatic Pugh 0-Baseline election.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import pathlib
import re
import sqlite3
from typing import Any

DEFAULT_DB_PATH = os.path.expanduser("~/.cognitive-align/cognitive.db")
VALID_STATUSES = ("anchor", "familiar", "frontier")
VALID_ACTIONS = ("NOOP", "MERGE_ALIAS", "UPDATE_STATE", "ADD_NEW")

DEFAULT_RUBRICS = [
    (
        "library_selection",
        "Library & Component Selection",
        json.dumps(
            [
                "Zero-Dependency & Install Friction",
                "Core Latency & Throughput",
                "Maintenance & Ecosystem",
                "Cognitive & Debugging Overhead",
                "Lock-in & Portability",
            ]
        ),
        "Verified source code & benchmarks > reproduced community reports > vendor pitch",
    ),
    (
        "architecture_tradeoff",
        "System Architecture Trade-off",
        json.dumps(
            [
                "Core Invariant Preservation",
                "Blast Radius & Failure Isolation",
                "Concurrency & Scaling Bottleneck",
                "Migration & Rollback Cost",
                "Team Comprehension Load",
            ]
        ),
        "Surface invariant-breaking edge cases and explicit kill criteria first",
    ),
]


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def normalize_alias(text: str) -> str:
    """Deterministic Layer-1 alias normalizer (lowercase, strip separators/punctuation)."""
    s = text.strip().lower()
    s = re.sub(r"[\s\-_./\\:()\[\]\"'`]+", "", s)
    return s


def resolve_db_path(explicit_path: str | None = None) -> pathlib.Path:
    raw = explicit_path or os.environ.get("COG_DB_PATH") or DEFAULT_DB_PATH
    path = pathlib.Path(os.path.expanduser(raw)).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect_db(explicit_path: str | None = None) -> sqlite3.Connection:
    path = resolve_db_path(explicit_path)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    init_schema(conn)
    return conn


def _has_fts5(conn: sqlite3.Connection) -> bool:
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS _fts5_probe USING fts5(x);")
        conn.execute("DROP TABLE IF EXISTS _fts5_probe;")
        return True
    except sqlite3.OperationalError:
        return False


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS concepts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT NOT NULL UNIQUE,
            domain TEXT NOT NULL DEFAULT 'general',
            status TEXT NOT NULL CHECK(status IN ('anchor', 'familiar', 'frontier')),
            confidence REAL NOT NULL DEFAULT 0.8,
            evidence_count INTEGER NOT NULL DEFAULT 1,
            summary_note TEXT NOT NULL DEFAULT '',
            updated_reason TEXT NOT NULL DEFAULT 'init',
            last_seen_at TEXT NOT NULL,
            history_json TEXT NOT NULL DEFAULT '[]'
        );

        CREATE TABLE IF NOT EXISTS concept_aliases (
            alias_norm TEXT PRIMARY KEY,
            alias_display TEXT NOT NULL,
            concept_id INTEGER NOT NULL REFERENCES concepts(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_concepts_domain_status ON concepts(domain, status);
        CREATE INDEX IF NOT EXISTS idx_aliases_concept_id ON concept_aliases(concept_id);

        CREATE TABLE IF NOT EXISTS glossary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scope TEXT NOT NULL DEFAULT 'global',
            canonical_term TEXT NOT NULL,
            avoid_terms TEXT NOT NULL DEFAULT '',
            one_line_def TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL,
            UNIQUE(scope, canonical_term)
        );

        CREATE TABLE IF NOT EXISTS analogies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anchor_concept_id INTEGER NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
            target_concept TEXT NOT NULL,
            target_norm TEXT NOT NULL,
            diff_bridge TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(anchor_concept_id, target_norm)
        );

        CREATE TABLE IF NOT EXISTS rubrics (
            scenario_type TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            orthogonal_axes_json TEXT NOT NULL,
            weight_rules TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS inbox_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_agent TEXT NOT NULL,
            source_ref TEXT NOT NULL DEFAULT '',
            signal_kind TEXT NOT NULL DEFAULT 'observation',
            domain_hint TEXT NOT NULL DEFAULT 'general',
            term_raw TEXT NOT NULL,
            context_snippet TEXT NOT NULL DEFAULT '',
            processed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS harvest_cursors (
            source_path TEXT PRIMARY KEY,
            byte_offset INTEGER NOT NULL DEFAULT 0,
            mtime REAL NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS session_touches (
            workspace_key TEXT PRIMARY KEY,
            last_query_at TEXT NOT NULL,
            last_terms TEXT NOT NULL DEFAULT ''
        );
        """
    )
    if _has_fts5(conn):
        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS concepts_fts USING fts5(
                concept_id UNINDEXED,
                canonical_name,
                domain,
                aliases_blob,
                summary_note
            );
            """
        )
    for scenario_type, title, axes_json, weight_rules in DEFAULT_RUBRICS:
        conn.execute(
            """
            INSERT OR IGNORE INTO rubrics(scenario_type, title, orthogonal_axes_json, weight_rules)
            VALUES (?, ?, ?, ?);
            """,
            (scenario_type, title, axes_json, weight_rules),
        )
    conn.commit()


def _sync_fts_row(conn: sqlite3.Connection, concept_id: int) -> None:
    try:
        conn.execute("DELETE FROM concepts_fts WHERE concept_id = ?;", (str(concept_id),))
        row = conn.execute("SELECT * FROM concepts WHERE id = ?;", (concept_id,)).fetchone()
        if not row:
            return
        aliases = conn.execute(
            "SELECT alias_display FROM concept_aliases WHERE concept_id = ?;",
            (concept_id,),
        ).fetchall()
        aliases_blob = " ".join(a["alias_display"] for a in aliases)
        conn.execute(
            """
            INSERT INTO concepts_fts(concept_id, canonical_name, domain, aliases_blob, summary_note)
            VALUES (?, ?, ?, ?, ?);
            """,
            (str(concept_id), row["canonical_name"], row["domain"], aliases_blob, row["summary_note"]),
        )
    except sqlite3.OperationalError:
        pass


def _bind_alias(conn: sqlite3.Connection, concept_id: int, alias_text: str) -> bool:
    norm = normalize_alias(alias_text)
    if not norm:
        return False
    existing = conn.execute(
        "SELECT concept_id FROM concept_aliases WHERE alias_norm = ?;", (norm,)
    ).fetchone()
    if existing:
        return existing["concept_id"] == concept_id
    conn.execute(
        "INSERT INTO concept_aliases(alias_norm, alias_display, concept_id) VALUES (?, ?, ?);",
        (norm, alias_text.strip(), concept_id),
    )
    return True


def find_by_alias(conn: sqlite3.Connection, term: str) -> sqlite3.Row | None:
    norm = normalize_alias(term)
    if not norm:
        return None
    return conn.execute(
        """
        SELECT c.* FROM concept_aliases a
        JOIN concepts c ON c.id = a.concept_id
        WHERE a.alias_norm = ?;
        """,
        (norm,),
    ).fetchone()


def upsert_concept(
    conn: sqlite3.Connection,
    action: str,
    *,
    target_id: int | None = None,
    name: str | None = None,
    domain: str = "general",
    status: str = "familiar",
    confidence: float = 0.85,
    aliases: list[str] | None = None,
    note: str = "",
    reason: str = "manual",
) -> dict[str, Any]:
    """Executes the 4-action Mem0-style deduplicated upsert protocol."""
    action = action.upper().strip()
    if action not in VALID_ACTIONS:
        raise ValueError(f"Unsupported action '{action}'; must be one of {VALID_ACTIONS}")
    now = utc_now_iso()
    aliases = [a.strip() for a in (aliases or []) if a and a.strip()]

    if action == "NOOP":
        if target_id:
            conn.execute(
                "UPDATE concepts SET evidence_count = evidence_count + 1, last_seen_at = ? WHERE id = ?;",
                (now, target_id),
            )
            conn.commit()
        return {"applied": "NOOP", "concept_id": target_id}

    if action == "MERGE_ALIAS":
        if not target_id:
            raise ValueError("MERGE_ALIAS requires target_id")
        row = conn.execute("SELECT * FROM concepts WHERE id = ?;", (target_id,)).fetchone()
        if not row:
            raise ValueError(f"Concept id={target_id} not found")
        merged = []
        for cand in ([name] if name else []) + aliases:
            if cand and _bind_alias(conn, target_id, cand):
                merged.append(cand)
        conn.execute(
            "UPDATE concepts SET evidence_count = evidence_count + 1, last_seen_at = ? WHERE id = ?;",
            (now, target_id),
        )
        _sync_fts_row(conn, target_id)
        conn.commit()
        return {
            "applied": "MERGE_ALIAS",
            "concept_id": target_id,
            "canonical_name": row["canonical_name"],
            "added_aliases": merged,
        }

    if action == "UPDATE_STATE":
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'")
        if not target_id and name:
            hit = find_by_alias(conn, name)
            if hit:
                target_id = hit["id"]
        if not target_id:
            raise ValueError("UPDATE_STATE requires valid target_id or known alias name")
        row = conn.execute("SELECT * FROM concepts WHERE id = ?;", (target_id,)).fetchone()
        if not row:
            raise ValueError(f"Concept id={target_id} not found")
        history = json.loads(row["history_json"] or "[]")
        if row["status"] != status:
            history.append({"at": now, "from": row["status"], "to": status, "reason": reason})
        new_note = note if note else row["summary_note"]
        conn.execute(
            """
            UPDATE concepts
            SET status = ?, confidence = ?, evidence_count = evidence_count + 1,
                summary_note = ?, updated_reason = ?, last_seen_at = ?, history_json = ?
            WHERE id = ?;
            """,
            (
                status,
                confidence,
                new_note,
                reason,
                now,
                json.dumps(history[-10:]),
                target_id,
            ),
        )
        for cand in aliases:
            _bind_alias(conn, target_id, cand)
        _sync_fts_row(conn, target_id)
        conn.commit()
        return {
            "applied": "UPDATE_STATE",
            "concept_id": target_id,
            "canonical_name": row["canonical_name"],
            "old_status": row["status"],
            "new_status": status,
        }

    if not name or not name.strip():
        raise ValueError("ADD_NEW requires non-empty name")
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'")

    for probe in [name] + aliases:
        collision = find_by_alias(conn, probe)
        if collision:
            cid = collision["id"]
            merged = []
            for cand in [name] + aliases:
                if _bind_alias(conn, cid, cand):
                    merged.append(cand)
            conn.execute(
                "UPDATE concepts SET evidence_count = evidence_count + 1, last_seen_at = ? WHERE id = ?;",
                (now, cid),
            )
            _sync_fts_row(conn, cid)
            conn.commit()
            return {
                "applied": "AUTO_MERGED_COLLISION",
                "concept_id": cid,
                "canonical_name": collision["canonical_name"],
                "status": collision["status"],
                "added_aliases": merged,
            }

    cur = conn.execute(
        """
        INSERT INTO concepts(
            canonical_name, domain, status, confidence, evidence_count,
            summary_note, updated_reason, last_seen_at, history_json
        ) VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?);
        """,
        (
            name.strip(),
            domain.strip().lower() or "general",
            status,
            confidence,
            note.strip(),
            reason,
            now,
            json.dumps([{"at": now, "to": status, "reason": reason}]),
        ),
    )
    cid = int(cur.lastrowid)
    for cand in [name] + aliases:
        _bind_alias(conn, cid, cand)
    _sync_fts_row(conn, cid)
    conn.commit()
    return {"applied": "ADD_NEW", "concept_id": cid, "canonical_name": name.strip(), "status": status}


def upsert_glossary(
    conn: sqlite3.Connection,
    canonical_term: str,
    avoid_terms: str,
    one_line_def: str = "",
    scope: str = "global",
) -> dict[str, Any]:
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO glossary(scope, canonical_term, avoid_terms, one_line_def, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(scope, canonical_term) DO UPDATE SET
            avoid_terms = excluded.avoid_terms,
            one_line_def = excluded.one_line_def,
            updated_at = excluded.updated_at;
        """,
        (scope.strip(), canonical_term.strip(), avoid_terms.strip(), one_line_def.strip(), now),
    )
    conn.commit()
    return {"scope": scope, "canonical_term": canonical_term, "avoid_terms": avoid_terms}


def upsert_analogy(
    conn: sqlite3.Connection, anchor_name_or_id: str | int, target_concept: str, diff_bridge: str
) -> dict[str, Any]:
    if isinstance(anchor_name_or_id, int) or str(anchor_name_or_id).isdigit():
        row = conn.execute("SELECT * FROM concepts WHERE id = ?;", (int(anchor_name_or_id),)).fetchone()
    else:
        row = find_by_alias(conn, str(anchor_name_or_id))
    if not row:
        raise ValueError(f"Anchor concept '{anchor_name_or_id}' not found in concepts table")
    now = utc_now_iso()
    tnorm = normalize_alias(target_concept)
    conn.execute(
        """
        INSERT INTO analogies(anchor_concept_id, target_concept, target_norm, diff_bridge, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(anchor_concept_id, target_norm) DO UPDATE SET
            target_concept = excluded.target_concept,
            diff_bridge = excluded.diff_bridge,
            updated_at = excluded.updated_at;
        """,
        (row["id"], target_concept.strip(), tnorm, diff_bridge.strip(), now),
    )
    conn.commit()
    return {
        "anchor": row["canonical_name"],
        "target": target_concept.strip(),
        "diff_bridge": diff_bridge.strip(),
    }


def _recency_weight(iso_ts: str) -> float:
    try:
        seen = dt.datetime.fromisoformat(iso_ts)
        if seen.tzinfo is None:
            seen = seen.replace(tzinfo=dt.timezone.utc)
        days = max(0.0, (dt.datetime.now(dt.timezone.utc) - seen).total_seconds() / 86400.0)
        return round(math.exp(-days / 180.0), 4)
    except Exception:
        return 0.7


def detect_workspace_context(cwd: str | None) -> dict[str, Any]:
    if not cwd:
        return {"scope": "global", "stack_hints": []}
    p = pathlib.Path(cwd).resolve()
    slug = p.name.lower()
    hints: list[str] = []
    markers = {
        "pyproject.toml": "python",
        "requirements.txt": "python",
        "package.json": "typescript/node",
        "Cargo.toml": "rust",
        "go.mod": "golang",
    }
    for fname, tag in markers.items():
        if (p / fname).exists():
            hints.append(tag)
    return {"scope": f"project:{slug}", "slug": slug, "stack_hints": hints}


def query_slice(
    conn: sqlite3.Connection,
    terms: list[str],
    cwd: str | None = None,
    domain: str | None = None,
    limit: int = 12,
) -> dict[str, Any]:
    """<10ms Model-as-Planner retrieval: exact alias + FTS5 + 1-hop analogy + 0-Baseline election."""
    ws = detect_workspace_context(cwd)
    now = utc_now_iso()

    reentry_gap_minutes: float | None = None
    prev_touch = conn.execute(
        "SELECT * FROM session_touches WHERE workspace_key = ?;", (ws["scope"],)
    ).fetchone()
    if prev_touch:
        try:
            prev_dt = dt.datetime.fromisoformat(prev_touch["last_query_at"])
            reentry_gap_minutes = round(
                (dt.datetime.now(dt.timezone.utc) - prev_dt).total_seconds() / 60.0, 1
            )
        except Exception:
            reentry_gap_minutes = None

    conn.execute(
        """
        INSERT INTO session_touches(workspace_key, last_query_at, last_terms)
        VALUES (?, ?, ?)
        ON CONFLICT(workspace_key) DO UPDATE SET
            last_query_at = excluded.last_query_at,
            last_terms = excluded.last_terms;
        """,
        (ws["scope"], now, ",".join(terms[:8])),
    )
    conn.commit()

    matched_by_id: dict[int, dict[str, Any]] = {}
    unseen_terms: list[str] = []

    for raw_t in terms:
        t = raw_t.strip()
        if not t:
            continue
        direct = find_by_alias(conn, t)
        if direct:
            rec = dict(direct)
            rec["matched_on"] = t
            rec["rank_score"] = round(rec["confidence"] * _recency_weight(rec["last_seen_at"]) * 1.25, 4)
            matched_by_id[rec["id"]] = rec
            continue

        fts_hits: list[sqlite3.Row] = []
        safe_tokens = re.findall(r"[\w]+", t)
        if safe_tokens:
            fts_q = " OR ".join(f'"{tok}"' for tok in safe_tokens[:4])
            try:
                fts_hits = conn.execute(
                    """
                    SELECT c.* FROM concepts_fts f
                    JOIN concepts c ON c.id = CAST(f.concept_id AS INTEGER)
                    WHERE concepts_fts MATCH ?
                    LIMIT 3;
                    """,
                    (fts_q,),
                ).fetchall()
            except sqlite3.OperationalError:
                fts_hits = conn.execute(
                    "SELECT * FROM concepts WHERE canonical_name LIKE ? LIMIT 3;",
                    (f"%{safe_tokens[0]}%",),
                ).fetchall()

        if fts_hits:
            for h in fts_hits:
                if h["id"] not in matched_by_id:
                    rec = dict(h)
                    rec["matched_on"] = t
                    rec["rank_score"] = round(rec["confidence"] * _recency_weight(rec["last_seen_at"]), 4)
                    matched_by_id[rec["id"]] = rec
        else:
            unseen_terms.append(t)

    if domain:
        dom_anchors = conn.execute(
            """
            SELECT * FROM concepts
            WHERE domain = ? AND status = 'anchor'
            ORDER BY confidence DESC, evidence_count DESC LIMIT 3;
            """,
            (domain.strip().lower(),),
        ).fetchall()
        for h in dom_anchors:
            if h["id"] not in matched_by_id:
                rec = dict(h)
                rec["matched_on"] = f"domain:{domain}"
                rec["rank_score"] = round(rec["confidence"] * _recency_weight(rec["last_seen_at"]) * 0.9, 4)
                matched_by_id[rec["id"]] = rec

    bridges: list[dict[str, Any]] = []
    seen_bridge_ids: set[int] = set()
    for raw_t in terms:
        tnorm = normalize_alias(raw_t)
        if not tnorm:
            continue
        rows = conn.execute(
            """
            SELECT an.*, c.canonical_name AS anchor_name, c.domain AS anchor_domain
            FROM analogies an
            JOIN concepts c ON c.id = an.anchor_concept_id
            WHERE an.target_norm = ? OR an.anchor_concept_id IN ({})
            LIMIT 6;
            """.format(",".join(str(i) for i in matched_by_id.keys()) or "-1"),
            (tnorm,),
        ).fetchall()
        for r in rows:
            if r["id"] not in seen_bridge_ids:
                seen_bridge_ids.add(r["id"])
                bridges.append(
                    {
                        "target": r["target_concept"],
                        "anchor": r["anchor_name"],
                        "anchor_domain": r["anchor_domain"],
                        "diff_bridge": r["diff_bridge"],
                    }
                )

    ranked_concepts = sorted(matched_by_id.values(), key=lambda x: x["rank_score"], reverse=True)[:limit]
    anchors = [c for c in ranked_concepts if c["status"] == "anchor"]
    elected_baseline = anchors[0]["canonical_name"] if anchors else None

    gloss_rows = conn.execute(
        """
        SELECT scope, canonical_term, avoid_terms, one_line_def
        FROM glossary
        WHERE scope IN ('global', ?)
        ORDER BY CASE WHEN scope = ? THEN 0 ELSE 1 END, id ASC;
        """,
        (ws["scope"], ws["scope"]),
    ).fetchall()
    resolved_glossary: dict[str, dict[str, str]] = {}
    for g in gloss_rows:
        if g["canonical_term"] not in resolved_glossary:
            resolved_glossary[g["canonical_term"]] = dict(g)

    rubric_rows = conn.execute("SELECT * FROM rubrics;").fetchall()

    return {
        "workspace": ws,
        "reentry_hint": (
            f"Elapsed {reentry_gap_minutes}m since last lookup in this workspace; emit single-line 📍 [Goal | Locked | Decision Needed] capsule"
            if (reentry_gap_minutes is not None and reentry_gap_minutes >= 15.0)
            else None
        ),
        "elected_pugh_baseline": elected_baseline,
        "matched_concepts": [
            {
                "id": c["id"],
                "name": c["canonical_name"],
                "domain": c["domain"],
                "status": c["status"],
                "score": c["rank_score"],
                "matched_on": c["matched_on"],
                "note": c["summary_note"],
            }
            for c in ranked_concepts
        ],
        "unseen_terms": unseen_terms,
        "analogy_bridges": bridges,
        "glossary": list(resolved_glossary.values())[:12],
        "rubrics": [
            {
                "scenario": r["scenario_type"],
                "axes": json.loads(r["orthogonal_axes_json"]),
                "rule": r["weight_rules"],
            }
            for r in rubric_rows
        ],
    }


def list_domain_concepts(conn: sqlite3.Connection, domain: str | None = None) -> list[dict[str, Any]]:
    if domain:
        rows = conn.execute(
            "SELECT * FROM concepts WHERE domain = ? ORDER BY status ASC, canonical_name ASC;",
            (domain.strip().lower(),),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM concepts ORDER BY domain ASC, status ASC, canonical_name ASC;"
        ).fetchall()
    out = []
    for r in rows:
        als = conn.execute(
            "SELECT alias_display FROM concept_aliases WHERE concept_id = ?;", (r["id"],)
        ).fetchall()
        out.append(
            {
                "id": r["id"],
                "canonical_name": r["canonical_name"],
                "domain": r["domain"],
                "status": r["status"],
                "evidence_count": r["evidence_count"],
                "aliases": [a["alias_display"] for a in als],
                "note": r["summary_note"],
            }
        )
    return out


def find_lint_duplicates(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Layer-3 periodic lint: flags token-overlapping concepts within the same domain."""
    rows = conn.execute("SELECT id, canonical_name, domain, status FROM concepts;").fetchall()
    suspects: list[dict[str, Any]] = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = rows[i], rows[j]
            if a["domain"] != b["domain"]:
                continue
            na, nb = normalize_alias(a["canonical_name"]), normalize_alias(b["canonical_name"])
            if na and nb and (na in nb or nb in na):
                suspects.append(
                    {
                        "domain": a["domain"],
                        "pair": [
                            {"id": a["id"], "name": a["canonical_name"], "status": a["status"]},
                            {"id": b["id"], "name": b["canonical_name"], "status": b["status"]},
                        ],
                        "suggestion": f'MERGE_ALIAS --target-id {a["id"]} --name "{b["canonical_name"]}"',
                    }
                )
    return suspects
