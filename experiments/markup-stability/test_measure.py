"""Самопроверка measure.py на синтетических прогонах из примера tools/grace7/examples/mini."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure  # noqa: E402

MINI = HERE.parents[1] / "tools" / "grace7" / "examples" / "mini"


def edit(p: Path, old: str, new: str):
    t = p.read_text(encoding="utf-8")
    assert old in t, old
    p.write_text(t.replace(old, new), encoding="utf-8")


class Measure(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        runs = self.tmp / "runs"
        for model, run in (("model-a", "r1"), ("model-a", "r2"), ("model-b", "r1"), ("model-b", "r2")):
            shutil.copytree(MINI, runs / model / run, ignore=shutil.ignore_patterns("__pycache__", "AGENTS.md"))
        # model-b, r2: забыла удалить временный файл и его событие — потеряно мелкое требование
        r = runs / "model-b" / "r2"
        up = r / "src/upload/upload.py"
        src = up.read_text(encoding="utf-8")
        a = src.index("        os.remove(path)  # REQ-0002")
        b = src.index("        return UploadResult(ok=ok, attempts=attempt)")
        up.write_text(src[:a] + src[b:], encoding="utf-8")  # ни удаления, ни события — шапка обещает и то и другое
        lines = [l for l in (r / "logs/run.jsonl").read_text(encoding="utf-8").splitlines() if "TMP_CLEANED" not in l]
        (r / "logs/run.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        # model-b, r2: ещё и плоская строка лога
        with open(r / "logs/run.jsonl", "a", encoding="utf-8") as f:
            f.write("[Upload][upload_file][DONE] ok\n")
        self.res = measure.measure(runs)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_clean_model_is_stable(self):
        s = self.res["model-a"]["summary"]
        self.assertEqual({k: s[k]["min"] for k in measure.METRICS}, {"header": 1.0, "consistent": 1.0, "log": 1.0, "trace": 1.0})

    def test_assumed_closed_requirement_counts_as_closed(self):
        # trace ставит assumed-требованию «ok (допущено)»; в замере оно тоже закрыто
        runs = self.tmp / "runs2"
        shutil.copytree(MINI, runs / "model-c" / "r1", ignore=shutil.ignore_patterns("__pycache__", "AGENTS.md"))
        reg = runs / "model-c" / "r1" / "docs" / "requirements-registry.jsonl"
        rec = json.loads(reg.read_text(encoding="utf-8").splitlines()[1])
        rec.update({"rev": 2, "status": "assumed"})
        with open(reg, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        res = measure.measure(runs)
        self.assertEqual(res["model-c"]["summary"]["trace"]["min"], 1.0)

    def test_drifting_run_drags_minimum_not_only_mean(self):
        s = self.res["model-b"]["summary"]
        self.assertLess(s["trace"]["min"], 1.0)
        self.assertLess(s["consistent"]["min"], 1.0)  # объявлен UPL.TMP_CLEANED, но не эмитится
        self.assertLess(s["log"]["min"], 1.0)
        self.assertGreater(s["trace"]["mean"], s["trace"]["min"])


if __name__ == "__main__":
    unittest.main()
