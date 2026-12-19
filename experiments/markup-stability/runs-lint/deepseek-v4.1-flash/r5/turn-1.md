<!-- model: deepseek-v4.1-flash run: r5 turn: 1 temperature: 0.7 session: loop-deepseek-v4.1-flash-r5-c51b426d finish: stop usage: {"prompt_tokens": 1363, "completion_tokens": 23715, "total_tokens": 25078, "prompt_tokens_details": {"cached_tokens": 1280}, "completion_tokens_details": {"reasoning_tokens": 19538}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01424529, "allowance": 0.00854717, "tokens": {"input": 83, "output": 23715, "reasoning": 19538, "cache_read": 1280, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/uploader.py
# <module-contract id="M-UPLOAD">
#   <purpose>Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и удалением временного файла.</purpose>
#   <scope>Валидация конфигурации из окружения, выгрузка с повторами, проверка SHA-256, удаление временного файла и JSONL-логирование.</scope>
#   <export>load_config(environ: Mapping[str, str] | None = None, *, cid: str | None = None) -> _UploadConfig</export>
#   <export>upload_file(source_path: str | Path, key: str, storage: _ObjectStorage, config: _UploadConfig, *, cid: str | None = None) -> str</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004</req>
#   <log-codes>UPL.START UPL.CONFIG_INVALID UPL.CONFIG_LOADED UPL.ATTEMPT UPL.FAIL UPL.RETRY UPL.LOST UPL.CHECKSUM_OK UPL.CHECKSUM_MISMATCH UPL.TEMP_DELETED UPL.TEMP_DELETE_FAILED UPL.DONE</log-codes>
# </module-contract>

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Protocol

__all__ = ["load_config", "upload_file"]

_MODULE_ID = "M-UPLOAD"


class _ObjectStorage(Protocol):
    def put_bytes(self, key: str, data: bytes, *, timeout_s: float) -> None:
        ...

    def checksum(self, key: str, *, timeout_s: float) -> str:
        ...


@dataclass(frozen=True)
class _UploadConfig:
    retries: int
    timeout_s: float


def _ensure_cid(cid: str | None) -> str:
    if isinstance(cid, str) and cid.strip():
        return cid.strip()
    return uuid.uuid4().hex


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _emit(
    event: str,
    level: str,
    cid: str,
    *,
    req: list[str] | None = None,
    detail: Mapping[str, Any] | None = None,
    evidence: bool = False,
    human: str | None = None,
) -> None:
    record: dict[str, Any] = {
        "ts": _utc_now(),
        "level": level,
        "module": _MODULE_ID,
        "event": event,
        "cid": cid,
    }
    if req:
        record["req"] = list(req)
    if detail is not None:
        record["detail"] = dict(detail)
    if evidence:
        if not req:
            raise ValueError("evidence record requires non-empty req")
        record["evidence"] = True
        record["human"] = human or "Наблюдение подтверждает требование."

    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    log_path = os.environ.get("UPLOAD_LOG_PATH")
    if log_path:
        try:
            with open(log_path, "a", encoding="utf-8") as stream:
                stream.write(line + "\n")
            return
        except OSError:
            pass
    print(line, file=sys.stderr, flush=True)


def load_config(
    environ: Mapping[str, str] | None = None,
    *,
    cid: str | None = None,
) -> _UploadConfig:
    env = os.environ if environ is None else environ
    cid_value = _ensure_cid(cid)
    raw_retries = env.get("UPLOAD_RETRIES")
    raw_timeout = env.get("UPLOAD_TIMEOUT_SEC")

    try:
        if raw_retries is None or raw_timeout is None:
            raise ValueError("UPLOAD_RETRIES and UPLOAD_TIMEOUT_SEC are required")
        retries = int(raw_retries)
        timeout_s = float(raw_timeout)
        if retries < 3:
            raise ValueError("retries must be at least 3")
        if not math.isfinite(timeout_s) or timeout_s <= 0:
            raise ValueError("timeout must be a positive finite number")
    except (TypeError, ValueError, OverflowError) as exc:
        _emit(
            "UPL.CONFIG_INVALID",
            "ERROR",
            cid_value,
            req=["REQ-0001", "REQ-0004"],
            detail={
                "retries": raw_retries,
                "timeout_s": raw_timeout,
                "error": str(exc),
            },
            evidence=True,
            human="Недопустимое значение окружения отклонено на старте с записью в лог.",
        )
        raise ValueError("invalid upload configuration") from exc

    config = _UploadConfig(retries=retries, timeout_s=timeout_s)
    _emit(
        "UPL.CONFIG_LOADED",
        "INFO",
        cid_value,
        req=["REQ-0001", "REQ-0004"],
        detail={"retries": retries, "timeout_s": timeout_s},
        evidence=True,
        human="Число повторов и таймаут прочитаны из окружения и прошли проверку.",
    )
    return config


def upload_file(
    source_path: str | Path,
    key: str,
    storage: _ObjectStorage,
    config: _UploadConfig,
    *,
    cid: str | None = None,
) -> str:
    cid_value = _ensure_cid(cid)
    path = Path(source_path)

    _emit(
        "UPL.START",
        "INFO",
        cid_value,
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "key": key,
            "source": str(path),
            "retries": config.retries,
            "timeout_s": config.timeout_s,
        },
    )

    try:
        payload = path.read_bytes()
    except OSError as exc:
        _emit(
            "UPL.LOST",
            "ERROR",
            cid_value,
            req=["REQ-0001"],
            detail={
                "source": str(path),
                "error": f"{type(exc).__name__}: {exc}",
            },
            evidence=True,
            human="Исходный файл недоступен; загрузка невозможна, пакет считается потерянным.",
        )
        raise RuntimeError("cannot read source file") from exc

    source_sum = hashlib.sha256(payload).hexdigest()
    attempts_allowed = 1 + config.retries
    attempts_made = 0
    retries_used = 0
    last_error = "unknown"
    success = False

    for attempt in range(1, attempts_allowed + 1):
        attempts_made = attempt
        _emit(
            "UPL.ATTEMPT",
            "INFO",
            cid_value,
            req=["REQ-0001"],
            detail={"attempt": attempt, "max_attempts": attempts_allowed},
        )
        try:
            storage.put_bytes(key, payload, timeout_s=config.timeout_s)
            success = True
            break
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            _emit(
                "UPL.FAIL",
                "ERROR",
                cid_value,
                req=["REQ-0001"],
                detail={"attempt": attempt, "error": last_error},
            )
            if attempt < attempts_allowed:
                retries_used += 1
                _emit(
                    "UPL.RETRY",
                    "WARN",
                    cid_value,
                    req=["REQ-0001"],
                    detail={
                        "retry": retries_used,
                        "next_attempt": attempt + 1,
                        "max_retries": config.retries,
                    },
                )
                continue

    if not success:
        _emit(
            "UPL.LOST",
            "ERROR",
            cid_value,
            req=["REQ-0001"],
            detail={
                "attempts_made": attempts_made,
                "max_retries": config.retries,
                "error": last_error,
            },
            evidence=True,
            human=f"После {config.retries} повторов загрузка не удалась; пакет считается потерянным.",
        )
        raise RuntimeError("upload failed after retries")

    try:
        remote_sum_raw = storage.checksum(key, timeout_s=config.timeout_s)
        if not isinstance(remote_sum_raw, str):
            raise TypeError("checksum must be a string")
    except Exception as exc:
        _emit(
            "UPL.CHECKSUM_MISMATCH",
            "ERROR",
            cid_value,
            req=["REQ-0003"],
            detail={
                "source_sha256": source_sum,
                "error": f"{type(exc).__name__}: {exc}",
            },
            evidence=True,
            human="Не удалось подтвердить контрольную сумму загруженных данных; успех не зафиксирован.",
        )
        raise RuntimeError("checksum verification failed") from exc

    remote_sum = remote_sum_raw.strip().lower()
    if remote_sum.startswith("sha256:"):
        remote_sum = remote_sum[7:]

    if remote_sum != source_sum:
        _emit(
            "UPL.CHECKSUM_MISMATCH",
            "ERROR",
            cid_value,
            req=["REQ-0003"],
            detail={
                "source_sha256": source_sum,
                "remote_sha256": remote_sum_raw,
            },
            evidence=True,
            human="Контрольная сумма загруженных данных не совпала с исходной; зафиксирована ошибка.",
        )
        raise RuntimeError("checksum mismatch")

    _emit(
        "UPL.CHECKSUM_OK",
        "INFO",
        cid_value,
        req=["REQ-0003"],
        detail={
            "source_sha256": source_sum,
            "remote_sha256": remote_sum,
        },
        evidence=True,
        human="Контрольная сумма загруженных данных совпала с исходной.",
    )

    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        _emit(
            "UPL.TEMP_DELETE_FAILED",
            "ERROR",
            cid_value,
            req=["REQ-0002"],
            detail={
                "path": str(path),
                "error": f"{type(exc).__name__}: {exc}",
            },
            evidence=True,
            human="Не удалось удалить временный файл после успешной загрузки; требование нарушено.",
        )
        raise RuntimeError("cannot delete temporary file") from exc

    _emit(
        "UPL.TEMP_DELETED",
        "INFO",
        cid_value,
        req=["REQ-0002"],
        detail={"path": str(path)},
        evidence=True,
        human="Временный файл удалён после успешной загрузки и проверки контрольной суммы.",
    )

    _emit(
        "UPL.DONE",
        "INFO",
        cid_value,
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "key": key,
            "sha256": source_sum,
            "attempts_used": attempts_made,
            "retries_used": retries_used,
        },
        evidence=True,
        human="Пакет успешно загружен, контрольная сумма подтверждена, временный файл удалён.",
    )
    return source_sum
