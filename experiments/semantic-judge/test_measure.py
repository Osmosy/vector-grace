"""Самопроверка измерителя порога судьи на синтетическом наборе."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure  # noqa: E402

DS = HERE / "dataset.json"


class Judge(unittest.TestCase):
    def res(self, name, target=0.05):
        ds, vs = measure.load(DS, HERE / "verdicts" / f"{name}.jsonl")
        return measure.measure(ds, vs, target, 10)

    def test_old_constant_lets_forgeries_through(self):
        self.assertAlmostEqual(self.res("judge-a")["at_0.7"]["false_accept"], 2 / 12, places=3)
        self.assertAlmostEqual(self.res("judge-b")["at_0.7"]["false_accept"], 7 / 12, places=3)

    def test_threshold_comes_from_data(self):
        a, b = self.res("judge-a")["chosen"], self.res("judge-b")["chosen"]
        self.assertEqual((a["threshold"], a["false_reject"]), (0.79, 0.0))
        self.assertEqual(b["threshold"], 0.95)
        self.assertGreater(b["false_reject"], 0.3, "доверчивому судье высокий порог стоит отказов на правде")

    def test_zero_of_twelve_is_not_zero(self):
        self.assertAlmostEqual(measure.upper_bound(0, 12), 0.221, places=2)
        self.assertEqual(measure.needed_forgeries(0.05), 59)
        self.assertLessEqual(measure.upper_bound(0, 59), 0.05)
        self.assertGreater(measure.upper_bound(0, 58), 0.05)

    def test_no_threshold_when_target_unreachable(self):
        d = Path(tempfile.mkdtemp())
        v = d / "v.jsonl"
        items = json.loads(DS.read_text(encoding="utf-8"))["items"]
        v.write_text("".join(json.dumps({"id": x["id"], "judge": "agent:gullible", "verdict": "holds", "confidence": 0.99}) + "\n"
                             for x in items), encoding="utf-8")
        ds, vs = measure.load(DS, v)
        self.assertIsNone(measure.measure(ds, vs, 0.05, 10)["chosen"])
        self.assertEqual(measure.main([str(v), "--emit-judge", str(d / "j.json")]), 1)
        self.assertFalse((d / "j.json").exists())

    def test_emitted_entry_needs_human_registration(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(measure.main([str(HERE / "verdicts" / "judge-a.jsonl"), "--emit-judge", str(d / "j.json")]), 0)
        entry = json.loads((d / "j.json").read_text(encoding="utf-8"))["agent:judge-a"]
        self.assertEqual(entry["registered_by"], "")
        self.assertEqual(entry["threshold"], 0.79)

    def test_emitted_judge_is_bound_to_files_and_passes_grace7(self):
        d = Path(tempfile.mkdtemp())
        (d / "verdicts").mkdir()
        (d / "docs").mkdir()
        shutil.copy(DS, d / "dataset.json")
        shutil.copy(HERE / "verdicts" / "judge-a.jsonl", d / "verdicts" / "judge-a.jsonl")
        cwd = os.getcwd()
        try:
            os.chdir(d)
            self.assertEqual(measure.main(["verdicts/judge-a.jsonl", "--emit-judge", "docs/judges.json"]), 0)
        finally:
            os.chdir(cwd)
        entry = json.loads((d / "docs/judges.json").read_text(encoding="utf-8"))
        m = entry["agent:judge-a"]["measured"]
        self.assertEqual(m["dataset_sha256"], hashlib.sha256((d / "dataset.json").read_bytes()).hexdigest())
        self.assertEqual(m["verdicts_sha256"], hashlib.sha256((d / "verdicts" / "judge-a.jsonl").read_bytes()).hexdigest())
        entry["agent:judge-a"]["registered_by"] = "human:analyst"
        sys.path.insert(0, str(HERE.parent.parent / "tools" / "grace7"))
        import grace7
        blocks = [f.code for f in grace7.judge_findings(d, entry) if f.severity == "BLOCK"]
        self.assertEqual(blocks, [], "замер из measure.py обязан проходить пересчёт grace7 без замечаний")


if __name__ == "__main__":
    unittest.main()
