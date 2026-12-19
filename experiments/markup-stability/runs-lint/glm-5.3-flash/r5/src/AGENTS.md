<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `uploader.py`

- Назначение: Загрузка файла в объектное хранилище: повторы, контрольная сумма, очистка временного файла.
- Охват: Один файл за прогон; конфигурация из переменных окружения; JSONL-лог в logs/run.jsonl.
- Экспорт: `load_config() -> dict`; `sha256_of(path: str) -> str`; `upload(path: str, cid: str) -> bool`; `main() -> int`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `CFG.OK`, `CFG.BAD_VALUE`, `UPL.START`, `UPL.RETRY`, `UPL.LOST`, `UPL.CHECKSUM_FAIL`, `UPL.CLEANUP`, `UPL.DONE`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
