# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и удалением временного файла.</purpose>
#   <scope>Один модуль: чтение конфигурации из окружения, выгрузка с повторами, верификация контрольной суммы, очистка.</scope>
#   <export>load_config() -> UploadConfig</export>
#   <export>upload_file(path: str, config: UploadConfig, cid: str) -> bool</export>
#   <export>main() -> int</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.RETRY UPL.CHECKSUM_FAIL UPL.DONE UPL.LOST CFG.BAD_VALUE</log-codes>
# </module-contract>

import hashlib
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class UploadConfig:
    retries: int
    timeout: float


class JsonlLogger:
    def __init__(self, path):
        self._fh = open(path, "a", encoding="utf-8")
        self._seq = 0

    def write(self, level, event, cid, req=None, detail=None, evidence=False, human=None):
        self._seq += 1
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "module": "M-UPLOAD",
            "event": event,
            "cid": cid,
            "seq": self._seq,
        }
        if req:
            rec["req"] = list(req)
        if detail:
            rec["detail"] = detail
        if evidence:
            rec["evidence"] = True
            rec["human"] = human or ""
        self._fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._fh.flush()


def load_config(logger, cid):
    # REQ-0004: число повторов и таймаут берутся из окружения
    retries_raw = os.environ.get("UPLOAD_RETRIES", "3")
    timeout_raw = os.environ.get("UPLOAD_TIMEOUT", "5")
    try:
        retries = int(retries_raw)
        if retries < 3:
            raise ValueError("retries < 3")
    except ValueError:
        # REQ-0004: недопустимое значение — отказ на старте с записью в лог
        logger.write("FATAL", "CFG.BAD_VALUE", cid, req=["REQ-0004"],
                     detail={"var": "UPLOAD_RETRIES", "value": retries_raw})
        sys.exit(2)
    try:
        timeout = float(timeout_raw)
        if timeout <= 0:
            raise ValueError("timeout <= 0")
    except ValueError:
        # REQ-0004: недопустимое значение — отказ на старте с записью в лог
        logger.write("FATAL", "CFG.BAD_VALUE", cid, req=["REQ-0004"],
                     detail={"var": "UPLOAD_TIMEOUT", "value": timeout_raw})
        sys.exit(2)
    return UploadConfig(retries=retries, timeout=timeout)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _put_object(tmp_path, config, attempt):
    # Имитация выгрузки в объектное хранилище; может дать сбой по флагу окружения.
    time.sleep(0.01)
    if os.environ.get("UPLOAD_SIMULATE_FAIL") == "1":
        raise IOError("simulated storage failure")
    dst = os.path.join(os.environ.get("UPLOAD_DEST", "/tmp/objectstore"),
                       os.path.basename(tmp_path))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(tmp_path, "rb") as src, open(dst, "wb") as out:
        out.write(src.read())
    return dst


def upload_file(path, config, cid, logger):
    logger.write("INFO", "UPL.START", cid, req=["REQ-0001"],
                 detail={"file": path, "retries": config.retries})
    local_sha = _sha256(path)
    last_err = None
    for attempt in range(1, config.retries + 1):
        try:
            dst = _put_object(path, config, attempt)
            remote_sha = _sha256(dst)
            if remote_sha != local_sha:
                # REQ-0003: расхождение контрольной суммы — ошибка, а не успех
                logger.write("ERROR", "UPL.CHECKSUM_FAIL", cid, req=["REQ-0003"],
                             detail={"attempt": attempt, "local": local_sha,
                                     "remote": remote_sha})
                last_err = "checksum mismatch"
                continue
            # REQ-0002: после успешной загрузки временный файл удаляется
            os.remove(path)
            logger.write("INFO", "UPL.DONE", cid,
                         req=["REQ-0001", "REQ-0002", "REQ-0003"],
                         evidence=True,
                         human="файл выгружен, контрольная сумма совпала, временный файл удалён",
                         detail={"file": path, "sha256": local_sha,
                                 "attempts": attempt})
            return True
        except (IOError, OSError) as exc:
            last_err = str(exc)
            # REQ-0001: не менее 3 повторов при сбое выгрузки
            logger.write("WARN", "UPL.RETRY", cid, req=["REQ-0001"],
                         detail={"attempt": attempt, "error": last_err})
            time.sleep(0.01)
    logger.write("ERROR", "UPL.LOST", cid, req=["REQ-0001"],
                 evidence=True,
                 human="все попытки исчерпаны, пакет считается потерянным",
                 detail={"error": last_err, "retries": config.retries})
    return False


def main():
    cid = uuid.uuid4().hex
    logger = JsonlLogger("logs/run.jsonl")
    config = load_config(logger, cid)
    src = os.environ.get("UPLOAD_FILE", "input/sample.bin")
    ok = upload_file(src, config, cid, logger)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
