# <module-contract id="M-LOG" version="1.1.0" role="runtime">
#   <purpose>Пишет записи JSON-конверта в поток, по строке на запись</purpose>
#   <scope>обязательные поля конверта, proc и сквозной seq процесса, запись о завершении прогона, сборка из GRACE_BUILD, субстрат из GRACE_SUBSTRATE, без буферизации</scope>
#   <export>emit(module, event, cid, level="INFO", **fields) -> dict</export>
#   <export>finish(cid) -> dict</export>
#   <log-codes>LOG.END</log-codes>
# </module-contract>
import json
import os
import sys
import threading
import uuid
from datetime import datetime, timezone

stream = sys.stdout
_lock = threading.Lock()


def _new_proc() -> None:
    """Свой proc и seq с единицы: при старте и в дочернем процессе после fork."""
    global proc, _seq, _lock
    proc, _seq, _lock = f"p{os.getpid()}-{uuid.uuid4().hex[:6]}", 0, threading.Lock()


_new_proc()
if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_new_proc)


def emit(module: str, event: str, cid: str, level: str = "INFO", **fields) -> dict:
    global _seq
    with _lock:  # номер и строка — одно действие, иначе потоки перепутают порядок
        _seq += 1
        rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
               "level": level, "module": module, "event": event, "cid": cid, "proc": proc, "seq": _seq, **fields}
        if event == "LOG.END":
            rec["run_end"] = {"records": _seq}
        if os.environ.get("GRACE_BUILD"):
            rec["build"] = os.environ["GRACE_BUILD"]
        if os.environ.get("GRACE_SUBSTRATE"):
            rec["substrate"] = os.environ["GRACE_SUBSTRATE"]
        stream.write(json.dumps(rec, ensure_ascii=False) + "\n")
        stream.flush()
    return rec


def finish(cid: str) -> dict:
    """Последняя запись процесса: без неё потерю хвоста лога не увидеть."""
    return emit("M-LOG", "LOG.END", cid)
