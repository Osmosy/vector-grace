# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и конфигурацией из окружения.</purpose>
#   <scope>Загрузка одного локального файла; валидация конфигурации; логирование в JSONL.</scope>
#   <export>run_upload(src_path: str, dst_url: str, cid: str) -> bool</export>
#   <export>load_config(env: dict) -> dict</export>
#   <export>sha256_of(path: str) -> str</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.RETRY UPL.DONE UPL.FAILED UPL.CHECKSUM UPL.CLEANUP CFG.OK CFG.BAD_VALUE</log-codes>
# </module-contract>

import hashlib
import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

MODULE = "M-UPLOAD"
AREA = "UPL"
_LOG_CODES = {
    "UPL.START", "UPL.RETRY", "UPL.DONE", "UPL.FAILED",
    "UPL.CHECKSUM", "UPL.CLEANUP", "CFG.OK", "CFG.BAD_VALUE",
}
_seq = [0]


def _log(cid: str, event: str, level: str = "INFO", req=None,
         evidence: bool = False, human: str = "", detail=None) -> None:
    # REQ-0004: отказ на старте с записью в лог
    assert event in _LOG_CODES
    _seq[0] += 1
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "module": MODULE,
        "event": event,
        "cid": cid,
        "seq": _seq[0],
        "detail": detail or {},
    }
    if req:
        rec["req"] = req
    if evidence:
        rec["evidence"] = True
        rec["human"] = human
    print(json.dumps(rec, ensure_ascii=False))


def load_config(env: dict) -> dict:
    # REQ-0004: число повторов и таймаут из окружения; недопустимое значение — отказ на старте.
    raw_retries = env.get("UPLOAD_RETRIES", "3")
    raw_timeout = env.get("UPLOAD_TIMEOUT", "30")
    try:
        retries = int(raw_retries)
        if retries < 3:
            raise ValueError(retries)
    except ValueError:
        _log("cfg", "CFG.BAD_VALUE", "FATAL", req=["REQ-0004"],
             human="Недопустимое UPLOAD_RETRIES, отказ на старте",
             detail={"value": raw_retries})
        raise SystemExit(2)
    try:
        timeout = int(raw_timeout)
        if timeout <= 0:
            raise ValueError(timeout)
    except ValueError:
        _log("cfg", "CFG.BAD_VALUE", "FATAL", req=["REQ-0004"],
             human="Недопустимый UPLOAD_TIMEOUT, отказ на старте",
             detail={"value": raw_timeout})
        raise SystemExit(2)
    cfg = {"retries": retries, "timeout": timeout}
    _log("cfg", "CFG.OK", "INFO", req=["REQ-0004"],
         evidence=True, human="Конфигурация валидна, поводы и таймаут из окружения",
         detail=cfg)
    return cfg


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _put(dst_url: str, tmp_path: str, timeout: int) -> None:
    with open(tmp_path, "rb") as f:
        req = urllib.request.Request(dst_url, data=f.read(), method="PUT")
        urllib.request.urlopen(req, timeout=timeout)


def run_upload(src_path: str, dst_url: str, cid: str) -> bool:
    cfg = load_config(dict(os.environ))
    tmp_path = src_path + ".tmp"
    with open(src_path, "rb") as fin, open(tmp_path, "wb") as fout:
        fout.write(fin.read())
    src_sum = sha256_of(src_path)
    _log(cid, "UPL.START", "INFO", req=["REQ-0001"],
         evidence=True, human="Начата загрузка пакета",
         detail={"src": src_path, "sha256": src_sum})

    # REQ-0001: не менее 3 повторов при сбое выгрузки, иначе пакет считается потерянным.
    for attempt in range(1, cfg["retries"] + 1):
        try:
            _put(dst_url, tmp_path, cfg["timeout"])
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            if attempt < cfg["retries"]:
                _log(cid, "UPL.RETRY", "WARN", req=["REQ-0001"],
                     evidence=True,
                     human=f"Сбой выгрузки, повтор {attempt + 1} из {cfg['retries']}",
                     detail={"attempt": attempt, "error": str(exc)})
                time.sleep(0.5)
                continue
            _log(cid, "UPL.FAILED", "ERROR", req=["REQ-0001"],
                 evidence=True, human="Пакет потерян: все повторы исчерпаны",
                 detail={"attempts": attempt, "error": str(exc)})
            return False

        # REQ-0003: сверка контрольной суммы загруженных данных с исходной.
        remote = urllib.request.urlopen(dst_url, timeout=cfg["timeout"]).read()
        dst_sum = hashlib.sha256(remote).hexdigest()
        if dst_sum != src_sum:
            _log(cid, "UPL.CHECKSUM", "ERROR", req=["REQ-0003"],
                 evidence=True, human="Расхождение контрольной суммы — ошибка",
                 detail={"expected": src_sum, "actual": dst_sum})
            return False

        # REQ-0002: после успешной загрузки временный файл удаляется.
        os.remove(tmp_path)
        _log(cid, "UPL.CLEANUP", "DEBUG", req=["REQ-0002"],
             evidence=True, human="Временный файл удалён",
             detail={"tmp": tmp_path})
        _log(cid, "UPL.DONE", "INFO", req=["REQ-0002", "REQ-0003"],
             evidence=True, human="Загрузка успешна, сумма совпала",
             detail={"sha256": src_sum})
        return True
    return False


if __name__ == "__main__":
    run_upload("data/payload.bin", "http://localhost:9000/bucket/payload.bin", cid="run-1")
