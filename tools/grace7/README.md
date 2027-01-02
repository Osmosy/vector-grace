# grace7: шапки модулей, проекции AGENTS.md, JSON-конверт логов

> Это реализация репозитория vector-grace, а не код автора GRACE. Автор свою реализацию не публикует. Здесь мы воплощаем три тезиса из его поста о GRACE 7 (декабрь 2026) так, как их поняли. Обоснование: [references/grace-evolution-and-deprecations.md](../../references/grace-evolution-and-deprecations.md), формат лога: [references/grace-log-envelope.md](../../references/grace-log-envelope.md).

Зависимостей нет: Python 3.10+, только stdlib. Коды выхода те же, что в `registry/`: `0` чисто (предупреждения допустимы), `1` блокирующие находки, `2` плохой вход.

Впервые здесь? Начни с [практики на примере mini](examples/practice/README.md): четыре шага, ответы проверяет команда.

## Команды

| Команда | Что делает |
|---|---|
| `python3 grace7.py --root <проект> lint` | Проверяет шапки `<module-contract>`: XML разбирается, `id` уникален, каждый `depends` разрешается в объявленный модуль. Предупреждает о файлах без шапки, модулях длиннее 800 строк и циклах зависимостей. |
| `... lint --require-header` | То же, но файл без шапки — блокирующая находка. |
| `... lint --profile strict` | Для китайских моделей (DeepSeek, GLM, Qwen): шапка обязана совпадать с кодом. Блокируют: экспорт без определения (`export_missing`), код события объявлен, но не эмитится (`code_not_emitted`), эмитится, но не объявлен (`emitted_undeclared`), `REQ-…` в коде без `<req>` в шапке (`req_marker_mismatch`), файл без шапки, модуль длиннее 800 строк. В обычном профиле это предупреждения. |
| `... trace --log <run.jsonl> [--md trace.md] [--kpi docs/kpi.jsonl]` | Сквозная трассировка: требование в силе из `docs/requirements-registry.jsonl` → модуль, чья шапка на него ссылается → запись `evidence: true` в логе прогона. Блокируют: требование без модуля (`req_no_module`), без доказательства (`req_no_evidence`), последнее доказательство уровня ERROR (`req_evidence_error`), шапка ссылается на неизвестное или отменённое требование. На неполном логе (`log_gap`, `log_broken_line`, `run_end_mismatch`, `run_end_missing`) утверждения `none` непроверяемы и не закрываются. Предупреждение `event_never_seen` — объявленная ветка ни разу не прошла в прогоне. `--md` пишет матрицу для аналитика. `--kpi docs/kpi.jsonl` дописывает историю доли закрытых требований. |
| `... agents-md` | Собирает в каждой папке с модулями `AGENTS.md`: назначение, экспорт, исходящие и входящие связи, требования, коды событий. Рукописный текст вне блока `grace7:begin … grace7:end` не трогается. |
| `... agents-md --check` | Ничего не пишет; код `1`, если хоть одна проекция устарела. Для CI и pre-commit. |
| `... agents-md --compact` | Папки, где файл больше 12 000 знаков (порог наш, не измерен; без флага — предупреждение `agents_md_large`), собирает по строке на модуль. Режим запоминается в файле, `--check` и `gate` его видят. Вернуть полный вид — удалить файл и собрать снова. Обзор, написанный моделью, кладётся над блоком между `<!-- grace7:overview -->` и `<!-- /grace7:overview -->`; названный там несуществующий модуль блокирует (`overview_unknown_module`). См. [compact-overview.md](../../references/compact-overview.md). |
| `... trace --build <commit>` | Засчитывает только доказательства этой сборки (поле `build` в записи); остальные — `req_evidence_stale`. Против доказательства из прогона старого кода. |
| `... contract-diff --base-ref origin/main` | Ослабление контракта относительно базы (`--base-dir` — каталог вместо ревизии). Блокируют: модуль исчез, `<req>`/код события/экспорт убран из шапки, новое `<assumes>`, требование удалено из реестра, переведено из `elicited`/`assumed` в `rejected`/`superseded`/`open`, ослаблено по силе (`must` → `should`), стало допущением. Одобрение в `docs/approvals.jsonl` (`code`, `target`, `by`, `reason` не короче 10 символов) превращает блок в предупреждение, но только если `by` — `human:имя`. Одобрение `agent:имя` — `self_approval`, кроме случая действующего делегирования от человека в `docs/delegations.jsonl` (`granted_to`, `granted_by: human:…`, `scopes` — коды находок, `expires`, `revoked`). С `--approvers who.json` (`{"human:имя": [e-mail]}`) автор строки одобрения по `git blame` обязан быть среди адресов этого человека. Убранное из шапки `<decision>` — предупреждение. Плюс `docs/judges.json`: новый судья — `judge_added`, удалённый — `judge_removed`, снижение порога — `judge_threshold_lowered`, изменённый замер — `judge_measurement_changed`; одобрение `human:` в `approvals.jsonl` с `code` и `target` = id судьи превращает блок в предупреждение. |
| `... sabotage --scenario "<команда> {root}"` | Для каждой строки модуля с комментарием-маркером `# REQ-NNNN` живого требования: копия проекта без этой строки → сценарий → `trace`. Требование осталось закрытым — `sabotage_survived`: доказательство не зависит от кода, который выполняет требование. Сценарий упал — `sabotage_crash` (слабый сигнал: маркер стоит на строке, без которой ломается синтаксис). |
| `... faults --scenario "<команда> {root}" --tests "<команда>" [--exclude src/log.py] [--sample 200] [--list]` | Вносит в код (Python) по одной ошибке и показывает, кто её поймал: тесты, `trace`, падение сценария или никто. Тесты берут копию проекта из `GRACE_ROOT`. Строки «никто» — слепые места обоих методов, но среди них бывают ошибки, которые ничего не меняют: смотрит человек. Это сравнение, а не гейт. Для тестов unittest — ещё и список тех, что ни разу не поймали ошибку в одиночку. |
| `... claims [--log <run.jsonl>] [--strict]` | Качество утверждений: контрпример прогоняется через `expect` и обязан не сойтись; `shows` — итог, действие или настройка; `tests` — тест на нарушение существует. Печатает долю требований с проверенным контрпримером. Шаг `gate`. |
| `... passport [--init]` | Паспорт `docs/project.json`: полон ли, подходит ли уровень проверок, не перерос ли его проект. Если паспорт есть, `gate` требует шаги его уровня. Разбор — [project-passport.md](../../references/project-passport.md). |
| `... acceptance-sheet --log <run.jsonl> --build <сборка> [--from <прошлый лист>]` | Лист приёмки для человека: итоги обязательных требований, выбор агента, непроверенное, допущения. При красных проверках не создаётся. Разбор — [human-acceptance.md](../../references/human-acceptance.md). |
| `... acceptance-check <лист> --log <run.jsonl> [--approvers who.json]` | Можно ли выпускать: проверено, и лист заполнен человеком на этот код и этот прогон. Код 0 — можно. |
| `... trace --min-substrate staging` | Засчитывает только доказательства с субстрата не слабее заданного (`synthetic` < `test` < `staging` < `prod`; без поля — `synthetic`); остальные — `req_evidence_substrate`. Отделяет «зелёное в тестах» от «работает на реальных данных». |
| `... gate --log <run.jsonl> [--review-log review.jsonl] [--base-ref origin/main] [--scenario "…{root}"] [--require trace,contract-diff,sabotage]` | Все гейты одной командой: `lint` (по умолчанию strict), `agents-md --check`, `trace`, `log-check`, `contract-diff`, `isolation`, `sabotage`. Шаг без входа помечается «пропущен». **Обязательные шаги** (`--require`, по умолчанию `trace`): если такой шаг пропущен — «НЕ ЗАПУЩЕН» и код выхода 3, а не зелёный 0: тишина не равна разрешению. `--require ''` снимает требование осознанно. `--review-log` передаётся в `trace`: без него `review`-утверждения не закрываются. Итоговая строка при пропуске обязательного шага — «НЕ ЗАПУЩЕНЫ обязательные шаги …», а не «блокирующих 0». «Готово» — это когда прошли гейты, а не когда агент так сказал. |
| `... brief --log <run.jsonl> [--check]` | Бриф проекта первым блоком корневого `AGENTS.md`: модули, требования в силе и сколько закрыто, открытые обязательства, действующие и заменённые решения, открытые известные проблемы, как принять изменение. Рукописный текст после блока сохраняется. |
| `... trace --require-formalization [--min-confidence 0.7]` | Требование без `docs/formalizations/REQ-NNNN.json` — блок. Формализация проверяется всегда, если файл есть: привязана к хэшу текста требования (`formalization_stale`), одобрена человеком (`formalization_unapproved`), у каждой неоднозначности есть ответ человека (`choice_unresolved`), на вопрос с `"kind": "missing"` (в требовании нет нужных данных) агент ответить не может даже при обратимом решении (`choice_missing_data`), неоднозначности и непокрытое записаны (`no_choices`, `not_covered_undeclared`). Доказательство ниже уровня формализации не засчитывается (`req_evidence_tier`). |
| `... trace --review-log review.jsonl` | Семантические вердикты засчитываются **только** из лога ревью: вердикт в логе прогона мог написать код исполнителя (`semantic_in_run_log`, не засчитан). Судья обязан быть в `docs/judges.json` (`{"agent:…": {"threshold", "registered_by": "human:…", "measured": {n, false_accept, false_accept_upper95, target, …}}}`), внесён человеком и иметь замер; порог — его собственный, из замера на подделках (`experiments/semantic-judge`). `--min-confidence` — только общий нижний порог поверх. Замер судьи не принимается на слово: `measured` привязан к файлам вердиктов и набора хэшами (`measured.verdicts`/`dataset` + `verdicts_sha256`/`dataset_sha256`, их пишет `measure.py --emit-judge`), а доли ложного принятия и отказа пересчитываются по этим файлам. Не сходятся числа или хэш — `judge_measurement_mismatch`; ложное принятие при пороге выше цели — `judge_threshold_too_low`; нет привязки — `judge_unmeasured`. |
| `... formalize REQ-NNNN --tier algorithmic [--choices-from choices.json]` | Заготовка формализации: текст и его хэш, вопросы (например, из `experiments/requirements-bridge --emit-choices`), пустые ответы. Пока человек не заполнит `chosen`, `by`, `statement`, `not_covered`, `approved_by`, `trace` её не примет. Существующий файл не перезаписывает. |
| `... isolation [--checkers checkers --src src]` | Чекеры не импортируют проверяемый код: читать исходник или лог как данные можно, `import` реализации — `checker_imports_impl`. |
| `... log-check <файл.jsonl> [ещё файлы]` | Проверяет конверт лога, сверяет `module` и `event` со шапками, `req` и `claims` — с реестром и формализациями (`log_req_unknown`, `log_claim_unknown`). Находит потери: пропуск в `seq` внутри `proc` (`log_gap`), расхождение с `run_end`. Части одного лога после ротации передают вместе; `.gz` и лог контейнера Docker (`json-file`) читаются везде, где есть лог. Предупреждения: запись больше 16 КБ (`record_too_big`), чужой вывод в контейнере (`foreign_output`). `--no-headers` — только формат. |
| `... trend --log <лог.jsonl> [--archive rollup.jsonl] [--now now] [--series]` | Метрики как расчёт по логу: условия `trends` из формализаций требований в силе — порог (`trend_over`), пропавшие снимки (`trend_silence`, `trend_no_data`), рост подряд (`trend_growing`, предупреждение). Для запуска по расписанию. Нечего проверять — код 3. `contract-diff` блокирует поднятый порог и убранное условие (`trend_weakened`, `trend_removed`). Разбор и пример — [grace-log-envelope.md](../../references/grace-log-envelope.md). |
| `... rollup --log <лог.jsonl> --before ГГГГ-ММ-ДД --dir <архив>` | Сворачивает закрытые сутки: ряды из `trends` — в суточную сводку, ошибки и доказательства с цепочками — целиком в `kept-*.jsonl.gz`. `trend --archive` даёт тот же ответ, что по полному логу. Лог с потерями не сворачивает, исходный лог не удаляет. |
| `... db --log <run.jsonl> [--table имя=файл.jsonl] [--query имя\|файл.sql] [--out run.sqlite]` | Лог, требования, утверждения и шапки одной базой SQLite; готовые запросы в `queries/`: `dangling-refs`, `req-coverage`, `silent-events`, `failed-chains`, `seq-gaps`, `backlog-trend`. `--table` добавляет промежуточные данные прогона. Чужой файл не перезаписывает. Это инструмент анализа, а не гейт: код 0 и при непустом результате. |
| `... headers` | Все шапки в JSON (вход для своих скриптов). |

