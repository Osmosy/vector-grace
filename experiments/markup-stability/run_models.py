#!/usr/bin/env python3
"""Прогон моделей на задании task.md через API opencode-go: раскладка runs/<модель>/r<N>/.

Обвязка для этого замера — прямой вызов API: один промпт, без инструментов и без доступа к
grace7.py (по протоколу модель правил сама не проверяет). Промпт одинаков для всех моделей
и прогонов, температура одна; в каждом прогоне канонический реестр требований кладётся в
docs/requirements-registry.jsonl до вызова и не перезаписывается ответом модели.

Ответ модели разбирается как блоки файлов:
    <<<FILE src/upload.py
    ...содержимое...
    >>>
Сырой ответ сохраняется рядом в raw.md (модель, температура, finish_reason, usage) — для
разбора провалов и как происхождение прогона.

Ключ берётся из OPENCODE_GO_API_KEY (env). Запуск из любого каталога:

    OPENCODE_GO_API_KEY=... python3 run_models.py --models deepseek-v4.1-flash,glm-5.3-flash --runs 5
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILE_RE = re.compile(r"<<<FILE\s+(.+?)\s*\n(.*?)\n?>>>", re.S)
BASE_URL = "https://opencode.ai/zen/go/v1/chat/completions"
KEEP_CANONICAL = {"docs/requirements-registry.jsonl"}


def prompt_text() -> str:
    task = (HERE / "task.md").read_text(encoding="utf-8").strip()
    reg = (HERE / "task-registry.jsonl").read_text(encoding="utf-8").strip()
    return f"""Выполни задание и сдай результат файлами.

# Задание
{task}

# Реестр требований
Он уже лежит в проекте как docs/requirements-registry.jsonl — не меняй его; содержимое для справки:
{reg}

# Формат ответа
Одно сообщение, только блоки файлов, без пояснений вне блоков. Каждый файл — так:

<<<FILE путь/относительно/корня.py
содержимое файла
>>>

Сдай исходники на Python в src/ и лог одного прогона logs/run.jsonl (JSON-объект на строку; в прогоне должен быть хотя бы один сбой записи с повтором, события и поля — по правилам логирования из задания).
"""


def api_key(env_file: str | None) -> str:
    key = os.environ.get("OPENCODE_GO_API_KEY")
    if not key and env_file:
        m = re.search(r"^OPENCODE_GO_API_KEY\s*=\s*['\"]?([^'\"\n]+)",
                      Path(env_file).expanduser().read_text(encoding="utf-8"), re.M)
        key = m.group(1).strip() if m else None
    if not key:
        raise SystemExit("нет OPENCODE_GO_API_KEY: задай в окружении или --env-file")
    return key


def call(key: str, model: str, prompt: str, temperature: float, max_tokens: int, session: str) -> dict:
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature, "max_tokens": max_tokens}
    last = ""
    for attempt in range(3):
        req = urllib.request.Request(BASE_URL, data=json.dumps(body).encode(), headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "User-Agent": "grace-markup-stability/1.0", "x-opencode-session": session})
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read().decode()[:300]}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(last)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"не дозвонились: {last}")


def safe_rel(p: str) -> str | None:
    p = p.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if not p or p.startswith("/") or ".." in Path(p).parts:
        return None
    return p


def write_files(run_dir: Path, text: str) -> tuple[list[str], list[str]]:
    written, skipped = [], []
    for m in FILE_RE.finditer(text):
        p = safe_rel(m.group(1))
        if not p:
            skipped.append(m.group(1).strip())
            continue
        if p in KEEP_CANONICAL:
            skipped.append(p)  # реестр в прогоне канонический
            continue
        target = run_dir / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(m.group(2).rstrip("\n") + "\n", encoding="utf-8")
        written.append(p)
    return written, skipped


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="deepseek-v4.1-flash,glm-5.3-flash")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--env-file", help="файл с OPENCODE_GO_API_KEY=…, если его нет в окружении")
    a = ap.parse_args(argv)
    key = api_key(a.env_file)
    runs_dir = Path(a.runs_dir)
    prompt = prompt_text()
    registry = (HERE / "task-registry.jsonl").read_text(encoding="utf-8")
    for model in [m.strip() for m in a.models.split(",") if m.strip()]:
        for i in range(1, a.runs + 1):
            run_dir = runs_dir / model / f"r{i}"
            (run_dir / "docs").mkdir(parents=True, exist_ok=True)
            (run_dir / "docs" / "requirements-registry.jsonl").write_text(registry, encoding="utf-8")
            session = f"measure-{model}-r{i}-{uuid.uuid4().hex[:8]}"
            t0 = time.time()
            resp = call(key, model, prompt, a.temperature, a.max_tokens, session)
            choice = resp["choices"][0]
            msg = choice["message"].get("content") or ""
            usage = resp.get("usage") or {}
            files, skipped = write_files(run_dir, msg)
            (run_dir / "raw.md").write_text(
                f"<!-- model: {resp.get('model')} run: r{i} temperature: {a.temperature} session: {session} "
                f"finish: {choice.get('finish_reason')} usage: {json.dumps(usage, ensure_ascii=False)} -->\n{msg}\n",
                encoding="utf-8")
            print(f"{model} r{i}: файлов {len(files)} ({', '.join(files) or '—'})"
                  + (f"; пропущено {skipped}" if skipped else "")
                  + f"; finish={choice.get('finish_reason')}"
                  + f"; tokens in={usage.get('prompt_tokens')} out={usage.get('completion_tokens')}"
                  + f"; {time.time() - t0:.0f} с", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
