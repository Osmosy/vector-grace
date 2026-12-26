"""Тесты workplan: чистый пример зелёный, каждый посаженный дефект красит проверку."""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import workplan  # noqa: E402

MINI = HERE.parent / "grace7" / "examples" / "mini"
LOG = "logs/run.jsonl"


def codes(findings, severity="BLOCK"):
    return {f.code for f in findings if f.severity == severity}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "mini"
        shutil.copytree(MINI, self.root)
        self.wp = self.root / workplan.WP_REL
        self.reg = self.root / workplan.REGISTRY_REL
        self.log = self.root / workplan.LOG_REL

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def wps(self):
        return [json.loads(x) for x in self.wp.read_text(encoding="utf-8").splitlines() if x.strip()]

    def write_wps(self, rows):
        self.wp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def edit(self, wp_id, **kw):
        rows = self.wps()
        for r in rows:
            if r["wp_id"] == wp_id:
                r.update(kw)
        self.write_wps(rows)

    def lint(self):
        return workplan.lint(self.root, self.wp, self.reg)


class LintTest(Base):
    def test_clean_example(self):
        self.assertEqual(self.lint(), [])

    def test_req_unassigned(self):
        self.edit("WP-002", reqs=[])
        self.assertIn("req_unassigned", codes(self.lint()))

    def test_req_in_many(self):
        self.edit("WP-002", reqs=["REQ-0002", "REQ-0001"])
        self.assertIn("req_in_many", codes(self.lint()))

    def test_cancelled_package_does_not_cover(self):
        self.edit("WP-002", status="cancelled")
        f = codes(self.lint())
        self.assertIn("req_unassigned", f)
        self.assertIn("wp_pred_cancelled", f, "WP-003 зависит от отменённого WP-002")

    def test_cycle(self):
        self.edit("WP-001", predecessors=["WP-003"])
        f = self.lint()
        self.assertIn("wp_cycle", codes(f))
        self.assertTrue(any("WP-001" in x.message and "WP-003" in x.message for x in f if x.code == "wp_cycle"))

    def test_self_loop(self):
        self.edit("WP-001", predecessors=["WP-001"])
        self.assertIn("wp_cycle", codes(self.lint()))

    def test_unknown_predecessor(self):
        self.edit("WP-002", predecessors=["WP-404"])
        self.assertIn("wp_pred_unknown", codes(self.lint()))

    def test_agent_cannot_approve(self):
        self.edit("WP-001", approved_by="agent:planner")
        self.assertIn("wp_agent_approved", codes(self.lint()))

    def test_approved_needs_approver(self):
        rows = self.wps()
        del rows[0]["approved_by"]
        self.write_wps(rows)
        self.assertIn("wp_unapproved", codes(self.lint()))

    def test_proposed_needs_no_approver(self):
        rows = self.wps()
        rows[0]["status"] = "proposed"
        del rows[0]["approved_by"]
        self.write_wps(rows)
        self.assertEqual(self.lint(), [])

    def test_dead_and_unknown_requirement(self):
        self.edit("WP-003", reqs=["REQ-0003", "REQ-0999"])
        f = codes(self.lint())
        self.assertIn("wp_req_dead", f)
        self.assertIn("wp_req_unknown", f)

    def test_unknown_module(self):
        self.edit("WP-001", modules=["M-UPLOAD", "M-GHOST"])
        self.assertIn("wp_module_unknown", codes(self.lint()))

    def test_field_validation(self):
        self.edit("WP-001", priority=1001, estimate_h=0, type="urgent", status="wip", proposed_by="bob")
        f = codes(self.lint())
        for c in ("wp_bad_priority", "wp_bad_estimate", "wp_bad_type", "wp_bad_status", "wp_bad_proposer"):
            self.assertIn(c, f)

    def test_duplicate_and_bad_id(self):
        rows = self.wps()
        rows.append(dict(rows[0]))
        rows.append(dict(rows[0], wp_id="pkg-1"))
        self.write_wps(rows)
        f = codes(self.lint())
        self.assertIn("wp_duplicate", f)
        self.assertIn("wp_bad_id", f)

    def test_bad_json_is_bad_input(self):
        self.wp.write_text("{not json\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            rc = workplan.main(["--root", str(self.root), "lint"])
        self.assertEqual(rc, workplan.EXIT_BAD_INPUT)


class ProgressTest(Base):
    def run_progress(self, logs=(LOG,)):
        return workplan.progress(self.root, self.wp, self.reg, [self.root / x for x in logs])

    def test_percent_from_trace(self):
        rows, f = self.run_progress()
        self.assertEqual(codes(f), set())
        got = {r["wp"]: r["percent"] for r in rows}
        self.assertEqual(got, {"WP-001": 100, "WP-002": 100, "WP-003": None})
        r1 = next(r for r in rows if r["wp"] == "WP-001")
        self.assertGreater(r1["total"], 1, "у REQ-0001 граф утверждений — единицы готовности это утверждения")

    def test_done_without_evidence_blocks(self):
        log = self.root / LOG
        lines = [x for x in log.read_text(encoding="utf-8").splitlines()
                 if '"REQ-0002"' not in x]
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        rows, f = self.run_progress()
        self.assertIn("wp_done_unproven", codes(f))
        self.assertEqual(next(r for r in rows if r["wp"] == "WP-002")["percent"], 0)

    def test_proven_but_not_marked_warns(self):
        self.edit("WP-002", status="approved")
        _, f = self.run_progress()
        self.assertIn("wp_proven_not_marked", codes(f, "WARN"))

    def test_progress_needs_log(self):
        with redirect_stdout(io.StringIO()):
            rc = workplan.main(["--root", str(self.root), "progress"])
        self.assertEqual(rc, workplan.EXIT_CANNOT_RUN)


class FactTest(Base):
    def entries(self):
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines() if x.strip()]

    def write_log(self, rows):
        self.log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def test_clean_report(self):
        res, f = workplan.fact(self.wp, self.log)
        self.assertEqual(codes(f), set())
        p1 = next(p for p in res["packages"] if p["wp"] == "WP-001")
        self.assertEqual((p1["fact_h"], p1["ratio"], p1["sessions"]), (2.5, 1.25, 2))
        ds = next(m for m in res["models"] if m["model"] == "deepseek-v4.1-flash")
        self.assertEqual(ds["median_ratio"], 1.25)

    def test_bad_entries(self):
        rows = self.entries()
        rows[0]["end"] = rows[0]["start"]
        rows[1]["wp_id"] = "WP-404"
        del rows[2]["model"]
        rows[3]["outcome"] = "ok"
        rows.append(dict(rows[0]))
        self.write_log(rows)
        _, f = workplan.fact(self.wp, self.log)
        for c in ("log_bad_interval", "log_wp_unknown", "log_no_model", "log_bad_outcome", "log_dup_session"):
            self.assertIn(c, codes(f))

    def test_rework_is_counted_after_first_done(self):
        res, f = workplan.fact(self.wp, self.log)
        self.assertEqual({p["rework_h"] for p in res["packages"]}, {0.0}, "partial до первого done — не доработка")
        rows = self.entries()
        done = next(r for r in rows if r["wp_id"] == "WP-002")
        fix = dict(done, session="s-fix", start="2026-12-20T13:00:00+03:00", end="2026-12-20T13:30:00+03:00")
        self.write_log([fix] + rows)  # порядок строк в журнале не важен
        res, f = workplan.fact(self.wp, self.log)
        p2 = next(p for p in res["packages"] if p["wp"] == "WP-002")
        self.assertEqual((p2["rework_h"], p2["rework_sessions"], p2["fact_h"]), (0.5, 1, 1.25))
        self.assertNotIn("fact_rework", codes(f, "WARN"))
        self.write_log(rows + [dict(fix, end="2026-12-20T14:00:00+03:00")])
        self.assertIn("fact_rework", codes(workplan.fact(self.wp, self.log)[1], "WARN"))

    def test_over_estimate_warns(self):
        self.edit("WP-002", estimate_h=0.25)
        _, f = workplan.fact(self.wp, self.log)
        self.assertIn("fact_over_estimate", codes(f, "WARN"))

    def test_done_without_sessions_warns(self):
        self.write_log([r for r in self.entries() if r["wp_id"] != "WP-002"])
        _, f = workplan.fact(self.wp, self.log)
        self.assertIn("fact_missing", codes(f, "WARN"))


if __name__ == "__main__":
    unittest.main()
