"""Два судьи для `grace7 faults`: скрытые проверки и тесты другой модели. Печатает упавшее с приставкой, чьё оно."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
root = Path(os.environ["GRACE_ROOT"])
bad = [f"{who}.{n}" for who, (suite, names) in plan.items() for n in sorted(common.failed(root, Path(suite), names, os.environ.get("MODEL_WRAP", "")))]
print("\n".join(f"FAIL: {b}" for b in bad))
sys.exit(bool(bad))
