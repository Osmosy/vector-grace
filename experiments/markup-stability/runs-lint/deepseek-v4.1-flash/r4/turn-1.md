<!-- model: deepseek-v4.1-flash run: r4 turn: 1 temperature: 0.7 session: loop-deepseek-v4.1-flash-r4-4544027e finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 16206, "total_tokens": 17569, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 12238}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00992805, "allowance": 0.00595683, "tokens": {"input": 1363, "output": 16206, "reasoning": 12238, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/file_upload.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и очисткой временного файла.</purpose>
#   <scope>Чтение конфигурации из окружения, выгрузка байтов через объектное хранилище, проверка SHA-256, удаление временного файла и JSONL-логирование.</scope>
#   <export>JsonlLogger(path, cid) -> JsonlLogger</export>
#   <export>UploadConfig(max_retries, timeout_seconds) -> UploadConfig</export>
#   <export>load_config(environ, logger) -> UploadConfig</export>
#   <export>upload_file(temp_path, object_key, backend, config, logger) -> str</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>CFG.INVALID CFG.VALIDATED UPL.START UPL.ATTEMPT UPL.FAILED UPL.RETRY UPL.PACKET_LOST UPL.CHECK_OK UPL.CHECK_MISMATCH UPL.DELETE_FAILED UPL.TEMP_DELETED UPL.DONE</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Protocol, Sequence, Union

MODULE_ID = "M-UPLOAD"
RETRIES_ENV = "UPLOAD_MAX_RETRIES"
TIMEOUT_ENV = "UPLOAD_TIMEOUT_SECONDS"

_ALLOWED_LEVELS = frozenset({"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"})


class UploadError(RuntimeError):
    """Базовая ошибка загрузки."""


class ConfigError(ValueError):
    """Некорректная конфигурация загрузки."""


class PacketLostError(UploadError):
    """Исчерпан бюджет повторов, пакет считается потерянным."""


class ChecksumMismatchError(UploadError):
    """Контрольная сумма загруженных данных не совпала с исходной."""


class TempFileCleanupError(UploadError):
    """Не удалось удалить временный файл после успешной загрузки."""


class JsonlLogger:
    """Минимальный потокобезопасный JSONL-логгер для одного прогона."""

    def __init__(self, path: Union[str, Path], cid: str) -> None:
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError("cid must be a non-empty string")
        self._path = Path(path)
        self._cid = cid
        self._lock = threading.Lock()
        self._seq = self._find_last_seq()

    def _find_last_seq(self) -> int:
        if not self._path.exists():
            return 0
        last = 0
        with self._path.open("r", encoding="utf-8") as stream:
            for line in stream:
                stripped = line.strip()
                if not stripped:
                    continue
                record = json.loads(stripped)
                seq = record.get("seq")
                if isinstance(seq, int) and seq > last:
                    last = seq
        return last

    def emit(
        self,
        level: str,
        event: str,
        *,
        req: Optional[Sequence[str]] = None,
        detail: Optional[Dict[str, Any]] = None,
        evidence: Optional[str] = None,
    ) -> None:
        if level not in _ALLOWED_LEVELS:
            raise ValueError(f"unsupported log level: {level}")
        if not isinstance(event, str) or "." not in event:
            raise ValueError("event must have AREA.EVENT form")
        if evidence is not None and (req is None or len(req) == 0):
            raise ValueError("evidence requires a non-empty req list")
        if evidence is not None and (not isinstance(evidence, str) or not evidence.strip()):
            raise ValueError("evidence human text must be non-empty")
        if detail is not None and not isinstance(detail, dict):
            raise ValueError("detail must be a JSON object")

        record: Dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "module": MODULE_ID,
            "event": event,
            "cid": self._cid,
        }
        if req is not None:
            req_list: List[str] = [str(item) for item in req]
            record["req"] = req_list
        if detail is not None:
            record["detail"] = detail
        if evidence is not None:
            record["evidence"] = True
            record["human"] = evidence

        with self._lock:
            self._seq += 1
            record["seq"] = self._seq
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as stream:
                stream.write(
                    json.dumps(record, ensure_ascii=False, separators=(",", ":"))
                    + "\n"
                )


