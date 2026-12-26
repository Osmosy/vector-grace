# <module-contract id="M-G7-TRACING" version="1.0.0" role="lib">
#   <purpose>Связывает требование, модуль и доказательство; считает допущения и ряды по логу</purpose>
#   <depends>M-G7-CLAIMS M-G7-CORE M-G7-HEADERS M-G7-JUDGES M-G7-LOGS M-G7-REGISTRY M-G7-ROLLUP M-G7-TREND</depends>
#   <export>check_trends</export>
#   <export>live_trends</export>
#   <export>trace</export>
#   <export>assumptions</export>
#   <export>formalizability</export>
#   <export>formalizability_line</export>
#   <export>kpi_row</export>
#   <export>kpi_append</export>
#   <export>render_trace_md</export>
# </module-contract>
"""Связывает требование, модуль и доказательство; считает допущения и ряды по логу."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from . import rollup as rollup_mod
from . import trend as trend_mod
from .claims import _get, claim_findings, evaluate_claims, match_record
from .core import DEAD_STATUSES, ERROR_LEVELS, Finding, LIVE_STATUSES, Module, OBLIGATION_KINDS, SUBSTRATES, _short
from .headers import scan
from .judges import judge_findings, judge_rejects, load_judges
from .logs import iter_log, log_losses, read_log, ref_findings
from .registry import (
    FORMALIZATIONS_REL, TIERS, evidence_tier, formalization_findings, load_formalizations, load_registry,
    semantic_findings,
)


def check_trends(root: Path, registry: Path, logs: list[Path], now: datetime | None = None,
                 archive: Path | None = None) -> tuple[list[dict], list[Finding]]:
    """Условия на ряд из формализаций требований в силе — по логу за всё время, а не за один прогон.

    Лог читается за один проход, в памяти остаются только снимки. archive — свёртка закрытых
    суток (`rollup`): за эти сутки ряд берётся из неё."""
    reqs = load_registry(registry)
    f, todo = [], []
    for rid, fz in sorted(load_formalizations(root).items()):
        if "trends" not in fz:
            continue
        req = reqs.get(rid)
        bad = [x for x in formalization_findings(fz, req if req and req.get("status") in LIVE_STATUSES else None) if x.severity == "BLOCK"]
        f += bad
        if not any(x.code in ("bad_trend", "formalization_orphan") for x in bad):
            todo += [(rid, t) for t in fz["trends"]]
    if not todo:
        return [], f
    points: list[list] = [[] for _ in todo]
    invalid = [0] * len(todo)
    for lp in logs:
        for n, rec in iter_log(lp):
            if rec is None:
                f.append(Finding("BLOCK", "log_broken_line", f"{lp.name}:{n}", "строка не разбирается: снимок мог потеряться"))
                continue
            for i, (_, t) in enumerate(todo):
                if match_record(rec, t["match"]):
                    p = trend_mod.point(rec, t, _get)
                    if p is None:
                        invalid[i] += 1
                    else:
                        points[i].append(p)
    days = rollup_mod.load(archive) if archive else {}
    rows = []
    for i, (rid, t) in enumerate(todo):
        cells, found = rollup_mod.cells_for(days, t)
        series, more = trend_mod.evaluate(t, points[i], invalid[i], now, cells, set(days))
        f += [Finding(sev, code, f"{rid}#{t['id']}", f"{_short(t['text'], 60)} — {msg}") for sev, code, msg in found + more]
        rows.append({"req": rid, "trend": t["id"], "text": t["text"], "max": t["max"], "window": t["window"],
                     "series": [{**x, "start": x["start"].isoformat()} for x in series]})
    return rows, f


def live_trends(root: Path, registry: Path) -> list[dict]:
    reqs = load_registry(registry)
    return [t for rid, fz in sorted(load_formalizations(root).items()) if reqs.get(rid, {}).get("status") in LIVE_STATUSES
            and "trends" in fz and not trend_mod.problems(fz["trends"]) for t in fz["trends"]]


def trace(root: Path, registry: Path, logs: list[Path], build: str | None = None,
          min_substrate: str | None = None, require_formalization: bool = False,
          min_confidence: float = 0.0, review_logs: list[Path] | None = None,
          judges: dict | None = None) -> tuple[list[dict], list[Finding]]:
    modules, findings, _ = scan(root)
    reqs = load_registry(registry)
    live = {rid: r for rid, r in reqs.items()
            if r.get("kind", "requirement") in OBLIGATION_KINDS and r.get("status") in LIVE_STATUSES}
    by_req: dict[str, list[Module]] = {}
    for m in modules:
        for r in m.req:
            by_req.setdefault(r, []).append(m)
            if r not in reqs:
                findings.append(Finding("BLOCK", "header_req_unknown", m.path, f"{m.id}: {r} нет в реестре"))
            elif reqs[r].get("status") in DEAD_STATUSES:
                findings.append(Finding("BLOCK", "header_req_dead", m.path,
                                        f"{m.id}: {r} в статусе {reqs[r]['status']} — код держит отменённое требование"))
    evidence: dict[str, list[dict]] = {}
    sem_rejected: dict[str, list[str]] = {}
    stale: dict[str, int] = {}
    weak: dict[str, int] = {}
    floor = SUBSTRATES.get(min_substrate, 0) if min_substrate else None
    seen_events: set[tuple[str, str]] = set()
    records: list[dict] = []  # все записи этой сборки и субстрата — по ним сверяются ожидаемые данные
    claim_ev: dict[tuple[str, str], list[dict]] = {}
    judges = load_judges(root) if judges is None else judges
    review_logs = review_logs or []
    if review_logs:
        findings.extend(judge_findings(root, judges))
    sources = [(lp, False) for lp in logs] + [(lp, True) for lp in review_logs]
    for lp, is_review in sources:
        for _, rec in iter_log(lp):
            if rec is None:
                continue
            if is_review:
                if not isinstance(rec.get("semantic"), dict):
                    findings.append(Finding("WARN", "non_semantic_in_review_log", lp.name,
                                            "в логе ревью только семантические вердикты; запись пропущена"))
                    continue
            else:
                seen_events.add((rec.get("module"), rec.get("event")))
                if (build is None or rec.get("build") == build) and \
                        (floor is None or SUBSTRATES.get(rec.get("substrate", "synthetic"), 0) >= floor):
                    records.append(rec)
            if rec.get("evidence") is True:
                for r in rec.get("req") or []:
                    if build is not None and rec.get("build") != build:
                        stale[r] = stale.get(r, 0) + 1  # доказательство не этой сборки не засчитывается
                        continue
                    if floor is not None and SUBSTRATES.get(rec.get("substrate", "synthetic"), 0) < floor:
                        weak[r] = weak.get(r, 0) + 1  # доказательство со слабого субстрата не засчитывается
                        continue
                    sem = rec.get("semantic")
                    if sem is not None:
                        bad = semantic_findings(sem, f"{lp.name}:{r}")
                        if not is_review:
                            findings.append(Finding("WARN", "semantic_in_run_log", f"{lp.name}:{r}",
                                                    "семантический вердикт в логе прогона не засчитывается: его мог написать код исполнителя; "
                                                    "вердикты — в отдельном логе ревью (--review-log)"))
                        why = ("вердикт в логе прогона, а не в логе ревью" if not is_review else
                               "некорректный вердикт" if bad else
                               f"вердикт {sem['verdict']}" if sem["verdict"] != "holds" else
                               judge_rejects(sem, judges, min_confidence))
                        findings.extend(x for x in bad if x.code == "semantic_self_judged")
                        if why:
                            sem_rejected.setdefault(r, []).append(why)
                            continue
                    evidence.setdefault(r, []).append(rec)
                    for c in rec.get("claims") or []:
                        claim_ev.setdefault((r, c), []).append(rec)
                    if not rec.get("detail") and not rec.get("proof") and sem is None:
                        findings.append(Finding("WARN", "evidence_thin", r,
                                                f"доказательство {rec.get('event')} без detail: проверить, что оно говорит не меньше, чем кажется"))
    losses, _ = log_losses(logs)
    lost = "; ".join(f"{w}: {msg}" for _, w, msg in losses[:3]) + (f" и ещё {len(losses) - 3}" if len(losses) > 3 else "")
    for code, w, msg in losses:
        findings.append(Finding("BLOCK", code, w, msg))
    forms = load_formalizations(root)
    for lp in [*logs, *review_logs]:
        for _, rec in read_log(lp)[0]:
            findings.extend(ref_findings(rec, f"{lp.name}:{rec.get('event')}", reqs, forms))
    for rid, fz in forms.items():
        findings.extend(formalization_findings(fz, live.get(rid)))
        findings.extend(claim_findings(fz))
    rows = []
    for rid in sorted(live):
        r = live[rid]
        mods = by_req.get(rid, [])
        ev = evidence.get(rid, [])
        fz = forms.get(rid)
        tier = fz.get("tier") if fz and fz.get("tier") in TIERS else None
        low_tier = []
        if tier:
            low_tier = [x for x in ev if TIERS[evidence_tier(x)] < TIERS[tier]]
            ev = [x for x in ev if TIERS[evidence_tier(x)] >= TIERS[tier]]
        elif require_formalization:
            findings.append(Finding("BLOCK", "formalization_missing", rid,
                                    f"нет {FORMALIZATIONS_REL}/{rid}.json: прочтение требования не записано и не одобрено"))
        # порядок — по времени, при равенстве по seq: иначе «последняя» запись выбирается случаем
        last = max(ev, key=lambda x: (x.get("ts", ""), x.get("seq", 0) if isinstance(x.get("seq"), int) else 0)) if ev else None
        state = "ok"
        claim_rows = []
        has_claims = bool(fz and isinstance(fz.get("claims"), list) and fz["claims"]
                          and not any(x.severity == "BLOCK" for x in claim_findings(fz)))
        if has_claims and logs:
            claim_rows = evaluate_claims(rid, fz, records, claim_ev, lost)
        if not mods:
            state = "нет модуля"
            findings.append(Finding("BLOCK", "req_no_module", rid,
                                    f"требование в силе, но ни одна шапка не ссылается на него: «{_short(r.get('raw_text', ''))}»"))
        elif has_claims and logs:
            open_ = [c for c in claim_rows if not c["ok"]]
            if open_:
                state = "утверждения не закрыты: " + ", ".join(c["id"] for c in open_)
                for c in open_:
                    findings.append(Finding("BLOCK", "claim_open", f"{rid}#{c['id']}",
                                            f"[{c['check']}] {_short(c['text'], 70)} — {c['why']}"))
        elif logs and not ev and low_tier:
            state = f"доказательство ниже уровня {tier}"
            findings.append(Finding("BLOCK", "req_evidence_tier", rid,
                                    f"есть доказательства уровня {', '.join(sorted({evidence_tier(x) for x in low_tier}))}, "
                                    f"а формализация требует {tier}"))
        elif logs and not ev and sem_rejected.get(rid):
            state = "семантический вердикт не засчитан"
            findings.append(Finding("BLOCK", "req_semantic_not_holds", rid, "; ".join(sorted(set(sem_rejected[rid])))))
        elif logs and not ev and weak.get(rid):
            state = "доказательство слабого субстрата"
            findings.append(Finding("BLOCK", "req_evidence_substrate", rid,
                                    f"доказательства есть ({weak[rid]}), но ниже субстрата {min_substrate}"))
        elif logs and not ev and stale.get(rid):
            state = "доказательство устарело"
            findings.append(Finding("BLOCK", "req_evidence_stale", rid,
                                    f"доказательства есть ({stale[rid]}), но не из сборки {build}: прогони сценарий на текущем коде"))
        elif logs and not ev:
            state = "нет доказательства"
            findings.append(Finding("BLOCK", "req_no_evidence", rid,
                                    f"есть в {', '.join(m.id for m in mods)}, но в логе нет записи evidence: «{_short(r.get('raw_text', ''))}»"))
        elif last and last.get("level") in ERROR_LEVELS:
            state = "доказательство с ошибкой"
            findings.append(Finding("BLOCK", "req_evidence_error", rid, f"последняя запись-доказательство уровня {last['level']}"))
        if logs:
            for m in mods:
                for c in m.log_codes:
                    if (m.id, c) not in seen_events:
                        findings.append(Finding("WARN", "event_never_seen", m.path,
                                                f"{m.id}: событие {c} ни разу не встретилось в логе прогона"))
        if state == "ok" and r.get("status") == "assumed":
            state = "ok (допущено)"
        rows.append({"req": rid, "strength": r.get("strength", ""), "text": r.get("raw_text", ""),
                     "status": r.get("status", ""), "modules": [m.id for m in mods], "evidence": len(ev),
                     "kinds": sorted({"proof:" + x["proof"]["tool"] if isinstance(x.get("proof"), dict)
                                      else "semantic:" + x["semantic"]["judge"] if isinstance(x.get("semantic"), dict)
                                      else "log" for x in ev}),
                     "substrates": sorted({x.get("substrate", "synthetic") for x in ev}),
                     "tier": tier or "—", "not_covered": (fz or {}).get("not_covered") or [],
                     "formalization": (fz or {}).get("_path", ""), "claims": claim_rows,
                     "claims_declared": [{"id": c.get("id"), "check": c.get("check")} for c in (fz or {}).get("claims") or []
                                         if isinstance(c, dict)],
                     "last_human": (last or {}).get("human", ""), "state": state})
    uniq, seen = [], set()
    for x in findings:  # event_never_seen и evidence_thin повторяются
        key = (x.code, x.where, x.message)
        if key not in seen:
            seen.add(key)
            uniq.append(x)
    return rows, uniq


def assumptions(root: Path, registry: Path, logs: list[Path]) -> list[dict]:
    """Всё, что принято без проверки: аналог аксиом, которые Rattle печатает в вердикте.

    Одно ложное допущение обнуляет доказательства, которые на него опираются, поэтому
    список печатается целиком при каждом trace, а не прячется в шапках.
    """
    out = []
    for rid, r in sorted(load_registry(registry).items()):
        if r.get("status") == "assumed":
            out.append({"kind": "требование-допущение", "where": rid, "text": r.get("raw_text", "")})
    for m in scan(root)[0]:
        for a in m.assumes:
            out.append({"kind": "допущение модуля", "where": f"{m.id} ({m.path})", "text": a})
    live = {rid for rid, r in load_registry(registry).items() if r.get("status") in LIVE_STATUSES}
    for rid, fz in sorted(load_formalizations(root).items()):
        for t in fz.get("trends") or [] if rid in live and isinstance(fz.get("trends"), list) else []:
            if isinstance(t, dict):
                out.append({"kind": "подтверждено только на время прогона", "where": f"{rid}#{t.get('id')}",
                            "text": f"{t.get('text', '')} — дальше следит `trend` по расписанию"})
    seen = set()
    for lp in logs:
        for _, rec in iter_log(lp):
            pr = rec.get("proof") if rec else None
            if isinstance(pr, dict):
                for field_, label in (("axioms", "аксиома"), ("assumptions", "допущение"),
                                      ("trusted_base", "доверенная база"), ("not_covered", "не покрыто")):
                    for ax in pr.get(field_) or []:
                        key = (pr.get("tool"), field_, str(ax))
                        if key not in seen:
                            seen.add(key)
                            out.append({"kind": f"{label} доказательства ({pr.get('tool')})",
                                        "where": ", ".join(rec.get("req") or []), "text": str(ax)})
    return out


MECHANICAL_CHECKS = ("test", "inline", "proof")
STRENGTHS = ("must", "should", "may")


def formalizability(rows: list[dict]) -> dict:
    """Доля утверждений, проверяемых механически, — всего и по силе требования.

    Важно, какая половина формализуется: простые утверждения (файл удалён, повторов ≥ 3)
    формализуются легче, чем смысл бизнес-правила. Поэтому доля считается и отдельно
    для must-требований: «механически 50% всего» при 20% в must — другая картина."""
    def count(claims):
        mech = sum(1 for c in claims if c.get("check") in MECHANICAL_CHECKS)
        return {"claims": len(claims), "mechanical": mech, "review": len(claims) - mech,
                "share": mech / len(claims) if claims else 0.0}
    decl = [c for r in rows for c in r.get("claims_declared") or []]
    out = count(decl)
    out["by_strength"] = {s: count([c for r in rows if r.get("strength") == s for c in r.get("claims_declared") or []])
                          for s in STRENGTHS}
    out["by_strength"] = {s: v for s, v in out["by_strength"].items() if v["claims"]}
    return out


def formalizability_line(fm: dict) -> str:
    parts = [f"{s}: {v['share']:.0%} из {v['claims']}" for s, v in fm["by_strength"].items()]
    return ("по силе требования — " + "; ".join(parts)) if parts else ""


def kpi_row(rows: list[dict], findings: list[Finding], build: str | None, now: datetime) -> dict:
    """Сколько требований в силе доказано. По одному логу это не посчитать: знаменатель — из реестра."""
    def count(rs):
        return {"total": len(rs), "closed": sum(r["state"].startswith("ok") for r in rs)}
    groups = {s: count([r for r in rows if (r.get("strength") or "none") == s]) for s in (*STRENGTHS, "none")}
    return {"ts": now.isoformat(timespec="seconds"), "build": build, **count(rows),
            "by_strength": {s: c for s, c in groups.items() if c["total"]},
            "blocking": sum(f.severity == "BLOCK" for f in findings)}


def kpi_append(path: Path, row: dict) -> str:
    """Дописывает строку истории и возвращает сравнение с прошлой. Битая история — ValueError, а не затирание."""
    old = [json.loads(x) for x in path.read_text(encoding="utf-8").split("\n") if x.strip()] if path.is_file() else []
    prev = old[-1] if old else None
    if any(not isinstance(x, dict) or "by_strength" not in x for x in old):
        raise ValueError("строка не похожа на историю KPI")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    def show(name, c, p):
        was = f", было {p['closed']}/{p['total']}" if p and (p["closed"], p["total"]) != (c["closed"], c["total"]) else ""
        return f"{name} {c['closed']}/{c['total']} ({c['closed'] / c['total']:.0%}{was})" if c["total"] else f"{name} 0/0"
    return "; ".join([show("всего", row, prev)] + [show(s, c, (prev or {"by_strength": {}})["by_strength"].get(s))
                                                   for s, c in row["by_strength"].items()])


def render_trace_md(rows: list[dict], logs: list[Path], assumed: list[dict] | None = None) -> str:
    ok = sum(r["state"].startswith("ok") for r in rows)
    out = ["# Трассировка требований", "",
           f"Требований в силе: {len(rows)}; закрыто: {ok}; логи: {', '.join(p.name for p in logs) or 'не заданы'}.", "",
           "✓ значит: требование закрыто доказательством указанного уровня и только в пределах своей формализации. "
           "Это не «проверено» вообще: что не покрыто — в последней колонке.", "",
           "| Требование | Сила | Текст | Уровень | Модули | Доказательств | Последнее (human) | Состояние | Не покрыто |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = "✓" if r["state"].startswith("ok") else "✗"
        nc = "; ".join(r["not_covered"]) if r["not_covered"] else ("формализации нет" if r["tier"] == "—" else "—")
        out.append(f"| {r['req']} | {r['strength']} | {_short(r['text'], 70)} | {r['tier']} | {', '.join(r['modules']) or '—'} | "
                   f"{r['evidence']} ({', '.join(r['kinds']) or '—'}) | {_short(r['last_human'], 60) or '—'} | {mark} {r['state']} | {_short(nc, 80)} |")
    fm = formalizability(rows)
    if fm["claims"]:
        out += ["", "## Утверждения", "",
                f"Утверждений: {fm['claims']}; проверяются тестом, в коде или доказательством: {fm['mechanical']} "
                f"({fm['share']:.0%}), точечным ревью: {fm['review']}. Это мера формализуемости требований проекта"
                + (f"; {formalizability_line(fm)}" if formalizability_line(fm) else "") + ". "
                "Важно, какая доля формализована: в must-требованиях она говорит о риске больше, чем общая.", "",
                "| Утверждение | Проверка | Текст | Состояние |", "|---|---|---|---|"]
        for r in rows:
            for c in r["claims"]:
                out.append(f"| {r['req']}#{c['id']} | {c['check']} | {_short(c['text'], 80)} | "
                           f"{'✓' if c['ok'] else '✗ ' + _short(c['why'], 90)} |")
    out += ["", "## Допущения", "",
            "Принято без проверки. Одно ложное допущение обнуляет доказательства, которые на него опираются: прочитай каждое.", ""]
    if assumed:
        out += [f"- **{a['kind']}**, {a['where']}: {a['text']}" for a in assumed]
    else:
        out.append("Нет.")
    return "\n".join(out) + "\n"
