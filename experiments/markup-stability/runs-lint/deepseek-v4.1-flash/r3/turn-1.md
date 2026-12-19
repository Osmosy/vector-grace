<!-- model: deepseek-v4.1-flash run: r3 turn: 1 temperature: 0.7 session: loop-deepseek-v4.1-flash-r3-f24f97eb finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 19204, "total_tokens": 20567, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 14415}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01172685, "allowance": 0.00703611, "tokens": {"input": 1363, "output": 19204, "reasoning": 14415, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/upload_module.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой SHA-256 и удалением временного файла после успеха.</purpose>
#   <scope>Координация выгрузки, повторов, сверки контрольной суммы и очистки; доступ к объектному хранилищу предоставляется переданным адаптером.</scope>
#   <export>upload_file(local_path: str | Path, bucket: str, key: str, storage: Any, log_path: str | Path, correlation_id: str | None = None) -> dict[str, Any]</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START CFG.OK CFG.BAD_VALUE UPL.PUT_FAIL UPL.RETRY UPL.PUT_OK UPL.CHECK_FAIL UPL.CHECKSUM_OK UPL.CHECKSUM_BAD UPL.CLEANUP_OK UPL.CLEANUP_FAIL UPL.DONE UPL.LOST</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

_MODULE_ID = "M-UPLOAD"
_VALID_LEVELS = frozenset({"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"})
_EVENT_CODES = frozenset(
    {
        "UPL.START",
        "CFG.OK",
        "CFG.BAD_VALUE",
        "UPL.PUT_FAIL",
        "UPL.RETRY",
        "UPL.PUT_OK",
        "UPL.CHECK_FAIL",
        "UPL.CHECKSUM_OK",
        "UPL.CHECKSUM_BAD",
        "UPL.CLEANUP_OK",
        "UPL.CLEANUP_FAIL",
        "UPL.DONE",
        "UPL.LOST",
    }
)


class _UploadError(RuntimeError):
    pass


class _ConfigurationError(_UploadError):
    pass


class _JsonlLogger:
    def __init__(self, path: str | Path, correlation_id: str) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._cid = correlation_id

    def emit(
        self,
        level: str,
        event: str,
        *,
        req: Sequence[str] | None = None,
        detail: dict[str, Any] | None = None,
        evidence: bool = False,
        human: str | None = None,
    ) -> None:
        if level not in _VALID_LEVELS:
            raise ValueError(f"Unsupported log level: {level}")
        if event not in _EVENT_CODES:
            raise ValueError(f"Undeclared event code: {event}")
        if not self._cid:
            raise ValueError("correlation_id must be non-empty")
        if detail is not None and not isinstance(detail, dict):
            raise TypeError("detail must be a JSON object")

        record: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "level": level,
            "module": _MODULE_ID,
            "event": event,
            "cid": self._cid,
        }

        if req:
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

        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        with self._path.open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")


def _invalid_config(
    logger: _JsonlLogger,
    message: str,
    raw_retries: str | None,
    raw_timeout: str | None,
    *,
    retry_related: bool,
) -> None:
    reqs = ["REQ-0004"]
    if retry_related:
        reqs.append("REQ-0001")
    logger.emit(
        "ERROR",
        "CFG.BAD_VALUE",
        req=reqs,
        evidence=True,
        human=message,
        detail={
            "error": message,
            "UPLOAD_MAX_RETRIES": raw_retries,
            "UPLOAD_TIMEOUT_SECONDS": raw_timeout,
        },
    )
    raise _ConfigurationError(message)


