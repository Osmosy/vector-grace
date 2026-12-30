"""Общее для обоих замеров: задания, промпты, сборка проекта из ответа модели, запуск чужого кода."""
from __future__ import annotations

import ast
import json
import os
import re
import resource
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
GRACE = REPO / "tools" / "grace7"
sys.path.insert(0, str(GRACE))
sys.path.append(str(HERE.parent / "markup-stability"))  # в конец: там свой measure.py
import grace7  # noqa: E402

TASKS = ("payments", "booking", "packing")
NEW_TASKS = ("cart", "timesheet", "stock")  # для замера returned: догадка родилась на TASKS, проверяем на других
REQ_RE = re.compile(r"^- (REQ-\d{4})\. (.+)$", re.M)
FORMAT = """
# Формат ответа
Одно сообщение, только блоки файлов, без пояснений вне блоков. Каждый файл — так:

<<<FILE путь/от/корня
содержимое файла
>>>
"""


def task(name: str) -> str:
    return (HERE / "tasks" / name / "task.md").read_text(encoding="utf-8").strip()


def requirements(name: str) -> dict[str, str]:
    return dict(REQ_RE.findall(task(name)))


def clean_env(**extra) -> dict:
    """Код модели не должен видеть ключи: в окружении только то, без чего не запустится Python."""
    return {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "HOME", "TMPDIR")} | {"PYTHONDONTWRITEBYTECODE": "1", **extra}


def _limits() -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 << 20, 32 << 20))


def sh(args: list[str], cwd: Path, timeout: int = 15, wrap: str = "") -> tuple[int | None, str]:
    """Запуск чужого кода: без ключей, с пределом времени, процессора и размера файлов. wrap — обёртка вроде `unshare -rn`."""
    try:
        p = subprocess.run([*wrap.split(), sys.executable, *args], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env=clean_env(GRACE_ROOT=str(cwd)), preexec_fn=_limits)
    except subprocess.TimeoutExpired:
        return None, "превышено время"
    return p.returncode, p.stdout + p.stderr


def methods(path: Path) -> list[str]:
    """Имена тестов файла без его запуска: Класс.метод."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, OSError):
        return []
    return [f"{c.name}.{f.name}" for c in tree.body if isinstance(c, ast.ClassDef) for f in c.body
            if isinstance(f, ast.FunctionDef) and f.name.startswith("test")]


def failed(root: Path, suite: Path, names: list[str], wrap: str = "") -> set[str]:
    """Какие из названных тестов не прошли на проекте root. Завис или не загрузился набор — не прошли все."""
    if not names:
        return set()
    rc, out = sh([str(HERE / "one_suite.py"), str(root), str(suite), *names], root, 10, wrap)
    if rc is None or "ИТОГ " not in out:
        return set(names)
    return set(json.loads(out.rsplit("ИТОГ ", 1)[1].splitlines()[0]))


def install_app(root: Path, code: str, name: str) -> None:
    """Кладёт решение модели и всё, что от неё не требуется: шапку, писателя лога, реестр."""
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(exist_ok=True)
    (root / "src/__init__.py").touch()
    shutil.copy(GRACE / "examples/mini/src/log.py", root / "src/log.py")
    codes = sorted(set(re.findall(r"""["']([A-Z][A-Z0-9_]*(?:\.[A-Z0-9_]+)+)["']""", code)))
    reqs = requirements(name)
    head = (f'# <module-contract id="M-APP" version="1.0.0" role="runtime">\n#   <purpose>Решение задачи {name}</purpose>\n'
            f'#   <depends>M-LOG</depends>\n#   <export>solve</export>\n#   <req>{" ".join(reqs)}</req>\n'
            f'#   <log-codes>{" ".join(codes)}</log-codes>\n# </module-contract>\n')
    (root / "src/app.py").write_text(head + code, encoding="utf-8")
    (root / "docs/requirements-registry.jsonl").write_text("".join(json.dumps(
        {"req_id": r, "rev": 1, "kind": "requirement", "strength": "must", "status": "elicited", "raw_text": t}, ensure_ascii=False) + "\n"
        for r, t in reqs.items()), encoding="utf-8")


def install_claims(root: Path, claims: dict, name: str) -> None:
    """Формализации вокруг утверждений модели. Одобрение условное: замеряются утверждения, а не процедура."""
    out = root / "docs/formalizations"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for rid, text in requirements(name).items():
        fz = {"req": rid, "req_text": text, "req_text_sha256": grace7.text_sha256(text), "tier": "algorithmic", "statement": text,
              "choices": [{"question": "Прочтение?", "chosen": "дословно", "by": "human:experiment"}], "not_covered": ["условия замера"],
              "approved_by": "human:experiment", "claims": claims.get(rid) if isinstance(claims, dict) else None}
        (out / f"{rid}.json").write_text(json.dumps(fz, ensure_ascii=False, indent=1), encoding="utf-8")


def sign_test(wins: int, losses: int) -> float:
    """Двусторонний знаковый тест: насколько легко получить такой перевес случайно."""
    from math import comb
    n = wins + losses
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2 ** n) if n else 1.0