Все команды принимают `--json` для машинного вывода. Входные пути (`--log`, `--registry`, лог в `log-check`) считаются от `--root`, как в `registry/`; если от `--root` файла нет, а от текущего каталога есть — от текущего. Выходные (`--md`) — от текущего каталога.

Коды выхода: `0` чисто, `1` блокирующие находки, `2` плохой вход, `3` запускать нельзя (обязательный шаг `gate` пропущен).

## Устройство

`grace7.py` — точка входа: разбор команд и имена, которыми пользуются другие инструменты. Логика — в `grace7_lib/`, по модулю на тему: `core`, `headers`, `projections`, `registry`, `logs`, `claims`, `quality`, `judges`, `tracing`, `contract`, `probes`, `faults`, `acceptance`, `passport`, `gates`, `trend`, `rollup`, `logdb`. У каждого модуля своя шапка `<module-contract>`; `scripts/check_all.sh` прогоняет по ним `lint --profile strict`, в том числе правило «не больше 800 строк». Точка входа без шапки, она проверяется только тестами. В другой проект копируют каталог `tools/grace7` целиком.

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

Необязательный повторяемый `<assumes>` — допущение, которое код модуля не проверяет (контракт внешней системы, свойство окружения). `trace` печатает все допущения отдельным разделом, как Rattle печатает аксиомы в вердикте: одно ложное допущение обнуляет доказательства, которые на него опираются.

