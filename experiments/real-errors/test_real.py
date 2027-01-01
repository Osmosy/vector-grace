"""Самопроверка на поддельном проекте: настоящий git, настоящий pytest, ответы моделей подставные."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asks  # noqa: E402
import lab  # noqa: E402
import measure  # noqa: E402
import mutants  # noqa: E402
import prepare  # noqa: E402
import run  # noqa: E402

WATER = '''def width(points):
    """Ширина русла; без точек — None."""
    if not points:
        return None
    return max(points) - min(points){bug}


def hidden(tags):
    return tags.get("tunnel") == "yes"
'''
OLD = "from geosite.water import width\n\n\ndef test_runs():\n    assert width([1, 5]) is not None\n"
NEW = OLD.replace("import width", "import LIMIT, width") + "\n\ndef test_width():\n    assert width([1, 5]) == 4\n\n\ndef test_limit():\n    assert LIMIT == 3\n"
CLAIMS = {"REQ-0001": {"text": "ширина — разность крайних точек", "source": "README", "claims": [
    {"id": "C1", "text": "разность совпала", "expect": [{"match": {"event": "W.DONE"}, "min": 1}, {"none": {"event": "W.DONE", "detail.gap": {"ne": 0}}}]},
    {"id": "C2", "text": "условие, неверное всегда", "expect": [{"none": {"event": "W.DONE"}}]}]}}
PROVERS = '''from probe import emit
def prove(args, result):
    p = args["points"]
    emit("W.DONE", req="REQ-0001", detail={"gap": result - (sorted(p)[-1] - sorted(p)[0])})
PROVE = {"geosite.water:width": prove}
'''
MODEL_TESTS = "from geosite.water import width\n\n\ndef test_diff():\n    assert width([2, 9]) == 7\n\n\ndef test_wrong():\n    assert width([2, 9]) == 100\n"


def files(**kw):
    return "\n".join(f"<<<FILE {n}\n{b.strip()}\n>>>" for n, b in kw.items())


@unittest.skipUnless(importlib.util.find_spec("pytest"), "нужен pytest")
class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        cls.repo, cls.work = Path(cls.td.name) / "repo", Path(cls.td.name) / "work"
        cls.runs = Path(cls.td.name) / "runs"
        (cls.repo / "src/geosite").mkdir(parents=True)
        (cls.repo / "tests").mkdir()
        cls.work.mkdir()
        (cls.repo / "src/geosite/__init__.py").touch()
        (cls.repo / "README.md").write_text("Ширина русла — разность крайних точек.")
        cls.git("init", "-q")
        cls.base = cls.commit(WATER.format(bug=" + 1"), OLD)
        cls.fix = cls.commit(WATER.format(bug="") + "\n\nLIMIT = 3\n", NEW)
        cls.case = {"id": "case", "errata": ["E-900"], "base": cls.base, "fix": cls.fix, "modules": ["src/geosite/water.py"], "docs": ["README.md"],
                    "old_tests": ["tests/test_water.py"], "fix_tests": ["tests/test_water.py"]}

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    @classmethod
    def git(cls, *a):
        return subprocess.run(["git", "-C", str(cls.repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                              check=True, capture_output=True, text=True).stdout.strip()

    @classmethod
    def commit(cls, water, tests):
        (cls.repo / "src/geosite/water.py").write_text(water)
        (cls.repo / "tests/test_water.py").write_text(tests)
        cls.git("add", "-A")
        cls.git("commit", "-qm", "x")
        return cls.git("rev-parse", "HEAD")

    def go(self, arm, *answers, name="m"):
        said, queue = [], list(answers)

        def call(key, model, msgs, *_):
            said.append(msgs[-1]["content"])
            return {"choices": [{"message": {"content": queue.pop(0) if len(queue) > 1 else queue[0]}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
        a = Namespace(runs_dir=str(self.runs), repo=self.repo, work=self.work, wrap="", key="", temperature=0, max_tokens=1)
        run.one(a, call, self.case, name, 1, arm)
        d = self.runs / "case" / name / "r1" / arm
        return d, lab.load(d / "done.json"), said

    def test_prepare_separates_error_from_new_interface(self):
        c = prepare.check(self.repo, self.work, self.case)
        self.assertTrue(c["usable"], c["why"])
        self.assertEqual(c["trigger"], ["tests/test_water.py::test_width"])
        self.assertEqual(c["other_failures"], {"tests/test_water.py::test_limit": "NewInterface"})

    def test_evidence_catches_error_that_old_tests_missed(self):
        good = files(**{"claims.json": json.dumps(CLAIMS, ensure_ascii=False), "provers.py": PROVERS})
        d, done, said = self.go("evidence", good)
        self.assertTrue(done["usable"], done)
        self.assertIn("REQ-0001#C1", said[1])      # красное показано модели
        self.assertNotIn("E-900", "".join(said))   # об известной ошибке — ни слова
        x = measure.cell(self.repo, self.work, {**self.case, "trigger": ["tests/test_water.py::test_width"]}, d, "")
        self.assertEqual(list(x["caught"]), ["REQ-0001#C1"])
        self.assertEqual(x["false"], 1)            # C2 красное и до, и после
        self.assertIn("REQ-0001#C1", x["caught_on_trigger"])

    def test_declared_bug_is_not_a_note(self):
        claims = {"REQ-0001": {**CLAIMS["REQ-0001"], "claims": CLAIMS["REQ-0001"]["claims"][:1]}}
        _, done, said = self.go("evidence", files(**{"claims.json": json.dumps(claims), "provers.py": PROVERS, "bugs.json": '{"REQ-0001#C1": "лишняя единица"}'}), name="declared")
        self.assertEqual((done["notes"], len(said)), ([], 1))

    def test_model_tests_are_scored_the_same_way(self):
        d, done, _ = self.go("tests", files(**{"test_model.py": MODEL_TESTS}))
        self.assertTrue(done["usable"], done)
        x = measure.cell(self.repo, self.work, self.case, d, "")
        self.assertEqual([run.short(k) for k in x["caught"]], ["test_diff"])
        self.assertEqual(x["false"], 1)

    def test_broken_provers_are_reported_and_unusable(self):
        for body, word in (("def x(:", "не разбирается"), ("PROVE = 1/0", "PROBE.BROKEN"), (PROVERS.replace(":width", ":nope"), "PROBE.MISSING")):
            _, done, _ = self.go("evidence", files(**{"claims.json": json.dumps(CLAIMS), "provers.py": body}), name=f"bad{len(body)}")
            self.assertFalse(done["usable"], body)
            self.assertTrue(any(word in n for n in done["notes"]), done["notes"])

    def test_prover_crash_does_not_break_the_project(self):
        d = Path(self.td.name) / "crash"
        d.mkdir()
        (d / "provers.py").write_text("def p(a, r):\n    raise ValueError('x')\nPROVE = {'geosite.water:width': p}\n")
        r = lab.run_tests(lab.tree(self.repo, self.work, self.fix, self.base), self.case["old_tests"], [d])
        self.assertEqual(r["rc"], 0)
        self.assertEqual(r["logs"][0]["records"][0]["event"], "PROBE.ERROR")

    def test_mutant_seen_by_evidence_only(self):
        self.go("evidence", files(**{"claims.json": json.dumps(CLAIMS), "provers.py": PROVERS}), name="mut")
        sets = [self.runs / "case/mut/r1/evidence"]
        c = {**self.case, "base": self.fix, "old_tests": ["tests/test_old.py"]}
        work = Path(self.td.name) / "work-mutants"  # дерево правим, поэтому своё
        work.mkdir()
        root = lab.tree(self.repo, work, self.fix, self.fix)
        (root / "tests/test_water.py").unlink()
        (root / "tests/test_old.py").write_text(OLD)
        base = mutants.look(root, c, sets, "") | {"full": set()}
        self.assertEqual(base["red"], [{"REQ-0001#C2"}])
        m = {"id": "water-1", "module": "water", "line": 5, "kind": "арифметика", "before": "-", "after": "+", "source": WATER.format(bug=" + 2")}
        r = mutants.try_one(self.repo, work, m, c, base, sets, "")
        self.assertEqual((r["tests"], r["evidence"]), ("", {"mut": ["REQ-0001#C1"]}))


class Rules(unittest.TestCase):
    def cells(self, pairs, usable=True):
        out = []
        for i, (e, t) in enumerate(pairs):
            for arm, hit in (("evidence", e), ("tests", t)):
                out.append({"case": f"c{i}", "model": "m", "run": 1, "arm": arm, "usable": usable, "caught": {"x": ""} if hit else {}, "caught_on_trigger": {}})
        return out

    def test_rule(self):
        s = lambda p, **k: (lambda r: (r["q1"], r["q2"]))(measure.analyse(self.cells(p, **k)))
        self.assertEqual(s([(1, 0)] * 11), ("вывода нет", "вывода нет"))
        self.assertEqual(s([(1, 0)] * 12), ("ловят", "доказательства лучше"))
        self.assertEqual(s([(0, 1)] * 12), ("почти не ловят", "тесты лучше"))
        self.assertEqual(s([(1, 1)] * 12), ("ловят", "заметной разницы нет"))
        self.assertEqual(s([(1, 0)] + [(0, 0)] * 11)[0], "ловят изредка")
        self.assertEqual(s([(1, 0)] * 12, usable=False), ("вывода нет", "вывода нет"))

    def test_repeated_runs_do_not_multiply_cases(self):
        self.assertEqual(measure.analyse(self.cells([(1, 0)] * 6) * 4)["q1"], "вывода нет")

    def test_mutant_rule(self):
        row = lambda t, e: {"tests": t, "evidence": e}
        self.assertEqual(mutants.analyse([row("свои", {})] * 95 + [row("", {"m": ["x"]})] * 5)["verdict"], "добавляют")
        self.assertEqual(mutants.analyse([row("свои", {})] * 99 + [row("", {"m": ["x"]})])["verdict"], "почти ничего не добавляют")
        self.assertEqual(mutants.analyse([row("свои", {})] * 50)["verdict"], "вывода нет")

    def test_cases_have_no_leak(self):
        data = lab.load(lab.CASES)
        self.assertEqual([c["id"] for c in data["cases"] if c["leak"]], [])
        self.assertFalse([d for c in data["cases"] for d in c["docs"] if "errata" in d or "CHANGELOG" in d])

    def test_trigger_must_touch_the_calculation(self):
        self.assertEqual(prepare.real(["t.py::test_algo_is_built_from_module_versions", "t.py::test_x[a::b]", "t.py::test_ok"]), ["t.py::test_ok", "t.py::test_x[a::b]"])
        for c in lab.load(lab.CHECKED)["cases"]:
            self.assertEqual(c["trigger"], prepare.real(c["trigger"]), c["id"])
            self.assertTrue(c["trigger"] or not c["usable"], c["id"])

    @unittest.skipUnless(sys.platform == "linux", "только Linux")
    def test_key_is_closed_for_model_code(self):
        code = ("import os, subprocess, sys; sys.path.insert(0, sys.argv[1]); import run; os.getuid() or os.setuid(65534); run.hide_memory(); "
                "r = subprocess.run(['cat', f'/proc/{os.getpid()}/environ'], capture_output=True); print(b'secret-key' in r.stdout, r.returncode)")
        import os
        import shutil
        with tempfile.TemporaryDirectory() as td:  # каталог, который виден и непривилегированному пользователю
            os.chmod(td, 0o755)
            for src in (lab.HERE, lab.HERE.parent / "markup-stability", lab.REPO / "tools" / "grace7"):
                shutil.copytree(src, Path(td) / src.relative_to(lab.REPO), ignore=shutil.ignore_patterns("runs*", "__pycache__", "tests", "examples"))
            p = subprocess.run([sys.executable, "-B", "-c", code, str(Path(td) / lab.HERE.relative_to(lab.REPO))], cwd="/", capture_output=True, text=True,
                               env={"PATH": os.environ["PATH"], "OPENCODE_GO_API_KEY": "secret-key"})
        self.assertEqual(p.stdout.split(), ["False", "1"], p.stderr[-500:])

    def test_answer_formats(self):
        names, want = run.FILES["evidence"], {"claims.json": "{}\n", "provers.py": "x = 1\n"}
        for text in ("<<<FILE claims.json\n{}\n>>>\n<<<FILE provers.py\nx = 1\n>>>", "<<<FILE claims.json\n{}\n\n<<<FILE provers.py\nx = 1\n>>>",
                     "<<<FILE claims.json\n```json\n{}\n```\n>>>\n\n<<<FILE `provers.py`\n```python\nx = 1\n```\n>>>\nпояснение",
                     "<<<FILE claims.json\n{}>>>\n<<<FILE provers.py\nx = 1\n<<<",
                     "```<<<FILE claims.json\n{}\n>>>\n```<<<FILE provers.py\nx = 1\n>>>\n```"):
            self.assertEqual(run.files_in(text, names), want, text)
        half = "<<<FILE claims.json\n{}\n>>>\n<<<FILE provers.py\nx = 1"
        self.assertEqual(run.files_in(half, names), want)
        self.assertEqual(list(run.files_in(half, names, cut=True)), ["claims.json"])
        doc = 'def f():\n    """\n    >>> f()\n    1\n    """\n'
        self.assertEqual(run.files_in(f"<<<FILE provers.py\n{doc}>>>", names)["provers.py"], doc)  # доктест — не конец файла
        self.assertEqual(run.files_in("<<<FILE ../../x.py\n1\n>>>", names), {})

    def test_prompts_do_not_hint(self):
        text = asks.first([("README.md", "x")], "evidence") + asks.first([("README.md", "x")], "tests")
        self.assertNotIn("errata", text)
        self.assertNotIn("известна", text)


if __name__ == "__main__":
    unittest.main()
