"""Тесты grace7: каждый посаженный дефект обязан покрасить проверку, чистый пример — остаться зелёным."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import grace7  # noqa: E402

MINI = HERE / "examples" / "mini"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "mini"
        shutil.copytree(MINI, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cli(self, *args):
        return grace7.main(["--root", str(self.root), *args])

    def edit(self, rel, old, new):
        p = self.root / rel
        text = p.read_text(encoding="utf-8")
        self.assertIn(old, text)
        p.write_text(text.replace(old, new), encoding="utf-8")


class Lint(Base):
    def test_clean_example_is_green(self):
        self.assertEqual(self.run_cli("lint"), 0)

    def test_unresolved_depends_blocks(self):
        self.edit("src/upload/upload.py", "M-CONFIG M-STORAGE", "M-CONFIG M-STORAGE M-GHOST")
        _, f = grace7.lint(self.root, 800, False)
        self.assertIn("unresolved_depends", {x.code for x in f})
        self.assertEqual(self.run_cli("lint"), 1)

    def test_duplicate_id_blocks(self):
        self.edit("src/upload/storage.py", 'id="M-STORAGE"', 'id="M-UPLOAD"')
        _, f = grace7.lint(self.root, 800, False)
        self.assertIn("duplicate_id", {x.code for x in f})

    def test_broken_xml_blocks(self):
        self.edit("src/config.py", "</purpose>", "</purpos>")
        _, f = grace7.lint(self.root, 800, False)
        self.assertIn("header_invalid", {x.code for x in f})

    def test_missing_header_warns_or_blocks(self):
        (self.root / "src" / "helpers.py").write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(self.run_cli("lint"), 0)
        self.assertEqual(self.run_cli("lint", "--require-header"), 1)

    def test_large_module_warns(self):
        _, f = grace7.lint(self.root, 5, False)
        self.assertIn("module_too_large", {x.code for x in f})
        self.assertFalse(any(x.severity == "BLOCK" for x in f))

    def test_cycle_is_reported(self):
        self.edit("src/config.py", "<depends>M-LOG</depends>", "<depends>M-LOG M-UPLOAD</depends>")
        _, f = grace7.lint(self.root, 800, False)
        self.assertIn("dependency_cycle", {x.code for x in f})

    def test_bad_root_is_bad_input(self):
        self.assertEqual(grace7.main(["--root", str(self.tmp / "nope"), "lint"]), 2)


class StrictProfile(Base):
    def codes(self, strict=True):
        _, f = grace7.lint(self.root, 800, False, strict)
        return {(x.code, x.severity) for x in f}

    def test_example_is_green_under_strict(self):
        self.assertEqual(self.run_cli("lint", "--profile", "strict"), 0)

    def test_declared_export_without_definition_blocks(self):
        self.edit("src/upload/storage.py", "def put(", "def put_object(")
        self.assertIn(("export_missing", "BLOCK"), self.codes())
        self.assertIn(("export_missing", "WARN"), self.codes(strict=False))

    def test_declared_code_not_emitted_blocks(self):
        self.edit("src/upload/upload.py", '"UPL.TMP_CLEANED", cid', '"UPL.CLEANUP", cid')
        c = self.codes()
        self.assertIn(("code_not_emitted", "BLOCK"), c)
        self.assertIn(("emitted_undeclared", "BLOCK"), c)

    def test_req_marker_without_header_blocks(self):
        self.edit("src/upload/storage.py", "backend[key] = data", "backend[key] = data  # REQ-0009")
        self.assertIn(("req_marker_mismatch", "BLOCK"), self.codes())

    def test_strict_requires_headers(self):
        (self.root / "src" / "helpers.py").write_text("x = 1\n", encoding="utf-8")
        self.assertIn(("missing_header", "BLOCK"), self.codes())

    def test_empty_files_need_no_header(self):
        self.assertTrue((self.root / "src" / "__init__.py").exists())
        self.assertNotIn("missing_header", {c for c, _ in self.codes()})


class Trace(Base):
    LOG = "logs/run.jsonl"
    REG = "docs/requirements-registry.jsonl"

    def trace_codes(self):
        _, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG])
        return {x.code for x in f if x.severity == "BLOCK"}

    def test_example_trace_is_closed(self):
        rows, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG])
        self.assertEqual({r["req"]: r["state"] for r in rows}, {"REQ-0001": "ok", "REQ-0002": "ok"})
        self.assertFalse([x for x in f if x.severity == "BLOCK"])
        self.assertIn("event_never_seen", {x.code for x in f}, "UPL.FAIL не проходился — это должно быть видно")

    def test_lost_small_requirement_is_caught(self):
        p = self.root / self.LOG
        lines = [l for l in p.read_text(encoding="utf-8").splitlines() if "UPL.TMP_CLEANED" not in l]
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertIn("req_no_evidence", self.trace_codes())

    def test_requirement_without_module_is_caught(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001</req>")
        self.edit("src/upload/upload.py", "# REQ-0002", "")
        self.assertIn("req_no_module", self.trace_codes())

    def test_header_pointing_to_rejected_requirement_blocks(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001 REQ-0002 REQ-0003</req>")
        self.assertIn("header_req_dead", self.trace_codes())

    def test_header_pointing_to_unknown_requirement_blocks(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001 REQ-0002 REQ-0042</req>")
        self.assertIn("header_req_unknown", self.trace_codes())

    def test_failed_last_evidence_blocks(self):
        with open(self.root / self.LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "2099-01-01T00:00:00Z", "level": "ERROR", "module": "M-UPLOAD", "event": "UPL.FAIL",
                                "cid": "c-2", "req": ["REQ-0001"], "evidence": True, "human": "не загружено"}) + "\n")
        self.assertIn("req_evidence_error", self.trace_codes())

    def test_missing_registry_is_bad_input(self):
        self.assertEqual(self.run_cli("trace", "--registry", "nope.jsonl"), 2)

    def test_markdown_matrix_is_written(self):
        out = self.tmp / "trace.md"
        self.assertEqual(self.run_cli("trace", "--log", str(self.root / self.LOG), "--md", str(out)), 0)
        self.assertIn("REQ-0002", out.read_text(encoding="utf-8"))


class AgentsMd(Base):
    def test_committed_projection_is_current(self):
        self.assertEqual(self.run_cli("agents-md", "--check"), 0)

    def test_contract_change_makes_projection_stale(self):
        self.edit("src/upload/upload.py", "с повторами при сетевых сбоях", "с повторами")
        self.assertEqual(self.run_cli("agents-md", "--check"), 1)
        self.assertEqual(self.run_cli("agents-md"), 0)
        self.assertEqual(self.run_cli("agents-md", "--check"), 0)
        self.assertIn("с повторами", (self.root / "src/upload/AGENTS.md").read_text(encoding="utf-8"))

    def test_inbound_edges_are_projected(self):
        text = (self.root / "src/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Используется в: M-UPLOAD", text)

    def test_handwritten_text_is_preserved(self):
        p = self.root / "src/AGENTS.md"
        p.write_text("Рукописная заметка.\n", encoding="utf-8")
        self.run_cli("agents-md")
        text = p.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Рукописная заметка."))
        self.assertIn(grace7.BEGIN, text)
        self.run_cli("agents-md")
        self.assertEqual(text, p.read_text(encoding="utf-8"), "повторная сборка не должна дописывать блок второй раз")


class LogCheck(Base):
    LOG = "logs/run.jsonl"

    def add(self, rec):
        with open(self.root / self.LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def codes(self):
        by_id = {m.id: m for m in grace7.scan(self.root)[0]}
        return {x.code for x in grace7.check_log(self.root / self.LOG, by_id)}

    base = {"ts": "2026-12-12T19:31:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE", "cid": "c-1", "seq": 99}

    def test_clean_log_is_green(self):
        self.assertEqual(self.run_cli("log-check", str(self.root / self.LOG)), 0)

    def test_evidence_without_human_blocks(self):
        self.add({**self.base, "evidence": True, "req": ["REQ-0001"]})
        self.assertIn("evidence_without_human", self.codes())

    def test_undeclared_event_blocks(self):
        self.add({**self.base, "event": "UPL.MAGIC"})
        self.assertIn("undeclared_event", self.codes())

    def test_unknown_module_blocks(self):
        self.add({**self.base, "module": "M-GHOST"})
        self.assertIn("unknown_module", self.codes())

    def test_flat_line_blocks(self):
        with open(self.root / self.LOG, "a", encoding="utf-8") as f:
            f.write("[Upload][upload_file][RETRY] attempt 2\n")
        self.assertIn("not_json", self.codes())

    def test_duplicate_seq_and_non_object_detail_block(self):
        self.add({**self.base, "seq": 1, "detail": "строка"})
        self.assertTrue({"duplicate_seq", "bad_detail"} <= self.codes())


if __name__ == "__main__":
    unittest.main()
