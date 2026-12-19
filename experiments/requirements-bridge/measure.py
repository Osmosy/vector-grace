#!/usr/bin/env python3
"""Насколько требование переводимо в инвариант: расхождение независимых формализаций.

Каждая формализация — модуль с READING (прочтение словами) и reject(case, tz) -> bool.
Все прогоняются на общей таблице сценариев. Сценарий, где формализации расходятся, —
найденная неоднозначность: вопрос, на который должен ответить человек. Доля таких
сценариев — числовая мера того, сколько абдукции требует перевод требования в инвариант.

ВНИМАНИЕ: формализации — исполняемый код. Если их пишут модели, запускай в песочнице.

python3 measure.py [--scenarios scenarios.json] [--dir formalizations] [--md report.md] [--emit-choices choices.json]
"""
from __future__ import annotations

import argparse
import importlib.util
import itertools
import json
import sys
from datetime import timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_forms(d: Path) -> dict:
    out = {}
    for f in sorted(d.glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"form_{f.stem}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out[f.stem] = mod
    return out


def parse_tz(s: str):
    sign = -1 if s.startswith("-") else 1
    h, m = s.lstrip("+-").split(":")
    return timezone(sign * timedelta(hours=int(h), minutes=int(m)))


def measure(scen: dict, forms: dict) -> dict:
    tz = parse_tz(scen.get("default_tz", "+00:00"))
    table = {}
    for c in scen["scenarios"]:
        table[c["id"]] = {}
        for name, mod in forms.items():
            try:
                table[c["id"]][name] = bool(mod.reject(c, tz))
            except Exception as e:  # noqa: BLE001 — сбой формализации тоже результат
                table[c["id"]][name] = f"ошибка: {e!r}"
    divergent = [sid for sid, row in table.items() if len({str(v) for v in row.values()}) > 1]
    pairs = {}
    for a, b in itertools.combinations(forms, 2):
        diff = sum(1 for row in table.values() if row[a] != row[b])
        pairs[f"{a}~{b}"] = round(diff / len(table), 3)
    return {"requirement": scen["requirement"], "scenarios": len(table), "formalizations": list(forms),
            "readings": {n: getattr(m, "READING", "") for n, m in forms.items()},
            "table": table, "divergent": divergent,
            "ambiguity": round(len(divergent) / len(table), 3) if table else None, "pairwise_disagreement": pairs}


def choices(scen: dict, res: dict) -> list[dict]:
    by_id = {c["id"]: c for c in scen["scenarios"]}
    out = []
    for sid in res["divergent"]:
        row = res["table"][sid]
        groups: dict[str, list[str]] = {}
        for name, v in row.items():
            groups.setdefault("отклонить" if v is True else "принять" if v is False else str(v), []).append(name)
        out.append({"question": f"{sid}: {by_id[sid]['title']} — отклонять?",
                    "options": [f"{k} ({', '.join(v)})" for k, v in sorted(groups.items())],
                    "scenario": {k: v for k, v in by_id[sid].items() if k not in ("id", "title")}})
    return out


def render_md(res: dict, scen: dict) -> str:
    names = res["formalizations"]
    by_id = {c["id"]: c for c in scen["scenarios"]}
    out = [f"# Мост «требование → инвариант»: «{res['requirement']}»", "",
           f"Формализаций: {len(names)}; сценариев: {res['scenarios']}; расходятся: {len(res['divergent'])} "
           f"(неоднозначность {res['ambiguity']:.0%}).", "", "## Прочтения", ""]
    out += [f"- **{n}**: {res['readings'][n]}" for n in names]
    out += ["", "## Таблица (✗ — отклонить, ✓ — принять)", "",
            "| Сценарий | " + " | ".join(names) + " | |", "|---|" + "---|" * len(names) + "---|"]
    for sid, row in res["table"].items():
        cells = ["✗" if row[n] is True else "✓" if row[n] is False else "!" for n in names]
        out.append(f"| {sid} {by_id[sid]['title']} | " + " | ".join(cells) + f" | {'**расходятся**' if sid in res['divergent'] else ''} |")
    out += ["", "## Попарное расхождение", ""] + [f"- {k}: {v:.0%}" for k, v in res["pairwise_disagreement"].items()]
    out += ["", "Каждый расходящийся сценарий — вопрос к человеку. `--emit-choices` выгружает их в формат "
            "`choices` для `grace7.py formalize --choices-from`.", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default=str(HERE / "scenarios.json"))
    ap.add_argument("--dir", default=str(HERE / "formalizations"))
    ap.add_argument("--md"); ap.add_argument("--emit-choices"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    scen = json.loads(Path(a.scenarios).read_text(encoding="utf-8"))
    forms = load_forms(Path(a.dir))
    if len(forms) < 2:
        print("нужно хотя бы две формализации", file=sys.stderr)
        return 2
    res = measure(scen, forms)
    if a.md:
        Path(a.md).write_text(render_md(res, scen), encoding="utf-8")
    if a.emit_choices:
        Path(a.emit_choices).write_text(json.dumps(choices(scen, res), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else render_md(res, scen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
