<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `uploader.py`

- Назначение: Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и очисткой временного файла.
- Охват: Один файл за вызов; конфигурация из переменных окружения; JSONL-лог.
- Экспорт: `load_config() -> dict`; `sha256_file(path: str) -> str`; `upload_file(source_path: str, bucket: str, key: str, log_path: str) -> bool`; `emit(log_path: str, level: str, event: str, cid: str, detail: dict, req: list, evidence: bool, human: str) -> None`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `UPL.START`, `UPL.RETRY`, `UPL.LOST`, `UPL.CORRUPT`, `UPL.CLEANUP`, `UPL.DONE`, `CFG.OK`, `CFG.BAD_VALUE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
