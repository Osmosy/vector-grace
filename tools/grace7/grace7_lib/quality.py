# <module-contract id="M-G7-QUALITY" version="1.0.0" role="lib">
#   <purpose>Проверяет сами утверждения: ловят ли они нарушение, показывают ли итог, есть ли тест на нарушение</purpose>
#   <depends>M-G7-CLAIMS M-G7-CORE M-G7-HEADERS M-G7-LOGS M-G7-REGISTRY</depends>
#   <export>check_quality</export>
# </module-contract>
"""Качество утверждений. trace отвечает «утверждение закрыто», а здесь — «стоит ли это чего-нибудь».

Три поля утверждения:
  counterexample — {"text": что увидим при нарушении, "log": [записи такого прогона]}. Это не
      комментарий: записи прогоняются через expect, и он обязан на них не сойтись;
  shows — outcome (итог для пользователя), action (действие агента) или setting (число из
      настройки, а не измеренное). В замере fault-catching доказательства промахивались как раз на setting;
  tests — ["путь::имя"], тесты, которые пытаются нарушить утверждение.
"""
from __future__ import annotations

import re
from pathlib import Path

from .claims import claim_findings, expect_holds
from .core import Finding, LIVE_STATUSES, OBLIGATION_KINDS
from .headers import scan
from .logs import iter_log
from .registry import load_formalizations, load_registry

SHOWS = {"outcome": "итог для пользователя", "action": "действие агента", "setting": "число из настройки"}


def _counterexample(c: dict, where: str, sev: str, events: set[str], records: list[dict]) -> list[Finding]:
    ce, mechanical = c.get("counterexample"), c.get("check") in ("test", "inline")
    if ce is None:
        return [Finding(sev, "claim_no_counterexample", where, "нет counterexample: что увидим, если утверждение нарушено?")]
    if not isinstance(ce, dict) or not str(ce.get("text", "")).strip():
        return [Finding("BLOCK", "bad_counterexample", where, "counterexample — {text, log: [записи]}")]
    if not mechanical:
        return []  # ревью и доказательство по логу не проверить: достаточно слов
    log = ce.get("log")
    if not isinstance(log, list) or not log or not all(isinstance(r, dict) and isinstance(r.get("event"), str) for r in log):
        return [Finding("BLOCK", "bad_counterexample", where, "log — непустой список записей нарушенного прогона, у каждой event")]
    unknown = sorted({r["event"] for r in log} - events)
    if events and unknown:
        return [Finding("BLOCK", "counterexample_unknown_event", where, f"{', '.join(unknown)} не объявлен ни в одной шапке: такой записи код не сделает")]
    if expect_holds(c["expect"], log)[0]:
        return [Finding("BLOCK", "counterexample_passes", where, f"нарушение «{ce['text']}» проходит проверку: expect его не ловит")]
    if records and expect_holds(c["expect"], records)[0] and expect_holds(c["expect"], records + log)[0]:
        return [Finding("WARN", "counterexample_masked", where, "рядом с правильной записью нарушение не заметят: добавь в expect условие none")]
    return []


def _tests(c: dict, root: Path, where: str, sev: str) -> list[Finding]:
    tests = c.get("tests")
    if not tests:
        return [Finding(sev, "claim_no_test", where, "нет tests: ни один тест не пытается нарушить утверждение")]
    out = []
    for t in tests if isinstance(tests, list) else [tests]:
        path, _, name = str(t).partition("::")
        file = root / path
        if not name or not file.is_file() or not re.search(rf"(?<!\w){re.escape(name)}(?![\w.])", file.read_text(encoding="utf-8")):
            out.append(Finding("BLOCK", "claim_test_missing", where, f"теста {t} нет; вид записи — tests/test_x.py::test_name"))
    return out


def check_quality(root: Path, registry: Path, logs: list[Path], strict: bool = False) -> tuple[dict, list[Finding]]:
    """strict — для полного уровня паспорта: у обязательных требований пустые поля становятся блоком."""
    reqs = load_registry(registry)
    events = {e for m in scan(root)[0] for e in m.log_codes}
    records = [r for lp in logs for _, r in iter_log(lp) if r]
    f: list[Finding] = []
    stat = {"requirements": 0, "with_counterexample": 0, "with_outcome": 0, "with_test": 0}
    for rid, fz in sorted(load_formalizations(root).items()):
        r = reqs.get(rid, {})
        if r.get("status") not in LIVE_STATUSES or r.get("kind", "requirement") not in OBLIGATION_KINDS or not fz.get("claims"):
            continue
        if any(x.severity == "BLOCK" for x in claim_findings(fz)):
            continue  # граф сломан — об этом говорит trace
        sev = "BLOCK" if strict and r.get("strength") not in ("should", "may") else "WARN"
        claims, bad = fz["claims"], {}
        for c in claims:
            where = f"{rid}#{c['id']}"
            ce = _counterexample(c, where, sev, events, records)
            tests = _tests(c, root, where, sev) if c.get("check") in ("test", "inline") else []
            bad[c["id"]] = (any(x.code != "counterexample_masked" for x in ce), bool(tests))
            f += ce + tests
            if c.get("shows") is None:
                f.append(Finding(sev, "claim_no_shows", where, f"нет shows: {', '.join(f'{k} ({v})' for k, v in SHOWS.items())}"))
            elif c["shows"] not in SHOWS:
                f.append(Finding("BLOCK", "bad_shows", where, f"shows вне {', '.join(SHOWS)}"))
            elif c["shows"] == "setting":
                f.append(Finding("WARN", "claim_shows_setting", where, "в лог идёт намерение, а не факт: измерь то, что произошло"))
        outcome = any(c.get("shows") == "outcome" for c in claims)
        if not outcome and all(c.get("shows") in SHOWS for c in claims):
            f.append(Finding(sev, "req_no_outcome", rid, "ни одно утверждение не показывает итог для пользователя — только действия и настройки"))
        stat["requirements"] += 1
        stat["with_counterexample"] += not any(a for a, _ in bad.values())
        stat["with_outcome"] += outcome
        stat["with_test"] += not any(b for _, b in bad.values())
    return stat, f
