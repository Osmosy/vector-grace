"""Прогоняет решение на входах, которые придумала модель, и пишет logs/run.jsonl."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
import src.log as L  # noqa: E402

(root / "logs").mkdir(exist_ok=True)
with open(root / "logs/run.jsonl", "w", encoding="utf-8") as L.stream:
    from src.app import solve
    cases = json.loads((root / "scenario.json").read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        sys.exit("scenario.json — непустой список входов")
    for case in cases:
        solve(case)
    L.finish("c-run")
