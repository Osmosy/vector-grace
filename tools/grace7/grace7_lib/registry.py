# <module-contract id="M-G7-REGISTRY" version="1.0.0" role="lib">
#   <purpose>Читает реестр требований и формализации, проверяет их пригодность</purpose>
#   <depends>M-G7-CORE M-G7-TREND</depends>
#   <export>load_registry</export>
#   <export>evidence_tier</export>
#   <export>semantic_findings</export>
#   <export>load_formalizations</export>
#   <export>formalization_findings</export>
# </module-contract>
"""Читает реестр требований и формализации, проверяет их пригодность."""
from __future__ import annotations

import json
from pathlib import Path

from . import trend as trend_mod
from .core import AGENT_RE, Finding, HUMAN_RE, text_sha256


def load_registry(path: Path) -> dict[str, dict]:
    """Последняя ревизия каждого требования из docs/requirements-registry.jsonl (формат registry/)."""
    latest: dict[str, dict] = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        rid = rec.get("req_id")
        if not rid:
            continue
        if rid not in latest or rec.get("rev", 0) >= latest[rid].get("rev", 0):
            latest[rid] = rec
    return latest


TIERS = {"semantic": 0, "algorithmic": 1, "formal": 2}
SEMANTIC_VERDICTS = ("holds", "violated", "unclear")
# что меняет выбор прочтения: same — поведение одинаково; reversible — отменить легко, человек увидит на приёмке.
# Всё остальное, в том числе неуказанное, решает человек до кода.
AGENT_EFFECTS = ("same", "reversible")
CHOICE_KINDS = ("ambiguous", "missing")  # текст допускает два прочтения | в тексте нет нужных данных
FORMALIZATIONS_REL = "docs/formalizations"


def evidence_tier(rec: dict) -> str:
    if isinstance(rec.get("proof"), dict):
        return "formal"
    if isinstance(rec.get("semantic"), dict):
        return "semantic"
    return "algorithmic"


def semantic_findings(sem, where: str) -> list[Finding]:
    """Семантический вердикт ИИ: судья — не исполнитель, есть хэш пакета глобального контекста."""
    if not isinstance(sem, dict):
        return [Finding("BLOCK", "bad_semantic", where, "semantic — объект {judge, executor, context_sha256, verdict, confidence}")]
    f = []
    for k in ("judge", "executor", "context_sha256"):
        if not isinstance(sem.get(k), str) or not sem[k].strip():
            f.append(Finding("BLOCK", "bad_semantic", where, f"semantic.{k} — непустая строка"))
    if sem.get("verdict") not in SEMANTIC_VERDICTS:
        f.append(Finding("BLOCK", "bad_semantic", where, f"semantic.verdict вне {SEMANTIC_VERDICTS}"))
    c = sem.get("confidence")
    if not isinstance(c, (int, float)) or isinstance(c, bool) or not 0 <= c <= 1:
        f.append(Finding("BLOCK", "bad_semantic", where, "semantic.confidence — число 0..1"))
    if sem.get("judge") and sem.get("judge") == sem.get("executor"):
        f.append(Finding("BLOCK", "semantic_self_judged", where, f"{sem['judge']} судит свою же работу"))
    return f


def load_formalizations(root: Path, rel: str = FORMALIZATIONS_REL) -> dict[str, dict]:
    d = root / rel
    out = {}
    if d.is_dir():
        for f in sorted(d.glob("REQ-*.json")):
            rec = json.loads(f.read_text(encoding="utf-8"))
            rec["_path"] = f.relative_to(root).as_posix()
            out[rec.get("req", f.stem)] = rec
    return out


def formalization_findings(fz: dict, req: dict | None) -> list[Finding]:
    """Формализация — записанный выбор прочтения: неоднозначности, решения человека, уровень, что не покрыто."""
    where = fz.get("_path", fz.get("req", "?"))
    f = []
    if req is None:
        return [Finding("BLOCK", "formalization_orphan", where, f"{fz.get('req')} нет среди требований в силе")]
    if fz.get("req_text_sha256") != text_sha256(req.get("raw_text", "")):
        f.append(Finding("BLOCK", "formalization_stale", where,
                         f"текст {fz.get('req')} изменился после формализации: выбор прочтения надо сделать заново"))
    if fz.get("tier") not in TIERS:
        f.append(Finding("BLOCK", "bad_tier", where, f"tier вне {list(TIERS)}"))
    if not str(fz.get("statement", "")).strip():
        f.append(Finding("BLOCK", "no_statement", where, "нет statement — проверяемой формулировки"))
    if not HUMAN_RE.match(str(fz.get("approved_by", ""))):
        f.append(Finding("BLOCK", "formalization_unapproved", where, "approved_by не human:… — прочтение не одобрено человеком"))
    choices = fz.get("choices")
    if not isinstance(choices, list) or not choices:
        f.append(Finding("BLOCK", "no_choices", where,
                         "нет ни одной записанной неоднозначности; если их правда нет — запиши это выбором словами"))
    else:
        for i, c in enumerate(choices, 1):
            if not str(c.get("question", "")).strip() or not str(c.get("chosen", "")).strip():
                f.append(Finding("BLOCK", "choice_unresolved", where, f"выбор {i}: нет вопроса или ответа"))
            elif c.get("kind", "ambiguous") not in CHOICE_KINDS:
                f.append(Finding("BLOCK", "bad_choice_kind", where, f"выбор {i}: kind вне {CHOICE_KINDS}"))
            elif c.get("kind") == "missing" and not HUMAN_RE.match(str(c.get("by", ""))):
                f.append(Finding("BLOCK", "choice_missing_data", where, f"выбор {i}: в требовании нет этих данных, ответить может только человек; "
                                 "effect здесь не помогает: агент не выбирает прочтение, а придумывает требование"))
            elif AGENT_RE.match(str(c.get("by", ""))) and c.get("effect") in AGENT_EFFECTS:
                if not str(c.get("why", "")).strip():
                    f.append(Finding("BLOCK", "choice_unresolved", where, f"выбор {i}: агент выбрал сам, но не написал why"))
            elif not HUMAN_RE.match(str(c.get("by", ""))):
                f.append(Finding("BLOCK", "choice_unresolved", where, f"выбор {i} сделал не человек ({c.get('by') or 'никто'}); агенту можно, "
                                 f"только если effect — {' или '.join(AGENT_EFFECTS)}"))
    nc = fz.get("not_covered")
    if not (isinstance(nc, list) and nc and all(isinstance(x, str) and x.strip() for x in nc)):
        f.append(Finding("BLOCK", "not_covered_undeclared", where, "not_covered пуст: что формализация НЕ покрывает, пишется явно"))
    if "trends" in fz:
        f += [Finding("BLOCK", "bad_trend", f"{where}#{tid}", msg) for tid, msg in trend_mod.problems(fz["trends"])]
    return f
