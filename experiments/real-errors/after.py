#!/usr/bin/env python3
"""Разбор после результата: откуда взялись поимки. Считает по results-*.json и runs/, проект и модели не нужны."""
from __future__ import annotations

from collections import Counter

from lab import HERE, load


def part1(cells: list[dict]) -> dict:
    ok = [x for x in cells if x["usable"]]
    pairs: dict[tuple, dict] = {}
    for x in ok:
        pairs.setdefault((x["case"], x["model"], x["run"]), {})[x["arm"]] = bool(x["caught"])
    both = Counter((p["evidence"], p["tests"]) for p in pairs.values() if len(p) == 2)
    ev = [x for x in ok if x["arm"] == "evidence"]
    return {"flips": sum(len(x["caught"]) for x in ok), "flips_declared": sum(x["declared_hit"] for x in ok), "declared": sum(x["declared"] for x in ok),
            "pairs": {"обе": both[True, True], "только доказательства": both[True, False], "только тесты": both[False, True], "никто": both[False, False]},
            "evidence_hits": sum(bool(x["caught"]) for x in ev),
            "evidence_hits_with_own_scenario": sum(bool(x["caught"]) and (HERE / "runs" / x["case"] / x["model"] / f"r{x['run']}" / "evidence/test_scenario.py").is_file() for x in ev),
            "trigger_adds": sum(bool(x["caught_on_trigger"]) and not x["caught"] for x in ev)}


def part2(rows: list[dict]) -> dict:
    only = [r for r in rows if r["evidence"] and not r["tests"]]
    return {"only": len(only), "by_model": dict(Counter(m for r in only for m in r["evidence"])), "lines": len({(r["module"], r["line"]) for r in only}),
            "sets_with_own_scenario": len(list((HERE / "runs").glob("head-*/*/r1/evidence/test_scenario.py")))}


def main() -> None:
    a, b = part1(load(HERE / "results-cases.json")["cells"]), part2(load(HERE / "results-mutants.json")["rows"])
    print(f"Часть 1. Проверок сменили цвет: {a['flips']}, из них модель заранее назвала ошибкой кода: {a['flips_declared']} (всего названо {a['declared']}).")
    print("Пары прогонов: " + ", ".join(f"{k} — {v}" for k, v in a["pairs"].items()) + ".")
    print(f"Веток с поимкой по доказательствам: {a['evidence_hits']}, из них со своим сценарием: {a['evidence_hits_with_own_scenario']}. Вход, воспроизводящий ошибку, добавил поимок: {a['trigger_adds']}.")
    print(f"Часть 2. Только доказательства: {b['only']} ошибок в {b['lines']} строках кода; по моделям: {b['by_model']}. Наборов со своим сценарием: {b['sets_with_own_scenario']} из 20.")


if __name__ == "__main__":
    main()
