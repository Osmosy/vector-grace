"""Обработчик без единой ошибки, который через полгода перестаёт успевать. Время модельное.

python3 tools/grace7/examples/run_backlog.py ДНЕЙ ФАЙЛ_ЛОГА

Мощность постоянна — 42 задания в час, приход начинается с 33 и растёт на 0,07 в час за сутки.
"""
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# GRACE_ROOT — копия проекта с внесённой ошибкой (`grace7.py faults`)
sys.path.insert(0, os.environ.get("GRACE_ROOT") or str(Path(__file__).resolve().parent / "backlog"))
import src.log as L  # noqa: E402
from src.worker import Worker  # noqa: E402


def main(days: int, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 6, 1, tzinfo=timezone.utc)
    worker, carry = Worker(42), 0.0
    with open(out, "w", encoding="utf-8") as L.stream:
        for h in range(days * 24):
            carry += 33 + 0.07 * (h / 24)
            n, carry = int(carry), carry % 1
            begin = start + timedelta(hours=h)
            worker.hour([begin + timedelta(seconds=3600 * i / n) for i in range(n)], begin + timedelta(hours=1))
        L.finish("c-run", ts=start + timedelta(days=days))


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
