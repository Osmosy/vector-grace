"""Тесты примера etl: проверка, порции, таблицы фаз, сверка."""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.environ["GRACE_ROOT"])
import src.log as L  # noqa: E402
from src import etl  # noqa: E402


class Target:
    def __init__(self, lose=()):
        self.lose, self.batches = set(lose), []

    def post(self, rows):
        self.batches.append([r["id"] for r in rows])
        return 200

    def stored(self):
        return {i for b in self.batches for i in b} - self.lose


class EtlTest(unittest.TestCase):
    def run_etl(self, sums, lose=()):
        L.stream = io.StringIO()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        target = Target(lose)
        lost = etl.run([{"id": f"I{n}", "sum": s} for n, s in enumerate(sums)], target, Path(tmp.name))
        read = lambda p: [json.loads(x) for x in (Path(tmp.name) / f"{p}.jsonl").read_text(encoding="utf-8").splitlines()]
        return lost, target, read

    def test_every_good_invoice_is_loaded_in_batches(self):
        lost, target, _ = self.run_etl([5] * 25)
        self.assertEqual(lost, 0)
        self.assertEqual([len(b) for b in target.batches], [10, 10, 5])
        self.assertEqual(target.stored(), {f"I{n}" for n in range(25)})

    def test_non_positive_sum_is_rejected_with_reason(self):
        _, target, read = self.run_etl([5, 0, -1])
        self.assertEqual(target.stored(), {"I0"})
        self.assertEqual({r["id"]: r["reject"] for r in read("phase2")},
                         {"I0": None, "I1": "сумма не больше нуля", "I2": "сумма не больше нуля"})

    def test_phase_tables_and_lost_rows(self):
        lost, _, read = self.run_etl([5, 6, 7], lose=["I1"])
        self.assertEqual(lost, 1)
        self.assertEqual([r["id"] for r in read("phase1")], ["I0", "I1", "I2"])
        self.assertEqual([r["id"] for r in read("phase3")], ["I0", "I2"])


if __name__ == "__main__":
    unittest.main()
