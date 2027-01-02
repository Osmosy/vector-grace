"""Практика: образцовое решение проходит, пустые и неверные ответы — нет."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PRACTICE = Path(__file__).resolve().parents[1] / "examples" / "practice"
sys.path.insert(0, str(PRACTICE))
import practice  # noqa: E402


class Practice(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.d = Path(self.td.name) / "p"
        self.assertEqual(self.run_cli("start", str(self.d))[0], 0)

    def run_cli(self, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = practice.main(list(a))
        return rc, out.getvalue()

    def check(self, step=None):
        return self.run_cli("check", str(self.d), *([step] if step else []))

    def solve(self):
        shutil.copy(PRACTICE / "solution/answers.json", self.d)
        shutil.copy(PRACTICE / "solution/test_upload.py", self.d / "tests")
        p = self.d / "docs/formalizations/REQ-0001.json"
        fz = json.loads(p.read_text(encoding="utf-8"))
        fz["claims"].append(json.loads((PRACTICE / "solution/claim-C4.json").read_text(encoding="utf-8")))
        p.write_text(json.dumps(fz, ensure_ascii=False), encoding="utf-8")

    def answer(self, step, **kw):
        p = self.d / "answers.json"
        a = json.loads(p.read_text(encoding="utf-8"))
        a[step].update(kw)
        p.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")

    def test_blank_fails_every_step_and_solution_passes(self):
        for step in practice.STEPS:
            self.assertEqual(self.check(step)[0], 1, step)
        self.solve()
        rc, out = self.check()
        self.assertEqual(rc, 0, out)

    def test_wrong_kind_is_explained(self):
        self.solve()
        self.answer("2", а="agent")
        rc, out = self.check("2")
        self.assertEqual(rc, 1)
        self.assertIn("размер в тексте не назван", out)
        self.assertNotIn("missing", out)  # ответ не подсказываем

    def test_fault_answer_depends_on_own_tests(self):
        self.solve()
        t = self.d / "tests/test_upload.py"
        t.write_text(t.read_text(encoding="utf-8").replace('self.assertEqual(store["a.bin"], b"data")', "pass"), encoding="utf-8")
        rc, out = self.check("4")
        self.assertEqual(rc, 1)
        self.assertIn("поломку не видит никто", out)

    def test_claim_without_test_or_with_broken_json(self):
        self.solve()
        p = self.d / "docs/formalizations/REQ-0001.json"
        fz = json.loads(p.read_text(encoding="utf-8"))
        fz["claims"][-1].pop("tests")
        p.write_text(json.dumps(fz, ensure_ascii=False), encoding="utf-8")
        self.assertIn("нет `tests`", self.check("3")[1])
        p.write_text("{", encoding="utf-8")
        self.assertEqual(self.check("3")[0], 1)

    def test_start_does_not_overwrite(self):
        self.assertEqual(self.run_cli("start", str(self.d))[0], 2)
        self.assertEqual(self.run_cli("check", str(self.d / "нет"))[0], 2)


if __name__ == "__main__":
    unittest.main()