Необязательный повторяемый `<decision>ADR-NNNN</decision>` — решения, на которых держится модуль. Файлы `docs/adr/ADR-NNNN-*.md` с заголовком `# ADR-NNNN: …` и строкой `Статус: принято | предложено | заменено ADR-NNNN | отклонено`. `lint` блокирует ссылку на несуществующее, заменённое (и называет замену) или отклонённое решение и ADR без статуса; проекция `AGENTS.md` показывает решения папки — агент видит не только «что», но и «почему».

Обязательны `id` вида `M-XXX` и непустой `<purpose>`. Пустые файлы (`__init__.py`) шапки не требуют. `<req>` ссылается на реестр требований (`registry/`), `<log-codes>` объявляет классификатор событий модуля: `log-check` не пропустит событие, которого нет в списке.

Разметки функций и блоков (`START_BLOCK`/`END_BLOCK`) здесь нет намеренно: см. legacy-профиль в обосновании.

## Почему AGENTS.md по папкам, а не граф

Большой файл графа агенты не читают: идут в код через grep. `AGENTS.md` в папке среда агента (Codex, Claude Code через `CLAUDE.md`, DSH и др.) подставляет в контекст сама, когда агент работает в этой папке, поэтому пропустить его нельзя. Сам граф не хранится: линтер проверяет его рёбра по шапкам, а агенты получают только проекции. Если ваша среда читает другое имя файла, используйте `--name CLAUDE.md`.

