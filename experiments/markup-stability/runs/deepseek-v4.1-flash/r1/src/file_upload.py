# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и удалением временного файла.</purpose>
#   <scope>Оркестрация временного файла, конфигурация из окружения, повторы выгрузки, проверка SHA-256 и очистка.</scope>
#   <export>upload_file(source_path: str, key: str, storage: _Storage, *, log_path: str | None = None) -> bool</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.CONFIG_OK UPL.CONFIG_INVALID UPL.STAGE_READY UPL.STAGE_FAILED UPL.ATTEMPT UPL.RETRY UPL.LOST UPL.VERIFY_FAILED UPL.CHECKSUM_OK UPL.CHECKSUM_MISMATCH UPL.UPLOADED UPL.TEMP_DELETED UPL.TEMP_DELETE_FAILED UPL.DONE</log-codes>
# </module-contract>

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Protocol
import uuid


class _Storage(Protocol):
    def upload(self, temp_path: str, key: str, timeout: float) -> None: ...

    def download(self, key: str, timeout: float) -> bytes: ...


@dataclass(frozen=True)
class _Config:
    max_retries: int
    timeout: float


class _ConfigError(RuntimeError):
    pass


class _PacketLost(RuntimeError):
    pass


class _VerificationError(RuntimeError):
    pass


class _ChecksumMismatch(RuntimeError):
    pass


class _TempDeleteError(RuntimeError):
    pass


_LEVELS = {"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"}


