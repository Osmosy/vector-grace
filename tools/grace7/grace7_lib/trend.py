# <module-contract id="M-G7-TREND" version="1.0.0" role="lib">
#   <purpose>Считает ряд по снимкам состояния: порог, рост, тишина</purpose>
#   <export>problems</export>
#   <export>evaluate</export>
#   <export>cells_of</export>
#   <export>point</export>
# </module-contract>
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

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
# агрегат окна по его ячейкам; процентилей нет намеренно: из суточных сводок их не собрать
AGGS = {"max": lambda cs: max(c["max"] for c in cs), "min": lambda cs: min(c["min"] for c in cs),
        "avg": lambda cs: sum(c["sum"] for c in cs) / sum(c["count"] for c in cs),
        "sum": lambda cs: sum(c["sum"] for c in cs), "last": lambda cs: cs[-1]["last"]}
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


DAY = 86400


def point(rec: dict, t: dict, get) -> tuple[datetime, float] | None:
    ts, v = parse_ts(rec.get("ts")), get(rec, t["field"])
    return (ts.astimezone(timezone.utc), v) if ts is not None and _num(v) else None


def floor(ts: datetime, unit: int) -> datetime:
    s = (ts - EPOCH) // timedelta(seconds=unit)
    return EPOCH + timedelta(seconds=s * unit)


def cells_of(points: list, unit: int) -> dict[datetime, dict]:
    """Ячейки ряда. Полный лог и архив проходят через одни и те же суточные ячейки — поэтому ответ совпадает."""
    out: dict[datetime, dict] = {}
    prev = None
    for ts, v in sorted(points):
        key = floor(ts, unit)
        c = out.get(key)
        if c is None:
            c = out[key] = {"count": 0, "sum": 0, "min": v, "max": v, "last": v, "first_ts": ts, "last_ts": ts,
                            "gap_s": 0.0, "gap_from": ts}
        elif (ts - prev).total_seconds() > c["gap_s"]:
            c["gap_s"], c["gap_from"] = (ts - prev).total_seconds(), prev
        c.update(count=c["count"] + 1, sum=c["sum"] + v, min=min(c["min"], v), max=max(c["max"], v), last=v, last_ts=ts)
        prev = ts
    return out


def evaluate(t: dict, points: list, invalid: int = 0, now: datetime | None = None, archived: dict | None = None,
             folded: set | None = None) -> tuple[list[dict], list[tuple[str, str, str]]]:
    """Ряд по окнам и находки (severity, code, message).

    points — пары (время, число) из лога; archived — суточные ячейки из свёртки; folded — свёрнутые сутки."""
    archived, folded = archived or {}, folded or set()
    found: list[tuple[str, str, str]] = []
    if invalid:
        found.append(("BLOCK", "trend_bad_value", f"в {invalid} снимках нет числа {t['field']} или времени"))
    step_s = seconds(t["window"])
    unit = DAY if step_s % DAY == 0 else step_s
    if folded and unit != DAY:
        return [], found + [("BLOCK", "archive_too_coarse", f"окно {t['window']} не кратно суткам, а архив свёрнут по суткам")]
    if folded:
        late: dict[datetime, int] = {}
        for ts, _ in points:
            if floor(ts, DAY) in folded:
                late[floor(ts, DAY)] = late.get(floor(ts, DAY), 0) + 1
        points = [p for p in points if floor(p[0], DAY) not in folded]  # сутки уже в архиве — второй раз не считаем
        more = sorted(d for d, n in late.items() if n > archived.get(d, {}).get("count", 0))
        if more:
            found.append(("BLOCK", "archive_incomplete", f"в логе за свёрнутые сутки снимков больше, чем в архиве: {more[0]:%Y-%m-%d}"
                                                         + (f" и ещё {len(more) - 1}" if len(more) > 1 else "")))
    cells = sorted({**cells_of(points, unit), **archived}.items())
    if not cells:
        return [], found + [("BLOCK", "trend_no_data", "в логе нет ни одного снимка: условие не проверено, а не выполнено")]
    silence = timedelta(seconds=seconds(t["max_silence"]))
    last_ts = cells[-1][1]["last_ts"]
    end = max(now, last_ts) if now else last_ts
    gaps = [(c["gap_from"], timedelta(seconds=c["gap_s"])) for _, c in cells]
    gaps += [(a["last_ts"], b["first_ts"] - a["last_ts"]) for (_, a), (_, b) in zip(cells, cells[1:])] + [(last_ts, end - last_ts)]
    a, hole = max(gaps, key=lambda g: g[1])
    if hole > silence:
        found.append(("BLOCK", "trend_silence", f"снимков не было дольше {t['max_silence']}: самый долгий перерыв — "
                                                f"с {a:%Y-%m-%d %H:%M} по {a + hole:%Y-%m-%d %H:%M}"))
    step = timedelta(seconds=step_s)
    start, buckets = cells[0][0], {}
    for at, c in cells:
        buckets.setdefault((at - start) // step, []).append(c)
    agg = AGGS[t.get("agg", "max")]
    # окно полное, если следующий снимок уже был бы за его концом; неполное в рост не идёт
    rows = [{"start": start + step * i, "value": agg(cs), "snapshots": sum(c["count"] for c in cs),
             "complete": start + step * (i + 1) <= end + silence} for i, cs in sorted(buckets.items())]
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
