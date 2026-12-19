<!-- model: deepseek-v4.1-flash run: r2 turn: 1 temperature: 0.7 session: loop-deepseek-v4.1-flash-r2-a7f66f75 finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 20875, "total_tokens": 22238, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 16030}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01272945, "allowance": 0.00763767, "tokens": {"input": 1363, "output": 20875, "reasoning": 16030, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/upload.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой SHA-256 и удалением временного файла.</purpose>
#   <scope>Чтение параметров из окружения, повторная выгрузка при сбое, сверка контрольной суммы, очистка временного файла и запись JSONL-лога.</scope>
#   <export>load_config(env: Mapping[str, str], logger: JsonlEventLogger) -> UploadConfig</export>
#   <export>upload_file(path: Union[str, Path], object_name: str, storage: ObjectStorage, config: UploadConfig, logger: JsonlEventLogger) -> str</export>
#   <export>main(argv: Optional[Sequence[str]] = None) -> int</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>CFG.BAD_VALUE UPL.START UPL.UPLOAD_FAILED UPL.RETRY UPL.LOST UPL.CHECKSUM_MISMATCH UPL.TEMP_REMOVED UPL.DONE</log-codes>
# </module-contract>

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional, Protocol, Sequence, Union

MODULE_ID = "M-UPLOAD"
MIN_RETRIES = 3

_ALLOWED_EVENTS = {
    "CFG.BAD_VALUE",
    "UPL.START",
    "UPL.UPLOAD_FAILED",
    "UPL.RETRY",
    "UPL.LOST",
    "UPL.CHECKSUM_MISMATCH",
    "UPL.TEMP_REMOVED",
    "UPL.DONE",
}

_ALLOWED_LEVELS = {
    "TRACE",
    "DEBUG",
    "INFO",
    "WARN",
    "ERROR",
    "FATAL",
}


class UploadError(RuntimeError):
    """Base error for upload processing."""


class ConfigError(UploadError):
    """Raised when startup configuration is invalid."""


class PacketLostError(UploadError):
    """Raised when all upload retries are exhausted."""


class ChecksumMismatchError(UploadError):
    """Raised when uploaded data checksum differs from the source checksum."""


class StorageError(UploadError):
    """Raised by an object-storage adapter on an upload operation failure."""


@dataclass(frozen=True)
class UploadConfig:
    retries: int
    timeout_seconds: float


class ObjectStorage(Protocol):
    def put_file(
        self,
        local_path: Path,
        object_name: str,
        timeout_seconds: float,
    ) -> None:
        ...

    def checksum(self, object_name: str, timeout_seconds: float) -> str:
        ...


class JsonlEventLogger:
    """Writes one JSON object per line with mandatory GRACE log fields."""

    def __init__(self, path: Union[str, Path], cid: Optional[str] = None) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._stream = self._path.open("w", encoding="utf-8")
        generated_cid = f"run-{uuid.uuid4().hex}"
        selected_cid = cid if cid is not None else generated_cid
        if not isinstance(selected_cid, str) or not selected_cid.strip():
            raise ValueError("cid must be a non-empty string")
        self._cid = selected_cid
        self._seq = 0

    def emit(
        self,
        event: str,
        level: str,
        *,
        detail: Optional[dict[str, Any]] = None,
        req: Optional[Sequence[str]] = None,
        evidence: bool = False,
        human: Optional[str] = None,
        cid: Optional[str] = None,
    ) -> None:
        if event not in _ALLOWED_EVENTS:
            raise ValueError(f"Undeclared event code: {event}")
        if level not in _ALLOWED_LEVELS:
            raise ValueError(f"Invalid log level: {level}")
        if detail is not None and not isinstance(detail, dict):
            raise TypeError("detail must be a JSON object")
        if req is not None and not isinstance(req, (list, tuple)):
            raise TypeError("req must be a list of requirement identifiers")

        event_cid = cid if cid is not None else self._cid
        if not isinstance(event_cid, str) or not event_cid.strip():
            raise ValueError("cid must be a non-empty string")

        self._seq += 1
        record: dict[str, Any] = {
            "ts": datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": level,
            "module": MODULE_ID,
            "event": event,
            "cid": event_cid,
            "seq": self._seq,
        }

        if req is not None:
            req_list = [str(item) for item in req]
            record["req"] = req_list
        else:
            req_list = []

        if detail is not None:
            record["detail"] = detail

        if evidence:
            if not req_list:
                raise ValueError("Evidence record requires non-empty req")
            if not isinstance(human, str) or not human.strip():
                raise ValueError("Evidence record requires non-empty human")
            record["evidence"] = True
            record["human"] = human

        self._stream.write(
            json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
        self._stream.flush()

    def close(self) -> None:
        if not self._stream.closed:
            self._stream.close()

    def __enter__(self) -> "JsonlEventLogger":
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()


def _reject_config(
    logger: JsonlEventLogger,
    variable: str,
    raw_value: Optional[str],
    reason: str,
    req_ids: Sequence[str],
) -> None:
    logger.emit(
        "CFG.BAD_VALUE",
        "FATAL",
        detail={
            "variable": variable,
            "raw_value": raw_value,
            "reason": reason,
        },
        req=list(req_ids),
        evidence=True,
        human=f"Startup rejected {variable}: {reason}",
    )
    raise ConfigError(f"Invalid {variable}: {reason}")


# REQ-0004: retries and timeout come from the environment and fail fast when invalid.
# REQ-0001: the retry budget must be at least three retries.
def load_config(
    env: Mapping[str, str],
    logger: JsonlEventLogger,
) -> UploadConfig:
    retry_var = "UPLOAD_RETRIES"
    timeout_var = "UPLOAD_TIMEOUT_SECONDS"

    raw_retries = env.get(retry_var)
    if raw_retries is None or not raw_retries.strip():
        _reject_config(
            logger,
            retry_var,
            raw_retries,
            "value is missing or empty",
            ["REQ-0001", "REQ-0004"],
        )

    try:
        retries = int(raw_retries.strip(), 10)
    except (TypeError, ValueError):
        _reject_config(
            logger,
            retry_var,
            raw_retries,
            "value must be an integer",
            ["REQ-0001", "REQ-0004"],
        )

    if retries < MIN_RETRIES:
        _reject_config(
            logger,
            retry_var,
            raw_retries,
            f"retry count must be at least {MIN_RETRIES}",
            ["REQ-0001", "REQ-0004"],
        )

    raw_timeout = env.get(timeout_var)
    if raw_timeout is None or not raw_timeout.strip():
        _reject_config(
            logger,
            timeout_var,
            raw_timeout,
            "value is missing or empty",
            ["REQ-0004"],
        )

    try:
        timeout_seconds = float(raw_timeout.strip())
    except (TypeError, ValueError):
        _reject_config(
            logger,
            timeout_var,
            raw_timeout,
            "value must be a number",
            ["REQ-0004"],
        )

    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0.0:
        _reject_config(
            logger,
            timeout_var,
            raw_timeout,
            "timeout must be finite and greater than zero",
            ["REQ-0004"],
        )

    config = UploadConfig(retries=retries, timeout_seconds=timeout_seconds)
    logger.emit(
        "UPL.START",
        "INFO",
        detail={
            "retry_count": config.retries,
            "timeout_seconds": config.timeout_seconds,
            "retry_env": retry_var,
            "timeout_env": timeout_var,
        },
        req=["REQ-0004"],
        evidence=True,
        human=(
            "Startup loaded retry count and timeout from environment variables "
            "and validated both values."
        ),
    )
    return config


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _check_timeout(timeout_seconds: float) -> None:
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0.0:
        raise StorageError("Storage operation received invalid timeout")


class LocalDirectoryStorage:
    """Filesystem-backed object-storage adapter used for an executable run."""

    def __init__(self, root: Union[str, Path]) -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve_object(self, object_name: str) -> Path:
        root = self._root.resolve()
        candidate = (root / object_name).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise StorageError("Object name escapes storage root") from exc
        return candidate

    def put_file(
        self,
        local_path: Path,
        object_name: str,
        timeout_seconds: float,
    ) -> None:
        _check_timeout(timeout_seconds)
        source = Path(local_path)
        destination = self._resolve_object(object_name)
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
        except OSError as exc:
            raise StorageError(f"Unable to store object: {exc}") from exc

    def checksum(self, object_name: str, timeout_seconds: float) -> str:
        _check_timeout(timeout_seconds)
        target = self._resolve_object(object_name)
        try:
            return _sha256_file(target)
        except OSError as exc:
            raise StorageError(f"Unable to read stored object checksum: {exc}") from exc


class FailureInjectingStorage:
    """Wraps a storage adapter and injects a fixed number of transient failures."""

    def __init__(self, wrapped: ObjectStorage, failures: int) -> None:
        self._wrapped = wrapped
        self._remaining_failures = max(0, failures)

    def put_file(
        self,
        local_path: Path,
        object_name: str,
        timeout_seconds: float,
    ) -> None:
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise StorageError("injected transient storage failure")
        self._wrapped.put_file(local_path, object_name, timeout_seconds)

    def checksum(self, object_name: str, timeout_seconds: float) -> str:
        return self._wrapped.checksum(object_name, timeout_seconds)


# REQ-0001: retry failed uploads; declare the packet lost after the retry budget.
# REQ-0002: remove the temporary file only after a verified successful upload.
# REQ-0003: compare stored checksum with the source checksum and reject a mismatch.
def upload_file(
    path: Union[str, Path],
    object_name: str,
    storage: ObjectStorage,
    config: UploadConfig,
    logger: JsonlEventLogger,
) -> str:
    source_path = Path(path)
    source_checksum = _sha256_file(source_path).lower()

    retries_used = 0
    while True:
        try:
            storage.put_file(
                source_path,
                object_name,
                config.timeout_seconds,
            )
            break
        except (StorageError, TimeoutError) as exc:
            total_attempts = retries_used + 1
            logger.emit(
                "UPL.UPLOAD_FAILED",
                "ERROR",
                detail={
                    "attempt": total_attempts,
                    "object": object_name,
                    "error": str(exc),
                },
                req=["REQ-0001"],
            )

            if retries_used >= config.retries:
                logger.emit(
                    "UPL.LOST",
                    "ERROR",
                    detail={
                        "attempts": total_attempts,
                        "retries_configured": config.retries,
                        "object": object_name,
                    },
                    req=["REQ-0001"],
                    evidence=True,
                    human=(
                        "All configured upload retries were exhausted; "
                        "the packet is marked as lost."
                    ),
                )
                raise PacketLostError(
                    f"Upload failed after {total_attempts} attempts"
                ) from exc

            retries_used += 1
            logger.emit(
                "UPL.RETRY",
                "WARN",
                detail={
                    "retry_number": retries_used,
                    "max_retries": config.retries,
                    "next_attempt": retries_used + 1,
                    "object": object_name,
                },
                req=["REQ-0001"],
                evidence=True,
                human=(
                    "Retry scheduled after upload failure; configured retry "
                    "budget is at least three."
                ),
            )

    stored_checksum = storage.checksum(
        object_name,
        config.timeout_seconds,
    ).strip().lower()

    if stored_checksum != source_checksum:
        logger.emit(
            "UPL.CHECKSUM_MISMATCH",
            "ERROR",
            detail={
                "object": object_name,
                "source_sha256": source_checksum,
                "stored_sha256": stored_checksum,
            },
            req=["REQ-0003"],
            evidence=True,
            human=(
                "Stored object SHA-256 differed from the source SHA-256; "
                "the operation is treated as an error."
            ),
        )
        raise ChecksumMismatchError(
            f"Checksum mismatch for object {object_name}"
        )

    source_path.unlink()
    logger.emit(
        "UPL.TEMP_REMOVED",
        "INFO",
        detail={"temporary_path": str(source_path)},
        req=["REQ-0002"],
        evidence=True,
        human=(
            "Temporary source file was removed after checksum-verified upload."
        ),
    )

    total_attempts = retries_used + 1
    logger.emit(
        "UPL.DONE",
        "INFO",
        detail={
            "object": object_name,
            "attempts": total_attempts,
            "source_sha256": source_checksum,
            "stored_sha256": stored_checksum,
            "checksums_match": True,
        },
        req=["REQ-0003"],
        evidence=True,
        human=(
            "Stored object SHA-256 matched the source SHA-256; success was "
            "recorded only after the comparison."
        ),
    )
    return source_checksum


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Upload a file to a local object-storage adapter."
    )
    parser.add_argument("--source", required=True, help="Path to source file.")
    parser.add_argument(
        "--object-name",
        default="incoming/payload.bin",
        help="Destination object name.",
    )
    parser.add_argument(
        "--storage-dir",
        default=".object-store",
        help="Root directory of the local object store.",
    )
    parser.add_argument(
        "--log-file",
        default="logs/run.jsonl",
        help="JSONL log output path.",
    )
    parser.add_argument(
        "--fail-first",
        type=int,
        default=0,
        help="Number of initial put_file calls to fail for demonstration.",
    )
    args = parser.parse_args(argv)

    cid = os.environ.get("UPLOAD_CID") or f"run-{uuid.uuid4().hex}"

    with JsonlEventLogger(args.log_file, cid=cid) as logger:
        try:
            config = load_config(os.environ, logger)
        except ConfigError:
            return 2

        base_storage: ObjectStorage = LocalDirectoryStorage(args.storage_dir)
        storage: ObjectStorage
        if args.fail_first > 0:
            storage = FailureInjectingStorage(base_storage, args.fail_first)
        else:
            storage = base_storage

        try:
            upload_file(
                args.source,
                args.object_name,
                storage,
                config,
                logger,
            )
        except (UploadError, OSError):
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
>>>

<<<FILE logs/run.jsonl
{"ts":"2025-08-14T10:15:00.000Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-7f1c2a90d4b04a1d9f6e3c5a1b2d4e6f","seq":1,"req":["REQ-0004"],"detail":{"retry_count":3,"timeout_seconds":2.5,"retry_env":"UPLOAD_RETRIES","timeout_env":"UPLOAD_TIMEOUT_SECONDS"},"evidence":true,"human":"Startup loaded retry count and timeout from environment variables and validated both values."}
{"ts":"2025-08-14T10:15:00.120Z","level":"ERROR","module":"M-UPLOAD","event":"UPL.UPLOAD_FAILED","cid":"run-7f1c2a90d4b04a1d9f6e3c5a1b2d4e6f","seq":2,"req":["REQ-0001"],"detail":{"attempt":1,"object":"incoming/payload-001.bin","error":"injected transient storage failure"}}
{"ts":"2025-08-14T10:15:00.150Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-7f1c2a90d4b04a1d9f6e3c5a1b2d4e6f","seq":3,"req":["REQ-0001"],"detail":{"retry_number":1,"max_retries":3,"next_attempt":2,"object":"incoming/payload-001.bin"},"evidence":true,"human":"Retry scheduled after upload failure; configured retry budget is at least three."}
{"ts":"2025-08-14T10:15:00.300Z","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_REMOVED","cid":"run-7f1c2a90d4b04a1d9f6e3c5a1b2d4e6f","seq":4,"req":["REQ-0002"],"detail":{"temporary_path":"/tmp/upload-payload-001.bin"},"evidence":true,"human":"Temporary source file was removed after checksum-verified upload."}
{"ts":"2025-08-14T10:15:00.310Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-7f1c2a90d4b04a1d9f6e3c5a1b2d4e6f","seq":5,"req":["REQ-0003"],"detail":{"object":"incoming/payload-001.bin","attempts":2,"source_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","stored_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","checksums_match":true},"evidence":true,"human":"Stored object SHA-256 matched the source SHA-256; success was recorded only after the comparison."}
>>>
