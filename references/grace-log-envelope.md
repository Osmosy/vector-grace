# JSON-конверт логов для агентов

> **Источник требований:** пост автора GRACE о том, что устарело (декабрь 2026). **Сама схема ниже — предложение этого репозитория**: автор свой конверт не публикует и пишет только, что он «выглядит не так, как на скриншоте».
> **Актуально на:** 2026-12-12. **Заменяет:** формат `[Module][function][BLOCK_NAME] message`.
> **Проверка:** `python3 tools/grace7/grace7.py --root <проект> log-check <файл.jsonl>` ([tools/grace7](../tools/grace7/README.md)).

## Что требует автор

1. Совместимость с профессиональными системами анализа логов.
2. Лог превращается в таблицу Pandas или SQL-базу «одним движением». Агенты 2026 года обучены писать ad-hoc скрипты навигации по контексту на Python; нужно попасть в их типовые 5–10 строк.
3. **Классифицированный** лог: не просто ключевые слова, а ссылки на стабильные классификаторы, по которым лог эффективно фильтруется.
4. **Вложенный** лог: важный момент можно раскрыть не человеческой болтовнёй, а вложенной JSON-структурой.
5. Агенту можно писать на удобном ему «языке» якорей и ключевых слов. Человеческое описание — отдельно и коротко.
6. JSON на большом контексте деградирует относительно XML; автор лечит это «семантическими сигналами» — сходством с XML там, где это влияет на sparse attention. Техника не раскрыта.

## Схема

Одна запись — одна строка JSON (JSONL).

| Поле | Обяз. | Тип | Смысл |
|---|---|---|---|
| `ts` | да | строка ISO 8601 | время события |
| `level` | да | `TRACE`…`FATAL` | уровень |
| `module` | да | `M-XXX` | модуль из шапки `<module-contract>` — первый классификатор |
| `event` | да | `AREA.EVENT` | код события; обязан быть объявлен в `<log-codes>` модуля — второй классификатор |
| `cid` | да | строка | correlation id: сшивает запись через модули и сервисы |
| `seq` | нет | целое, уникальное в файле | номер записи; на него ссылается `observation.log_refs` в реестре ([PLAN P1](../PLAN-grace8-kernel.md)) |
| `req` | нет | список `REQ-NNNN` | требования, к которым относится запись — третий классификатор |
| `detail` | нет | объект | вложенная структура: здесь агент пишет так, как ему удобно |
| `evidence` | нет | `true` | запись служит доказательством выполнения требования |
| `human` | при `evidence: true` | строка | одна-две фразы для человека и независимого ревьюера |
| `build` | нет | строка | коммит или хэш исходников, на которых шёл прогон; `trace --build` засчитывает только доказательства текущей сборки |
| `proof` | нет | `{tool, verdict_sha256, spec_sha256, assumptions[], trusted_base[], not_covered[], axioms[]?}` | запись-доказательство — вердикт формального верификатора (Rattle, Dafny, Verus, Lean). `assumptions`, `trusted_base`, `not_covered` обязаны быть непустыми: «нет допущений» — тоже допущение, пишется словами (как proof-spec в Forge). `trace` печатает все эти списки в разделе допущений ([rattle-formal-verification.md](rattle-formal-verification.md), [forge-governance-layer.md](forge-governance-layer.md)) |
| `semantic` | нет | `{judge, executor, context_sha256, verdict, confidence}` | запись-доказательство — семантический вердикт ИИ в глобальном контексте (уровень `semantic`). Судья ≠ исполнитель; `context_sha256` — хэш пакета, на котором судили; засчитывается только из отдельного лога ревью (`trace --review-log`), от судьи из `docs/judges.json` и с `confidence` не ниже порога этого судьи, измеренного на подделках (`experiments/semantic-judge`) ([requirements-to-invariants-gap.md](requirements-to-invariants-gap.md)) |
| `claims` | нет | список `Cn` | к каким утверждениям графа требования относится запись — нужно для семантического вердикта (`review`) и вердикта доказательства (`proof`); `test`/`inline`-утверждения закрываются ожидаемыми данными по любым записям ([requirements-claim-graph.md](requirements-claim-graph.md)) |
| `substrate` | нет | `synthetic` / `test` / `staging` / `prod` | на чём получено доказательство; без поля — `synthetic`. `trace --min-substrate` засчитывает только доказательства не слабее порога |

