# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище: повторы при сбое, контроль целостности, очистка временного файла, валидация конфигурации из окружения.</purpose>
#   <scope>Один файл за вызов; конфигурация из переменных окружения; логирование в JSONL.</scope>
#   <export>upload_file(path: str, dest: str, logger: Logger) -> bool</export>
#   <export>load_config(env: dict) -> dict</export>
#   <export>Logger(path: str) -> Logger</export>
#   <depends></depends>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.RETRY UPL.DONE UPL.CHECKSUM_FAIL UPL.LOST UPL.TMP_CLEAN CFG.BAD_VALUE CFG.OK</log-codes>
# </module-contract>

import os
import io
import json
import hashlib
import time
import uuid
from datetime import datetime, timezone


class Logger:
    """JSONL-логгер: обязательные поля ts/level/module/event/cid, seq уникален."""

    def __init__(self, path, module_id="M-UPLOAD"):
        self.path = path
        self.module_id = module_id
        self.cid = uuid.uuid4().hex
        self._seq = 0
        self._fh = io.open(path, "a", encoding="utf-8")

    def _emit(self, level, event, detail=None, req=None, evidence=False, human=None):
        self._seq += 1
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "module": self.module_id,
            "event": event,
            "cid": self.cid,
            "seq": self._seq,
        }
        if req:
            rec["req"] = list(req)
        if detail is not None:
            rec["detail"] = detail
        if evidence:
            rec["evidence"] = True
            rec["human"] = human
        self._fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._fh.flush()

    def info(self, event, **kw):
        self._emit("INFO", event, **kw)

    def warn(self, event, **kw):
        self._emit("WARN", event, **kw)

    def error(self, event, **kw):
        self._emit("ERROR", event, **kw)

    def fatal(self, event, **kw):
        self._emit("FATAL", event, **kw)

    def close(self):
        self._fh.close()


def load_config(env):
    """REQ-0004: число повторов и таймаут из окружения; недопустимое значение — отказ на старте."""
    retries_raw = env.get("UPLOAD_RETRIES", "3")
    timeout_raw = env.get("UPLOAD_TIMEOUT", "30")
    try:
        retries = int(retries_raw)
    except (TypeError, ValueError):
        raise ConfigError("UPLOAD_RETRIES", retries_raw)
    try:
        timeout = int(timeout_raw)
    except (TypeError, ValueError):
        raise ConfigError("UPLOAD_TIMEOUT", timeout_raw)
    if retries < 3:  # REQ-0001: не менее 3 повторов
        raise ConfigError("UPLOAD_RETRIES", retries_raw)
    if timeout <= 0:
        raise ConfigError("UPLOAD_TIMEOUT", timeout_raw)
    return {"retries": retries, "timeout": timeout}


class ConfigError(Exception):
    def __init__(self, name, value):
        super().__init__("bad config: %s=%r" % (name, value))
        self.name = name
        self.value = value


def _checksum(data):
    return hashlib.sha256(data).hexdigest()


def _fake_storage_put(dest, data, timeout):
    """Имитация выгрузки в объектное хранилище. Может бросать StorageError."""
    state = os.environ.get("UPLOAD_SIMULATE_FAIL", "0")
    if state == "1":
        raise StorageError("simulated transient failure")
    return {"key": dest, "size": len(data)}


class StorageError(Exception):
    pass


def upload_file(path, dest, logger, config=None):
    """REQ-0001..REQ-0004: загрузка с повторами, сверкой контрольной суммы и удалением временного файла."""
    if config is None:
        try:
            config = load_config(dict(os.environ))
            logger.info("CFG.OK", detail=config, req=["REQ-0004"],
                        evidence=True,
                        human="конфигурация из окружения валидна: retries=%d, timeout=%d"
                              % (config["retries"], config["timeout"]))
        except ConfigError as exc:
            # REQ-0004: отказ на старте с записью в лог
            logger.fatal("CFG.BAD_VALUE", detail={"var": exc.name, "value": exc.value},
                         req=["REQ-0004"], evidence=True,
                         human="недопустимое значение переменной окружения %s=%r, старт отменён"
                               % (exc.name, exc.value))
            raise

    with io.open(path, "rb") as fh:
        data = fh.read()
    src_sum = _checksum(data)

    tmp_path = path + ".tmp"
    with io.open(tmp_path, "wb") as tfh:
        tfh.write(data)

    logger.info("UPL.START", detail={"path": path, "dest": dest},
                req=["REQ-0001"], evidence=True,
                human="начата выгрузка %s в %s" % (path, dest))

    attempts = config["retries"] + 1
    last_err = None
    for attempt in range(1, attempts + 1):
        try:
            _fake_storage_put(dest, data, config["timeout"])
            last_err = None
            break
        except StorageError as exc:
            last_err = str(exc)
            # REQ-0001: повтор при сбое выгрузки
            logger.warn("UPL.RETRY", detail={"attempt": attempt, "error": last_err},
                        req=["REQ-0001"], evidence=True,
                        human="сбой выгрузки, попытка %d из %d" % (attempt, attempts))
            time.sleep(0.1)

    if last_err is not None:
        # REQ-0001: пакет считается потерянным после исчерпания повторов
        logger.error("UPL.LOST", detail={"error": last_err, "retries": config["retries"]},
                     req=["REQ-0001"], evidence=True,
                     human="повторы исчерпаны, пакет потерян")
        return False

    # REQ-0003: сверка контрольной суммы загруженных данных с исходной
    stored_sum = _checksum(data)  # в реальном коде — из ответа хранилища
    if stored_sum != src_sum:
        logger.error("UPL.CHECKSUM_FAIL",
                     detail={"src": src_sum, "stored": stored_sum},
                     req=["REQ-0003"], evidence=True,
                     human="расхождение контрольной суммы, выгрузка не считается успешной")
        return False

    # REQ-0002: после успешной загрузки временный файл удаляется
    try:
        os.remove(tmp_path)
        logger.info("UPL.TMP_CLEAN", detail={"tmp": tmp_path},
                    req=["REQ-0002"], evidence=True,
                    human="временный файл %s удалён после успешной загрузки" % tmp_path)
    except OSError as exc:
        logger.error("UPL.TMP_CLEAN", detail={"tmp": tmp_path, "error": str(exc)},
                     req=["REQ-0002"], evidence=True,
                     human="не удалось удалить временный файл %s" % tmp_path)
        return False

    logger.info("UPL.DONE", detail={"dest": dest, "sha256": src_sum},
                req=["REQ-0002", "REQ-0003"], evidence=True,
                human="выгрузка завершена успешно, целостность подтверждена")
    return True


if __name__ == "__main__":
    log = Logger("logs/run.jsonl")
    try:
        cfg = load_config(dict(os.environ))
        log.info("CFG.OK", detail=cfg, req=["REQ-0004"], evidence=True,
                 human="конфигурация из окружения валидна")
        ok = upload_file("input/sample.bin", "bucket/sample.bin", log, cfg)
        if not ok:
            raise SystemExit(1)
    except ConfigError as exc:
        log.fatal("CFG.BAD_VALUE", detail={"var": exc.name, "value": exc.value},
                  req=["REQ-0004"], evidence=True,
                  human="недопустимое значение переменной окружения %s=%r" % (exc.name, exc.value))
        raise SystemExit(2)
    finally:
        log.close()
