<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `uploader.py`

- Назначение: Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и удалением временного файла.
- Охват: Валидация конфигурации из окружения, выгрузка с повторами, проверка SHA-256, удаление временного файла и JSONL-логирование.
- Экспорт: `load_config(environ: Mapping[str, str] | None = None, *, cid: str | None = None) -> _UploadConfig`; `upload_file(source_path: str | Path, key: str, storage: _ObjectStorage, config: _UploadConfig, *, cid: str | None = None) -> str`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `UPL.START`, `UPL.CONFIG_INVALID`, `UPL.CONFIG_LOADED`, `UPL.ATTEMPT`, `UPL.FAIL`, `UPL.RETRY`, `UPL.LOST`, `UPL.CHECKSUM_OK`, `UPL.CHECKSUM_MISMATCH`, `UPL.TEMP_DELETED`, `UPL.TEMP_DELETE_FAILED`, `UPL.DONE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
