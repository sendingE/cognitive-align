"""End-to-end unit & integration test suite for cognitive-align."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib.bootloader import MARKER_END, MARKER_START, build_bootloader_block, sync_bootloader_to_targets  # noqa: E402
from lib.db import connect_db, query_slice, upsert_analogy, upsert_concept, upsert_glossary  # noqa: E402
from lib.harvest import _strip_host_metadata, harvest_obsidian_vault  # noqa: E402
from lib.render import render_html_board, validate_board_payload  # noqa: E402


class CognitiveAlignTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(pathlib.Path(self.tmp.name) / "test_cog.db")
        self.conn = connect_db(self.db_path)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_deduplication_and_state_evolution(self) -> None:
        r1 = upsert_concept(
            self.conn,
            "ADD_NEW",
            name="Goroutine Leak",
            domain="golang",
            status="frontier",
            aliases=["leaked goroutines"],
            note="Blocked unbuffered channel preventing goroutine exit",
        )
        self.assertEqual(r1["applied"], "ADD_NEW")
        cid = r1["concept_id"]

        r2 = upsert_concept(
            self.conn,
            "ADD_NEW",
            name="goroutine-leak",
            domain="golang",
            status="familiar",
            aliases=["unclosed goroutine"],
        )
        self.assertEqual(r2["applied"], "AUTO_MERGED_COLLISION")
        self.assertEqual(r2["concept_id"], cid)

        r3 = upsert_concept(self.conn, "MERGE_ALIAS", target_id=cid, name="stuck goroutine")
        self.assertEqual(r3["concept_id"], cid)

        cnt = self.conn.execute("SELECT COUNT(*) FROM concepts;").fetchone()[0]
        self.assertEqual(cnt, 1)

        r4 = upsert_concept(
            self.conn, "UPDATE_STATE", target_id=cid, status="anchor", reason="Diagnosed 3 times independently"
        )
        self.assertEqual(r4["old_status"], "frontier")
        self.assertEqual(r4["new_status"], "anchor")

    def test_fast_query_analogy_and_scoped_glossary(self) -> None:
        a1 = upsert_concept(
            self.conn,
            "ADD_NEW",
            name="SQLite WAL",
            domain="storage",
            status="anchor",
            aliases=["WAL mode", "Write-Ahead Logging"],
            note="Single-writer multi-reader embedded baseline",
        )
        upsert_concept(
            self.conn,
            "ADD_NEW",
            name="Rust Pin",
            domain="rust",
            status="frontier",
            note="Self-referential struct memory pinning",
        )
        upsert_analogy(
            self.conn,
            a1["concept_id"],
            "LMDB MVCC",
            "Replaces SQLite WAL append log with copy-on-write B+Tree pages + zero-copy mmap reads",
        )
        upsert_glossary(self.conn, "Session", "Thread,Run", "End-to-end agent context window", scope="global")
        upsert_glossary(self.conn, "Session", "Channel", "Persistent WebSocket connection", scope="project:my_app")

        proj_dir = pathlib.Path(self.tmp.name) / "my_app"
        proj_dir.mkdir()
        (proj_dir / "pyproject.toml").write_text("[project]\nname='my_app'\n", encoding="utf-8")

        t0 = time.perf_counter()
        res = query_slice(
            self.conn,
            terms=["WAL mode", "LMDB MVCC", "Rust Pin", "UnseenFramework"],
            cwd=str(proj_dir),
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertLess(elapsed_ms, 50.0)
        self.assertEqual(res["elected_pugh_baseline"], "SQLite WAL")
        self.assertIn("UnseenFramework", res["unseen_terms"])
        self.assertEqual(len(res["analogy_bridges"]), 1)
        self.assertEqual(res["glossary"][0]["scope"], "project:my_app")

    def test_obsidian_in_degree_filtering_and_bootloader(self) -> None:
        vault = pathlib.Path(self.tmp.name) / "vault"
        (vault / "storage").mkdir(parents=True)
        (vault / "storage" / "SQLite WAL.md").write_text("# SQLite WAL", encoding="utf-8")
        (vault / "note1.md").write_text("See [[SQLite WAL]] and [[Raft]].", encoding="utf-8")
        (vault / "note2.md").write_text("Compared with [[SQLite WAL]].", encoding="utf-8")
        (vault / "random_clipping.md").write_text("Untouched web clip.", encoding="utf-8")

        obs = harvest_obsidian_vault(self.conn, str(vault), dry_run=False)
        hub_names = [h[0] for h in obs["high_centrality_hubs"]]
        self.assertIn("SQLite WAL", hub_names)
        self.assertNotIn("random_clipping", hub_names)

        rule_file = pathlib.Path(self.tmp.name) / "AGENTS.md"
        rule_file.write_text("# Existing User Rule\nKeep code clean.\n", encoding="utf-8")
        block = build_bootloader_block(self.conn, ROOT)
        sync_bootloader_to_targets(block, targets=[("codex", rule_file)], apply=True)
        installed_txt = rule_file.read_text(encoding="utf-8")
        self.assertIn(MARKER_START, installed_txt)
        self.assertIn("# Existing User Rule", installed_txt)

        sync_bootloader_to_targets(block, targets=[("codex", rule_file)], apply=True, uninstall=True)
        removed_txt = rule_file.read_text(encoding="utf-8")
        self.assertNotIn(MARKER_START, removed_txt)
        self.assertNotIn(MARKER_END, removed_txt)
        self.assertIn("# Existing User Rule", removed_txt)

        wrapped = (
            "<USER_REQUEST>What is Model-as-Planner?</USER_REQUEST>"
            "<ADDITIONAL_METADATA>Active Document: /Volumes/Samsung/index.html (LANGUAGE_UNSPECIFIED)</ADDITIONAL_METADATA>"
        )
        cleaned = _strip_host_metadata(wrapped)
        self.assertIn("Model-as-Planner", cleaned)
        self.assertNotIn("LANGUAGE_UNSPECIFIED", cleaned)
        self.assertNotIn("Samsung", cleaned)

    def test_board_validation_and_cli_render(self) -> None:
        bad_payload = {
            "title": "Bad",
            "verdict": "No baseline",
            "scqa": {"situation": "s", "complication": "c", "question": "q", "answer": "a"},
            "candidates": [
                {"id": "a", "name": "A", "is_baseline": False},
                {"id": "b", "name": "B", "is_baseline": False},
            ],
            "dimensions": [],
            "kill_criteria": [],
            "mental_check": "check",
        }
        errs = validate_board_payload(bad_payload)
        self.assertTrue(any("Pugh Matrix violation" in e for e in errs))

        example_json = (ROOT / "examples" / "storage-engine-board.json").read_text(encoding="utf-8")
        data = json.loads(example_json)
        html_out = render_html_board(data)
        self.assertIn("Minto BLUF + Pugh 0-Baseline + IBCS Standard Board", html_out)

        out_html_path = pathlib.Path(self.tmp.name) / "out.html"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "cog.py"), "--db", self.db_path, "render", "--out", str(out_html_path)],
            input=example_json,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertTrue(out_html_path.exists())
        self.assertIn("SQLite WAL + FTS5 (0-Baseline)", proc.stdout)


if __name__ == "__main__":
    unittest.main()
