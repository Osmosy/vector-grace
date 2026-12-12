<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/upload/`

## M-STORAGE — `storage.py`

- Назначение: Пишет байты в объектное хранилище и возвращает контрольную сумму
- Охват: одна попытка записи, sha256, без повторов
- Экспорт: `put(key, data) -> str`
- Зависит от: M-CONFIG (`src/config.py`)
- Коды событий в логе: `STO.PUT`, `STO.FAIL`

## M-UPLOAD — `upload.py`

- Назначение: Загружает файл с повторами при сетевых сбоях
- Охват: повторы по Config.retries, проверка контрольной суммы, итоговый статус
- Экспорт: `upload_file(path) -> UploadResult`
- Зависит от: M-CONFIG (`src/config.py`), M-STORAGE (`src/upload/storage.py`)
- Требования: REQ-0001
- Коды событий в логе: `UPL.START`, `UPL.RETRY`, `UPL.DONE`, `UPL.FAIL`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
