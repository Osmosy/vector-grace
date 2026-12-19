# <module-contract id="M-UPLOAD">
#   <purpose>Upload a temporary local file to object storage with bounded retries, checksum verification, cleanup, and startup configuration validation.</purpose>
#   <scope>Loads retry and timeout settings from the environment, uploads bytes through an ObjectStorage adapter, verifies SHA-256 by reading stored data, deletes the source temporary file only after verification, and emits JSONL event logs.</scope>
#   <export>UploadConfig(max_retries: int, timeout_seconds: float) -> UploadConfig</export>
#   <export>UploadResult(object_key: str, sha256: str, attempts: int, temporary_deleted: bool) -> UploadResult</export>
#   <export>load_config(log_path: Optional[str] = None, cid: str = "config") -> UploadConfig</export>
#   <export>make_http_storage(base_url: str) -> ObjectStorage</export>
#   <export>upload_file(path: str, object_key: str, storage: Optional[ObjectStorage] = None, *, cid: str = "upload", log_path: Optional[str] = None) -> UploadResult</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.ATTEMPT UPL.CHECKSUM_MISMATCH UPL.CHECKSUM_OK UPL.CONFIG_BAD UPL.CONFIG_OK UPL.DELETE_FAILED UPL.DELETE_OK UPL.DONE UPL.ERROR UPL.FAIL UPL.LOST UPL.RETRY UPL.START</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Protocol
from urllib.parse import quote
from urllib.request import Request, urlopen

__all__ = [
    "UploadConfig",
    "UploadResult",
    "load_config",
    "make_http_storage",
    "upload_file",
]

_MODULE_ID = "M-UPLOAD"
_SEQ = 0
_WRITE_LOCK = threading.Lock()


class UploadError(Exception):
    """Base error for upload operations."""


class ConfigError(UploadError):
    """Raised when startup configuration is invalid."""


class UploadLostError(UploadError):
    """Raised when all configured upload attempts have been exhausted."""


class ChecksumMismatchError(UploadError):
    """Raised when uploaded data does not match the source checksum."""


class CleanupError(UploadError):
    """Raised when the temporary file cannot be removed after upload."""


class ObjectStorage(Protocol):
    def put(self, object_key: str, data: bytes, timeout: float) -> None:
        ...

    def get(self, object_key: str, timeout: float) -> bytes:
        ...


@dataclass(frozen=True)
class UploadConfig:
    max_retries: int
    timeout_seconds: float


@dataclass(frozen=True)
class UploadResult:
    object_key: str
    sha256: str
    attempts: int
    temporary_deleted: bool


class HttpObjectStorage:
    """Minimal HTTP object-storage adapter using PUT and GET."""

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    def _url(self, object_key: str) -> str:
        encoded_key = quote(object_key.lstrip("/"), safe="/")
        return f"{self._base_url}/{encoded_key}"

    def put(self, object_key: str, data: bytes, timeout: float) -> None:
        request = Request(
            self._url(object_key),
            data=data,
            method="PUT",
            headers={"Content-Type": "application/octet-stream"},
        )
        with urlopen(request, timeout=timeout) as response:
            response.read()
            if not 200 <= response.status < 300:
                raise OSError(f"Object storage PUT returned HTTP {response.status}")

    def get(self, object_key: str, timeout: float) -> bytes:
        request = Request(self._url(object_key), method="GET")
        with urlopen(request, timeout=timeout) as response:
            if not 200 <= response.status < 300:
                raise OSError(f"Object storage GET returned HTTP {response.status}")
            return response.read()


def make_http_storage(base_url: str) -> ObjectStorage:
    return HttpObjectStorage(base_url)


def _resolve_log_path(log_path: Optional[str]) -> Path:
    selected = log_path or os.environ.get("UPLOAD_LOG_PATH") or "logs/run.jsonl"
    return Path(selected)


