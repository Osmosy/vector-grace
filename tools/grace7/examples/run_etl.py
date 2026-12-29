"""Перенос счетов за три фазы. По умолчанию учётная система перегружена и теряет строки без ошибок.

python3 tools/grace7/examples/run_etl.py КАТАЛОГ [--healthy]
"""
import os
import sys
from pathlib import Path

# GRACE_ROOT — копия проекта с внесённой ошибкой (`grace7.py faults`)
sys.path.insert(0, os.environ.get("GRACE_ROOT") or str(Path(__file__).resolve().parent / "etl"))
import src.log as L  # noqa: E402
from src import etl  # noqa: E402


class Target:
    """Учётная система. Под нагрузкой отвечает 202 и разбирает очередь, теряя счета дороже лимита."""

    def __init__(self, healthy: bool):
        self.healthy, self.calls, self.rows = healthy, 0, {}

    def post(self, rows: list[dict]) -> int:
        self.calls += 1
        queued = not self.healthy and self.calls % 3 == 0
        self.rows.update({r["id"]: r for r in rows if not (queued and r["sum"] > 900)})
        return 202 if queued else 200

    def stored(self) -> set[str]:
        return set(self.rows)


def main(out: Path, healthy: bool) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for old in ("run", "phase1", "phase2", "phase3"):
        (out / f"{old}.jsonl").unlink(missing_ok=True)
    source = [{"id": f"INV-{i:03d}", "sum": 0 if i % 25 == 0 else i * 37 % 1000 + 1} for i in range(1, 101)]
    with open(out / "run.jsonl", "w", encoding="utf-8") as L.stream:
        etl.run(source, Target(healthy), out)
        L.finish("c-run")


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--healthy" in sys.argv[2:])