## Зачем `--profile strict` и `trace`

Дополнение автора GRACE (декабрь 2026): китайские модели чаще сбиваются с правил документирования и логирования, хотя потом сильнее от них зависят; DeepSeek склонен терять мелкие требования и сам не видит этого, пока не запущен чекер. Отсюда — линтер, который сверяет шапку с кодом, и трассировка, которая показывает недоделанное без чтения кода. Разбор — [references/chinese-models-and-small-requirements.md](../../references/chinese-models-and-small-requirements.md).

Пример `examples/mini` — рабочий код: `python3 examples/run_mini.py` прогоняет загрузку с одним сбоем и пишет `mini/logs/run.jsonl`; `docs/trace.md` — матрица трассировки этого прогона. Первая версия примера была заглушкой: шапки заявляли экспорт и коды событий, которых в коде не было, и `--profile strict` поймал это сразу. Реестр в примере упрощён (без `source` и `req_hash`) — `registry/` его не примет, `trace` читает только `req_id`, `rev`, `kind`, `status`, `strength`, `raw_text`.

## Уроки Rattle

Rattle (Anthropic, декабрь 2026) не доверяет генератору доказательств, только проверяющему, а человеку оставляет чтение контрактов и спецификаций. Отсюда `<assumes>` и раздел допущений, `--build`, `contract-diff`, `sabotage` и `isolation`; запись-доказательство может нести `proof` — вердикт формального верификатора. Разбор — [references/rattle-formal-verification.md](../../references/rattle-formal-verification.md), модель угроз GRACE — [references/grace-threat-model.md](../../references/grace-threat-model.md).

