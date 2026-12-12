# rubric: рубрики для мозгового штурма

> Реализация репозитория vector-grace, а не техника автора GRACE: детали своих приёмов автор показывает только на обучении. Категории и веса критериев взяты из Rubrics as Rewards (Scale AI, [arXiv:2507.17746](https://arxiv.org/abs/2507.17746)). Обоснование и вопросы для обсуждения — [references/brainstorm-and-rubrics.md](../../references/brainstorm-and-rubrics.md).

Модель инструмент не вызывает: `plan` готовит задания для любой LLM, `score` читает её ответы, `collapse` записывает решение человека. Зависимостей нет (stdlib, Python 3.10+). Коды выхода: `0` чисто, `1` блокирующие находки, `2` плохой вход.

## Цикл

```bash
R=tools/rubric/rubric.py; D=tools/rubric/examples/notify
python3 $R lint   $D/rubric.json $D/variants.json          # до оценки: шкала описана, есть калибровка
python3 $R import-pitfalls $D/rubric.json tools/rubric/pitfalls-seed.jsonl BI-OWN-APP   # битые идеи → pitfall, только до freeze
python3 $R freeze $D/rubric.json                            # frozen_at + хэш: рубрика написана до вариантов
python3 $R plan   $D/rubric.json $D/variants.json --passes 2 --out $D/tasks.jsonl
#   → отдать prompt каждого задания судье (не той модели, что писала варианты), ответы сложить в judgments.jsonl
python3 $R score  $D/rubric.json $D/variants.json $D/judgments.jsonl --tasks $D/tasks.jsonl --md $D/report.md
python3 $R collapse $D/rubric.json $D/variants.json $D/judgments.jsonl \
        --choose V-TG --by "аналитик" --reason "…почему именно этот…" --out $D/collapse.json
```

## Форматы

**Рубрика** (`rubric.json`): `id`, `goal`, `scale` (по умолчанию 0..2), `frozen_at`, `criteria[]`. У критерия `id`, `category` (`essential` | `important` | `optional` | `pitfall`), `weight`, `text` и `levels` — описание **каждого** балла шкалы. Веса по RaR: essential 5, important 3–4, optional 1–2, pitfall −1…−2 (отклонение — предупреждение, неверный знак — ошибка). Для pitfall балл — степень нарушения.

**Варианты** (`variants.json`): `id`, `title`, `summary`, необязательные `author` (какая модель предложила), `created_at` и `calibration` (`bad` | `good`). Хотя бы один вариант с `calibration: "bad"` обязателен. Судья не видит ни `calibration`, ни `author`: `plan` их вырезает.

**Оценки** (`judgments.jsonl`): по строке на (проход, вариант, критерий): `pass`, `variant`, `criterion`, `score`, `reason`, `judge`, `rubric_sha256`.

## Что проверяется механически

| Находка | Уровень | Смысл |
|---|---|---|
| `levels_missing` | BLOCK | у балла нет описания — шкала поплывёт между вариантами |
| `bad_weight_sign` | BLOCK | у pitfall вес должен быть отрицательным, у остальных положительным |
| `no_calibration` | BLOCK | нет заведомо плохого варианта, рубрику нечем проверить |
| `rubric_after_variants` | WARN | вариант создан раньше, чем рубрика заморожена: риск подогнать критерии под фаворита |
| `rubric_changed_after_judging` | BLOCK | хэш рубрики в оценках не совпадает с текущим |
| `missing_judgment`, `duplicate_judgment`, `bad_score` | BLOCK | матрица оценок неполна или испорчена |
| `rubric_noisy` | BLOCK | доля ячеек, где проходы расходятся больше чем на полшкалы, выше `--max-unstable` (20%) |
| `position_bias` | WARN | средний итог на первых позициях отличается от последних больше чем на `--bias-warn` (0.15) |
| `rubric_broken` | BLOCK | плохой калибровочный вариант не отсечён и не проиграл (или хороший отсечён) |
| `self_judging` | WARN | судья оценивает вариант, который сам предложил |
| `knockout_disputed` | WARN | отсечение по essential есть не во всех проходах |
| `chosen_knocked_out` | BLOCK | при коллапсе выбран отсечённый вариант без `--override` с основанием |
| `not_top_ranked` | WARN | выбран не первый по рубрике — допустимо, если основание это объясняет |

Итог варианта считается кодом, как в явной агрегации RaR: сумма `вес × доля балла` по положительным критериям плюс штрафы pitfall, делённая на сумму положительных весов. Отсечение — балл 0 хотя бы по одному essential во всех проходах.

`collapse` требует человека (`--by`) и основание не короче одного предложения, не даёт выбрать калибровочный вариант, пишет список отвергнутых с причиной и черновики требований из essential/important-критериев (`req_candidates`) — их дальше вносят в `registry/` через `add-req` со спаном источника.

## Библиотека битых идей

`pitfalls-seed.jsonl` — формат и восемь стартовых записей: `id`, `idea` (как идея звучит у заказчика), `why` (почему битая), `pitfall` (текст критерия), `levels`. **Записи — общие примеры этого репозитория, а не опыт автора GRACE.** Ценность библиотеки — в записях из ваших проектов: каждая отвергнутая при коллапсе идея с причиной — кандидат в библиотеку. `import-pitfalls` добавляет выбранные записи в рубрику как pitfall-критерии и отказывается работать после `freeze`.

## Пример

`examples/notify/` — рубрика «уведомления о статусе заказа», пять вариантов (один калибровочный), два прохода в разном порядке. **Оценки синтетические**, сгенерированы для демонстрации, а не получены от модели. Результат — `report.md`, решение — `collapse.json` (выбран второй по рубрике вариант с основанием).

## Тесты

```bash
python3 -m unittest discover -s tests -t .     # 23 теста
```
