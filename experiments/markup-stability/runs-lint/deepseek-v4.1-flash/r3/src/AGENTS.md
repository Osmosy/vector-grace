<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-UPLOAD — `upload_module.py`

- Назначение: Загрузка файла в объектное хранилище с повторами, проверкой SHA-256 и удалением временного файла после успеха.
- Охват: Координация выгрузки, повторов, сверки контрольной суммы и очистки; доступ к объектному хранилищу предоставляется переданным адаптером.
- Экспорт: `upload_file(local_path: str | Path, bucket: str, key: str, storage: Any, log_path: str | Path, correlation_id: str | None = None) -> dict[str, Any]`
- Требования: REQ-0001, REQ-0002, REQ-0003, REQ-0004
- Коды событий в логе: `UPL.START`, `CFG.OK`, `CFG.BAD_VALUE`, `UPL.PUT_FAIL`, `UPL.RETRY`, `UPL.PUT_OK`, `UPL.CHECK_FAIL`, `UPL.CHECKSUM_OK`, `UPL.CHECKSUM_BAD`, `UPL.CLEANUP_OK`, `UPL.CLEANUP_FAIL`, `UPL.DONE`, `UPL.LOST`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
