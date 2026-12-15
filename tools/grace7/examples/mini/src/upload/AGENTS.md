<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/upload/`

## M-STORAGE — `storage.py`

- Назначение: Пишет байты в объектное хранилище и возвращает контрольную сумму
- Охват: одна попытка записи, sha256, без повторов
- Экспорт: `put(key, data, cid) -> str`
- Зависит от: M-LOG (`src/log.py`)
- Коды событий в логе: `STO.PUT`, `STO.FAIL`

## M-UPLOAD — `upload.py`

- Назначение: Загружает файл с повторами при сетевых сбоях
- Охват: повторы по Config.retries, проверка контрольной суммы, удаление временного файла, итоговый статус
- Экспорт: `upload_file(path, cid) -> UploadResult`
- Зависит от: M-CONFIG (`src/config.py`), M-STORAGE (`src/upload/storage.py`), M-LOG (`src/log.py`)
- Требования: REQ-0001, REQ-0002
- Коды событий в логе: `UPL.START`, `UPL.RETRY`, `UPL.DONE`, `UPL.FAIL`, `UPL.TMP_CLEANED`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
