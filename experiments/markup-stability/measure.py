#!/usr/bin/env python3
"""Стабильность разметки и логов по прогонам моделей.

Раскладка: runs/<модель>/<прогон>/ — каждый прогон это корень проекта, который модель
написала по одному и тому же заданию (task.md). Внутри может быть
docs/requirements-registry.jsonl и logs/*.jsonl.

Для каждого прогона считает четыре доли (0..1):
  header      — файлы с валидной шапкой / все непустые исходники;
  consistent  — модули, у которых шапка совпадает с кодом (нет находок strict-профиля);
  log         — записи лога без нарушений конверта / все записи;
  trace       — требования в силе, закрытые доказательством / все требования в силе.
По модели — среднее и минимум. Минимум и есть стабильность: правило, которое модель
соблюдает «в среднем», в отдельном прогоне всё равно ломается.

python3 measure.py runs [--json] [--md report.md]
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "grace7"))
import grace7  # noqa: E402

METRICS = ("header", "consistent", "log", "trace")


def measure_run(root: Path) -> dict:
    modules, findings, headerless = grace7.scan(root)
    invalid = sum(1 for f in findings if f.code == "header_invalid")
    total_files = len(modules) + len(headerless) + invalid
    bad_mods = {f.where for m in modules for f in grace7.body_checks(m, strict=True)}
    out = {"header": len(modules) / total_files if total_files else None,
           "consistent": (len(modules) - len(bad_mods)) / len(modules) if modules else None,
           "log": None, "trace": None}
    logs = sorted((root / "logs").glob("*.jsonl")) if (root / "logs").is_dir() else []
    by_id = {m.id: m for m in modules}
    if logs:
        total = bad = 0
        for lp in logs:
            lines = [l for l in lp.read_text(encoding="utf-8").splitlines() if l.strip()]
            total += len(lines)
            bad += len({f.where for f in grace7.check_log(lp, by_id)})
        out["log"] = (total - bad) / total if total else None
    reg = root / "docs" / "requirements-registry.jsonl"
    if reg.is_file() and logs:
        rows, _ = grace7.trace(root, reg, logs)
        out["trace"] = sum(r["state"].startswith("ok") for r in rows) / len(rows) if rows else None  # "ok (допущено)" — тоже закрыто
    return out


def measure(runs_dir: Path) -> dict:
    result = {}
    for model in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
        runs = {r.name: measure_run(r) for r in sorted(p for p in model.iterdir() if p.is_dir())}
        agg = {}
        for k in METRICS:
            vals = [v[k] for v in runs.values() if v[k] is not None]
            agg[k] = {"mean": round(mean(vals), 3), "min": round(min(vals), 3)} if vals else None
        result[model.name] = {"runs": runs, "summary": agg}
    return result


def render_md(result: dict) -> str:
    head = "| Модель | Прогонов | " + " | ".join(f"{k} (ср./мин.)" for k in METRICS) + " |"
    out = ["# Стабильность разметки и логов", "", head, "|---|---|" + "---|" * len(METRICS)]
    for model, r in result.items():
        cells = []
        for k in METRICS:
            a = r["summary"][k]
            cells.append("—" if a is None else f"{a['mean']:.2f} / {a['min']:.2f}")
        out.append(f"| {model} | {len(r['runs'])} | " + " | ".join(cells) + " |")
    out += ["", "Минимум важнее среднего: им платят в конкретном прогоне.", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    runs = Path(a.runs)
    if not runs.is_dir():
        print(f"нет каталога {runs}", file=sys.stderr)
        return 2
    result = measure(runs)
    if a.md:
        Path(a.md).write_text(render_md(result), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2) if a.json else render_md(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
