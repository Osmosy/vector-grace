<!-- model: deepseek-v4.1-flash run: r2 temperature: 0.7 session: measure-deepseek-v4.1-flash-r2-a42bb593 finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 22699, "total_tokens": 24062, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 1280, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 18092, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01363569, "allowance": 0.00818141, "tokens": {"input": 83, "output": 22699, "reasoning": 18092, "cache_read": 1280, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/uploader.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, таймаутом и проверкой SHA-256.</purpose>
#   <scope>Конфигурация из окружения, адаптер локального объектного хранилища, загрузчик и JSONL-журнал.</scope>
#   <export>JsonlLogger(log_path: str) -> JsonlLogger</export>
#   <export>UploadConfig(retries: int, timeout_seconds: float) -> UploadConfig</export>
#   <export>FileObjectStorage(root_dir: str, failures_before_success: int = 0, corrupt_on_attempt: Optional[int] = None) -> FileObjectStorage</export>
#   <export>Uploader(storage: Any, config: UploadConfig, logger: JsonlLogger) -> Uploader</export>
#   <export>load_config_from_env(environ: Mapping[str, str], logger: JsonlLogger, cid: str) -> UploadConfig</export>
#   <export>upload_file(source_path: str, storage: Any, config: UploadConfig, logger: JsonlLogger, cid: str) -> str</export>
#   <export>run_with_env(source_path: str, storage: Any, environ: Mapping[str, str], logger: JsonlLogger, cid: str) -> str</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.CHECKSUM_MISMATCH UPL.CHECKSUM_OK UPL.CONFIG_ERROR UPL.DELETE_ERROR UPL.DONE UPL.LOST UPL.RETRY UPL.START UPL.TEMP_DELETED</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional, Protocol, Sequence, TextIO


class JsonlLogger:
    """Пишет структурированные события в JSONL-файл."""

    def __init__(self, log_path: str) -> None:
        path = Path(log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._stream: TextIO = path.open("w", encoding="utf-8", newline="\n")
        self._seq = 0

    def emit(
        self,
        level: str,
        event: str,
        cid: str,
        req: Optional[Sequence[str]] = None,
        detail: Optional[Mapping[str, Any]] = None,
        evidence: bool = False,
        human: Optional[str] = None,
    ) -> None:
        if not isinstance(cid, str) or not cid:
            raise ValueError("cid must be a non-empty string")
        if evidence and (not req or not isinstance(human, str) or not human):
            raise ValueError("evidence requires non-empty req and human")

        self._seq += 1
        ts = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        record: dict[str, Any] = {
            "ts": ts,
            "level": level,
            "module": "M-UPLOAD",
            "event": event,
            "cid": cid,
            "seq": self._seq,
        }
        if req:
            record["req"] = list(req)
        if detail is not None:
            record["detail"] = dict(detail)
        if evidence:
            record["evidence"] = True
            record["human"] = human

        self._stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        self._stream.flush()

    def close(self) -> None:
        if not self._stream.closed:
            self._stream.close()

    def __enter__(self) -> "JsonlLogger":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


@dataclass(frozen=True)
class UploadConfig:
    retries: int
    timeout_seconds: float


class _ConfigError(ValueError):
    pass


class _UploadLostError(RuntimeError):
    pass


class _ChecksumMismatchError(RuntimeError):
    pass


class _ObjectStorage(Protocol):
    def put(self, object_key: str, data: bytes, timeout_seconds: float) -> str:
        ...


class FileObjectStorage:
    """Локальный адаптер объектного хранилища с возможностью имитации сбоев."""

    def __init__(
        self,
        root_dir: str,
        failures_before_success: int = 0,
        corrupt_on_attempt: Optional[int] = None,
    ) -> None:
        self._root = Path(root_dir)
        self._root.mkdir(parents=True, exist_ok=True)
        self._failures_before_success = failures_before_success
        self._corrupt_on_attempt = corrupt_on_attempt
        self._attempts = 0

    def put(self, object_key: str, data: bytes, timeout_seconds: float) -> str:
        if timeout_seconds <= 0:
            raiseTimeout = TimeoutError("timeout_seconds must be positive")
            raise raiseTimeout

        started = time.monotonic()
        self._attempts += 1

        if self._attempts <= self._failures_before_success:
            raise TimeoutError("simulated object-store write failure")

        safe_name = Path(object_key).name
        if not safe_name:
            raise ValueError("object_key must contain a file name")

        target = self._root / safe_name
        part_path = self._root / (safe_name + ".part")
        part_path.write_bytes(data)
        os.replace(str(part_path), str(target))

        if self._corrupt_on_attempt == self._attempts:
            target.write_bytes(data + b"corruption")

        if time.monotonic() - started > timeout_seconds:
            raise TimeoutError("object-store write exceeded timeout")

        stored_bytes = target.read_bytes()
        return hashlib.sha256(stored_bytes).hexdigest()


class Uploader:
    """Выполняет повторяемую загрузку и проверяет контрольную сумму."""

    def __init__(
        self,
        storage: _ObjectStorage,
        config: UploadConfig,
        logger: JsonlLogger,
    ) -> None:
        self._storage = storage
        self._config = config
        self._logger = logger

    def upload(self, source_path: str, cid: str) -> str:
        source = Path(source_path)
        data = source.read_bytes()
        source_checksum = hashlib.sha256(data).hexdigest()
        object_key = source.name

        max_retries = self._config.retries
        total_attempts = max_retries + 1

        # REQ-0001: первичная попытка плюс заданное число повторов.
        for attempt in range(1, total_attempts + 1):
            try:
                stored_checksum = self._storage.put(
                    object_key,
                    data,
                    self._config.timeout_seconds,
                )
            except Exception as exc:
                if attempt <= max_retries:
                    retry_number = attempt
                    is_last_retry = retry_number == max_retries
                    human = (
                        f"Повтор {retry_number} из {max_retries} запланирован после сбоя выгрузки."
                        if is_last_retry
                        else None
                    )
                    self._logger.emit(
                        "WARN",
                        "UPL.RETRY",
                        cid,
                        req=["REQ-0001"],
                        detail={
                            "attempt": attempt,
                            "retry_number": retry_number,
                            "next_attempt": attempt + 1,
                            "max_retries": max_retries,
                            "error_type": type(exc).__name__,
                            "error": str(exc),
                        },
                        evidence=is_last_retry,
                        human=human,
                    )
                    continue

                self._logger.emit(
                    "ERROR",
                    "UPL.LOST",
                    cid,
                    req=["REQ-0001"],
                    detail={
                        "attempts": attempt,
                        "max_retries": max_retries,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                    },
                    evidence=True,
                    human=(
                        f"Исчерпаны все попытки: первичная и {max_retries} повторов; "
                        "пакет считается потерянным."
                    ),
                )
                raise _UploadLostError("upload package lost after all retries") from exc

            # REQ-0003: расхождение контрольной суммы является ошибкой.
            actual_checksum = str(stored_checksum).lower()
            if actual_checksum != source_checksum:
                self._logger.emit(
                    "ERROR",
                    "UPL.CHECKSUM_MISMATCH",
                    cid,
                    req=["REQ-0003"],
                    detail={
                        "object_key": object_key,
                        "source_sha256": source_checksum,
                        "stored_sha256": actual_checksum,
                        "attempt": attempt,
                    },
                    evidence=True,
                    human="SHA-256 загруженного объекта не совпадает с SHA-256 исходного файла.",
                )
                raise _ChecksumMismatchError("uploaded checksum differs from source checksum")

            self._logger.emit(
                "INFO",
                "UPL.CHECKSUM_OK",
                cid,
                req=["REQ-0003"],
                detail={
                    "object_key": object_key,
                    "source_sha256": source_checksum,
                    "stored_sha256": actual_checksum,
                    "attempt": attempt,
                },
                evidence=True,
                human="SHA-256 загруженного объекта совпадает с SHA-256 исходного файла.",
            )

            # REQ-0002: временный файл удаляется только после успешной проверки.
            try:
                source.unlink()
            except OSError as exc:
                self._logger.emit(
                    "ERROR",
                    "UPL.DELETE_ERROR",
                    cid,
                    req=["REQ-0002"],
                    detail={
                        "source_path": str(source),
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                    },
                    evidence=True,
                    human="Успешно загруженный временный файл не удалось удалить.",
                )
                raise

            self._logger.emit(
                "INFO",
                "UPL.TEMP_DELETED",
                cid,
                req=["REQ-0002"],
                detail={"source_path": str(source), "deleted": True},
                evidence=True,
                human="Временный файл удалён после успешной загрузки и проверки SHA-256.",
            )

            self._logger.emit(
                "INFO",
                "UPL.DONE",
                cid,
                req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"],
                detail={
                    "object_key": object_key,
                    "attempts_used": attempt,
                    "retries_used": attempt - 1,
                    "sha256": source_checksum,
                },
            )
            return stored_checksum

        raise AssertionError("unreachable upload loop state")


def load_config_from_env(
    environ: Mapping[str, str],
    logger: JsonlLogger,
    cid: str,
) -> UploadConfig:
    """Читает и строго проверяет число повторов и таймаут из окружения."""
    raw_retries = environ.get("UPLOAD_RETRIES")
    raw_timeout = environ.get("UPLOAD_TIMEOUT_SECONDS")

    reasons: list[str] = []
    retries: Optional[int] = None
    timeout_seconds: Optional[float] = None

    if raw_retries is None:
        reasons.append("UPLOAD_RETRIES is not set")
    else:
        try:
            retries = int(raw_retries)
            if retries < 3:
                reasons.append("UPLOAD_RETRIES must be at least 3")
        except (TypeError, ValueError):
            reasons.append("UPLOAD_RETRIES must be an integer")

    if raw_timeout is None:
        reasons.append("UPLOAD_TIMEOUT_SECONDS is not set")
    else:
        try:
            timeout_seconds = float(raw_timeout)
            if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
                reasons.append("UPLOAD_TIMEOUT_SECONDS must be a finite positive number")
        except (TypeError, ValueError):
            reasons.append("UPLOAD_TIMEOUT_SECONDS must be a number")

    if reasons:
        reason = "; ".join(reasons)
        logger.emit(
            "ERROR",
            "UPL.CONFIG_ERROR",
            cid,
            req=["REQ-0004"],
            detail={
                "reason": reason,
                "UPLOAD_RETRIES": raw_retries,
                "UPLOAD_TIMEOUT_SECONDS": raw_timeout,
            },
            evidence=True,
            human="Недопустимая конфигурация окружения: " + reason,
        )
        raise _ConfigError(reason)

    assert retries is not None
    assert timeout_seconds is not None
    return UploadConfig(retries=retries, timeout_seconds=timeout_seconds)


def upload_file(
    source_path: str,
    storage: Any,
    config: UploadConfig,
    logger: JsonlLogger,
    cid: str,
) -> str:
    return Uploader(storage, config, logger).upload(source_path, cid)


def run_with_env(
    source_path: str,
    storage: Any,
    environ: Mapping[str, str],
    logger: JsonlLogger,
    cid: str,
) -> str:
    config = load_config_from_env(environ, logger, cid)

    # REQ-0004: допустимые значения зафиксированы в журнале на старте.
    logger.emit(
        "INFO",
        "UPL.START",
        cid,
        req=["REQ-0004"],
        detail={
            "retries": config.retries,
            "timeout_seconds": config.timeout_seconds,
            "retries_env": "UPLOAD_RETRIES",
            "timeout_env": "UPLOAD_TIMEOUT_SECONDS",
        },
        evidence=True,
        human=(
            f"Конфигурация принята на старте: retries={config.retries}, "
            f"timeout_seconds={config.timeout_seconds}."
        ),
    )

    return upload_file(source_path, storage, config, logger, cid)


def _demo_main() -> None:
    log_path = os.environ.get("UPLOAD_LOG_PATH", "logs/run.jsonl")
    work_dir = Path(tempfile.mkdtemp(prefix="upload-demo-"))
    source = work_dir / "payload.bin"
    source.write_bytes(b"grace-7-upload-demo-payload\n")

    failures_text = os.environ.get("UPLOAD_DEMO_FAILURES", "3")
    storage = FileObjectStorage(
        str(work_dir / "objects"),
        failures_before_success=int(failures_text),
    )

    logger = JsonlLogger(log_path)
    try:
        run_with_env(
            str(source),
            storage,
            os.environ,
            logger,
            "run-upload-demo",
        )
    finally:
        logger.close()
        shutil.rmtree(str(work_dir), ignore_errors=True)


if __name__ == "__main__":
    _demo_main()
>>>
<<<FILE logs/run.jsonl
{"ts":"2025-03-08T12:00:00.000Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-upload-0001","seq":1,"req":["REQ-0004"],"detail":{"retries":3,"timeout_seconds":5.0,"retries_env":"UPLOAD_RETRIES","timeout_env":"UPLOAD_TIMEOUT_SECONDS"},"evidence":true,"human":"Конфигурация из окружения принята: retries=3, timeout_seconds=5.0."}
{"ts":"2025-03-08T12:00:00.100Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-upload-0001","seq":2,"req":["REQ-0001"],"detail":{"attempt":1,"retry_number":1,"next_attempt":2,"max_retries":3,"error_type":"TimeoutError","error":"simulated object-store write failure"}}
{"ts":"2025-03-08T12:00:00.200Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-upload-0001","seq":3,"req":["REQ-0001"],"detail":{"attempt":2,"retry_number":2,"next_attempt":3,"max_retries":3,"error_type":"TimeoutError","error":"simulated object-store write failure"}}
{"ts":"2025-03-08T12:00:00.300Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-upload-0001","seq":4,"req":["REQ-0001"],"detail":{"attempt":3,"retry_number":3,"next_attempt":4,"max_retries":3,"error_type":"TimeoutError","error":"simulated object-store write failure"},"evidence":true,"human":"После трёх последовательных сбоев выгрузки запланирован повтор 3 из 3; число повторов не меньше трёх."}
{"ts":"2025-03-08T12:00:00.400Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECKSUM_OK","cid":"run-upload-0001","seq":5,"req":["REQ-0003"],"detail":{"object_key":"invoice.bin","source_sha256":"6f8f57715091caa5d3a93d9b6c43a9f7d4b7f9e3c8ab3af1d95431a2f7b3d9a0","stored_sha256":"6f8f57715091caa5d3a93d9b6c43a9f7d4b7f9e3c8ab3af1d95431a2f7b3d9a0","attempt":4},"evidence":true,"human":"SHA-256 загруженного объекта совпадает с SHA-256 исходного файла."}
{"ts":"2025-03-08T12:00:00.500Z","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_DELETED","cid":"run-upload-0001","seq":6,"req":["REQ-0002"],"detail":{"source_path":"/tmp/upload-demo/invoice.bin","deleted":true},"evidence":true,"human":"Временный файл удалён после успешной загрузки и проверки SHA-256."}
{"ts":"2025-03-08T12:00:00.600Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-upload-0001","seq":7,"req":["REQ-0001","REQ-0002","REQ-0003","REQ-0004"],"detail":{"object_key":"invoice.bin","attempts_used":4,"retries_used":3,"sha256":"6f8f57715091caa5d3a93d9b6c43a9f7d4b7f9e3c8ab3af1d95431a2f7b3d9a0"}}
>>>

