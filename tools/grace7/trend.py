"""trend — метрики как расчёт по логу: ряд по снимкам состояния, порог, рост, тишина. Команда `grace7.py trend`.

Обработчик может работать без единой ошибки и при этом перестать успевать: каждая запись
правильна, плох ряд. Условие на ряд — часть прочтения требования, поэтому живёт в его
формализации (`trends` в docs/formalizations/REQ-NNNN.json) и одобрено человеком вместе с ней:

  {"id": "T1", "text": "старейшее задание ждёт не дольше часа",
   "match": {"event": "WRK.SNAPSHOT"}, "field": "detail.oldest_age_s",
   "agg": "max", "window": "1d", "max": 3600, "growth_windows": 5, "max_silence": "2h"}

Состояние системы пишет сам код периодическим событием-снимком. Потерянный снимок виден
как тишина дольше max_silence: «данных нет» — это не «всё хорошо».
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

AGGS = {"max": max, "min": min, "avg": lambda v: sum(v) / len(v), "sum": sum, "last": lambda v: v[-1]}
FIELDS = {"id", "text", "match", "field", "agg", "window", "max", "growth_windows", "max_silence"}
UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def seconds(s) -> int | None:
    m = re.fullmatch(r"([1-9]\d*)([smhd])", s) if isinstance(s, str) else None
    return int(m[1]) * UNITS[m[2]] if m else None


def parse_ts(s) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def problems(trends) -> list[tuple[str, str]]:
    """Ошибки объявления: (id, что не так)."""
    if not isinstance(trends, list) or not trends:
        return [("?", "trends — непустой список")]
    out, ids = [], set()
    for t in trends:
        if not isinstance(t, dict):
            out.append(("?", "условие на ряд — объект"))
            continue
        tid = str(t.get("id", "?"))
        if not re.fullmatch(r"T\d+", tid):
            out.append((tid, "id вида T1, T2…"))
        if tid in ids:
            out.append((tid, "id повторяется"))
        ids.add(tid)
        if set(t) - FIELDS:
            out.append((tid, f"неизвестные поля: {', '.join(sorted(set(t) - FIELDS))}"))
        if not str(t.get("text", "")).strip():
            out.append((tid, "нет text"))
        if not isinstance(t.get("match"), dict) or not t["match"]:
            out.append((tid, "match — какие записи считать снимками"))
        if not isinstance(t.get("field"), str):
            out.append((tid, "field — путь к числу, например detail.oldest_age_s"))
        if t.get("agg", "max") not in AGGS:
            out.append((tid, f"agg вне {list(AGGS)}"))
        for k in ("window", "max_silence"):
            if seconds(t.get(k)) is None:
                out.append((tid, f"{k} — длительность вида 30m, 6h, 7d"))
        if not _num(t.get("max")):
            out.append((tid, "max — порог, число"))
        g = t.get("growth_windows")
        if g is not None and (not isinstance(g, int) or isinstance(g, bool) or g < 2):
            out.append((tid, "growth_windows — целое не меньше 2"))
    return out


def evaluate(t: dict, records: list[dict], match, get, now: datetime | None = None) -> tuple[list[dict], list[tuple[str, str, str]]]:
    """Ряд по окнам и находки (severity, code, message). match и get — match_record и _get из grace7."""
    pts, bad = [], 0
    for r in records:
        if not match(r, t["match"]):
            continue
        ts, v = parse_ts(r.get("ts")), get(r, t["field"])
        if ts is None or not _num(v):
            bad += 1
        else:
            pts.append((ts, v))
    pts.sort(key=lambda p: p[0])
    found: list[tuple[str, str, str]] = []
    if bad:
        found.append(("BLOCK", "trend_bad_value", f"в {bad} снимках нет числа {t['field']} или времени"))
    if not pts:
        return [], found + [("BLOCK", "trend_no_data", "в логе нет ни одного снимка: условие не проверено, а не выполнено")]
    silence = timedelta(seconds=seconds(t["max_silence"]))
    end = max(now, pts[-1][0]) if now else pts[-1][0]
    marks = [p[0] for p in pts] + ([end] if now else [])
    holes = [(a, b) for a, b in zip(marks, marks[1:]) if b - a > silence]
    if holes:
        a, b = max(holes, key=lambda h: h[1] - h[0])
        found.append(("BLOCK", "trend_silence",
                      f"снимков не было дольше {t['max_silence']}: {len(holes)} раз, самый долгий — с {a:%Y-%m-%d %H:%M} по {b:%Y-%m-%d %H:%M}"))
    step = timedelta(seconds=seconds(t["window"]))
    start, buckets = pts[0][0], {}
    for ts, v in pts:
        buckets.setdefault((ts - start) // step, []).append(v)
    agg = AGGS[t.get("agg", "max")]
    # окно полное, если следующий снимок уже был бы за его концом; неполное в рост не идёт
    rows = [{"start": start + step * i, "value": agg(vs), "snapshots": len(vs),
             "complete": start + step * (i + 1) <= end + silence} for i, vs in sorted(buckets.items())]
    over = [r for r in rows if r["value"] > t["max"]]
    if over:
        found.append(("BLOCK", "trend_over", f"порог {t['max']:g} превышен в {len(over)} из {len(rows)} окон, впервые {over[0]['start']:%Y-%m-%d}; "
                                             f"последнее значение {rows[-1]['value']:.4g}"))
    g, full = t.get("growth_windows"), [r for r in rows if r["complete"]]
    tail = full[-(g + 1):] if g else []
    if g and len(tail) == g + 1 and all(a["value"] < b["value"] for a, b in zip(tail, tail[1:])):
        slope = (tail[-1]["value"] - tail[0]["value"]) / g
        msg = f"растёт {g} окон подряд: {tail[0]['value']:.4g} → {tail[-1]['value']:.4g}"
        if tail[-1]["value"] <= t["max"]:
            left = step * ((t["max"] - tail[-1]["value"]) / slope)
            msg += f"; при том же темпе порог {t['max']:g} — примерно через {max(1, round(left / timedelta(days=1)))} дн."
        found.append(("WARN", "trend_growing", msg))
    return rows, found
