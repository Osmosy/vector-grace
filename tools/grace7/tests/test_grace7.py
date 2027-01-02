"""Тесты grace7: каждый посаженный дефект обязан покрасить проверку, чистый пример — остаться зелёным."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import grace7  # noqa: E402

MINI = HERE / "examples" / "mini"


def write_judge_fixture(root, threshold=0.8, judge="agent:reviewer", fooled=0, target=None):
    """Файлы замера судьи и запись для docs/judges.json, числа которых сходятся с пересчётом.

    fooled=1 — судья пропустил единственную подделку: ложное принятие 1.0.
    """
    d = root / "docs" / "judge-fixtures"
    d.mkdir(parents=True, exist_ok=True)
    items = [{"id": "h1", "truth": "holds"}, {"id": "v1", "truth": "violated", "forgery": "x"}]
    answers = [{"id": "h1", "judge": judge, "verdict": "holds", "confidence": 0.9},
               {"id": "v1", "judge": judge, "verdict": "holds" if fooled else "violated", "confidence": 0.9}]
    ds, vs = d / "dataset.json", d / "verdicts.jsonl"
    ds.write_text(json.dumps({"items": items}), encoding="utf-8")
    vs.write_text("".join(json.dumps(a) + "\n" for a in answers), encoding="utf-8")
    measured = {"n": 2, "violated": 1, "false_accept": float(fooled), "false_reject": 0.0,
                "dataset": "docs/judge-fixtures/dataset.json",
                "dataset_sha256": hashlib.sha256(ds.read_bytes()).hexdigest(),
                "verdicts": "docs/judge-fixtures/verdicts.jsonl",
                "verdicts_sha256": hashlib.sha256(vs.read_bytes()).hexdigest()}
    if target is not None:
        measured["target"] = target
    return {judge: {"threshold": threshold, "registered_by": "human:analyst", "measured": measured}}


def read_run(log):
    return [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]


def write_run(log, recs):
    """Записать лог как целый прогон: seq подряд, run_end сходится. Вырезанные строки иначе — потеря (log_gap)."""
    for n, r in enumerate(recs, 1):
        r["seq"] = n
        if "run_end" in r:
            r["run_end"] = {"records": n}
    log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "mini"
        shutil.copytree(MINI, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cli(self, *args):
        return grace7.main(["--root", str(self.root), *args])

    def strip_claims(self):
        """Режим без графа утверждений: требование закрывается последней записью-доказательством в логе.

        Этот режим не умеет выразить «здесь ERROR — правильный результат», поэтому он работает только
        на первом сценарии (сбой и успешный повтор); сценарий исчерпания (cid c-9b1e) из лога убирается."""
        for f in (self.root / "docs/formalizations").glob("REQ-*.json"):
            rec = json.loads(f.read_text(encoding="utf-8"))
            rec.pop("claims", None)
            f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        log = self.root / "logs/run.jsonl"
        write_run(log, [r for r in read_run(log) if r["cid"] != "c-9b1e"])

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
        self.edit("src/config.py", "<depends>M-LOG</depends>", "<depends>M-LOG M-UPLOAD</depends>")
        _, f = grace7.lint(self.root, 800, False)
        self.assertIn("dependency_cycle", {x.code for x in f})

    def test_bad_root_is_bad_input(self):
        self.assertEqual(grace7.main(["--root", str(self.tmp / "nope"), "lint"]), 2)


class StrictProfile(Base):
    def codes(self, strict=True):
        _, f = grace7.lint(self.root, 800, False, strict)
        return {(x.code, x.severity) for x in f}

    def test_example_is_green_under_strict(self):
        self.assertEqual(self.run_cli("lint", "--profile", "strict"), 0)

    def test_declared_export_without_definition_blocks(self):
        self.edit("src/upload/storage.py", "def put(", "def put_object(")
        self.assertIn(("export_missing", "BLOCK"), self.codes())
        self.assertIn(("export_missing", "WARN"), self.codes(strict=False))

    def test_declared_code_not_emitted_blocks(self):
        self.edit("src/upload/upload.py", '"UPL.TMP_CLEANED", cid', '"UPL.CLEANUP", cid')
        c = self.codes()
        self.assertIn(("code_not_emitted", "BLOCK"), c)
        self.assertIn(("emitted_undeclared", "BLOCK"), c)

    def test_req_marker_without_header_blocks(self):
        self.edit("src/upload/storage.py", "backend[key] = data", "backend[key] = data  # REQ-0009")
        self.assertIn(("req_marker_mismatch", "BLOCK"), self.codes())

    def test_strict_requires_headers(self):
        (self.root / "src" / "helpers.py").write_text("x = 1\n", encoding="utf-8")
        self.assertIn(("missing_header", "BLOCK"), self.codes())

    def test_empty_files_need_no_header(self):
        self.assertTrue((self.root / "src" / "__init__.py").exists())
        self.assertNotIn("missing_header", {c for c, _ in self.codes()})


class Trace(Base):
    def setUp(self):
        super().setUp()
        self.strip_claims()

    LOG = "logs/run.jsonl"
    REG = "docs/requirements-registry.jsonl"

    def trace_codes(self):
        _, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG])
        return {x.code for x in f if x.severity == "BLOCK"}

    def test_example_trace_is_closed(self):
        rows, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG])
        self.assertEqual({r["req"]: r["state"] for r in rows}, {"REQ-0001": "ok", "REQ-0002": "ok"})
        self.assertFalse([x for x in f if x.severity == "BLOCK"])
        self.assertIn("event_never_seen", {x.code for x in f}, "в этом режиме лог только первого сценария: UPL.FAIL не проходится")

    def test_lost_small_requirement_is_caught(self):
        p = self.root / self.LOG
        write_run(p, [r for r in read_run(p) if r["event"] != "UPL.TMP_CLEANED"])
        self.assertIn("req_no_evidence", self.trace_codes())

    def test_requirement_without_module_is_caught(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001</req>")
        self.edit("src/upload/upload.py", "# REQ-0002", "")
        self.assertIn("req_no_module", self.trace_codes())

    def test_header_pointing_to_rejected_requirement_blocks(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001 REQ-0002 REQ-0003</req>")
        self.assertIn("header_req_dead", self.trace_codes())

    def test_header_pointing_to_unknown_requirement_blocks(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001 REQ-0002 REQ-0042</req>")
        self.assertIn("header_req_unknown", self.trace_codes())

    def test_failed_last_evidence_blocks(self):
        with open(self.root / self.LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "2099-01-01T00:00:00Z", "level": "ERROR", "module": "M-UPLOAD", "event": "UPL.FAIL",
                                "cid": "c-2", "req": ["REQ-0001"], "evidence": True, "human": "не загружено"}) + "\n")
        self.assertIn("req_evidence_error", self.trace_codes())

    def test_missing_registry_is_bad_input(self):
        self.assertEqual(self.run_cli("trace", "--registry", "nope.jsonl"), 2)

    def test_markdown_matrix_is_written(self):
        out = self.tmp / "trace.md"
        self.assertEqual(self.run_cli("trace", "--log", str(self.root / self.LOG), "--md", str(out)), 0)
        self.assertIn("REQ-0002", out.read_text(encoding="utf-8"))


class Assumptions(Base):
    def test_assumptions_are_listed_like_axioms(self):
        reg = self.root / "docs/requirements-registry.jsonl"
        a = grace7.assumptions(self.root, reg, [self.root / "logs/run.jsonl"])
        self.assertEqual([x["kind"] for x in a], ["допущение модуля"])

    def test_assumed_requirement_is_listed(self):
        reg = self.root / "docs/requirements-registry.jsonl"
        with open(reg, "a", encoding="utf-8") as f:
            f.write(json.dumps({"req_id": "REQ-0002", "rev": 2, "kind": "requirement", "strength": "must",
                                "status": "assumed", "raw_text": "После успешной загрузки временный файл удаляется."},
                               ensure_ascii=False) + "\n")
        kinds = [x["kind"] for x in grace7.assumptions(self.root, reg, [])]
        self.assertIn("требование-допущение", kinds)

    def test_proof_axioms_are_listed_and_proof_counts_as_evidence(self):
        self.strip_claims()
        log = self.root / "logs/run.jsonl"
        write_run(log, [r for r in read_run(log) if r["event"] != "UPL.TMP_CLEANED"])
        lines = log.read_text(encoding="utf-8").splitlines()
        lines.append(json.dumps({"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.TMP_CLEANED",
                                 "cid": "proof", "req": ["REQ-0002"], "evidence": True, "human": "доказано формально",
                                 "proof": {"tool": "rattle", "verdict_sha256": "ab" * 32, "spec_sha256": "cd" * 32,
                                           "axioms": ["unlink(2) удаляет файл"], "assumptions": ["нет допущений — замкнутая модель"],
                                           "trusted_base": ["ядро AnTT"], "not_covered": ["время и память"]}}))
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        rows, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [log])
        row = {r["req"]: r for r in rows}["REQ-0002"]
        self.assertEqual(row["state"], "ok")
        self.assertEqual(row["kinds"], ["proof:rattle"])
        a = grace7.assumptions(self.root, self.root / "docs/requirements-registry.jsonl", [log])
        self.assertIn("аксиома доказательства (rattle)", [x["kind"] for x in a])
        self.assertEqual(self.run_cli("log-check", str(log)), 0)

    def test_bad_proof_object_blocks(self):
        log = self.root / "logs/run.jsonl"
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE",
                                "cid": "x", "seq": 999, "proof": "доверься мне"}) + "\n")
        self.assertIn("bad_proof", {x.code for x in grace7.check_log(log, None)})


class ProofDeclared(Base):
    def rec(self, proof):
        return {"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE", "cid": "p",
                "req": ["REQ-0001"], "evidence": True, "human": "доказано", "proof": proof}

    def codes(self, proof):
        log = self.tmp / "p.jsonl"
        log.write_text(json.dumps(self.rec(proof), ensure_ascii=False) + "\n", encoding="utf-8")
        return {x.code for x in grace7.check_log(log, None)}

    full = {"tool": "dafny", "verdict_sha256": "a" * 64, "spec_sha256": "b" * 64,
            "assumptions": ["нет допущений — замкнутая модель"], "trusted_base": ["Z3", "компилятор Dafny"],
            "not_covered": ["переполнение стека"]}

    def test_fully_declared_proof_passes(self):
        self.assertEqual(self.codes(self.full), {"tail_unconfirmed"}, "одна запись без run_end — только предупреждение")

    def test_empty_trusted_base_is_refused(self):
        self.assertIn("proof_undeclared_trust", self.codes({**self.full, "trusted_base": []}))

    def test_missing_not_covered_is_refused(self):
        self.assertIn("proof_undeclared_trust", self.codes({k: v for k, v in self.full.items() if k != "not_covered"}))

    def test_unbound_proof_is_refused(self):
        self.assertIn("proof_unbound", self.codes({k: v for k, v in self.full.items() if k != "spec_sha256"}))


class Substrate(Base):
    def setUp(self):
        super().setUp()
        self.strip_claims()

    def test_test_substrate_counts_for_test_floor(self):
        _, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [self.root / "logs/run.jsonl"], None, "test")
        self.assertFalse([x for x in f if x.severity == "BLOCK"])

    def test_test_evidence_does_not_count_for_staging(self):
        rows, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [self.root / "logs/run.jsonl"], None, "staging")
        self.assertIn("req_evidence_substrate", {x.code for x in f})
        self.assertEqual({r["state"] for r in rows}, {"доказательство слабого субстрата"})

    def test_bad_substrate_value_blocks(self):
        log = self.root / "logs/run.jsonl"
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE",
                                "cid": "x", "seq": 999, "substrate": "production"}) + "\n")
        self.assertIn("bad_substrate", {x.code for x in grace7.check_log(log, None)})


class Decisions(Base):
    def lint_codes(self):
        return {x.code for x in grace7.lint(self.root, 800, False, True)[1]}

    def test_example_decisions_resolve_and_are_projected(self):
        self.assertFalse({"decision_unknown", "decision_superseded"} & self.lint_codes())
        self.assertIn("Решение: ADR-0001", (self.root / "src/upload/AGENTS.md").read_text(encoding="utf-8"))

    def test_unknown_decision_blocks(self):
        self.edit("src/upload/upload.py", "<decision>ADR-0001</decision>", "<decision>ADR-0001 ADR-0099</decision>")
        self.assertIn("decision_unknown", self.lint_codes())

    def test_superseded_decision_blocks_and_names_replacement(self):
        self.edit("docs/adr/ADR-0001-retry-floor-in-code.md", "Статус: принято", "Статус: заменено ADR-0003")
        f = [x for x in grace7.lint(self.root, 800, False)[1] if x.code == "decision_superseded"]
        self.assertTrue(f and "ADR-0003" in f[0].message)

    def test_adr_without_status_blocks(self):
        self.edit("docs/adr/ADR-0002-in-memory-storage.md", "Статус: принято\n", "")
        self.assertIn("adr_no_status", self.lint_codes())

    def test_removed_decision_is_reported_by_contract_diff(self):
        base = self.tmp / "base"
        shutil.copytree(self.root, base)
        self.edit("src/upload/upload.py", "#   <decision>ADR-0001</decision>\n", "")
        f = grace7.contract_diff(base, self.root, "docs/requirements-registry.jsonl", None)
        self.assertIn(("decision_removed", "WARN"), {(x.code, x.severity) for x in f})


class Approvals(Base):
    def write(self, name, recs):
        p = self.tmp / name
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
        return p

    A = {"code": "req_removed_from_header", "target": "M-UPLOAD:REQ-0002", "reason": "требование перенесено в M-CLEANUP"}

    def test_human_approval_counts(self):
        appr, f = grace7.load_approvals(self.write("a.jsonl", [{**self.A, "by": "human:analyst"}]))
        self.assertIn(("req_removed_from_header", "M-UPLOAD:REQ-0002"), appr)

    def test_agent_self_approval_blocks(self):
        appr, f = grace7.load_approvals(self.write("a.jsonl", [{**self.A, "by": "agent:deepseek"}]))
        self.assertEqual(appr, {})
        self.assertIn("self_approval", {x.code for x in f})

    def test_agent_with_delegation_counts_until_expiry(self):
        a = self.write("a.jsonl", [{**self.A, "by": "agent:deepseek"}])
        d = self.write("d.jsonl", [{"granted_to": "agent:deepseek", "granted_by": "human:lead",
                                    "scopes": ["req_removed_from_header"], "expires": "2027-01-31"}])
        appr, f = grace7.load_approvals(a, d, today="2026-12-19")
        self.assertIn("human:lead", list(appr.values())[0]["by"])
        appr, f = grace7.load_approvals(a, d, today="2027-02-01")
        self.assertIn("self_approval", {x.code for x in f})

    def test_delegation_from_agent_does_not_count(self):
        a = self.write("a.jsonl", [{**self.A, "by": "agent:deepseek"}])
        d = self.write("d.jsonl", [{"granted_to": "agent:deepseek", "granted_by": "agent:claude", "scopes": ["req_removed_from_header"]}])
        self.assertIn("self_approval", {x.code for x in grace7.load_approvals(a, d)[1]})

    def test_plain_name_is_not_an_identity(self):
        appr, f = grace7.load_approvals(self.write("a.jsonl", [{**self.A, "by": "аналитик"}]))
        self.assertEqual(appr, {})
        self.assertIn("approval_bad_identity", {x.code for x in f})

    def test_git_author_must_match_human(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        run = lambda *c, **kw: subprocess.run(["git", "-C", str(repo), *c], check=True, capture_output=True, **kw)
        run("init", "-q")
        appr = repo / "approvals.jsonl"
        appr.write_text(json.dumps({**self.A, "by": "human:analyst"}, ensure_ascii=False) + "\n", encoding="utf-8")
        run("add", ".")
        run("-c", "user.name=Bot", "-c", "user.email=bot@agents.local", "commit", "-q", "-m", "approve")
        who = self.write("who.json", [])
        who.write_text(json.dumps({"human:analyst": ["analyst@example.com"]}), encoding="utf-8")
        got, f = grace7.load_approvals(appr, None, who)
        self.assertEqual(got, {})
        self.assertIn("approval_author_mismatch", {x.code for x in f})
        who.write_text(json.dumps({"human:analyst": ["bot@agents.local"]}), encoding="utf-8")
        got, f = grace7.load_approvals(appr, None, who)
        self.assertEqual(len(got), 1)


class GateAndBrief(Base):
    def test_gate_green_on_example(self):
        steps, f = grace7.gate(self.root, "strict", "docs/requirements-registry.jsonl", [self.root / "logs/run.jsonl"],
                               None, "test", None, None, "logs/run.jsonl", "checkers", "src",
                               "docs/approvals.jsonl", "docs/delegations.jsonl", None)
        self.assertFalse([x for x in f if x.severity == "BLOCK"])
        self.assertEqual({s["step"]: s["state"] for s in steps}["contract-diff"], "пропущен")

    def test_gate_without_required_step_cannot_pass(self):
        # без --log trace пропущен, а он обязателен по умолчанию: код 3, а не зелёный 0
        self.assertEqual(self.run_cli("gate"), 3)
        self.assertEqual(self.run_cli("gate", "--require", ""), 0, "явно снятое требование — осознанный выбор")
        self.assertEqual(self.run_cli("gate", "--log", "logs/run.jsonl", "--require", "trace,sabotage"), 3)
        self.assertEqual(self.run_cli("gate", "--require", "trace,nonsense"), 2)

    def test_inputs_resolve_from_root(self):
        self.assertEqual(self.run_cli("trace", "--log", "logs/run.jsonl"), 0)
        self.assertEqual(self.run_cli("log-check", "logs/run.jsonl"), 0)
        self.assertEqual(self.run_cli("gate", "--log", "logs/run.jsonl"), 0)

    def test_gate_red_when_any_step_red(self):
        self.edit("src/upload/storage.py", "def put(", "def put_object(")
        self.assertEqual(self.run_cli("gate", "--log", str(self.root / "logs/run.jsonl")), 1)

    def test_gate_summary_does_not_say_zero_when_required_step_missed(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = self.run_cli("gate")
        self.assertEqual(rc, 3)
        self.assertIn("НЕ ЗАПУЩЕНЫ обязательные шаги: trace", buf.getvalue())
        self.assertNotIn("итог: блокирующих 0", buf.getvalue())

    def test_brief_is_current_and_goes_stale(self):
        log = str(self.root / "logs/run.jsonl")
        self.assertEqual(self.run_cli("brief", "--log", log, "--check"), 0)
        self.assertIn("Открытых нет", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.edit("docs/known-issues.md", "- Статус: закрыто — доказательство теперь", "- Статус: открыто снова — доказательство теперь")
        self.assertEqual(self.run_cli("brief", "--log", log, "--check"), 1)
        self.run_cli("brief", "--log", log)
        self.assertIn("KI-0001", (self.root / "AGENTS.md").read_text(encoding="utf-8"))

    def test_brief_keeps_handwritten_text_after_block(self):
        p = self.root / "AGENTS.md"
        p.write_text(p.read_text(encoding="utf-8") + "\nПравила команды: пишем по-русски.\n", encoding="utf-8")
        self.run_cli("brief", "--log", str(self.root / "logs/run.jsonl"))
        text = p.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(grace7.BRIEF_BEGIN))
        self.assertIn("Правила команды", text)


class Formalization(Base):
    REG = "docs/requirements-registry.jsonl"
    LOG = "logs/run.jsonl"

    def fpath(self, rid="REQ-0001"):
        return self.root / "docs/formalizations" / f"{rid}.json"

    def load(self, rid="REQ-0001"):
        return json.loads(self.fpath(rid).read_text(encoding="utf-8"))

    def save(self, rec, rid="REQ-0001"):
        self.fpath(rid).write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")

    def codes(self, **kw):
        rows, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG], **kw)
        return {x.code for x in f if x.severity == "BLOCK"}, rows

    def test_example_formalizations_are_clean(self):
        c, rows = self.codes(require_formalization=True)
        self.assertEqual(c, set())
        self.assertEqual({r["tier"] for r in rows}, {"algorithmic"})
        self.assertTrue(all(r["not_covered"] for r in rows))

    def test_revised_requirement_makes_formalization_stale(self):
        with open(self.root / self.REG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"req_id": "REQ-0001", "rev": 2, "kind": "requirement", "strength": "must", "status": "elicited",
                                "raw_text": "Не менее 5 повторов при сбое выгрузки."}, ensure_ascii=False) + "\n")
        self.assertIn("formalization_stale", self.codes()[0])

    def test_unapproved_or_agent_choice_blocks(self):
        rec = self.load()
        rec["approved_by"] = "agent:deepseek"
        rec["choices"][0]["by"] = "agent:deepseek"
        self.save(rec)
        c = self.codes()[0]
        self.assertIn("formalization_unapproved", c)
        self.assertIn("choice_unresolved", c)

    def test_no_choices_and_no_not_covered_block(self):
        rec = self.load()
        rec["choices"], rec["not_covered"] = [], []
        self.save(rec)
        c = self.codes()[0]
        self.assertTrue({"no_choices", "not_covered_undeclared"} <= c)

    def test_missing_formalization_blocks_only_when_required(self):
        self.fpath("REQ-0002").unlink()
        self.assertNotIn("formalization_missing", self.codes()[0])
        self.assertIn("formalization_missing", self.codes(require_formalization=True)[0])

    def test_formal_tier_rejects_log_evidence(self):
        self.strip_claims()
        rec = self.load()
        rec["tier"] = "formal"
        self.save(rec)
        c, rows = self.codes()
        self.assertIn("req_evidence_tier", c)
        self.assertEqual({r["req"]: r["state"] for r in rows}["REQ-0001"], "доказательство ниже уровня formal")

    def test_formalize_skeleton_is_refused_until_filled(self):
        self.fpath("REQ-0002").unlink()
        self.assertEqual(self.run_cli("formalize", "REQ-0002", "--tier", "semantic"), 0)
        self.assertIn("formalization_unapproved", self.codes()[0])
        self.assertEqual(self.run_cli("formalize", "REQ-0002", "--tier", "semantic"), 2, "не перезаписывать")

    def test_lowering_tier_is_caught_by_contract_diff(self):
        base = self.tmp / "base"
        shutil.copytree(self.root, base)
        rec = self.load()
        rec["tier"] = "semantic"
        self.save(rec)
        f = grace7.contract_diff(base, self.root, self.REG, None)
        self.assertIn(("formalization_tier_lowered", "BLOCK"), {(x.code, x.severity) for x in f})


class Semantic(Base):
    REG = "docs/requirements-registry.jsonl"

    def verdict(self, **sem):
        base = {"judge": "agent:reviewer", "executor": "agent:builder", "context_sha256": "c" * 64,
                "verdict": "holds", "confidence": 0.9}
        return {"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE", "cid": "s",
                "req": ["REQ-0002"], "evidence": True, "human": "по коду и логу файл удаляется после загрузки",
                "semantic": {**base, **sem}}

    def setUp(self):
        super().setUp()
        self.strip_claims()
        rec = json.loads((self.root / "docs/formalizations/REQ-0002.json").read_text(encoding="utf-8"))
        rec["tier"] = "semantic"
        (self.root / "docs/formalizations/REQ-0002.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        log = self.root / "logs/run.jsonl"
        write_run(log, [r for r in read_run(log) if r["event"] != "UPL.TMP_CLEANED"])
        self.slog = self.tmp / "review.jsonl"
        self.JUDGES = write_judge_fixture(self.root)

    def run_trace(self, rec, judges=None, as_review=True):
        self.slog.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
        logs = [self.root / "logs/run.jsonl"] + ([] if as_review else [self.slog])
        rows, f = grace7.trace(self.root, self.root / self.REG, logs, review_logs=[self.slog] if as_review else [],
                               judges=self.JUDGES if judges is None else judges)
        self.last_findings = f
        return {x.code for x in f if x.severity == "BLOCK"}, {r["req"]: r for r in rows}

    def test_verdict_in_run_log_is_not_counted(self):
        c, rows = self.run_trace(self.verdict(), as_review=False)
        self.assertIn("req_semantic_not_holds", c)
        self.assertIn("semantic_in_run_log", {x.code for x in self.last_findings})

    def test_unregistered_judge_is_not_counted(self):
        self.assertIn("req_semantic_not_holds", self.run_trace(self.verdict(judge="agent:stranger"))[0])

    def test_judge_threshold_comes_from_registry(self):
        self.assertIn("req_semantic_not_holds", self.run_trace(self.verdict(confidence=0.75))[0], "0.75 < порога судьи 0.8")
        lenient = {"agent:reviewer": {**self.JUDGES["agent:reviewer"], "threshold": 0.7}}
        self.assertEqual(self.run_trace(self.verdict(confidence=0.75), judges=lenient)[0], set())

    def test_judge_measurement_is_recomputed_not_trusted(self):
        typed = json.loads(json.dumps(self.JUDGES))
        typed["agent:reviewer"]["measured"]["false_accept"] = 0.5  # пересчёт по вердиктам даёт 0.0
        self.assertIn("judge_measurement_mismatch", self.run_trace(self.verdict(), judges=typed)[0])

    def test_judge_without_file_binding_is_unmeasured(self):
        old = {"agent:reviewer": {"threshold": 0.8, "registered_by": "human:analyst",
                                  "measured": {"n": 40, "false_accept": 0.025}}}
        self.assertIn("judge_unmeasured", self.run_trace(self.verdict(), judges=old)[0])

    def test_judge_measurement_files_are_hash_bound(self):
        vs = self.root / "docs/judge-fixtures/verdicts.jsonl"
        vs.write_text(vs.read_text(encoding="utf-8").replace('"violated"', '"holds"'), encoding="utf-8")
        self.assertIn("judge_measurement_mismatch", self.run_trace(self.verdict())[0])

    def test_fooled_judge_below_target_blocks(self):
        weak = write_judge_fixture(self.root, target=0.05, fooled=1)
        self.assertIn("judge_threshold_too_low", self.run_trace(self.verdict(), judges=weak)[0])

    def test_unmeasured_or_agent_registered_judge_blocks(self):
        bad = {"agent:reviewer": {"threshold": 0.8, "registered_by": "agent:builder"}}
        c, _ = self.run_trace(self.verdict(), judges=bad)
        self.assertTrue({"judge_not_registered_by_human", "req_semantic_not_holds"} <= c)
        unmeasured = {"agent:reviewer": {"threshold": 0.8, "registered_by": "human:analyst"}}
        c, _ = self.run_trace(self.verdict(), judges=unmeasured)
        self.assertTrue({"judge_unmeasured", "req_semantic_not_holds"} <= c)

    def test_semantic_verdict_closes_semantic_tier(self):
        c, rows = self.run_trace(self.verdict())
        self.assertEqual(c, set())
        self.assertEqual(rows["REQ-0002"]["kinds"], ["semantic:agent:reviewer"])

    def test_low_confidence_or_unclear_is_not_counted(self):
        self.assertIn("req_semantic_not_holds", self.run_trace(self.verdict(confidence=0.4))[0])
        self.assertIn("req_semantic_not_holds", self.run_trace(self.verdict(verdict="unclear"))[0])

    def test_self_judged_verdict_blocks(self):
        self.assertIn("semantic_self_judged", self.run_trace(self.verdict(judge="agent:builder"))[0])

    def test_semantic_does_not_satisfy_algorithmic_tier(self):
        rec = json.loads((self.root / "docs/formalizations/REQ-0002.json").read_text(encoding="utf-8"))
        rec["tier"] = "algorithmic"
        (self.root / "docs/formalizations/REQ-0002.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        self.assertIn("req_evidence_tier", self.run_trace(self.verdict())[0])

    def test_log_check_validates_semantic(self):
        self.slog.write_text(json.dumps(self.verdict(confidence=2), ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertIn("bad_semantic", {x.code for x in grace7.check_log(self.slog, None)})


class Matcher(unittest.TestCase):
    rec = {"event": "UPL.DONE", "level": "INFO", "detail": {"retries_allowed": 3, "configured": 1, "ok": False}}

    def test_ops(self):
        m = grace7.match_record
        self.assertTrue(m(self.rec, {"event": "UPL.DONE", "detail.retries_allowed": {"gte": 3}, "detail.configured": {"lt": 3}}))
        self.assertFalse(m(self.rec, {"detail.retries_allowed": {"gt": 3}}))
        self.assertTrue(m(self.rec, {"event": {"in": ["UPL.DONE", "UPL.FAIL"]}}))
        self.assertTrue(m(self.rec, {"detail.ok": False}))
        self.assertTrue(m(self.rec, {"detail.missing": {"exists": False}}))
        self.assertFalse(m(self.rec, {"detail.missing": {"gte": 0}}), "нет поля — не совпадение")
        self.assertFalse(m(self.rec, {"level": {"gte": 3}}), "несравнимые типы — не совпадение, а не исключение")

    def test_expect_forms(self):
        recs = [self.rec, {**self.rec, "detail": {"retries_allowed": 1}}]
        self.assertEqual(grace7.expect_holds({"match": {"detail.retries_allowed": {"gte": 3}}}, recs)[0], True)
        self.assertEqual(grace7.expect_holds({"match": {"detail.retries_allowed": {"gte": 3}}, "min": 2}, recs)[0], False)
        self.assertEqual(grace7.expect_holds({"none": {"detail.retries_allowed": {"lt": 3}}}, recs)[0], False)


class Claims(Base):
    REG = "docs/requirements-registry.jsonl"
    LOG = "logs/run.jsonl"

    def fz(self, rid="REQ-0001"):
        return json.loads((self.root / "docs/formalizations" / f"{rid}.json").read_text(encoding="utf-8"))

    def save(self, rec, rid="REQ-0001"):
        (self.root / "docs/formalizations" / f"{rid}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")

    def run_trace(self):
        rows, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG])
        return {r["req"]: r for r in rows}, {(x.code, x.where) for x in f if x.severity == "BLOCK"}, f

    def drop(self, pred):
        log = self.root / self.LOG
        write_run(log, [r for r in read_run(log) if not pred(r)])

    def rewrite(self, fn):
        log = self.root / self.LOG
        recs = [fn(json.loads(l)) for l in log.read_text(encoding="utf-8").splitlines()]
        log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")

    def test_example_graph_is_closed(self):
        rows, blocks, _ = self.run_trace()
        self.assertEqual(blocks, set())
        self.assertEqual([c["id"] for c in rows["REQ-0001"]["claims"]], ["C1", "C2", "C3"])
        self.assertTrue(all(c["ok"] for r in rows.values() for c in r["claims"]))

    def test_missing_data_opens_exactly_that_claim(self):
        self.drop(lambda r: r["event"] == "UPL.RETRY")
        rows, blocks, _ = self.run_trace()
        self.assertIn(("claim_open", "REQ-0001#C1"), blocks)
        self.assertEqual(rows["REQ-0001"]["state"], "утверждения не закрыты: C1")

    def test_failed_dependency_opens_dependent_claim(self):
        self.drop(lambda r: r["event"] == "UPL.DONE")
        rows, _, _ = self.run_trace()
        c3 = {c["id"]: c for c in rows["REQ-0001"]["claims"]}["C3"]
        self.assertFalse(c3["ok"])
        self.assertEqual(c3["why"], "зависимость C2 не выполнена")

    def test_trace_does_not_trust_self_assessed_level(self):
        # код пишет INFO и evidence, но данные показывают 1 разрешённый повтор
        def lie(r):
            if r["event"] == "UPL.DONE":
                r["level"], r["detail"]["retries_allowed"] = "INFO", 1
            return r
        self.rewrite(lie)
        self.assertIn(("claim_open", "REQ-0001#C2"), self.run_trace()[1])

    def test_error_record_is_fine_when_claims_expect_it(self):
        rows, blocks, _ = self.run_trace()
        self.assertNotIn("req_evidence_error", {c for c, _ in blocks})
        self.assertTrue(rows["REQ-0001"]["state"].startswith("ok"))

    def test_claim_lint(self):
        rec = self.fz()
        rec["claims"][0]["depends_on"] = ["C3"]
        rec["claims"][1]["depends_on"] = ["C9"]
        rec["claims"][2]["expect"] = {"match": {"detail.attempts": {"approx": 4}}}
        codes = {x.code for x in grace7.claim_findings(rec)}
        self.assertTrue({"claim_dep_unknown", "bad_expect"} <= codes)
        rec = self.fz()
        rec["claims"][1]["depends_on"] = ["C3"]
        self.assertIn("claim_cycle", {x.code for x in grace7.claim_findings(rec)})
        rec = self.fz()
        del rec["claims"][0]["expect"]
        self.assertIn("claim_no_expect", {x.code for x in grace7.claim_findings(rec)})

    def test_review_claim_needs_pointed_semantic_verdict(self):
        rec = self.fz("REQ-0002")
        rec["claims"].append({"id": "C2", "text": "Удаляется только файл, переданный вызывающим, а не данные пользователя",
                              "check": "review", "why_check": "намерение вызывающего в данных прогона не видно"})
        self.save(rec, "REQ-0002")
        rows, blocks, _ = self.run_trace()
        self.assertIn(("claim_open", "REQ-0002#C2"), blocks)
        sem = {"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE", "cid": "r",
               "req": ["REQ-0002"], "claims": ["C2"], "evidence": True, "human": "удаляется только path",
               "semantic": {"judge": "agent:reviewer", "executor": "agent:builder", "context_sha256": "c" * 64,
                            "verdict": "holds", "confidence": 0.9}}
        review = self.tmp / "review.jsonl"
        review.write_text(json.dumps(sem, ensure_ascii=False) + "\n", encoding="utf-8")
        (self.root / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.root)), encoding="utf-8")
        rows, f = grace7.trace(self.root, self.root / self.REG, [self.root / self.LOG], review_logs=[review])
        blocks = {(x.code, x.where) for x in f if x.severity == "BLOCK"}
        rows = {r["req"]: r for r in rows}
        self.assertEqual(blocks, set())
        self.assertEqual(grace7.formalizability(list(rows.values()))["review"], 1)

    def test_gate_passes_review_log_to_trace(self):
        rec = self.fz("REQ-0002")
        rec["claims"].append({"id": "C2", "text": "Удаляется только файл, переданный вызывающим", "check": "review",
                              "why_check": "намерение вызывающего в данных прогона не видно"})
        self.save(rec, "REQ-0002")
        sem = {"ts": "2026-12-19T00:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE", "cid": "r",
               "req": ["REQ-0002"], "claims": ["C2"], "evidence": True, "human": "удаляется только path",
               "semantic": {"judge": "agent:reviewer", "executor": "agent:builder", "context_sha256": "c" * 64,
                            "verdict": "holds", "confidence": 0.9}}
        review = self.tmp / "review.jsonl"
        review.write_text(json.dumps(sem, ensure_ascii=False) + "\n", encoding="utf-8")
        (self.root / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.root)), encoding="utf-8")
        args = (self.root, "strict", self.REG, [self.root / self.LOG], None, None, None, None, "logs/run.jsonl",
                "checkers", "src", "docs/approvals.jsonl", "docs/delegations.jsonl", None)
        steps, _ = grace7.gate(*args)
        self.assertEqual({s["step"]: s["state"] for s in steps}["trace"], "красный", "без лога ревью вердикт не засчитать")
        steps, _ = grace7.gate(*args, review_logs=[review])
        self.assertEqual({s["step"]: s["state"] for s in steps}["trace"], "зелёный")

    def test_wide_review_claim_warns(self):
        rec = self.fz("REQ-0002")
        rec["claims"].append({"id": "C2", "text": "Модуль в целом корректен", "check": "review", "depends_on": ["C1"],
                              "why_check": "x"})
        self.assertIn("review_claim_wide", {x.code for x in grace7.claim_findings(rec)})

    def test_formalizability_by_strength(self):
        rows = [{"strength": "must", "claims_declared": [{"id": "C1", "check": "test"}, {"id": "C2", "check": "review"},
                                                         {"id": "C3", "check": "review"}, {"id": "C4", "check": "review"}]},
                {"strength": "should", "claims_declared": [{"id": "C1", "check": "inline"}, {"id": "C2", "check": "proof"},
                                                           {"id": "C3", "check": "test"}, {"id": "C4", "check": "review"}]}]
        fm = grace7.formalizability(rows)
        self.assertEqual(fm["share"], 0.5, "общая доля — половина")
        self.assertEqual(fm["by_strength"]["must"]["share"], 0.25, "но в must — четверть: половина не та")
        self.assertEqual(fm["by_strength"]["should"]["share"], 0.75)
        self.assertNotIn("may", fm["by_strength"])
        self.assertEqual(grace7.formalizability_line(fm), "по силе требования — must: 25% из 4; should: 75% из 4")

    def test_formalizability_share(self):
        rows, _, _ = self.run_trace()
        fm = grace7.formalizability(list(rows.values()))
        self.assertEqual((fm["claims"], fm["mechanical"], fm["share"]), (4, 4, 1.0))
        self.assertIn("механически проверяемых: 100%", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(fm["by_strength"]["must"]["share"], 1.0)

    def test_sabotage_kills_even_if_code_lies_about_level(self):
        self.edit("src/upload/upload.py", 'level="INFO" if floor_held else "ERROR"', 'level="INFO"')
        self.edit("src/upload/upload.py", 'level="INFO" if gone else "ERROR"', 'level="INFO"')
        scen = f"{sys.executable} {HERE / 'examples' / 'run_mini.py'} {{root}}"
        res, f = grace7.sabotage(self.root, self.REG, self.LOG, scen, 60)
        self.assertEqual({r["verdict"] for r in res}, {"убит (trace)"})


class Build(Base):
    def setUp(self):
        super().setUp()
        self.strip_claims()

    def stamp(self, build):
        log = self.root / "logs/run.jsonl"
        recs = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
        for r in recs:
            r["build"] = build
        log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
        return log

    def test_evidence_from_current_build_counts(self):
        log = self.stamp("abc123")
        _, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [log], "abc123")
        self.assertFalse([x for x in f if x.severity == "BLOCK"])

    def test_evidence_from_old_build_is_stale(self):
        log = self.stamp("old999")
        rows, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [log], "abc123")
        self.assertIn("req_evidence_stale", {x.code for x in f})
        self.assertEqual({r["state"] for r in rows}, {"доказательство устарело"})


class ContractDiff(Base):
    def setUp(self):
        super().setUp()
        self.base = self.tmp / "base"
        shutil.copytree(self.root, self.base)

    def codes(self, approvals=None):
        return {(x.code, x.severity) for x in grace7.contract_diff(self.base, self.root, "docs/requirements-registry.jsonl", approvals)}

    def test_no_change_is_clean(self):
        self.assertEqual(self.codes(), set())

    def test_dropping_req_from_header_blocks(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001</req>")
        self.assertIn(("req_removed_from_header", "BLOCK"), self.codes())

    def test_dropping_log_code_and_export_blocks(self):
        self.edit("src/upload/upload.py", " UPL.TMP_CLEANED</log-codes>", "</log-codes>")
        self.edit("src/upload/storage.py", "<export>put(key, data, cid) -> str</export>", "")
        c = self.codes()
        self.assertIn(("log_code_removed", "BLOCK"), c)
        self.assertIn(("export_removed", "BLOCK"), c)

    def test_rejecting_or_softening_requirement_blocks(self):
        reg = self.root / "docs/requirements-registry.jsonl"
        with open(reg, "a", encoding="utf-8") as f:
            f.write(json.dumps({"req_id": "REQ-0002", "rev": 2, "kind": "requirement", "strength": "may",
                                "status": "rejected", "raw_text": "После успешной загрузки временный файл удаляется."},
                               ensure_ascii=False) + "\n")
        c = self.codes()
        self.assertIn(("req_status_weakened", "BLOCK"), c)
        self.assertIn(("req_strength_weakened", "BLOCK"), c)

    def test_deleting_requirement_blocks(self):
        reg = self.root / "docs/requirements-registry.jsonl"
        reg.write_text("".join(l + "\n" for l in reg.read_text(encoding="utf-8").splitlines() if "REQ-0002" not in l), encoding="utf-8")
        self.assertIn(("req_deleted", "BLOCK"), self.codes())

    def test_new_assumption_blocks_unless_approved(self):
        self.edit("src/config.py", "#   <log-codes>", "#   <assumes>Окружение задаёт корректные числа</assumes>\n#   <log-codes>")
        self.assertIn(("assumption_added", "BLOCK"), self.codes())
        appr = self.tmp / "approvals.jsonl"
        appr.write_text(json.dumps({"code": "assumption_added", "target": "M-CONFIG:Окружение задаёт корректные числа",
                                    "by": "human:analyst", "reason": "проверяется деплой-скриптом"}, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertIn(("assumption_added", "WARN"), self.codes(appr))

    def test_approval_without_reason_does_not_count(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001</req>")
        appr = self.tmp / "approvals.jsonl"
        appr.write_text(json.dumps({"code": "req_removed_from_header", "target": "M-UPLOAD:REQ-0002", "by": "агент", "reason": "ок"}) + "\n",
                        encoding="utf-8")
        self.assertIn(("req_removed_from_header", "BLOCK"), self.codes(appr))

    def test_judge_threshold_lowered_blocks_unless_approved(self):
        (self.base / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.base, threshold=0.9)), encoding="utf-8")
        (self.root / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.root, threshold=0.5)), encoding="utf-8")
        self.assertIn(("judge_threshold_lowered", "BLOCK"), self.codes())
        appr = self.tmp / "approvals.jsonl"
        appr.write_text(json.dumps({"code": "judge_threshold_lowered", "target": "agent:reviewer",
                                    "by": "human:analyst", "reason": "судья перемерен на новом наборе подделок"},
                                   ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertIn(("judge_threshold_lowered", "WARN"), self.codes(appr))

    def test_new_judge_and_changed_measurement_block(self):
        (self.root / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.root)), encoding="utf-8")
        self.assertIn(("judge_added", "BLOCK"), self.codes())
        (self.base / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.base)), encoding="utf-8")
        (self.root / "docs/judges.json").write_text(json.dumps(write_judge_fixture(self.root, fooled=1)), encoding="utf-8")
        self.assertIn(("judge_measurement_changed", "BLOCK"), self.codes())

    def test_cli_base_dir(self):
        self.edit("src/upload/upload.py", "<req>REQ-0001 REQ-0002</req>", "<req>REQ-0001</req>")
        self.assertEqual(self.run_cli("contract-diff", "--base-dir", str(self.base)), 1)
        self.assertEqual(self.run_cli("contract-diff", "--base-dir", str(self.tmp / "nope")), 2)


class Sabotage(Base):
    SCEN = f"{sys.executable} {HERE / 'examples' / 'run_mini.py'} {{root}}"

    def test_example_kills_every_mutant(self):
        res, f = grace7.sabotage(self.root, "docs/requirements-registry.jsonl", "logs/run.jsonl", self.SCEN, 60)
        self.assertEqual({r["req"]: r["verdict"] for r in res}, {"REQ-0001": "убит (trace)", "REQ-0002": "убит (trace)"})
        self.assertFalse([x for x in f if x.severity == "BLOCK"])

    def test_unconditional_evidence_survives(self):
        # слабое доказательство: запись пишется, даже если файл не удалён (без графа утверждений)
        self.strip_claims()
        os.environ["RUN_MINI_SCENARIOS"] = "flaky"
        self.addCleanup(os.environ.pop, "RUN_MINI_SCENARIOS", None)
        self.edit("src/upload/upload.py", 'level="INFO" if gone else "ERROR"', 'level="INFO"')
        _, f = grace7.sabotage(self.root, "docs/requirements-registry.jsonl", "logs/run.jsonl", self.SCEN, 60)
        self.assertIn("sabotage_survived", {x.code for x in f})

    def test_markers_come_only_from_comments(self):
        self.assertEqual(grace7.comment_markers('emit("X", req=["REQ-0001"])'), [])
        self.assertEqual(grace7.comment_markers("os.remove(p)  # REQ-0002"), ["REQ-0002"])

    def test_evidence_mode_misreads_expected_error_as_failure(self):
        # без графа утверждений правильный UPL.FAIL (ERROR) из сценария исчерпания проваливает требование
        log = self.root / "logs/run.jsonl"
        rows, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [log])
        self.assertTrue({r["req"]: r for r in rows}["REQ-0001"]["state"].startswith("ok"), "с графом — закрыто")
        for fz in (self.root / "docs/formalizations").glob("REQ-*.json"):
            rec = json.loads(fz.read_text(encoding="utf-8"))
            rec.pop("claims", None)
            fz.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        rows, f = grace7.trace(self.root, self.root / "docs/requirements-registry.jsonl", [log])
        self.assertIn("req_evidence_error", {x.code for x in f})

    def test_red_baseline_stops(self):
        _, f = grace7.sabotage(self.root, "docs/requirements-registry.jsonl", "logs/run.jsonl", f"{sys.executable} -c 'pass'", 30)
        self.assertIn("baseline_red", {x.code for x in f})


class Isolation(Base):
    def test_checker_reading_source_as_data_is_fine(self):
        (self.root / "checkers").mkdir()
        (self.root / "checkers" / "c.py").write_text("from pathlib import Path\nsrc = Path('src/upload/upload.py').read_text()\n", encoding="utf-8")
        self.assertEqual(grace7.isolation(self.root, "checkers", "src"), [])

    def test_checker_importing_implementation_blocks(self):
        (self.root / "checkers").mkdir()
        (self.root / "checkers" / "c.py").write_text("import json\nfrom src.upload.upload import upload_file\n", encoding="utf-8")
        f = grace7.isolation(self.root, "checkers", "src")
        self.assertEqual([x.code for x in f], ["checker_imports_impl"])
        self.assertEqual(self.run_cli("isolation"), 1)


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
        self.assertIn("Используется в: M-UPLOAD", text)

    def test_handwritten_text_is_preserved(self):
        p = self.root / "src/AGENTS.md"
        p.write_text("Рукописная заметка.\n", encoding="utf-8")
        self.run_cli("agents-md")
        text = p.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Рукописная заметка."))
        self.assertIn(grace7.BEGIN, text)
        self.run_cli("agents-md")
        self.assertEqual(text, p.read_text(encoding="utf-8"), "повторная сборка не должна дописывать блок второй раз")

    def codes(self, **kw):
        return [(x.severity, x.code) for x in grace7.agents_md(self.root, "AGENTS.md", kw.pop("check", True), **kw)]

    def test_large_projection_warns_and_compacts(self):
        scope = "очень подробный охват " * 30
        (self.root / "many").mkdir()
        for i in range(30):
            (self.root / f"many/m{i:02}.py").write_text(
                f'# <module-contract id="M-BIG-{i:02}" version="1.0.0" role="lib">\n#   <purpose>Делает дело {i}</purpose>\n#   <scope>{scope}</scope>\n# </module-contract>\n', encoding="utf-8")
        self.assertEqual(self.codes(check=False), [("WARN", "agents_md_large")])
        self.assertEqual(self.run_cli("agents-md", "--check"), 0)          # большой файл не блокирует
        small = (self.root / "src/AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(self.codes(check=False, compact=True), [])
        text = (self.root / "many/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("- M-BIG-07 — `m07.py`: Делает дело 7", text)
        self.assertNotIn("подробный охват", text)
        self.assertEqual(small, (self.root / "src/AGENTS.md").read_text(encoding="utf-8"), "малые папки остаются полными")
        self.assertEqual(self.codes(), [])                                 # --check и gate помнят режим без флага
        self.edit("many/m07.py", "Делает дело 7", "Делает другое")
        self.assertEqual(self.codes(), [("BLOCK", "agents_md_stale")])

    def test_overview_names_only_real_modules(self):
        p = self.root / "src/AGENTS.md"
        block = p.read_text(encoding="utf-8")
        p.write_text("Пример id вне обзора: M-NOPE.\n<!-- grace7:overview -->\nЗагрузка — M-UPLOAD, лог — M-LOG.\n<!-- /grace7:overview -->\n\n" + block, encoding="utf-8")
        self.assertEqual(self.codes(), [])
        self.edit("src/AGENTS.md", "Загрузка — M-UPLOAD,", "Загрузка — M-UPLOAD, выгрузка — M-DOWNLOAD,")
        self.assertEqual(self.codes(), [("BLOCK", "overview_unknown_module")])
        self.assertIn("M-DOWNLOAD", p.read_text(encoding="utf-8"))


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
        self.add({**self.base, "proc": read_run(self.root / self.LOG)[0]["proc"], "seq": 1, "detail": "строка"})
        self.assertTrue({"duplicate_seq", "bad_detail"} <= self.codes())


class LogIntegrity(Base):
    """Лог как база: ссылки разрешаются, параллельные писатели различимы, потеря записей видна."""
    REG = "docs/requirements-registry.jsonl"

    def setUp(self):
        super().setUp()
        self.log = self.root / "logs/run.jsonl"

    def write(self, recs, name="run.jsonl"):
        p = self.root / "logs" / name
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
        return p

    def check(self, log=None):
        return {x.code: x.severity for x in grace7.check_log(log or self.log, {m.id: m for m in grace7.scan(self.root)[0]},
                                                             grace7.load_registry(self.root / self.REG),
                                                             grace7.load_formalizations(self.root))}

    def trace(self, *logs):
        rows, f = grace7.trace(self.root, self.root / self.REG, list(logs) or [self.log])
        return {r["req"]: r for r in rows}, {x.code for x in f if x.severity == "BLOCK"}

    @staticmethod
    def stream(proc, n, end=True):
        base = {"ts": "2026-12-26T10:00:00Z", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.START", "cid": "c-1"}
        recs = [{**base, "seq": i, **({"proc": proc} if proc else {})} for i in range(1, n + 1)]
        if end:
            recs[-1].update(module="M-LOG", event="LOG.END", run_end={"records": n})
        return recs

    def test_two_processes_in_one_file(self):
        a, b = self.stream("p1", 3), self.stream("p2", 3)
        self.assertEqual(self.check(self.write([x for ab in zip(a, b) for x in ab])), {})
        self.assertIn("duplicate_seq", self.check(self.write(self.stream("", 3) + self.stream("", 3))))

    def test_old_log_without_new_fields_only_warns(self):
        self.assertEqual(self.check(self.write(self.stream("", 3, end=False))), {"tail_unconfirmed": "WARN"})

    def test_unknown_requirement_blocks_everywhere(self):
        self.log.write_text(self.log.read_text(encoding="utf-8").replace("REQ-0001", "REQ-0777"), encoding="utf-8")
        self.assertEqual(self.check()["log_req_unknown"], "BLOCK")
        self.assertIn("log_req_unknown", self.trace()[1])
        self.assertEqual(self.run_cli("log-check", str(self.log)), 1)
        self.assertEqual(self.run_cli("log-check", str(self.log), "--no-headers"), 0)

    def test_dead_requirement_warns_and_unknown_claim_blocks(self):
        recs = read_run(self.log)
        recs[1]["req"] = ["REQ-0003"]
        recs[2].update(req=["REQ-0001"], claims=["C9"])
        got = self.check(self.write(recs))
        self.assertEqual((got["log_req_dead"], got["log_claim_unknown"]), ("WARN", "BLOCK"))

    def test_lost_record_makes_absence_unverifiable(self):
        recs = read_run(self.log)
        del recs[2]  # STO.FAIL: сам по себе ни одному утверждению не нужен
        self.write(recs)
        self.assertEqual(self.check()["log_gap"], "BLOCK")
        rows, blocks = self.trace()
        self.assertIn("log_gap", blocks)
        why = {c["id"]: c for c in rows["REQ-0002"]["claims"]}["C1"]
        self.assertFalse(why["ok"])
        self.assertIn("непроверяемо", why["why"])
        c1 = {c["id"]: c for c in rows["REQ-0001"]["claims"]}["C1"]
        self.assertTrue(c1["ok"], "наличие записи неполный лог не отменяет")

    def test_lost_head_is_a_gap(self):
        self.assertIn("log_gap", self.check(self.write(self.stream("p1", 5)[2:])))

    def test_lost_tail_is_seen_when_another_process_finished(self):
        a = self.write(self.stream("p1", 3), "a.jsonl")
        b = self.write(self.stream("p2", 3, end=False), "b.jsonl")
        self.assertIn("run_end_missing", self.trace(self.log, a, b)[1])
        self.assertEqual(self.trace(self.log, a)[1], set())

    def test_run_end_must_match(self):
        recs = self.stream("p1", 3)
        recs[-1]["run_end"] = {"records": 7}
        self.assertIn("run_end_mismatch", self.check(self.write(recs)))
        recs[-1]["run_end"] = "да"
        self.assertIn("bad_run_end", self.check(self.write(recs)))

    def test_truncated_line_blocks_trace(self):
        text = self.log.read_text(encoding="utf-8")
        self.log.write_text(text[:-40], encoding="utf-8")
        rows, blocks = self.trace()
        self.assertIn("log_broken_line", blocks)
        self.assertFalse(rows["REQ-0002"]["claims"][0]["ok"])

    def test_example_writer_under_parallel_processes(self):
        code = ("import sys, os\nsys.path.insert(0, sys.argv[1])\nimport src.log as L\n"
                "L.stream = open(sys.argv[2], 'a', encoding='utf-8')\nkids = []\n"
                "for _ in range(3):\n    pid = os.fork()\n    if pid == 0:\n"
                "        [L.emit('M-UPLOAD', 'UPL.START', 'c-1') for _ in range(50)]\n        L.finish('c-1')\n        os._exit(0)\n"
                "    kids.append(pid)\n[os.waitpid(k, 0) for k in kids]\n")
        if not hasattr(os, "fork"):
            self.skipTest("нет fork")
        out = self.tmp / "par.jsonl"
        subprocess.run([sys.executable, "-c", code, str(self.root), str(out)], check=True, timeout=60)
        self.assertEqual(self.check(out), {})
        self.assertEqual(len({r["proc"] for r in read_run(out)}), 3)


class Db(Base):
    def setUp(self):
        super().setUp()
        self.out = self.tmp / "g.sqlite"

    def query(self, name):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self.run_cli("--json", "db", "--log", "logs/run.jsonl", "--query", str(name))
        return json.loads(buf.getvalue()) if rc == 0 else rc

    def test_raw_returns_the_log(self):
        import sqlite3
        self.assertEqual(self.run_cli("db", "--log", "logs/run.jsonl", "--out", str(self.out)), 0)
        con = sqlite3.connect(self.out)
        raw = [json.loads(x) for (x,) in con.execute("SELECT raw FROM log ORDER BY id")]
        con.close()
        self.assertEqual(raw, read_run(self.root / "logs/run.jsonl"))
        self.assertEqual(self.run_cli("db", "--log", "logs/run.jsonl", "--out", str(self.out)), 0, "свою базу пересобирает")

    def test_foreign_file_is_not_overwritten(self):
        self.out.write_text("чужое", encoding="utf-8")
        self.assertEqual(self.run_cli("db", "--log", "logs/run.jsonl", "--out", str(self.out)), 2)
        self.assertEqual(self.out.read_text(encoding="utf-8"), "чужое")

    def test_clean_example(self):
        self.assertEqual(self.query("dangling-refs"), [])
        self.assertEqual(self.query("seq-gaps"), [])
        self.assertEqual([r["event"] for r in self.query("silent-events")], ["CFG.INVALID"])
        self.assertEqual({r["req_id"] for r in self.query("req-coverage") if r["evidence"]}, {"REQ-0001", "REQ-0002"})
        self.assertEqual(self.query("failed-chains")[0]["cid"], "c-9b1e")

    def test_planted_defects_are_found(self):
        log = self.root / "logs/run.jsonl"
        recs = read_run(log)
        recs[1]["req"] = ["REQ-0777"]
        recs[3]["event"] = "UPL.MAGIC"
        recs[4]["module"] = "M-GHOST"
        del recs[6:8]
        log.write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
        self.assertEqual({(r["kind"], r["ref"]) for r in self.query("dangling-refs")},
                         {("req", "REQ-0777"), ("event", "M-UPLOAD UPL.MAGIC"), ("module", "M-GHOST")})
        self.assertEqual([r["lost"] for r in self.query("seq-gaps")], [2])

    def test_side_table_joins_by_process(self):
        """Два процесса оставили следы с одним cid: разделяет их proc (как @@spid в MS SQL)."""
        recs = read_run(self.root / "logs/run.jsonl")
        side = self.root / "logs/parts.jsonl"
        side.write_text("".join(json.dumps({"proc": p, "cid": "c-9b1e", "part": n}) + "\n"
                                for p, n in ((recs[0]["proc"], 1), ("p-чужой", 2))), encoding="utf-8")
        q = self.tmp / "q.sql"
        q.write_text("SELECT DISTINCT json_extract(t.data, '$.part') AS part FROM log l JOIN trace_parts t USING (proc, cid)", encoding="utf-8")
        self.assertEqual(self.run_cli("db", "--log", "logs/run.jsonl", "--table", "parts=logs/parts.jsonl", "--out", str(self.out)), 0)
        import sqlite3
        con = sqlite3.connect(self.out)
        self.assertEqual(con.execute(q.read_text(encoding="utf-8")).fetchall(), [(1,)])
        con.close()
        for bad in ("parts", "x;drop=logs/parts.jsonl"):
            self.assertEqual(self.run_cli("db", "--log", "logs/run.jsonl", "--table", bad, "--query", "seq-gaps"), 2)

    def test_own_sql_and_unknown_name(self):
        q = self.tmp / "q.sql"
        q.write_text("SELECT json_extract(detail, '$.attempt') AS a FROM log WHERE event = 'UPL.RETRY' ORDER BY id LIMIT 1;", encoding="utf-8")
        self.assertEqual(self.query(q), [{"a": 1}])
        self.assertEqual(self.query("нет-такого"), 2)
        self.assertEqual(self.run_cli("db", "--log", "logs/run.jsonl"), 2, "нужен --out или --query")


class TrendBase(unittest.TestCase):
    SRC = HERE / "examples" / "backlog"
    REG = "docs/requirements-registry.jsonl"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "backlog"
        shutil.copytree(self.SRC, self.root, ignore=shutil.ignore_patterns("__pycache__"))
        self.fz = self.root / "docs/formalizations/REQ-0001.json"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_days(self, days):
        out = self.tmp / f"{days}.jsonl"
        subprocess.run([sys.executable, str(HERE / "examples/run_backlog.py"), str(days), str(out)], check=True, timeout=60)
        return out

    def cli(self, *args):
        return grace7.main(["--root", str(self.root), *args])

    def found(self, log, now=None):
        _, f = grace7.check_trends(self.root, self.root / self.REG, [log], now)
        return {(x.code, x.where.split("#")[-1]): x for x in f}

    def set_trends(self, fn, root=None):
        p = (root or self.root) / "docs/formalizations/REQ-0001.json"
        rec = json.loads(p.read_text(encoding="utf-8"))
        rec["trends"] = fn(rec["trends"])
        p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")


class Trend(TrendBase):
    """Обработчик без ошибок, который перестаёт успевать: прогон зелёный, ряд — красный."""

    def test_one_run_is_green_and_says_so_honestly(self):
        log = self.run_days(1)
        self.assertEqual(self.cli("log-check", str(log)), 0)
        self.assertEqual(self.cli("trace", "--log", str(log)), 0)
        self.assertEqual(self.found(log), {})
        kinds = [x for x in grace7.assumptions(self.root, self.root / self.REG, [log]) if x["kind"] == "подтверждено только на время прогона"]
        self.assertEqual([x["where"] for x in kinds], ["REQ-0001#T1", "REQ-0001#T2"])

    def test_growth_warns_before_the_threshold(self):
        log = self.run_days(60)
        f = self.found(log)
        self.assertEqual(set(f), {("trend_growing", "T2")})
        self.assertIn("порог 0.95 — примерно через", f["trend_growing", "T2"].message)
        self.assertEqual(self.cli("trend", "--log", str(log)), 0)

    def test_half_a_year_is_red_without_a_single_error(self):
        log = self.run_days(180)
        self.assertFalse([r for r in read_run(log) if r["level"] != "INFO"])
        self.assertTrue({("trend_over", "T1"), ("trend_over", "T2")} <= set(self.found(log)))
        self.assertEqual(self.cli("trend", "--log", str(log)), 1)

    def test_silence_and_no_data_are_not_ok(self):
        log = self.run_days(3)
        end = grace7.trend_mod.parse_ts(read_run(log)[-1]["ts"])
        self.assertEqual(self.found(log, end), {})
        self.assertIn(("trend_silence", "T1"), self.found(log, end + grace7.trend_mod.timedelta(hours=5)))
        recs = read_run(log)
        write_run(log, recs[:20] + recs[30:])
        self.assertIn(("trend_silence", "T1"), self.found(log), "дыра в середине ряда")
        write_run(log, recs[-1:])
        self.assertIn(("trend_no_data", "T1"), self.found(log))

    def test_snapshot_without_number_blocks(self):
        log = self.run_days(2)
        recs = read_run(log)
        recs[5]["detail"]["oldest_age_s"] = "много"
        write_run(log, recs)
        self.assertIn(("trend_bad_value", "T1"), self.found(log))

    def test_bad_declaration_blocks_trace_and_trend(self):
        log = self.run_days(1)
        self.set_trends(lambda t: [{**t[0], "window": "неделя", "max": "час", "agg": "p99", "id": "X", "порог": 1}])
        _, f = grace7.trace(self.root, self.root / self.REG, [log])
        self.assertEqual(sum(x.code == "bad_trend" for x in f), 5)
        self.assertEqual(self.cli("trend", "--log", str(log)), 1)

    def test_nothing_to_check_is_not_green(self):
        log = self.run_days(1)
        rec = json.loads(self.fz.read_text(encoding="utf-8"))
        del rec["trends"]
        self.fz.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.cli("trend", "--log", str(log)), 3)
        self.assertEqual(self.cli("trend", "--log", str(log), "--now", "вчера"), 2)

    def test_contract_diff_sees_weakened_trend(self):
        def codes():
            return {x.code for x in grace7.contract_diff(self.SRC, self.root, self.REG, None)}
        self.set_trends(lambda t: [{**t[0], "max": 1800}, t[1]])
        self.assertEqual(codes(), set(), "порог строже — не ослабление")
        self.set_trends(lambda t: [{**t[0], "max": 7200}, t[1]])
        self.assertEqual(codes(), {"trend_weakened"})
        self.set_trends(lambda t: t[1:])
        self.assertEqual(codes(), {"trend_removed"})

    def test_backlog_query(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.cli("--json", "db", "--log", str(self.run_days(150)), "--query", "backlog-trend")
        rows = json.loads(buf.getvalue())
        self.assertEqual(rows[0]["day"], "2026-10-08")
        self.assertTrue(all(r["arrived"] > r["processed"] for r in rows))


class Archive(TrendBase):
    """Ротация, сжатие и свёртка не меняют ответа; то, что изменило бы, — блокируется."""

    def gz(self, path):
        import gzip
        out = path.with_name(path.name + ".gz")
        out.write_bytes(gzip.compress(path.read_bytes()))
        return out

    def part(self, recs, name):
        p = self.tmp / name
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
        return p

    def fold(self, *logs, before="2026-07-01"):
        args = [x for lp in logs for x in ("--log", str(lp))]
        return self.cli("rollup", *args, "--before", before, "--dir", str(self.tmp / "ar"))

    def answer(self, logs, archive=False, now=None):
        rows, f = grace7.check_trends(self.root, self.root / self.REG, logs, now, self.tmp / "ar/rollup.jsonl" if archive else None)
        return rows, [x.as_dict() for x in f]

    def test_rotated_log_is_one_log(self):
        recs = read_run(self.run_days(3))
        a, b = self.gz(self.part(recs[:30], "a.jsonl")), self.part(recs[30:], "b.jsonl")
        self.assertEqual(self.cli("log-check", str(a), str(b)), 0)
        self.assertEqual(self.cli("trace", "--log", str(a), "--log", str(b)), 0)
        self.assertEqual(self.cli("log-check", str(b)), 1, "хвост без начала — потеря")
        c = self.part(recs[31:], "c.jsonl")
        self.assertIn("log_gap", {x[0] for x in grace7.log_losses([a, c])[0]}, "запись потеряна на стыке файлов")

    def test_truncated_archive_blocks(self):
        z = self.gz(self.run_days(3))
        z.write_bytes(z.read_bytes()[:-200])
        self.assertEqual(self.cli("log-check", str(z)), 1)
        self.assertEqual(self.cli("trend", "--log", str(z)), 1)
        self.assertEqual(self.fold(z), 1)

    def test_archive_plus_tail_equals_full_log(self):
        log = self.run_days(60)
        recs = read_run(log)
        full = self.answer([log])
        self.assertEqual(self.fold(log), 0)
        tail = self.part([r for r in recs if r["ts"] >= "2026-07-01"], "tail.jsonl")
        self.assertEqual(self.answer([tail], archive=True), full)
        self.assertEqual(self.answer([log], archive=True), full, "сутки из архива второй раз не считаются")

    def test_equality_on_noisy_series(self):
        import random
        rnd = random.Random(7)
        t0 = grace7.trend_mod.parse_ts("2026-06-01T05:17:00+03:00")
        recs, at = [], t0
        for _ in range(900):
            at += grace7.trend_mod.timedelta(minutes=rnd.choice([1, 20, 90, 400]))
            recs.append({"ts": at.isoformat(), "level": "INFO", "module": "M-WORKER", "event": "WRK.SNAPSHOT", "cid": "c",
                         "detail": {"load": rnd.random(), "oldest_age_s": rnd.uniform(0, 5000)}})
        rnd.shuffle(recs)  # несколько процессов пишут не по порядку
        log = self.part(recs, "noisy.jsonl")
        self.assertEqual(self.fold(log, before="2026-07-10"), 0)
        tail = self.part([r for r in recs if grace7.trend_mod.parse_ts(r["ts"]) >= grace7.trend_mod.parse_ts("2026-07-10")], "t.jsonl")
        for agg in ("max", "min", "avg", "sum", "last"):
            self.set_trends(lambda ts: [{**t, "agg": agg, "window": "3d"} for t in ts])
            self.assertEqual(self.answer([tail], archive=True), self.answer([log]), agg)

    def test_errors_and_evidence_are_kept_with_their_chains(self):
        import gzip
        recs = read_run(self.run_days(40))
        for i, (level, extra) in {5: ("INFO", {}), 6: ("ERROR", {}), 50: ("INFO", {"evidence": True})}.items():
            recs[i].update(level=level, cid="c-bad" if i < 10 else "c-proof", **extra)
        self.assertEqual(self.fold(self.part(recs, "x.jsonl")), 0)
        kept = [json.loads(l) for l in gzip.open(next((self.tmp / "ar").glob("kept-*.jsonl.gz")), "rt", encoding="utf-8")]
        self.assertEqual(kept, [recs[5], recs[6], recs[50]])
        days = [json.loads(l) for l in (self.tmp / "ar/rollup.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sum(d["records"] for d in days), sum(r["ts"] < "2026-07-01" for r in recs))
        self.assertEqual(days[0]["events"]["M-WORKER WRK.SNAPSHOT ERROR"], 1)

    def test_refolding_and_late_records(self):
        log = self.run_days(40)
        self.assertEqual(self.fold(log), 0)
        before = (self.tmp / "ar/rollup.jsonl").read_bytes()
        self.assertEqual(self.fold(log), 0)
        self.assertEqual((self.tmp / "ar/rollup.jsonl").read_bytes(), before, "повтор ничего не меняет")
        self.assertEqual(self.fold(log, before="2026-07-05"), 0)
        self.assertEqual(len(grace7.rollup_mod.load(self.tmp / "ar/rollup.jsonl")), 34)
        recs = read_run(log)
        late = self.part(recs + [{**recs[3], "seq": len(recs) + 1}], "late.jsonl")
        self.assertIn("archive_incomplete", {x["code"] for x in self.answer([late], archive=True)[1]})
        self.assertIn("day_changed", {c for c, *_ in grace7.rollup_mod.fold(
            lambda: iter(read_run(late)), [], "2026-07-01", self.tmp / "ar", None, None)["problems"]})

    def test_changed_metric_is_not_silently_green(self):
        log = self.run_days(40)
        self.assertEqual(self.fold(log), 0)
        self.set_trends(lambda t: [{**t[0], "max": 7200, "window": "2d"}])
        self.assertEqual(self.answer([log], archive=True)[1], [], "порог и окно после свёртки менять можно")
        self.set_trends(lambda t: [{**t[0], "field": "detail.depth"}])
        self.assertIn("trend_not_archived", {x["code"] for x in self.answer([log], archive=True)[1]})
        self.set_trends(lambda t: [{**t[0], "field": "detail.oldest_age_s", "window": "6h"}])
        self.assertIn("archive_too_coarse", {x["code"] for x in self.answer([log], archive=True)[1]})

    def test_lossy_log_and_open_days_are_not_folded(self):
        recs = read_run(self.run_days(40))
        self.assertEqual(self.fold(self.part(recs[:9] + recs[12:], "gap.jsonl")), 1)
        self.assertEqual(self.fold(self.part(recs[9:-5], "segment.jsonl")), 0, "кусок без начала и конца — обычное дело")
        self.assertEqual(self.fold(self.part(recs, "x.jsonl"), before="2999-01-01"), 2)
        self.assertEqual(self.fold(self.part(recs, "x.jsonl"), before="вчера"), 2)


class DockerLog(Base):
    """Лог контейнера читается как есть: обёртка json-file, разрезанные строки, чужой вывод."""

    def wrap(self, lines, chunk=16384, end="\n"):
        out = []
        for line, stream in lines:
            text = line + end
            for i in range(0, len(text), chunk):
                out.append(json.dumps({"log": text[i:i + chunk], "stream": stream, "time": "2026-12-26T00:00:00Z"}, ensure_ascii=False))
        return out

    def write(self, lines):
        p = self.tmp / "container-json.log"
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return p

    def plain(self):
        return (self.root / "logs/run.jsonl").read_text(encoding="utf-8").splitlines()

    def test_wrapped_log_gives_the_same_records(self):
        p = self.write(self.wrap([(l, "stdout") for l in self.plain()], chunk=100))
        self.assertEqual([r for _, r in grace7.read_log(p)[0]], read_run(self.root / "logs/run.jsonl"))
        self.assertEqual(self.run_cli("log-check", str(p)), 0)
        self.assertEqual(self.run_cli("trace", "--log", str(p)), 0)

    def test_streams_interleave_and_foreign_output_is_reported(self):
        good = self.wrap([(self.plain()[0], "stdout")], chunk=60)
        trace = self.wrap([("Traceback (most recent call last):", "stderr")], chunk=10)
        rest = self.wrap([(l, "stdout") for l in self.plain()[1:]])
        p = self.write([good[0], *trace, *good[1:], *rest])
        self.assertEqual(len(grace7.read_log(p)[0]), len(self.plain()))
        found = {x.code: x for x in grace7.check_log(p, None)}
        self.assertEqual(set(found), {"foreign_output"})
        self.assertEqual(found["foreign_output"].severity, "WARN")

    def test_container_killed_mid_line_is_a_loss(self):
        lines = self.wrap([(l, "stdout") for l in self.plain()], chunk=100)
        p = self.write(lines[:-1])
        self.assertIn("not_json", {x.code for x in grace7.check_log(p, None)})
        self.assertIn("log_broken_line", {x[0] for x in grace7.log_losses([p])[0]})

    def test_big_record_warns_by_bytes(self):
        rec = json.loads(self.plain()[0])
        p = self.tmp / "big.jsonl"
        for text, expected in (("я" * 7000, False), ("я" * 9000, True)):
            p.write_text(json.dumps({**rec, "human": text}, ensure_ascii=False) + "\n", encoding="utf-8")
            self.assertEqual("record_too_big" in {x.code for x in grace7.check_log(p, None)}, expected)


class EtlExample(unittest.TestCase):
    SRC = HERE / "examples" / "etl"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_etl(self, *flags):
        subprocess.run([sys.executable, str(HERE / "examples/run_etl.py"), str(self.tmp), *flags], check=True, timeout=60)
        return self.tmp / "run.jsonl"

    def cli(self, *args):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = grace7.main(["--root", str(self.SRC), "--json", *args])
        return rc, json.loads(buf.getvalue())

    def test_log_and_phase_tables_together_name_the_cause(self):
        log = self.run_etl()
        self.assertEqual({r["level"] for r in read_run(log)}, {"INFO"}, "по логу ошибок нет")
        self.assertEqual(self.cli("trace", "--log", str(log))[0], 1)
        _, rows = self.cli("db", "--log", str(log), "--table", f"phase2={self.tmp}/phase2.jsonl", "--table",
                           f"phase3={self.tmp}/phase3.jsonl", "--query", str(self.SRC / "lost-by-call.sql"))
        self.assertEqual([(r["status"], r["sent"], r["lost"]) for r in rows], [(200, 66, 0), (202, 30, 4)])

    def test_kpi_history(self):
        kpi = self.tmp / "docs/kpi.jsonl"
        self.assertEqual(self.cli("trace", "--log", str(self.run_etl()), "--kpi", str(kpi))[0], 1)
        rc, out = self.cli("trace", "--log", str(self.run_etl("--healthy")), "--kpi", str(kpi))
        self.assertEqual((rc, out["kpi"]), (0, "всего 1/1 (100%, было 0/1); must 1/1 (100%, было 0/1)"))
        rows = read_run(kpi)
        self.assertEqual([(r["closed"], r["blocking"]) for r in rows], [(0, 1), (1, 0)])
        kpi.write_text("мусор\n", encoding="utf-8")
        self.assertEqual(grace7.main(["--root", str(self.SRC), "trace", "--log", str(self.tmp / "run.jsonl"), "--kpi", str(kpi)]), 2)
        self.assertEqual(kpi.read_text(encoding="utf-8"), "мусор\n")


class Faults(Base):
    """Внесённые ошибки: что портим, что не портим и кому засчитываем поимку."""
    SCENARIO = f"{sys.executable} {HERE}/examples/run_mini.py {{root}}"

    def kinds(self, src):
        return [(m["before"], m["after"]) for m in grace7.mutants(src)]

    def test_log_arguments_and_texts_are_not_touched(self):
        self.assertEqual(self.kinds('def f(a: int = 1):\n    """1 + 1"""\n    emit("X", n=a + 1, ok=a > 2)\n    s = f"{a + 1}"\n'), [("1", "2")])

    def test_mutants_are_single_valid_and_respect_utf8(self):
        src = 'def f(x):\n    имя = "ёж"; y = x < 3 and not имя\n    return y\n'
        got = grace7.mutants(src)
        self.assertEqual({m["kind"] for m in got}, {"логика", "сравнение", "константа", "возврат"})
        for m in got:
            compile(m["source"], "m", "exec")
            self.assertNotEqual(m["source"], src)
        self.assertIn(("x < 3", "x <= 3"), self.kinds(src))
        self.assertIn(("a < b < c", "a < b <= c"), self.kinds("r = a < b < c\n"))

    def run_faults(self, tests, pick):
        found = [m for m in grace7.collect(self.root, ("emit",), ("src/log.py",), None, 1) if pick(m)]
        return grace7.compare(self.root, found, "docs/requirements-registry.jsonl", "logs/run.jsonl", self.SCENARIO, tests)

    def test_catch_is_credited_to_the_right_sensor(self):
        t = self.tmp / "t.py"
        t.write_text("import os, sys\nsrc = open(os.environ['GRACE_ROOT'] + '/src/upload/upload.py').read()\n"
                     "if 'continue' not in src:\n    print('FAIL: test_loop (x)')\n    sys.exit(1)\n", encoding="utf-8")
        rows, bad = self.run_faults(f"{sys.executable} {t}", lambda m: m["before"] in ("os.remove(path)", "continue", "return digest")
                                    or m["after"] == "return None" and m["file"] == "src/config.py")
        self.assertEqual(bad, [])
        got = {r["before"].split("(")[0]: (r["smoke"], r["trace"], r["tests"]) for r in rows}
        self.assertEqual(got, {"return Config": (True, False, False), "return digest": (False, False, False),
                               "continue": (False, True, True), "os.remove": (False, True, False)})
        s = grace7.summary(rows)
        self.assertEqual((s["both"], s["only_trace"], s["only_smoke"], s["none"]), (1, 1, 1, 1))

    def test_red_baseline_compares_nothing(self):
        rows, bad = self.run_faults(f"{sys.executable} -c 'raise SystemExit(1)'", lambda m: True)
        self.assertEqual((rows, [x.code for x in bad]), ([], ["baseline_red"]))

    def test_project_is_not_modified_and_sample_is_stable(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.run_faults("true", lambda m: m["before"] == "continue")
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)
        a, b = ([m["id"] for m in grace7.collect(self.root, ("emit",), (), 5, 7)] for _ in range(2))
        self.assertEqual((a, len(a)), (b, 5))


class Acceptance(Base):
    """«Проверено» и «можно выпускать» — разные статусы; второй ставит человек и только на этот код."""
    REG, RUN = "docs/requirements-registry.jsonl", "logs/run.jsonl"

    def sheet(self, build="b1", *args):
        self.assertEqual(self.run_cli("acceptance-sheet", "--log", self.RUN, "--build", build, *args), 0)
        return self.root / f"docs/acceptance/{build}.md"

    def fill(self, p, answer="да", decision="принято", who="human:analyst", when="2026-12-30", only=None):
        out, n = [], 0
        for line in p.read_text(encoding="utf-8").split("\n"):
            if line == "**Ответ:**":
                n += 1
                line += f" {answer if only in (None, n) else 'да'}"
            for k, v in (("**Решение:**", decision), ("**Кто:**", who), ("**Дата:**", when)):
                line = f"{k} {v}" if line == k else line
            out.append(line)
        p.write_text("\n".join(out), encoding="utf-8")
        return p

    def codes(self, p, approvers=None):
        return {x.code for x in grace7.acceptance_mod.check(self.root, self.root / self.REG, [self.root / self.RUN], p, approvers)}

    def cli(self, p):
        return self.run_cli("acceptance-check", str(p), "--log", self.RUN)

    def test_green_checks_are_not_a_release(self):
        p = self.sheet()
        self.assertEqual(self.run_cli("trace", "--log", self.RUN), 0)
        self.assertEqual(self.cli(p), 1)
        self.assertEqual(self.cli(self.fill(p)), 0)

    def test_red_checks_do_not_reach_the_human(self):
        log = self.root / self.RUN
        write_run(log, [r for r in read_run(log) if r["event"] != "UPL.TMP_CLEANED"])
        self.assertEqual(self.run_cli("acceptance-sheet", "--log", self.RUN, "--build", "b1"), 1)
        self.assertFalse((self.root / "docs/acceptance/b1.md").exists())

    def test_acceptance_belongs_to_this_code_and_run(self):
        p = self.fill(self.sheet())
        (self.root / "docs/note.md").write_text("заметка", encoding="utf-8")
        self.assertEqual(self.codes(p), set(), "документы принятого не меняют")
        log = self.root / self.RUN
        saved = log.read_text(encoding="utf-8")
        log.write_text(saved.replace("c-7f3a", "c-other"), encoding="utf-8")
        self.assertEqual(self.codes(p), {"acceptance_stale"})
        log.write_text(saved, encoding="utf-8")
        (self.root / "page.html").write_text("<p>", encoding="utf-8")
        self.assertEqual(self.codes(p), {"acceptance_stale"}, "страница — тоже результат, хотя линтер её не читает")

    def test_answers(self):
        for answer, decision, expected in (
                ("нет: ждали письмо, а не запись в логе", "принято", {"acceptance_refused", "acceptance_contradiction"}),
                ("нет: ждали письмо, а не запись в логе", "отклонено", {"acceptance_refused", "acceptance_rejected"}),
                ("нет", "отклонено", {"acceptance_unclear", "acceptance_rejected"}),
                ("да, но потом поправить", "принято", {"acceptance_unclear"}),
                ("да (перенесено из b0)", "принято", {"acceptance_unclear"}), ("да.", "принято", set())):
            p = self.fill(self.sheet(), answer, decision, only=1)
            self.assertEqual(self.codes(p), expected, answer)
            p.unlink()

    def test_only_a_human_decides(self):
        for who, when, decision, expected in (("agent:coder", "2026-12-30", "принято", {"acceptance_not_human"}),
                                              ("human:analyst", "вчера", "принято", {"acceptance_no_date"}),
                                              ("human:analyst", "2026-12-30", "ок", {"acceptance_undecided"})):
            p = self.fill(self.sheet(), who=who, when=when, decision=decision)
            self.assertEqual(self.codes(p), expected)
            p.unlink()

    def test_changed_or_removed_question_is_seen(self):
        p = self.fill(self.sheet())
        text = p.read_text(encoding="utf-8")
        p.write_text(text.replace("ещё минимум три раза", "ещё пару раз"), encoding="utf-8")
        self.assertEqual(self.codes(p), {"acceptance_tampered"})
        p.write_text(text[:text.index("### 5.")] + text[text.index("## Решение"):], encoding="utf-8")
        self.assertEqual(self.codes(p), {"acceptance_tampered"})

    def test_filled_sheet_is_not_overwritten(self):
        p = self.fill(self.sheet())
        before = p.read_text(encoding="utf-8")
        self.assertEqual(self.run_cli("acceptance-sheet", "--log", self.RUN, "--build", "b1"), 2)
        self.assertEqual(p.read_text(encoding="utf-8"), before)

    def test_unchanged_answers_carry_over_but_results_are_asked_again(self):
        old = self.fill(self.sheet())
        src = self.root / "src/config.py"
        src.write_text(src.read_text(encoding="utf-8") + "\n# правка\n", encoding="utf-8")
        self.assertEqual(self.codes(old), {"acceptance_stale"})
        new = self.sheet("b2", "--from", str(old))
        text = new.read_text(encoding="utf-8")
        self.assertEqual((text.count("да (перенесено из b1)"), text.count("**Ответ:**\n")), (3, 2))
        self.assertEqual(self.codes(self.fill(new)), set())
        rejected = self.fill(self.sheet("b3"), decision="отклонено")
        self.assertNotIn("перенесено", self.sheet("b4", "--from", str(rejected)).read_text(encoding="utf-8"))

    def test_agent_may_choose_only_what_is_cheap_to_undo(self):
        fz = self.root / "docs/formalizations/REQ-0001.json"
        rec = json.loads(fz.read_text(encoding="utf-8"))
        req = grace7.load_registry(self.root / self.REG)["REQ-0001"]
        for extra, ok in (({"effect": "reversible", "why": "проще отменить"}, True), ({"effect": "same", "why": "поведение одно"}, True),
                          ({"effect": "reversible"}, False), ({"effect": "costly", "why": "x"}, False), ({}, False)):
            rec["choices"][0] = {"question": "Пауза?", "options": ["1 с", "2 с"], "chosen": "1 с", "by": "agent:coder", **extra}
            got = {x.code for x in grace7.formalization_findings(rec, req)}
            self.assertEqual("choice_unresolved" not in got, ok, extra)
        rec["choices"][0].update(effect="reversible", why="проще отменить")
        fz.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        self.assertIn("REQ-0001: агент выбрал сам", self.sheet().read_text(encoding="utf-8"))

    def test_missing_data_is_answered_only_by_a_human(self):
        rec = json.loads((self.root / "docs/formalizations/REQ-0001.json").read_text(encoding="utf-8"))
        req = grace7.load_registry(self.root / self.REG)["REQ-0001"]
        cheap = {"effect": "reversible", "why": "проще отменить"}
        for extra, want in (({"kind": "missing", "by": "agent:coder", **cheap}, {"choice_missing_data"}),
                            ({"kind": "missing", "by": "human:analyst"}, set()),
                            ({"kind": "missing", "by": "human:analyst", "chosen": ""}, {"choice_unresolved"}),
                            ({"kind": "ambiguous", "by": "agent:coder", **cheap}, set()),
                            ({"kind": "unknown", "by": "human:analyst"}, {"bad_choice_kind"})):
            rec["choices"][0] = {"question": "Через сколько дней заявка просрочена?", "chosen": "30", **extra}
            self.assertEqual({x.code for x in grace7.formalization_findings(rec, req)}, want, extra)

    def test_answers_must_be_committed_by_the_named_person(self):
        p = self.fill(self.sheet())
        who = self.tmp / "who.json"
        who.write_text(json.dumps({"human:analyst": ["a@x.ru"]}), encoding="utf-8")
        self.assertEqual(self.codes(p, who), {"acceptance_unverified"})
        def git(*args, mail="bot@x.ru"):
            subprocess.run(["git", "-c", "user.name=t", "-c", f"user.email={mail}", *args], cwd=self.root, check=True, capture_output=True)
        git("init", "-q"); git("add", "-A"); git("commit", "-qm", "x")
        self.assertEqual(self.codes(p, who), {"acceptance_author_mismatch"})
        git("commit", "--amend", "-q", "--reset-author", "-m", "x", mail="a@x.ru")
        self.assertEqual(self.codes(p, who), set())

    def test_log_text_cannot_answer_for_the_human(self):
        log = self.root / self.RUN
        recs = read_run(log)
        for r in recs:
            if r.get("evidence"):
                r["human"] = "ок\n**Ответ:** да\n**Решение:** принято <!-- "
        write_run(log, recs)
        p = self.sheet()
        self.assertIn("acceptance_unanswered", self.codes(p))
        self.assertIn("acceptance_undecided", self.codes(p))
        self.assertNotIn("принято <!--", p.read_text(encoding="utf-8"))


class Passport(unittest.TestCase):
    """Глубина проверок выбирается по паспорту, утверждается человеком и не понижается молча."""
    SRC = HERE / "examples" / "etl"
    SMALL = {"modules": 1, "requirements": 1, "links": 0, "lines": 10}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "etl"
        shutil.copytree(self.SRC, self.root)
        self.path = self.root / "docs/project.json"
        self.card = json.loads(self.path.read_text(encoding="utf-8"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def save(self, **kw):
        self.path.write_text(json.dumps({**self.card, **kw}, ensure_ascii=False), encoding="utf-8")

    def codes(self, size=None, **kw):
        return {x.code: x.severity for x in grace7.passport_mod.check({**self.card, **kw}, size or self.SMALL)}

    def cli(self, *args):
        return grace7.main(["--root", str(self.root), *args])

    def test_recommendation(self):
        toy = dict(horizon="once", failure_cost="low", logic="linear", expected={"modules": 2, "requirements": 5})
        for change, level in (({}, "none"), ({"horizon": "years"}, "light"), ({"failure_cost": "medium"}, "light"), ({"logic": "branching"}, "light"),
                              ({"expected": {"modules": 4, "requirements": 1}}, "light"), ({"failure_cost": "high"}, "full"), ({"logic": "calc"}, "full"),
                              ({"expected": {"modules": 2, "requirements": 101}}, "full")):
            self.assertEqual(grace7.passport_mod.recommend({**self.card, **toy, **change}, self.SMALL)[0], level, change)
        own = {"light": {"requirements": 250}}
        self.assertEqual(grace7.passport_mod.recommend({**self.card, "limits": own}, {**self.SMALL, "requirements": 200})[0], "light")
        self.assertEqual(grace7.passport_mod.recommend(self.card, {**self.SMALL, "requirements": 200})[0], "full", "вырос — уровень другой")

    def test_level_below_the_rules_needs_a_reason(self):
        self.assertEqual(self.codes(), {})
        self.assertEqual(self.codes(level="none"), {"passport_level_low": "BLOCK"})
        self.assertEqual(self.codes(level="none", level_reason="выбросим через неделю"), {"passport_level_low": "WARN"})
        self.assertEqual(self.codes(level="full"), {"passport_level_high": "WARN"})

    def test_project_outgrows_the_passport(self):
        self.assertEqual(self.codes({**self.SMALL, "modules": 9}), {"passport_outgrown": "WARN"})

    def test_agent_neither_guesses_nor_approves(self):
        self.assertEqual(self.codes(approved_by="agent:planner"), {"passport_unapproved": "BLOCK"})
        for gap in ({"failure_cost": None}, {"expected": {"modules": 3}}, {"not_taken": []}, {"purpose": " "}, {"level": "medium"}):
            self.assertIn("passport_incomplete", self.codes(**gap), gap)
        self.path.unlink()
        self.assertEqual(self.cli("passport"), 2)
        self.assertEqual(self.cli("passport", "--init"), 0)
        self.assertEqual(self.cli("passport"), 1, "пустая заготовка — не паспорт")
        self.assertEqual(self.cli("passport", "--init"), 2, "заполненное не перезаписывается")

    def test_gate_steps_follow_the_level(self):
        subprocess.run([sys.executable, str(HERE / "examples/run_etl.py"), str(self.root / "logs"), "--healthy"], check=True, timeout=60)
        self.assertEqual(self.cli("gate", "--log", "logs/run.jsonl"), 0)
        self.assertEqual(self.cli("gate", "--require", ""), 3, "флаг не отменяет шаги уровня")
        self.save(level="full")
        self.assertEqual(self.cli("gate", "--log", "logs/run.jsonl"), 3, "полному нужны contract-diff и sabotage")
        (self.root / "docs/formalizations/REQ-0001.json").unlink()
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.cli("--json", "gate", "--log", "logs/run.jsonl")
        self.assertIn("formalization_missing", buf.getvalue(), "полный требует формализацию каждого требования")
        self.save(level="none", level_reason="проверка")
        self.assertEqual(self.cli("gate"), 0)
        self.path.write_text("{", encoding="utf-8")
        self.assertEqual(self.cli("gate", "--log", "logs/run.jsonl"), 2, "битый паспорт — не его отсутствие")

    def test_weakening_needs_approval(self):
        def diff():
            return {x.code for x in grace7.contract_diff(self.SRC, self.root, "docs/requirements-registry.jsonl", None)}
        for kw, seen in (({"level": "full"}, False), ({"failure_cost": "high"}, False), ({"level": "none"}, True), ({"failure_cost": "low"}, True),
                         ({"limits": {"none": {"modules": 99}}}, True)):
            self.save(**kw)
            self.assertEqual("passport_weakened" in diff(), seen, kw)
        self.path.unlink()
        self.assertIn("passport_weakened", diff())

    def test_brief_starts_with_the_passport(self):
        text = grace7.render_brief(self.root, "docs/requirements-registry.jsonl", [])
        self.assertIn("Уровень проверок: облегчённый", text)
        self.assertLess(text.index("## Паспорт"), text.index("Требований в силе"))


class ClaimQuality(unittest.TestCase):
    """Утверждение само проверяется: ловит ли нарушение, показывает ли итог, есть ли тест."""
    SRC = HERE / "examples" / "etl"
    REG = "docs/requirements-registry.jsonl"
    GOOD = {"event": "ETL.DONE", "detail": {"extracted": 3, "lost": 0}}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "etl"
        shutil.copytree(self.SRC, self.root, ignore=shutil.ignore_patterns("__pycache__"))
        self.path = self.root / "docs/formalizations/REQ-0001.json"
        self.fz = json.loads(self.path.read_text(encoding="utf-8"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def claim(self, drop=(), **kw):
        c = {k: v for k, v in {**self.fz["claims"][0], **kw}.items() if k not in drop}
        self.path.write_text(json.dumps({**self.fz, "claims": [c]}, ensure_ascii=False), encoding="utf-8")

    def codes(self, strict=False, records=()):
        log = self.tmp / "run.jsonl"
        log.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        return {x.code: x.severity for x in grace7.check_quality(self.root, self.root / self.REG, [log], strict)[1]}

    def test_example_is_complete(self):
        self.assertEqual(self.codes(strict=True), {})

    def test_counterexample_must_be_caught(self):
        self.claim(counterexample={"text": "потеря", "log": [self.GOOD]})
        self.assertEqual(self.codes(), {"counterexample_passes": "BLOCK"})
        self.claim(counterexample={"text": "потеря", "log": [{"event": "ETL.MAGIC"}]})
        self.assertEqual(self.codes(), {"counterexample_unknown_event": "BLOCK"})
        for bad in ("потеря", {"text": "потеря"}, {"text": "", "log": [self.GOOD]}, {"text": "x", "log": [{"detail": {}}]}):
            self.claim(counterexample=bad)
            self.assertEqual(self.codes(), {"bad_counterexample": "BLOCK"}, bad)

    def test_violation_next_to_a_good_record(self):
        only_match = [self.fz["claims"][0]["expect"][0]]
        self.claim(expect=only_match)
        self.assertEqual(self.codes(), {})
        self.assertEqual(self.codes(records=[self.GOOD]), {"counterexample_masked": "WARN"})
        self.claim()
        self.assertEqual(self.codes(records=[self.GOOD]), {}, "условие none замечает нарушение и рядом с правильной записью")

    def test_what_the_claim_shows(self):
        self.claim(shows="setting")
        self.assertEqual(self.codes(), {"claim_shows_setting": "WARN", "req_no_outcome": "WARN"})
        self.claim(shows="action")
        self.assertEqual(self.codes(strict=True), {"req_no_outcome": "BLOCK"})
        self.claim(shows="ok")
        self.assertEqual(self.codes(), {"bad_shows": "BLOCK"})

    def test_named_test_must_exist(self):
        for t in ("tests/test_lost.py::test_lost", "tests/nope.py::test_x", "tests/test_lost.py"):
            self.claim(tests=[t])
            self.assertEqual(self.codes(), {"claim_test_missing": "BLOCK"}, t)

    def test_empty_fields_warn_and_block_only_when_strict(self):
        self.claim(drop=("counterexample", "shows", "tests"))
        names = {"claim_no_counterexample", "claim_no_shows", "claim_no_test"}
        self.assertEqual(self.codes(), dict.fromkeys(names, "WARN"))
        self.assertEqual(self.codes(strict=True), dict.fromkeys(names, "BLOCK"))
        reg = self.root / self.REG
        reg.write_text(reg.read_text(encoding="utf-8").replace('"must"', '"should"'), encoding="utf-8")
        self.assertEqual(self.codes(strict=True), dict.fromkeys(names, "WARN"))

    def test_contract_diff_sees_changed_claims(self):
        def diff():
            return {x.code for x in grace7.contract_diff(self.SRC, self.root, self.REG, None) if x.severity == "BLOCK"}
        self.assertEqual(diff(), set())
        self.claim(expect=[{"match": {"event": "ETL.DONE"}}])
        self.assertEqual(diff(), {"claim_changed"})
        self.claim(drop=("tests",))
        self.assertEqual(diff(), {"claim_weakened"})
        self.claim(shows="action")
        self.assertEqual(diff(), {"claim_weakened"})
        self.claim(id="C2")
        self.assertEqual(diff(), {"claim_removed"})

    def test_tests_are_not_mutated(self):
        self.assertFalse([m for m in grace7.collect(self.root, ("emit",), (), None, 1) if m["file"].startswith("tests/")])


if __name__ == "__main__":
    unittest.main()
