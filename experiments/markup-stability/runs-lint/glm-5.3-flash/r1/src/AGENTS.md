<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `uploader.py`

- Назначение: Загрузка файла в объектное хранилище с повторами, проверкой контрольной суммы и конфигурацией из окружения.
- Охват: Загрузка одного локального файла; валидация конфигурации; логирование в JSONL.
- Экспорт: `run_upload(src_path: str, dst_url: str, cid: str) -> bool`; `load_config(env: dict) -> dict`; `sha256_of(path: str) -> str`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `UPL.START`, `UPL.RETRY`, `UPL.DONE`, `UPL.FAILED`, `UPL.CHECKSUM`, `UPL.CLEANUP`, `CFG.OK`, `CFG.BAD_VALUE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
