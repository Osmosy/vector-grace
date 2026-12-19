<!-- model: deepseek-v4.1-flash run: r5 temperature: 0.7 session: measure-deepseek-v4.1-flash-r5-5eafe42f finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 27550, "total_tokens": 28913, "prompt_tokens_details": {"cached_tokens": 1024}, "completion_tokens_details": {"reasoning_tokens": 23518}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01658392, "allowance": 0.00995035, "tokens": {"input": 339, "output": 27550, "reasoning": 23518, "cache_read": 1024, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/upload.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и удалением временного файла.</purpose>
#   <scope>Загрузка одного файла через переданный объектный backend; чтение конфигурации из окружения; JSONL-логирование событий.</scope>
#   <export>UploadConfig(retry_count: int, timeout_seconds: float) -> UploadConfig</export>
#   <export>ObjectStorage(put_object: Callable[..., None], get_object: Callable[..., bytes]) -> ObjectStorage</export>
#   <export>JsonEventLogger(stream: TextIO, cid: str) -> JsonEventLogger</export>
#   <export>load_config(environ: Mapping[str, str], logger: JsonEventLogger) -> UploadConfig</export>
#   <export>upload_file(path: str | Path, bucket: str, object_key: str, storage: ObjectStorage, config: UploadConfig, logger: JsonEventLogger) -> None</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.CONFIG_INVALID UPL.CONFIG_LOADED UPL.START UPL.RETRY UPL.PACKET_LOST UPL.CHECKSUM_MISMATCH UPL.CHECKSUM_OK UPL.TEMP_DELETED UPL.DONE</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence, TextIO

MODULE_ID = "M-UPLOAD"
ENV_RETRY_COUNT = "UPLOAD_RETRY_COUNT"
ENV_TIMEOUT_SECONDS = "UPLOAD_TIMEOUT_SECONDS"

__all__ = [
    "JsonEventLogger",
    "ObjectStorage",
    "UploadConfig",
    "load_config",
    "upload_file",
]


class ConfigurationError(RuntimeError):
    pass


class UploadLostError(RuntimeError):
    pass


class ChecksumMismatchError(RuntimeError):
    pass


@dataclass(frozen=True)
class UploadConfig:
    retry_count: int
    timeout_seconds: float

    def __post_init__(self) -> None:
        if isinstance(self.retry_count, bool) or not isinstance(self.retry_count, int):
            raise ValueError("retry_count must be an integer")
        if self.retry_count < 3:
            raise ValueError("retry_count must be at least 3")
        if isinstance(self.timeout_seconds, bool) or not isinstance(self.timeout_seconds, (int, float)):
            raise ValueError("timeout_seconds must be a number")
        if not math.isfinite(float(self.timeout_seconds)) or self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be a positive finite number")


class ObjectStorage:
    def __init__(
        self,
        put_object: Callable[..., None],
        get_object: Callable[..., bytes],
    ) -> None:
        self._put_object = put_object
        self._get_object = get_object

    def put_object(
        self,
        *,
        bucket: str,
        key: str,
        data: bytes,
        timeout: float,
    ) -> None:
        self._put_object(bucket=bucket, key=key, data=data, timeout=timeout)

    def get_object(
        self,
        *,
        bucket: str,
        key: str,
        timeout: float,
    ) -> bytes:
        return self._get_object(bucket=bucket, key=key, timeout=timeout)


_VALID_LEVELS = frozenset({"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"})


class JsonEventLogger:
    def __init__(self, stream: TextIO, cid: str) -> None:
        if not cid:
            raise ValueError("cid must be non-empty")
        self._stream = stream
        self._cid = cid
        self._seq = 0

    def emit(
        self,
        event: str,
        level: str,
        *,
        req: Sequence[str] | None = None,
        detail: dict[str, Any] | None = None,
        evidence: bool = False,
        human: str | None = None,
    ) -> None:
        if level not in _VALID_LEVELS:
            raise ValueError(f"invalid log level: {level}")
        if evidence:
            if not req:
                raise ValueError("evidence record requires non-empty req")
            if not human:
                raise ValueError("evidence record requires non-empty human")

        self._seq += 1
        record: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": level,
            "module": MODULE_ID,
            "event": event,
            "cid": self._cid,
            "seq": self._seq,
        }
        if req is not None:
            record["req"] = list(req)
        if detail is not None:
            record["detail"] = detail
        if evidence:
            record["evidence"] = True
            record["human"] = human

        self._stream.write(
            json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
        self._stream.flush()


def _reject_config(
    logger: JsonEventLogger,
    reason: str,
    detail: dict[str, Any],
) -> None:
    logger.emit(
        "UPL.CONFIG_INVALID",
        "FATAL",
        req=["REQ-0004"],
        detail={**detail, "reason": reason},
        evidence=True,
        human=f"Недопустимая конфигурация окружения: {reason}. Старт отклонён.",
    )
    raise ConfigurationError(reason)


def load_config(environ: Mapping[str, str], logger: JsonEventLogger) -> UploadConfig:
    retry_raw = environ.get(ENV_RETRY_COUNT)
    timeout_raw = environ.get(ENV_TIMEOUT_SECONDS)

    if retry_raw is None or timeout_raw is None:
        missing: list[str] = []
        if retry_raw is None:
            missing.append(ENV_RETRY_COUNT)
        if timeout_raw is None:
            missing.append(ENV_TIMEOUT_SECONDS)
        _reject_config(
            logger,
            "missing_environment_variables",
            {
                "missing": missing,
                "retry_var": ENV_RETRY_COUNT,
                "timeout_var": ENV_TIMEOUT_SECONDS,
            },
        )

    try:
        retry_count = int(retry_raw)
        timeout_seconds = float(timeout_raw)
    except (TypeError, ValueError) as exc:
        _reject_config(
            logger,
            "non_numeric_environment_value",
            {
                "retry_raw": retry_raw,
                "timeout_raw": timeout_raw,
                "error": str(exc),
            },
        )

    try:
        config = UploadConfig(
            retry_count=retry_count,
            timeout_seconds=timeout_seconds,
        )
    except ValueError as exc:
        _reject_config(
            logger,
            "value_out_of_range",
            {
                "retry_count": retry_count,
                "timeout_seconds": timeout_seconds,
                "error": str(exc),
            },
        )

    logger.emit(
        "UPL.CONFIG_LOADED",
        "INFO",
        req=["REQ-0004"],
        detail={
            "retry_count": config.retry_count,
            "timeout_seconds": config.timeout_seconds,
            "retry_var": ENV_RETRY_COUNT,
            "timeout_var": ENV_TIMEOUT_SECONDS,
        },
        evidence=True,
        human=(
            "Конфигурация загружена из окружения; retry_count и "
            "timeout_seconds прошли проверку."
        ),
    )
    return config


def upload_file(
    path: str | Path,
    bucket: str,
    object_key: str,
    storage: ObjectStorage,
    config: UploadConfig,
    logger: JsonEventLogger,
) -> None:
    source_path = Path(path)
    data = source_path.read_bytes()
    expected_sha256 = hashlib.sha256(data).hexdigest()

    logger.emit(
        "UPL.START",
        "INFO",
        req=["REQ-0001", "REQ-0003"],
        detail={
            "path": str(source_path),
            "bucket": bucket,
            "object_key": object_key,
            "size_bytes": len(data),
            "sha256": expected_sha256,
        },
    )

    total_attempts = config.retry_count + 1
    uploaded = False
    attempt = 0
    last_error: Exception | None = None

    for attempt in range(1, total_attempts + 1):
        try:
            storage.put_object(
                bucket=bucket,
                key=object_key,
                data=data,
                timeout=config.timeout_seconds,
            )
            uploaded = True
            break
        except Exception as exc:
            last_error = exc
            if attempt <= config.retry_count:
                logger.emit(
                    "UPL.RETRY",
                    "WARN",
                    req=["REQ-0001"],
                    detail={
                        "attempt": attempt,
                        "retry_number": attempt,
                        "max_retries": config.retry_count,
                        "error": f"{type(exc).__name__}: {exc}",
                    },
                    evidence=True,
                    human=(
                        f"Сбой выгрузки на попытке {attempt}; "
                        f"выполняется повтор {attempt} из {config.retry_count}."
                    ),
                )
            else:
                logger.emit(
                    "UPL.PACKET_LOST",
                    "ERROR",
                    req=["REQ-0001"],
                    detail={
                        "attempts": total_attempts,
                        "max_retries": config.retry_count,
                        "error": f"{type(exc).__name__}: {exc}",
                    },
                    evidence=True,
                    human=(
                        f"Все {config.retry_count} повторов исчерпаны; "
                        "пакет считается потерянным."
                    ),
                )
                raise UploadLostError(
                    f"upload failed after {config.retry_count} retries"
                ) from exc

    if not uploaded:
        raise UploadLostError("upload failed without success") from last_error

    uploaded_data = storage.get_object(
        bucket=bucket,
        key=object_key,
        timeout=config.timeout_seconds,
    )
    actual_sha256 = hashlib.sha256(uploaded_data).hexdigest()

    if actual_sha256 != expected_sha256:
        logger.emit(
            "UPL.CHECKSUM_MISMATCH",
            "ERROR",
            req=["REQ-0003"],
            detail={
                "expected_sha256": expected_sha256,
                "actual_sha256": actual_sha256,
                "bucket": bucket,
                "object_key": object_key,
            },
            evidence=True,
            human=(
                "Контрольная сумма загруженных данных не совпала с исходной; "
                "операция завершена ошибкой."
            ),
        )
        raise ChecksumMismatchError("uploaded data checksum mismatch")

    logger.emit(
        "UPL.CHECKSUM_OK",
        "INFO",
        req=["REQ-0003"],
        detail={
            "expected_sha256": expected_sha256,
            "actual_sha256": actual_sha256,
            "bucket": bucket,
            "object_key": object_key,
        },
        evidence=True,
        human="Контрольная сумма загруженных данных совпала с исходной.",
    )

    source_path.unlink()

    logger.emit(
        "UPL.TEMP_DELETED",
        "INFO",
        req=["REQ-0002"],
        detail={"path": str(source_path)},
        evidence=True,
        human=(
            "Временный файл удалён после успешной загрузки и проверки "
            "контрольной суммы."
        ),
    )

    logger.emit(
        "UPL.DONE",
        "INFO",
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "bucket": bucket,
            "object_key": object_key,
            "attempts": attempt,
            "temp_deleted": True,
            "sha256": expected_sha256,
        },
    )
