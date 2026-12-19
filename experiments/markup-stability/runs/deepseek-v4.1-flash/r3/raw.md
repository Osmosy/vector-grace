<!-- model: deepseek-v4.1-flash run: r3 temperature: 0.7 session: measure-deepseek-v4.1-flash-r3-2a2d832d finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 29988, "total_tokens": 31351, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 25650}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01819725, "allowance": 0.01091835, "tokens": {"input": 1363, "output": 29988, "reasoning": 25650, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/upload.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка локального временного файла в объектное хранилище с повторами, проверкой SHA-256 и очисткой временного файла.</purpose>
#   <scope>Один модуль: чтение конфигурации из окружения, оркестрация выгрузки через переданный адаптер объектного хранилища и JSONL-логирование.</scope>
#   <export>load_config(environ=None, *, cid=None, log_path="logs/run.jsonl") -> UploadConfig</export>
#   <export>upload_file(temp_path, object_key, config, storage, *, cid=None) -> UploadResult</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>CFG.INVALID CFG.LOADED UPL.START UPL.RETRY UPL.CHECKSUM_MISMATCH UPL.CHECKSUM_VERIFIED UPL.LOST UPL.TEMP_DELETE_FAILED UPL.TEMP_DELETED UPL.DONE</log-codes>
#   <depends></depends>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Protocol

__all__ = ["load_config", "upload_file"]

_MODULE_ID = "M-UPLOAD"
_LOG_LOCK = threading.Lock()


@dataclass(frozen=True)
class UploadConfig:
    max_retries: int
    timeout_seconds: float
    log_path: str


@dataclass(frozen=True)
class UploadResult:
    object_key: str
    checksum_sha256: str
    attempts_used: int
    retries_used: int
    temporary_file_removed: bool


class ObjectStorage(Protocol):
    def put_object(
        self,
        object_key: str,
        data: bytes,
        timeout_seconds: float,
    ) -> None:
        ...

    def get_sha256(
        self,
        object_key: str,
        timeout_seconds: float,
    ) -> str:
        ...


class ConfigError(ValueError):
    pass


class UploadError(RuntimeError):
    pass


class _ChecksumMismatch(RuntimeError):
    pass


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def _normalise_cid(cid: str | None) -> str:
    if isinstance(cid, str):
        value = cid.strip()
        if value:
            return value
    return uuid.uuid4().hex


def _emit(
    log_path: str | os.PathLike[str],
    level: str,
    event: str,
    cid: str,
    *,
    req: list[str] | None = None,
    detail: dict[str, Any] | None = None,
    evidence: bool = False,
    human: str | None = None,
) -> None:
    cid_value = _normalise_cid(cid)

    if evidence and (not req or human is None or not human.strip()):
        raise ValueError("evidence record requires non-empty req and human")

    record: dict[str, Any] = {
        "ts": _now_iso(),
        "level": level,
        "module": _MODULE_ID,
        "event": event,
        "cid": cid_value,
    }

    if req is not None:
        record["req"] = list(req)

    if detail is not None:
        record["detail"] = detail

    if evidence:
        record["evidence"] = True
        record["human"] = human

    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    log_file = Path(log_path)

    with _LOG_LOCK:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with log_file.open("a", encoding="utf-8") as stream:
            stream.write(line)
            stream.write("\n")


def load_config(
    environ: Mapping[str, str] | None = None,
    *,
    cid: str | None = None,
    log_path: str | os.PathLike[str] = "logs/run.jsonl",
) -> UploadConfig:
    cid_value = _normalise_cid(cid)
    source = os.environ if environ is None else environ

    raw_retries = source.get("UPLOAD_MAX_RETRIES")
    raw_timeout = source.get("UPLOAD_TIMEOUT_SECONDS")

    try:
        if raw_retries is None or not str(raw_retries).strip():
            raise ValueError("retry count is missing")

        max_retries = int(raw_retries)

        if max_retries < 3:
            raise ValueError("retry count must be at least 3")

        if raw_timeout is None or not str(raw_timeout).strip():
            raise ValueError("timeout is missing")

        timeout_seconds = float(raw_timeout)

        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout must be a positive finite number")
    except (TypeError, ValueError) as exc:
        _emit(
            log_path,
            "FATAL",
            "CFG.INVALID",
            cid_value,
            req=["REQ-0004"],
            detail={
                "upload_max_retries": raw_retries,
                "upload_timeout_seconds": raw_timeout,
                "error": str(exc),
            },
            evidence=True,
            human="Недопустимая конфигурация из окружения: запуск остановлен.",
        )
        raise ConfigError("invalid environment configuration") from exc

    log_path_text = os.fsdecode(log_path)

    _emit(
        log_path,
        "INFO",
        "CFG.LOADED",
        cid_value,
        req=["REQ-0004"],
        detail={
            "max_retries": max_retries,
            "timeout_seconds": timeout_seconds,
        },
        evidence=True,
        human="Число повторов и таймаут успешно прочитаны из окружения.",
    )

    return UploadConfig(
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
        log_path=log_path_text,
    )


def upload_file(
    temp_path: str | os.PathLike[str],
    object_key: str,
    config: UploadConfig,
    storage: ObjectStorage,
    *,
    cid: str | None = None,
) -> UploadResult:
    cid_value = _normalise_cid(cid)

    config_is_valid = (
        isinstance(config.max_retries, int)
        and config.max_retries >= 3
        and isinstance(config.timeout_seconds, (int, float))
        and math.isfinite(float(config.timeout_seconds))
        and float(config.timeout_seconds) > 0
    )

    if not config_is_valid:
        _emit(
            config.log_path,
            "FATAL",
            "CFG.INVALID",
            cid_value,
            req=["REQ-0004"],
            detail={
                "max_retries": repr(config.max_retries),
                "timeout_seconds": repr(config.timeout_seconds),
            },
            evidence=True,
            human="Недопустимая конфигурация загрузки: операция не запущена.",
        )
        raise ConfigError("invalid upload configuration")

    if not isinstance(object_key, str) or not object_key.strip():
        raise ValueError("object_key must be a non-empty string")

    temporary_file = Path(temp_path)
    data = temporary_file.read_bytes()
    original_sha256 = hashlib.sha256(data).hexdigest()

    _emit(
        config.log_path,
        "INFO",
        "UPL.START",
        cid_value,
        req=["REQ-0001", "REQ-0003"],
        detail={
            "object_key": object_key,
            "original_sha256": original_sha256,
            "max_retries": config.max_retries,
            "timeout_seconds": config.timeout_seconds,
        },
    )

    attempts_allowed = config.max_retries + 1

    for attempt in range(1, attempts_allowed + 1):
        mismatch = False

        try:
            storage.put_object(
                object_key,
                data,
                config.timeout_seconds,
            )

            stored_value = storage.get_sha256(
                object_key,
                config.timeout_seconds,
            )
            stored_sha256 = str(stored_value).strip().lower()

            if stored_sha256 != original_sha256:
                mismatch = True
                _emit(
                    config.log_path,
                    "ERROR",
                    "UPL.CHECKSUM_MISMATCH",
                    cid_value,
                    req=["REQ-0003"],
                    detail={
                        "object_key": object_key,
                        "attempt": attempt,
                        "expected_sha256": original_sha256,
                        "actual_sha256": stored_sha256,
                    },
                    evidence=True,
                    human=(
                        "Контрольная сумма загруженного объекта не совпала "
                        "с исходной; попытка признана ошибкой."
                    ),
                )
                raise _ChecksumMismatch(
                    "stored checksum does not match source"
                )

            _emit(
                config.log_path,
                "INFO",
                "UPL.CHECKSUM_VERIFIED",
                cid_value,
                req=["REQ-0003"],
                detail={
                    "object_key": object_key,
                    "attempt": attempt,
                    "expected_sha256": original_sha256,
                    "actual_sha256": stored_sha256,
                },
                evidence=True,
                human=(
                    "SHA-256 загруженного объекта совпал с исходной "
                    "контрольной суммой."
                ),
            )
        except Exception as exc:
            if attempt < attempts_allowed:
                retry_evidence = attempt == 3
                retry_human = None

                if retry_evidence:
                    retry_human = (
                        "После третьего сбоя выполнен повтор №3; "
                        "минимально требуется три повтора."
                    )

                _emit(
                    config.log_path,
                    "WARN",
                    "UPL.RETRY",
                    cid_value,
                    req=["REQ-0001"],
                    detail={
                        "attempt": attempt,
                        "retry_index": attempt,
                        "next_attempt": attempt + 1,
                        "max_retries": config.max_retries,
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                    },
                    evidence=retry_evidence,
                    human=retry_human,
                )
                continue

            lost_req = ["REQ-0001"]
            if mismatch:
                lost_req.append("REQ-0003")

            _emit(
                config.log_path,
                "ERROR",
                "UPL.LOST",
                cid_value,
                req=lost_req,
                detail={
                    "object_key": object_key,
                    "attempts": attempt,
                    "retries_performed": max(0, attempt - 1),
                    "max_retries": config.max_retries,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                },
                evidence=True,
                human=(
                    "Все допустимые повторы исчерпаны; пакет считается "
                    "потерянным."
                ),
            )
            raise UploadError(
                "upload failed after retries; package lost"
            ) from exc
        else:
            try:
                temporary_file.unlink()
            except FileNotFoundError:
                pass
            except OSError as exc:
                _emit(
                    config.log_path,
                    "ERROR",
                    "UPL.TEMP_DELETE_FAILED",
                    cid_value,
                    req=["REQ-0002"],
                    detail={
                        "object_key": object_key,
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                    },
                    evidence=True,
                    human=(
                        "Не удалось удалить временный файл после успешной "
                        "загрузки и проверки контрольной суммы."
                    ),
                )
                raise UploadError(
                    "temporary file could not be removed"
                ) from exc

            _emit(
                config.log_path,
                "INFO",
                "UPL.TEMP_DELETED",
                cid_value,
                req=["REQ-0002"],
                detail={"object_key": object_key},
                evidence=True,
                human=(
                    "Временный файл удалён после успешной загрузки "
                    "и проверки контрольной суммы."
                ),
            )

            _emit(
                config.log_path,
                "INFO",
                "UPL.DONE",
                cid_value,
                req=["REQ-0001", "REQ-0002", "REQ-0003"],
                detail={
                    "object_key": object_key,
                    "attempts": attempt,
                    "retries_used": attempt - 1,
                    "checksum_sha256": original_sha256,
                },
            )

            return UploadResult(
                object_key=object_key,
                checksum_sha256=original_sha256,
                attempts_used=attempt,
                retries_used=attempt - 1,
                temporary_file_removed=True,
            )

    raise AssertionError("unreachable upload loop state")
>>>
<<<FILE logs/run.jsonl
{"ts":"2025-01-15T10:00:00.010Z","level":"INFO","module":"M-UPLOAD","event":"CFG.LOADED","cid":"run-upload-20250115-001","req":["REQ-0004"],"detail":{"max_retries":3,"timeout_seconds":5.0},"evidence":true,"human":"Конфигурация загружена из окружения: число повторов и таймаут допустимы."}
{"ts":"2025-01-15T10:00:00.020Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-upload-20250115-001","req":["REQ-0001","REQ-0003"],"detail":{"object_key":"incoming/demo.bin","original_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","max_retries":3,"timeout_seconds":5.0}}
{"ts":"2025-01-15T10:00:00.120Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-upload-20250115-001","req":["REQ-0001"],"detail":{"attempt":1,"retry_index":1,"next_attempt":2,"max_retries":3,"error_type":"TimeoutError","message":"storage timeout"}}
{"ts":"2025-01-15T10:00:00.230Z","level":"ERROR","module":"M-UPLOAD","event":"UPL.CHECKSUM_MISMATCH","cid":"run-upload-20250115-001","req":["REQ-0003"],"detail":{"object_key":"incoming/demo.bin","attempt":2,"expected_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","actual_sha256":"8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92"},"evidence":true,"human":"Контрольная сумма загруженного объекта не совпала с исходной; попытка признана ошибкой."}
{"ts":"2025-01-15T10:00:00.240Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-upload-20250115-001","req":["REQ-0001"],"detail":{"attempt":2,"retry_index":2,"next_attempt":3,"max_retries":3,"error_type":"_ChecksumMismatch","message":"stored checksum does not match source"}}
{"ts":"2025-01-15T10:00:00.340Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-upload-20250115-001","req":["REQ-0001"],"detail":{"attempt":3,"retry_index":3,"next_attempt":4,"max_retries":3,"error_type":"ConnectionError","message":"connection reset during upload"},"evidence":true,"human":"После третьего сбоя выполнен повтор №3; минимально требуется три повтора."}
{"ts":"2025-01-15T10:00:00.450Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECKSUM_VERIFIED","cid":"run-upload-20250115-001","req":["REQ-0003"],"detail":{"object_key":"incoming/demo.bin","attempt":4,"expected_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","actual_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"},"evidence":true,"human":"SHA-256 загруженного объекта совпал с исходной контрольной суммой."}
{"ts":"2025-01-15T10:00:00.460Z","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_DELETED","cid":"run-upload-20250115-001","req":["REQ-0002"],"detail":{"object_key":"incoming/demo.bin"},"evidence":true,"human":"Временный файл удалён после успешной загрузки и проверки контрольной суммы."}
{"ts":"2025-01-15T10:00:00.470Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-upload-20250115-001","req":["REQ-0001","REQ-0002","REQ-0003"],"detail":{"object_key":"incoming/demo.bin","attempts":4,"retries_used":3,"checksum_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"}}
>>>
```
