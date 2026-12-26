# <module-contract id="M-G7-ROLLUP" version="1.0.0" role="lib">
#   <purpose>Сворачивает закрытые сутки лога и читает свёртку</purpose>
#   <depends>M-G7-TREND</depends>
#   <export>load</export>
#   <export>cells_for</export>
#   <export>fold</export>
# </module-contract>
"""rollup — свёртка закрытых суток лога. Команда `grace7.py rollup`.

В каталоге архива два вида файлов:
  rollup.jsonl            — на каждые сутки: счётчики записей по событиям и сводка каждого ряда из
                            `trends` (count, sum, min, max, last, самый долгий перерыв);
  kept-<с>_<по>.jsonl.gz  — целиком записи уровня ERROR/FATAL и доказательства вместе со всей
                            их цепочкой (cid).
Исходный лог не удаляется: это решает человек. Свёртка необратима по смыслу — ряд, которого не
было в `trends` в момент свёртки, за эти сутки уже не построить.
"""
from __future__ import annotations

import gzip
import json
from datetime import date, datetime, time, timezone
from pathlib import Path

from . import trend

KEEP_LEVELS = ("ERROR", "FATAL")
TIMES = ("first_ts", "last_ts", "gap_from")


class ArchiveError(Exception):
    pass


def metric_key(t: dict) -> str:
    """Ряд определяют отбор и поле. Порог, окно и агрегат можно менять и после свёртки."""
    return json.dumps([t["match"], t["field"]], ensure_ascii=False, sort_keys=True)


def _midnight(d: str) -> datetime:
    return datetime.combine(date.fromisoformat(d), time(), timezone.utc)


def load(path: Path) -> dict[datetime, dict]:
    """Сутки → {records, metrics: {ключ ряда: ячейка или None, если снимков не было}}."""
    out: dict[datetime, dict] = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            day = _midnight(row["day"])
            metrics = {m["key"]: None if m["cell"] is None else
                       {k: datetime.fromisoformat(v) if k in TIMES else v for k, v in m["cell"].items()} for m in row["metrics"]}
            row = {"records": int(row["records"]), "metrics": metrics}
        except (ValueError, KeyError, TypeError) as e:
            raise ArchiveError(f"{path.name}:{n}: не строка свёртки ({type(e).__name__}: {e})")
        if day in out:
            raise ArchiveError(f"{path.name}:{n}: сутки {day:%Y-%m-%d} записаны дважды")
        out[day] = row
    return out


def cells_for(days: dict, t: dict) -> tuple[dict, list[tuple[str, str, str]]]:
    key = metric_key(t)
    absent = sorted(d for d, r in days.items() if key not in r["metrics"])
    found = [("BLOCK", "trend_not_archived", f"ряда {t['field']} нет в архиве за {len(absent)} сут. (первые {absent[0]:%Y-%m-%d}): "
                                             "отбор или поле изменились после свёртки")] if absent else []
    return {d: r["metrics"][key] for d, r in days.items() if r["metrics"].get(key)}, found


def fold(records, trends: list[dict], before: str, out_dir: Path, match, get) -> dict:
    """records — функция, дающая новый проход по логу: первый проход отбирает цепочки, второй сворачивает."""
    try:
        limit = _midnight(before)
    except ValueError:
        raise ArchiveError(f"--before {before}: нужна дата ГГГГ-ММ-ДД")
    if limit > datetime.now(timezone.utc):
        raise ArchiveError(f"--before {before} в будущем: незакрытые сутки не сворачиваются")
    target = out_dir / "rollup.jsonl"
    old = load(target) if target.is_file() else {}
    metrics = {metric_key(t): t for t in trends}
    problems: list[tuple[str, str, str]] = []
    keep_cids, totals, bad_ts = set(), {}, 0
    for r in records():
        ts = trend.parse_ts(r.get("ts"))
        if ts is None:
            bad_ts += 1
            continue
        if r.get("level") in KEEP_LEVELS or r.get("evidence") is True:
            keep_cids.add(str(r.get("cid")))
        day = trend.floor(ts, trend.DAY)
        if day < limit:
            totals[day] = totals.get(day, 0) + 1
    if bad_ts:
        problems.append(("bad_ts", "лог", f"у {bad_ts} записей нет разбираемого ts: непонятно, к каким суткам они относятся"))
    for day in sorted(set(totals) & set(old)):
        if totals[day] > old[day]["records"]:
            problems.append(("day_changed", f"{day:%Y-%m-%d}", f"сутки уже свёрнуты с {old[day]['records']} записями, в логе их {totals[day]}"))
    fresh = {d for d in totals if d not in old}
    events = {d: {} for d in fresh}
    points: dict = {k: [] for k in metrics}
    kept: list[str] = []
    invalid = {k: 0 for k in metrics}
    if not problems:
        for r in records():
            ts = trend.parse_ts(r["ts"])
            day = trend.floor(ts, trend.DAY)
            if day not in fresh:
                continue
            name = f"{r.get('module')} {r.get('event')} {r.get('level')}"
            events[day][name] = events[day].get(name, 0) + 1
            if str(r.get("cid")) in keep_cids:
                kept.append(json.dumps(r, ensure_ascii=False))
            for k, t in metrics.items():
                if match(r, t["match"]):
                    p = trend.point(r, t, get)
                    if p is None:
                        invalid[k] += 1
                    else:
                        points[k].append(p)
        problems += [("trend_bad_value", metrics[k]["field"], f"в {n} снимках нет числа") for k, n in invalid.items() if n]
    res = {"problems": problems, "days": 0 if problems else len(fresh), "records": sum(totals[d] for d in fresh), "kept": len(kept)}
    if problems or not fresh:
        return res
    cells = {k: trend.cells_of(p, trend.DAY) for k, p in points.items()}
    lines = []
    for d in sorted(fresh):
        ms = []
        for k in metrics:
            c = cells[k].get(d)
            ms.append({"key": k, "cell": c and {n: v.isoformat() if n in TIMES else v for n, v in c.items()}})
        lines.append(json.dumps({"day": f"{d:%Y-%m-%d}", "records": totals[d], "events": events[d], "metrics": ms}, ensure_ascii=False))
    out_dir.mkdir(parents=True, exist_ok=True)
    if kept:
        name = out_dir / f"kept-{min(fresh):%Y%m%d}_{max(fresh):%Y%m%d}.jsonl.gz"
        # такой файл мог остаться только от оборванной свёртки: его первых суток нет в rollup.jsonl
        with gzip.open(name, "wt", encoding="utf-8") as f:
            f.write("\n".join(kept) + "\n")
    tmp = target.with_suffix(".tmp")  # сводка пишется последней и заменой: оборванная свёртка не выглядит готовой
    tmp.write_text((target.read_text(encoding="utf-8") if old else "") + "\n".join(lines) + "\n", encoding="utf-8")
    tmp.replace(target)
    return res
