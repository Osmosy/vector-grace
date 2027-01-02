#!/usr/bin/env python3
"""grace7 — шапки модулей, проекции графа в AGENTS.md по папкам, проверка JSON-конверта логов.

Это реализация репозитория vector-grace, а не код автора GRACE. Она воплощает три
тезиса из его поста о GRACE 7 (декабрь 2026) так, как мы их поняли:

1. Контракт живёт только в шапке модуля, в стандартном XML.
2. Граф приложения не материализуется файлом: линтер проверяет, что все логические
   ссылки в шапках разрешаются, а агенты получают проекции — AGENTS.md в каждой папке
   с модулями, синтезированный из шапок.
3. Лог — JSONL-конверт с классификаторами, а не плоские строки.

Дополнение автора (декабрь 2026): китайские модели чаще сбиваются с правил
документирования и логирования, а DeepSeek теряет мелкие требования и не видит
этого, пока не запущен чекер. Отсюда профиль `--profile strict` (шапка обязана
совпадать с кодом) и команда `trace` (требование → модуль → доказательство в логе).

Уроки Rattle (Anthropic, декабрь 2026): генератору доверия нет, доверие — проверяющему.
Отсюда `<assumes>` в шапке и раздел допущений в `trace` (аналог аксиом в вердикте Rattle),
`--build` против устаревших доказательств, `contract-diff` против ослабления контракта
ради зелёного, `sabotage` против слишком слабых доказательств и `isolation`: чекеры
не импортируют проверяемый код.

Уроки Forge (обсуждение эссе, декабрь 2026): решения живут в репозитории и в шапке
модуля (`<decision>ADR-NNNN</decision>`); одобряет человек (`human:`), агент — только по
делегированию; формальный вердикт объявляет допущения, доверенную базу и непокрытые
границы; доказательство несёт субстрат (`--min-substrate`); `gate` — один код выхода
для слияния; `brief` — проект брифует сам себя в корневом AGENTS.md.

Разрыв «требование → инвариант» (эссе автора GRACE, декабрь 2026): формализация —
это абдукция и выбор модели, а не перевод. Поэтому выбор записывается: на каждое
требование `docs/formalizations/REQ-NNNN.json` с найденными неоднозначностями, выбранными
прочтениями, одобрением человека и уровнем проверки (`semantic` < `algorithmic` < `formal`).
`trace` засчитывает только доказательства нужного уровня и блокирует формализацию,
устаревшую относительно текста требования; семантический вердикт ИИ — отдельный вид
доказательства со своим судьёй и пакетом контекста.

Граф утверждений (эссе автора GRACE, декабрь 2026): требование расщепляется на
связанные утверждения (`claims`), у каждого свой способ проверки — тест, проверка в
коде, точечное ревью или доказательство — и, для тестов и проверок в коде, ожидаемые
данные (`expect`): декларативное условие над логом прогона. `trace` сверяет лог с
ожиданиями сам и не верит тому, что код написал о себе; требование закрыто, когда
закрыты все утверждения и их зависимости. Доля утверждений без ревью — мера формализуемости.

Семантический вердикт (по ревью Гермеса, декабрь 2026): засчитывается только из отдельного
лога ревью (`--review-log`), а не из лога прогона, который пишет код исполнителя; судья
обязан быть в реестре `docs/judges.json`, внесённом человеком, с порогом уверенности,
измеренным на подделках (`experiments/semantic-judge`), а не константой.

Лог как база (посты автора GRACE, декабрь 2026): лог, код и требования — одна связанная
база. Отсюда ссылки лога на требования и утверждения сверяются с реестром, `seq` ведётся
отдельно по каждому процессу (`proc`), потеря записей видна (`log_gap`, `run_end`), и на
неполном логе утверждения `none` не закрываются. Команда `db` собирает всё это в SQLite.
Метрика — расчёт по логу: `trend` строит ряд по снимкам состояния и сверяет с порогом из
формализации. Один прогон такое требование закрыть не может, поэтому `trace` пишет допущение.

Зависимостей нет: только stdlib, Python 3.10+.

Коды выхода: 0 чисто (предупреждения допустимы), 1 блокирующие находки,
2 плохой вход, 3 запускать нельзя (gate: обязательный шаг пропущен).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Команды ниже и внешний API: эти имена используют tools/workplan, experiments и тесты.
from grace7_lib import rollup as rollup_mod  # noqa: E402
from grace7_lib import trend as trend_mod  # noqa: E402
from grace7_lib import acceptance as acceptance_mod  # noqa: E402
from grace7_lib import passport as passport_mod  # noqa: E402
from grace7_lib.claims import _get, claim_findings, expect_holds, match_record  # noqa: E402
from grace7_lib.contract import contract_diff, load_approvals, materialize_ref  # noqa: E402
from grace7_lib.core import (  # noqa: E402
    AGENT_RE, DEAD_STATUSES, EXIT_BAD_INPUT, EXIT_BLOCK, EXIT_CANNOT_RUN, EXIT_OK, Finding, HUMAN_RE,
    LIVE_STATUSES, OBLIGATION_KINDS, SUBSTRATES, _short, resolve_input, text_sha256,
)
from grace7_lib.faults import collect, compare, mutants, summary  # noqa: E402
from grace7_lib.gates import BRIEF_BEGIN, GATE_STEPS, brief, gate, render_brief  # noqa: E402
from grace7_lib.headers import body_checks, lint, scan  # noqa: E402
from grace7_lib.judges import judge_findings  # noqa: E402
from grace7_lib.logs import check_log, iter_log, log_losses, loss_findings, read_log  # noqa: E402
from grace7_lib.probes import comment_markers, formalize_skeleton, isolation, sabotage  # noqa: E402
from grace7_lib.projections import BEGIN, agents_md  # noqa: E402
from grace7_lib.quality import check_quality  # noqa: E402
from grace7_lib.registry import TIERS, formalization_findings, load_formalizations, load_registry  # noqa: E402
from grace7_lib.tracing import (  # noqa: E402
    assumptions, check_trends, formalizability, formalizability_line, kpi_append, kpi_row, live_trends,
    render_trace_md, trace,
)


def report(findings: list[Finding], as_json: bool, extra: dict | None = None, summary: str | None = None) -> int:
    blocks = [f for f in findings if f.severity == "BLOCK"]
    if as_json:
        payload = {"blocking": len(blocks), "warnings": len(findings) - len(blocks),
                   "findings": [f.as_dict() for f in findings]}
        if extra:
            payload.update(extra)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"{f.severity:5} {f.code:24} {f.where}: {f.message}")
        if extra:
            for k, v in extra.items():
                print(f"{k}: {v}")
        print(f"итог: {summary}" if summary else f"итог: блокирующих {len(blocks)}, предупреждений {len(findings) - len(blocks)}")
    return EXIT_BLOCK if blocks else EXIT_OK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="grace7", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".", help="корень проекта")
    ap.add_argument("--json", action="store_true", help="машинный вывод")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("headers", help="шапки модулей в JSON")
    p = sub.add_parser("lint", help="проверка логических ссылок в шапках")
    p.add_argument("--max-lines", type=int, default=800)
    p.add_argument("--require-header", action="store_true", help="файл без шапки — блокирующая находка")
    p.add_argument("--profile", choices=["default", "strict"], default="default",
                   help="strict — для китайских моделей: расхождение шапки с кодом, файл без шапки и длинный модуль блокируют")
    p = sub.add_parser("agents-md", help="собрать проекции AGENTS.md по папкам")
    p.add_argument("--name", default="AGENTS.md")
    p.add_argument("--check", action="store_true", help="только проверить актуальность, ничего не писать")
    p.add_argument("--compact", action="store_true", help="файлы больше порога собрать по строке на модуль; режим запоминается в самом файле")
    p = sub.add_parser("trace", help="требование → модуль → доказательство в логе")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl", help="реестр требований (относительно --root)")
    p.add_argument("--log", action="append", default=[], help="JSONL-лог прогона; можно несколько")
    p.add_argument("--md", help="записать матрицу трассировки в Markdown")
    p.add_argument("--kpi", help="дописать долю закрытых требований в историю JSONL (относительно --root)")
    p.add_argument("--build", help="засчитывать только доказательства этой сборки (поле build в логе)")
    p.add_argument("--min-substrate", choices=list(SUBSTRATES), help="засчитывать доказательства не слабее этого субстрата")
    p.add_argument("--require-formalization", action="store_true", help="требование без docs/formalizations/REQ-….json — блок")
    p.add_argument("--min-confidence", type=float, default=0.0,
                   help="общий нижний порог уверенности поверх порога судьи из docs/judges.json")
    p.add_argument("--review-log", action="append", default=[],
                   help="лог ревью с семантическими вердиктами; только отсюда вердикты засчитываются")
    p = sub.add_parser("formalize", help="заготовка формализации требования для человека")
    p.add_argument("req"); p.add_argument("--tier", choices=list(TIERS), required=True)
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--choices-from", help="JSON-список {question, options} — например, из experiments/requirements-bridge")
    p = sub.add_parser("contract-diff", help="ослабление контракта относительно базы")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--base-ref", help="git-ревизия базы, например origin/main")
    g.add_argument("--base-dir", help="каталог с базовой версией проекта")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--approvals", default="docs/approvals.jsonl", help="одобрения человека (относительно --root)")
    p.add_argument("--delegations", default="docs/delegations.jsonl", help="делегирования human → agent")
    p.add_argument("--approvers", help="JSON {human:id: [e-mail]} — сверять автора строки одобрения по git blame")
    p = sub.add_parser("sabotage", help="удалить строки с маркерами REQ и проверить, что trace краснеет")
    p.add_argument("--scenario", required=True, help="команда прогона; {root} — путь к копии проекта")
    p.add_argument("--log", default="logs/run.jsonl", help="куда сценарий пишет лог (относительно корня)")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--timeout", type=int, default=120)
    p = sub.add_parser("faults", help="внести в код по одной ошибке и сравнить, кто поймал: тесты, доказательства или никто")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--log", default="logs/run.jsonl", help="лог, который пишет сценарий (относительно корня копии)")
    p.add_argument("--scenario", help="команда прогона; {root} — путь к копии проекта, он же в GRACE_ROOT")
    p.add_argument("--tests", help="команда тестов; {root} и GRACE_ROOT — как у сценария")
    p.add_argument("--exclude", action="append", default=[], help="файл, который не портить (относительно --root)")
    p.add_argument("--skip-call", action="append", default=[], help="имя функции записи в лог; по умолчанию emit")
    p.add_argument("--sample", type=int, help="случайная выборка вместо всех ошибок")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--timeout", type=int, default=20)
    p.add_argument("--list", action="store_true", help="только перечислить ошибки, ничего не запускать")
    p = sub.add_parser("acceptance-sheet", help="лист приёмки: короткие вопросы человеку о том, чего машина проверить не может")
    p.add_argument("--build", required=True, help="сборка, которую принимают; так же назовётся файл")
    p.add_argument("--out", help="куда писать; по умолчанию docs/acceptance/<сборка>.md")
    p.add_argument("--from", dest="previous", help="прошлый принятый лист: «да» на неизменившиеся вопросы переносятся, кроме итогов")
    q = sub.add_parser("acceptance-check", help="можно ли выпускать: проверено и принято человеком")
    q.add_argument("sheet", help="заполненный лист")
    q.add_argument("--approvers", help='JSON {"human:имя": ["почта"]}: автор строк по git blame обязан совпасть')
    for x in (p, q):
        x.add_argument("--log", action="append", default=[], required=True, help="лог прогона, который смотрит человек")
        x.add_argument("--review-log", action="append", default=[], help="лог ревью с семантическими вердиктами")
        x.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p = sub.add_parser("isolation", help="чекеры не импортируют проверяемый код")
    p.add_argument("--checkers", default="checkers")
    p.add_argument("--src", default="src")
    p = sub.add_parser("gate", help="все гейты одной командой: один код выхода для слияния")
    p.add_argument("--profile", choices=["default", "strict"], default="strict")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--log", action="append", default=[])
    p.add_argument("--review-log", action="append", default=[],
                   help="лог ревью: семантические вердикты судьи (в логе прогона не засчитываются)")
    p.add_argument("--build"); p.add_argument("--min-substrate", choices=list(SUBSTRATES))
    p.add_argument("--base-ref"); p.add_argument("--scenario"); p.add_argument("--scenario-log", default="logs/run.jsonl")
    p.add_argument("--checkers", default="checkers"); p.add_argument("--src", default="src")
    p.add_argument("--approvals", default="docs/approvals.jsonl"); p.add_argument("--delegations", default="docs/delegations.jsonl")
    p.add_argument("--approvers")
    p.add_argument("--require", default=None,
                   help=f"обязательные шаги через запятую ({', '.join(GATE_STEPS)}); пропуск — код выхода 3. По умолчанию trace, '' — ничего; "
                        f"если есть {passport_mod.PASSPORT_REL}, шаги его уровня обязательны всегда")
    p = sub.add_parser("claims", help="качество утверждений: ловят ли нарушение, показывают ли итог, есть ли тест")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--log", action="append", default=[], help="лог прогона: видно, не заслоняет ли правильная запись нарушение")
    p.add_argument("--strict", action="store_true", help="пустые поля у обязательных требований — блок (так на полном уровне паспорта)")
    p = sub.add_parser("passport", help="паспорт проекта: подходит ли уровень проверок и не перерос ли его проект")
    p.add_argument("--init", action="store_true", help="создать заготовку docs/project.json")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p = sub.add_parser("brief", help="бриф проекта в корневом AGENTS.md")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--log", action="append", default=[])
    p.add_argument("--name", default="AGENTS.md")
    p.add_argument("--check", action="store_true")
    p = sub.add_parser("log-check", help="проверить JSONL-конверт лога")
    p.add_argument("log", nargs="+", help="JSONL или .gz; файлы одного прогона после ротации передают вместе")
    p.add_argument("--no-headers", action="store_true", help="только формат: не сверять module/event со шапками и req/claims с реестром")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl", help="реестр требований; нет файла — ссылки req не сверяются")
    p = sub.add_parser("trend", help="метрики по логу: порог, рост и тишина в ряду снимков; для запуска по расписанию")
    p.add_argument("--log", action="append", default=[], help="JSONL-лог или .gz за период; можно несколько")
    p.add_argument("--archive", help="свёртка закрытых суток — rollup.jsonl от команды rollup")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--now", help="текущий момент (ISO 8601 или now): молчание до него тоже считается; по расписанию запускать с --now now")
    p.add_argument("--series", action="store_true", help="напечатать ряд по окнам")
    p = sub.add_parser("rollup", help="свернуть закрытые сутки: ряды — в сводку, ошибки и доказательства с цепочками — целиком")
    p.add_argument("--log", action="append", default=[], required=True, help="JSONL-лог или .gz; можно несколько")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--before", required=True, help="свернуть сутки (UTC) раньше этой даты, ГГГГ-ММ-ДД")
    p.add_argument("--dir", required=True, help="каталог архива (относительно --root)")
    p = sub.add_parser("db", help="собрать лог, требования, утверждения и модули в одну базу SQLite")
    p.add_argument("--log", action="append", default=[], help="JSONL-лог прогона; можно несколько")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--table", action="append", default=[], metavar="ИМЯ=ФАЙЛ",
                   help="промежуточные данные прогона (JSONL с proc и cid) — таблица trace_ИМЯ")
    p.add_argument("--out", help="файл базы; без него база живёт в памяти — только вместе с --query")
    p.add_argument("--query", help="имя готового запроса из queries/ или путь к своему .sql")
    a = ap.parse_args(argv)

    root = Path(a.root)
    if not root.is_dir():
        print(f"нет каталога {root}", file=sys.stderr)
        return EXIT_BAD_INPUT
    if a.cmd == "headers":
        modules, findings, _ = scan(root)
        print(json.dumps([{k: v for k, v in m.__dict__.items() if k != "body"} for m in modules], ensure_ascii=False, indent=2))
        return EXIT_BLOCK if any(f.severity == "BLOCK" for f in findings) else EXIT_OK
    if a.cmd == "lint":
        modules, findings = lint(root, a.max_lines, a.require_header, a.profile == "strict")
        return report(findings, a.json, {"modules": len(modules)})
    if a.cmd == "agents-md":
        return report(agents_md(root, a.name, a.check, a.compact), a.json)
    if a.cmd == "trace":
        reg = resolve_input(root, a.registry)
        logs = [resolve_input(root, x) for x in a.log]
        rlogs = [resolve_input(root, x) for x in a.review_log]
        missing = [str(x) for x in [reg, *logs, *rlogs] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        rows, findings = trace(root, reg, logs, a.build, a.min_substrate, a.require_formalization, a.min_confidence, rlogs)
        assumed = assumptions(root, reg, logs)
        if a.md:
            Path(a.md).write_text(render_trace_md(rows, logs, assumed), encoding="utf-8")
        extra = {"requirements": len(rows), "closed": sum(r["state"].startswith("ok") for r in rows), "assumptions": len(assumed)}
        if a.kpi:
            try:
                extra["kpi"] = kpi_append(root / a.kpi, kpi_row(rows, findings, a.build, datetime.now(timezone.utc)))
            except ValueError as e:
                print(f"{a.kpi}: история не читается ({e}) — строка не дописана", file=sys.stderr)
                return EXIT_BAD_INPUT
        return report(findings, a.json, extra)
    if a.cmd == "formalize":
        try:
            out = formalize_skeleton(root, root / a.registry, a.req, a.tier, Path(a.choices_from) if a.choices_from else None)
        except ValueError as e:
            print(str(e), file=sys.stderr)
            return EXIT_BAD_INPUT
        print(f"заготовка: {out}; заполни statement, chosen и by (human:…), not_covered, approved_by")
        return EXIT_OK
    if a.cmd == "contract-diff":
        appr = root / a.approvals
        dels = root / a.delegations
        who = root / a.approvers if a.approvers else None
        if a.base_dir:
            base = Path(a.base_dir)
            if not base.is_dir():
                print(f"нет каталога {base}", file=sys.stderr)
                return EXIT_BAD_INPUT
            return report(contract_diff(base, root, a.registry, appr, dels, who), a.json)
        with tempfile.TemporaryDirectory() as td:
            try:
                base = materialize_ref(root, a.base_ref, Path(td))
            except (subprocess.CalledProcessError, ValueError) as e:
                print(f"не удалось достать {a.base_ref}: {e}", file=sys.stderr)
                return EXIT_BAD_INPUT
            return report(contract_diff(base, root, a.registry, appr, dels, who), a.json)
    if a.cmd == "gate":
        logs = [resolve_input(root, x) for x in a.log]
        rlogs = [resolve_input(root, x) for x in a.review_log]
        try:
            card = passport_mod.load(root)
        except ValueError as e:
            print(f"{passport_mod.PASSPORT_REL}: {e}", file=sys.stderr)
            return EXIT_BAD_INPUT
        named = a.require if a.require is not None else "" if card else "trace"
        required = [s.strip() for s in named.split(",") if s.strip()]
        required += [s for s in passport_mod.REQUIRE.get((card or {}).get("level"), ()) if s not in required]
        unknown = [s for s in required if s not in GATE_STEPS]
        if unknown:
            print(f"неизвестные шаги в --require: {', '.join(unknown)}; есть {', '.join(GATE_STEPS)}", file=sys.stderr)
            return EXIT_BAD_INPUT
        missing = [str(x) for x in [*logs, *rlogs] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        steps, findings = gate(root, a.profile, a.registry, logs, a.build, a.min_substrate, a.base_ref, a.scenario,
                               a.scenario_log, a.checkers, a.src, a.approvals, a.delegations, a.approvers,
                               review_logs=rlogs, passport=card)
        missing_req = [s["step"] for s in steps if s["state"] == "пропущен" and s["step"] in required]
        for s in steps:
            if s["step"] in missing_req:
                s["state"] = "НЕ ЗАПУЩЕН"
                s["note"] += " — шаг обязателен (--require или уровень паспорта)"
        if not a.json:
            for s in steps:
                extra = f" ({s['blocking']} блок., {s['warnings']} пред.)" if "blocking" in s else ""
                print(f"{s['state']:10} {s['step']:22}{extra} {s['note']}")
        summary = (f"НЕ ЗАПУЩЕНЫ обязательные шаги: {', '.join(missing_req)} — код выхода 3"
                   if missing_req else None)
        rc = report(findings, a.json, {"steps": steps, "required_not_run": missing_req} if a.json else None,
                    summary=summary)
        if missing_req:
            # пропуск обязательного шага — не «зелёный»: тишина не равна разрешению
            print(f"обязательные шаги не запущены: {', '.join(missing_req)} — код выхода 3", file=sys.stderr)
            return EXIT_CANNOT_RUN
        return rc
    if a.cmd == "brief":
        logs = [resolve_input(root, x) for x in a.log]
        return report(brief(root, a.registry, logs, a.name, a.check), a.json)
    if a.cmd == "sabotage":
        if not (root / a.registry).is_file():
            print(f"нет реестра {root / a.registry}", file=sys.stderr)
            return EXIT_BAD_INPUT
        results, findings = sabotage(root, a.registry, a.log, a.scenario, a.timeout)
        if not a.json:
            for r in results:
                print(f"{r['verdict']:14} {r['req']:9} {r['where']}: {_short(r['line'], 70)}")
        return report(findings, a.json, {"mutants": len(results), "results": results} if a.json else None)
    if a.cmd == "faults":
        found = collect(root, tuple(a.skip_call) or ("emit",), tuple(a.exclude), a.sample, a.seed)
        if a.list:
            rows = [{k: m[k] for k in ("id", "file", "line", "kind", "before", "after")} for m in found]
            print(json.dumps(rows, ensure_ascii=False, indent=1) if a.json else
                  "\n".join(f"{m['id']} {m['file']}:{m['line']} {m['kind']}: {m['before']} → {m['after']}" for m in rows))
            return EXIT_OK
        if not found or not a.scenario or not a.tests:
            print("faults: " + ("нечего портить: нет кода на Python" if not found else "нужны --scenario и --tests"), file=sys.stderr)
            return EXIT_CANNOT_RUN if not found else EXIT_BAD_INPUT
        rows, findings = compare(root, found, a.registry, a.log, a.scenario, a.tests, a.timeout)
        s = summary(rows)
        if a.json or findings:
            return report(findings, a.json, {"summary": s, "faults": rows})
        for r in rows:
            who = [w for w, k in (("тесты", "tests"), ("trace", "trace"), ("сценарий упал", "smoke")) if r[k]]
            print(f"{r['id']} {r['file']}:{r['line']} {r['kind']}: {r['before']} → {r['after']}  [{', '.join(who) or 'НИКТО'}]")
        return report([], False, s, summary="сравнение, а не гейт: код 0 при любом результате")
    if a.cmd in ("acceptance-sheet", "acceptance-check"):
        reg = resolve_input(root, a.registry)
        logs, rlogs = ([resolve_input(root, x) for x in xs] for xs in (a.log, a.review_log))
        extra_in = [resolve_input(root, x) for x in ((a.previous,) if a.cmd == "acceptance-sheet" else (a.sheet, a.approvers)) if x]
        missing = [str(x) for x in [reg, *logs, *rlogs, *extra_in] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        blocks = acceptance_mod.verified(root, reg, logs, rlogs)
        if a.cmd == "acceptance-check":
            f = acceptance_mod.check(root, reg, logs, extra_in[0], extra_in[1] if a.approvers else None)
            yes = lambda ok: "да" if ok else "нет"
            return report(blocks + f, a.json, {"проверено": yes(not blocks), "принято человеком": yes(not f),
                                               "можно выпускать": yes(not blocks and not f)})
        if blocks:
            return report(blocks, a.json, summary="сначала закрой проверки: время человека тратят на то, чего не поймала машина")
        if not re.fullmatch(r"[\w.-]+", a.build):
            print(f"--build {a.build}: буквы, цифры, точка, _ и -", file=sys.stderr)
            return EXIT_BAD_INPUT
        out = root / (a.out or f"docs/acceptance/{a.build}.md")
        if out.exists():
            print(f"{out} уже есть: заполненный лист не перезаписываю", file=sys.stderr)
            return EXIT_BAD_INPUT
        text, n = acceptance_mod.render(root, reg, logs, a.build, extra_in[0].read_text(encoding="utf-8") if a.previous else None)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        f = [Finding("WARN", "acceptance_too_long", str(out), f"вопросов {n['questions']}: лист длиннее {acceptance_mod.TOO_MANY} "
                     "подписывают не читая — принимай частями")] if n["questions"] - n["carried"] > acceptance_mod.TOO_MANY else []
        return report(f, a.json, {"sheet": str(out), **n})
    if a.cmd == "claims":
        reg, logs = resolve_input(root, a.registry), [resolve_input(root, x) for x in a.log]
        missing = [str(x) for x in [reg, *logs] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        s, f = check_quality(root, reg, logs, a.strict)
        if not s["requirements"]:
            print("ни у одного требования нет утверждений: проверять нечего", file=sys.stderr)
            return EXIT_CANNOT_RUN
        share = lambda k: f"{s[k]} из {s['requirements']} ({s[k] / s['requirements']:.0%})"
        return report(f, a.json, s if a.json else {"требований с проверенным контрпримером": share("with_counterexample"),
                                                   "с итогом для пользователя": share("with_outcome"), "с тестом на нарушение": share("with_test")})
    if a.cmd == "passport":
        size = passport_mod.measure(root, resolve_input(root, a.registry))
        try:
            card = passport_mod.load(root)
        except ValueError as e:
            print(f"{passport_mod.PASSPORT_REL}: {e}", file=sys.stderr)
            return EXIT_BAD_INPUT
        path = root / passport_mod.PASSPORT_REL
        if a.init and card is None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(passport_mod.skeleton(size), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"заготовка: {path}; пустые поля узнай у человека, level предложи, approved_by ставит он")
            return EXIT_OK
        if a.init or card is None:
            print(f"{path} {'уже есть' if a.init else 'нет: создай командой passport --init'}", file=sys.stderr)
            return EXIT_BAD_INPUT
        f = passport_mod.check(card, size)
        extra = {"размер": size if a.json else ", ".join(f"{k} {v}" for k, v in size.items())}
        if not any(x.code == "passport_incomplete" for x in f):
            best, why = passport_mod.recommend(card, size)
            extra |= {"по правилам": f"{best} — {passport_mod.LEVELS[best]}: {'; '.join(why)}",
                      "обязательные шаги gate": ", ".join(passport_mod.REQUIRE[card["level"]])}
        return report(f, a.json, extra)
    if a.cmd == "isolation":
        return report(isolation(root, a.checkers, a.src), a.json)
    if a.cmd == "log-check":
        logs = [resolve_input(root, x) for x in a.log]
        missing = [str(x) for x in logs if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        reg = resolve_input(root, a.registry)
        refs = () if a.no_headers else ({m.id: m for m in scan(root)[0]}, load_registry(reg) if reg.is_file() else None,
                                        load_formalizations(root))
        by_id, reqs, forms = refs or (None, None, None)
        return report([x for lp in logs for x in check_log(lp, by_id, reqs, forms, losses_too=False)] + loss_findings(logs), a.json)
    if a.cmd == "trend":
        reg = resolve_input(root, a.registry)
        logs = [resolve_input(root, x) for x in a.log]
        arch = resolve_input(root, a.archive) if a.archive else None
        if not logs and not arch:
            print("trend: нужен --log, --archive или оба", file=sys.stderr)
            return EXIT_BAD_INPUT
        missing = [str(x) for x in [reg, *logs, *([arch] if arch else [])] if not x.is_file()]
        now = datetime.now(timezone.utc) if a.now == "now" else trend_mod.parse_ts(a.now) if a.now else None
        if missing or (a.now and now is None):
            print("нет файла: " + ", ".join(missing) if missing else f"--now {a.now}: не ISO 8601", file=sys.stderr)
            return EXIT_BAD_INPUT
        try:
            rows, findings = check_trends(root, reg, logs, now, arch)
        except rollup_mod.ArchiveError as e:
            print(f"trend: {e}", file=sys.stderr)
            return EXIT_BAD_INPUT
        if not rows and not findings:
            print(f"ни в одной формализации нет trends: проверять нечего (код {EXIT_CANNOT_RUN})", file=sys.stderr)
            return EXIT_CANNOT_RUN
        if a.series and not a.json:
            for r in rows:
                print(f"{r['req']}#{r['trend']} {r['text']} (порог {r['max']:g}, окно {r['window']})")
                for x in r["series"]:
                    print(f"  {x['start'][:16]}  {x['value']:>10.4g}{'  выше порога' if x['value'] > r['max'] else ''}")
        return report(findings, a.json, {"trends": rows} if a.json else {"trends": len(rows)})
    if a.cmd == "rollup":
        reg = resolve_input(root, a.registry)
        logs = [resolve_input(root, x) for x in a.log]
        missing = [str(x) for x in [reg, *logs] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        losses, _ = log_losses(logs, segment=True)
        if losses:  # свернуть лог с потерями — значит навсегда спрятать потерю
            return report([Finding("BLOCK", c, w, msg) for c, w, msg in losses], a.json)
        try:
            res = rollup_mod.fold(lambda: (rec for lp in logs for _, rec in iter_log(lp)), live_trends(root, reg), a.before,
                                  root / a.dir, match_record, _get)
        except rollup_mod.ArchiveError as e:
            print(f"rollup: {e}", file=sys.stderr)
            return EXIT_BAD_INPUT
        return report([Finding("BLOCK", c, w, msg) for c, w, msg in res.pop("problems")], a.json, res)
    if a.cmd == "db":
        from grace7_lib import logdb
        reg = resolve_input(root, a.registry)
        logs = [resolve_input(root, x) for x in a.log]
        if any("=" not in x for x in a.table):
            print("db: --table в виде ИМЯ=ФАЙЛ", file=sys.stderr)
            return EXIT_BAD_INPUT
        tables = [(x.split("=", 1)[0], resolve_input(root, x.split("=", 1)[1])) for x in a.table]
        missing = [str(x) for x in [reg, *logs, *(t for _, t in tables)] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        if not a.out and not a.query:
            print("db: нужен --out, --query или оба", file=sys.stderr)
            return EXIT_BAD_INPUT
        read = [(lp.name, *read_log(lp)) for lp in logs]
        try:
            con = logdb.build(scan(root)[0], load_registry(reg), load_formalizations(root), read, LIVE_STATUSES)
            for tname, tpath in tables:
                trecs, tbroken = read_log(tpath)
                logdb.add_table(con, tname, trecs)
                if tbroken:
                    print(f"db: {tpath.name}: не разобраны строки {tbroken[:5]} — в базу не попали", file=sys.stderr)
            rows = logdb.query(con, a.query) if a.query else None
            if a.out:
                logdb.save(con, Path(a.out))
        except logdb.DbError as e:
            print(f"db: {e}", file=sys.stderr)
            return EXIT_BAD_INPUT
        for name, _, broken in read:
            if broken:
                print(f"db: {name}: не разобраны строки {broken[:5]} — в базу не попали", file=sys.stderr)
        if rows is not None:
            cols, data = rows
            if a.json:
                print(json.dumps([dict(zip(cols, x)) for x in data], ensure_ascii=False, indent=2))
            else:
                print("\t".join(cols))
                for x in data:
                    print("\t".join("" if v is None else str(v) for v in x))
        elif not a.json:
            print(f"база: {a.out}; записей лога {sum(len(x[1]) for x in read)}")
        return EXIT_OK
    return EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
