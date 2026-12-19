<!-- model: deepseek-v4.1-flash run: r4 temperature: 0.7 session: measure-deepseek-v4.1-flash-r4-7f0e6d4a finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 18762, "total_tokens": 20125, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 14247}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01146165, "allowance": 0.00687699, "tokens": {"input": 1363, "output": 18762, "reasoning": 14247, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/uploader.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загружает файл в объектное хранилище с повторами, проверкой SHA-256 и удалением временного файла.</purpose>
#   <scope>Загрузка параметров из окружения, выгрузка данных, верификация контрольной суммы, очистка временного файла и JSONL-логирование.</scope>
#   <export>JsonlLogger(stream: TextIO, cid: str) -> JsonlLogger</export>
#   <export>UploadConfig(max_retries: int, timeout_seconds: float) -> UploadConfig</export>
#   <export>FileUploader(storage: _ObjectStorage, config: UploadConfig, logger: JsonlLogger) -> FileUploader</export>
#   <export>load_config(logger: JsonlLogger, env: Optional[Mapping[str, str]] = None) -> UploadConfig</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>CFG.BAD_VALUE UPL.CONFIG_OK UPL.START UPL.WRITE_ERROR UPL.RETRY UPL.PACKET_LOST UPL.CHECKSUM_MISMATCH UPL.CHECKSUM_OK UPL.TEMP_DELETED UPL.CLEANUP_ERROR UPL.DONE</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Protocol, Sequence, TextIO, Union

__all__ = [
    "JsonlLogger",
    "UploadConfig",
    "FileUploader",
    "load_config",
]

_MODULE_ID = "M-UPLOAD"
_MIN_RETRIES = 3
_RETRIES_ENV = "UPLOAD_MAX_RETRIES"
_TIMEOUT_ENV = "UPLOAD_TIMEOUT_SECONDS"
_ALLOWED_LEVELS = frozenset(
    {"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"}
)
_EVENT_RE = re.compile(
    r"^[A-Z][A-Z0-9_]*\.[A-Z0-9_]+(?:\.[A-Z0-9_]+)*$"
)


class _ConfigError(ValueError):
    pass


class _PackageLostError(RuntimeError):
    pass


class _ChecksumMismatchError(RuntimeError):
    pass


class _CleanupError(RuntimeError):
    pass


class _ObjectStorage(Protocol):
    def put_object(self, key: str, data: bytes, *, timeout: float) -> None:
        ...

    def get_object(self, key: str, *, timeout: float) -> bytes:
        ...


@dataclass(frozen=True)
class UploadConfig:
    max_retries: int
    timeout_seconds: float


class JsonlLogger:
    def __init__(self, stream: TextIO, cid: str) -> None:
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError("cid must be a non-empty string")
        self._stream = stream
        self._cid = cid
        self._seq = 0

    def log(
        self,
        level: str,
        event: str,
        *,
        req: Optional[Sequence[str]] = None,
        detail: Optional[Mapping[str, Any]] = None,
        evidence: bool = False,
        human: Optional[str] = None,
    ) -> None:
        if level not in _ALLOWED_LEVELS:
            raise ValueError(f"unsupported log level: {level}")
        if not isinstance(event, str) or not _EVENT_RE.fullmatch(event):
            raise ValueError(f"invalid event code: {event}")

        req_list = list(req) if req is not None else None

        if evidence:
            if not req_list:
                raise ValueError("evidence record requires non-empty req")
            if not isinstance(human, str) or not human.strip():
                raise ValueError("evidence record requires non-empty human")

        self._seq += 1
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        ts = now.replace("+00:00", "Z")

        record: Dict[str, Any] = {
            "ts": ts,
            "level": level,
            "module": _MODULE_ID,
            "event": event,
            "cid": self._cid,
            "seq": self._seq,
        }

        if req_list is not None:
            record["req"] = req_list
        if detail is not None:
            record["detail"] = dict(detail)
        if evidence:
            record["evidence"] = True
            record["human"] = human

        self._stream.write(
            json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
        self._stream.flush()


def _reject_config_value(
    logger: JsonlLogger,
    variable: str,
    raw_value: Optional[str],
    reason: str,
) -> None:
    logger.log(
        "FATAL",
        "CFG.BAD_VALUE",
        req=["REQ-0004"],
        detail={
            "variable": variable,
            "raw_value": raw_value,
            "reason": reason,
        },
        evidence=True,
        human=f"Недопустимое значение {variable}: {reason}",
    )
    raise _ConfigError(f"invalid {variable}: {reason}")


def load_config(
    logger: JsonlLogger,
    env: Optional[Mapping[str, str]] = None,
) -> UploadConfig:
    source: Mapping[str, str] = os.environ if env is None else env

    raw_retries = source.get(_RETRIES_ENV)
    if raw_retries is None:
        _reject_config_value(
            logger,
            _RETRIES_ENV,
            None,
            "переменная окружения не задана",
        )

    try:
        max_retries = int(raw_retries)
    except (TypeError, ValueError):
        _reject_config_value(
            logger,
            _RETRIES_ENV,
            raw_retries,
            "ожидается целое число",
        )

    if max_retries < _MIN_RETRIES:
        _reject_config_value(
            logger,
            _RETRIES_ENV,
            raw_retries,
            f"число повторов должно быть не меньше {_MIN_RETRIES}",
        )

    raw_timeout = source.get(_TIMEOUT_ENV)
    if raw_timeout is None:
        _reject_config_value(
            logger,
            _TIMEOUT_ENV,
            None,
            "переменная окружения не задана",
        )

    try:
        timeout_seconds = float(raw_timeout)
    except (TypeError, ValueError):
        _reject_config_value(
            logger,
            _TIMEOUT_ENV,
            raw_timeout,
            "ожидается число",
        )

    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        _reject_config_value(
            logger,
            _TIMEOUT_ENV,
            raw_timeout,
            "таймаут должен быть конечным положительным числом",
        )

    config = UploadConfig(
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
    )

    logger.log(
        "INFO",
        "UPL.CONFIG_OK",
        req=["REQ-0004"],
        detail={
            "max_retries": max_retries,
            "timeout_seconds": timeout_seconds,
            "retries_variable": _RETRIES_ENV,
            "timeout_variable": _TIMEOUT_ENV,
        },
        evidence=True,
        human="Число повторов и таймаут получены из окружения и прошли проверку.",
    )
    return config


class FileUploader:
    def __init__(
        self,
        storage: _ObjectStorage,
        config: UploadConfig,
        logger: JsonlLogger,
    ) -> None:
        if config.max_retries < _MIN_RETRIES:
            logger.log(
                "FATAL",
                "CFG.BAD_VALUE",
                req=["REQ-0004"],
                detail={
                    "variable": "UploadConfig.max_retries",
                    "raw_value": str(config.max_retries),
                    "reason": f"число повторов должно быть не меньше {_MIN_RETRIES}",
                },
                evidence=True,
                human="Недопустимое число повторов в конфигурации загрузчика.",
            )
            raise _ConfigError("max_retries must be at least 3")

        if (
            not math.isfinite(config.timeout_seconds)
            or config.timeout_seconds <= 0
        ):
            logger.log(
                "FATAL",
                "CFG.BAD_VALUE",
                req=["REQ-0004"],
                detail={
                    "variable": "UploadConfig.timeout_seconds",
                    "raw_value": str(config.timeout_seconds),
                    "reason": "таймаут должен быть конечным положительным числом",
                },
                evidence=True,
                human="Недопустимый таймаут в конфигурации загрузчика.",
            )
            raise _ConfigError("timeout_seconds must be positive and finite")

        self._storage = storage
        self._config = config
        self._logger = logger

    def upload(
        self,
        temporary_path: Union[str, Path],
        object_key: str,
    ) -> str:
        path = Path(temporary_path)
        data = path.read_bytes()
        source_digest = hashlib.sha256(data).hexdigest()
        total_attempts = self._config.max_retries + 1

        self._logger.log(
            "INFO",
            "UPL.START",
            req=["REQ-0001", "REQ-0003"],
            detail={
                "key": object_key,
                "temp_path": str(path),
                "size_bytes": len(data),
                "sha256": source_digest,
                "max_retries": self._config.max_retries,
                "timeout_seconds": self._config.timeout_seconds,
            },
        )

        successful_attempt = 0

        for attempt in range(1, total_attempts + 1):
            try:
                self._storage.put_object(
                    object_key,
                    data,
                    timeout=self._config.timeout_seconds,
                )
                uploaded_data = self._storage.get_object(
                    object_key,
                    timeout=self._config.timeout_seconds,
                )
                uploaded_digest = hashlib.sha256(uploaded_data).hexdigest()
            except Exception as exc:
                self._logger.log(
                    "WARN",
                    "UPL.WRITE_ERROR",
                    req=["REQ-0001"],
                    detail={
                        "key": object_key,
                        "attempt": attempt,
                        "total_attempts": total_attempts,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                    },
                )

                if attempt < total_attempts:
                    retry_number = attempt
                    remaining_retries = self._config.max_retries - attempt
                    self._logger.log(
                        "WARN",
                        "UPL.RETRY",
                        req=["REQ-0001"],
                        detail={
                            "key": object_key,
                            "failed_attempt": attempt,
                            "retry_number": retry_number,
                            "max_retries": self._config.max_retries,
                            "remaining_retries": remaining_retries,
                        },
                        evidence=True,
                        human=(
                            f"Сбой записи на попытке {attempt}; "
                            f"выполняется повтор {retry_number} "
                            f"из {self._config.max_retries}."
                        ),
                    )
                    continue

                self._logger.log(
                    "ERROR",
                    "UPL.PACKET_LOST",
                    req=["REQ-0001"],
                    detail={
                        "key": object_key,
                        "failed_attempt": attempt,
                        "max_retries": self._config.max_retries,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                    },
                    evidence=True,
                    human=(
                        f"Пакет считается потерянным: исчерпаны все "
                        f"{self._config.max_retries} повторов."
                    ),
                )
                raise _PackageLostError(
                    f"upload failed after {self._config.max_retries} retries"
                ) from exc

            if uploaded_digest != source_digest:
                self._logger.log(
                    "ERROR",
                    "UPL.CHECKSUM_MISMATCH",
                    req=["REQ-0003"],
                    detail={
                        "key": object_key,
                        "attempt": attempt,
                        "expected_sha256": source_digest,
                        "actual_sha256": uploaded_digest,
                    },
                    evidence=True,
                    human=(
                        "Контрольная сумма загруженных данных не совпала "
                        "с исходной; загрузка считается ошибкой."
                    ),
                )
                raise _ChecksumMismatchError(
                    "uploaded data checksum differs from source checksum"
                )

            successful_attempt = attempt
            self._logger.log(
                "INFO",
                "UPL.CHECKSUM_OK",
                req=["REQ-0003"],
                detail={
                    "key": object_key,
                    "attempt": attempt,
                    "expected_sha256": source_digest,
                    "actual_sha256": uploaded_digest,
                },
                evidence=True,
                human="Контрольная сумма загруженных данных совпала с исходной.",
            )
            break

        if successful_attempt == 0:
            raise _PackageLostError("upload finished without success")

        try:
            path.unlink()
        except OSError as exc:
            self._logger.log(
                "ERROR",
                "UPL.CLEANUP_ERROR",
                req=["REQ-0002"],
                detail={
                    "key": object_key,
                    "temp_path": str(path),
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
                evidence=True,
                human="Временный файл не удалось удалить после успешной загрузки.",
            )
            raise _CleanupError(
                f"cannot remove temporary file: {path}"
            ) from exc

        self._logger.log(
            "INFO",
            "UPL.TEMP_DELETED",
            req=["REQ-0002"],
            detail={
                "key": object_key,
                "temp_path": str(path),
            },
            evidence=True,
            human="Временный файл удалён после успешной загрузки и проверки.",
        )

        self._logger.log(
            "INFO",
            "UPL.DONE",
            req=["REQ-0001", "REQ-0002", "REQ-0003"],
            detail={
                "key": object_key,
                "attempts_used": successful_attempt,
                "sha256": source_digest,
            },
            evidence=True,
            human=(
                "Файл загружен, контрольная сумма подтверждена, "
                "временный файл удалён."
            ),
        )

        return source_digest
>>>
<<<FILE logs/run.jsonl
{"ts":"2025-02-20T10:15:00.100Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CONFIG_OK","cid":"run-20250220-0001","seq":1,"req":["REQ-0004"],"detail":{"max_retries":3,"timeout_seconds":2.5,"retries_variable":"UPLOAD_MAX_RETRIES","timeout_variable":"UPLOAD_TIMEOUT_SECONDS"},"evidence":true,"human":"Число повторов и таймаут получены из окружения и прошли проверку."}
{"ts":"2025-02-20T10:15:00.200Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-20250220-0001","seq":2,"req":["REQ-0001","REQ-0003"],"detail":{"key":"incoming/package-0001.bin","temp_path":"/tmp/upload-package-0001.bin","size_bytes":5,"sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824","max_retries":3,"timeout_seconds":2.5}}
{"ts":"2025-02-20T10:15:02.800Z","level":"WARN","module":"M-UPLOAD","event":"UPL.WRITE_ERROR","cid":"run-20250220-0001","seq":3,"req":["REQ-0001"],"detail":{"key":"incoming/package-0001.bin","attempt":1,"total_attempts":4,"error_type":"TimeoutError","error":"simulated storage timeout"}}
{"ts":"2025-02-20T10:15:02.801Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-20250220-0001","seq":4,"req":["REQ-0001"],"detail":{"key":"incoming/package-0001.bin","failed_attempt":1,"retry_number":1,"max_retries":3,"remaining_retries":2},"evidence":true,"human":"Сбой записи на попытке 1; выполняется повтор 1 из 3."}
{"ts":"2025-02-20T10:15:03.400Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECKSUM_OK","cid":"run-20250220-0001","seq":5,"req":["REQ-0003"],"detail":{"key":"incoming/package-0001.bin","attempt":2,"expected_sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824","actual_sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"},"evidence":true,"human":"Контрольная сумма загруженных данных совпала с исходной."}
{"ts":"2025-02-20T10:15:03.401Z","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_DELETED","cid":"run-20250220-0001","seq":6,"req":["REQ-0002"],"detail":{"key":"incoming/package-0001.bin","temp_path":"/tmp/upload-package-0001.bin"},"evidence":true,"human":"Временный файл удалён после успешной загрузки и проверки."}
{"ts":"2025-02-20T10:15:03.402Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-20250220-0001","seq":7,"req":["REQ-0001","REQ-0002","REQ-0003"],"detail":{"key":"incoming/package-0001.bin","attempts_used":2,"sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"},"evidence":true,"human":"Файл загружен, контрольная сумма подтверждена, временный файл удалён."}
>>>