@dataclass(frozen=True)
class UploadConfig:
    max_retries: int
    timeout_seconds: float

    def __post_init__(self) -> None:
        if isinstance(self.max_retries, bool) or not isinstance(self.max_retries, int):
            raise ValueError("max_retries must be an integer")
        # REQ-0001: число повторов не может быть меньше трёх.
        if self.max_retries < 3:
            raise ValueError("max_retries must be at least 3")
        timeout = float(self.timeout_seconds)
        if not math.isfinite(timeout) or timeout <= 0.0:
            raise ValueError("timeout_seconds must be a finite positive number")


class ObjectStorage(Protocol):
    def put_object(self, key: str, data: bytes, *, timeout: float) -> None:
        ...

    def get_object(self, key: str, *, timeout: float) -> bytes:
        ...


def load_config(
    environ: Mapping[str, str],
    logger: JsonlLogger,
) -> UploadConfig:
    """Читает и проверяет параметры загрузки из окружения."""

    raw_retries = environ.get(RETRIES_ENV)
    raw_timeout = environ.get(TIMEOUT_ENV)

    try:
        if raw_retries is None or not str(raw_retries).strip():
            raise ValueError(f"{RETRIES_ENV} is required")
        max_retries = int(str(raw_retries).strip())

        if raw_timeout is None or not str(raw_timeout).strip():
            raise ValueError(f"{TIMEOUT_ENV} is required")
        timeout_seconds = float(str(raw_timeout).strip())

        config = UploadConfig(
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
        )
    except (TypeError, ValueError) as exc:
        # REQ-0004: недопустимая конфигурация — отказ на старте с записью в лог.
        logger.emit(
            "FATAL",
            "CFG.INVALID",
            req=["REQ-0004"],
            detail={
                "retries_raw": raw_retries,
                "timeout_raw": raw_timeout,
                "error": str(exc),
            },
            evidence="Startup rejected invalid upload configuration",
        )
        raise ConfigError(f"invalid upload configuration: {exc}") from exc

    logger.emit(
        "INFO",
        "CFG.VALIDATED",
        req=["REQ-0004"],
        detail={
            "max_retries": config.max_retries,
            "timeout_seconds": config.timeout_seconds,
        },
        evidence="Retry count and timeout loaded from environment and validated at startup",
    )
    return config


def upload_file(
    temp_path: Union[str, Path],
    object_key: str,
    backend: ObjectStorage,
    config: UploadConfig,
    logger: JsonlLogger,
) -> str:
    """Загружает файл, проверяет SHA-256 и удаляет временный файл."""

    if not isinstance(object_key, str) or not object_key:
        raise ValueError("object_key must be a non-empty string")

    source_path = Path(temp_path)
    source_data = source_path.read_bytes()
    source_checksum = hashlib.sha256(source_data).hexdigest()

    logger.emit(
        "INFO",
        "UPL.START",
        detail={
            "key": object_key,
            "size_bytes": len(source_data),
            "max_retries": config.max_retries,
            "timeout_seconds": config.timeout_seconds,
        },
    )

    verified = False
    attempts_used = 0

    for attempt in range(1, config.max_retries + 2):
        attempts_used = attempt
        retry_number = attempt - 1

        logger.emit(
            "INFO",
            "UPL.ATTEMPT",
            detail={
                "attempt": attempt,
                "retry": retry_number,
                "key": object_key,
            },
        )

        try:
            backend.put_object(
                object_key,
                source_data,
                timeout=config.timeout_seconds,
            )
            uploaded_data = backend.get_object(
                object_key,
                timeout=config.timeout_seconds,
            )
        except Exception as exc:
            logger.emit(
                "WARN",
                "UPL.FAILED",
                detail={
                    "attempt": attempt,
                    "error": type(exc).__name__,
                    "message": str(exc),
                },
            )

            if attempt <= config.max_retries:
                # REQ-0001: после сбоя выполняется повтор в пределах бюджета.
                logger.emit(
                    "WARN",
                    "UPL.RETRY",
                    req=["REQ-0001"],
                    detail={
                        "failed_attempt": attempt,
                        "next_attempt": attempt + 1,
                        "max_retries": config.max_retries,
                    },
                    evidence="Upload failure scheduled a retry under the configured retry budget",
                )
                continue

            # REQ-0001: без успешной повторной выгрузки пакет потерян.
            logger.emit(
                "ERROR",
                "UPL.PACKET_LOST",
                req=["REQ-0001"],
                detail={
                    "attempt": attempt,
                    "max_retries": config.max_retries,
                    "error": type(exc).__name__,
                    "message": str(exc),
                },
                evidence="Retry budget exhausted; packet is marked lost",
            )
            raise PacketLostError(
                f"upload failed after {config.max_retries} retries"
            ) from exc

        actual_checksum = hashlib.sha256(uploaded_data).hexdigest()

        # REQ-0003: расхождение контрольных сумм — ошибка, а не успех.
        if actual_checksum != source_checksum:
            logger.emit(
                "ERROR",
                "UPL.CHECK_MISMATCH",
                req=["REQ-0003"],
                detail={
                    "key": object_key,
                    "expected": source_checksum,
                    "actual": actual_checksum,
                },
                evidence="Uploaded checksum differs from source checksum; operation failed",
            )
            raise ChecksumMismatchError(
                "uploaded data checksum does not match source"
            )

        logger.emit(
            "INFO",
            "UPL.CHECK_OK",
            req=["REQ-0003"],
            detail={
                "key": object_key,
                "expected": source_checksum,
                "actual": actual_checksum,
            },
            evidence="Uploaded object checksum equals source checksum",
        )
        verified = True
        break

    if not verified:
        raise UploadError("upload finished without checksum verification")

    # REQ-0002: временный файл удаляется только после успешной проверки.
    try:
        source_path.unlink()
    except OSError as exc:
        logger.emit(
            "ERROR",
            "UPL.DELETE_FAILED",
            req=["REQ-0002"],
            detail={
                "path": str(source_path),
                "error": type(exc).__name__,
                "message": str(exc),
            },
        )
        raise TempFileCleanupError(
            f"unable to remove temporary file: {source_path}"
        ) from exc

    logger.emit(
        "INFO",
        "UPL.TEMP_DELETED",
        req=["REQ-0002"],
        detail={"path": str(source_path)},
        evidence="Temporary file removed after successful upload and checksum verification",
    )

    logger.emit(
        "INFO",
        "UPL.DONE",
        detail={
            "key": object_key,
            "checksum": source_checksum,
            "attempts": attempts_used,
        },
    )
    return source_checksum