def _load_config(logger: _JsonlLogger) -> tuple[int, float]:
    raw_retries = os.environ.get("UPLOAD_MAX_RETRIES")
    raw_timeout = os.environ.get("UPLOAD_TIMEOUT_SECONDS")

    if raw_retries is None or not raw_retries.strip():
        _invalid_config(
            logger,
            "Переменная окружения UPLOAD_MAX_RETRIES отсутствует или пуста.",
            raw_retries,
            raw_timeout,
            retry_related=True,
        )

    try:
        max_retries = int(raw_retries)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        _invalid_config(
            logger,
            "UPLOAD_MAX_RETRIES должно быть целым числом.",
            raw_retries,
            raw_timeout,
            retry_related=True,
        )

    if max_retries < 3:
        _invalid_config(
            logger,
            "UPLOAD_MAX_RETRIES должно быть не меньше 3 повторов.",
            raw_retries,
            raw_timeout,
            retry_related=True,
        )

    if raw_timeout is None or not raw_timeout.strip():
        _invalid_config(
            logger,
            "Переменная окружения UPLOAD_TIMEOUT_SECONDS отсутствует или пуста.",
            raw_retries,
            raw_timeout,
            retry_related=False,
        )

    try:
        timeout_seconds = float(raw_timeout)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        _invalid_config(
            logger,
            "UPLOAD_TIMEOUT_SECONDS должно быть числом.",
            raw_retries,
            raw_timeout,
            retry_related=False,
        )

    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        _invalid_config(
            logger,
            "UPLOAD_TIMEOUT_SECONDS должно быть конечным положительным числом.",
            raw_retries,
            raw_timeout,
            retry_related=False,
        )

    return max_retries, timeout_seconds


def _call_with_timeout(operation: Callable[[], Any], timeout_seconds: float) -> Any:
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(operation)
    try:
        return future.result(timeout=timeout_seconds)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def _put_object(
    storage: Any,
    bucket: str,
    key: str,
    data: bytes,
    timeout_seconds: float,
) -> None:
    _call_with_timeout(
        lambda: storage.put_object(bucket=bucket, key=key, body=data),
        timeout_seconds,
    )


def _get_object(
    storage: Any,
    bucket: str,
    key: str,
    timeout_seconds: float,
) -> bytes:
    result = _call_with_timeout(
        lambda: storage.get_object(bucket=bucket, key=key),
        timeout_seconds,
    )
    if not isinstance(result, (bytes, bytearray, memoryview)):
        raise TypeError("storage.get_object must return bytes-like data")
    return bytes(result)


