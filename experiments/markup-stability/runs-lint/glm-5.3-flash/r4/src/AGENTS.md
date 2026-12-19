<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `uploader.py`

- Назначение: Загрузка файла в объектное хранилище: повторы при сбое, контроль целостности, конфигурация из окружения.
- Охват: Загрузка одного файла; конфигурация повторов/таймаута; логирование JSONL.
- Экспорт: `run_upload(local_path, remote_key) -> bool`; `load_config() -> dict`; `sha256_of(path) -> str`; `log_event(level, event, cid, req=None, detail=None, evidence=False, human=None) -> None`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `UPL.START`, `UPL.CFG`, `UPL.UPLOAD`, `UPL.RETRY`, `UPL.LOST`, `UPL.CHECKSUM`, `UPL.CORRUPT`, `UPL.CLEANUP`, `UPL.DONE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
