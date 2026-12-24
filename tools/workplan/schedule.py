"""schedule — сетевой график пакетов работ: критический путь, выравнивание по агентам и людям, выгрузки.

Привязки к MS Project нет. График считается здесь, а выгружается в открытые форматы:
  --mspdi  XML обмена Microsoft Project (MSPDI) — его открывают MS Project (настольный),
           ProjectLibre, GanttProject, OmniPlan, Primavera P6 и облачные планировщики;
  --md     Markdown с таблицей и диаграммой Mermaid — GitHub рисует её прямо в репозитории;
  --csv    таблица для Excel, Google Таблиц и LibreOffice.
Ни один из форматов не требует установленного планировщика.

Ресурсы и ограничения — docs/resources.json:
  {"start": "2026-12-28T09:00:00+03:00",
   "quantum_minutes": 15,
   "tokens_per_day": 2000000,
   "agents": [{"id": "agent:coder-1", "model": "deepseek-v4.1-flash", "types": ["normal", "shared"]}],
   "humans": [{"id": "human:analyst", "window": "10:00-14:00", "weekdays": [1, 2, 3, 4, 5]}]}

Выравнивание — эвристика с приоритетами (последовательная схема по квантам времени):
готовые пакеты берутся по убыванию priority, при равенстве — по меньшему резерву
критического пути. Ограничения: предшественники; review делает только человек и только
в своё окно; два пакета с общим модулем не идут параллельно, если оба не shared;
exclusive идёт один во всём проекте; дневной бюджет токенов; blocked и всё, что от него
зависит, не планируется. Оптимум эвристика не гарантирует — она даёт допустимый план.
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

import grace7
from grace7 import Finding, EXIT_OK, EXIT_BLOCK, EXIT_CANNOT_RUN

RESOURCES_REL = "docs/resources.json"
MSPDI_NS = "http://schemas.microsoft.com/project"
WINDOW_RE = re.compile(r"^(\d\d):(\d\d)-(\d\d):(\d\d)$")
HORIZON_DAYS = 366


class BadResources(Exception):
    pass


# ---------------------------------------------------------------- ресурсы

def load_resources(path: Path) -> dict:
    if not path.is_file():
        raise BadResources(f"нет файла ресурсов: {path}")
    try:
        res = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise BadResources(f"{path.name}: не JSON ({e.msg})")
    try:
        start = datetime.fromisoformat(str(res.get("start", "")))
    except ValueError:
        raise BadResources("start — дата и время ISO 8601 с поясом, например 2026-12-28T09:00:00+03:00")
    if start.tzinfo is None:
        raise BadResources("start без часового пояса: окна людей и даты выгрузки станут двусмысленными")
    q = res.get("quantum_minutes", 15)
    if not isinstance(q, int) or q <= 0 or 1440 % q:
        raise BadResources("quantum_minutes — целое, делитель 1440 (15, 30, 60)")
    agents = res.get("agents") or []
    humans = res.get("humans") or []
    ids = set()
    for a in agents:
        if not grace7.AGENT_RE.match(str(a.get("id", ""))):
            raise BadResources(f"агент {a.get('id')!r}: id — agent:…")
        for t in a.get("types") or []:
            if t not in ("normal", "shared", "exclusive"):
                raise BadResources(f"{a['id']}: types — из normal, shared, exclusive (review делает человек)")
    for h in humans:
        if not grace7.HUMAN_RE.match(str(h.get("id", ""))):
            raise BadResources(f"человек {h.get('id')!r}: id — human:…")
        m = WINDOW_RE.match(str(h.get("window", "")))
        if not m:
            raise BadResources(f"{h['id']}: window — «ЧЧ:ММ-ЧЧ:ММ»")
        a_min, b_min = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
        if not 0 <= a_min < b_min <= 1440:
            raise BadResources(f"{h['id']}: окно должно быть внутри суток и не пустым")
        h["_window"] = (a_min, b_min)
        wd = h.get("weekdays", [1, 2, 3, 4, 5, 6, 7])
        if not wd or any(d not in range(1, 8) for d in wd):
            raise BadResources(f"{h['id']}: weekdays — номера 1 (пн) … 7 (вс)")
        h["_weekdays"] = set(wd)
    for r in agents + humans:
        if r["id"] in ids:
            raise BadResources(f"ресурс {r['id']} объявлен дважды")
        ids.add(r["id"])
    tpd = res.get("tokens_per_day")
    if tpd is not None and (not isinstance(tpd, int) or tpd <= 0):
        raise BadResources("tokens_per_day — положительное целое")
    return {"start": start, "quantum": q, "agents": agents, "humans": humans, "tokens_per_day": tpd,
            "name": res.get("project", "")}


def human_available(h: dict, start: datetime, k: int, q: int) -> bool:
    t = start + timedelta(minutes=k * q)
    if t.isoweekday() not in h["_weekdays"]:
        return False
    minute = t.hour * 60 + t.minute
    return h["_window"][0] <= minute and minute + q <= h["_window"][1]


# ---------------------------------------------------------------- критический путь

def cpm(wps: dict[str, dict], dur: dict[str, int]) -> dict[str, dict]:
    """Ранние и поздние сроки в квантах без учёта ресурсов; резерв 0 — критический путь."""
    order, seen = [], set()

    def visit(w: str) -> None:
        if w in seen:
            return
        seen.add(w)
        for p in wps[w].get("predecessors") or []:
            if p in wps:
                visit(p)
        order.append(w)

    for w in sorted(wps):
        visit(w)
    es, ef = {}, {}
    for w in order:
        es[w] = max((ef[p] for p in wps[w].get("predecessors") or [] if p in wps), default=0)
        ef[w] = es[w] + dur[w]
    end = max(ef.values(), default=0)
    succ: dict[str, list[str]] = {w: [] for w in wps}
    for w in wps:
        for p in wps[w].get("predecessors") or []:
            if p in wps:
                succ[p].append(w)
    lf, ls = {}, {}
    for w in reversed(order):
        lf[w] = min((ls[s] for s in succ[w]), default=end)
        ls[w] = lf[w] - dur[w]
    return {w: {"es": es[w], "ef": ef[w], "ls": ls[w], "lf": lf[w], "slack": ls[w] - es[w]} for w in wps}


# ---------------------------------------------------------------- выравнивание

def plan(wps_all: list[dict], res: dict, percent: dict[str, int] | None = None,
         ratios: dict[str, float] | None = None) -> tuple[dict, list[Finding]]:
    """Расписание пакетов по квантам. percent — готовность из trace (остаток работы),
    ratios — медиана факт/оценка по моделям из журнала (калибровка длительностей)."""
    percent = percent or {}
    ratios = ratios or {}
    q = res["quantum"]
    f: list[Finding] = []
    wps = {w["wp_id"]: w for w in wps_all if w.get("status") != "cancelled"}
    # blocked и всё, что от него зависит, — вне плана
    blocked = {w for w, x in wps.items() if x.get("type") == "blocked"}
    changed = True
    while changed:
        changed = False
        for w, x in wps.items():
            if w not in blocked and any(p in blocked for p in x.get("predecessors") or []):
                blocked.add(w)
                changed = True
    outside: list[tuple[str, str]] = []
    for w in sorted(blocked):
        why = ("заблокирован" + (f": {wps[w]['blocked_by']}" if wps[w].get("blocked_by") else "")
               if wps[w].get("type") == "blocked" else "ждёт заблокированного предшественника")
        outside.append((w, why))
        f.append(Finding("WARN", "wp_not_scheduled", w, f"{why} — в график не входит"))
    done = {w for w, x in wps.items() if x.get("status") == "done" and w not in blocked}
    todo = {w: x for w, x in wps.items() if w not in blocked and w not in done}

    def quanta(w: str, model: str | None = None) -> int:
        est = float(wps[w].get("estimate_h", 0))
        est *= max(0.0, 1 - percent.get(w, 0) / 100)
        if model and model in ratios:
            est *= ratios[model]
        return max(1, math.ceil(est * 60 / q - 1e-9)) if est > 0 else 1

    plan_dur = {w: quanta(w) for w in todo}
    crit = cpm(todo, plan_dur)
    agents, humans = res["agents"], res["humans"]
    tpd, per_day = res["tokens_per_day"], 1440 // q
    # заранее невыполнимое
    impossible: dict[str, str] = {}
    for w, x in todo.items():
        t = x.get("type", "normal")
        pin = x.get("resource")
        if t == "review":
            cands = [h for h in humans if not pin or h["id"] == pin]
            if not cands:
                impossible[w] = "review делает человек, а подходящего человека в resources.json нет"
        else:
            cands = [a for a in agents if t in (a.get("types") or ["normal", "shared", "exclusive"])
                     and (not pin or a["id"] == pin)]
            if not cands:
                impossible[w] = f"нет агента с типом {t}" + (f" и id {pin}" if pin else "")
        if tpd and int(x.get("estimate_tokens", 0) or 0) > tpd:
            impossible[w] = f"estimate_tokens {x['estimate_tokens']} больше дневного бюджета {tpd}"
    for w, why in impossible.items():
        f.append(Finding("BLOCK", "wp_unschedulable", w, why))

    start_q: dict[str, int] = {}
    finish_q: dict[str, int] = {}
    assigned: dict[str, str] = {}
    remaining: dict[str, int] = {}
    running: set[str] = set()
    busy: dict[str, str] = {}  # ресурс → пакет
    tokens_used: dict = {}  # календарный день → токены
    work_q: dict[str, int] = {}
    ready_at: dict[str, int] = {}
    waited: dict[str, str] = {}  # почему готовый пакет не стартовал сразу — последняя причина
    pending = {w for w in todo if w not in impossible}
    # недостижимые из-за невыполнимых предшественников
    stuck = True
    while stuck:
        stuck = False
        for w in sorted(pending):
            if any(p in impossible or (p in todo and p not in pending) for p in todo[w].get("predecessors") or []):
                pending.discard(w)
                f.append(Finding("BLOCK", "wp_unschedulable", w, "предшественник не планируется"))
                stuck = True
    horizon = HORIZON_DAYS * per_day
    k = 0
    while (pending or running) and k < horizon:
        # старты
        ready = [w for w in pending if all(p in done or (p in finish_q and finish_q[p] <= k)
                                           for p in todo[w].get("predecessors") or [] if p in wps)]
        ready.sort(key=lambda w: (-int(todo[w].get("priority", 500)), crit[w]["slack"], w))
        for w in ready:
            ready_at.setdefault(w, k)
        for w in ready:
            x = todo[w]
            t = x.get("type", "normal")
            ex = next((r for r in running if todo[r].get("type") == "exclusive"), None)
            if ex:
                for v in ready:
                    if v not in running:
                        waited[v] = f"идёт exclusive {ex}"
                break
            if t == "exclusive" and running:
                waited[w] = "exclusive ждёт, пока освободится весь проект"
                continue
            mods = set(x.get("modules") or [])
            clash = next((r for r in sorted(running) if mods & set(todo[r].get("modules") or [])
                          and not (t == "shared" and todo[r].get("type") == "shared")), None)
            if clash:
                waited[w] = f"модуль занят пакетом {clash}"
                continue
            tok = int(x.get("estimate_tokens", 0) or 0)
            day = (res["start"] + timedelta(minutes=k * q)).date()
            if tpd and tokens_used.get(day, 0) + tok > tpd:
                waited[w] = "исчерпан дневной бюджет токенов"
                continue
            pin = x.get("resource")
            if t == "review":
                pool = [h for h in humans if (not pin or h["id"] == pin) and h["id"] not in busy
                        and human_available(h, res["start"], k, q)]
            else:
                pool = [a for a in agents if t in (a.get("types") or ["normal", "shared", "exclusive"])
                        and (not pin or a["id"] == pin) and a["id"] not in busy]
            if not pool:
                waited[w] = "нет свободного человека в окне" if t == "review" else "нет свободного агента"
                continue
            r = pool[0]
            assigned[w], busy[r["id"]] = r["id"], w
            work_q[w] = remaining[w] = quanta(w, r.get("model"))
            start_q[w] = k
            tokens_used[day] = tokens_used.get(day, 0) + tok
            running.add(w)
            pending.discard(w)
            if t == "exclusive":
                break
        # работа в этом кванте
        for w in sorted(running):
            rid = assigned[w]
            h = next((h for h in humans if h["id"] == rid), None)
            if h is None or human_available(h, res["start"], k, q):
                remaining[w] -= 1
                if remaining[w] == 0:
                    finish_q[w] = k + 1
        for w in [w for w in running if remaining[w] == 0]:
            running.discard(w)
            busy.pop(assigned[w], None)
        k += 1
    for w in sorted(pending | running):
        f.append(Finding("BLOCK", "wp_unschedulable", w, f"не уложился в горизонт {HORIZON_DAYS} дней"))
    rows = []
    for w in sorted(start_q, key=lambda w: (start_q[w], w)):
        rows.append({"wp": w, "title": todo[w].get("title", ""), "type": todo[w].get("type", "normal"),
                     "priority": int(todo[w].get("priority", 500)), "resource": assigned[w],
                     "start_q": start_q[w], "finish_q": finish_q.get(w), "work_q": work_q[w],
                     "slack_q": crit[w]["slack"], "critical": crit[w]["slack"] == 0,
                     "percent": percent.get(w, 0), "status": todo[w].get("status"),
                     "wait_q": start_q[w] - ready_at.get(w, start_q[w]),
                     "wait_reason": waited.get(w, "") if start_q[w] > ready_at.get(w, start_q[w]) else "",
                     "predecessors": [p for p in todo[w].get("predecessors") or [] if p in wps]})
    for w in sorted(done):
        rows.append({"wp": w, "title": wps[w].get("title", ""), "type": wps[w].get("type", "normal"),
                     "priority": int(wps[w].get("priority", 500)), "resource": "", "start_q": 0, "finish_q": 0,
                     "work_q": 0, "slack_q": None, "critical": False, "percent": 100, "status": "done",
                     "wait_q": 0, "wait_reason": "",
                     "predecessors": [p for p in wps[w].get("predecessors") or [] if p in wps]})
    cpm_len = max((c["ef"] for c in crit.values()), default=0)
    lev_len = max((r["finish_q"] or 0 for r in rows), default=0)
    if any(w.get("status") == "proposed" for w in todo.values()):
        f.append(Finding("WARN", "schedule_has_proposed", "work-packages",
                         "в графике есть неутверждённые пакеты (proposed): план — предложение, а не обязательство"))
    outside += [(x.where, x.message) for x in f if x.code == "wp_unschedulable"]
    return {"rows": rows, "outside": outside, "cpm_q": cpm_len, "leveled_q": lev_len, "quantum": q, "start": res["start"],
            "critical_path": [w for w in sorted(crit, key=lambda w: crit[w]["es"]) if crit[w]["slack"] == 0]}, f


def at(sched: dict, k: int) -> datetime:
    return sched["start"] + timedelta(minutes=k * sched["quantum"])


def hours(sched: dict, n: int) -> float:
    return round(n * sched["quantum"] / 60, 2)


# ---------------------------------------------------------------- выгрузки

def _uid(wp_id: str) -> int:
    """Стабильный UID задачи из номера пакета: при повторной выгрузке задача та же."""
    return int(wp_id.split("-", 1)[1])


def _dur(h: float) -> str:
    m = round(h * 60)
    return f"PT{m // 60}H{m % 60}M0S"


def _local(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def _weekdays_xml(working: dict[int, tuple[int, int] | None]) -> str:
    out = []
    for day_type in range(1, 8):  # MSPDI: 1 — воскресенье … 7 — суббота
        iso = 7 if day_type == 1 else day_type - 1
        win = working.get(iso)
        if win is None:
            out.append(f"<WeekDay><DayType>{day_type}</DayType><DayWorking>0</DayWorking></WeekDay>")
            continue
        a, b = win
        fr = f"{a // 60:02d}:{a % 60:02d}:00"
        to = "00:00:00" if b == 1440 else f"{b // 60:02d}:{b % 60:02d}:00"
        out.append(f"<WeekDay><DayType>{day_type}</DayType><DayWorking>1</DayWorking><WorkingTimes>"
                   f"<WorkingTime><FromTime>{fr}</FromTime><ToTime>{to}</ToTime></WorkingTime>"
                   f"</WorkingTimes></WeekDay>")
    return "".join(out)


def to_mspdi(sched: dict, res: dict, title: str) -> str:
    rows = [r for r in sched["rows"] if r["finish_q"] is not None]
    finish = max((at(sched, r["finish_q"]) for r in rows), default=sched["start"])
    cal = ["<Calendar><UID>1</UID><Name>24 Hours</Name><IsBaseCalendar>1</IsBaseCalendar>"
           f"<WeekDays>{_weekdays_xml({d: (0, 1440) for d in range(1, 8)})}</WeekDays></Calendar>"]
    res_xml, res_uid = [], {}
    for i, r in enumerate(res["agents"] + res["humans"], 1):
        res_uid[r["id"]] = i
        cal_uid = 1
        if "_window" in r:
            cal_uid = 100 + i
            cal.append(f"<Calendar><UID>{cal_uid}</UID><Name>{escape(r['id'])}</Name><IsBaseCalendar>0</IsBaseCalendar>"
                       f"<BaseCalendarUID>1</BaseCalendarUID><WeekDays>"
                       f"{_weekdays_xml({d: r['_window'] if d in r['_weekdays'] else None for d in range(1, 8)})}"
                       f"</WeekDays></Calendar>")
        res_xml.append(f"<Resource><UID>{i}</UID><ID>{i}</ID><Name>{escape(r['id'])}</Name><Type>1</Type>"
                       f"<MaxUnits>1</MaxUnits><CalendarUID>{cal_uid}</CalendarUID>"
                       + (f"<Notes>{escape('модель: ' + r['model'])}</Notes>" if r.get("model") else "")
                       + "</Resource>")
    tasks, asg = [], []
    for n, r in enumerate(rows, 1):
        st, fi = at(sched, r["start_q"]), at(sched, r["finish_q"])
        work = hours(sched, r["work_q"])
        notes = f"тип: {r['type']}; статус: {r['status']}; ресурс: {r['resource'] or '—'}"
        preds = "".join(f"<PredecessorLink><PredecessorUID>{_uid(p)}</PredecessorUID><Type>1</Type></PredecessorLink>"
                        for p in r["predecessors"])
        tasks.append(
            f"<Task><UID>{_uid(r['wp'])}</UID><ID>{n}</ID><Name>{escape(r['wp'] + ' ' + r['title'])}</Name>"
            f"<Type>2</Type><OutlineLevel>1</OutlineLevel><Priority>{r['priority']}</Priority>"
            f"<Start>{_local(st)}</Start><Finish>{_local(fi)}</Finish>"
            f"<Duration>{_dur(work)}</Duration><DurationFormat>5</DurationFormat><Work>{_dur(work)}</Work>"
            f"<PercentComplete>{r['percent']}</PercentComplete><Milestone>0</Milestone>"
            f"<Critical>{1 if r['critical'] else 0}</Critical>"
            f"<ConstraintType>4</ConstraintType><ConstraintDate>{_local(st)}</ConstraintDate>"
            f"<Notes>{escape(notes)}</Notes>{preds}</Task>")
        if r["resource"] in res_uid:
            asg.append(f"<Assignment><UID>{len(asg) + 1}</UID><TaskUID>{_uid(r['wp'])}</TaskUID>"
                       f"<ResourceUID>{res_uid[r['resource']]}</ResourceUID><Units>1</Units>"
                       f"<Work>{_dur(work)}</Work><Start>{_local(st)}</Start><Finish>{_local(fi)}</Finish></Assignment>")
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<Project xmlns="{MSPDI_NS}">'
            f"<SaveVersion>14</SaveVersion><Name>{escape(title)}</Name><Title>{escape(title)}</Title>"
            f"<ScheduleFromStart>1</ScheduleFromStart><StartDate>{_local(sched['start'])}</StartDate>"
            f"<FinishDate>{_local(finish)}</FinishDate><CalendarUID>1</CalendarUID>"
            "<MinutesPerDay>1440</MinutesPerDay><MinutesPerWeek>10080</MinutesPerWeek><DaysPerMonth>30</DaysPerMonth>"
            f"<Calendars>{''.join(cal)}</Calendars><Tasks>{''.join(tasks)}</Tasks>"
            f"<Resources>{''.join(res_xml)}</Resources><Assignments>{''.join(asg)}</Assignments></Project>\n")


def _wait(sched: dict, r: dict) -> str:
    return f"{hours(sched, r['wait_q'])} ч: {r['wait_reason']}" if r["wait_q"] else "—"


def _mm(s: str) -> str:
    return re.sub(r"[:;#,]", " ", s).strip()


def to_markdown(sched: dict, title: str) -> str:
    rows = [r for r in sched["rows"] if r["finish_q"] is not None]
    fmt = lambda d: d.strftime("%Y-%m-%d %H:%M")
    lines = [f"# График: {title}", "",
             "<!-- собрано tools/workplan/workplan.py schedule --md; руками не править -->", "",
             f"Начало {fmt(sched['start'])} ({sched['start'].tzname() or sched['start'].strftime('%z')}). "
             f"Критический путь по оценкам — {hours(sched, sched['cpm_q'])} ч работы; "
             f"с ресурсами, окнами людей и бюджетом токенов окончание через {hours(sched, sched['leveled_q'])} ч от начала.", "",
             "| Пакет | Название | Тип | Приоритет | Ресурс | Начало | Окончание | Работа, ч | Резерв, ч | Ждал | Готово |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == "done":
            lines.append(f"| {r['wp']} | {r['title']} | {r['type']} | {r['priority']} | — | сделан | сделан | — | — | — | 100 % |")
            continue
        slack = hours(sched, r["slack_q"]) if r["slack_q"] is not None else "—"
        lines.append(f"| {r['wp']}{' ⚑' if r['critical'] else ''} | {r['title']} | {r['type']} | {r['priority']} | "
                     f"{r['resource']} | {fmt(at(sched, r['start_q']))} | {fmt(at(sched, r['finish_q']))} | "
                     f"{hours(sched, r['work_q'])} | {slack} | {_wait(sched, r)} | {r['percent']} % |")
    lines += ["", "⚑ — на критическом пути."]
    if sched.get("outside"):
        lines += ["", "Вне графика:", ""] + [f"- {w} — {why}" for w, why in sched["outside"]]
    lines += ["", "```mermaid", "gantt", f"  title {_mm(title)}",
              "  dateFormat YYYY-MM-DD HH:mm", "  axisFormat %d.%m %H:%M"]
    by_res: dict[str, list[dict]] = {}
    for r in rows:
        if r["status"] != "done":
            by_res.setdefault(r["resource"], []).append(r)
    for rid in sorted(by_res):
        lines.append(f"  section {_mm(rid)}")
        for r in by_res[rid]:
            tags = [t for t, on in (("crit", r["critical"]), ("active", 0 < r["percent"] < 100)) if on]
            lines.append(f"  {_mm(r['wp'] + ' ' + r['title'])} :{', '.join(tags + [r['wp'].replace('-', '').lower()])}, "
                         f"{fmt(at(sched, r['start_q']))}, {fmt(at(sched, r['finish_q']))}")
    lines += ["```", ""]
    return "\n".join(lines)


def to_csv(sched: dict, sep: str = ",") -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=sep, lineterminator="\n")
    w.writerow(["wp_id", "title", "type", "priority", "status", "resource", "start", "finish",
                "work_h", "slack_h", "critical", "percent_complete", "predecessors", "wait_h", "wait_reason"])
    for r in sched["rows"]:
        if r["finish_q"] is None:
            continue
        done = r["status"] == "done"
        w.writerow([r["wp"], r["title"], r["type"], r["priority"], r["status"], r["resource"],
                    "" if done else _local(at(sched, r["start_q"])), "" if done else _local(at(sched, r["finish_q"])),
                    hours(sched, r["work_q"]), "" if r["slack_q"] is None else hours(sched, r["slack_q"]),
                    int(r["critical"]), r["percent"], " ".join(r["predecessors"]),
                    hours(sched, r["wait_q"]), r["wait_reason"]])
    return buf.getvalue()


# ---------------------------------------------------------------- CLI

def register(sub) -> None:
    p = sub.add_parser("schedule", help="график: критический путь, выравнивание, выгрузки MSPDI/Markdown/CSV")
    p.add_argument("--resources", default=RESOURCES_REL, help="ресурсы и ограничения (относительно --root)")
    p.add_argument("--log", action="append", default=[], help="лог прогона: остаток работы по готовности из trace")
    p.add_argument("--calibrate", action="store_true",
                   help="умножать оценки на медиану факт/оценка модели агента из журнала факта")
    p.add_argument("--work-log", default="docs/work-log.jsonl", help="журнал факта для --calibrate")
    p.add_argument("--mspdi", help="записать XML обмена Microsoft Project (MSPDI)")
    p.add_argument("--md", help="записать Markdown с таблицей и диаграммой Mermaid")
    p.add_argument("--check", action="store_true", help="с --md: не писать, а проверить, что файл не устарел")
    p.add_argument("--csv", help="записать CSV")
    p.add_argument("--csv-sep", default=",", help="разделитель CSV (для Excel с русской локалью — ;)")
    p.add_argument("--title", default="", help="название проекта в выгрузках")


def run(a, root: Path, wp_path: Path, registry: Path, wp_mod) -> int:
    try:
        res = load_resources(root / a.resources)
    except BadResources as e:
        print(f"плохой ввод: {e}", file=__import__("sys").stderr)
        return 2
    lint_f = wp_mod.lint(root, wp_path, registry)
    if any(x.severity == "BLOCK" for x in lint_f):
        for x in lint_f:
            print(f"{x.severity:5} {x.code:22} {x.where}: {x.message}")
        print("график не строится: реестр пакетов не проходит lint")
        return EXIT_CANNOT_RUN
    wps = wp_mod.read_jsonl(wp_path, "реестра пакетов")
    percent = wp_mod.percent_complete(root, wp_path, registry, [root / x for x in a.log])
    ratios = {}
    if a.calibrate:
        fres, ff = wp_mod.fact(wp_path, root / a.work_log)
        if any(x.severity == "BLOCK" for x in ff):
            print("--calibrate: журнал факта не проходит проверку — запусти fact")
            return EXIT_CANNOT_RUN
        ratios = {m["model"]: m["median_ratio"] for m in fres["models"] if m["median_ratio"]}
    sched, f = plan(wps, res, percent, ratios)
    title = a.title or res["name"] or root.resolve().name
    if a.mspdi:
        Path(a.mspdi).write_text(to_mspdi(sched, res, title), encoding="utf-8")
    if a.csv:
        Path(a.csv).write_text(to_csv(sched, a.csv_sep), encoding="utf-8")
    if a.md:
        target = root / a.md
        text = to_markdown(sched, title)
        if a.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != text:
                f.append(Finding("BLOCK", "schedule_stale", a.md, "график устарел: запусти schedule --md без --check"))
        else:
            target.write_text(text, encoding="utf-8")
    blocks = [x for x in f if x.severity == "BLOCK"]
    if a.json:
        out = dict(sched, start=sched["start"].isoformat(),
                   rows=[dict(r, start=None if r["finish_q"] is None or r["status"] == "done" else at(sched, r["start_q"]).isoformat(),
                              finish=None if r["finish_q"] is None or r["status"] == "done" else at(sched, r["finish_q"]).isoformat())
                         for r in sched["rows"]])
        print(json.dumps({"blocking": len(blocks), "warnings": len(f) - len(blocks),
                          "findings": [x.as_dict() for x in f], **out}, ensure_ascii=False, indent=2))
    else:
        fmt = lambda d: d.strftime("%d.%m %H:%M")
        for r in sched["rows"]:
            if r["status"] == "done":
                print(f"{r['wp']:8}  сделан")
            elif r["finish_q"] is not None:
                print(f"{r['wp']:8}{'⚑' if r['critical'] else ' '} {r['resource']:16} {fmt(at(sched, r['start_q']))} → "
                      f"{fmt(at(sched, r['finish_q']))}  {hours(sched, r['work_q']):>5} ч  {r['title']}"
                      + (f"  [ждал {_wait(sched, r)}]" if r["wait_q"] else ""))
        print(f"критический путь: {' → '.join(sched['critical_path']) or '—'} ({hours(sched, sched['cpm_q'])} ч работы по оценкам); "
              f"с ресурсами окончание через {hours(sched, sched['leveled_q'])} ч от начала")
        for x in f:
            print(f"{x.severity:5} {x.code:22} {x.where}: {x.message}")
        print(f"итог: блокирующих {len(blocks)}, предупреждений {len(f) - len(blocks)}")
    return EXIT_BLOCK if blocks else EXIT_OK