class _EventLogger:
    def __init__(self, log_path: str) -> None:
        self._path = Path(log_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def emit(
        self,
        *,
        level: str,
        event: str,
        cid: str,
        req: list[str] | None = None,
        detail: dict[str, object] | None = None,
        evidence: bool = False,
        human: str | None = None,
    ) -> None:
        if level not in _LEVELS:
            raise ValueError(f"Недопустимый уровень логирования: {level}")
        if not cid:
            raise ValueError("cid не может быть пустым")

        timestamp = (
            datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z")
        )
        record: dict[str, object] = {
            "ts": timestamp,
            "level": level,
            "module": "M-UPLOAD",
            "event": event,
            "cid": cid,
        }
        if req is not None:
            record["req"] = list(req)
        if detail is not None:
            record["detail"] = detail
        if evidence:
            if not req or not human:
                raise ValueError("Запись-доказательство требует req и human")
            record["evidence"] = True
            record["human"] = human

        with self._path.open("a", encoding="utf-8") as stream:
            stream.write(
                json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
            )


def _load_config(logger: _EventLogger, cid: str) -> _Config:
    raw_retries = os.environ.get("UPLOAD_MAX_RETRIES")
    raw_timeout = os.environ.get("UPLOAD_TIMEOUT_SECONDS")

    try:
        if raw_retries is None or raw_timeout is None:
            raise ValueError(
                "Переменные UPLOAD_MAX_RETRIES и UPLOAD_TIMEOUT_SECONDS должны быть заданы"
            )

        retries = int(raw_retries)
        timeout = float(raw_timeout)

        if retries < 3:
            raise ValueError("UPLOAD_MAX_RETRIES должен быть не меньше 3")
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError(
                "UPLOAD_TIMEOUT_SECONDS должен быть положительным конечным числом"
            )
    except (TypeError, ValueError, OverflowError) as exc:
        logger.emit(
            level="ERROR",
            event="UPL.CONFIG_INVALID",
            cid=cid,
            req=["REQ-0004"],
            evidence=True,
            human="Недопустимые параметры окружения; запуск загрузки отклонен.",
            detail={
                "UPLOAD_MAX_RETRIES": raw_retries,
                "UPLOAD_TIMEOUT_SECONDS": raw_timeout,
                "error": str(exc),
            },
        )
        raise _ConfigError(str(exc)) from exc

    return _Config(max_retries=retries, timeout=timeout)


def _stage_source(source_path: str) -> tuple[str, str]:
    fd, temp_path = tempfile.mkstemp(prefix="upload-", suffix=".tmp")
    digest = hashlib.sha256()

    try:
        with os.fdopen(fd, "wb") as destination:
            with open(source_path, "rb") as source:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    destination.write(chunk)
                    digest.update(chunk)
    except Exception:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise

    return temp_path, digest.hexdigest()


def upload_file(
    source_path: str,
    key: str,
    storage: _Storage,
    *,
    log_path: str | None = None,
) -> bool:
    cid = uuid.uuid4().hex
    effective_log_path = (
        log_path
        if log_path is not None
        else os.getenv("UPLOAD_LOG_PATH", "logs/run.jsonl")
    )
    logger = _EventLogger(effective_log_path)

    logger.emit(
        level="INFO",
        event="UPL.START",
        cid=cid,
        detail={"source_path": source_path, "key": key},
    )

    config = _load_config(logger, cid)

    logger.emit(
        level="INFO",
        event="UPL.CONFIG_OK",
        cid=cid,
        req=["REQ-0004", "REQ-0001"],
        evidence=True,
        human=(
            "UPLOAD_MAX_RETRIES и UPLOAD_TIMEOUT_SECONDS прочитаны из окружения, "
            "значения допустимы, число повторов не меньше 3."
        ),
        detail={
            "UPLOAD_MAX_RETRIES": config.max_retries,
            "UPLOAD_TIMEOUT_SECONDS": config.timeout,
        },
    )

    try:
        temp_path, source_digest = _stage_source(source_path)
    except Exception as exc:
        logger.emit(
            level="ERROR",
            event="UPL.STAGE_FAILED",
            cid=cid,
            req=["REQ-0003"],
            detail={
                "source_path": source_path,
                "error": f"{type(exc).__name__}: {exc}",
            },
        )
        raise

    logger.emit(
        level="INFO",
        event="UPL.STAGE_READY",
        cid=cid,
        detail={
            "temp_path": temp_path,
            "source_sha256": source_digest,
        },
    )

    attempt = 0
    successful_attempt = 0
    max_attempts = config.max_retries + 1

    while attempt <= config.max_retries:
        attempt_number = attempt + 1

        logger.emit(
            level="INFO",
            event="UPL.ATTEMPT",
            cid=cid,
            detail={
                "attempt": attempt_number,
                "max_attempts": max_attempts,
                "key": key,
            },
        )

        try:
            storage.upload(temp_path, key, timeout=config.timeout)
            successful_attempt = attempt_number
            break
        except Exception as exc:
            error_text = f"{type(exc).__name__}: {exc}"

            if attempt < config.max_retries:
                logger.emit(
                    level="WARN",
                    event="UPL.RETRY",
                    cid=cid,
                    req=["REQ-0001"],
                    evidence=True,
                    human=(
                        f"Сбой выгрузки на попытке {attempt_number}; "
                        f"запущен повтор {attempt + 1} из {config.max_retries}."
                    ),
                    detail={
                        "failed_attempt": attempt_number,
                        "next_attempt": attempt_number + 1,
                        "retries_used": attempt + 1,
                        "max_retries": config.max_retries,
                        "error": error_text,
                    },
                )
                attempt += 1
                continue

            logger.emit(
                level="ERROR",
                event="UPL.LOST",
                cid=cid,
                req=["REQ-0001"],
                evidence=True,
                human=(
                    f"После {config.max_retries} повторов выгрузка не удалась; "
                    "пакет считается потерянным."
                ),
                detail={
                    "failed_attempt": attempt_number,
                    "retries_performed": config.max_retries,
                    "max_retries": config.max_retries,
                    "error": error_text,
                },
            )
            raise _PacketLost(
                f"Не удалось выгрузить пакет после {config.max_retries} повторов"
            ) from exc

    retries_performed = successful_attempt - 1

    try:
        uploaded_bytes = storage.download(key, timeout=config.timeout)
    except Exception as exc:
        logger.emit(
            level="ERROR",
            event="UPL.VERIFY_FAILED",
            cid=cid,
            req=["REQ-0003"],
            evidence=True,
            human=(
                "Загруженные данные не удалось получить для сверки контрольной суммы; "
                "успех не подтвержден."
            ),
            detail={
                "key": key,
                "error": f"{type(exc).__name__}: {exc}",
            },
        )
        raise _VerificationError(
            "Не удалось получить загруженные данные для проверки"
        ) from exc

    uploaded_digest = hashlib.sha256(uploaded_bytes).hexdigest()

    if uploaded_digest != source_digest:
        logger.emit(
            level="ERROR",
            event="UPL.CHECKSUM_MISMATCH",
            cid=cid,
            req=["REQ-0003"],
            evidence=True,
            human=(
                "Контрольная сумма загруженных данных не совпадает с исходной; "
                "результат признан ошибкой."
            ),
            detail={
                "key": key,
                "expected_sha256": source_digest,
                "actual_sha256": uploaded_digest,
            },
        )
        raise _ChecksumMismatch("Контрольная сумма загруженных данных не совпадает")

    logger.emit(
        level="INFO",
        event="UPL.CHECKSUM_OK",
        cid=cid,
        req=["REQ-0003"],
        evidence=True,
        human="SHA-256 загруженных данных совпадает с исходным.",
        detail={
            "key": key,
            "expected_sha256": source_digest,
            "actual_sha256": uploaded_digest,
            "matched": True,
        },
    )

    logger.emit(
        level="INFO",
        event="UPL.UPLOADED",
        cid=cid,
        detail={
            "key": key,
            "attempts": successful_attempt,
            "retries_performed": retries_performed,
        },
    )

    try:
        os.unlink(temp_path)
        if os.path.exists(temp_path):
            raise OSError("Временный файл все еще существует после удаления")
    except OSError as exc:
        logger.emit(
            level="ERROR",
            event="UPL.TEMP_DELETE_FAILED",
            cid=cid,
            req=["REQ-0002"],
            evidence=True,
            human="Временный файл не удален после успешной загрузки.",
            detail={
                "temp_path": temp_path,
                "error": f"{type(exc).__name__}: {exc}",
            },
        )
        raise _TempDeleteError("Не удалось удалить временный файл") from exc

    logger.emit(
        level="INFO",
        event="UPL.TEMP_DELETED",
        cid=cid,
        req=["REQ-0002"],
        evidence=True,
        human="Временный файл удален после успешной загрузки.",
        detail={
            "temp_path": temp_path,
            "exists_after": False,
        },
    )

    logger.emit(
        level="INFO",
        event="UPL.DONE",
        cid=cid,
        req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"],
        evidence=True,
        human=(
            "Загрузка завершена: применено 3 повтора, контрольная сумма подтверждена, "
            "временный файл удален, конфигурация взята из окружения."
        ),
        detail={
            "key": key,
            "attempts": successful_attempt,
            "retries_performed": retries_performed,
            "sha256": source_digest,
        },
    )

    return True
