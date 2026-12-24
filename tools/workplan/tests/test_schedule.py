"""Тесты графика: ограничения выравнивания соблюдены, выгрузки читаются обратно."""
import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import workplan  # noqa: E402
import schedule  # noqa: E402

SWARM = HERE / "examples" / "swarm"
NS = {"p": schedule.MSPDI_NS}


def wp(wid, est=2, preds=(), typ="normal", prio=500, mods=(), tokens=0, status="approved", **kw):
    d = {"wp_id": wid, "title": wid, "reqs": [], "modules": list(mods), "predecessors": list(preds), "type": typ,
         "priority": prio, "estimate_h": est, "estimate_tokens": tokens, "status": status,
         "proposed_by": "agent:planner", "approved_by": "human:analyst"}
    d.update(kw)
    return d


def resources(agents=1, humans=True, tokens=None, window="10:00-14:00"):
    raw = {"start": "2026-12-28T09:00:00+03:00", "quantum_minutes": 15,
           "agents": [{"id": f"agent:a{i}", "model": "m", "types": ["normal", "shared", "exclusive"]}
                      for i in range(1, agents + 1)],
           "humans": [{"id": "human:h", "window": window, "weekdays": [1, 2, 3, 4, 5]}] if humans else []}
    if tokens:
        raw["tokens_per_day"] = tokens
    tmp = Path(tempfile.mkdtemp()) / "r.json"
    tmp.write_text(json.dumps(raw), encoding="utf-8")
    try:
        return schedule.load_resources(tmp)
    finally:
        shutil.rmtree(tmp.parent)


def rows(sched):
    return {r["wp"]: r for r in sched["rows"]}


def overlap(a, b):
    return a["start_q"] < b["finish_q"] and b["start_q"] < a["finish_q"]


