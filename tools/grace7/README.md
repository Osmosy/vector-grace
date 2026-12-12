# grace7: шапки модулей, проекции AGENTS.md, JSON-конверт логов

> Это реализация репозитория vector-grace, а не код автора GRACE. Автор свою реализацию не публикует. Здесь мы воплощаем три тезиса из его поста о GRACE 7 (декабрь 2026) так, как их поняли. Обоснование: [references/grace-evolution-and-deprecations.md](../../references/grace-evolution-and-deprecations.md), формат лога: [references/grace-log-envelope.md](../../references/grace-log-envelope.md).

Зависимостей нет: Python 3.10+, только stdlib. Коды выхода те же, что в `registry/`: `0` чисто (предупреждения допустимы), `1` блокирующие находки, `2` плохой вход.

## Команды

| Команда | Что делает |
|---|---|
| `python3 grace7.py --root <проект> lint` | Проверяет шапки `<module-contract>`: XML разбирается, `id` уникален, каждый `depends` разрешается в объявленный модуль. Предупреждает о файлах без шапки, модулях длиннее 800 строк и циклах зависимостей. |
| `... lint --require-header` | То же, но файл без шапки — блокирующая находка. |
| `... agents-md` | Собирает в каждой папке с модулями `AGENTS.md`: назначение, экспорт, исходящие и входящие связи, требования, коды событий. Рукописный текст вне блока `grace7:begin … grace7:end` не трогается. |
| `... agents-md --check` | Ничего не пишет; код `1`, если хоть одна проекция устарела. Для CI и pre-commit. |
| `... log-check <файл.jsonl>` | Проверяет конверт лога и сверяет `module` и `event` со шапками. `--no-headers` — без сверки. |
| `... headers` | Все шапки в JSON (вход для своих скриптов). |

Все команды принимают `--json` для машинного вывода.

## Шапка модуля

Одна на файл, в первых 150 строках, в стандартном XML внутри комментария любого языка (`#`, `//`, `--`, `;`, `*`):

```python
# <module-contract id="M-UPLOAD" version="1.2.0" role="runtime">
#   <purpose>Загружает файл с повторами при сетевых сбоях</purpose>
#   <scope>повторы по Config.retries, проверка контрольной суммы, итоговый статус</scope>
#   <depends>M-CONFIG M-STORAGE</depends>
#   <export>upload_file(path) -> UploadResult</export>
#   <req>REQ-0001</req>
#   <log-codes>UPL.START UPL.RETRY UPL.DONE UPL.FAIL</log-codes>
# </module-contract>
```

Обязательны `id` вида `M-XXX` и непустой `<purpose>`. `<req>` ссылается на реестр требований (`registry/`), `<log-codes>` объявляет классификатор событий модуля: `log-check` не пропустит событие, которого нет в списке.

Разметки функций и блоков (`START_BLOCK`/`END_BLOCK`) здесь нет намеренно: см. legacy-профиль в обосновании.

## Почему AGENTS.md по папкам, а не граф

Большой файл графа агенты не читают: идут в код через grep. `AGENTS.md` в папке среда агента (Codex, Claude Code через `CLAUDE.md`, DSH и др.) подставляет в контекст сама, когда агент работает в этой папке, поэтому пропустить его нельзя. Сам граф не хранится: линтер проверяет его рёбра по шапкам, а агенты получают только проекции. Если ваша среда читает другое имя файла, используйте `--name CLAUDE.md`.

## Проверка

```bash
python3 -m unittest discover -s tests -t .     # 18 тестов
python3 grace7.py --root examples/mini lint
python3 grace7.py --root examples/mini agents-md --check
python3 grace7.py --root examples/mini log-check examples/mini/logs/run.jsonl
```

Каждый тест с посаженным дефектом (лишняя зависимость, дубль `id`, битый XML, устаревшая проекция, доказательство без `human`, необъявленное событие, плоская строка лога) обязан покраснеть, чистый пример — остаться зелёным.
