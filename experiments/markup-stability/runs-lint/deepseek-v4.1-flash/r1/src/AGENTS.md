<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `uploader.py`

- Назначение: Upload a temporary local file to object storage with bounded retries, checksum verification, cleanup, and startup configuration validation.
- Охват: Loads retry and timeout settings from the environment, uploads bytes through an ObjectStorage adapter, verifies SHA-256 by reading stored data, deletes the source temporary file only after verification, and emits JSONL event logs.
- Экспорт: `UploadConfig(max_retries: int, timeout_seconds: float) -> UploadConfig`; `UploadResult(object_key: str, sha256: str, attempts: int, temporary_deleted: bool) -> UploadResult`; `load_config(log_path: Optional[str] = None, cid: str = "config") -> UploadConfig`; `make_http_storage(base_url: str) -> ObjectStorage`; `upload_file(path: str, object_key: str, storage: Optional[ObjectStorage] = None, *, cid: str = "upload", log_path: Optional[str] = None) -> UploadResult`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `UPL.ATTEMPT`, `UPL.CHECKSUM_MISMATCH`, `UPL.CHECKSUM_OK`, `UPL.CONFIG_BAD`, `UPL.CONFIG_OK`, `UPL.DELETE_FAILED`, `UPL.DELETE_OK`, `UPL.DONE`, `UPL.ERROR`, `UPL.FAIL`, `UPL.LOST`, `UPL.RETRY`, `UPL.START`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
