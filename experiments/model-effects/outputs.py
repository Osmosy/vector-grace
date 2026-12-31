"""Печатает ответы решения на входах прогона: по ним видно, проявилась ли ошибка вообще."""
import json
import os
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
import src.log as L  # noqa: E402

L.stream = open(os.devnull, "w")
from src.app import solve  # noqa: E402

print("\nОТВЕТЫ " + json.dumps([solve(x) for x in json.loads((root / "scenario.json").read_text(encoding="utf-8"))], sort_keys=True, default=str))
