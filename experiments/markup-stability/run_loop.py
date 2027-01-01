#!/usr/bin/env python3
"""Второй заход замера: тот же task.md, но модель получает замечания `grace7 gate` в цикле.

Протокол отличается от первого замера (`run_models.py`) только обратной связью: после
ответа модели в её каталоге прогона пересобираются проекции `agents-md`, запускается
`grace7.py gate --profile strict --log logs/run.jsonl`, и если есть блокирующие находки —
они дописываются в диалог как сообщение пользователя с просьбой исправить. Модель снова
отвечает файлами `<<<FILE путь>>> … >>>` (файлы перезаписываются). Цикл останавливается,
когда `gate` зелёный (код выхода 0) или кончились попытки (`--turns`).

Раскладка: runs-lint/<модель>/r<N>/ — в каждом прогоне:
  turn-<K>.md      сырой ответ модели на итерации K (с шапкой model/finish/usage);
  gate-<K>.txt     вывод gate после итерации K (exit=N + вывод);
  loop.json        история: итерации, usage, коды выхода gate, причина остановки;
  docs/, src/, logs/ — итоговые файлы (как в runs/, их и меряет measure.py).

Ключ — OPENCODE_GO_API_KEY или --env-file. Запуск из любого каталога:

    python3 run_loop.py --env-file ~/.hermes/.env --models deepseek-v4.1-flash,glm-5.3-flash --runs 5
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_models as rm  # noqa: E402

GRACE7 = HERE.parents[1] / "tools" / "grace7" / "grace7.py"

FEEDBACK = """Проверка `grace7 gate` (профиль strict) нашла блокирующие замечания:

```
{out}
```

Исправь файлы и ответь одним сообщением: только блоки файлов в том же формате

<<<FILE путь/относительно/корня.py
содержимое файла
>>>

Переотправь изменённые файлы (можно все). Это итерация {turn} из {limit}, попыток осталось: {left}.
"""


def call_messages(key: str, model: str, messages: list[dict], temperature: float,
                  max_tokens: int, session: str, timeout: int = 900) -> dict:
    """Один вызов API с переданной историей сообщений (ср. rm.call — там один промпт)."""
    body = {"model": model, "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens}
    import urllib.error
    import urllib.request
    last = ""
    for attempt in range(3):
        req = urllib.request.Request(rm.BASE_URL, data=json.dumps(body).encode(), headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "User-Agent": "grace-markup-stability/1.0", "x-opencode-session": session})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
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


def run_gate(run_dir: Path) -> tuple[int, str]:
    """Пересобрать проекции agents-md и прогнать gate строгого профиля по логу прогона."""
    subprocess.run([sys.executable, str(GRACE7), "--root", str(run_dir), "agents-md"],
                   capture_output=True, text=True)
    p = subprocess.run([sys.executable, str(GRACE7), "--root", str(run_dir), "gate",
                        "--profile", "strict", "--log", "logs/run.jsonl"],
                       capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def feedback_lines(out: str, limit: int = 60) -> list[str]:
    """Из вывода gate оставить строки шагов, блокирующие находки и итог; предупреждения не слать."""
    keep = []
    for line in out.splitlines():
        if line.startswith(("красный", "BLOCK", "итог", "пропущен")) or "НЕ ЗАПУЩЕН" in line:
            keep.append(line)
    if not keep:
        keep = out.strip().splitlines()[-limit:]
    if len(keep) > limit:
        keep = keep[:limit] + [f"… (показаны первые {limit} строк из {len(keep)})"]
    return keep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="deepseek-v4.1-flash,glm-5.3-flash")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--turns", type=int, default=4, help="максимум ответов модели на прогон")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=32000)
    ap.add_argument("--runs-dir", default=str(HERE / "runs-lint"))
    ap.add_argument("--env-file", help="файл с OPENCODE_GO_API_KEY=…, если его нет в окружении")
    a = ap.parse_args(argv)
    key = rm.api_key(a.env_file)
    runs_dir = Path(a.runs_dir)
    prompt = rm.prompt_text()
    registry = (HERE / "task-registry.jsonl").read_text(encoding="utf-8")
    for model in [m.strip() for m in a.models.split(",") if m.strip()]:
        for i in range(1, a.runs + 1):
            run_dir = runs_dir / model / f"r{i}"
            (run_dir / "docs").mkdir(parents=True, exist_ok=True)
            (run_dir / "docs" / "requirements-registry.jsonl").write_text(registry, encoding="utf-8")
            session = f"loop-{model}-r{i}-{uuid.uuid4().hex[:8]}"
            messages: list[dict] = [{"role": "user", "content": prompt}]
            turns: list[dict] = []
            stop = "error"
            for turn in range(1, a.turns + 1):
                t0 = time.time()
                try:
                    resp = call_messages(key, model, messages, a.temperature, a.max_tokens, session)
                except RuntimeError as e:
                    turns.append({"turn": turn, "error": str(e)[:300]})
                    print(f"{model} r{i} t{turn}: ошибка API: {e}", flush=True)
                    break
                choice = resp["choices"][0]
                msg = choice["message"].get("content") or ""
                usage = resp.get("usage") or {}
                messages.append({"role": "assistant", "content": msg})
                files, skipped = rm.write_files(run_dir, msg)
                (run_dir / f"turn-{turn}.md").write_text(
                    f"<!-- model: {resp.get('model')} run: r{i} turn: {turn} temperature: {a.temperature} "
                    f"session: {session} finish: {choice.get('finish_reason')} "
                    f"usage: {json.dumps(usage, ensure_ascii=False)} -->\n{msg}\n", encoding="utf-8")
                rc, out = run_gate(run_dir)
                (run_dir / f"gate-{turn}.txt").write_text(f"exit={rc}\n{out}", encoding="utf-8")
                blocks = [l for l in out.splitlines() if l.startswith("BLOCK")]
                turns.append({"turn": turn, "finish": choice.get("finish_reason"), "usage": usage,
                              "files": files, "skipped": skipped, "sec": round(time.time() - t0),
                              "gate_exit": rc, "blocks": blocks})
                print(f"{model} r{i} t{turn}: файлов {len(files)}; gate={rc} блоков {len(blocks)}"
                      f"; tokens in={usage.get('prompt_tokens')} out={usage.get('completion_tokens')}"
                      f"; {time.time() - t0:.0f} с", flush=True)
                if rc == 0:
                    stop = "green"
                    break
                if turn == a.turns:
                    stop = "max_turns"
                    break
                fb = FEEDBACK.format(out="\n".join(feedback_lines(out)), turn=turn,
                                     limit=a.turns, left=a.turns - turn)
                messages.append({"role": "user", "content": fb})
            (run_dir / "loop.json").write_text(json.dumps({
                "model": model, "run": f"r{i}", "temperature": a.temperature,
                "max_tokens": a.max_tokens, "max_turns": a.turns, "stop": stop,
                "turns": turns}, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
