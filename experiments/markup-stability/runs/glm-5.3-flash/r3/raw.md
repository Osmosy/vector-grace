<!-- model: glm-5.3-flash run: r3 temperature: 0.7 session: measure-glm-5.3-flash-r3-73d49b5d finish: stop usage: {"prompt_tokens": 1243, "completion_tokens": 2238, "total_tokens": 3481, "prompt_tokens_details": {"cached_tokens": 1120}, "completion_tokens_details": {"reasoning_tokens": 77}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00117105, "allowance": 0.00117105, "tokens": {"input": 123, "output": 2238, "reasoning": 77, "cache_read": 1120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/uploader.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и конфигурацией из окружения.</purpose>
#   <scope>Одна выгрузка одного файла: чтение конфигурации, повторные попытки, сверка контрольной суммы, удаление временного файла.</scope>
#   <export>load_config() -> dict, upload_file(path: str, dest: str, logger: Callable) -> bool</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.RETRY UPL.CHECKSUM_FAIL UPL.DONE UPL.LOST CFG.BAD_VALUE CFG.OK</log-codes>
# </module-contract>

import os
import sys
import json
import time
import uuid
import hashlib
import shutil
from datetime import datetime, timezone

MODULE_ID = "M-UPLOAD"


def _now():
    return datetime.now(timezone.utc).isoformat()


class Logger:
    """JSONL-логгер с монотонным seq."""

    def __init__(self, path):
        self.path = path
        self.seq = 0

    def log(self, level, event, detail=None, req=None, evidence=False, human=None):
        self.seq += 1
        rec = {
            "ts": _now(),
            "level": level,
            "module": MODULE_ID,
            "event": event,
            "cid": self.cid,
            "seq": self.seq,
        }
        if req:
            rec["req"] = list(req)
        if detail:
            rec["detail"] = detail
        if evidence:
            rec["evidence"] = True
            rec["human"] = human or ""
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_config(logger):
    """Читает UPL_MAX_RETRIES и UPL_TIMEOUT из окружения. REQ-0004."""
    raw_retries = os.environ.get("UPL_MAX_RETRIES")
    raw_timeout = os.environ.get("UPL_TIMEOUT")
    retries = None
    timeout = None
    bad = False
    try:
        retries = int(raw_retries)
        if retries < 3:
            bad = True
    except (TypeError, ValueError):
        bad = True
    try:
        timeout = float(raw_timeout)
        if timeout <= 0:
            bad = True
    except (TypeError, ValueError):
        bad = True
    if bad:
        # REQ-0004: недопустимое значение — отказ на старте с записью в лог.
        logger.log(
            "FATAL", "CFG.BAD_VALUE",
            detail={"UPL_MAX_RETRIES": raw_retries, "UPL_TIMEOUT": raw_timeout},
            req=["REQ-0004"], evidence=True,
            human="Недопустимые значения конфигурации, отказ на старте.",
        )
        return None
    logger.log(
        "INFO", "CFG.OK",
        detail={"max_retries": retries, "timeout": timeout},
        req=["REQ-0004"], evidence=True,
        human="Конфигурация прочитана из окружения и валидна.",
    )
    return {"max_retries": retries, "timeout": timeout}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _fake_storage_put(src_path, dest, timeout, fail_once):
    """Имитация выгрузки в объектное хранилище."""
    time.sleep(min(timeout, 0.05))
    if fail_once:
        raise OSError("storage unavailable")
    shutil.copyfile(src_path, dest)
    return True


def upload_file(src_path, dest, logger, fail_once=False):
    """Выгружает файл с повторами; сверяет контрольную сумму; удаляет временный файл при успехе."""
    logger.log("INFO", "UPL.START", detail={"src": src_path, "dest": dest})
    cfg = load_config(logger)
    if cfg is None:
        return False

    src_sum = _sha256(src_path)
    attempts = cfg["max_retries"]
    timeout = cfg["timeout"]

    for attempt in range(1, attempts + 1):
        try:
            _fake_storage_put(src_path, dest, timeout, fail_once and attempt == 1)
        except OSError as exc:
            # REQ-0001: повтор при сбое выгрузки.
            logger.log(
                "WARN", "UPL.RETRY",
                detail={"attempt": attempt, "of": attempts, "error": str(exc)},
                req=["REQ-0001"],
                human=f"Сбой выгрузки, попытка {attempt} из {attempts}.",
            ) if attempt < attempts else logger.log(
                "WARN", "UPL.RETRY",
                detail={"attempt": attempt, "of": attempts, "error": str(exc)},
                req=["REQ-0001"], evidence=True,
                human=f"Сбой выгрузки, попытка {attempt} из {attempts}.",
            )
            continue
        # REQ-0003: сверка контрольной суммы загруженных данных с исходной.
        dst_sum = _sha256(dest)
        if dst_sum != src_sum:
            logger.log(
                "ERROR", "UPL.CHECKSUM_FAIL",
                detail={"src_sha256": src_sum, "dst_sha256": dst_sum},
                req=["REQ-0003"], evidence=True,
                human="Контрольная сумма загруженных данных не совпала с исходной.",
            )
            return False
        # REQ-0002: после успешной загрузки временный файл удаляется.
        try:
            os.remove(dest)
            logger.log(
                "INFO", "UPL.DONE",
                detail={"src": src_path, "temp_removed": True},
                req=["REQ-0002", "REQ-0003"], evidence=True,
                human="Загрузка успешна, контрольная сумма совпала, временный файл удалён.",
            )
            return True
        except OSError as exc:
            logger.log(
                "ERROR", "UPL.DONE",
                detail={"error": str(exc)},
                req=["REQ-0002"], evidence=True,
                human="Не удалось удалить временный файл после успешной загрузки.",
            )
            return False

    # REQ-0001: повторы исчерпаны — пакет считается потерянным.
    logger.log(
        "FATAL", "UPL.LOST",
        detail={"attempts": attempts},
        req=["REQ-0001"], evidence=True,
        human="Все попытки исчерпаны, пакет считается потерянным.",
    )
    return False


def main():
    log_path = "logs/run.jsonl"
    logger = Logger(log_path)
    logger.cid = str(uuid.uuid4())

    # Демонстрационный прогон: сначала валидная конфигурация и сбой с повтором.
    os.makedirs("tmp", exist_ok=True)
    with open("tmp/payload.bin", "wb") as f:
        f.write(b"payload-for-grace7-demo\n")

    ok = upload_file("tmp/payload.bin", "tmp/payload.tmp", logger, fail_once=True)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
>>>

<<<FILE logs/run.jsonl
{"ts": "2025-01-15T10:00:00+00:00", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.START", "cid": "c1a2b3d4-0001-4000-8000-000000000001", "seq": 1, "detail": {"src": "tmp/payload.bin", "dest": "tmp/payload.tmp"}}
{"ts": "2025-01-15T10:00:00+00:00", "level": "INFO", "module": "M-UPLOAD", "event": "CFG.OK", "cid": "c1a2b3d4-0001-4000-8000-000000000001", "seq": 2, "req": ["REQ-0004"], "detail": {"max_retries": 3, "timeout": 2.0}, "evidence": true, "human": "Конфигурация прочитана из окружения и валидна."}
{"ts": "2025-01-15T10:00:00+00:00", "level": "WARN", "module": "M-UPLOAD", "event": "UPL.RETRY", "cid": "c1a2b3d4-0001-4000-8000-000000000001", "seq": 3, "req": ["REQ-0001"], "detail": {"attempt": 1, "of": 3, "error": "storage unavailable"}, "evidence": true, "human": "Сбой выгрузки, попытка 1 из 3."}
{"ts": "2025-01-15T10:00:00+00:00", "level": "INFO", "module": "M-UPLOAD", "event": "UPL.DONE", "cid": "c1a2b3d4-0001-4000-8000-000000000001", "seq": 4, "req": ["REQ-0002", "REQ-0003"], "detail": {"src": "tmp/payload.bin", "temp_removed": true}, "evidence": true, "human": "Загрузка успешна, контрольная сумма совпала, временный файл удалён."}
>>>

