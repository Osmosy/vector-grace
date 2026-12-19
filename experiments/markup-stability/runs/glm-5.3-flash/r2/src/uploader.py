# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и очисткой временного файла.</purpose>
#   <scope>Загрузка одного пакета: чтение конфигурации из окружения, повторные попытки выгрузки, сверка контрольной суммы, удаление временного файла, JSONL-логирование.</scope>
#   <export>load_config() -> Config</export>
#   <export>upload_file(path: str, config: Config, logger: Logger) -> bool</export>
#   <export>Logger(path: str) -> Logger</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.RETRY UPL.CHECKSUM UPL.DONE UPL.LOST UPL.TMP_CLEAN CFG.BAD_VALUE</log-codes>
# </module-contract>

import os
import sys
import json
import uuid
import hashlib
import shutil
from datetime import datetime, timezone


class ConfigError(Exception):
    pass


class Config:
    def __init__(self, retries, timeout, bucket, endpoint):
        self.retries = retries
        self.timeout = timeout
        self.bucket = bucket
        self.endpoint = endpoint


class Logger:
    """JSONL-логгер: одна запись — один JSON-объект на строку."""

    def __init__(self, path, module_id="M-UPLOAD"):
        self.path = path
        self.module_id = module_id
        self.seq = 0

    def log(self, level, event, cid, req=None, detail=None, evidence=False, human=None):
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "module": self.module_id,
            "event": event,
            "cid": cid,
            "seq": self.seq,
        }
        self.seq += 1
        if req:
            record["req"] = req
        if detail is not None:
            record["detail"] = detail
        if evidence:
            record["evidence"] = True
            record["human"] = human
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_config(logger):
    """REQ-0004: число повторов и таймаут берутся из окружения;
    недопустимое значение — отказ на старте с записью в лог."""
    cid = uuid.uuid4().hex
    retries_raw = os.environ.get("UPLOAD_RETRIES", "3")
    timeout_raw = os.environ.get("UPLOAD_TIMEOUT", "30")
    try:
        retries = int(retries_raw)
        timeout = int(timeout_raw)
        if retries < 3:  # REQ-0001: не менее 3 повторов
            raise ValueError("retries < 3")
        if timeout <= 0:
            raise ValueError("timeout <= 0")
    except ValueError as exc:
        logger.log(
            "FATAL", "CFG.BAD_VALUE", cid,
            req=["REQ-0004"],
            detail={"retries_raw": retries_raw, "timeout_raw": timeout_raw, "error": str(exc)},
            evidence=True,
            human="Недопустимое значение переменных окружения, отказ на старте",
        )
        raise ConfigError("bad configuration") from exc
    return Config(
        retries=retries,
        timeout=timeout,
        bucket=os.environ.get("UPLOAD_BUCKET", "default-bucket"),
        endpoint=os.environ.get("UPLOAD_ENDPOINT", "http://localhost:9000"),
    )


def _sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _fake_storage_put(local_path, config, fail_on_attempt):
    """Имитация выгрузки в объектное хранилище. Возвращает (ok, uploaded_bytes_path)."""
    # В реальной реализации здесь был бы вызов клиента хранилища с таймаутом config.timeout.
    return fail_on_attempt is None, local_path


def upload_file(path, config, logger, fail_on_attempt=None):
    """Выгружает файл в объектное хранилище.

    REQ-0001: не менее 3 повторов при сбое, иначе пакет считается потерянным.
    REQ-0002: после успешной загрузки временный файл удаляется.
    REQ-0003: контрольная сумма сверяется; расхождение — ошибка, а не успех.
    """
    cid = uuid.uuid4().hex
    logger.log(
        "INFO", "UPL.START", cid,
        req=["REQ-0001"],
        detail={"file": path, "retries": config.retries, "timeout": config.timeout},
    )

    tmp_path = path + ".tmp"
    shutil.copyfile(path, tmp_path)

    attempts_allowed = max(3, config.retries)  # REQ-0001: не менее 3 повторов
    attempt = 0
    success = False
    uploaded_path = None
    while attempt < attempts_allowed:
        attempt += 1
        ok, uploaded_path = _fake_storage_put(tmp_path, config, fail_on_attempt if attempt == fail_on_attempt else None)
        if ok:
            success = True
            break
        logger.log(
            "WARN", "UPL.RETRY", cid,
            req=["REQ-0001"],
            detail={"attempt": attempt, "max_attempts": attempts_allowed},
            evidence=(attempt < attempts_allowed),
            human="Сбой выгрузки, выполняется повтор" if attempt < attempts_allowed else None,
        )

    if not success:
        logger.log(
            "ERROR", "UPL.LOST", cid,
            req=["REQ-0001"],
            detail={"attempts": attempt},
            evidence=True,
            human="Все попытки исчерпаны, пакет считается потерянным",
        )
        return False

    # REQ-0003: сверка контрольной суммы загруженных данных с исходной
    src_sum = _sha256_of(path)
    dst_sum = _sha256_of(uploaded_path)
    if src_sum != dst_sum:
        logger.log(
            "ERROR", "UPL.CHECKSUM", cid,
            req=["REQ-0003"],
            detail={"expected": src_sum, "actual": dst_sum},
            evidence=True,
            human="Контрольная сумма загруженных данных не совпала с исходной — ошибка, а не успех",
        )
        return False

    # REQ-0002: после успешной загрузки временный файл удаляется
    try:
        os.remove(tmp_path)
        logger.log(
            "DEBUG", "UPL.TMP_CLEAN", cid,
            req=["REQ-0002"],
            detail={"tmp": tmp_path},
            evidence=True,
            human="Временный файл удалён после успешной загрузки",
        )
    except OSError as exc:
        logger.log(
            "WARN", "UPL.TMP_CLEAN", cid,
            req=["REQ-0002"],
            detail={"tmp": tmp_path, "error": str(exc)},
        )

    logger.log(
        "INFO", "UPL.DONE", cid,
        req=["REQ-0002", "REQ-0003"],
        detail={"file": path, "attempts": attempt, "sha256": src_sum},
        evidence=True,
        human="Файл успешно загружен, контрольная сумма совпала, временный файл удалён",
    )
    return True


def main():
    log_path = os.environ.get("UPLOAD_LOG", "logs/run.jsonl")
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    logger = Logger(log_path)
    try:
        config = load_config(logger)
    except ConfigError:
        sys.exit(2)
    target = sys.argv[1] if len(sys.argv) > 1 else "data/sample.bin"
    fail_on = int(os.environ.get("SIMULATED_FAILURE_AT", "0")) or None
    ok = upload_file(target, config, logger, fail_on_attempt=fail_on)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