```json
{"ts":"2026-12-12T19:30:05.031Z","level":"WARN","module":"M-UPLOAD","event":"UPL.RETRY","cid":"c-7f3a","seq":3,"req":["REQ-0001"],"detail":{"attempt":2,"max":3,"cause":{"kind":"timeout","after_s":5.0}}}
{"ts":"2026-12-12T19:30:05.150Z","level":"INFO","module":"M-UPLOAD","event":"UPL.DONE","cid":"c-7f3a","seq":5,"req":["REQ-0001"],"evidence":true,"human":"файл загружен со второй попытки после таймаута; повторов не больше лимита","detail":{"attempts":2,"max":3,"checksum_match":true}}
```

Полный пример — [tools/grace7/examples/mini/logs/run.jsonl](../tools/grace7/examples/mini/logs/run.jsonl).

## «Одним движением»

Проверено на примере выше.

```python
import pandas as pd
df = pd.read_json("run.jsonl", lines=True)
df[df.module.eq("M-UPLOAD")].groupby("event").size()     # события модуля
df.explode("req").groupby("req").seq.apply(list)          # записи по требованиям
pd.json_normalize(df.detail)                              # вложенное — в колонки
```

```sql
-- SQLite: строки лога в таблицу log(j TEXT)
select json_extract(j,'$.event'), json_extract(j,'$.detail.attempt')
from log where json_extract(j,'$.module')='M-UPLOAD' and json_extract(j,'$.level')='WARN';
```

## Совместимость с системами анализа логов

Поля названы коротко ради токенов. Для отправки в Elastic (ECS) или OpenTelemetry их переименовывают на шиппере, а не в коде:

| Конверт | ECS | OpenTelemetry Logs |
|---|---|---|
| `ts` | `@timestamp` | `Timestamp` |
| `level` | `log.level` | `SeverityText` |
| `module` | `service.name` или `log.logger` | `InstrumentationScope.Name` |
| `event` | `event.code` | `EventName` |
| `cid` | `trace.id` | `TraceId` |
| `detail`, `req`, `seq`, `evidence`, `human` | `labels.*` / свои поля | `Attributes` |

## Компромисс про «секретный язык»

Автор советует не мешать агенту: если вы сами логи не читаете, разумнее дать ИИ писать так, как ему удобно. Но в этом же репозитории доказательство — запись, которую проверяет **независимая** сторона ([two-proofs-and-the-kernel.md](two-proofs-and-the-kernel.md), [duty-officer-control-loop.md](duty-officer-control-loop.md)). Запись на языке одного агента независимо не проверить.

Поэтому правило такое: в `detail` агент пишет как хочет; поле `human` обязательно только у записей с `evidence: true`. `log-check` проверяет это механически (`evidence_without_human`).

## Чем это не является

- Не реализацией «семантических сигналов» автора: мы её не знаем. Если автор раскроет технику, место для неё — порядок и имена ключей внутри `detail`, а не обязательные поля конверта.
- Не полным логом всего подряд: контекст стоит денег, логируйте счётчики, суммы и выборку нарушителей ([grace-diagnostics](../skills/grace/grace-diagnostics/SKILL.md)).

## Миграция с плоского формата

`[Upload][upload_file][RETRY] attempt 2 of 3` → `{"module":"M-UPLOAD","event":"UPL.RETRY","detail":{"attempt":2,"max":3},…}`. Имя блока становится кодом события и объявляется в `<log-codes>` шапки; имя функции в конверт не переносится: навигация идёт по модулю и коду события, а внутри модуля — grep по коду события.