def _emit(
    level: str,
    event: str,
    cid: str,
    *,
    req: Optional[list[str]] = None,
    detail: Optional[dict[str, Any]] = None,
    evidence: bool = False,
    human: Optional[str] = None,
    log_path: Optional[str] = None,
) -> None:
    if evidence and (not human or not req):
        raise ValueError("Evidence records require non-empty human and req")

    cid_value = cid.strip() if cid and cid.strip() else "unspecified"
    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    record: dict[str, Any] = {
        "ts": timestamp.replace("+00:00", "Z"),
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

    destination = _resolve_log_path(log_path)
    global _SEQ

    with _WRITE_LOCK:
        _SEQ += 1
        record["seq"] = _SEQ
        destination.parent.mkdir(parents=True, exist_ok=True)
        encoded = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        with destination.open("a", encoding="utf-8") as stream:
            stream.write(encoded + "\n")


def load_config(
    log_path: Optional[str] = None,
    cid: str = "config",
) -> UploadConfig:
    raw_retries = os.environ.get("UPLOAD_MAX_RETRIES")
    raw_timeout = os.environ.get("UPLOAD_TIMEOUT_SECONDS")

    max_retries: Optional[int] = None
    timeout_seconds: Optional[float] = None
    reasons: list[str] = []

    if raw_retries is None:
        reasons.append("UPLOAD_MAX_RETRIES is not set")
    else:
        try:
            max_retries = int(raw_retries)
        except ValueError:
            reasons.append("UPLOAD_MAX_RETRIES is not an integer")
        else:
            if max_retries < 3:
                reasons.append("UPLOAD_MAX_RETRIES must be at least 3")

    if raw_timeout is None:
        reasons.append("UPLOAD_TIMEOUT_SECONDS is not set")
    else:
        try:
            timeout_seconds = float(raw_timeout)
        except ValueError:
            reasons.append("UPLOAD_TIMEOUT_SECONDS is not a number")
        else:
            if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
                reasons.append("UPLOAD_TIMEOUT_SECONDS must be finite and positive")

    if reasons:
        human = "Startup configuration rejected: " + "; ".join(reasons)
        _emit(
            "FATAL",
            "UPL.CONFIG_BAD",
            cid,
            req=["REQ-0004"],
            detail={
                "UPLOAD_MAX_RETRIES": raw_retries,
                "UPLOAD_TIMEOUT_SECONDS": raw_timeout,
                "reasons": reasons,
            },
            evidence=True,
            human=human,
            log_path=log_path,
        )
        raise ConfigError(human)

    assert max_retries is not None
    assert timeout_seconds is not None
    config = UploadConfig(
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
    )

    _emit(
        "INFO",
        "UPL.CONFIG_OK",
        cid,
        req=["REQ-0004"],
        detail={
            "source": "environment",
            "max_retries": config.max_retries,
            "timeout_seconds": config.timeout_seconds,
        },
        evidence=True,
        human=(
            "Startup environment configuration accepted: "
            f"max_retries={config.max_retries}, "
            f"timeout_seconds={config.timeout_seconds}."
        ),
        log_path=log_path,
    )
    return config


def _storage_from_environment() -> ObjectStorage:
    base_url = os.environ.get("UPLOAD_STORAGE_URL")
    if not base_url:
        raise UploadError("UPLOAD_STORAGE_URL is not set")
    return HttpObjectStorage(base_url)


def upload_file(
    path: str,
    object_key: str,
    storage: Optional[ObjectStorage] = None,
    *,
    cid: str = "upload",
    log_path: Optional[str] = None,
) -> UploadResult:
    # REQ-0004: configuration is validated before the upload starts.
    config = load_config(log_path=log_path, cid=cid)

    if storage is None:
        try:
            storage = _storage_from_environment()
        except Exception as exc:
            _emit(
                "ERROR",
                "UPL.ERROR",
                cid,
                req=["REQ-0001"],
                detail={
                    "stage": "storage_setup",
                    "error": type(exc).__name__,
                    "message": str(exc),
                },
                log_path=log_path,
            )
            raise UploadError("Object storage is not configured") from exc

    source_path = Path(path)
    try:
        data = source_path.read_bytes()
    except Exception as exc:
        _emit(
            "ERROR",
            "UPL.ERROR",
            cid,
            req=["REQ-0001"],
            detail={
                "stage": "read_source",
                "path": str(source_path),
                "error": type(exc).__name__,
                "message": str(exc),
            },
            log_path=log_path,
        )
        raise UploadError(f"Cannot read source file: {source_path}") from exc

    source_sha256 = hashlib.sha256(data).hexdigest()

    _emit(
        "INFO",
        "UPL.START",
        cid,
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "path": str(source_path),
            "object_key": object_key,
            "size_bytes": len(data),
        },
        log_path=log_path,
    )

    checksum_verified = False
    attempts = 0
    last_error: Optional[Exception] = None

    # REQ-0001: initial attempt plus at least three configured retries.
    for attempt in range(1, config.max_retries + 2):
        attempts = attempt
        _emit(
            "DEBUG",
            "UPL.ATTEMPT",
            cid,
            req=["REQ-0001"],
            detail={
                "attempt": attempt,
                "max_retries": config.max_retries,
            },
            log_path=log_path,
        )

        try:
            storage.put(object_key, data, config.timeout_seconds)
            stored_data = storage.get(object_key, config.timeout_seconds)
        except Exception as exc:
            last_error = exc
            _emit(
                "WARN",
                "UPL.FAIL",
                cid,
                req=["REQ-0001"],
                detail={
                    "attempt": attempt,
                    "error": type(exc).__name__,
                    "message": str(exc),
                },
                log_path=log_path,
            )
        else:
            stored_sha256 = hashlib.sha256(stored_data).hexdigest()

            # REQ-0003: compare checksum of fetched stored data with source.
            if stored_sha256 != source_sha256:
                last_error = ChecksumMismatchError(
                    f"Stored checksum {stored_sha256} differs from source "
                    f"checksum {source_sha256}"
                )
                _emit(
                    "ERROR",
                    "UPL.CHECKSUM_MISMATCH",
                    cid,
                    req=["REQ-0003"],
                    detail={
                        "attempt": attempt,
                        "source_sha256": source_sha256,
                        "stored_sha256": stored_sha256,
                    },
                    evidence=True,
                    human=(
                        "Stored object SHA-256 differs from the source SHA-256; "
                        "the attempt is treated as an error."
                    ),
                    log_path=log_path,
                )
            else:
                checksum_verified = True
                _emit(
                    "INFO",
                    "UPL.CHECKSUM_OK",
                    cid,
                    req=["REQ-0003"],
                    detail={
                        "attempt": attempt,
                        "source_sha256": source_sha256,
                        "stored_sha256": stored_sha256,
                    },
                    evidence=True,
                    human=(
                        "Fetched stored data SHA-256 equals the source file "
                        "SHA-256; checksum verification passed."
                    ),
                    log_path=log_path,
                )
                break

        if attempt <= config.max_retries:
            _emit(
                "WARN",
                "UPL.RETRY",
                cid,
                req=["REQ-0001"],
                detail={
                    "failed_attempt": attempt,
                    "retry": attempt,
                    "max_retries": config.max_retries,
                    "error": type(last_error).__name__ if last_error else None,
                },
                evidence=True,
                human=(
                    f"Upload attempt {attempt} failed; retry {attempt} of "
                    f"{config.max_retries} is scheduled."
                ),
                log_path=log_path,
            )
            continue

        _emit(
            "FATAL",
            "UPL.LOST",
            cid,
            req=["REQ-0001"],
            detail={
                "attempts": attempt,
                "max_retries": config.max_retries,
                "error": type(last_error).__name__ if last_error else None,
            },
            evidence=True,
            human=(
                f"All {attempt} upload attempts failed after "
                f"{config.max_retries} retries; the packet is considered lost."
            ),
            log_path=log_path,
        )
        raise UploadLostError(
            f"Upload failed after {config.max_retries} retries"
        ) from last_error

    if not checksum_verified:
        raise UploadLostError("Upload ended without checksum verification")

    # REQ-0002: remove the temporary file only after verified success.
    try:
        source_path.unlink()
    except OSError as exc:
        _emit(
            "ERROR",
            "UPL.DELETE_FAILED",
            cid,
            req=["REQ-0002"],
            detail={
                "path": str(source_path),
                "error": type(exc).__name__,
                "message": str(exc),
            },
            log_path=log_path,
        )
        raise CleanupError(
            f"Cannot delete temporary file after upload: {source_path}"
        ) from exc

    _emit(
        "INFO",
        "UPL.DELETE_OK",
        cid,
        req=["REQ-0002"],
        detail={"path": str(source_path)},
        evidence=True,
        human=(
            "Temporary file was removed after successful upload and "
            "checksum verification."
        ),
        log_path=log_path,
    )

    result = UploadResult(
        object_key=object_key,
        sha256=source_sha256,
        attempts=attempts,
        temporary_deleted=True,
    )

    _emit(
        "INFO",
        "UPL.DONE",
        cid,
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "object_key": object_key,
            "attempts": attempts,
            "retries_used": attempts - 1,
            "sha256": source_sha256,
        },
        evidence=True,
        human=(
            f"Upload completed in {attempts} attempts; checksum matched and "
            "the temporary file was removed."
        ),
        log_path=log_path,
    )
    return result
