#!/usr/bin/env python3
"""Разбор ПОСЛЕ результата замера 3: где внесена ошибка и чем она поймана. Минут 10.

    python3 crashes.py [--wrap "unshare -rn"]      # запускает код моделей, как и measure.py

Падение внутри `prove` или на `assert` — тоже поимка доказательством, но measure.py относит его к «сценарий упал».
"""
import argparse
import ast
import collections
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import HERE, failed, grace7, methods, sh  # noqa: E402
from measure import SAMPLE, SEED, done  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--wrap", default="")
wrap = ap.parse_args().wrap
for k in [k for k in os.environ if any(x in k.upper() for x in ("KEY", "TOKEN", "SECRET", "PASSWORD"))]:
    del os.environ[k]
os.environ["MODEL_WRAP"] = wrap


def answers(copy: Path) -> str:
    return sh([str(HERE / "outputs.py"), str(copy)], copy, wrap=wrap)[1].rsplit("ОТВЕТЫ ", 1)[-1]


total, pairs = collections.defaultdict(collections.Counter), {}
for root in sorted((HERE / "runs/returned").resolve().glob("*/*/r*/*")):
    if root.name == "tests" or done(root)["problems"]:
        continue
    oracle, names = HERE / "tasks" / root.parts[-3] / "oracle.py", methods(HERE / "tasks" / root.parts[-3] / "oracle.py")
    mine = collections.Counter()
    with tempfile.TemporaryDirectory() as td:
        bad = failed(root, oracle, names, wrap)
        plan, copy = Path(td) / "plan.json", Path(td) / "project"
        plan.write_text(json.dumps({"oracle": [str(oracle), [n for n in names if n not in bad]]}), encoding="utf-8")
        shutil.copytree(root, copy, ignore=shutil.ignore_patterns("turn-*.md", "app.raw.py", "done.json", "logs", "__pycache__"))
        faults = grace7.collect(copy, ("emit",), ("src/log.py",), SAMPLE, SEED)
        rows, _ = grace7.compare(copy, faults, "docs/requirements-registry.jsonl", "logs/run.jsonl",
                                 f"{wrap} {sys.executable} {HERE}/scenario.py {{root}}".strip(), f"{sys.executable} {HERE}/judge.py {plan}", timeout=40)
        clean = (copy / "src/app.py").read_text(encoding="utf-8")
        right = answers(copy)
        prove = [(n.lineno, n.end_lineno) for n in ast.parse(clean).body if isinstance(n, ast.FunctionDef) and n.name == "prove"]
        for r, m in zip(rows, faults):
            if not r["tests"]:
                continue
            where = "prove" if root.name == "returned" and any(a <= r["line"] <= b for a, b in prove) else "решение"
            how = "запись в логе" if r["trace"] else "пропущено, хотя ответ изменился"
            if not r["trace"] and not r["smoke"]:
                (copy / "src/app.py").write_text(m["source"], encoding="utf-8")
                if answers(copy) == right:
                    how = "на входах прогона не проявилась"
                (copy / "src/app.py").write_text(clean, encoding="utf-8")
            if r["smoke"]:
                (copy / "src/app.py").write_text(m["source"], encoding="utf-8")
                _, out = sh([str(HERE / "scenario.py"), str(copy)], copy, wrap=wrap)
                (copy / "src/app.py").write_text(clean, encoding="utf-8")
                how = "упало в проверке ответа" if "AssertionError" in out or re.search(r'app\.py", line \d+, in prove', out) else "упало в решении"
            mine[where, how] += 1
    for k, n in mine.items():
        total[root.name][k] += n
    n = sum(v for (w, _), v in mine.items() if w == "решение")
    pairs.setdefault(root.parts[-4:-1], {})[root.name] = (mine["решение", "запись в логе"] / n, (mine["решение", "запись в логе"] + mine["решение", "упало в проверке ответа"]) / n) if n else None
hows = ("запись в логе", "упало в проверке ответа", "упало в решении", "на входах прогона не проявилась", "пропущено, хотя ответ изменился")
print("| Ветка | Где внесена | Настоящих | " + " | ".join(hows) + " |\n|---" + "|---" * (len(hows) + 2) + "|")
for arm, c in total.items():
    for where in ("решение", "prove"):
        n = sum(c[where, h] for h in hows)
        if n:
            print(f"| {arm} | {where} | {n} | " + " | ".join(f"{c[where, h]} ({c[where, h] / n:.0%})" for h in hows) + " |")
from measure import verdict  # noqa: E402
good = [p for p in pairs.values() if p.get("plain") and p.get("returned")]
for i, title in ((0, "только запись в логе"), (1, "запись в логе или падение в проверке ответа")):
    v = verdict([(p["plain"][i], p["returned"][i]) for p in good], len(pairs))
    print(f"\nОшибки в решении, {title}: {v['without']:.0%} → {v['with']:.0%}, лучше {v['wins']}, хуже {v['losses']}, поровну {v['ties']}, p = {v['p']:.3f}, пар {v['pairs']}")
