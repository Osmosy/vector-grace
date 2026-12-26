#!/usr/bin/env python3
"""workplan — пакеты работ поверх реестра требований GRACE: проверка, готовность из trace, журнал факта.

Наша реализация по мотивам эссе автора GRACE о пакетах работ. Его код закрыт; здесь
ничего из него не взято — только идея: требования раскладываются по пакетам работ,
у пакетов есть предшествование, приоритет и оценка, а время работы агентов пишется
в журнал, чтобы оценки опирались на факт, а не на ощущение.

Файлы (относительно --root):
  docs/work-packages.jsonl  — реестр пакетов; агенты предлагают, утверждает человек
  docs/work-log.jsonl       — журнал факта: одна строка на сессию агента над пакетом
  docs/resources.json       — агенты, люди с окнами, бюджет токенов (для schedule)

Команды:
  lint      — реестр пакетов: каждое живое требование ровно в одном пакете, ссылки, циклы, утверждение
  progress  — % готовности пакета из trace (закрытые утверждения), а не из отчёта агента
  fact      — план против факта: часы, сессии, токены, исходы; по пакетам и по моделям
  schedule  — сетевой график: критический путь, выравнивание по агентам и людям, выгрузки
              в XML MSPDI, Markdown с Mermaid и CSV; MS Project для этого не нужен (schedule.py)

Коды выхода как у grace7: 0 — чисто, 1 — блокирующие находки, 2 — плохой ввод, 3 — нельзя проверить.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "grace7"))
import grace7  # noqa: E402
from grace7 import Finding, EXIT_OK, EXIT_BLOCK, EXIT_BAD_INPUT, EXIT_CANNOT_RUN  # noqa: E402
sys.path.insert(0, str(HERE))
import schedule  # noqa: E402

WP_REL = "docs/work-packages.jsonl"
LOG_REL = "docs/work-log.jsonl"
REGISTRY_REL = "docs/requirements-registry.jsonl"

WP_ID_RE = re.compile(r"^WP-\d{3,}$")
# типы — как на диаграмме автора; смысл для выравнивания описан в references/work-packages-and-schedule.md
WP_TYPES = ("normal", "shared", "review", "exclusive", "blocked")
WP_STATUSES = ("proposed", "approved", "done", "cancelled")
OUTCOMES = ("done", "partial", "failed", "abandoned")


class BadInput(Exception):
    pass


def read_jsonl(path: Path, what: str) -> list[dict]:
    if not path.is_file():
        raise BadInput(f"нет файла {what}: {path}")
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            raise BadInput(f"{path.name}:{n}: не JSON ({e.msg})")
        if not isinstance(obj, dict):
            raise BadInput(f"{path.name}:{n}: строка должна быть объектом")
        obj["_line"] = n
        out.append(obj)
    return out


def live_requirements(reqs: dict[str, dict]) -> dict[str, dict]:
    return {rid: r for rid, r in reqs.items()
            if r.get("kind", "requirement") in grace7.OBLIGATION_KINDS and r.get("status") in grace7.LIVE_STATUSES}


def active(wps: list[dict]) -> list[dict]:
    return [w for w in wps if w.get("status") != "cancelled"]


# ---------------------------------------------------------------- lint

def lint(root: Path, wp_path: Path, registry: Path) -> list[Finding]:
    f: list[Finding] = []
    wps = read_jsonl(wp_path, "реестра пакетов")
    reqs = grace7.load_registry(registry)
    live = live_requirements(reqs)
    modules, _, _ = grace7.scan(root)
    known_modules = {m.id for m in modules}
    ids: dict[str, dict] = {}
    for w in wps:
        where = f"{wp_path.name}:{w['_line']}"
        wid = w.get("wp_id")
        if not isinstance(wid, str) or not WP_ID_RE.match(wid):
            f.append(Finding("BLOCK", "wp_bad_id", where, f"wp_id «{wid}» — нужен вид WP-001"))
            continue
        if wid in ids:
            f.append(Finding("BLOCK", "wp_duplicate", where, f"{wid} уже объявлен в строке {ids[wid]['_line']}"))
            continue
        ids[wid] = w
        if not str(w.get("title", "")).strip():
            f.append(Finding("BLOCK", "wp_no_title", wid, "пустое title"))
        if w.get("type", "normal") not in WP_TYPES:
            f.append(Finding("BLOCK", "wp_bad_type", wid, f"type вне {WP_TYPES}"))
        st = w.get("status")
        if st not in WP_STATUSES:
            f.append(Finding("BLOCK", "wp_bad_status", wid, f"status вне {WP_STATUSES}"))
        pr = w.get("priority", 500)
        if not isinstance(pr, int) or isinstance(pr, bool) or not 0 <= pr <= 1000:
            f.append(Finding("BLOCK", "wp_bad_priority", wid, "priority — целое 0…1000 (шкала MS Project и ProjectLibre)"))
        est = w.get("estimate_h")
        if not isinstance(est, (int, float)) or isinstance(est, bool) or est <= 0:
            f.append(Finding("BLOCK", "wp_bad_estimate", wid, "estimate_h — положительное число часов"))
        tok = w.get("estimate_tokens")
        if tok is not None and (not isinstance(tok, int) or isinstance(tok, bool) or tok < 0):
            f.append(Finding("BLOCK", "wp_bad_tokens", wid, "estimate_tokens — неотрицательное целое"))
        prop = w.get("proposed_by", "")
        if not (grace7.AGENT_RE.match(str(prop)) or grace7.HUMAN_RE.match(str(prop))):
            f.append(Finding("BLOCK", "wp_bad_proposer", wid, "proposed_by — agent:… или human:…"))
        appr = w.get("approved_by")
        if st in ("approved", "done"):
            if not appr:
                f.append(Finding("BLOCK", "wp_unapproved", wid, f"статус {st} без approved_by: пакет утверждает человек"))
            elif not grace7.HUMAN_RE.match(str(appr)):
                f.append(Finding("BLOCK", "wp_agent_approved", wid,
                                 f"approved_by «{appr}» — агент не утверждает план, только предлагает"))
        for r in w.get("reqs") or []:
            if r not in reqs:
                f.append(Finding("BLOCK", "wp_req_unknown", wid, f"{r} нет в реестре требований"))
            elif reqs[r].get("status") in grace7.DEAD_STATUSES and st != "cancelled":
                f.append(Finding("BLOCK", "wp_req_dead", wid, f"{r} в статусе {reqs[r]['status']} — пакет держит отменённое"))
        for m in w.get("modules") or []:
            if known_modules and m not in known_modules:
                f.append(Finding("BLOCK", "wp_module_unknown", wid, f"модуля {m} нет ни в одной шапке"))
    if not known_modules and any(w.get("modules") for w in ids.values()):
        f.append(Finding("WARN", "wp_modules_unchecked", str(wp_path.name),
                         "в --root нет шапок модулей: ссылки пакетов на модули не проверены"))
    # предшественники и циклы
    for wid, w in ids.items():
        for p in w.get("predecessors") or []:
            if p not in ids:
                f.append(Finding("BLOCK", "wp_pred_unknown", wid, f"предшественник {p} не объявлен"))
            elif p == wid:
                f.append(Finding("BLOCK", "wp_cycle", wid, "пакет предшествует сам себе"))
            elif ids[p].get("status") == "cancelled" and w.get("status") != "cancelled":
                f.append(Finding("BLOCK", "wp_pred_cancelled", wid, f"предшественник {p} отменён — связь висит"))
    for cyc in find_cycles({k: [p for p in (v.get("predecessors") or []) if p in ids and p != k] for k, v in ids.items()}):
        f.append(Finding("BLOCK", "wp_cycle", cyc[0], "цикл предшествования: " + " → ".join(cyc + [cyc[0]])))
    # покрытие: каждое живое требование ровно в одном неотменённом пакете
    owners: dict[str, list[str]] = {}
    for w in active(list(ids.values())):
        for r in w.get("reqs") or []:
            owners.setdefault(r, []).append(w["wp_id"])
    for rid in live:
        got = owners.get(rid, [])
        if not got:
            f.append(Finding("BLOCK", "req_unassigned", rid, f"живое требование не входит ни в один пакет: «{grace7._short(live[rid].get('raw_text', ''))}»"))
        elif len(got) > 1:
            f.append(Finding("BLOCK", "req_in_many", rid, f"в нескольких пакетах: {', '.join(got)} — готовность пакетов станет двусмысленной"))
    for w in active(list(ids.values())):
        if not (w.get("reqs") or []) and w.get("type") != "review":
            f.append(Finding("WARN", "wp_no_reqs", w["wp_id"], "пакет без требований: чью работу он закрывает?"))
    return f


def find_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    """Циклы в графе предшествования (Тарьян: сильно связные компоненты размером > 1)."""
    index, low, stack, on, out, counter = {}, {}, [], set(), [], [0]

    def visit(v: str) -> None:
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in graph.get(v, []):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                out.append(sorted(comp))

    for v in sorted(graph):
        if v not in index:
            visit(v)
    return out


# ---------------------------------------------------------------- progress

def progress(root: Path, wp_path: Path, registry: Path, logs: list[Path]) -> tuple[list[dict], list[Finding]]:
    """Готовность пакета = закрытые единицы / все единицы.

    Единица — утверждение из графа формализации, если он есть, иначе требование целиком.
    Закрытость берётся из grace7 trace по логу прогона. Статус done в реестре пакетов
    без 100% по trace — блок: агент не может объявить пакет сделанным словами.
    """
    wps = active(read_jsonl(wp_path, "реестра пакетов"))
    rows_t, tf = grace7.trace(root, registry, logs)
    by_req = {r["req"]: r for r in rows_t}
    f: list[Finding] = []
    out = []
    for w in wps:
        total = closed = 0
        detail = []
        for rid in w.get("reqs") or []:
            row = by_req.get(rid)
            if row is None:
                continue  # мёртвое или чужое — это ловит lint
            if row["claims"]:
                n, k = len(row["claims"]), sum(1 for c in row["claims"] if c["ok"])
            else:
                n, k = 1, 1 if row["state"].startswith("ok") else 0
            total += n
            closed += k
            detail.append(f"{rid} {k}/{n}")
        # пакет без требований (ревью) по trace не измерить: «—», а не выдуманный 0%
        pct = round(100 * closed / total) if total else (100 if w.get("status") == "done" else None)
        if w.get("status") == "done" and total and closed < total:
            f.append(Finding("BLOCK", "wp_done_unproven", w["wp_id"],
                             f"в реестре done, а по trace закрыто {closed}/{total} — готовность не подтверждена логом"))
        if w.get("status") != "done" and total and closed == total:
            f.append(Finding("WARN", "wp_proven_not_marked", w["wp_id"], "trace закрыл всё, а статус не done — отметь пакет"))
        out.append({"wp": w["wp_id"], "title": w.get("title", ""), "status": w.get("status"), "percent": pct,
                    "closed": closed, "total": total, "detail": detail})
    return out, f


def percent_complete(root: Path, wp_path: Path, registry: Path, logs: list[Path]) -> dict[str, int]:
    if not logs:
        return {}
    rows, _ = progress(root, wp_path, registry, logs)
    return {r["wp"]: r["percent"] for r in rows if r["percent"] is not None}


# ---------------------------------------------------------------- fact

def _ts(s, where: str) -> datetime:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        raise BadInput(f"{where}: время «{s}» не ISO 8601")


def _utc(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def check_log(entries: list[dict], wp_ids: set[str], log_name: str) -> list[Finding]:
    f = []
    sessions = set()
    for e in entries:
        where = f"{log_name}:{e['_line']}"
        if not e.get("session"):
            f.append(Finding("BLOCK", "log_no_session", where, "нет session"))
        elif e["session"] in sessions:
            f.append(Finding("BLOCK", "log_dup_session", where, f"сессия {e['session']} уже записана"))
        sessions.add(e.get("session"))
        if e.get("wp_id") not in wp_ids:
            f.append(Finding("BLOCK", "log_wp_unknown", where, f"пакета {e.get('wp_id')} нет в реестре"))
        who = str(e.get("agent", ""))
        if not (grace7.AGENT_RE.match(who) or grace7.HUMAN_RE.match(who)):
            f.append(Finding("BLOCK", "log_bad_agent", where, "agent — agent:… или human:…"))
        if grace7.AGENT_RE.match(who) and not e.get("model"):
            f.append(Finding("BLOCK", "log_no_model", where, "для агента нужна model: без неё факт не сравнить между моделями"))
        try:
            if _ts(e.get("end"), where) <= _ts(e.get("start"), where):
                f.append(Finding("BLOCK", "log_bad_interval", where, "end не позже start"))
        except BadInput as ex:
            f.append(Finding("BLOCK", "log_bad_time", where, str(ex)))
        for k in ("turns", "tokens_in", "tokens_out", "human_minutes"):
            v = e.get(k)
            if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0):
                f.append(Finding("BLOCK", "log_bad_number", where, f"{k} — неотрицательное число"))
        if e.get("outcome") not in OUTCOMES:
            f.append(Finding("BLOCK", "log_bad_outcome", where, f"outcome вне {OUTCOMES}"))
    return f


def fact(wp_path: Path, log_path: Path) -> tuple[dict, list[Finding]]:
    wps = read_jsonl(wp_path, "реестра пакетов")
    entries = read_jsonl(log_path, "журнала факта")
    by_wp = {w.get("wp_id"): w for w in wps}
    f = check_log(entries, set(by_wp), log_path.name)
    if any(x.severity == "BLOCK" for x in f):
        return {"packages": [], "models": []}, f
    agg: dict[str, dict] = {}
    models: dict[str, dict] = {}
    first_done: dict[str, datetime] = {}
    for e in entries:
        if e["outcome"] == "done":
            end = _utc(_ts(e["end"], ""))
            first_done[e["wp_id"]] = min(end, first_done.get(e["wp_id"], end))
    for e in entries:
        h = (_ts(e["end"], "") - _ts(e["start"], "")).total_seconds() / 3600
        a = agg.setdefault(e["wp_id"], {"hours": 0.0, "sessions": 0, "tokens": 0, "human_minutes": 0, "outcomes": {},
                                       "rework": 0.0, "rework_sessions": 0})
        a["hours"] += h
        if e["wp_id"] in first_done and _utc(_ts(e["start"], "")) >= first_done[e["wp_id"]]:
            a["rework"] += h  # сессия началась после первого done: это доработка
            a["rework_sessions"] += 1
        a["sessions"] += 1
        a["tokens"] += int(e.get("tokens_in", 0)) + int(e.get("tokens_out", 0))
        a["human_minutes"] += e.get("human_minutes", 0) or 0
        a["outcomes"][e["outcome"]] = a["outcomes"].get(e["outcome"], 0) + 1
        key = e.get("model") or e["agent"]
        m = models.setdefault(key, {"hours": 0.0, "sessions": 0, "failed": 0, "ratios": []})
        m["hours"] += h
        m["sessions"] += 1
        m["failed"] += e["outcome"] in ("failed", "abandoned")
    pk = []
    for wid, a in sorted(agg.items()):
        est = by_wp[wid].get("estimate_h")
        ratio = round(a["hours"] / est, 2) if isinstance(est, (int, float)) and est > 0 else None
        pk.append({"wp": wid, "estimate_h": est, "fact_h": round(a["hours"], 2), "ratio": ratio,
                   "sessions": a["sessions"], "tokens": a["tokens"], "human_minutes": a["human_minutes"],
                   "outcomes": a["outcomes"], "rework_h": round(a["rework"], 2), "rework_sessions": a["rework_sessions"]})
        if a["rework"] > a["hours"] - a["rework"]:
            f.append(Finding("WARN", "fact_rework", wid, f"доработки после первого done — {a['rework']:.1f} ч, сама работа — "
                             f"{a['hours'] - a['rework']:.1f} ч: «готово» было преждевременным, пересмотри решение или оценку"))
        if ratio is not None and ratio > 2:
            f.append(Finding("WARN", "fact_over_estimate", wid, f"факт {a['hours']:.1f} ч при оценке {est} ч (×{ratio})"))
    # отношение факт/план по модели — по пакетам, где модель единственная
    for wid, a in agg.items():
        mset = {e.get("model") or e["agent"] for e in entries if e["wp_id"] == wid}
        est = by_wp[wid].get("estimate_h")
        if len(mset) == 1 and isinstance(est, (int, float)) and est > 0:
            models[mset.pop()]["ratios"].append(a["hours"] / est)
    ms = []
    for k, m in sorted(models.items()):
        r = sorted(m["ratios"])
        med = round(r[len(r) // 2] if len(r) % 2 else (r[len(r) // 2 - 1] + r[len(r) // 2]) / 2, 2) if r else None
        ms.append({"model": k, "hours": round(m["hours"], 2), "sessions": m["sessions"], "failed": m["failed"],
                   "median_ratio": med, "packages_measured": len(r)})
    planned = [w["wp_id"] for w in active(wps) if w.get("status") in ("approved", "done") and w["wp_id"] not in agg]
    done_unlogged = [w["wp_id"] for w in wps if w.get("status") == "done" and w["wp_id"] not in agg]
    for wid in done_unlogged:
        f.append(Finding("WARN", "fact_missing", wid, "пакет done, а в журнале факта нет ни одной сессии: оценку нечем проверить"))
    return {"packages": pk, "models": ms, "no_sessions_yet": planned}, f


# ---------------------------------------------------------------- CLI

def _emit(findings: list[Finding], as_json: bool, payload: dict, lines: list[str]) -> int:
    blocks = [x for x in findings if x.severity == "BLOCK"]
    if as_json:
        print(json.dumps({"blocking": len(blocks), "warnings": len(findings) - len(blocks),
                          "findings": [x.as_dict() for x in findings], **payload}, ensure_ascii=False, indent=2))
    else:
        for line in lines:
            print(line)
        for x in findings:
            print(f"{x.severity:5} {x.code:22} {x.where}: {x.message}")
        print(f"итог: блокирующих {len(blocks)}, предупреждений {len(findings) - len(blocks)}")
    return EXIT_BLOCK if blocks else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="workplan", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".", help="корень проекта")
    ap.add_argument("--json", action="store_true", help="машинный вывод")
    ap.add_argument("--packages", default=WP_REL, help="реестр пакетов (относительно --root)")
    ap.add_argument("--registry", default=REGISTRY_REL, help="реестр требований (относительно --root)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lint", help="проверить реестр пакетов работ")
    p = sub.add_parser("progress", help="готовность пакетов из trace")
    p.add_argument("--log", action="append", default=[], help="JSONL-лог прогона (как у grace7 trace); обязателен")
    p = sub.add_parser("fact", help="план против факта по журналу сессий")
    p.add_argument("--work-log", default=LOG_REL, help="журнал факта (относительно --root)")
    schedule.register(sub)
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    root = Path(a.root)
    wp_path, registry = root / a.packages, root / a.registry
    try:
        if a.cmd == "lint":
            f = lint(root, wp_path, registry)
            n = len(active(read_jsonl(wp_path, "реестра пакетов")))
            return _emit(f, a.json, {"packages": n}, [f"пакетов в работе: {n}"])
        if a.cmd == "progress":
            if not a.log:
                print("progress без --log нельзя: готовность берётся только из лога прогона", file=sys.stderr)
                return EXIT_CANNOT_RUN
            rows, f = progress(root, wp_path, registry, [root / x for x in a.log])
            lines = [f"{r['wp']:8} {('—' if r['percent'] is None else str(r['percent'])):>3}%  {r['closed']}/{r['total']}  {r['status']:9} {r['title']}"
                     + (f"  [{'; '.join(r['detail'])}]" if r["detail"] else "") for r in rows]
            return _emit(f, a.json, {"packages": rows}, lines)
        if a.cmd == "fact":
            res, f = fact(wp_path, root / a.work_log)
            lines = ["пакет     оценка  факт   ×  дораб.  сессий  токены    исходы"]
            for p in res["packages"]:
                lines.append(f"{p['wp']:8} {p['estimate_h']!s:>6} {p['fact_h']:>6} {p['ratio']!s:>5} {p['rework_h']:>6} {p['sessions']:>6} "
                             f"{p['tokens']:>9}  {p['outcomes']}")
            if res["models"]:
                lines.append("модель/исполнитель      часы  сессий  неудач  медиана ×  (по пакетам)")
                for m in res["models"]:
                    lines.append(f"{m['model']:22} {m['hours']:>6} {m['sessions']:>6} {m['failed']:>6}  "
                                 f"{m['median_ratio']!s:>8}  ({m['packages_measured']})")
            return _emit(f, a.json, res, lines)
        if a.cmd == "schedule":
            return schedule.run(a, root, wp_path, registry, sys.modules[__name__])
    except BadInput as e:
        print(f"плохой ввод: {e}", file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
