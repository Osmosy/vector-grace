# <module-contract id="M-UPLOAD" version="1.3.0" role="runtime">
#   <purpose>Загружает файл с повторами при сетевых сбоях</purpose>
#   <scope>повторы по Config.retries, проверка контрольной суммы, удаление временного файла, итоговый статус</scope>
#   <depends>M-CONFIG M-STORAGE M-LOG</depends>
#   <export>upload_file(path, cid) -> UploadResult</export>
#   <req>REQ-0001 REQ-0002</req>
#   <log-codes>UPL.START UPL.RETRY UPL.DONE UPL.FAIL UPL.TMP_CLEANED</log-codes>
# </module-contract>
import hashlib
import os
from dataclasses import dataclass

from src.config import load_config
from src.log import emit
from src.upload.storage import put


@dataclass
class UploadResult:
    ok: bool
    attempts: int


def upload_file(path: str, cid: str) -> UploadResult:
    cfg = load_config(cid)
    data = open(path, "rb").read()
    emit("M-UPLOAD", "UPL.START", cid, req=["REQ-0001"], detail={"path": path, "bytes": len(data)})
    for attempt in range(1, cfg.retries + 1):  # REQ-0001
        try:
            digest = put(os.path.basename(path), data, cid)
        except OSError as e:
            emit("M-UPLOAD", "UPL.RETRY", cid, level="WARN", req=["REQ-0001"],
                 detail={"attempt": attempt, "max": cfg.retries, "cause": repr(e)})
            continue
        ok = digest == hashlib.sha256(data).hexdigest()
        emit("M-UPLOAD", "UPL.DONE", cid, req=["REQ-0001"], evidence=True,
             human=f"файл загружен с попытки {attempt} из {cfg.retries}; контрольная сумма {'совпала' if ok else 'НЕ совпала'}",
             detail={"attempts": attempt, "max": cfg.retries, "checksum_match": ok})
        os.remove(path)  # REQ-0002
        emit("M-UPLOAD", "UPL.TMP_CLEANED", cid, req=["REQ-0002"], evidence=True,
             human="временный файл удалён после успешной загрузки",
             detail={"path": path, "exists_after": os.path.exists(path)})
        return UploadResult(ok=ok, attempts=attempt)
    emit("M-UPLOAD", "UPL.FAIL", cid, level="ERROR", req=["REQ-0001"], evidence=True,
         human=f"загрузка не удалась за {cfg.retries} попыток; пакет считается потерянным",
         detail={"attempts": cfg.retries})
    return UploadResult(ok=False, attempts=cfg.retries)
