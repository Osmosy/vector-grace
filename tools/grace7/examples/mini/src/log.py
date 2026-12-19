# <module-contract id="M-LOG" version="1.0.0" role="runtime">
#   <purpose>Пишет записи JSON-конверта в поток, по строке на запись</purpose>
#   <scope>обязательные поля конверта, сквозной seq, сборка из GRACE_BUILD, субстрат из GRACE_SUBSTRATE, без буферизации</scope>
#   <export>emit(module, event, cid, level="INFO", **fields) -> dict</export>
# </module-contract>
import itertools
import json
import os
import sys
from datetime import datetime, timezone

_seq = itertools.count(1)
stream = sys.stdout


def emit(module: str, event: str, cid: str, level: str = "INFO", **fields) -> dict:
    rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
           "level": level, "module": module, "event": event, "cid": cid, "seq": next(_seq), **fields}
    if os.environ.get("GRACE_BUILD"):
        rec["build"] = os.environ["GRACE_BUILD"]
    if os.environ.get("GRACE_SUBSTRATE"):
        rec["substrate"] = os.environ["GRACE_SUBSTRATE"]
    stream.write(json.dumps(rec, ensure_ascii=False) + "\n")
    stream.flush()
    return rec
