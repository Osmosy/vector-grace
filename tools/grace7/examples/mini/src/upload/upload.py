# <module-contract id="M-UPLOAD" version="1.3.0" role="runtime">
#   <purpose>Загружает файл с повторами при сетевых сбоях</purpose>
#   <scope>повторы по Config.retries (не меньше трёх после первой попытки), проверка контрольной суммы, удаление временного файла, итоговый статус</scope>
#   <depends>M-CONFIG M-STORAGE M-LOG</depends>
#   <export>upload_file(path, cid) -> UploadResult</export>
#   <req>REQ-0001 REQ-0002</req>
#   <decision>ADR-0001</decision>
#   <log-codes>UPL.START UPL.RETRY UPL.DONE UPL.FAIL UPL.TMP_CLEANED</log-codes>
#   <assumes>Хранилище подтверждает запись только после того, как данные сохранены (put не возвращается раньше)</assumes>
# </module-contract>
import hashlib
import os
from dataclasses import dataclass

from src.config import load_config
from src.log import emit
from src.upload.storage import put

MIN_RETRIES = 3  # повторов после первой попытки, не попыток всего (прочтение записано в docs/formalizations)


@dataclass
class UploadResult:
    ok: bool
    attempts: int


def upload_file(path: str, cid: str) -> UploadResult:
    cfg = load_config(cid)
    data = open(path, "rb").read()
    emit("M-UPLOAD", "UPL.START", cid, req=["REQ-0001"], detail={"path": path, "bytes": len(data)})
    max_attempts = cfg.retries + 1
    max_attempts = max(max_attempts, MIN_RETRIES + 1)  # REQ-0001
    for attempt in range(1, max_attempts + 1):
        try:
            digest = put(os.path.basename(path), data, cid)
        except OSError as e:
            emit("M-UPLOAD", "UPL.RETRY", cid, level="WARN", req=["REQ-0001"],
                 detail={"attempt": attempt, "max": max_attempts, "configured": cfg.retries, "cause": repr(e)})
            continue
        ok = digest == hashlib.sha256(data).hexdigest()
        floor_held = max_attempts - 1 >= MIN_RETRIES  # доказательство — проверка условия требования, а не факт загрузки
        emit("M-UPLOAD", "UPL.DONE", cid, level="INFO" if floor_held else "ERROR", req=["REQ-0001"], evidence=True,
             human=f"файл загружен с попытки {attempt} из {max_attempts}; повторов разрешено {max_attempts - 1}"
                   f"{'' if floor_held else ' — МЕНЬШЕ трёх'}; "
                   f"контрольная сумма {'совпала' if ok else 'НЕ совпала'}",
             detail={"attempts": attempt, "max": max_attempts, "retries_allowed": max_attempts - 1, "floor": MIN_RETRIES,
                     "configured": cfg.retries, "checksum_match": ok})
        os.remove(path)  # REQ-0002
        gone = not os.path.exists(path)  # доказательство — факт после действия, а не сам факт вызова
        emit("M-UPLOAD", "UPL.TMP_CLEANED", cid, level="INFO" if gone else "ERROR", req=["REQ-0002"], evidence=True,
             human="временный файл удалён после успешной загрузки" if gone else "временный файл остался после загрузки",
             detail={"path": path, "exists_after": not gone})
        return UploadResult(ok=ok, attempts=attempt)
    emit("M-UPLOAD", "UPL.FAIL", cid, level="ERROR", req=["REQ-0001"], evidence=True,
         human=f"загрузка не удалась за {max_attempts} попыток ({max_attempts - 1} повторов); пакет считается потерянным",
         detail={"attempts": max_attempts, "retries_allowed": max_attempts - 1, "configured": cfg.retries})
    return UploadResult(ok=False, attempts=max_attempts)
