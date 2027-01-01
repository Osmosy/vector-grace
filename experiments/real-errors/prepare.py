#!/usr/bin/env python3
"""Без моделей: проверяет, что каждая ошибка из cases.json действительно воспроизводится. Пишет cases-checked.json.

    python3 prepare.py --repo ПУТЬ/vector-geo-site --work /tmp/real-errors [--jobs 4]

Случай годен, если есть тест, который падает по AssertionError на коде до исправления и проходит после.
Падение на импорте или на незнакомом параметре — это новый интерфейс, а не пойманная ошибка.
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lab import CASES, CHECKED, bad, load, run_tests, save, tree


MAX_OLD_FAILED = 0.1
# Тесты, которые меняют цвет, но расчёта не касаются: список версий, перечень кодов, готовый файл примера.
NOT_THE_ERROR = {"test_algo_is_built_from_module_versions", "test_reasons_cover_tz_list", "test_bend_kind_reaches_example"}

WRONG_TEST = "цвет меняет только тест, который не касается расчёта"


def real(tests: list[str]) -> list[str]:
    return sorted(t for t in tests if t.split("::")[-1].split("[")[0] not in NOT_THE_ERROR)


def check(repo: Path, work: Path, c: dict, wrap: str = "") -> dict:
    old = run_tests(tree(repo, work, c["base"], c["base"]), c["old_tests"], wrap=wrap) if c["old_tests"] else {"tests": {}, "rc": 5}
    before = run_tests(tree(repo, work, c["base"], c["fix"]), c["fix_tests"], wrap=wrap, shim=True)["tests"] if c["fix_tests"] else {}
    after = run_tests(tree(repo, work, c["fix"], c["fix"]), c["fix_tests"], wrap=wrap, shim=True)["tests"] if c["fix_tests"] else {}
    turned = {n: r["error"] for n, r in before.items() if r["outcome"] == "failed" and after.get(n, {}).get("outcome") == "passed"}
    asserted = [n for n, e in turned.items() if e == "AssertionError"]
    seen = real(asserted)
    dropped = {"trigger_before_review": sorted(asserted)} if len(seen) != len(asserted) else {}
    files = {n for n in before if before[n]["error"] == "CollectError"}
    why = ""
    if not c["modules"]:
        why = "исправление не трогает код расчёта"
    elif not any(r["outcome"] == "passed" for r in old["tests"].values()):
        why = "прежние тесты не запустились"
    elif asserted and not seen:
        why = WRONG_TEST
    elif not seen:
        why = "новые тесты не загружаются на старом коде" if files else "нет теста, который падает до и проходит после по AssertionError"
    return {**c, "usable": not why, "why": why, "trigger": seen, "other_failures": {n: e for n, e in sorted(turned.items()) if e != "AssertionError"},
            "old_passed": sum(r["outcome"] == "passed" for r in old["tests"].values()), "old_failed": sorted(bad(old["tests"])), **dropped}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--wrap", default="")
    ap.add_argument("--only", default="", help="номера случаев через запятую — для пробы; файл тогда не пишется")
    a = ap.parse_args()
    data, only = load(CASES), {x for x in a.only.split(",") if x}
    todo = [c for c in data["cases"] if not only or c["id"] in only]
    with ThreadPoolExecutor(a.jobs) as pool:
        out = list(pool.map(lambda c: check(a.repo, a.work, c, a.wrap), todo))
    for c in out:
        print(c["id"], " ".join(c["errata"]), "|", f"годен, воспроизводящих тестов {len(c['trigger'])}" if c["usable"] else f"НЕ годен: {c['why']}",
              "| прежних тестов прошло", c["old_passed"], "упало", len(c["old_failed"]), "| другое падение:", len(c["other_failures"]))
    passed, failed = sum(c["old_passed"] for c in out), sum(len(c["old_failed"]) for c in out)
    if failed > MAX_OLD_FAILED * (passed + failed):
        print(f"СТОП: из прежних тестов упало {failed} из {passed + failed}. Скорее всего, не установлены библиотеки проекта; cases-checked.json не записан.")
        sys.exit(3)
    print("годных:", sum(c["usable"] for c in out), "из", len(out))
    if not only:
        save(CHECKED, {**data, "cases": out})


if __name__ == "__main__":
    main()
