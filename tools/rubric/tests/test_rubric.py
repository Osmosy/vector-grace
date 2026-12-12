"""Тесты rubric: каждый посаженный дефект обязан покрасить проверку, чистый пример — остаться зелёным."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import rubric as R  # noqa: E402

EX = HERE / "examples" / "notify"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.d = self.tmp / "notify"
        shutil.copytree(EX, self.d)
        self.rub = json.loads((self.d / "rubric.json").read_text(encoding="utf-8"))
        self.var = json.loads((self.d / "variants.json").read_text(encoding="utf-8"))
        self.jud = R.load_jsonl(self.d / "judgments.jsonl")
        self.tasks = R.load_jsonl(self.d / "tasks.jsonl")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def score(self, rub=None, var=None, jud=None, tasks="default"):
        return R.score(rub or self.rub, var or self.var, self.jud if jud is None else jud,
                       self.tasks if tasks == "default" else tasks, 0.3, 0.2, 0.15)

    def codes(self, findings):
        return {f.code for f in findings}

    def rescore(self, mutate):
        """Изменить оценки и пересчитать хэш так, будто их честно вернул судья."""
        jud = [dict(j) for j in self.jud]
        for j in jud:
            mutate(j)
        return jud


class Lint(Base):
    def test_example_rubric_is_clean(self):
        self.assertFalse([f for f in R.lint_rubric(self.rub) + R.lint_variants(self.var, self.rub) if f.severity == "BLOCK"])

    def test_missing_level_description_blocks(self):
        del self.rub["criteria"][0]["levels"]["1"]
        self.assertIn("levels_missing", self.codes(R.lint_rubric(self.rub)))

    def test_pitfall_with_positive_weight_blocks(self):
        self.rub["criteria"][-1]["weight"] = 2
        self.assertIn("bad_weight_sign", self.codes(R.lint_rubric(self.rub)))

    def test_no_calibration_blocks(self):
        for v in self.var["variants"]:
            v.pop("calibration", None)
        self.assertIn("no_calibration", self.codes(R.lint_variants(self.var, self.rub)))

    def test_rubric_written_after_variants_warns(self):
        self.rub["frozen_at"] = "2026-12-12T20:00:00+00:00"
        self.assertIn("rubric_after_variants", self.codes(R.lint_variants(self.var, self.rub)))


class Plan(Base):
    def test_calibration_and_authors_are_hidden_from_judge(self):
        tasks = R.plan(self.rub, self.var, 2, 7, "batch")
        for t in tasks:
            self.assertNotIn("calibration", t["prompt"])
            self.assertNotIn("model-A", t["prompt"])

    def test_passes_use_different_orders(self):
        tasks = R.plan(self.rub, self.var, 2, 7, "batch")
        self.assertNotEqual(tasks[0]["order"], tasks[1]["order"])

    def test_separate_mode_gives_one_variant_per_task(self):
        tasks = R.plan(self.rub, self.var, 2, 7, "separate")
        self.assertEqual(len(tasks), 2 * len(self.var["variants"]))
        self.assertTrue(all(len(t["order"]) == 1 for t in tasks))

    def test_plan_is_deterministic(self):
        self.assertEqual(R.plan(self.rub, self.var, 2, 7, "batch"), R.plan(self.rub, self.var, 2, 7, "batch"))


class Score(Base):
    def test_example_is_green_and_ranked(self):
        res, f = self.score()
        self.assertFalse([x for x in f if x.severity == "BLOCK"], f)
        self.assertEqual(res["ranking"][0], "V-SMS")
        self.assertEqual(res["variants"]["V-APP"]["knocked_out_by"], ["C-ESS-NOLOGIN"])

    def test_bad_calibration_winning_breaks_rubric(self):
        def m(j):
            if j["variant"] == "V-PHONE":
                j["score"] = 2 if j["criterion"] != "C-PIT-NEWAPP" else 0
        _, f = self.score(jud=self.rescore(m))
        self.assertIn("rubric_broken", self.codes(f))

    def test_rubric_edit_after_judging_blocks(self):
        self.rub["criteria"][2]["weight"] = 3
        _, f = self.score()
        self.assertIn("rubric_changed_after_judging", self.codes(f))

    def test_missing_judgment_blocks(self):
        _, f = self.score(jud=self.jud[:-1])
        self.assertIn("missing_judgment", self.codes(f))

    def test_noisy_judge_blocks(self):
        def m(j):
            if j["pass"] == "P2":
                j["score"] = 2 - j["score"]
        _, f = self.score(jud=self.rescore(m))
        self.assertIn("rubric_noisy", self.codes(f))

    def test_position_bias_is_detected(self):
        pos = {(t["pass"], v): i for t in self.tasks for i, v in enumerate(t["order"], 1)}
        def m(j):
            if pos[(j["pass"], j["variant"])] == 1 and j["criterion"] != "C-PIT-NEWAPP":
                j["score"] = 2
            if pos[(j["pass"], j["variant"])] == 5 and j["criterion"] != "C-ESS-NOLOGIN":
                j["score"] = 0
        _, f = self.score(jud=self.rescore(m))
        self.assertIn("position_bias", self.codes(f))

    def test_self_judging_warns(self):
        def m(j):
            j["judge"] = "model-A"
        _, f = self.score(jud=self.rescore(m))
        self.assertIn("self_judging", self.codes(f))


class Library(Base):
    def test_import_pitfalls_adds_criterion_before_freeze(self):
        self.rub.pop("frozen_at")
        (self.d / "rubric.json").write_text(json.dumps(self.rub, ensure_ascii=False), encoding="utf-8")
        rc = R.main(["import-pitfalls", str(self.d / "rubric.json"), str(HERE / "pitfalls-seed.jsonl"), "BI-OWN-AUTH"])
        self.assertEqual(rc, 0)
        rub = json.loads((self.d / "rubric.json").read_text(encoding="utf-8"))
        self.assertIn("C-PIT-OWN-AUTH", {c["id"] for c in rub["criteria"]})

    def test_import_after_freeze_is_refused(self):
        rc = R.main(["import-pitfalls", str(self.d / "rubric.json"), str(HERE / "pitfalls-seed.jsonl"), "BI-OWN-AUTH"])
        self.assertEqual(rc, 2)

    def test_seed_library_entries_are_valid_pitfalls(self):
        rub = {"id": "R", "goal": "g", "criteria": []}
        for e in R.load_jsonl(HERE / "pitfalls-seed.jsonl"):
            rub["criteria"].append({"id": "C-PIT-" + e["id"][3:], "category": "pitfall", "weight": -2,
                                    "text": e["pitfall"], "levels": e["levels"]})
        self.assertFalse([f for f in R.lint_rubric(rub) if f.severity == "BLOCK"])


class Collapse(Base):
    def run_collapse(self, *extra):
        return R.main(["collapse", str(self.d / "rubric.json"), str(self.d / "variants.json"),
                       str(self.d / "judgments.jsonl"), "--out", str(self.d / "c.json"), *extra])

    def test_human_collapse_writes_record_with_rejected(self):
        rc = self.run_collapse("--choose", "V-TG", "--by", "аналитик",
                               "--reason", "Нужен ответ клиента в канале заказа; аудитория проверена опросом.")
        self.assertEqual(rc, 0)
        rec = json.loads((self.d / "c.json").read_text(encoding="utf-8"))
        self.assertEqual({r["id"] for r in rec["rejected"]}, {"V-SMS", "V-EMAIL", "V-APP"})
        self.assertTrue(rec["req_candidates"])

    def test_empty_reason_is_bad_input(self):
        self.assertEqual(self.run_collapse("--choose", "V-TG", "--by", "аналитик", "--reason", "лучше"), 2)

    def test_calibration_cannot_be_chosen(self):
        self.assertEqual(self.run_collapse("--choose", "V-PHONE", "--by", "аналитик",
                                           "--reason", "Проверяем, что калибровку выбрать нельзя вообще."), 2)

    def test_knocked_out_needs_override(self):
        args = ["--choose", "V-APP", "--by", "аналитик", "--reason", "Приложение уже есть, вход в нём не мешает."]
        self.assertEqual(self.run_collapse(*args), 1)
        self.assertFalse((self.d / "c.json").exists())
        self.assertEqual(self.run_collapse(*args, "--override", "вход уже выполнен у 95% клиентов"), 0)


if __name__ == "__main__":
    unittest.main()
