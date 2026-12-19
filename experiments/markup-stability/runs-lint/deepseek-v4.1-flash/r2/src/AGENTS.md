<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `upload.py`

- Назначение: Загрузка файла в объектное хранилище с повторами, проверкой SHA-256 и удалением временного файла.
- Охват: Чтение параметров из окружения, повторная выгрузка при сбое, сверка контрольной суммы, очистка временного файла и запись JSONL-лога.
- Экспорт: `load_config(env: Mapping[str, str], logger: JsonlEventLogger) -> UploadConfig`; `upload_file(path: Union[str, Path], object_name: str, storage: ObjectStorage, config: UploadConfig, logger: JsonlEventLogger) -> str`; `main(argv: Optional[Sequence[str]] = None) -> int`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `CFG.BAD_VALUE`, `UPL.START`, `UPL.UPLOAD_FAILED`, `UPL.RETRY`, `UPL.LOST`, `UPL.CHECKSUM_MISMATCH`, `UPL.TEMP_REMOVED`, `UPL.DONE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
