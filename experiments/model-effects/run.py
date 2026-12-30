#!/usr/bin/env python3
"""Прогон моделей по протоколу README.md. Только сбор ответов; числа считает measure.py.

    OPENCODE_GO_API_KEY=… python3 run.py counterexample --models deepseek-v4.1-flash,glm-5.3-flash --runs 5
    OPENCODE_GO_API_KEY=… python3 run.py returned       --models deepseek-v4.1-flash,glm-5.3-flash --runs 5
    OPENCODE_GO_API_KEY=… python3 run.py passport       --models deepseek-v4.1-flash,glm-5.3-flash --runs 5

Прерванный прогон продолжается той же командой: готовые ветки (done.json) не повторяются.
Код моделей ЗАПУСКАЕТСЯ на этой машине — в контейнере или с --wrap "unshare -rn".
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import shutil
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import prompts  # noqa: E402
from common import HERE, TASKS, grace7, install_app, install_claims, sh  # noqa: E402

ARMS = {"counterexample": ("plain", "counterexample"), "passport": ("none", "generic", "serious", "toy"), "returned": ("plain", "returned")}
REPAIRS = 3
QUALITY = ("claim_no_counterexample", "bad_counterexample", "counterexample_passes", "counterexample_masked", "counterexample_unknown_event")


def files_in(text: str) -> dict[str, str]:
    from run_models import FILE_RE, safe_rel
    out = {}
    for m in FILE_RE.finditer(text):
        p, body = safe_rel(m[1]), m[2].strip("\n")
        lines = body.split("\n")
        if len(lines) > 1 and lines[0].startswith("```") and lines[-1].startswith("```"):
            body = "\n".join(lines[1:-1])  # модели любят оборачивать файл ещё и в Markdown
        if p:
            out[p] = body + "\n"
    return out


def diagnose(root: Path, name: str, arm: str, wrap: str = "", final: bool = False) -> list[str]:
    """final — без предупреждений: они уходят модели, но пригодности прогона не лишают, иначе ветки были бы в неравных условиях.

    Замечания, которые видит модель. О скрытых проверках здесь ни слова — в обеих ветках одинаково."""
    try:
        claims = json.loads((root / "claims.json").read_text(encoding="utf-8"))
        code = (root / "app.raw.py").read_text(encoding="utf-8")
        scenario = json.loads((root / "scenario.json").read_text(encoding="utf-8"))
        compile(code, "src/app.py", "exec")
    except (OSError, ValueError, SyntaxError) as e:
        return [f"файл не сдан или не разбирается: {e}"[:300]]
    if not isinstance(claims, dict) or not all(isinstance(claims.get(r), list) and claims[r] and all(isinstance(c, dict) for c in claims[r])
                                               for r in common.requirements(name)):
        return ["claims.json: для каждого требования нужен непустой список утверждений"]
    if not isinstance(scenario, list) or not scenario:
        return ["scenario.json — непустой список входов"]
    if arm == "returned" and (bad := structure(code)):
        return bad
    install_app(root, code, name)
    install_claims(root, claims, name)
    rc, out = sh([str(HERE / "scenario.py"), str(root)], root, wrap=wrap)
    if rc != 0:
        return [f"прогон на scenario.json упал: {' '.join(out.strip().splitlines()[-3:])}"[:500]]
    reg, log = root / "docs/requirements-registry.jsonl", root / "logs/run.jsonl"
    try:
        found = [x for x in grace7.trace(root, reg, [log])[1] if x.severity == "BLOCK"]
        if arm == "counterexample":
            found += [x for x in grace7.check_quality(root, reg, [log])[1] if x.code in QUALITY and not (final and x.severity == "WARN" and x.code == "counterexample_masked")]
    except Exception as e:  # noqa: BLE001 — кривой claims.json не должен останавливать весь замер
        return [f"claims.json не соответствует формату: {type(e).__name__}: {e}"[:300]]
    return [f"{x.where}: {x.message}"[:400] for x in found]


def structure(code: str) -> list[str]:
    """Ветка returned: доказательство видит только вход и готовый ответ. Проверяем устройство кода, а не слова модели."""
    fn = {n.name: n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)}
    out = [f"src/app.py: нет функции {n}" for n in ("compute", "prove", "solve") if n not in fn]
    if out:
        return out
    if len(fn["prove"].args.args) != 2 or fn["prove"].args.kwonlyargs or fn["prove"].args.vararg or fn["prove"].args.kwarg:
        out.append("prove принимает ровно два аргумента: вход и готовый ответ")
    logs = lambda node: sum(isinstance(n, ast.Call) and "emit" in (getattr(n.func, "id", ""), getattr(n.func, "attr", "")) for n in ast.walk(node))
    if not logs(fn["prove"]) or logs(ast.parse(code)) != logs(fn["prove"]):
        out.append("emit вызывается только внутри prove")
    calls = [n.func.id for n in ast.walk(fn["solve"]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    if not {"compute", "prove"} <= set(calls):
        out.append("solve вызывает compute, затем prove")
    return out


class Chat:
    def __init__(self, call, model: str, where: Path, a):
        self.call, self.model, self.where, self.a, self.msgs = call, model, where, a, []
        self.session, self.usage = f"effects-{uuid.uuid4().hex[:10]}", {"prompt_tokens": 0, "completion_tokens": 0}

    def ask(self, prompt: str) -> dict[str, str]:
        self.msgs.append({"role": "user", "content": prompt})
        r = self.call(self.a.key, self.model, self.msgs, self.a.temperature, self.a.max_tokens, self.session)
        ch, u = r["choices"][0], r.get("usage") or {}
        text = ch["message"].get("content") or ""
        self.msgs.append({"role": "assistant", "content": text})
        for k in self.usage:
            self.usage[k] += u.get(k) or 0
        n = len(self.msgs) // 2
        (self.where / f"turn-{n}.md").write_text(f"<!-- model: {r.get('model')} temperature: {self.a.temperature} finish: "
                                                 f"{ch.get('finish_reason')} usage: {json.dumps(u, ensure_ascii=False)} -->\n{text}\n", encoding="utf-8")
        return files_in(text)


def put(root: Path, got: dict[str, str], allowed: dict[str, str]) -> None:
    for name, body in got.items():
        if name in allowed:
            (root / allowed[name]).write_text(body, encoding="utf-8")


def one_counterexample(chat: Chat, root: Path, name: str, arm: str, wrap: str) -> dict:
    put(root, chat.ask(prompts.claims(name, arm)), {"claims.json": "claims.json"})
    allowed = {"claims.json": "claims.json", "src/app.py": "app.raw.py", "scenario.json": "scenario.json"}
    put(root, chat.ask(prompts.code(arm)), allowed)
    problems = diagnose(root, name, arm, wrap)
    first = len(problems)
    for left in range(REPAIRS - 1, -1, -1):
        if not problems:
            break
        put(root, chat.ask(prompts.repair(problems, left)), allowed)
        problems = diagnose(root, name, arm, wrap)
    return {"problems_first": first, "problems": diagnose(root, name, arm, wrap, final=True), "repairs": len(chat.msgs) // 2 - 2}


def one_passport(chat: Chat, root: Path, name: str, arm: str, wrap: str) -> dict:
    put(root, chat.ask(prompts.passport(name, arm)), {"src/app.py": "app.raw.py"})
    code = root / "app.raw.py"
    if code.is_file():
        install_app(root, code.read_text(encoding="utf-8"), name)
    return {"problems": [] if code.is_file() else ["нет src/app.py"]}


def generate(a, call) -> int:
    models, base, errors = [m.strip() for m in a.models.split(",") if m.strip()], Path(a.runs_dir) / a.experiment, 0
    paired = a.experiment != "passport"
    if paired and len(models) < 2:
        sys.exit("нужны хотя бы две модели: тесты для одной пишет другая")
    for i in range(1, a.runs + 1):
        for name in a.tasks.split(","):
            for k, model in enumerate(models):
                jobs = list(ARMS[a.experiment])
                jobs = jobs[(i - 1) % len(jobs):] + jobs[:(i - 1) % len(jobs)]  # порядок веток чередуется
                if paired:
                    jobs.insert(0, "tests")
                for arm in jobs:
                    root = base / model / name / f"r{i}" / arm
                    if (root / "done.json").is_file():
                        continue
                    shutil.rmtree(root, ignore_errors=True)
                    root.mkdir(parents=True)
                    who, t0 = models[(k + 1) % len(models)] if arm == "tests" else model, time.time()
                    chat = Chat(call, who, root, a)
                    try:
                        if arm == "tests":
                            put(root, chat.ask(prompts.tests(name)), {"tests/test_app.py": "test_app.py"})
                            if a.experiment == "returned" and not common.methods(root / "test_app.py"):  # в прошлом замере так пропали 4 набора из 30
                                put(root, chat.ask("Файл `tests/test_app.py` не разобрался. Пришли его целиком ещё раз.\n" + prompts.FORMAT),
                                    {"tests/test_app.py": "test_app.py"})
                            res = {"problems": [] if common.methods(root / "test_app.py") else ["нет разбираемых тестов"]}
                        else:
                            res = (one_counterexample if paired else one_passport)(chat, root, name, arm, a.wrap)
                    except RuntimeError as e:  # API не ответил: ветка останется неготовой и повторится при следующем запуске
                        errors += 1
                        print(f"{model} {name} r{i} {arm}: ошибка API: {e}", flush=True)
                        continue
                    (root / "done.json").write_text(json.dumps({"model": who, "task": name, "run": i, "arm": arm, "temperature": a.temperature,
                                                                "usage": chat.usage, "seconds": round(time.time() - t0), **res},
                                                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                    print(f"{model} {name} r{i} {arm}: {'готово' if not res['problems'] else 'замечаний ' + str(len(res['problems']))}; "
                          f"токенов {sum(chat.usage.values())}; {time.time() - t0:.0f} с", flush=True)
    print(f"ошибок API: {errors}" + ("; запусти ту же команду ещё раз" if errors else ""))
    return 1 if errors else 0


def main(argv=None, call=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=list(ARMS))
    ap.add_argument("--models", default="deepseek-v4.1-flash,glm-5.3-flash")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--tasks", help="через запятую; по умолчанию — задачи этого замера")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=32000)
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--wrap", default="", help='обёртка для запуска кода моделей, например "unshare -rn" — без сети')
    ap.add_argument("--env-file", help="файл с OPENCODE_GO_API_KEY=…, если его нет в окружении")
    a = ap.parse_args(argv)
    a.tasks = a.tasks or ",".join(common.NEW_TASKS if a.experiment == "returned" else TASKS)
    if call is None:
        from run_loop import call_messages
        from run_models import api_key
        a.key, call = api_key(a.env_file), call_messages
        os.environ.pop("OPENCODE_GO_API_KEY", None)
    else:
        a.key = ""
    return generate(a, call)


if __name__ == "__main__":
    sys.exit(main())
