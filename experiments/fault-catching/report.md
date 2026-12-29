# Результат

<!-- собрано run.py; руками не править -->

| Разметка | Ошибок | Тесты | Доказательства | Сценарий упал | Только тесты | Только доказательства | Только падение | Никто |
|---|---|---|---|---|---|---|---|---|
| требование | 14 | 13 | 7 | 1 | 5 | 0 | 0 | 1 |
| поведение | 27 | 24 | 2 | 6 | 16 | 0 | 0 | 3 |
| отчёт | 10 | 4 | 1 | 1 | 3 | 1 | 0 | 5 |
| всего | 51 | 41 | 10 | 8 | 24 | 1 | 0 | 9 |

## Поймали только доказательства

- `mini` F023, src/upload/upload.py:50, отчёт: `not os.path.exists(path)` → `(os.path.exists(path))`

## Пропустили и тесты, и доказательства

- `mini` F001, src/config.py:14, отчёт: `True` → `False`
- `mini` F009, src/upload/upload.py:19, поведение: `3` → `4`
- `mini` F013, src/upload/upload.py:33, поведение: `1` → `2`
- `mini` F019, src/upload/upload.py:42, отчёт: `max_attempts - 1 >= MIN_RETRIES` → `max_attempts - 1 > MIN_RETRIES`
- `mini` F020, src/upload/upload.py:42, отчёт: `max_attempts - 1` → `(max_attempts) + (1)`
- `mini` F021, src/upload/upload.py:42, отчёт: `1` → `2`
- `etl` F005, src/etl.py:20, отчёт: `False` → `True`
- `etl` F008, src/etl.py:27, требование: `0` → `1`
- `etl` F014, src/etl.py:30, поведение: `0` → `1`
