# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и очисткой временного файла.</purpose>
#   <scope>Один модуль: конфигурация из окружения, выгрузка, повторы, верификация, логирование JSONL.</scope>
#   <export>run_upload(source_path: str, bucket: str, key: str, log_path: str) -> bool</export>
#   <export>load_config(environ: dict) -> dict</export>
#   <export>sha256_of(path: str) -> str</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.RETRY UPL.CHECKSUM_MISMATCH UPL.CLEANUP UPL.DONE UPL.CFG_BAD UPL.LOST</log-codes>
# </module-contract>

import os
import json
import hashlib
import time
import datetime
import tempfile

LOG_PREFIX = "UPL."


class ConfigError(Exception):
    pass


def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def load_config(environ):
    """REQ-0004: повторы и таймаут из окружения; недопустимое значение — ConfigError."""
    retries_raw = environ.get("UPLOAD_RETRIES", "")
    timeout_raw = environ.get("UPLOAD_TIMEOUT", "")
    try:
        retries = int(retries_raw)
        timeout = float(timeout_raw)
    except ValueError:
        raise ConfigError("UPLOAD_RETRIES/UPLOAD_TIMEOUT: не число")
    if retries < 3:
        # REQ-0001: требуется не менее 3 повторов
        raise ConfigError("UPLOAD_RETRIES: меньше 3")
    if timeout <= 0:
        raise ConfigError("UPLOAD_TIMEOUT: должно быть положительным")
    return {"retries": retries, "timeout": timeout}


class JsonlLogger:
    def __init__(self, path, module_id):
        self.path = path
        self.module_id = module_id
        self._seq = 0

    def log(self, event, level="INFO", cid="run", req=None, detail=None, evidence=False, human=None):
        self._seq += 1
        rec = {
            "ts": _now_iso(),
            "level": level,
            "module": self.module_id,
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
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _fake_remote_upload(data, bucket, key, timeout, fail_until):
    """Имитация выгрузки в объектное хранилище; часть попыток может падать."""
    time.sleep(min(timeout, 0.05))
    if fail_until > 0:
        fail_until -= 1
        raise IOError("симуляция сетевого сбоя")
    return hashlib.sha256(data).hexdigest()


def run_upload(source_path, bucket, key, log_path, environ=None):
    environ = environ if environ is not None else dict(os.environ)
    logger = JsonlLogger(log_path, "M-UPLOAD")
    cid = "upload-" + _now_iso().replace(":", "")
    try:
        cfg = load_config(environ)
    except ConfigError as exc:
        logger.log(LOG_PREFIX + "CFG_BAD", level="ERROR", cid=cid,
                   req=["REQ-0004"], detail={"error": str(exc)})
        return False

    logger.log(LOG_PREFIX + "START", cid=cid, detail={"source": source_path, "bucket": bucket, "key": key})
    with open(source_path, "rb") as f:
        data = f.read()
    local_sum = hashlib.sha256(data).hexdigest()

    fail_until = int(environ.get("SIMULATED_FAILURES", "0"))
    last_error = None
    uploaded_sum = None
    for attempt in range(1, cfg["retries"] + 1):
        try:
            uploaded_sum = _fake_remote_upload(data, bucket, key, cfg["timeout"], fail_until)
            break
        except IOError as exc:
            last_error = str(exc)
            # REQ-0001: повтор при сбое выгрузки
            logger.log(LOG_PREFIX + "RETRY", level="WARN", cid=cid,
                       req=["REQ-0001"],
                       detail={"attempt": attempt, "error": last_error},
                       evidence=(attempt == 1),
                       human="Первая попытка выгрузки не удалась, выполняется повтор")
    if uploaded_sum is None:
        # REQ-0001: попытки исчерпаны — пакет потерян
        logger.log(LOG_PREFIX + "LOST", level="FATAL", cid=cid,
                   req=["REQ-0001"], detail={"error": last_error})
        return False

    # REQ-0003: сверка контрольной суммы
    if uploaded_sum != local_sum:
        logger.log(LOG_PREFIX + "CHECKSUM_MISMATCH", level="ERROR", cid=cid,
                   req=["REQ-0003"],
                   detail={"local": local_sum, "remote": uploaded_sum},
                   evidence=True,
                   human="Контрольная сумма удалённых данных не совпала с исходной — успех не засчитан")
        return False

    # REQ-0002: после успешной загрузки временный файл удаляется
    tmp_path = source_path + ".tmp"
    if os.path.exists(tmp_path):
        os.remove(tmp_path)
        logger.log(LOG_PREFIX + "CLEANUP", cid=cid,
                   req=["REQ-0002"], detail={"removed": tmp_path},
                   evidence=True,
                   human="Временный файл удалён после успешной загрузки")

    logger.log(LOG_PREFIX + "DONE", cid=cid,
               req=["REQ-0003"], detail={"sha256": local_sum},
               evidence=True,
               human="Контрольная сумма совпала, загрузка успешна")
    return True


if __name__ == "__main__":
    env = {"UPLOAD_RETRIES": "3", "UPLOAD_TIMEOUT": "1", "SIMULATED_FAILURES": "1"}
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "payload.bin")
        with open(src, "wb") as f:
            f.write(b"grace7-payload")
        open(src + ".tmp", "w").close()
        ok = run_upload(src, "bucket-a", "payload.bin", "logs/run.jsonl", env)
    print("ok" if ok else "failed")