`sabotage` первым же запуском нашёл слабое место в этом примере: запись-доказательство для REQ-0002 («удалить временный файл») писалась без проверки, и требование оставалось закрытым, когда строку `os.remove` удаляли. Теперь доказательство — факт после действия (`exists_after`), а сценарий `run_mini.py` задаёт `UPLOAD_RETRIES=1`, чтобы защита REQ-0001 (не меньше трёх попыток) действительно работала в прогоне.

## Уроки Forge

Из обсуждения эссе о Rattle: Forge (github.com/syrokomskyi/forge) держит память проекта в репозитории (RFC, ADR, `AGENTS.md`), пускает в main только через детерминированные гейты и не принимает формальную спецификацию без объявленных допущений, доверенной базы и непокрытых границ. Отсюда `<decision>`, `human:`/`agent:` в одобрениях с делегированием, обязательные `assumptions`/`trusted_base`/`not_covered`/`spec_sha256` в поле `proof`, `substrate`, `gate` и `brief`. Разбор — [references/forge-governance-layer.md](../../references/forge-governance-layer.md).

## Формализации и уровни проверки

Эссе автора GRACE (декабрь 2026): формализация бизнес-требования — абдукция и выбор модели, а не перевод; Rattle и code-proof у Meta доказывают код ⇔ спецификация и оставляют спецификация ⇔ требование человеку. Поэтому выбор прочтения записывается:

```json
{"req": "REQ-0001", "req_text": "…", "req_text_sha256": "…", "tier": "algorithmic",
 "statement": "проверяемая формулировка",
 "choices": [{"question": "«Повтор» — любая попытка или после первой?", "options": ["…", "…"],
              "chosen": "повтор после первой: всего ≥ 4", "by": "human:analyst"}],
 "not_covered": ["что формализация не покрывает"], "approved_by": "human:analyst"}
```

Уровни: `semantic` (вердикт ИИ в глобальном контексте) < `algorithmic` (лог, предикат, граф) < `formal` (доказательство). Вид доказательства определяется записью: `proof` — formal, `semantic` — semantic, остальное — algorithmic. Семантический вердикт: `semantic: {judge, executor, context_sha256, verdict: holds|violated|unclear, confidence}`; судья не может быть исполнителем, `unclear`, `violated` и уверенность ниже порога не засчитываются.

