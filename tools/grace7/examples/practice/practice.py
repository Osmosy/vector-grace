#!/usr/bin/env python3
"""Практика на примере mini: готовит копию и проверяет ответы командой, а не на глаз.

    python3 practice.py start КАТАЛОГ
    python3 practice.py check КАТАЛОГ [ШАГ]

Коды: 0 — верно, 1 — есть над чем подумать, 2 — плохой вход. Твой код ЗАПУСКАЕТСЯ.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MINI, SCENARIO = HERE.parent / "mini", HERE.parent / "run_mini.py"
sys.path.insert(0, str(HERE.parents[1]))
import grace7  # noqa: E402
from grace7_lib.quality import check_quality  # noqa: E402

REG = "docs/requirements-registry.jsonl"
BLANK = {
    "1": {"требование": "", "код_находки": ""},
    "2": {"а": "", "б": "", "в": "", "г": ""},
    "4": {"хранилище": "", "повторы": "", "удаление": ""},
}
# Шаг 2: ключ и объяснение показываются только при ошибке.
KINDS = {
    "а": ("missing", "размер в тексте не назван, и без него не сказать, выполнено ли требование"),
    "б": ("ambiguous", "слова есть, но допускают два прочтения; оба дают работающую программу"),
    "в": ("agent", "на вердикт «выполнено или нет» это не влияет: деталь реализации"),
    "г": ("missing", "кто вправе подтвердить, в тексте не сказано; выбор агента стал бы новым требованием"),
}
# Шаг 4: по одной поломке; кто её увидел — показывает запуск.
FAULTS = {
    "хранилище": ("src/upload/storage.py", "backend[key] = data", 'backend[key] = b""', "хранилище записывает пустой файл"),
    "повторы": ("src/upload/upload.py", "max_attempts = max(max_attempts, MIN_RETRIES + 1)", "max_attempts = max_attempts", "настройка «1 повтор» побеждает требование"),
    "удаление": ("src/upload/upload.py", "os.remove(path)", "pass", "временный файл не удаляется"),
}
WHO = ("тесты", "доказательства", "оба", "никто")


def start(d: Path) -> int:
    if d.exists() and any(d.iterdir()):
        print(f"{d}: каталог не пуст, ничего не трогаю")
        return 2
    shutil.copytree(MINI, d, ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    (d / "tests").mkdir()
    (d / "answers.json").write_text(json.dumps(BLANK, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"готово: {d}\nзадания — {HERE / 'README.md'}\nпроверка — python3 {Path(__file__).resolve()} check {d} 1")
    return 0


def sh(cmd: list[str], root: Path) -> tuple[int, str]:
    env = {**os.environ, "PYTHONPATH": str(root), "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("UPLOAD_RETRIES", None)
    try:
        p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 1, "дольше двух минут"
    return p.returncode, (p.stdout + p.stderr).strip()


def tests(root: Path) -> tuple[bool, str]:
    """Прошли ли тесты. Ноль тестов — не успех: в Python до 3.12 unittest вернул бы код 0."""
    rc, out = sh([sys.executable, "-m", "unittest", "discover", "-s", "tests"], root)
    return rc == 0 and not re.search(r"Ran 0 tests", out), out


def evidence(root: Path) -> list[str]:
    """Чего не хватает доказательствам после свежего прогона; пусто — всё закрыто."""
    rc, out = sh([sys.executable, str(SCENARIO), str(root)], root)
    if rc:
        return [f"сценарий упал: {out[-200:]}"]
    return [f"{x.where}: {x.message}" for x in grace7.trace(root, root / REG, [root / "logs/run.jsonl"])[1] if x.severity == "BLOCK"]


def step1(d: Path, ans: dict) -> list[str]:
    hole = {(x.where, x.code) for x in check_quality(MINI, MINI / REG, [])[1]}
    said = (str(ans.get("требование", "")).strip(), str(ans.get("код_находки", "")).strip())
    if said == ("REQ-0001", "req_no_outcome"):
        return []
    if said in hole or any(said[1] == c for _, c in hole):
        return ["такая находка есть, но она не о главном: найди требование, где ничего не сказано об итоге для пользователя"]
    return ["такой находки в выводе `claims` нет: перечитай его строки, код стоит вторым словом"]


def step2(d: Path, ans: dict) -> list[str]:
    return [f"{k}: {why}" for k, (right, why) in KINDS.items() if str(ans.get(k, "")).strip() != right]


def step3(d: Path, ans: dict) -> list[str]:
    ok, out = tests(d)
    bad = [] if ok else [f"тесты не проходят или не найдены: {out[-400:]}"]
    try:
        bad += evidence(d)
        found = [x for x in check_quality(d, d / REG, [d / "logs/run.jsonl"])[1] if x.where.startswith("REQ-0001")]
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
        return bad + [f"REQ-0001.json не читается: {type(e).__name__}: {e}"]
    bad += [f"{x.where}: {x.message}" for x in found if x.severity == "BLOCK" or x.code == "req_no_outcome"]
    claims = json.loads((d / "docs/formalizations/REQ-0001.json").read_text(encoding="utf-8")).get("claims") or []
    untested = {x.where for x in found if x.code == "claim_no_test"}
    new = [c for c in claims if c.get("shows") == "outcome"]
    if new and all(f"REQ-0001#{c.get('id')}" in untested for c in new):
        bad.append("у нового утверждения нет `tests`: назови тест, который пытается его нарушить")
    return bad


def who(d: Path, fault: str) -> str:
    rel, old, new, _ = FAULTS[fault]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "p"
        shutil.copytree(d, root, ignore=shutil.ignore_patterns("__pycache__"))
        text = (root / rel).read_text(encoding="utf-8")
        if old not in text:
            raise ValueError(f"в {rel} нет строки «{old}»: верни исходный код, в практике он не меняется")
        (root / rel).write_text(text.replace(old, new, 1), encoding="utf-8")
        t, e = not tests(root)[0], bool(evidence(root))
    return WHO[2] if t and e else WHO[0] if t else WHO[1] if e else WHO[3]


def step4(d: Path, ans: dict) -> list[str]:
    if step3(d, {}):
        return ["сначала закончи шаг 3: на исправном коде всё должно быть зелёным"]
    bad = []
    for k, (_, _, _, text) in FAULTS.items():
        said = str(ans.get(k, "")).strip()
        if said not in WHO:
            bad.append(f"{k}: сначала запиши догадку ({', '.join(WHO)})")
            continue
        real = who(d, k)
        print(f"  {text}: поймали — {real}; твоя догадка — {said}")
        if real == "никто":
            bad.append(f"{k}: поломку не видит никто. Какой тест посмотрел бы на сам результат?")
        elif real != said:
            bad.append(f"{k}: догадка не сошлась. Объясни себе почему, потом исправь ответ")
    return bad


STEPS = {"1": step1, "2": step2, "3": step3, "4": step4}


def check(d: Path, only: str | None) -> int:
    try:
        answers = json.loads((d / "answers.json").read_text(encoding="utf-8"))
        answers = {k: dict(answers.get(k) or {}) for k in STEPS}
    except (OSError, ValueError, AttributeError, TypeError) as e:
        print(f"answers.json не читается: {e}")
        return 2
    rc = 0
    for n in [only] if only else STEPS:
        try:
            bad = STEPS[n](d, answers[n])
        except ValueError as e:
            bad = [str(e)]
        print(f"шаг {n}: {'верно' if not bad else 'ещё нет'}")
        for b in bad:
            print(f"  - {b}")
        rc = rc or int(bool(bad))
    return rc


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "start":
        return start(Path(argv[1]).resolve())
    if len(argv) in (2, 3) and argv[0] == "check" and (len(argv) == 2 or argv[2] in STEPS):
        return check(Path(argv[1]).resolve(), argv[2] if len(argv) == 3 else None)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
