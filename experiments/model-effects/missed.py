#!/usr/bin/env python3
"""Разбор ПОСЛЕ результата: какие настоящие ошибки доказательства пропускают и на каких лишних краснеют. Минут 10.

    python3 missed.py [--wrap "unshare -rn"]      # запускает код моделей, как и measure.py
"""
import argparse
import collections
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import HERE, failed, grace7, methods  # noqa: E402
from measure import SAMPLE, SEED, done  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--wrap", default="")
wrap = ap.parse_args().wrap
for k in [k for k in os.environ if any(x in k.upper() for x in ("KEY", "TOKEN", "SECRET", "PASSWORD"))]:
    del os.environ[k]
os.environ["MODEL_WRAP"] = wrap
count = {t: collections.Counter() for t in ("поймано", "пропущено", "лишняя тревога")}
for root in sorted((HERE / "runs/counterexample").resolve().glob("*/*/r*/*")):
    if root.name == "tests" or done(root)["problems"]:
        continue
    oracle = HERE / "tasks" / root.parts[-3] / "oracle.py"
    with tempfile.TemporaryDirectory() as td:
        names = methods(oracle)
        bad = failed(root, oracle, names, wrap)
        plan, copy = Path(td) / "plan.json", Path(td) / "project"
        plan.write_text(json.dumps({"oracle": [str(oracle), [n for n in names if n not in bad]]}), encoding="utf-8")
        shutil.copytree(root, copy, ignore=shutil.ignore_patterns("turn-*.md", "app.raw.py", "done.json", "logs", "__pycache__"))
        rows, _ = grace7.compare(copy, grace7.collect(copy, ("emit",), ("src/log.py",), SAMPLE, SEED), "docs/requirements-registry.jsonl", "logs/run.jsonl",
                                 f"{wrap} {sys.executable} {HERE}/scenario.py {{root}}".strip(), f"{sys.executable} {HERE}/judge.py {plan}", timeout=40)
    for r in rows:
        what = "результат не дошёл до ответа" if r["kind"] == "возврат" or r["kind"] == "удалён вызов" and ".append(" in r["before"] else r["kind"]
        if r["tests"] and not r["smoke"]:
            count["поймано" if r["trace"] else "пропущено"][what] += 1
        elif r["trace"]:
            count["лишняя тревога"][what] += 1
print("| Вид ошибки | Поймано | Пропущено | Лишняя тревога |\n|---|---|---|---|")
for k in sorted({k for c in count.values() for k in c}, key=lambda k: -count["пропущено"][k]):
    print(f"| {k} | {count['поймано'][k]} | {count['пропущено'][k]} | {count['лишняя тревога'][k]} |")
print("\nБез ошибок, на которых упал сценарий.")
