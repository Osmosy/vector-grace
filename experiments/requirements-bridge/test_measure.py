"""Самопроверка измерителя на синтетических формализациях требования «отклонять просроченные заявки»."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure  # noqa: E402

SCEN = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))


class Bridge(unittest.TestCase):
    def setUp(self):
        self.res = measure.measure(SCEN, measure.load_forms(HERE / "formalizations"))

    def test_unanimous_scenarios_are_not_questions(self):
        self.assertNotIn("S1", self.res["divergent"])
        self.assertNotIn("S2", self.res["divergent"])
        self.assertNotIn("S7", self.res["divergent"])

    def test_boundary_queue_date_extension_and_timezone_diverge(self):
        self.assertEqual(set(self.res["divergent"]), {"S3", "S4", "S5", "S6", "S8", "S10"})
        self.assertAlmostEqual(self.res["ambiguity"], 6 / 11, places=3)

    def test_identical_formalizations_show_zero_ambiguity(self):
        d = Path(tempfile.mkdtemp())
        try:
            for n in ("x", "y"):
                shutil.copy(HERE / "formalizations" / "model_c.py", d / f"{n}.py")
            res = measure.measure(SCEN, measure.load_forms(d))
            self.assertEqual(res["ambiguity"], 0)
        finally:
            shutil.rmtree(d)

    def test_choices_feed_grace7_formalize(self):
        ch = measure.choices(SCEN, self.res)
        self.assertEqual(len(ch), 6)
        self.assertTrue(all(c["question"] and len(c["options"]) >= 2 for c in ch))

    def test_minimal_pairs_catch_accidents_of_writing(self):
        self.assertEqual(self.res["pair_violations"], {"model_a": ["P1", "P3"], "model_b": ["P1", "P2"], "model_c": []})

    def test_strict_pairs_exit_code(self):
        self.assertEqual(measure.main(["--strict-pairs"]), 1)
        d = Path(tempfile.mkdtemp())
        try:
            for n in ("x", "y"):
                shutil.copy(HERE / "formalizations" / "model_c.py", d / f"{n}.py")
            self.assertEqual(measure.main(["--strict-pairs", "--dir", str(d)]), 0)
        finally:
            shutil.rmtree(d)

    def test_crashing_formalization_is_a_result_not_a_crash(self):
        class Boom:
            READING = "падает"

            @staticmethod
            def reject(case, tz):
                raise ValueError("нет поля")
        res = measure.measure(SCEN, {"ok": measure.load_forms(HERE / "formalizations")["model_c"], "boom": Boom})
        self.assertEqual(res["ambiguity"], 1.0)


if __name__ == "__main__":
    unittest.main()
