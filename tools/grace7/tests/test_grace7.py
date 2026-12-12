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
        self.edit("src/config.py", "#   <export>", "#   <depends>M-UPLOAD</depends>\n#   <export>")
        _, f = grace7.lint(self.root, 800, False)
        self.assertIn("dependency_cycle", {x.code for x in f})

    def test_bad_root_is_bad_input(self):
        self.assertEqual(grace7.main(["--root", str(self.tmp / "nope"), "lint"]), 2)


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
        self.assertIn("Используется в: M-STORAGE", text)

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
