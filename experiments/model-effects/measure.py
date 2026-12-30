#!/usr/bin/env python3
"""Числа по собранным ответам: results-<замер>.json и report-<замер>.md. Правила решения — в README.md, они зашиты в RULE.

    python3 measure.py counterexample [--runs-dir runs] [--wrap "unshare -rn"]
    python3 measure.py passport
    python3 measure.py returned [--wrap "unshare -rn"]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import HERE, failed, grace7, install_app, methods, sign_test  # noqa: E402

RULE = {"gain": 0.10, "p": 0.05, "max_lost": 1 / 3, "min_pairs": 20}
SAMPLE, SEED = 60, 1


def reference(td: Path, name: str) -> Path:
    root = td / f"ref-{name}"
    if not root.is_dir():
        install_app(root, (HERE / "tasks" / name / "reference.py").read_text(encoding="utf-8"), name)
    return root


def verdict(pairs: list[tuple[float, float]], total: int) -> dict:
    """pairs — (без приёма, с приёмом) по каждой паре прогонов."""
    d = [b - a for a, b in pairs]
    wins, losses = sum(x > 0 for x in d), sum(x < 0 for x in d)
    out = {"pairs": len(pairs), "planned": total, "without": mean(a for a, _ in pairs) if pairs else None,
           "with": mean(b for _, b in pairs) if pairs else None, "gain": mean(d) if d else None,
           "wins": wins, "losses": losses, "ties": len(d) - wins - losses, "p": sign_test(wins, losses)}
    if len(pairs) < RULE["min_pairs"] or total - len(pairs) > total * RULE["max_lost"]:
        out["verdict"] = "вывода нет: мало пригодных пар"
    elif out["p"] < RULE["p"] and abs(out["gain"]) >= RULE["gain"]:
        out["verdict"] = "помогает" if out["gain"] > 0 else "вредит"
    else:
        out["verdict"] = "заметной разницы нет"
    return out


def done(p: Path) -> dict | None:
    return json.loads((p / "done.json").read_text(encoding="utf-8")) if (p / "done.json").is_file() else None


def lost_result(r: dict) -> bool:
    """Ошибка вида «результат не дошёл до ответа»: вернулось None или удалено добавление в ответ."""
    return r["kind"] == "возврат" or r["kind"] == "удалён вызов" and ".append(" in r["before"]


def measure_arm(root: Path, name: str, tests: Path, td: Path, wrap: str, kinds: bool = False) -> dict:
    info = done(root)
    if info is None or info["problems"]:
        return {"valid": False, "why": "нет ответа" if info is None else info["problems"][0][:200], "tokens": sum(info["usage"].values()) if info else 0}
    oracle, ref = HERE / "tasks" / name / "oracle.py", reference(td, name)
    all_oracle, mine = methods(oracle), methods(tests)
    good_oracle = [n for n in all_oracle if n not in failed(root, oracle, all_oracle, wrap)]
    fair = [n for n in mine if n not in failed(ref, tests, mine, wrap)]  # тест, который красный на эталоне, сам ошибочен
    good_tests = [n for n in fair if n not in failed(root, tests, fair, wrap)]
    plan = td / "plan.json"
    plan.write_text(json.dumps({"oracle": [str(oracle), good_oracle], "tests": [str(tests.resolve()), good_tests]}), encoding="utf-8")
    copy = td / "project"  # только то, что портим и запускаем: без ответов модели
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(root, copy, ignore=shutil.ignore_patterns("turn-*.md", "app.raw.py", "done.json", "logs", "__pycache__"))
    faults = grace7.collect(copy, ("emit",), ("src/log.py",), SAMPLE, SEED)
    rows, bad = grace7.compare(copy, faults, "docs/requirements-registry.jsonl", "logs/run.jsonl",
                               f"{wrap} {sys.executable} {HERE}/scenario.py {{root}}".strip(), f"{sys.executable} {HERE}/judge.py {plan}", timeout=40)
    if bad:
        return {"valid": False, "why": bad[0].message, "tokens": sum(info["usage"].values())}
    has = lambda r, who: any(x.startswith(who + ".") for x in r["failed"])
    real = [r for r in rows if has(r, "oracle")]  # ошибка настоящая, если её видят скрытые проверки требований
    missed = [r for r in real if not has(r, "tests")]
    lost = [r for r in real if lost_result(r)]
    more = {"lost_result": len(lost), "trace_of_lost_result": sum(r["trace"] for r in lost)} if kinds else {}
    return {"valid": bool(real), "why": "" if real else "ни одна ошибка не нарушает требований", "faults": len(rows), "real": len(real),
            "trace": sum(r["trace"] for r in real), "smoke": sum(r["smoke"] for r in real), "tests": len(real) - len(missed),
            "tests_missed": len(missed), "trace_of_missed": sum(r["trace"] for r in missed),
            "false_alarms": sum(r["trace"] and not has(r, "oracle") for r in rows),
            "oracle_ok": len(good_oracle), "oracle_all": len(all_oracle), "tests_fair": len(fair), "tests_all": len(mine),
            "problems_first": info["problems_first"], "repairs": info["repairs"], "tokens": sum(info["usage"].values()), **more}


def counterexample(base: Path, wrap: str, td: Path) -> tuple[dict, str]:
    rows = []
    for run in sorted(p for p in base.glob("*/*/r*") if p.is_dir()):
        model, name = run.parts[-3], run.parts[-2]
        for arm in ("plain", "counterexample"):
            rows.append({"model": model, "task": name, "run": run.name, "arm": arm, **measure_arm(run / arm, name, run / "tests/test_app.py", td, wrap)})
            print(f"{model} {name} {run.name} {arm}: " + (f"{rows[-1]['trace']}/{rows[-1]['real']}" if rows[-1]["valid"] else rows[-1]["why"][:80]), flush=True)
    key = lambda r: (r["model"], r["task"], r["run"])
    by = {(key(r), r["arm"]): r for r in rows}
    keys = sorted({key(r) for r in rows})
    ok = [k for k in keys if all(by[k, x]["valid"] for x in ("plain", "counterexample"))]
    share = lambda r: r["trace"] / r["real"]
    v = verdict([(share(by[k, "plain"]), share(by[k, "counterexample"])) for k in ok], len(keys))
    out = ["# Помогает ли контрпример до кода", "", "<!-- собрано measure.py; руками не править -->", "", f"**По правилу, записанному заранее: {v['verdict']}.**", "",
           *_verdict_lines(v, "без контрпримера", "с контрпримером"), "",
           "| Модель | Ветка | Пригодно | Поймали доказательства | Поймали тесты другой модели | Пропущено тестами | Из них поймали доказательства | Ложные тревоги | Замечаний до починки | Токенов на прогон |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for model in sorted({r["model"] for r in rows}):
        for arm in ("plain", "counterexample"):
            part = [r for r in rows if r["model"] == model and r["arm"] == arm]
            good = [r for r in part if r["valid"]]
            s = lambda k: sum(r[k] for r in good)
            out.append(f"| {model} | {arm} | {len(good)} из {len(part)} | {_of(s('trace'), s('real'))} | {_of(s('tests'), s('real'))} | {s('tests_missed')} | "
                       f"{s('trace_of_missed')} | {s('false_alarms')} | {mean(r['problems_first'] for r in good) if good else 0:.1f} | {mean(r['tokens'] for r in part):.0f} |")
    out += ["", "Ошибка считается настоящей, если её видят скрытые проверки требований. «Ложная тревога» — доказательства покраснели, а скрытые проверки нет: "
            "это либо придирка, либо пробел в самих скрытых проверках."]
    bad = [r for r in rows if not r["valid"]]
    if bad:
        out += ["", "## Непригодные прогоны", ""] + [f"- {r['model']} {r['task']} {r['run']} {r['arm']}: {r['why']}" for r in bad]
    return {"verdict": v, "rows": rows}, "\n".join(out) + "\n"


def returned(base: Path, wrap: str, td: Path) -> tuple[dict, str]:
    rows, arms = [], ("plain", "returned")
    for run in sorted(p for p in base.glob("*/*/r*") if p.is_dir()):
        model, name = run.parts[-3], run.parts[-2]
        for arm in arms:
            rows.append({"model": model, "task": name, "run": run.name, "arm": arm,
                         **measure_arm(run / arm, name, run / "tests/test_app.py", td, wrap, kinds=True)})
            print(f"{model} {name} {run.name} {arm}: " + (f"{rows[-1]['trace']}/{rows[-1]['real']}" if rows[-1]["valid"] else rows[-1]["why"][:80]), flush=True)
    by = {(r["model"], r["task"], r["run"], r["arm"]): r for r in rows}
    keys = sorted({k[:3] for k in by})
    ok = [k for k in keys if all(by[(*k, x)]["valid"] for x in arms)]
    v = verdict([tuple(by[(*k, x)]["trace"] / by[(*k, x)]["real"] for x in arms) for k in ok], len(keys))
    out = ["# Доказательство по возвращаемому результату", "", "<!-- собрано measure.py; руками не править -->", "",
           f"**По правилу, записанному заранее: {v['verdict']}.**", "", *_verdict_lines(v, "обычное доказательство", "по ответу"), "",
           "| Модель | Ветка | Пригодно | Поймали доказательства | Результат не дошёл до ответа: поймано | Лишние тревоги | Замечаний до починки | Токенов на прогон |",
           "|---|---|---|---|---|---|---|---|"]
    for model in [*sorted({r["model"] for r in rows}), None]:
        for arm in arms:
            part = [r for r in rows if model in (None, r["model"]) and r["arm"] == arm]
            good = [r for r in part if r["valid"]]
            s = lambda k: sum(r[k] for r in good)
            out.append(f"| {model or 'обе'} | {arm} | {len(good)} из {len(part)} | {_of(s('trace'), s('real'))} | {_of(s('trace_of_lost_result'), s('lost_result'))} | "
                       f"{_of(s('false_alarms'), s('faults') - s('real'))} | {mean(r['problems_first'] for r in good) if good else 0:.1f} | {mean(r['tokens'] for r in part):.0f} |")
    out += ["", "## Рядом с тестами другой модели", "", "Только прогоны, где вторая модель тесты сдала.", "",
            "| Ветка | Прогонов | Настоящих ошибок | Поймали тесты | Пропустили тесты | Из них поймали доказательства |", "|---|---|---|---|---|---|"]
    for arm in arms:
        good = [r for r in rows if r["arm"] == arm and r["valid"] and r["tests_fair"]]
        s = lambda k: sum(r[k] for r in good)
        out.append(f"| {arm} | {len(good)} | {s('real')} | {_of(s('tests'), s('real'))} | {s('tests_missed')} | {s('trace_of_missed')} |")
    bad = [r for r in rows if not r["valid"]]
    if bad:
        out += ["", "## Непригодные прогоны", ""] + [f"- {r['model']} {r['task']} {r['run']} {r['arm']}: {r['why']}" for r in bad]
    return {"verdict": v, "rows": rows}, "\n".join(out) + "\n"


def passport(base: Path, wrap: str, td: Path) -> tuple[dict, str]:
    rows = []
    for run in sorted(p for p in base.glob("*/*/r*") if p.is_dir()):
        model, name = run.parts[-3], run.parts[-2]
        for arm in ("none", "generic", "serious", "toy"):
            root, info = run / arm, done(run / arm)
            r = {"model": model, "task": name, "run": run.name, "arm": arm, "valid": info is not None and not info["problems"]}
            if r["valid"]:
                for kind in ("oracle", "robust"):
                    suite = HERE / "tasks" / name / f"{kind}.py"
                    names = methods(suite)
                    r[kind] = 1 - len(failed(root, suite, names, wrap)) / len(names)
                r["lines"] = sum(bool(x.strip()) for x in (root / "app.raw.py").read_text(encoding="utf-8").splitlines())
                r["tokens"] = sum(info["usage"].values())
            rows.append(r)
    by = {(r["model"], r["task"], r["run"], r["arm"]): r for r in rows}
    keys = sorted({k[:3] for k in by})

    def versus(a: str, b: str, f) -> dict:
        return verdict([(f(by[(*k, a)]), f(by[(*k, b)])) for k in keys if by[(*k, a)]["valid"] and by[(*k, b)]["valid"]], len(keys))
    robust = lambda r: r["robust"]
    main_v, side = versus("generic", "serious", robust), versus("none", "serious", robust)
    toy = [(by[(*k, "none")]["lines"], by[(*k, "toy")]["lines"]) for k in keys if by[(*k, "none")]["valid"] and by[(*k, "toy")]["valid"]]
    out = ["# Помогает ли паспорт проекта", "", "<!-- собрано measure.py; руками не править -->", "",
           f"**Паспорт против просьбы «сделай надёжно»: {main_v['verdict']}.**", "", *_verdict_lines(main_v, "просьба", "паспорт"), "",
           f"**Паспорт против голого задания: {side['verdict']}.**", "", *_verdict_lines(side, "задание", "паспорт"), "",
           "| Ветка | Пригодно | Прошло проверок надёжности | Прошло проверок требований | Строк кода | Токенов |", "|---|---|---|---|---|---|"]
    for arm in ("none", "generic", "serious", "toy"):
        part = [r for r in rows if r["arm"] == arm]
        good = [r for r in part if r["valid"]]
        avg = lambda k: mean(r[k] for r in good) if good else 0
        out.append(f"| {arm} | {len(good)} из {len(part)} | {avg('robust'):.0%} | {avg('oracle'):.0%} | {avg('lines'):.0f} | {avg('tokens'):.0f} |")
    if toy:
        shorter, longer = sum(b < a for a, b in toy), sum(b > a for a, b in toy)
        out += ["", f"Паспорт «проверить и выбросить»: код короче, чем без паспорта, в {shorter} парах, длиннее в {longer} (p = {sign_test(shorter, longer):.3f})."]
    return {"against_generic": main_v, "against_none": side, "rows": rows}, "\n".join(out) + "\n"


def _of(a: int, b: int) -> str:
    return f"{a} из {b} ({a / b:.0%})" if b else "—"


def _verdict_lines(v: dict, a: str, b: str) -> list[str]:
    if not v["pairs"]:
        return ["Пригодных пар нет."]
    return [f"- Пар: {v['pairs']} из {v['planned']}.", f"- В среднем: {a} — {v['without']:.0%}, {b} — {v['with']:.0%}, разница {v['gain']:+.0%}.",
            f"- Лучше в {v['wins']} парах, хуже в {v['losses']}, поровну в {v['ties']}; p = {v['p']:.3f}."]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=("counterexample", "passport", "returned"))
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--wrap", default="")
    a = ap.parse_args(argv)
    for k in [k for k in os.environ if any(x in k.upper() for x in ("KEY", "TOKEN", "SECRET", "PASSWORD"))]:
        del os.environ[k]  # дальше запускается код моделей
    os.environ["MODEL_WRAP"] = a.wrap
    base = (Path(a.runs_dir) / a.experiment).resolve()
    if not base.is_dir():
        print(f"нет прогонов: {base}; сначала run.py {a.experiment}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as td:
        data, report = {"counterexample": counterexample, "passport": passport, "returned": returned}[a.experiment](base, a.wrap, Path(td))
    (Path(a.out) / f"results-{a.experiment}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (Path(a.out) / f"report-{a.experiment}.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
