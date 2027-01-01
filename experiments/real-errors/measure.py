#!/usr/bin/env python3
"""Часть 1: поймала ли проверка настоящую ошибку. Ключ API не нужен, сеть не нужна.

    python3 measure.py --repo … --work … [--jobs 4]     → results-cases.json, report-cases.md

Поймано = проверка красная на коде до исправления и зелёная после. Красная на обоих — лишняя тревога.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lab import CHECKED, HERE, bad, forms, load, run_tests, save, sign_test, tree, verdict
from run import own_tests, read_json, short

RULE = {"min_cases": 12, "catches": 0.20, "nothing": 0.05, "gain": 0.10, "p": 0.05, "max_lost": 1 / 3}


def flips(before: dict, after: dict) -> dict[str, str]:
    return {k: why for k, (ok, why) in before.items() if not ok and after.get(k, (False, ""))[0]}


def cell(repo: Path, work: Path, c: dict, d: Path, wrap: str) -> dict:
    done = load(d / "done.json")
    out = {k: done[k] for k in ("case", "model", "run", "arm", "usable")} | {"tokens": sum(done["usage"].values()), "cut": done.get("finish", []).count("length")}
    if not done["usable"]:
        return out
    declared = set(read_json(d / "bugs.json") or {})
    before, after = tree(repo, work, c["base"], c["base"]), tree(repo, work, c["fix"], c["base"])
    if done["arm"] == "tests":
        b, f = (run_tests(r, own_tests(d, "test_model.py"), wrap=wrap)["tests"] for r in (before, after))
        red, still = bad(b), bad(f)
        got = {n: b[n]["error"] for n in red if f.get(n, {}).get("outcome") == "passed"}
        return out | {"checks": len(b), "caught": got, "false": len(red & still), "declared_hit": sum(short(n) in declared for n in got), "declared": len(declared)}
    fzs, _ = forms(read_json(d / "claims.json"))
    old = [*c["old_tests"], *own_tests(d, "test_scenario.py")]
    b1, f1 = (run_tests(r, old, [d], wrap)["logs"][0] for r in (before, after))
    # те же утверждения, но среди входов есть воспроизводящие ошибку: верхняя граница, обычно таких входов нет
    b2, f2 = (run_tests(tree(repo, work, s, c["fix"]), c["trigger"], [d], wrap, shim=True)["logs"][0] for s in (c["base"], c["fix"]))
    vb, vf = verdict(fzs, [b1]), verdict(fzs, [f1])
    got = flips(vb, vf)
    return out | {"checks": len(vb), "caught": got, "false": sum(not ok and not vf[k][0] for k, (ok, _) in vb.items()),
                  "declared_hit": sum(k in declared for k in got), "declared": len(declared),
                  "caught_on_trigger": flips(verdict(fzs, [b1, b2]), verdict(fzs, [f1, f2]))}


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def analyse(cells: list[dict]) -> dict:
    """Единица — случай: прогоны одного случая похожи друг на друга, и считать их отдельными наблюдениями нельзя."""
    by: dict[str, dict[str, list[dict]]] = {}
    for x in cells:
        by.setdefault(x["case"], {"evidence": [], "tests": []})[x["arm"]].append(x)
    rows, lost = [], sum(not x["usable"] for x in cells)
    for cid, arms in sorted(by.items()):
        ev, ts = ([x for x in arms[k] if x["usable"]] for k in ("evidence", "tests"))
        if ev and ts:
            rows.append({"case": cid, "evidence": mean(bool(x["caught"]) for x in ev), "tests": mean(bool(x["caught"]) for x in ts),
                         "trigger": mean(bool(x["caught_on_trigger"]) for x in ev), "n": [len(ev), len(ts)]})
    e, t = mean(r["evidence"] for r in rows), mean(r["tests"] for r in rows)
    win, loss = sum(r["evidence"] > r["tests"] for r in rows), sum(r["evidence"] < r["tests"] for r in rows)
    p = sign_test(win, loss)
    enough = len(rows) >= RULE["min_cases"] and lost <= RULE["max_lost"] * len(cells)
    q1 = "вывода нет" if not enough else "ловят" if e >= RULE["catches"] else "почти не ловят" if e < RULE["nothing"] else "ловят изредка"
    diff = e - t
    q2 = ("вывода нет" if not enough else "доказательства лучше" if diff >= RULE["gain"] and p < RULE["p"] else
          "тесты лучше" if -diff >= RULE["gain"] and p < RULE["p"] else "заметной разницы нет")
    return {"cases": rows, "lost": lost, "cells": len(cells), "evidence": e, "tests": t, "trigger": mean(r["trigger"] for r in rows),
            "wins": win, "losses": loss, "p": p, "q1": q1, "q2": q2}


def report(cells: list[dict], s: dict, errata: dict[str, list[str]]) -> str:
    pc = lambda x: f"{x:.0%}"
    out = ["# Настоящие ошибки: доказательства и новые тесты", "", f"Случаев в счёте: {len(s['cases'])}; веток: {s['cells']}, непригодных: {s['lost']}.", "",
           "| Вопрос | Итог |", "|---|---|",
           f"| Ловят ли доказательства то, что пропустили тесты проекта | **{s['q1']}**: {pc(s['evidence'])} |",
           f"| Доказательства против новых тестов той же модели | **{s['q2']}**: {pc(s['evidence'])} и {pc(s['tests'])}; лучше {s['wins']}, хуже {s['losses']}, p = {s['p']:.3f} |",
           f"| Те же доказательства, когда среди входов есть воспроизводящий ошибку | {pc(s['trigger'])} (верхняя граница, вывода по ней не делаем) |", "",
           "| Случай | Ошибки | Доказательства | Новые тесты | С нужным входом |", "|---|---|---|---|---|"]
    out += [f"| {r['case']} | {' '.join(errata.get(r['case'], []))} | {pc(r['evidence'])} из {r['n'][0]} | {pc(r['tests'])} из {r['n'][1]} | {pc(r['trigger'])} |" for r in s["cases"]]
    out += ["", "| Модель | Ветка | Годных | Поймали | Проверок в среднем | Лишних тревог | Обрезанных ответов | Токенов |", "|---|---|---|---|---|---|---|---|"]
    for m, arm in sorted({(x["model"], x["arm"]) for x in cells}):
        xs = [x for x in cells if (x["model"], x["arm"]) == (m, arm)]
        ok = [x for x in xs if x["usable"]]
        out.append(f"| {m} | {arm} | {len(ok)} из {len(xs)} | {sum(bool(x['caught']) for x in ok)} | {mean(x['checks'] for x in ok):.1f} | "
                   f"{mean(x['false'] for x in ok):.1f} | {sum(x.get('cut', 0) for x in xs)} | {mean(x['tokens'] for x in xs):.0f} |")
    out += ["", "## Что именно поймано", "", "Прочитать глазами: случай засчитан по смене цвета, а не по смыслу.", ""]
    out += [f"- {x['case']} {x['model']} r{x['run']} {x['arm']}: `{k}` — {why[:200]}" for x in cells if x["usable"] for k, why in x["caught"].items()] or ["Ничего."]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--runs-dir", type=Path, default=HERE / "runs")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--wrap", default="")
    a = ap.parse_args()
    cases = {c["id"]: c for c in load(CHECKED)["cases"] if c["usable"]}
    todo = [d.parent for d in sorted(a.runs_dir.glob("*/*/r*/*/done.json")) if d.relative_to(a.runs_dir).parts[0] in cases]
    for c in cases.values():
        for code, tests in ((c["base"], c["base"]), (c["fix"], c["base"]), (c["base"], c["fix"]), (c["fix"], c["fix"])):
            tree(a.repo, a.work, code, tests)
    with ThreadPoolExecutor(a.jobs) as pool:
        cells = list(pool.map(lambda d: cell(a.repo, a.work, cases[d.relative_to(a.runs_dir).parts[0]], d, a.wrap), todo))
    s = analyse(cells)
    save(HERE / "results-cases.json", {"rule": RULE, "summary": s, "cells": cells})
    text = report(cells, s, {k: c["errata"] for k, c in cases.items()})
    (HERE / "report-cases.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
