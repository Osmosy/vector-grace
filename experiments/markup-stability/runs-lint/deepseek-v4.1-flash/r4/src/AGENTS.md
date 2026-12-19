<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `file_upload.py`

- Назначение: Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и очисткой временного файла.
- Охват: Чтение конфигурации из окружения, выгрузка байтов через объектное хранилище, проверка SHA-256, удаление временного файла и JSONL-логирование.
- Экспорт: `JsonlLogger(path, cid) -> JsonlLogger`; `UploadConfig(max_retries, timeout_seconds) -> UploadConfig`; `load_config(environ, logger) -> UploadConfig`; `upload_file(temp_path, object_key, backend, config, logger) -> str`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `CFG.INVALID`, `CFG.VALIDATED`, `UPL.START`, `UPL.ATTEMPT`, `UPL.FAILED`, `UPL.RETRY`, `UPL.PACKET_LOST`, `UPL.CHECK_OK`, `UPL.CHECK_MISMATCH`, `UPL.DELETE_FAILED`, `UPL.TEMP_DELETED`, `UPL.DONE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
