"""Прогон сравнения по протоколу из README.md: results.json и report.md. --check сверяет с сохранённым."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / "tools" / "grace7"
sys.path.insert(0, str(TOOLS))
import grace7  # noqa: E402

EX = TOOLS / "examples"
SCENARIOS = {"mini": f"{sys.executable} {EX}/run_mini.py {{root}}",
             "backlog": f"{sys.executable} {EX}/run_backlog.py 1 {{root}}/logs/run.jsonl",
             "etl": f"{sys.executable} {EX}/run_etl.py {{root}}/logs --healthy"}
# Разведка после результата, в протоколе её не было: что останется, если писать тесты только на обычный ход работы.
HAPPY = {"test_defaults", "test_put_returns_checksum", "test_success_removes_file", "test_queue_is_drained_within_capacity",
         "test_every_good_invoice_is_loaded_in_batches"}
LABELS = ("требование", "поведение", "отчёт")


def measure() -> list[dict]:
    labels, rows = json.loads((HERE / "labels.json").read_text(encoding="utf-8")), []
    for name, scenario in SCENARIOS.items():
        root = EX / name
        faults = grace7.collect(root, ("emit",), ("src/log.py",), None, 1)
        keys = ("id", "file", "line", "kind", "before", "after")
        if [{k: m[k] for k in keys} for m in faults] != [{k: x[k] for k in keys} for x in labels[name]]:
            sys.exit(f"{name}: код примера изменился, разметка labels.json устарела — разметь заново до прогона")
        got, bad = grace7.compare(root, faults, "docs/requirements-registry.jsonl", "logs/run.jsonl", scenario,
                                  f"{sys.executable} {HERE}/subjects/test_{name}.py")
        if bad:
            sys.exit(f"{name}: {bad[0].message}")
        rows += [{"subject": name, "label": x["label"], **r} for r, x in zip(got, labels[name])]
    return rows


def render(rows: list[dict]) -> str:
    cols = [("faults", "Ошибок"), ("tests", "Тесты"), ("trace", "Доказательства"), ("smoke", "Сценарий упал"), ("only_tests", "Только тесты"),
            ("only_trace", "Только доказательства"), ("only_smoke", "Только падение"), ("none", "Никто")]
    out = ["# Результат", "", "<!-- собрано run.py; руками не править -->", "",
           "| Разметка | " + " | ".join(c for _, c in cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for label in (*LABELS, None):
        s = grace7.summary([r for r in rows if label in (None, r["label"])])
        out.append(f"| {label or 'всего'} | " + " | ".join(str(s[k]) for k, _ in cols) + " |")
    for title, pick in (("Поймали только доказательства", lambda r: r["trace"] and not r["tests"]),
                        ("Пропустили и тесты, и доказательства", lambda r: not (r["tests"] or r["trace"]))):
        out += ["", f"## {title}", ""]
        out += [f"- `{r['subject']}` {r['id']}, {r['file']}:{r['line']}, {r['label']}: `{r['before'][:70]}` → `{r['after'][:70]}`"
                + (" — сценарий упал" if r["smoke"] else "") for r in rows if pick(r)] or ["Нет."]
    out += ["", "## Разведка после результата: только тесты обычного хода", "",
            "| Разметка | Ошибок | Тесты пропустили | Из них поймали доказательства |", "|---|---|---|---|"]
    for label in LABELS:
        part = [r for r in rows if r["label"] == label]
        missed = [r for r in part if not HAPPY & set(r["failed"])]
        out.append(f"| {label} | {len(part)} | {len(missed)} | {sum(r['trace'] for r in missed)} |")
    out += ["", "## Тесты, которые ни разу не поймали ошибку в одиночку", ""]
    for name in SCENARIOS:
        lazy = grace7.summary([r for r in rows if r["subject"] == name])["tests_never_alone"]
        out += [f"- `{name}`: {', '.join(f'`{t}`' for t in lazy) or 'таких нет'}"]
    return "\n".join(out) + "\n"


def main() -> int:
    rows = measure()
    results, report = json.dumps(rows, ensure_ascii=False, indent=1) + "\n", render(rows)
    if "--check" in sys.argv[1:]:
        same = (HERE / "results.json").read_text(encoding="utf-8") == results and (HERE / "report.md").read_text(encoding="utf-8") == report
        print("совпадает с сохранённым" if same else "РАСХОДИТСЯ с сохранённым: запусти run.py и посмотри разницу")
        return 0 if same else 1
    (HERE / "results.json").write_text(results, encoding="utf-8")
    (HERE / "report.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
