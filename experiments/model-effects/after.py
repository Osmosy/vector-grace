#!/usr/bin/env python3
"""Разбор ПОСЛЕ результата, по сохранённым results-*.json. В протоколе его не было: это повод для вопросов, а не вывод.

    python3 after.py
"""
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import sign_test  # noqa: E402

rows = [r for r in json.loads((HERE / "results-counterexample.json").read_text(encoding="utf-8"))["rows"] if r["valid"]]
print("Доказательства и тесты: отдельно прогоны, где другая модель тесты действительно сдала\n")
print("| Прогоны | Настоящих ошибок | Поймали тесты | Пропустили тесты | Из них поймали доказательства |\n|---|---|---|---|---|")
for title, part in (("с тестами", [r for r in rows if r["tests_fair"]]), ("без тестов", [r for r in rows if not r["tests_fair"]])):
    s = {k: sum(r[k] for r in part) for k in ("real", "tests", "tests_missed", "trace_of_missed")}
    print(f"| {title} ({len(part)}) | {s['real']} | {s['tests']} ({s['tests'] / s['real']:.0%}) | {s['tests_missed']} | {s['trace_of_missed']} |")
s = {k: sum(r[k] for r in rows) for k in ("faults", "real", "false_alarms", "trace", "smoke")}
print(f"\nТревоги доказательств: {s['trace']} на настоящих ошибках, {s['false_alarms']} на {s['faults'] - s['real']} остальных. "
      f"Сценарий упал на {s['smoke']} настоящих ошибках: это заслуга запуска.")
passport = {(r["model"], r["task"], r["run"], r["arm"]): r for r in json.loads((HERE / "results-passport.json").read_text(encoding="utf-8"))["rows"]}
print("\nНадёжность, парные сравнения:")
for a, b in (("none", "generic"), ("none", "serious"), ("generic", "serious"), ("none", "toy")):
    d = [passport[(*k[:3], b)]["robust"] - r["robust"] for k, r in passport.items() if k[3] == a and r["valid"] and passport[(*k[:3], b)]["valid"]]
    up, down = sum(x > 1e-9 for x in d), sum(x < -1e-9 for x in d)
    print(f"- {a} → {b}: {mean(d):+.0%}, лучше {up}, хуже {down}, поровну {len(d) - up - down}, p = {sign_test(up, down):.3f}")
