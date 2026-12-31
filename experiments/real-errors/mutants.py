#!/usr/bin/env python3
"""Часть 2: по одной внесённой ошибке в нынешний код; кто её увидит — тесты проекта или доказательства.

    python3 mutants.py --repo … --work … [--jobs 4]     → results-mutants.json, report-mutants.md

Прерванный прогон продолжается: готовые ошибки лежат в work/mutants.jsonl.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import tempfile
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lab import CASES, HERE, bad, forms, load, run_tests, save, show, tree, verdict
from grace7_lib.faults import mutants
from run import MUTANT_MODULES, head_case, own_tests, read_json

RULE = {"adds": 0.05, "min_seen": 100}
PER_MODULE, SEED = 30, 20261231


def sample(repo: Path, head: str) -> list[dict]:
    """Поровну на модуль: иначе две трети выборки дал бы один water.py."""
    out = []
    for m in MUTANT_MODULES:
        found = [{"id": f"{m}-{i:04d}", "module": m, **x} for i, x in enumerate(mutants(show(repo, head, f"src/geosite/{m}.py")), 1)]
        out += sorted(random.Random(f"{SEED}-{m}").sample(found, min(PER_MODULE, len(found))), key=lambda x: x["id"])
    return out


def sets_for(runs: Path, module: str) -> list[Path]:
    return [d.parent for d in sorted(runs.glob(f"head-{module}/*/r1/evidence/done.json")) if load(d)["usable"]]


def look(root: Path, c: dict, sets: list[Path], wrap: str, timeout: int = 900) -> dict:
    r = run_tests(root, [*c["old_tests"], *(t for d in sets for t in own_tests(d, "test_scenario.py"))], sets, wrap, timeout)
    own = {n: x for n, x in r["tests"].items() if "test_scenario.py" not in n}  # чужой сценарий без assert — не тест проекта
    red = []
    for d, lg in zip(sets, r["logs"]):
        v = verdict(forms(read_json(d / "claims.json"))[0], [lg])
        red.append({k for k, (ok, _) in v.items() if not ok})
    return {"failed": bad(own), "red": red, "hung": r["rc"] is None}


def try_one(repo: Path, work: Path, m: dict, c: dict, base: dict, sets: list[Path], wrap: str) -> dict:
    with tempfile.TemporaryDirectory(dir=work) as td:
        root = Path(td) / "p"
        shutil.copytree(tree(repo, work, c["base"], c["base"]), root)
        (root / f"src/geosite/{m['module']}.py").write_text(m["source"], encoding="utf-8")
        x = look(root, c, sets, wrap)
        tests = "зависание" if x["hung"] else "свои" if x["failed"] - base["failed"] else ""
        if not tests:  # тесты модуля промолчали — даём слово всему набору, иначе занизим тесты
            full = run_tests(root, ["tests"], wrap=wrap, timeout=1800)
            tests = "зависание" if full["rc"] is None else "весь набор" if bad(full["tests"]) - base["full"] else ""
    models = {d.parts[-3]: sorted(r - b) for d, r, b in zip(sets, x["red"], base["red"])} if not x["hung"] else {}
    return {**{k: m[k] for k in ("id", "module", "line", "kind", "before", "after")}, "tests": tests, "evidence": {k: v for k, v in models.items() if v}}


def analyse(rows: list[dict]) -> dict:
    ts, ev = [bool(r["tests"]) for r in rows], [bool(r["evidence"]) for r in rows]
    seen, only = sum(a or b for a, b in zip(ts, ev)), sum(b and not a for a, b in zip(ts, ev))
    verdict_ = "вывода нет" if seen < RULE["min_seen"] else "добавляют" if only / seen >= RULE["adds"] else "почти ничего не добавляют"
    return {"faults": len(rows), "tests": sum(ts), "evidence": sum(ev), "only_evidence": only, "seen": seen, "nobody": len(rows) - seen, "verdict": verdict_}


def report(rows: list[dict], s: dict) -> str:
    out = ["# Внесённые ошибки: тесты проекта и доказательства", "",
           f"Внесено {s['faults']}, хоть кто-то увидел {s['seen']}, никто — {s['nobody']} (часть из них ничего не меняет в ответе).", "",
           "| Кто увидел | Ошибок |", "|---|---|", f"| тесты проекта | {s['tests']} |", f"| доказательства хотя бы одной модели | {s['evidence']} |",
           f"| **только доказательства** | **{s['only_evidence']}** |", "", f"Добавляют ли доказательства к тестам проекта: **{s['verdict']}**.", "",
           "| Модуль | Внесено | Тесты | Доказательства | Только доказательства |", "|---|---|---|---|---|"]
    for m in dict.fromkeys(r["module"] for r in rows):
        x = analyse([r for r in rows if r["module"] == m])
        out.append(f"| {m} | {x['faults']} | {x['tests']} | {x['evidence']} | {x['only_evidence']} |")
    out += ["", "По видам: " + ", ".join(f"{k} — {n}" for k, n in Counter(r["kind"] for r in rows).most_common()) + ".", "",
            "## Только доказательства", "", "Прочитать глазами: видна ли разница пользователю.", ""]
    out += [f"- `{r['module']}.py:{r['line']}` {r['kind']}: `{r['before'][:80]}` → `{r['after'][:80]}` — {json.dumps(r['evidence'], ensure_ascii=False)}"
            for r in rows if r["evidence"] and not r["tests"]] or ["Нет."]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--runs-dir", type=Path, default=HERE / "runs")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--wrap", default="")
    ap.add_argument("--list", action="store_true", help="только показать выборку")
    a = ap.parse_args()
    head = load(CASES)["head"]
    picked = sample(a.repo, head)
    if a.list:
        print("\n".join(f"{m['id']} строка {m['line']} {m['kind']}: {m['before'][:60]!r} → {m['after'][:60]!r}" for m in picked) + f"\nвсего {len(picked)}")
        return
    cases = {m: head_case(a.repo, head, m) for m in MUTANT_MODULES}
    sets = {m: sets_for(a.runs_dir, m) for m in MUTANT_MODULES}
    if none := [m for m in sets if not sets[m]]:
        print("нет пригодных доказательств, модули пропущены:", ", ".join(none))
    root = tree(a.repo, a.work, head, head)
    full = bad(run_tests(root, ["tests"], wrap=a.wrap, timeout=1800)["tests"])
    base = {m: look(root, cases[m], sets[m], a.wrap) | {"full": full} for m in MUTANT_MODULES if sets[m]}
    journal, lock = a.work / "mutants.jsonl", threading.Lock()
    done = {r["id"]: r for r in map(json.loads, journal.read_text(encoding="utf-8").splitlines())} if journal.is_file() else {}

    def go(m: dict) -> dict:
        if m["id"] in done:
            return done[m["id"]]
        r = try_one(a.repo, a.work, m, cases[m["module"]], base[m["module"]], sets[m["module"]], a.wrap)
        with lock, open(journal, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(r["id"], r["tests"] or "тесты молчат", "| доказательства:", ", ".join(r["evidence"]) or "молчат", flush=True)
        return r
    with ThreadPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(go, [m for m in picked if sets[m["module"]]]))
    s = analyse(rows)
    save(HERE / "results-mutants.json", {"rule": RULE, "summary": s, "skipped_modules": none, "rows": rows})
    (HERE / "report-mutants.md").write_text(report(rows, s), encoding="utf-8")
    print(report(rows, s))


if __name__ == "__main__":
    main()
