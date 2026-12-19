<p align="center">
  <strong>Русский</strong> · <a href="./README_EN.md">English</a>
</p>

# Vector Grace

[![Ecosystem: Vector](https://img.shields.io/badge/Ecosystem-Vector-blue.svg)](https://osmosy.github.io/)

![Vector Grace](assets/logo.png)

**GRACE (Graph-RAG Anchored Code Engineering)** — методология навигации LLM-агентов по кодовой базе через контракты, семантическую разметку и граф знаний. Собрано по крупицам в Telegram-канале «AI Projects» Владимира Иванова.

> **Статус.** Это неофициальная подборка по публичным постам автора GRACE. Автор в этом репозитории не участвует и прямо заявляет, что не ведёт никаких открытых GitHub-проектов с GRACE. Навыки `skills/grace/*` происходят от общественной реализации [osovv/grace-marketplace](https://github.com/osovv/grace-marketplace) (MIT, автор osovv) — см. [NOTICE.md](NOTICE.md). Лицензия этого репозитория относится к подборке, а не к методике.
>
> **Актуальность.** Действующая версия у автора — GRACE 7 (конец 2026). Разметка функций и блоков `START_BLOCK`/`END_BLOCK`, `knowledge-graph.xml` и плоские логи из ранних материалов и навыков устарели и оставлены как legacy-профиль для малых моделей и моделей с окном 4K. Что устарело и чем заменено — [references/grace-evolution-and-deprecations.md](references/grace-evolution-and-deprecations.md). У каждого нового справочного файла есть строка «Актуально на»: полгода для ИИ — вечность.

## Что внутри

| Файл | Содержание |
|------|-----------|
| `SKILL.md` | Ядро GRACE — workflow, PCAM, Controller/Worker, профили; что действует в GRACE 7 и что ушло в legacy |
| `references/grace-evolution-and-deprecations.md` | **Начинать отсюда.** Хронология 1.x → 2.0 → 7, таблица устаревшего (что, почему, чем заменено, когда старое ещё оправдано), миграция legacy-проекта |
| `references/grace-log-envelope.md` | JSON-конверт логов: схема, классификаторы, Pandas/SQLite «одним движением», ECS/OTel, компромисс про «секретный язык» агентов |
| `references/analytics-process-prototypes.md` | Аналитика с ИИ через прототипы: пять шагов, раунд возражений агента, «не читать, а смотреть», почему вернулся Agile |
| `references/brainstorm-and-rubrics.md` | Мозговой штурм и рубрики: что сказал автор (пост 2026, статьи июля и сентября 2025), вопросы для обсуждения, RaR-категории, приёмы против шума и смещения, закон Гудхарта, вопросы к автору |
| `tools/rubric/` | Рубрика для штурма: заморозка до вариантов, задания судье в разном порядке, подсчёт кодом, калибровочный вариант, коллапс человеком, библиотека битых идей (`python3 tools/rubric/rubric.py lint\|freeze\|plan\|score\|collapse`), 23 теста |
| `references/requirements-claim-graph.md` | Граф утверждений: требование → связанные утверждения → ожидаемые данные или точечное ревью; `trace` сверяет лог с ожиданиями сам; мера формализуемости |
| `references/requirements-to-invariants-gap.md` | Разрыв «требование → инвариант»: эссе автора об уроках символьного ИИ, code-proof у Meta; формализация как записанный выбор человека, уровни проверки, семантический вердикт |
| `experiments/semantic-judge/` | Порог семантического судьи из замера на подделках, а не константой: ложное принятие, ложный отказ, верхняя граница 95% |
| `experiments/requirements-bridge/` | Мера неоднозначности требования: расхождение независимых формализаций на общей таблице сценариев («отклонять просроченные заявки» — 6 из 11) и минимальные пары, одинаковые по замыслу, — метод, которым нашли три бага в грамматике Rattle |
| `references/forge-governance-layer.md` | Forge (из обсуждения эссе): слой контроля над агентами; что подтвердилось в коде и что нет; ADR в шапке, `human:`/`agent:` в одобрениях, объявленное доверие формального вердикта, субстрат, `gate`, `brief` |
| `references/rattle-formal-verification.md` | Rattle (Anthropic) и формальная верификация: эссе автора, сверенное с репозиторием Rattle; как Rattle и GRACE делят работу; что взято в GRACE |
| `references/grace-threat-model.md` | Модель угроз GRACE 7: что доверенное, что нет, что гарантирует зелёный набор проверок, известные дыры |
| `skills/grace/grace-red-team/` | Аудитор после сборки: ищет, где шапка, доказательство или отчёт обещают больше, чем делает код; пишет `docs/known-issues.md` |
| `references/chinese-models-and-small-requirements.md` | Дополнение автора: китайские модели сбиваются с правил разметки и логов, DeepSeek теряет мелкие требования; профиль для DeepSeek/GLM/Qwen, трассировка требование → модуль → доказательство |
| `experiments/markup-stability/` | Протокол, раннеры и измеритель стабильности разметки и логов по прогонам моделей (среднее и минимум). Замеры 19.12.2026: без линтера DeepSeek v4.1 Flash 1.00/1.00 по всем метрикам, GLM 5.3 Flash — `consistent` 0.80/0.00 и `trace` 0.70/0.50 ([report.md](experiments/markup-stability/report.md)); второй заход с `gate` в цикле — обе модели 1.00/1.00 ([report-lint.md](experiments/markup-stability/report-lint.md)) |
| `tools/grace7/` | Шапка модуля `<module-contract>`, линтер ссылок и строгий профиль (шапка = код), сборка `AGENTS.md` по папкам, проверка конверта логов, трассировка требований, гейт ослабления контракта, саботаж, изоляция чекеров, решения ADR, единый гейт и бриф проекта, формализации требований с уровнями проверки и графом утверждений (`python3 tools/grace7/grace7.py --root <проект> lint [--profile strict]\|agents-md\|log-check\|trace\|formalize\|contract-diff\|sabotage\|isolation\|gate\|brief`), 114 тестов |
| `references/grace-methodology-guide.md` | Полное руководство (~24K); разделы о блочной разметке, графе и логах — legacy |
| `references/agent-project-viability.md` | Pre-check: когда GRACE применим |
| `references/ax-tree-rules.md` | Семантический AX Tree для UI |
| `references/deepseek-math-analysis.md` | GRACE глазами математика (5 принципов, AAG, Belief State) |
| `references/perplexity-metric.md` | Self-Aligned Perplexity как научная метрика |
| `references/grep-all-you-need.md` | PwC: grep > векторный поиск на всех LLM |
| `references/latent-reasoning-foundation.md` | Wang (2026): LLM Reasoning Is Latent + Berdoz et al. (ICML 2026): Reasoning Structure — теоретическое основание GRACE |
| `references/hidden-training-formats.md` | Скрытые форматы обучения LLM |
| `references/html-docs-for-ai-agents.md` | HTML-документация для AI-агентов — почему HTML побеждает Markdown (эссе Владимира Иванова) |
| `references/fastcontext-slm-explorer.md` | FastContext от Microsoft — SLM для поиска в кодовых базах, отделение exploration от solving (эссе Владимира Иванова) |
| `references/prompt-engineering-gpt55-outcome-first.md` | Промпт-инжиниринг для GPT-5.5 — outcome-first подход, personality, retrieval budget, валидация (разбор Пименова) |
| `references/comfyui-dit-artifact-cleanup.md` | ComfyUI DiT artifact cleanup |
| `references/indra-ocr-cpu.md` | Indra OCR (1M параметров, ONNX, без GPU): проверено на нашем слайде 154 — 404 мс/страница и все 18 чисел, но четыре с дефектом формата; где годится, а где нет, и лицензионное ограничение весов |
| `references/graphiti-temporal-memory.md` | Graphiti как темпоральная память агента: разбор мастер-класса с проверкой по коду — облачные клиенты и телеметрия по умолчанию, поиск без временного фильтра, 13 инструментов MCP, грабли установки (нет версии 0.31.0 на PyPI, httpx, Python ≥3.12 для FalkorDB Lite) |

### Тестирование, надёжность и диагностика агентов

| Файл | Содержание |
|------|-----------|
| `references/kun-chen-tdd-and-ground-truth.md` | ProgramBench: forced TDD против свободного подхода (192 парные задачи, pass 52.4 → 48.8 %, стоимость +55 %, входные токены +112 %) и переход агентов на ground truth вместо тестов |
| `references/unit-test-only-reward-degradation.md` | PreciseCoder: unit-test-only GRPO учит править больше (3.94 → 8.28 строки) и галлюцинировать баги в корректном коде (no-op 30.8 → 20.5 %) |
| `references/rl-training-semantic-signals.md` | На какой сигнал реально обучены кодирующие модели: MiMo-V2.6, GLM-5, DeepSeek DSec — reward hacking как отдельная инженерия, рубрики критика поверх тестов, обнуление подтверждённых хак-наград |
| `references/ebt-evidence-based-testing.md` | Доказательное тестирование из life-critical стандартов: DO-178C (71 цель уровня A, 30 with independence; трассируемость к требованиям), IEC 62304, Common Criteria EAL, формальные методы от Floyd и Hoare до B-метода и Météor |
| `references/requirements-registry-rfc-culture.md` | Реестр требований в культуре RFC (RFC 1 Крокера 1969, RFC 2119/8174, неизменяемость и граф Obsoletes/Updates, редактор как институт) — что это даёт новому GRACE: реестр как источник истины, спек как кэш, дрейф как изменение без ребра в графе, обязательный defeater у записи доказательства, приёмка = перезапуск чекера |
| `references/semantic-invariants-soft-logic.md` | Семантические инварианты и вероятностная логика: PSL/MLN как существующая рамка, отличие при LLM-извлечении атомов, инвариант как замкнутость по переходам (а не аналитичность), протокол замера ложных приёмок и отклонений, разделение «условность в промпте» и «проверка после», что из life-critical реально взято (независимость + запись следа) |
| `references/sft-code-training-and-module-contracts.md` | Классический SFT кодирующих моделей (Code Llama, self-instruct: тесты как фильтр датасета) и сдвиг к контрактам на модуль вместо контрактов на функцию |
| `references/spec-has-no-status-in-context.md` | «У него ВСЁ ТЕКСТ»: наблюдение автора GRACE о том, что ТЗ в контексте модели не имеет статуса — разбор на нашем реестре (39 обещаний, 316 переходов): пять обязательств были «доказаны» черновиками агентов, потому что статус не был записан машинно; где статус живёт на самом деле (kind, предикат с sha256, defeater) и почему «старые практики на помойку» — только про адрес, а не про необходимость |
| `references/kpi-inside-methodology.md` | KPI внутри методики: кейсы, A/B и требование вместо бенчмарка — три разных акта проверки, замер шума на 26 прогонах (Жаккар 0,41–0,69; позиционный эффект не обнаружен при MDE r = 0,15/0,19), KPI тотальной увязки как вентиль с кодом выхода, и главная опасность — 100 % можно выполнить и соврать (пять обязательств, зелёных из-за чисел в черновиках агентов); полка навыков как измерение: 1000 SKILL.md, 377 с кодом, 17 с файлами тестов |
| `references/grace-tests-as-logs-and-evidence.md` | Тесты как наполнение логов и доказательства по пунктам спеки (бремя доказательства, evidence-ассерт в журнале, невыдумываемость доказательства) |
| `references/two-proofs-and-the-kernel.md` | Эссе автора: два доказательства в GRACE (запись в логе с вердиктом модели против записи с `sha256` предиката и перезапуском), к какому из них буквально относится ссылка на Lean, почему гарантия держится на независимости ревьюера, а не на графе, и семь измеримых утечек с порядком закрытия |
| `references/duty-officer-control-loop.md` | Эссе Михаила Малышева (@tsingular) с дополнениями автора GRACE: «Цифровой дежурный» как контур управления на P&ID, JSON-LD и Lean 4 — четыре вопроса кибернетики до кода (наблюдаемость, управляемость, устойчивость, подотчётность), три принципа как три разных полномочия, десять отказов контура (тишина вместо нормы, паспорт вне правил, доказательство о модели вместо системы, неполный запрет `sorry` и другие) и десять пунктов v5 |
| `references/agentic-e2e-vs-scripted-tests.md` | Скриптовые E2E против агентского тестирования через MCP как пользователя; баланс алгоритмических и агентских проверок |
| `references/diagnostics-over-tests-dirty-data.md` | Диагностика важнее ритуалов: грязные данные, фантомные записи и выпадения на JOIN (шесть зелёных тестов при повреждённом выходе), LDD — критерии надёжности как часть контекста |
| `references/anthropic-code-review-pipeline.md` | Конвейер ревью Anthropic при агентском коде: Find → Verify → Rank → Post, риск-классы человеческого одобрения, очередь слияния против актуального main, «инцидент → тест проверяющего агента»; отдельно — что подтверждено документацией, а что только пересказами, и где промо сглаживает факты |
| `references/agent-tests-do-not-change-outcomes.md` | SWE-bench Verified, 6 моделей: объём самотестов не меняет исход (все p > 0.05; DeepSeek −20 решённых при 376 убранных тестах, p = 0.435), меняет стоимость (input −49 % у Kimi); разбор расхождений с эссе про «отключение тестов» |
| `references/building-to-the-test.md` | Microsoft: 222 Playwright-теста, Copilot CLI, 18 прогонов — без оракула неполная, но честная библиотека, с оракулом score 222/222 при мёртвой библиотеке; авторы прямо отделяют это от reward hacking; приём no-op ablation |
| `references/tdflow-human-vs-llm-tests.md` | TDFlow (EACL 2026): 94.3 % с человеческими тестами против 68.0 % с самотестами, но 93.3 % при BTR = 0 — авторство не важно, если тест корректен; BTR требует gold-патча и в проде недоступен |
| `references/tddev-acceptance-oracle-closed-loop.md` | TDDev (20 веб-приложений): TDD +15.5…23.7 п.п. у Sonnet, отрицательная экономика у Qwen (−2.36 п.п./Mtoken); оракул замкнут на acceptance-критерии; в статье нет чисел «34–48 %» и «25×» из пересказа |
| `experiments/` | Воспроизводимые прогоны к разборам: `phantom-join/` (журнал + критерии + оценка в трёх состояниях), `model-probe/` (как модель пишет модуль сама). Запуск: `bash experiments/run_all.sh` |
| `registry/` | Гейт реестра требований в коде: спаны по байтовым смещениям, три класса дрейфа, перезапуск чекеров, замер предикатов на посаженных дефектах (`python3 registry/grace.py --root <проект> parse\|coverage\|drift\|replay\|measure`). Рабочий пример — `registry/examples/mini/`, тесты — 46 шт. |
| `PLAN-grace8-kernel.md` | План следующей версии ядра: семь пунктов (наблюдение в записи, инвалидация по `code_hash`, `kind=refute`, coverage требований с трендом, `boundary`-инварианты, замер ревьюера на подделках, `selfcheck` статьи) — каждый с командой приёмки, ожидаемым кодом выхода и посаженным дефектом, который обязан покрасить проверку |
| `skills/grace/grace-diagnostics/SKILL.md` | Навык: диагностика в первую очередь — критерии надёжности в журнале, три состояния вердикта, evidence по пунктам спеки (остальные навыки — в `skills/`) |
| `skills/grace/grace-hypothesis-scan/SKILL.md` | Навык: сканирование гипотез до фиксации требований — суперпозиция вариантов, инъекция критериев аналитиком, коллапс с основанием, список отвергнутых альтернатив |

## Проверка перед слиянием

CI в репозитории нет. Полная проверка — `scripts/check_all.sh`: тесты `registry/`, `tools/grace7`, `tools/rubric`, все эксперименты и `gate` на примере с обязательными `trace` и `sabotage`. Включить как git-хук: `git config core.hooksPath .githooks`.

Чтобы получить CI на GitHub Actions, добавьте через браузер файл `.github/workflows/check.yml` (у агентов этого репозитория нет права создавать workflow):

```yaml
name: check
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12"}
      - run: bash scripts/check_all.sh
```

## Ключевые принципы

1. **Примат замысла** — цель и отбраковка идей за человеком; требования уточняются на прототипах, а не на бумаге
2. **Контракт в шапке модуля** — стандартный XML, модуль до ~800 строк; разметка функций и блоков — только legacy-профиль
3. **Проекции вместо графа** — граф не хранится файлом, линтер проверяет ссылки, агент получает `AGENTS.md` своей папки
4. **Grep-first** — векторный поиск проигрывает grep (PwC, 2026)
5. **Наблюдаемость** — JSON-конверт логов с классификаторами; доказательство в логе с полем для независимой проверки
6. **Смотреть, а не читать** — приёмка через визуализацию и скрытый UI аналитика

## Основание

- Автор методики: Владимир Иванов (Telegram-канал «AI Projects»); в этом репозитории не участвует
- GRACE 7 (конец 2026): XML-шапка модуля, проекции `AGENTS.md` по папкам, JSON-конверт логов, процесс аналитики через прототипы
- GRACE 2.0 (май 2026, устарело частично): Doxygen для Python, Wenyan-prompting, GREP-hints
- Исследования: ETH Zurich (AGENTS.md −3%) — о контекстных файлах проекта в корне; к `AGENTS.md`, собранным из шапок кода по папкам, напрямую не относится (см. evolution). PwC — grep > vector