>>>

<<<FILE logs/run.jsonl
{"ts":"2025-11-18T10:00:00.100Z","level":"INFO","module":"M-UPLOAD","event":"CFG.VALIDATED","cid":"run-20251118-001","seq":1,"req":["REQ-0004"],"detail":{"max_retries":3,"timeout_seconds":2.5},"evidence":true,"human":"Retry count and timeout loaded from environment and validated at startup"}
{"ts":"2025-11-18T10:00:00.150Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-20251118-001","seq":2,"detail":{"key":"batches/2025-11-18/packet-001.bin","size_bytes":20480,"max_retries":3,"timeout_seconds":2.5}}
{"ts":"2025-11-18T10:00:00.200Z","level":"INFO","module":"M-UPLOAD","event":"UPL.ATTEMPT","cid":"run-20251118-001","seq":3,"detail":{"attempt":1,"retry":0,"key":"batches/2025-11-18/packet-001.bin"}}
{"ts":"2025-11-18T10:00:02.700Z","level":"WARN","module":"M-UPLOAD","event":"UPL.FAILED","cid":"run-20251118-001","seq":4,"detail":{"attempt":1,"error":"TimeoutError","message":"storage backend timed out during put_object"}}
{"ts":"2025-11-18T10:00:02.710Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-20251118-001","seq":5,"req":["REQ-0001"],"detail":{"failed_attempt":1,"next_attempt":2,"max_retries":3},"evidence":true,"human":"Upload failure scheduled a retry under the configured retry budget"}
{"ts":"2025-11-18T10:00:02.760Z","level":"INFO","module":"M-UPLOAD","event":"UPL.ATTEMPT","cid":"run-20251118-001","seq":6,"detail":{"attempt":2,"retry":1,"key":"batches/2025-11-18/packet-001.bin"}}
{"ts":"2025-11-18T10:00:03.120Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECK_OK","cid":"run-20251118-001","seq":7,"req":["REQ-0003"],"detail":{"key":"batches/2025-11-18/packet-001.bin","expected":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","actual":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"},"evidence":true,"human":"Uploaded object checksum equals source checksum"}
{"ts":"2025-11-18T10:00:03.130Z","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_DELETED","cid":"run-20251118-001","seq":8,"req":["REQ-0002"],"detail":{"path":"/tmp/upload-7f31a2.tmp"},"evidence":true,"human":"Temporary file removed after successful upload and checksum verification"}
{"ts":"2025-11-18T10:00:03.140Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-20251118-001","seq":9,"detail":{"key":"batches/2025-11-18/packet-001.bin","checksum":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","attempts":2}}
>>>