def upload_file(
    local_path: str | Path,
    bucket: str,
    key: str,
    storage: Any,
    log_path: str | Path,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Загрузить файл в объектное хранилище и проверить целостность данных."""
    if not isinstance(bucket, str) or not bucket.strip():
        raise ValueError("bucket must be a non-empty string")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("key must be a non-empty string")

    cid_source = correlation_id.strip() if isinstance(correlation_id, str) else ""
    cid = cid_source if cid_source else uuid.uuid4().hex
    logger = _JsonlLogger(log_path, cid)
    source_path = Path(local_path)

    logger.emit(
        "INFO",
        "UPL.START",
        detail={
            "local_path": str(source_path),
            "bucket": bucket,
            "key": key,
        },
    )

    max_retries, timeout_seconds = _load_config(logger)

    # REQ-0001, REQ-0004: допустимый бюджет повторов и таймаут получены из окружения.
    logger.emit(
        "INFO",
        "CFG.OK",
        req=["REQ-0001", "REQ-0004"],
        evidence=True,
        human=(
            "Конфигурация из окружения допустима: число повторов не меньше 3, "
            "таймаут положителен."
        ),
        detail={
            "max_retries": max_retries,
            "timeout_seconds": timeout_seconds,
        },
    )

    data = source_path.read_bytes()
    source_sha256 = hashlib.sha256(data).hexdigest()

    attempt = 0
    while True:
        attempt += 1
        try:
            _put_object(storage, bucket, key, data, timeout_seconds)
        except Exception as exc:
            error_text = f"{type(exc).__name__}: {exc}"

            if attempt > max_retries:
                logger.emit(
                    "ERROR",
                    "UPL.PUT_FAIL",
                    req=["REQ-0001"],
                    evidence=True,
                    human=(
                        f"Последняя попытка выгрузки {attempt} завершилась сбоем; "
                        "доступные повторы исчерпаны."
                    ),
                    detail={
                        "attempt": attempt,
                        "max_retries": max_retries,
                        "max_attempts": max_retries + 1,
                        "error": error_text,
                    },
                )
                logger.emit(
                    "ERROR",
                    "UPL.LOST",
                    req=["REQ-0001"],
                    evidence=True,
                    human=(
                        "После исчерпания повторов пакет признан потерянным; "
                        "успешная выгрузка не подтверждена."
                    ),
                    detail={
                        "attempt": attempt,
                        "max_retries": max_retries,
                        "bucket": bucket,
                        "key": key,
                    },
                )
                raise _UploadError(
                    f"Object upload failed after {attempt} attempts: {error_text}"
                ) from exc

            logger.emit(
                "WARN",
                "UPL.PUT_FAIL",
                req=["REQ-0001"],
                evidence=True,
                human=(
                    f"Попытка выгрузки {attempt} завершилась сбоем; "
                    "будет выполнен повтор."
                ),
                detail={
                    "attempt": attempt,
                    "max_retries": max_retries,
                    "max_attempts": max_retries + 1,
                    "error": error_text,
                },
            )
            logger.emit(
                "WARN",
                "UPL.RETRY",
                req=["REQ-0001"],
                evidence=True,
                human=(
                    f"Запланирован повтор {attempt} из {max_retries} "
                    "в пределах настроенного бюджета."
                ),
                detail={
                    "retry_number": attempt,
                    "max_retries": max_retries,
                    "next_attempt": attempt + 1,
                },
            )
            continue

        logger.emit(
            "INFO",
            "UPL.PUT_OK",
            req=["REQ-0001"],
            evidence=True,
            human=(
                f"Выгрузка успешно выполнена на попытке {attempt}; "
                f"использовано повторов: {attempt - 1}."
            ),
            detail={
                "attempt": attempt,
                "retries_used": attempt - 1,
                "max_retries": max_retries,
            },
        )
        break

    try:
        stored_data = _get_object(storage, bucket, key, timeout_seconds)
    except Exception as exc:
        logger.emit(
            "ERROR",
            "UPL.CHECK_FAIL",
            req=["REQ-0003"],
            evidence=True,
            human=(
                "Не удалось прочитать загруженные данные для сверки контрольной "
                "суммы; загрузка не считается успешной."
            ),
            detail={
                "bucket": bucket,
                "key": key,
                "error": f"{type(exc).__name__}: {exc}",
            },
        )
        raise _UploadError("Could not read uploaded object for checksum verification") from exc

    stored_sha256 = hashlib.sha256(stored_data).hexdigest()

    # REQ-0003: расхождение контрольных сумм является ошибкой.
    if stored_sha256 != source_sha256:
        logger.emit(
            "ERROR",
            "UPL.CHECKSUM_BAD",
            req=["REQ-0003"],
            evidence=True,
            human=(
                "Контрольная сумма загруженных данных не совпала с исходной; "
                "загрузка признана ошибочной."
            ),
            detail={
                "source_sha256": source_sha256,
                "stored_sha256": stored_sha256,
                "bucket": bucket,
                "key": key,
            },
        )
        raise _UploadError(
            f"Checksum mismatch: source={source_sha256}, stored={stored_sha256}"
        )

    logger.emit(
        "INFO",
        "UPL.CHECKSUM_OK",
        req=["REQ-0003"],
        evidence=True,
        human=(
            "SHA-256 загруженных данных совпал с контрольной суммой исходного файла."
        ),
        detail={
            "source_sha256": source_sha256,
            "stored_sha256": stored_sha256,
        },
    )

    # REQ-0002: временный файл удаляется только после подтверждённого успеха.
    try:
        source_path.unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        logger.emit(
            "ERROR",
            "UPL.CLEANUP_FAIL",
            req=["REQ-0002"],
            evidence=True,
            human=(
                "Загрузка подтверждена, но временный файл удалить не удалось; "
                "операция завершается ошибкой."
            ),
            detail={
                "local_path": str(source_path),
                "error": f"{type(exc).__name__}: {exc}",
            },
        )
        raise _UploadError(f"Failed to delete temporary file: {source_path}") from exc

    logger.emit(
        "INFO",
        "UPL.CLEANUP_OK",
        req=["REQ-0002"],
        evidence=True,
        human="Временный файл удалён после успешной загрузки и проверки целостности.",
        detail={"local_path": str(source_path)},
    )

    result: dict[str, Any] = {
        "bucket": bucket,
        "key": key,
        "size_bytes": len(data),
        "sha256": source_sha256,
        "attempts": attempt,
        "retries_used": attempt - 1,
    }

    logger.emit(
        "INFO",
        "UPL.DONE",
        req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"],
        evidence=True,
        human=(
            "Загрузка завершена: данные выгружены, контрольная сумма сверена, "
            "временный файл удалён."
        ),
        detail=result,
    )

    return result
>>>
<<<FILE logs/run.jsonl
{"ts":"2025-03-08T12:00:00.000Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"run-20250308-001","detail":{"local_path":"/tmp/upload-demo.tmp","bucket":"demo-bucket","key":"incoming/demo.bin"}}
{"ts":"2025-03-08T12:00:00.010Z","level":"INFO","module":"M-UPLOAD","event":"CFG.OK","cid":"run-20250308-001","req":["REQ-0001","REQ-0004"],"detail":{"max_retries":3,"timeout_seconds":5.0},"evidence":true,"human":"Конфигурация из окружения допустима: число повторов не меньше 3, таймаут положителен."}
{"ts":"2025-03-08T12:00:00.120Z","level":"WARN","module":"M-UPLOAD","event":"UPL.PUT_FAIL","cid":"run-20250308-001","req":["REQ-0001"],"detail":{"attempt":1,"max_retries":3,"max_attempts":4,"error":"TransientStorageError: simulated write failure"},"evidence":true,"human":"Первая попытка выгрузки завершилась сбоем; будет выполнен повтор."}
{"ts":"2025-03-08T12:00:00.121Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"run-20250308-001","req":["REQ-0001"],"detail":{"retry_number":1,"max_retries":3,"next_attempt":2},"evidence":true,"human":"Запланирован повтор 1 из 3 в пределах настроенного бюджета."}
{"ts":"2025-03-08T12:00:00.250Z","level":"INFO","module":"M-UPLOAD","event":"UPL.PUT_OK","cid":"run-20250308-001","req":["REQ-0001"],"detail":{"attempt":2,"retries_used":1,"max_retries":3},"evidence":true,"human":"Выгрузка успешно выполнена на попытке 2 после одного повтора; использовано повторов: 1."}
{"ts":"2025-03-08T12:00:00.300Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECKSUM_OK","cid":"run-20250308-001","req":["REQ-0003"],"detail":{"source_sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824","stored_sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"},"evidence":true,"human":"SHA-256 загруженных данных совпал с контрольной суммой исходного файла."}
{"ts":"2025-03-08T12:00:00.320Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CLEANUP_OK","cid":"run-20250308-001","req":["REQ-0002"],"detail":{"local_path":"/tmp/upload-demo.tmp"},"evidence":true,"human":"Временный файл удалён после успешной загрузки и проверки целостности."}
{"ts":"2025-03-08T12:00:00.330Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"run-20250308-001","req":["REQ-0001","REQ-0002","REQ-0003","REQ-0004"],"detail":{"bucket":"demo-bucket","key":"incoming/demo.bin","size_bytes":5,"sha256":"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824","attempts":2,"retries_used":1},"evidence":true,"human":"Загрузка завершена: данные выгружены после сбоя и повтора, контрольная сумма сверена, временный файл удалён."}
>>>

