# <module-contract id="M-ETL" version="1.0.0" role="runtime">
#   <purpose>Переносит счета из источника в учётную систему за три фазы и сохраняет данные каждой фазы</purpose>
#   <scope>чтение, проверка, загрузка порциями, сверка того, что дошло</scope>
#   <depends>M-LOG</depends>
#   <export>run(source, target, tables) -> int</export>
#   <req>REQ-0001</req>
#   <log-codes>ETL.EXTRACTED ETL.CHECKED ETL.LOAD_CALL ETL.DONE</log-codes>
# </module-contract>
import json
from pathlib import Path

from src import log

BATCH = 10


def _save(tables: Path, phase: str, rows: list[dict]) -> None:
    """Данные фазы — в таблицу, а не в лог: в записи лога остаются счётчики и ключ cid."""
    with open(tables / f"{phase}.jsonl", "a", encoding="utf-8") as f:
        f.writelines(json.dumps({"proc": log.proc, **r}, ensure_ascii=False) + "\n" for r in rows)


def run(source: list[dict], target, tables: Path) -> int:
    _save(tables, "phase1", [{"cid": "c-run", "id": r["id"], "sum": r["sum"]} for r in source])
    log.emit("M-ETL", "ETL.EXTRACTED", "c-run", detail={"rows": len(source)})

    good = [r for r in source if r["sum"] > 0]
    batches = {f"c-load-{i // BATCH + 1:02d}": good[i:i + BATCH] for i in range(0, len(good), BATCH)}
    _save(tables, "phase2", [{"cid": c, "id": r["id"], "reject": None} for c, rs in batches.items() for r in rs]
          + [{"cid": "c-run", "id": r["id"], "reject": "сумма не больше нуля"} for r in source if r["sum"] <= 0])
    log.emit("M-ETL", "ETL.CHECKED", "c-run", detail={"accepted": len(good), "rejected": len(source) - len(good)})

    for cid, rows in batches.items():
        status = target.post(rows)
        # Дефект примера: 202 («принято в очередь») считается успехом наравне с 200.
        log.emit("M-ETL", "ETL.LOAD_CALL", cid, level="INFO" if status < 300 else "ERROR",
                 detail={"status": status, "rows": len(rows)})

    stored = target.stored()
    _save(tables, "phase3", [{"cid": c, "id": r["id"]} for c, rs in batches.items() for r in rs if r["id"] in stored])
    lost = sum(r["id"] not in stored for r in good)
    log.emit("M-ETL", "ETL.DONE", "c-run", level="INFO", req=["REQ-0001"], claims=["C1"], evidence=True,  # REQ-0001
             human=f"из {len(source)} счетов загружено {len(stored)}, отклонено {len(source) - len(good)}, пропало {lost}",
             detail={"extracted": len(source), "loaded": len(stored), "rejected": len(source) - len(good), "lost": lost})
    return lost
