"""Offline cursor-tracked harvester for local agent transcripts & Obsidian vaults.

Zero external API calls. Never modifies source transcripts or vault files.
Deposits candidate signals into `inbox_signals` for host-model deduplicated consolidation.
"""

from __future__ import annotations

import collections
import json
import os
import pathlib
import re
import sqlite3
from typing import Any

from .db import utc_now_iso

QUESTION_PATTERNS = re.compile(
    r"(\bwhat\s+is\b|\bhow\s+does\b|\bwhy\s+does\b|\bexplain\b|\bdifference\s+between\b|\bconfused\s+about\b)",
    re.IGNORECASE,
)
TERM_CORRECTION_PATTERNS = re.compile(
    r"(\balways\s+call\b|\brefer\s+to\s+.*\s+as\b|\bdo\s+not\s+use\s+the\s+term\b|\bstandardize\s+on\b)",
    re.IGNORECASE,
)
TECH_TOKEN_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_])[A-Z][A-Za-z0-9_+.\-]{2,28}(?![A-Za-z0-9_])|`([^`\n]{2,32})`"
)
WIKILINK_PATTERN = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
METADATA_BLOCK_PATTERN = re.compile(
    r"<(ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|SYSTEM_MESSAGE|ide_opened_file|ide_selection|system-reminder)>.*?</\1>",
    re.DOTALL | re.IGNORECASE,
)
USER_REQ_EXTRACT = re.compile(r"<USER_REQUEST>(.*?)</USER_REQUEST>", re.DOTALL)
PATH_SEGMENT_PATTERN = re.compile(r"(?:[A-Za-z]:)?/(?:[\w.\-]+/)+[\w.\-]*")


def _strip_host_metadata(raw: str) -> str:
    reqs = USER_REQ_EXTRACT.findall(raw)
    base = "\n".join(reqs) if reqs else METADATA_BLOCK_PATTERN.sub(" ", raw)
    base = PATH_SEGMENT_PATTERN.sub(" ", base)
    return re.sub(r"<[^>]+>", " ", base).strip()


STOPWORDS = {
    "The", "This", "That", "When", "Where", "What", "How", "Why", "For", "And",
    "With", "From", "Into", "True", "False", "None", "User", "Step", "File",
    "Path", "Read", "Write", "Bash", "JSON", "Markdown", "UTF-8", "HTTP", "Quote",
    "You", "Your", "Actions", "Usage", "Learn",
}


def _get_cursor(conn: sqlite3.Connection, path_str: str) -> tuple[int, float]:
    row = conn.execute(
        "SELECT byte_offset, mtime FROM harvest_cursors WHERE source_path = ?;",
        (path_str,),
    ).fetchone()
    return (int(row["byte_offset"]), float(row["mtime"])) if row else (0, 0.0)


def _save_cursor(conn: sqlite3.Connection, path_str: str, offset: int, mtime: float) -> None:
    conn.execute(
        """
        INSERT INTO harvest_cursors(source_path, byte_offset, mtime, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(source_path) DO UPDATE SET
            byte_offset = excluded.byte_offset,
            mtime = excluded.mtime,
            updated_at = excluded.updated_at;
        """,
        (path_str, offset, mtime, utc_now_iso()),
    )


def _discover_transcript_files(source: str, max_files: int = 25) -> list[tuple[str, pathlib.Path]]:
    home = pathlib.Path.home()
    candidates: list[tuple[str, pathlib.Path]] = []

    roots: list[tuple[str, pathlib.Path, str]] = []
    if source in ("auto", "antigravity"):
        roots.append(("antigravity", home / ".gemini" / "antigravity" / "brain", "**/transcript.jsonl"))
    if source in ("auto", "claude"):
        roots.append(("claude", home / ".claude" / "projects", "**/*.jsonl"))
    if source in ("auto", "codex"):
        roots.append(("codex", home / ".codex" / "sessions", "**/*.jsonl"))

    for agent_name, base_dir, pattern in roots:
        if not base_dir.exists():
            continue
        found = sorted(
            base_dir.glob(pattern),
            key=lambda p: p.stat().st_mtime if p.exists() else 0.0,
            reverse=True,
        )
        for f in found[:max_files]:
            candidates.append((agent_name, f))
    return candidates


def _extract_user_texts_from_jsonl_line(line: str) -> list[str]:
    texts: list[str] = []
    try:
        obj = json.loads(line)
    except Exception:
        return texts
    if not isinstance(obj, dict):
        return texts

    role = str(obj.get("role") or obj.get("type") or obj.get("sender") or "").lower()
    if "user" not in role and "human" not in role:
        msg = obj.get("message")
        if isinstance(msg, dict) and str(msg.get("role", "")).lower() in ("user", "human"):
            content = msg.get("content", "")
        else:
            return texts
    else:
        content = obj.get("content") or obj.get("text") or obj.get("query") or ""

    if isinstance(content, str):
        texts.append(content)
    elif isinstance(content, list):
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                texts.append(part["text"])
    return texts


def harvest_transcripts(
    conn: sqlite3.Connection,
    source: str = "auto",
    max_files: int = 25,
    dry_run: bool = False,
) -> dict[str, Any]:
    files = _discover_transcript_files(source=source, max_files=max_files)
    scanned_files = 0
    skipped_unchanged = 0
    term_usage: collections.Counter[str] = collections.Counter()
    frontier_questions: dict[str, str] = {}
    term_corrections: list[str] = []

    for _agent_name, path in files:
        try:
            st = path.stat()
        except OSError:
            continue
        path_str = str(path)
        prev_offset, prev_mtime = _get_cursor(conn, path_str)
        if st.st_size <= prev_offset and st.st_mtime <= prev_mtime:
            skipped_unchanged += 1
            continue

        start_offset = prev_offset if st.st_size >= prev_offset else 0
        scanned_files += 1
        try:
            with path.open("rb") as fh:
                fh.seek(start_offset)
                chunk = fh.read(512 * 1024)
                new_offset = fh.tell()
        except OSError:
            continue

        for raw_line in chunk.decode("utf-8", errors="ignore").splitlines():
            for utext in _extract_user_texts_from_jsonl_line(raw_line):
                clean = _strip_host_metadata(utext)
                if not clean:
                    continue
                is_q = bool(QUESTION_PATTERNS.search(clean))
                if TERM_CORRECTION_PATTERNS.search(clean):
                    term_corrections.append(clean[:140])

                for m in TECH_TOKEN_PATTERN.finditer(clean):
                    tok = (m.group(1) or m.group(0)).strip("` ")
                    if len(tok) < 2 or tok in STOPWORDS or tok.isdigit():
                        continue
                    term_usage[tok] += 1
                    if is_q and tok not in frontier_questions:
                        frontier_questions[tok] = clean[:120]

        if not dry_run:
            _save_cursor(conn, path_str, new_offset, st.st_mtime)

    queued = 0
    now = utc_now_iso()
    if not dry_run:
        for tok, count in term_usage.most_common(25):
            if count < 2 and tok not in frontier_questions:
                continue
            kind = "candidate_frontier" if tok in frontier_questions else "candidate_anchor_or_familiar"
            snippet = frontier_questions.get(tok, f"Used actively {count} times across prompts")
            existing = conn.execute(
                "SELECT id FROM inbox_signals WHERE term_raw = ? AND processed = 0;",
                (tok,),
            ).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO inbox_signals(
                        source_agent, source_ref, signal_kind, domain_hint, term_raw, context_snippet, created_at
                    ) VALUES (?, 'transcripts', ?, 'general', ?, ?, ?);
                    """,
                    (source, kind, tok, snippet, now),
                )
                queued += 1

        for corr in term_corrections[:10]:
            conn.execute(
                """
                INSERT INTO inbox_signals(
                    source_agent, source_ref, signal_kind, domain_hint, term_raw, context_snippet, created_at
                ) VALUES (?, 'transcripts', 'term_preference', 'glossary', 'TERM_PREF', ?, ?);
                """,
                (source, corr, now),
            )
            queued += 1
        conn.commit()

    return {
        "discovered_files": len(files),
        "scanned_incremental_files": scanned_files,
        "skipped_unchanged_files": skipped_unchanged,
        "queued_inbox_signals": queued,
        "preview_top_terms": term_usage.most_common(12),
        "preview_frontier_questions": list(frontier_questions.items())[:6],
        "dry_run": dry_run,
    }


def harvest_obsidian_vault(
    conn: sqlite3.Connection,
    vault_path: str,
    max_notes: int = 500,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Distills an AI-maintained Obsidian vault by [[wikilink]] in-degree graph centrality."""
    root = pathlib.Path(os.path.expanduser(vault_path)).resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Obsidian vault path not found: {root}")

    md_files = [
        p for p in root.rglob("*.md")
        if not any(part.startswith(".") for part in p.relative_to(root).parts)
    ][:max_notes]

    in_degree: collections.Counter[str] = collections.Counter()
    note_domains: dict[str, str] = {}

    for p in md_files:
        rel_parts = p.relative_to(root).parts
        domain_guess = rel_parts[0].lower() if len(rel_parts) > 1 else "general"
        stem = p.stem.strip()
        note_domains[stem] = domain_guess
        try:
            content = p.read_text(encoding="utf-8", errors="ignore")[:64 * 1024]
        except OSError:
            continue
        for target in WIKILINK_PATTERN.findall(content):
            clean_target = target.strip().split("/")[-1]
            if clean_target and clean_target != stem:
                in_degree[clean_target] += 1

    hubs = [(title, deg) for title, deg in in_degree.most_common(30) if deg >= 2]
    queued = 0
    now = utc_now_iso()
    if not dry_run:
        for title, deg in hubs:
            dom = note_domains.get(title, "general")
            existing = conn.execute(
                "SELECT id FROM inbox_signals WHERE term_raw = ? AND processed = 0;",
                (title,),
            ).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO inbox_signals(
                        source_agent, source_ref, signal_kind, domain_hint, term_raw, context_snippet, created_at
                    ) VALUES ('obsidian', ?, 'vault_hub_candidate', ?, ?, ?, ?);
                    """,
                    (
                        str(root),
                        dom,
                        title,
                        f"Obsidian wikilink in-degree={deg} (cross-check against transcripts to confirm mastery)",
                        now,
                    ),
                )
                queued += 1
        conn.commit()

    return {
        "vault": str(root),
        "scanned_markdown_notes": len(md_files),
        "high_centrality_hubs": hubs[:15],
        "queued_inbox_signals": queued,
        "skipped_isolated_clippings": max(0, len(md_files) - len(hubs)),
        "dry_run": dry_run,
    }