>>>
<<<FILE logs/run.jsonl
{"ts":"2026-02-14T10:15:00.000Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CONFIG_LOADED","cid":"cid-upload-run-001","req":["REQ-0001","REQ-0004"],"detail":{"retries":3,"timeout_s":2.5},"evidence":true,"human":"Число повторов и таймаут прочитаны из окружения и прошли проверку."}
{"ts":"2026-02-14T10:15:00.010Z","level":"INFO","module":"M-UPLOAD","event":"UPL.START","cid":"cid-upload-run-001","req":["REQ-0001","REQ-0002","REQ-0003"],"detail":{"key":"batches/2026-02-14/batch-001.bin","source":"/tmp/upload-batch-001.tmp","retries":3,"timeout_s":2.5}}
{"ts":"2026-02-14T10:15:00.020Z","level":"INFO","module":"M-UPLOAD","event":"UPL.ATTEMPT","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":1,"max_attempts":4}}
{"ts":"2026-02-14T10:15:02.520Z","level":"ERROR","module":"M-UPLOAD","event":"UPL.FAIL","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":1,"error":"TimeoutError: object storage did not respond"}}
{"ts":"2026-02-14T10:15:02.521Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"retry":1,"next_attempt":2,"max_retries":3}}
{"ts":"2026-02-14T10:15:02.530Z","level":"INFO","module":"M-UPLOAD","event":"UPL.ATTEMPT","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":2,"max_attempts":4}}
{"ts":"2026-02-14T10:15:03.100Z","level":"ERROR","module":"M-UPLOAD","event":"UPL.FAIL","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":2,"error":"ConnectionError: connection reset by peer"}}
{"ts":"2026-02-14T10:15:03.101Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"retry":2,"next_attempt":3,"max_retries":3}}
{"ts":"2026-02-14T10:15:03.110Z","level":"INFO","module":"M-UPLOAD","event":"UPL.ATTEMPT","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":3,"max_attempts":4}}
{"ts":"2026-02-14T10:15:05.610Z","level":"ERROR","module":"M-UPLOAD","event":"UPL.FAIL","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":3,"error":"TimeoutError: object storage did not respond"}}
{"ts":"2026-02-14T10:15:05.611Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"retry":3,"next_attempt":4,"max_retries":3}}
{"ts":"2026-02-14T10:15:05.620Z","level":"INFO","module":"M-UPLOAD","event":"UPL.ATTEMPT","cid":"cid-upload-run-001","req":["REQ-0001"],"detail":{"attempt":4,"max_attempts":4}}
{"ts":"2026-02-14T10:15:06.200Z","level":"INFO","module":"M-UPLOAD","event":"UPL.CHECKSUM_OK","cid":"cid-upload-run-001","req":["REQ-0003"],"detail":{"source_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","remote_sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"},"evidence":true,"human":"Контрольная сумма загруженных данных совпала с исходной."}
{"ts":"2026-02-14T10:15:06.210Z","level":"INFO","module":"M-UPLOAD","event":"UPL.TEMP_DELETED","cid":"cid-upload-run-001","req":["REQ-0002"],"detail":{"path":"/tmp/upload-batch-001.tmp"},"evidence":true,"human":"Временный файл удалён после успешной загрузки и проверки контрольной суммы."}
{"ts":"2026-02-14T10:15:06.220Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"cid-upload-run-001","req":["REQ-0001","REQ-0002","REQ-0003"],"detail":{"key":"batches/2026-02-14/batch-001.bin","sha256":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08","attempts_used":4,"retries_used":3},"evidence":true,"human":"Пакет успешно загружен, контрольная сумма подтверждена, временный файл удалён."}
>>>

