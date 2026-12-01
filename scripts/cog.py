#!/usr/bin/env python3
"""cognitive-align unified CLI engine (100% Python stdlib, cross-agent compatible).

Subcommands:
  init               Initialize cognitive.db schema & default orthogonal rubrics
  query              <10ms Model-as-Planner retrieval (aliases + FTS5 + 1-hop bridge + 0-Baseline)
  upsert             4-action anti-duplication concept mutation (NOOP | MERGE_ALIAS | UPDATE_STATE | ADD_NEW)
  glossary           Add/update scoped canonical terminology mapping
  analogy            Bind a Diff-Analogy bridge from an anchor concept to a target concept
  list-domain        Inspect existing concepts in a domain before consolidating new ones
  lint               Scan for intra-domain near-duplicate concept names
  harvest            Incremental cursor-tracked harvest from local transcripts & Obsidian vaults
  inbox              View pending unprocessed signals from harvest
  ack-inbox          Mark inbox signal IDs as processed after consolidation
  bootloader         Print compiled ~300-token universal Bootloader block
  setup              Preview (--dry-run) or install (--apply) / remove (--uninstall) Bootloader in global rules
  render             Validate JSON stdin & render Minto+Pugh+IBCS zero-CDN HTML board + CLI fallback
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(SKILL_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(SKILL_DIR / "scripts"))

from lib.bootloader import build_bootloader_block, sync_bootloader_to_targets  # noqa: E402
from lib.db import (  # noqa: E402
    connect_db,
    find_lint_duplicates,
    list_domain_concepts,
    query_slice,
    resolve_db_path,
    upsert_analogy,
    upsert_concept,
    upsert_glossary,
)
from lib.harvest import harvest_obsidian_vault, harvest_transcripts  # noqa: E402
from lib.render import render_html_board, render_markdown_fallback, try_open_browser  # noqa: E402


def _emit(payload: object) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cog.py", description="Cognitive Alignment Engine")
    parser.add_argument("--db", default=None, help="Override path to cognitive.db")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="Initialize SQLite cognitive ledger")

    p_q = sub.add_parser("query", help="Model-as-Planner slice lookup")
    p_q.add_argument("--terms", required=True, help="Comma-separated problem & candidate answer terms")
    p_q.add_argument("--cwd", default=None, help="Active workspace path for scoped glossary & stack hints")
    p_q.add_argument("--domain", default=None, help="Optional primary domain hint")
    p_q.add_argument("--limit", type=int, default=12)

    p_u = sub.add_parser("upsert", help="4-action deduplicated concept upsert")
    p_u.add_argument("--action", required=True, choices=["NOOP", "MERGE_ALIAS", "UPDATE_STATE", "ADD_NEW"])
    p_u.add_argument("--target-id", type=int, default=None)
    p_u.add_argument("--name", default=None)
    p_u.add_argument("--domain", default="general")
    p_u.add_argument("--status", default="familiar", choices=["anchor", "familiar", "frontier"])
    p_u.add_argument("--confidence", type=float, default=0.85)
    p_u.add_argument("--aliases", default="", help="Comma-separated aliases")
    p_u.add_argument("--note", default="")
    p_u.add_argument("--reason", default="dialogue_signal")

    p_g = sub.add_parser("glossary", help="Upsert canonical term binding")
    p_g.add_argument("--term", required=True)
    p_g.add_argument("--avoid", required=True, help="Comma-separated synonyms to avoid")
    p_g.add_argument("--def", dest="definition", default="")
    p_g.add_argument("--scope", default="global")

    p_a = sub.add_parser("analogy", help="Bind a Diff-Analogy bridge")
    p_a.add_argument("--anchor", required=True, help="Existing anchor name or ID")
    p_a.add_argument("--target", required=True, help="Target unfamiliar concept")
    p_a.add_argument("--diff", required=True, help="One-line delta explanation")

    p_ld = sub.add_parser("list-domain", help="List concepts in a domain")
    p_ld.add_argument("--domain", default=None)

    sub.add_parser("lint", help="Detect near-duplicate concepts within domains")

    p_h = sub.add_parser("harvest", help="Incremental offline transcript & Obsidian harvester")
    p_h.add_argument("--source", default="auto", choices=["auto", "antigravity", "claude", "codex", "none"])
    p_h.add_argument("--obsidian", default=None, help="Optional path to Obsidian vault")
    p_h.add_argument("--max-files", type=int, default=25)
    p_h.add_argument("--dry-run", action="store_true")

    p_in = sub.add_parser("inbox", help="List pending harvested signals")
    p_in.add_argument("--limit", type=int, default=30)

    p_ack = sub.add_parser("ack-inbox", help="Mark inbox signal IDs processed")
    p_ack.add_argument("--ids", required=True, help="Comma-separated signal IDs or 'all'")

    sub.add_parser("bootloader", help="Print ~300-token universal Bootloader block")

    p_s = sub.add_parser("setup", help="Preview or apply universal Bootloader across agent global rule files")
    p_s.add_argument("--apply", action="store_true", help="Write changes to target files (default is dry-run)")
    p_s.add_argument("--dry-run", action="store_true", help="Preview without modifying files (default)")
    p_s.add_argument("--uninstall", action="store_true", help="Remove Bootloader block cleanly")
    p_s.add_argument("--target-file", default=None, help="Optional single target rule file for isolated testing")

    p_r = sub.add_parser("render", help="Render Minto+Pugh+IBCS HTML board from stdin JSON")
    p_r.add_argument("--out", required=True, help="Output HTML file path")
    p_r.add_argument("--open", action="store_true", help="Open rendered HTML in desktop browser if supported")

    args = parser.parse_args(argv)
    conn = connect_db(args.db)

    if args.cmd == "init":
        _emit({"status": "ok", "db_path": str(resolve_db_path(args.db))})
        return 0

    if args.cmd == "query":
        terms = [t.strip() for t in args.terms.split(",") if t.strip()]
        _emit(query_slice(conn, terms=terms, cwd=args.cwd, domain=args.domain, limit=args.limit))
        return 0

    if args.cmd == "upsert":
        aliases = [a.strip() for a in args.aliases.split(",") if a.strip()]
        res = upsert_concept(
            conn,
            args.action,
            target_id=args.target_id,
            name=args.name,
            domain=args.domain,
            status=args.status,
            confidence=args.confidence,
            aliases=aliases,
            note=args.note,
            reason=args.reason,
        )
        _emit(res)
        return 0

    if args.cmd == "glossary":
        _emit(upsert_glossary(conn, args.term, args.avoid, args.definition, args.scope))
        return 0

    if args.cmd == "analogy":
        _emit(upsert_analogy(conn, args.anchor, args.target, args.diff))
        return 0

    if args.cmd == "list-domain":
        _emit(list_domain_concepts(conn, args.domain))
        return 0

    if args.cmd == "lint":
        _emit({"suspect_duplicates": find_lint_duplicates(conn)})
        return 0

    if args.cmd == "harvest":
        out: dict[str, object] = {}
        if args.source != "none":
            out["transcripts"] = harvest_transcripts(
                conn, source=args.source, max_files=args.max_files, dry_run=args.dry_run
            )
        if args.obsidian:
            out["obsidian"] = harvest_obsidian_vault(conn, args.obsidian, dry_run=args.dry_run)
        _emit(out)
        return 0

    if args.cmd == "inbox":
        rows = conn.execute(
            "SELECT * FROM inbox_signals WHERE processed = 0 ORDER BY id ASC LIMIT ?;",
            (args.limit,),
        ).fetchall()
        _emit([dict(r) for r in rows])
        return 0

    if args.cmd == "ack-inbox":
        if args.ids.strip().lower() == "all":
            cur = conn.execute("UPDATE inbox_signals SET processed = 1 WHERE processed = 0;")
        else:
            ids = [int(x.strip()) for x in args.ids.split(",") if x.strip().isdigit()]
            qmarks = ",".join("?" for _ in ids) or "-1"
            cur = conn.execute(f"UPDATE inbox_signals SET processed = 1 WHERE id IN ({qmarks});", ids)
        conn.commit()
        _emit({"acknowledged": cur.rowcount})
        return 0

    if args.cmd == "bootloader":
        print(build_bootloader_block(conn, SKILL_DIR))
        return 0

    if args.cmd == "setup":
        block = build_bootloader_block(conn, SKILL_DIR)
        targets = [("custom", pathlib.Path(args.target_file).resolve())] if args.target_file else None
        _emit(
            sync_bootloader_to_targets(
                block, targets=targets, apply=bool(args.apply), uninstall=bool(args.uninstall)
            )
        )
        return 0

    if args.cmd == "render":
        raw_json = sys.stdin.read()
        data = json.loads(raw_json)
        html_doc = render_html_board(data)
        out_path = pathlib.Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_doc, encoding="utf-8")
        opened = try_open_browser(out_path) if args.open else False
        print(render_markdown_fallback(data, out_path))
        if opened:
            print("\n*(Opened interactive HTML board in default browser)*")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
