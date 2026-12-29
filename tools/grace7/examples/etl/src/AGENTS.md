<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->

# Модули папки `src/`

## M-ETL — `etl.py`

- Назначение: Переносит счета из источника в учётную систему за три фазы и сохраняет данные каждой фазы
- Охват: чтение, проверка, загрузка порциями, сверка того, что дошло
- Экспорт: `run(source, target, tables) -> int`
- Зависит от: M-LOG (`src/log.py`)
- Используется в: M-ETL-LOST (`lost-by-call.sql`), M-ETL-TEST (`tests/test_lost.py`)
- Требования: REQ-0001
- Коды событий в логе: `ETL.EXTRACTED`, `ETL.CHECKED`, `ETL.LOAD_CALL`, `ETL.DONE`

## M-LOG — `log.py`

- Назначение: Пишет записи JSON-конверта в поток, по строке на запись
- Охват: обязательные поля конверта, proc и сквозной seq процесса, запись о завершении прогона, сборка из GRACE_BUILD, субстрат из GRACE_SUBSTRATE, без буферизации
- Экспорт: `emit(module, event, cid, level="INFO", **fields) -> dict`; `finish(cid) -> dict`
- Используется в: M-ETL-TEST (`tests/test_lost.py`)
- Коды событий в логе: `LOG.END`

Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.

<!-- grace7:end -->