Матрица `trace --md` показывает у каждого требования уровень и что не покрыто: ✓ значит «закрыто в пределах формализации», а не «проверено вообще» — как правило Meta не писать «verified» без оговорок.

В примере `mini` запись формализации нашла молчаливый выбор в нашем же коде: «не менее 3 повторов» было реализовано как 3 попытки всего (2 повтора). Исправлено, а `sabotage` после этого показал, что доказательство проверяло факт загрузки, а не число повторов, — тоже исправлено. Разбор — [references/requirements-to-invariants-gap.md](../../references/requirements-to-invariants-gap.md).

## Граф утверждений и ожидаемые данные

Эссе автора GRACE (декабрь 2026): требование расщепляется на граф связанных утверждений; для каждого ИИ формулирует, какие данные должны наблюдаться, если оно выполнено, и выбирает, проверять тестом или ревью. Поле `claims` в формализации:

```json
{"id": "C2", "text": "Повторов разрешено не меньше трёх при любом UPLOAD_RETRIES", "check": "test",
 "why_check": "проверяется данными прогона с конфигом ниже порога", "depends_on": [],
 "expect": [{"match": {"event": "UPL.DONE", "detail.configured": {"lt": 3}, "detail.retries_allowed": {"gte": 3}}},
            {"none": {"event": {"in": ["UPL.DONE", "UPL.FAIL"]}, "detail.retries_allowed": {"lt": 3}}}]}
```

`check`: `test`, `inline` (закрываются ожидаемыми данными `expect`, которые `trace` сверяет с логом сам), `review` (точечный семантический вердикт с `claims: ["Cn"]`), `proof` (вердикт доказательства с `claims`). Требование закрыто, когда закрыты все утверждения; невыполненная зависимость открывает зависящее. Если граф есть, `trace` не верит уровню записи и полю `evidence`, которые код ставит сам себе: проверяются данные. `trace --md` и `brief` печатают меру формализуемости — долю утверждений без ревью, всего и отдельно по силе требования (`must`, `should`, `may`): важно, какая доля формализована, а не только сколько. Находки: `claim_open`, `claim_no_expect`, `bad_expect`, `claim_dep_unknown`, `claim_cycle`, `review_claim_wide`, `check_unjustified`. Разбор — [references/requirements-claim-graph.md](../../references/requirements-claim-graph.md).

Сценарий `run_mini.py` теперь гоняет два случая: сбой с успешным повтором и недоступное хранилище с исчерпанием попыток, — так закрыта известная проблема KI-0002 (ветка `UPL.FAIL` не проходилась).

## Проверка

```bash
python3 -m unittest discover -s tests -t .     # 193 теста
python3 grace7.py --root examples/mini lint --profile strict
python3 grace7.py --root examples/mini trace --log examples/mini/logs/run.jsonl
python3 grace7.py --root examples/mini sabotage --scenario "python3 $PWD/examples/run_mini.py {root}"
python3 grace7.py --root ../../registry/examples/mini isolation
python3 grace7.py --root examples/mini gate --log examples/mini/logs/run.jsonl --scenario "python3 $PWD/examples/run_mini.py {root}"
python3 grace7.py --root examples/mini brief --log examples/mini/logs/run.jsonl --check
python3 grace7.py --root examples/mini agents-md --check
python3 grace7.py --root examples/mini log-check examples/mini/logs/run.jsonl
```

Каждый тест с посаженным дефектом (лишняя зависимость, дубль `id`, битый XML, устаревшая проекция, доказательство без `human`, необъявленное событие, плоская строка лога, экспорт без определения, неэмитируемый код события, потерянное мелкое требование, ссылка на отменённое требование) обязан покраснеть, чистый пример — остаться зелёным.