class PlanTest(unittest.TestCase):
    def test_predecessors_and_cpm(self):
        s, f = schedule.plan([wp("WP-001", 2), wp("WP-002", 3, ["WP-001"]), wp("WP-003", 1, ["WP-001"])],
                             resources(agents=2))
        r = rows(s)
        self.assertEqual(f, [])
        self.assertGreaterEqual(r["WP-002"]["start_q"], r["WP-001"]["finish_q"])
        self.assertTrue(r["WP-002"]["critical"])
        self.assertFalse(r["WP-003"]["critical"])
        self.assertEqual(schedule.hours(s, r["WP-003"]["slack_q"]), 2.0)
        self.assertEqual(s["critical_path"], ["WP-001", "WP-002"])
        self.assertEqual(schedule.hours(s, s["cpm_q"]), 5.0)

    def test_one_agent_serializes_by_priority(self):
        s, _ = schedule.plan([wp("WP-001", 2, prio=100), wp("WP-002", 2, prio=900)], resources(agents=1))
        r = rows(s)
        self.assertEqual(r["WP-002"]["start_q"], 0)
        self.assertEqual(r["WP-001"]["start_q"], r["WP-002"]["finish_q"])
        self.assertIn("агента", r["WP-001"]["wait_reason"])

    def test_module_lock(self):
        s, _ = schedule.plan([wp("WP-001", 2, mods=["M-A"]), wp("WP-002", 2, mods=["M-A", "M-B"])], resources(agents=2))
        r = rows(s)
        self.assertFalse(overlap(r["WP-001"], r["WP-002"]))
        self.assertIn("модуль занят", r["WP-002"]["wait_reason"])

    def test_shared_pair_runs_in_parallel(self):
        s, _ = schedule.plan([wp("WP-001", 2, typ="shared", mods=["M-A"]), wp("WP-002", 2, typ="shared", mods=["M-A"])],
                             resources(agents=2))
        r = rows(s)
        self.assertTrue(overlap(r["WP-001"], r["WP-002"]))

    def test_exclusive_runs_alone(self):
        s, _ = schedule.plan([wp("WP-001", 2, prio=100), wp("WP-002", 2, typ="exclusive", prio=900), wp("WP-003", 2, prio=100)],
                             resources(agents=3))
        r = rows(s)
        for other in ("WP-001", "WP-003"):
            self.assertFalse(overlap(r["WP-002"], r[other]))

    def test_review_only_by_human_in_window(self):
        s, f = schedule.plan([wp("WP-001", 1), wp("WP-002", 6, ["WP-001"], typ="review")], resources())
        r = rows(s)["WP-002"]
        self.assertEqual(r["resource"], "human:h")
        st, fi = schedule.at(s, r["start_q"]), schedule.at(s, r["finish_q"])
        self.assertEqual((st.hour, st.day), (10, 28), "окно человека 10:00–14:00, раньше не начать")
        self.assertEqual((fi.hour, fi.day), (12, 29), "6 ч по 4 ч в день — 4 ч в пн и 2 ч во вт")

    def test_review_on_weekend_waits_for_monday(self):
        res = resources()
        res["start"] = res["start"].replace(day=26)  # суббота
        s, _ = schedule.plan([wp("WP-001", 1, typ="review")], res)
        self.assertEqual(schedule.at(s, rows(s)["WP-001"]["start_q"]).isoweekday(), 1)

    def test_review_without_human_is_unschedulable(self):
        s, f = schedule.plan([wp("WP-001", 1, typ="review"), wp("WP-002", 1, ["WP-001"])], resources(humans=False))
        bad = {x.where for x in f if x.code == "wp_unschedulable"}
        self.assertEqual(bad, {"WP-001", "WP-002"})

    def test_blocked_chain_outside(self):
        s, f = schedule.plan([wp("WP-001", 1, typ="blocked", blocked_by="нет доступа"), wp("WP-002", 1, ["WP-001"]),
                              wp("WP-003", 1)], resources())
        self.assertEqual(set(rows(s)), {"WP-003"})
        self.assertEqual([w for w, _ in s["outside"]], ["WP-001", "WP-002"])
        self.assertIn("нет доступа", s["outside"][0][1])

    def test_token_budget(self):
        s, _ = schedule.plan([wp("WP-001", 1, tokens=700), wp("WP-002", 1, tokens=700)], resources(agents=2, tokens=1000))
        r = rows(s)
        self.assertEqual(schedule.at(s, r["WP-002"]["start_q"]).hour, 0, "второй пакет ждёт следующих суток")
        self.assertIn("бюджет токенов", r["WP-002"]["wait_reason"])
        _, f = schedule.plan([wp("WP-001", 1, tokens=5000)], resources(tokens=1000))
        self.assertIn("wp_unschedulable", {x.code for x in f})

    def test_remaining_work_from_percent_and_calibration(self):
        s, _ = schedule.plan([wp("WP-001", 4)], resources(), percent={"WP-001": 50})
        self.assertEqual(schedule.hours(s, rows(s)["WP-001"]["work_q"]), 2.0)
        s, _ = schedule.plan([wp("WP-001", 4)], resources(), ratios={"m": 1.5})
        self.assertEqual(schedule.hours(s, rows(s)["WP-001"]["work_q"]), 6.0)

    def test_done_and_cancelled(self):
        s, _ = schedule.plan([wp("WP-001", 4, status="done"), wp("WP-002", 1, ["WP-001"]),
                              wp("WP-003", 1, status="cancelled")], resources())
        r = rows(s)
        self.assertEqual(r["WP-001"]["percent"], 100)
        self.assertEqual(r["WP-002"]["start_q"], 0)
        self.assertNotIn("WP-003", r)


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "swarm"
        shutil.copytree(SWARM, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = workplan.main(["--root", str(self.root), *args])
        return rc, out.getvalue() + err.getvalue()

    def test_example_md_is_fresh(self):
        rc, out = self.main("schedule", "--md", "docs/schedule.md", "--check")
        self.assertEqual(rc, 0, out)

    def test_md_check_catches_stale(self):
        self.edit_package("WP-003", estimate_h=9)
        rc, out = self.main("schedule", "--md", "docs/schedule.md", "--check")
        self.assertEqual(rc, 1)
        self.assertIn("schedule_stale", out)

    def edit_package(self, wid, **kw):
        p = self.root / "docs" / "work-packages.jsonl"
        rows_ = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        for r in rows_:
            if r["wp_id"] == wid:
                r.update(kw)
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows_), encoding="utf-8")

    def test_mspdi_roundtrip(self):
        out = self.tmp / "p.xml"
        rc, _ = self.main("schedule", "--mspdi", str(out))
        self.assertEqual(rc, 0)
        root = ET.parse(out).getroot()
        self.assertEqual(root.tag, f"{{{schedule.MSPDI_NS}}}Project")
        tasks = {t.find("p:Name", NS).text.split()[0]: t for t in root.findall(".//p:Task", NS)}
        self.assertEqual(set(tasks), {f"WP-00{i}" for i in range(1, 8)}, "WP-008 заблокирован — в выгрузку не идёт")
        t5 = tasks["WP-005"]
        self.assertEqual(t5.find("p:UID", NS).text, "5", "UID = номер пакета: повторная выгрузка находит ту же задачу")
        self.assertEqual(sorted(x.find("p:PredecessorUID", NS).text for x in t5.findall("p:PredecessorLink", NS)), ["2", "4"])
        self.assertEqual(t5.find("p:Priority", NS).text, "600")
        self.assertEqual(t5.find("p:ConstraintType", NS).text, "4", "начало не раньше — выравнивание не теряется при пересчёте")
        res = {r.find("p:Name", NS).text: r for r in root.findall(".//p:Resource", NS)}
        self.assertEqual(len(res), 4)
        cal_uid = res["human:analyst"].find("p:CalendarUID", NS).text
        cal = next(c for c in root.findall(".//p:Calendar", NS) if c.find("p:UID", NS).text == cal_uid)
        monday = next(d for d in cal.findall(".//p:WeekDay", NS) if d.find("p:DayType", NS).text == "2")
        self.assertEqual(monday.find(".//p:FromTime", NS).text, "10:00:00")
        sunday = next(d for d in cal.findall(".//p:WeekDay", NS) if d.find("p:DayType", NS).text == "1")
        self.assertEqual(sunday.find("p:DayWorking", NS).text, "0")
        self.assertEqual(len(root.findall(".//p:Assignment", NS)), 7)

    def test_csv(self):
        out = self.tmp / "p.csv"
        rc, _ = self.main("schedule", "--csv", str(out), "--csv-sep", ";")
        self.assertEqual(rc, 0)
        data = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines(), delimiter=";"))
        self.assertEqual(len(data), 7)
        self.assertEqual(next(d for d in data if d["wp_id"] == "WP-004")["wait_reason"], "исчерпан дневной бюджет токенов")

    def test_bad_resources(self):
        p = self.root / "docs" / "resources.json"
        raw = json.loads(p.read_text(encoding="utf-8"))
        raw["start"] = "2026-12-28T09:00:00"
        p.write_text(json.dumps(raw), encoding="utf-8")
        rc, out = self.main("schedule")
        self.assertEqual(rc, 2)
        self.assertIn("часового пояса", out)

    def test_lint_failure_stops_schedule(self):
        self.edit_package("WP-002", predecessors=["WP-005"])
        rc, out = self.main("schedule")
        self.assertEqual(rc, 3)
        self.assertIn("wp_cycle", out)


if __name__ == "__main__":
    unittest.main()
