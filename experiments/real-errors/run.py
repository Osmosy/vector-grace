#!/usr/bin/env python3
"""Собирает проверки моделей. Числа считает measure.py.

    python3 run.py cases  --repo … --work … --plan                       # объём запросов, без API
    … | python3 run.py cases   --repo … --work … --runs 2 --env-file /dev/stdin
    … | python3 run.py mutants --repo … --work … --env-file /dev/stdin       # доказательства для части 2

Прерванный прогон продолжается той же командой. Код моделей ЗАПУСКАЕТСЯ: только в контейнере или с --wrap "unshare -rn".
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import asks
from lab import CASES, CHECKED, HERE, bad, forms, load, related, run_tests, save, show, tree, verdict

REPAIRS = 2
API_TIMEOUT = 2400  # ответ приходит целиком, а не потоком: длинное рассуждение идёт десятки минут
FILES = {"evidence": ("claims.json", "provers.py", "test_scenario.py", "bugs.json"), "tests": ("test_model.py", "bugs.json")}
CAP_DOCS, CAP_TESTS = 45_000, 60_000
MUTANT_MODULES = ("water", "terrain", "sun", "sea", "islands", "validate", "silhouette", "hydro", "water_pack", "calibrate")


def head_case(repo: Path, head: str, module: str) -> dict:
    from mine import docs_for
    path = f"src/geosite/{module}.py"
    return {"id": f"head-{module}", "base": head, "modules": [path], "docs": docs_for(repo, head, [path]), "old_tests": related(repo, head, [path])}


def materials(repo: Path, c: dict) -> list[tuple[str, str]]:
    """Код целиком; документы и тесты — до предела. Что срезано, видно в самом тексте."""
    def cut(paths, cap):
        left = cap
        for p in paths:
            body = show(repo, c["base"], p)
            yield p, body if len(body) <= left else body[:left] + "\n[дальше обрезано]"
            left -= len(body)
            if left <= 0:
                return
    return [*cut(c["docs"], CAP_DOCS), *((p, show(repo, c["base"], p)) for p in c["modules"]), *cut(c["old_tests"], CAP_TESTS)]


OPEN = re.compile(r"^[ \t]*(?:```\w*[ \t]*)?<<<FILE[ \t]+(.+?)[ \t]*$", re.M)
CLOSE = re.compile(r"^[ \t]*(?:>>>|<<<)[ \t]*$", re.M)


def files_in(text: str, allowed: tuple[str, ...], cut: bool = False) -> dict[str, str]:
    """Файл кончается закрывающей строкой или началом следующего: DeepSeek иногда ставит одно `>>>` на весь ответ.

    cut — ответ оборван по длине: незакрытый последний файл тогда не берём, он неполный.
    """
    out, heads = {}, list(OPEN.finditer(text))
    for i, m in enumerate(heads):
        body = text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        end = CLOSE.search(body)
        if end:
            body = body[:end.start()]
        elif body.rstrip().endswith(">>>"):
            body = body.rstrip()[:-3]
        elif cut and i + 1 == len(heads):
            continue
        name, lines = Path(m[1].strip("`")).name, body.strip("\n").split("\n")
        if len(lines) > 1 and lines[0].startswith("```") and lines[-1].startswith("```"):
            lines = lines[1:-1]
        if name in allowed:
            out[name] = "\n".join(lines) + "\n"
    return out


def read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def own_tests(d: Path, name: str) -> list[str]:
    return [str((d / name).resolve())] if (d / name).is_file() else []


def short(node: str) -> str:
    """tests/x.py::test_a[1] → test_a: имя, под которым модель записала тест в bugs.json."""
    return node.split("::")[-1].split("[")[0]


def notes_evidence(root: Path, c: dict, d: Path, wrap: str) -> tuple[list[str], bool]:
    """Замечания модели и пригодность: есть ли хоть одно утверждение, сверенное с записями. Об ошибке проекта здесь ни слова."""
    try:
        compile((d / "provers.py").read_text(encoding="utf-8"), "provers.py", "exec")
    except (OSError, SyntaxError, ValueError) as e:
        return [f"provers.py не сдан или не разбирается: {e}"[:300]], False
    fzs, notes = forms(read_json(d / "claims.json"))
    if not fzs:
        return notes or ["claims.json не разбирается"], False
    base = run_tests(root, c["old_tests"], wrap=wrap)
    r = run_tests(root, [*c["old_tests"], *own_tests(d, "test_scenario.py")], [d], wrap)
    if not r["logs"][0]:
        return [f"прогон не дал лога: {r['tail'][-300:]}"], False
    recs = r["logs"][0]["records"]
    trouble = {x["event"] + ": " + json.dumps(x.get("detail"), ensure_ascii=False)[:300] for x in recs if str(x.get("event", "")).startswith("PROBE.")}
    changed = sorted(n for n, t in base["tests"].items() if r["tests"].get(n, {}).get("outcome") != t["outcome"])
    declared, state = read_json(d / "bugs.json") or {}, verdict(fzs, r["logs"])
    notes += sorted(trouble)[:10]
    notes += [f"provers.py меняет поведение кода: другой исход у {', '.join(changed[:3])}"] if changed else []
    notes += [f"test_scenario.py: {short(n)} — {t['error']}" for n, t in r["tests"].items() if "test_scenario.py" in n and t["outcome"] == "failed"]
    notes += [f"{k}: {why}"[:400] for k, (ok, why) in state.items() if not ok and k not in declared]
    seen = any(not str(x.get("event", "")).startswith(("PROBE.", "LOG.")) for x in recs)
    return notes, seen and not changed and not any(x.startswith(("PROBE.BROKEN", "PROBE.LIMIT")) for x in trouble)


def notes_tests(root: Path, c: dict, d: Path, wrap: str) -> tuple[list[str], bool]:
    try:
        ast.parse((d / "test_model.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError) as e:
        return [f"test_model.py не сдан или не разбирается: {e}"[:300]], False
    r = run_tests(root, own_tests(d, "test_model.py"), wrap=wrap)
    if not r["tests"] or any(t["error"] == "CollectError" for t in r["tests"].values()):
        return [f"тесты не загрузились: {r['tail'][-400:]}"], False
    declared = read_json(d / "bugs.json") or {}
    return [f"{short(n)}: упал ({r['tests'][n]['error']})" for n in sorted(bad(r["tests"])) if short(n) not in declared], True


class Chat:
    def __init__(self, call, model: str, where: Path, a):
        self.call, self.model, self.where, self.a, self.msgs = call, model, where, a, []
        self.session, self.usage = f"real-{uuid.uuid4().hex[:10]}", {"prompt_tokens": 0, "completion_tokens": 0}
        self.finish: list[str] = []

    def ask(self, prompt: str) -> str:
        self.msgs.append({"role": "user", "content": prompt})
        r = self.call(self.a.key, self.model, self.msgs, self.a.temperature, self.a.max_tokens, self.session, API_TIMEOUT)
        self.finish.append(str(r["choices"][0].get("finish_reason")))
        text, u = r["choices"][0]["message"].get("content") or "", r.get("usage") or {}
        self.msgs.append({"role": "assistant", "content": text})
        for k in self.usage:
            self.usage[k] += u.get(k) or 0
        (self.where / f"turn-{len(self.msgs) // 2}.md").write_text(
            f"<!-- model: {r.get('model')} finish: {r['choices'][0].get('finish_reason')} usage: {json.dumps(u)} -->\n{text}\n", encoding="utf-8")
        return text


def one(a, call, c: dict, model: str, run: int, arm: str) -> str:
    d = Path(a.runs_dir) / c["id"] / model / f"r{run}" / arm
    if (d / "done.json").is_file():
        return ""
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    root, chat, t0 = tree(a.repo, a.work, c["base"], c["base"]), Chat(call, model, d, a), time.time()
    check, counts = (notes_evidence if arm == "evidence" else notes_tests), []
    try:
        prompt = asks.first(materials(a.repo, c), arm)
        for left in range(REPAIRS, -1, -1):
            text = chat.ask(prompt)
            for name, body in files_in(text, FILES[arm], chat.finish[-1] == "length").items():
                (d / name).write_text(body, encoding="utf-8")
            notes, usable = check(root, c, d, a.wrap)
            counts.append(len(notes))
            if not notes:
                break
            prompt = asks.repair(notes, arm, left - 1)
    except RuntimeError as e:  # API не ответил: ветка останется неготовой и повторится
        return f"{c['id']} {model} r{run} {arm}: ошибка API: {e}"
    save(d / "done.json", {"case": c["id"], "model": model, "run": run, "arm": arm, "usable": usable, "notes": notes[:25], "notes_by_turn": counts,
                           "finish": chat.finish, "max_tokens": a.max_tokens, "usage": chat.usage, "seconds": round(time.time() - t0)})
    print(f"{c['id']} {model} r{run} {arm}: {'годно' if usable else 'НЕ годно'}, замечаний {counts}, {sum(chat.usage.values())} токенов, finish {chat.finish}", flush=True)
    return ""



def hide_memory() -> None:
    """Код моделей работает от того же пользователя: без этого он прочёл бы ключ из /proc/<pid>/environ или памяти."""
    import ctypes
    if ctypes.CDLL(None, use_errno=True).prctl(4, 0, 0, 0, 0) != 0:  # PR_SET_DUMPABLE
        sys.exit("не удалось закрыть память процесса с ключом")


def main(argv=None, call=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("cases", "mutants"))
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--models", default="deepseek-v4.1-flash,glm-5.3-flash")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=96000, help="общий на рассуждение и ответ; у моделей одинаковый")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--cases", type=Path, default=CHECKED)
    ap.add_argument("--wrap", default="")
    ap.add_argument("--env-file")
    ap.add_argument("--plan", action="store_true", help="только посчитать объём запросов")
    a = ap.parse_args(argv)
    models = [m for m in a.models.split(",") if m]
    if a.what == "cases":
        if not a.cases.is_file() and not a.plan:
            sys.exit("нет cases-checked.json: сначала prepare.py")
        cases = [c for c in load(a.cases if a.cases.is_file() else CASES)["cases"] if c.get("usable", True)]
        jobs = [(c, m, r, arm) for r in range(1, a.runs + 1) for c in cases for m in models for arm in (("evidence", "tests") if r % 2 else ("tests", "evidence"))]
    else:
        cases = [head_case(a.repo, load(CASES)["head"], m) for m in MUTANT_MODULES]
        jobs = [(c, m, 1, "evidence") for c in cases for m in models]
    if a.plan:
        size = {c["id"]: len(asks.first(materials(a.repo, c), "evidence")) for c in cases}
        for k, n in size.items():
            print(f"{k}: {n // 1000} тыс. знаков")
        total = sum(size[c["id"]] for c, *_ in jobs)
        print(f"случаев {len(cases)}, диалогов {len(jobs)}; вход одного хода по всем диалогам — {total / 1e6:.1f} млн знаков, "
              f"с доводкой (до {REPAIRS + 1} ходов) — до {total * (REPAIRS + 1) / 1e6:.1f} млн")
        return 0
    if call is None:
        from run_loop import call_messages
        from run_models import api_key
        a.key, call = api_key(a.env_file), call_messages
        hide_memory()
        os.environ.pop("OPENCODE_GO_API_KEY", None)
    else:
        a.key = ""
    for c in cases:  # деревья — до потоков, чтобы два потока не распаковывали одно и то же
        tree(a.repo, a.work, c["base"], c["base"])
    with ThreadPoolExecutor(a.jobs) as pool:
        errors = [e for e in pool.map(lambda j: one(a, call, *j), jobs) if e]
    print("\n".join(errors) + f"\nошибок API: {len(errors)}" + ("; запусти ту же команду ещё раз" if errors else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