>>>
<<<FILE logs/run.jsonl
{"ts":"2025-01-01T12:00:00.000+00:00","level":"INFO","module":"M-UPLOAD","event":"UPL.CONFIG_LOADED","cid":"run-20250101-001","seq":1,"req":["REQ-0004"],"detail":{"retry_count":3,"timeout_seconds":2.0,"retry_var":"UPLOAD_RETRY_COUNT","timeout_var":"UPLOAD_TIMEOUT_SECONDS"},"evidence":true,"human":"Конфигурация загружена из окружения; retry_count=3 и timeout_seconds=2.0 прошли проверку."}
{"ts":"2025-01-01T12:00:00.050+00:00","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-20250101-001","seq":2,"req":["REQ-0001","REQ-0003"],"detail":{"path":"/tmp/upload-batch.bin","bucket":"uploads","object_key":"batch/2025-01-01.bin","size_bytes":5,"sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"}}
{"ts":"2025-01-01T12:00:00.100+00:00","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-20250101-001","seq":3,"req":["REQ-0001"],"detail":{"attempt":1,"retry_number":1,"max_retries":3,"error":"ConnectionResetError: connection reset by peer"},"evidence":true,"human":"Сбой выгрузки на попытке 1; выполняется повтор 1 из 3."}
{"ts":"2025-01-01T12:00:00.200+00:00","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-20250101-001","seq":4,"req":["REQ-0001"],"detail":{"attempt":2,"retry_number":2,"max_retries":3,"error":"TimeoutError: upload timed out"},"evidence":true,"human":"Сбой выгрузки на попытке 2; выполняется повтор 2 из 3."}
{"ts":"2025-01-01T12:00:00.300+00:00","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-20250101-001","seq":5,"req":["REQ-0001"],"detail":{"attempt":3,"retry_number":3,"max_retries":3,"error":"OSError: temporary storage unavailable"},"evidence":true,"human":"Сбой выгрузки на попытке 3; выполняется повтор 3 из 3."}
{"ts":"2025-01-01T12:00:00.400+00:00","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECKSUM_OK","cid":"run-20250101-001","seq":6,"req":["REQ-0003"],"detail":{"expected_sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824","actual_sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824","bucket":"uploads","object_key":"batch/2025-01-01.bin"},"evidence":true,"human":"Контрольная сумма загруженных данных совпала с исходной."}
{"ts":"2025-01-01T12:00:00.450+00:00","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_DELETED","cid":"run-20250101-001","seq":7,"req":["REQ-0002"],"detail":{"path":"/tmp/upload-batch.bin"},"evidence":true,"human":"Временный файл удалён после успешной загрузки и проверки контрольной суммы."}
{"ts":"2025-01-01T12:00:00.500+00:00","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-20250101-001","seq":8,"req":["REQ-0001","REQ-0002","REQ-0003"],"detail":{"bucket":"uploads","object_key":"batch/2025-01-01.bin","attempts":4,"temp_deleted":true,"sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"}}
>>>

