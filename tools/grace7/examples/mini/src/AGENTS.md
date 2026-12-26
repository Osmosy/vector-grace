<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-CONFIG — `config.py`

- Назначение: Читает настройки загрузки из окружения и отдаёт неизменяемый объект
- Охват: переменные окружения, значения по умолчанию, проверка диапазонов
- Экспорт: `load_config(cid) -> Config`
- Зависит от: M-LOG (`src/log.py`)
- Используется в: M-UPLOAD (`src/upload/upload.py`)
- Коды событий в логе: `CFG.LOADED`, `CFG.INVALID`

## M-LOG — `log.py`

- Назначение: Пишет записи JSON-конверта в поток, по строке на запись
- Охват: обязательные поля конверта, proc и сквозной seq процесса, запись о завершении прогона, сборка из GRACE_BUILD, субстрат из GRACE_SUBSTRATE, без буферизации
- Экспорт: `emit(module, event, cid, level="INFO", **fields) -> dict`; `finish(cid) -> dict`
- Используется в: M-STORAGE (`src/upload/storage.py`), M-UPLOAD (`src/upload/upload.py`)
- Коды событий в логе: `LOG.END`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
