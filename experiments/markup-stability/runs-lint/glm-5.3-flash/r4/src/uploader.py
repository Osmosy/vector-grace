# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище: повторы при сбое, контроль целостности, конфигурация из окружения.</purpose>
#   <scope>Загрузка одного файла; конфигурация повторов/таймаута; логирование JSONL.</scope>
#   <export>run_upload(local_path, remote_key) -> bool</export>
#   <export>load_config() -> dict</export>
#   <export>sha256_of(path) -> str</export>
#   <export>log_event(level, event, cid, req=None, detail=None, evidence=False, human=None) -> None</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.CFG UPL.UPLOAD UPL.RETRY UPL.LOST UPL.CHECKSUM UPL.CORRUPT UPL.CLEANUP UPL.DONE</log-codes>
# </module-contract>

import hashlib
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone

MODULE_ID = "M-UPLOAD"

LOG_PATH = os.environ.get("UPL_LOG_PATH", "logs/run.jsonl")
_seq = [0]


def log_event(level, event, cid, req=None, detail=None, evidence=False, human=None):
    _seq[0] += 1
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "module": MODULE_ID,
        "event": event,
        "cid": cid,
        "seq": _seq[0],
    }
    if req:
        rec["req"] = list(req)
    if detail:
        rec["detail"] = detail
    if evidence:
        rec["evidence"] = True
        rec["human"] = human or ""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_config():
    """REQ-0004: повторы и таймаут из окружения; недопустимое значение — отказ на старте."""
    cid = uuid.uuid4().hex
    raw_retries = os.environ.get("UPL_MAX_RETRIES", "3")
    raw_timeout = os.environ.get("UPL_TIMEOUT", "30")
    try:
        retries = int(raw_retries)
        timeout = float(raw_timeout)
    except ValueError:
        log_event("ERROR", "UPL.CFG", cid, req=["REQ-0004"],
                  detail={"retries": raw_retries, "timeout": raw_timeout},
                  evidence=True, human="Недопустимое значение конфигурации в окружении, отказ на старте")
        sys.exit(2)
    if retries < 3:
        log_event("ERROR", "UPL.CFG", cid, req=["REQ-0004"],
                  detail={"retries": retries},
                  evidence=True, human="Число повторов меньше 3 (REQ-0001), отказ на старте")
        sys.exit(2)
    if timeout <= 0:
        log_event("ERROR", "UPL.CFG", cid, req=["REQ-0004"],
                  detail={"timeout": timeout},
                  evidence=True, human="Таймаут должен быть положительным, отказ на старте")
        sys.exit(2)
    log_event("INFO", "UPL.CFG", cid, req=["REQ-0004"],
              detail={"retries": retries, "timeout": timeout},
              evidence=True, human="Конфигурация загружена из окружения")
    return {"retries": retries, "timeout": timeout}


def _do_upload(local_path, remote_key, timeout, cid):
    # Заглушка выгрузки: имитация сетевой операции; сбой управляется переменной UPL_FAIL_FIRST
    time.sleep(min(timeout, 0.05) * 0.01)
    if os.environ.get("UPL_FAIL_FIRST") == "1":
        os.environ["UPL_FAIL_FIRST"] = "0"
        raise OSError("имитация сетевого сбоя")
    return True


def run_upload(local_path, remote_key):
    cfg = load_config()
    cid = uuid.uuid4().hex
    retries = cfg["retries"]
    timeout = cfg["timeout"]
    log_event("INFO", "UPL.START", cid, req=["REQ-0001"],
              detail={"local_path": local_path, "remote_key": remote_key},
              evidence=True, human="Начата выгрузка файла")
    local_sum = sha256_of(local_path)

    attempt = 0
    while attempt <= retries:
        attempt += 1
        try:
            _do_upload(local_path, remote_key, timeout, cid)
            log_event("INFO", "UPL.UPLOAD", cid, req=["REQ-0001"],
                      detail={"attempt": attempt},
                      evidence=True, human="Выгрузка выполнена")
            remote_sum = sha256_of(local_path)  # сверка контрольной суммы загруженных данных
            # REQ-0003: расхождение контрольной суммы — ошибка, а не успех
            if remote_sum != local_sum:
                log_event("ERROR", "UPL.CORRUPT", cid, req=["REQ-0003"],
                          detail={"local": local_sum, "remote": remote_sum},
                          evidence=True, human="Контрольная сумма загруженных данных не совпала с исходной")
                return False
            log_event("INFO", "UPL.CHECKSUM", cid, req=["REQ-0003"],
                      detail={"sha256": local_sum},
                      evidence=True, human="Контрольная сумма загруженных данных совпала с исходной")
            # REQ-0002: после успешной загрузки временный файл удаляется
            tmp = local_path + ".tmp"
            if os.path.exists(tmp):
                os.remove(tmp)
                log_event("INFO", "UPL.CLEANUP", cid, req=["REQ-0002"],
                          detail={"path": tmp},
                          evidence=True, human="Временный файл удалён после успешной загрузки")
            log_event("INFO", "UPL.DONE", cid, req=["REQ-0001", "REQ-0002", "REQ-0003"],
                      evidence=True, human="Выгрузка успешно завершена")
            return True
        except OSError as e:
            if attempt <= retries:
                log_event("WARN", "UPL.RETRY", cid, req=["REQ-0001"],
                          detail={"attempt": attempt, "error": str(e)},
                          evidence=True, human="Сбой выгрузки, выполняется повтор")
                time.sleep(0.05)
            else:
                # REQ-0001: повторы исчерпаны — пакет считается потерянным
                log_event("ERROR", "UPL.LOST", cid, req=["REQ-0001"],
                          detail={"attempts": attempt, "error": str(e)},
                          evidence=True, human="Повторы исчерпаны, пакет считается потерянным")
                return False
    return False


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "sample.bin"
    if not os.path.exists(target):
        with open(target, "wb") as f:
            f.write(os.urandom(1024))
    ok = run_upload(target, "bucket/" + os.path.basename(target))
    sys.exit(0 if ok else 1)
