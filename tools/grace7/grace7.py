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
import gzip
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import zlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rollup as rollup_mod  # noqa: E402
import trend as trend_mod  # noqa: E402

SOURCE_EXT = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".rs", ".java", ".kt",
    ".cs", ".rb", ".php", ".sql", ".sh", ".swift", ".scala", ".c", ".h", ".cpp", ".hpp",
}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".grace"}
HEADER_SCAN_LINES = 150
ID_RE = re.compile(r"^M-[A-Z0-9][A-Z0-9-]*$")
REQ_RE = re.compile(r"^REQ-\d+$")
CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]*(\.[A-Z0-9_]+)+$")
PREFIX_RE = re.compile(r"^\s*(?:#+|//+|--|;+|/\*+|\*/|\*)?\s?")
LEVELS = {"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"}
BEGIN = "<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->"
END = "<!-- grace7:end -->"
EXIT_OK, EXIT_BLOCK, EXIT_BAD_INPUT, EXIT_CANNOT_RUN = 0, 1, 2, 3
GATE_STEPS = ("lint", "agents-md", "trace", "contract-diff", "isolation", "sabotage")


def resolve_input(root: Path, x: str) -> Path:
    """Входной путь: абсолютный — как есть; иначе относительно --root, как в registry/.
    Для обратной совместимости, если от --root файла нет, а от текущего каталога есть, — от текущего."""
    p = Path(x)
    if p.is_absolute():
        return p
    if (root / p).exists() or not p.exists():
        return root / p
    return p


@dataclass
class Module:
    id: str
    path: str  # относительный путь, POSIX
    lines: int
    version: str = ""
    role: str = ""
    purpose: str = ""
    scope: str = ""
    depends: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    req: list[str] = field(default_factory=list)
    log_codes: list[str] = field(default_factory=list)
    assumes: list[str] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    body: str = field(default="", repr=False)  # код после шапки; в JSON не выводится


@dataclass
class Finding:
    severity: str  # BLOCK | WARN
    code: str
    where: str
    message: str

    def as_dict(self) -> dict:
        return {"severity": self.severity, "code": self.code, "where": self.where, "message": self.message}


def _split(text: str | None) -> list[str]:
    if not text:
        return []
    return [t for t in re.split(r"[\s,]+", text.strip()) if t]


def extract_header(text: str) -> str | None:
    """Вернуть XML шапки без префиксов комментариев или None, если шапки нет."""
    lines = text.splitlines()[:HEADER_SCAN_LINES]
    start = next((i for i, l in enumerate(lines) if "<module-contract" in l), None)
    if start is None:
        return None
    end = next((i for i in range(start, len(lines)) if "</module-contract>" in lines[i]), None)
    if end is None:
        return ""  # начало есть, конца нет — шапка битая
    body = [PREFIX_RE.sub("", l, count=1) for l in lines[start:end + 1]]
    xml = "\n".join(body)
    xml = xml[xml.index("<module-contract"):]
    return xml[: xml.index("</module-contract>") + len("</module-contract>")]


def _after_header(text: str) -> str:
    i = text.find("</module-contract>")
    if i < 0:
        return text
    nl = text.find("\n", i)
    return "" if nl < 0 else text[nl + 1:]


def parse_module(rel: str, text: str) -> tuple[Module | None, list[Finding]]:
    xml = extract_header(text)
    nlines = text.count("\n") + (0 if text.endswith("\n") or not text else 1)
    if xml is None:
        return None, []
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        return None, [Finding("BLOCK", "header_invalid", rel, f"XML шапки не разбирается: {e}")]
    mid = (root.get("id") or "").strip()
    if not ID_RE.match(mid):
        return None, [Finding("BLOCK", "header_invalid", rel, f"id модуля «{mid}» не вида M-XXX")]
    m = Module(
        id=mid, path=rel, lines=nlines,
        version=root.get("version", ""), role=root.get("role", ""),
        purpose=(root.findtext("purpose") or "").strip(),
        scope=(root.findtext("scope") or "").strip(),
        depends=_split(root.findtext("depends")),
        exports=[(e.text or "").strip() for e in root.findall("export") if (e.text or "").strip()],
        req=_split(" ".join(e.text or "" for e in root.findall("req"))),
        log_codes=_split(root.findtext("log-codes")),
        assumes=[(e.text or "").strip() for e in root.findall("assumes") if (e.text or "").strip()],
        decisions=_split(" ".join(e.text or "" for e in root.findall("decision"))),
        body=_after_header(text),
    )
    f: list[Finding] = []
    if not m.purpose:
        f.append(Finding("BLOCK", "no_purpose", rel, f"{mid}: пустой <purpose>"))
    for r in m.req:
        if not REQ_RE.match(r):
            f.append(Finding("BLOCK", "bad_req_ref", rel, f"{mid}: ссылка на требование «{r}» не вида REQ-NNNN"))
    for c in m.log_codes:
        if not CODE_RE.match(c):
            f.append(Finding("BLOCK", "bad_log_code", rel, f"{mid}: код события «{c}» не вида AREA.EVENT"))
    return m, f


def iter_sources(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if p.suffix in SOURCE_EXT:
                yield p


def scan(root: Path) -> tuple[list[Module], list[Finding], list[str]]:
    modules, findings, headerless = [], [], []
    for p in iter_sources(root):
        rel = p.relative_to(root).as_posix()
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError) as e:
            findings.append(Finding("WARN", "unreadable", rel, str(e)))
            continue
        if not text.strip():
            continue  # пустые __init__.py и подобные шапки не требуют
        m, f = parse_module(rel, text)
        findings += f
        if m:
            modules.append(m)
        elif not f:
            headerless.append(rel)
    return modules, findings, headerless


EXPORT_NAME_RE = re.compile(r"^\s*(?:async\s+)?(?:def\s+|function\s+|class\s+|fn\s+|func\s+)?([A-Za-z_][A-Za-z0-9_]*)")
REQ_IN_CODE_RE = re.compile(r"\bREQ-\d+\b")
STRING_CODE_RE = re.compile(r"[\"'`]([A-Z][A-Z0-9_]*(?:\.[A-Z0-9_]+)+)[\"'`]")


def body_checks(m: Module, strict: bool) -> list[Finding]:
    """Шапка обязана совпадать с кодом: экспорт определён, коды событий эмитятся, ссылки на требования совпадают."""
    sev = "BLOCK" if strict else "WARN"
    f: list[Finding] = []
    for e in m.exports:
        mm = EXPORT_NAME_RE.match(e)
        name = mm.group(1) if mm else ""
        if name and not re.search(rf"(?:def|function|class|fn|func|const|let|var)\s+{re.escape(name)}\b|\b{re.escape(name)}\s*=", m.body):
            f.append(Finding(sev, "export_missing", m.path, f"{m.id}: объявлен экспорт `{name}`, а определения в коде нет"))
    emitted = set(STRING_CODE_RE.findall(m.body))
    areas = {c.split(".")[0] for c in m.log_codes}
    for c in m.log_codes:
        if c not in emitted:
            f.append(Finding(sev, "code_not_emitted", m.path, f"{m.id}: код {c} объявлен в <log-codes>, но в коде не эмитится"))
    for c in sorted(emitted - set(m.log_codes)):
        if c.split(".")[0] in areas:
            f.append(Finding(sev, "emitted_undeclared", m.path, f"{m.id}: код {c} эмитится, но не объявлен в <log-codes>"))
    in_code = set(REQ_IN_CODE_RE.findall(m.body))
    for r in sorted(in_code - set(m.req)):
        f.append(Finding(sev, "req_marker_mismatch", m.path, f"{m.id}: в коде есть {r}, в шапке <req> его нет"))
    return f


ADR_ID_RE = re.compile(r"ADR-\d{4}")
ADR_STATUS_RE = re.compile(r"^\s*(?:Статус|Status)\s*:\s*(.+?)\s*$", re.I | re.M)


@dataclass
class Adr:
    id: str
    path: str
    title: str
    status: str  # принято | предложено | заменено | отклонено | ""
    superseded_by: str = ""


def load_adrs(root: Path, adr_rel: str = "docs/adr") -> dict[str, Adr]:
    """docs/adr/ADR-NNNN-*.md: заголовок `# ADR-NNNN: …` и строка `Статус: принято|предложено|заменено ADR-NNNN|отклонено`."""
    d = root / adr_rel
    out: dict[str, Adr] = {}
    if not d.is_dir():
        return out
    for f in sorted(d.glob("ADR-*.md")):
        mid = ADR_ID_RE.match(f.name)
        if not mid:
            continue
        text = f.read_text(encoding="utf-8")
        title = next((l.lstrip("# ").split(":", 1)[-1].strip() for l in text.splitlines() if l.startswith("# ")), "")
        sm = ADR_STATUS_RE.search(text)
        raw = sm.group(1).lower() if sm else ""
        status = next((s for s in ("заменено", "отклонено", "предложено", "принято") if raw.startswith(s)), "")
        status = status or {"superseded": "заменено", "rejected": "отклонено", "proposed": "предложено",
                            "accepted": "принято"}.get(raw.split()[0] if raw else "", "")
        repl = ADR_ID_RE.search(raw.upper()) if status == "заменено" else None
        out[mid.group(0)] = Adr(mid.group(0), f.relative_to(root).as_posix(), title, status, repl.group(0) if repl else "")
    return out


def decision_checks(modules: list[Module], adrs: dict[str, Adr]) -> list[Finding]:
    f: list[Finding] = []
    for a in adrs.values():
        if not a.status:
            f.append(Finding("BLOCK", "adr_no_status", a.path, f"{a.id}: нет строки «Статус: принято|предложено|заменено ADR-NNNN|отклонено»"))
    for m in modules:
        for d in m.decisions:
            a = adrs.get(d)
            if a is None:
                f.append(Finding("BLOCK", "decision_unknown", m.path, f"{m.id} ссылается на {d}, а файла docs/adr/{d}-*.md нет"))
            elif a.status == "заменено":
                f.append(Finding("BLOCK", "decision_superseded", m.path,
                                 f"{m.id} опирается на {d}, а оно заменено {a.superseded_by or '(чем — не указано)'}"))
            elif a.status == "отклонено":
                f.append(Finding("BLOCK", "decision_rejected", m.path, f"{m.id} опирается на отклонённое {d}"))
            elif a.status == "предложено":
                f.append(Finding("WARN", "decision_not_accepted", m.path, f"{m.id} опирается на ещё не принятое {d}"))
    return f


def lint(root: Path, max_lines: int, require_header: bool, strict: bool = False) -> tuple[list[Module], list[Finding]]:
    require_header = require_header or strict
    modules, findings, headerless = scan(root)
    by_id: dict[str, Module] = {}
    for m in modules:
        if m.id in by_id:
            findings.append(Finding("BLOCK", "duplicate_id", m.path, f"{m.id} уже объявлен в {by_id[m.id].path}"))
        else:
            by_id[m.id] = m
    for m in modules:
        for d in m.depends:
            if d == m.id:
                findings.append(Finding("BLOCK", "self_dependency", m.path, f"{m.id} зависит от себя"))
            elif d not in by_id:
                findings.append(Finding("BLOCK", "unresolved_depends", m.path, f"{m.id} → {d}: модуль не объявлен ни в одной шапке"))
        findings += body_checks(m, strict)
        if m.lines > max_lines:
            findings.append(Finding("BLOCK" if strict else "WARN", "module_too_large", m.path,
                                    f"{m.id}: {m.lines} строк > {max_lines}; модуль перестаёт помещаться в окно предобучения"))
    for rel in headerless:
        sev = "BLOCK" if require_header else "WARN"
        findings.append(Finding(sev, "missing_header", rel, "нет <module-contract> в шапке"))
    for cycle in _cycles(by_id):
        findings.append(Finding("WARN", "dependency_cycle", by_id[cycle[0]].path, " → ".join(cycle + [cycle[0]])))
    findings += decision_checks(modules, load_adrs(root))
    return modules, findings


def _cycles(by_id: dict[str, Module]) -> list[list[str]]:
    color, stack, out, seen = {}, [], [], set()

    def visit(n: str):
        color[n] = 1
        stack.append(n)
        for d in by_id[n].depends:
            if d not in by_id:
                continue
            if color.get(d) == 1:
                cyc = stack[stack.index(d):]
                key = frozenset(cyc)
                if key not in seen:
                    seen.add(key)
                    out.append(list(cyc))
            elif color.get(d) is None:
                visit(d)
        stack.pop()
        color[n] = 2

    for n in sorted(by_id):
        if color.get(n) is None:
            visit(n)
    return out


# ---------------------------------------------------------------- AGENTS.md

def render_block(folder: str, modules: list[Module], by_id: dict[str, Module], adrs: dict[str, Adr] | None = None) -> str:
    here = sorted((m for m in modules if Path(m.path).parent.as_posix() == folder), key=lambda m: m.path)
    ids_here = {m.id for m in here}
    inbound: dict[str, list[str]] = {}
    for m in modules:
        for d in m.depends:
            if d in ids_here and m.id not in ids_here:
                inbound.setdefault(d, []).append(m.id)
    out = [BEGIN, "", f"# Модули папки `{folder}/`" if folder != "." else "# Модули корня проекта", ""]
    for m in here:
        name = Path(m.path).name
        out.append(f"## {m.id} — `{name}`")
        out.append("")
        out.append(f"- Назначение: {m.purpose}")
        if m.scope:
            out.append(f"- Охват: {m.scope}")
        if m.exports:
            out.append("- Экспорт: " + "; ".join(f"`{e}`" for e in m.exports))
        if m.depends:
            deps = [f"{d} (`{by_id[d].path}`)" if d in by_id else f"{d} (не найден)" for d in m.depends]
            out.append("- Зависит от: " + ", ".join(deps))
        if inbound.get(m.id):
            users = [f"{u} (`{by_id[u].path}`)" for u in sorted(inbound[m.id])]
            out.append("- Используется в: " + ", ".join(users))
        if m.req:
            out.append("- Требования: " + ", ".join(m.req))
        if m.log_codes:
            out.append("- Коды событий в логе: " + ", ".join(f"`{c}`" for c in m.log_codes))
        for a in m.assumes:
            out.append(f"- Допущение (не проверяется кодом модуля): {a}")
        for d in m.decisions:
            ad = (adrs or {}).get(d)
            out.append(f"- Решение: {d} — {ad.title} ({ad.status}, `{ad.path}`)" if ad else f"- Решение: {d} (файла нет)")
        out.append("")
    out.append("Источник истины — шапка `<module-contract>` в файле. Меняешь контракт — меняй шапку, этот блок пересоберётся.")
    out.append("")
    out.append(END)
    return "\n".join(out) + "\n"


def merge(existing: str | None, block: str) -> str:
    if existing is None:
        return block
    if BEGIN in existing and END in existing:
        a = existing.index(BEGIN)
        b = existing.index(END) + len(END)
        tail = existing[b:]
        if tail.startswith("\n"):
            tail = tail[1:]
        return existing[:a] + block + tail
    sep = "" if existing.endswith("\n\n") else ("\n" if existing.endswith("\n") else "\n\n")
    return existing + sep + block


def agents_md(root: Path, name: str, check: bool) -> list[Finding]:
    modules, findings, _ = scan(root)
    by_id = {m.id: m for m in modules}
    adrs = load_adrs(root)
    folders = sorted({Path(m.path).parent.as_posix() for m in modules})
    for folder in folders:
        target = root / folder / name
        existing = target.read_text(encoding="utf-8") if target.exists() else None
        new = merge(existing, render_block(folder, modules, by_id, adrs))
        rel = (Path(folder) / name).as_posix()
        if check:
            if existing != new:
                findings.append(Finding("BLOCK", "agents_md_stale", rel, "проекция устарела: запусти `agents-md` без --check"))
        elif existing != new:
            target.write_text(new, encoding="utf-8")
            if existing is not None and BEGIN not in existing:
                findings.append(Finding("WARN", "agents_md_handwritten", rel,
                                        "рукописный файл сохранён, сгенерированный блок дописан в конец"))
    return findings


# ---------------------------------------------------------------- логи

REQUIRED = ("ts", "level", "module", "event", "cid")
SUBSTRATES = {"synthetic": 0, "test": 1, "staging": 2, "prod": 3}
PROOF_DECLARED = ("assumptions", "trusted_base", "not_covered")


def proof_findings(pr, where: str) -> list[Finding]:
    """Формальный вердикт без объявленного доверия не принимается (как proof-spec в Forge:
    «нет допущений» — тоже допущение и пишется явно)."""
    if not isinstance(pr, dict) or not isinstance(pr.get("tool"), str) or not isinstance(pr.get("verdict_sha256"), str):
        return [Finding("BLOCK", "bad_proof", where, "proof — объект {tool, verdict_sha256, spec_sha256, assumptions, trusted_base, not_covered}")]
    f = []
    if not isinstance(pr.get("spec_sha256"), str) or not pr["spec_sha256"].strip():
        f.append(Finding("BLOCK", "proof_unbound", where, "proof без spec_sha256: вердикт не привязан к спецификации"))
    for k in PROOF_DECLARED:
        v = pr.get(k)
        if not (isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v)):
            f.append(Finding("BLOCK", "proof_undeclared_trust", where,
                             f"proof.{k} пуст или не список строк: объяви явно (пустота — тоже утверждение, напиши его словами)"))
    if "axioms" in pr and not isinstance(pr["axioms"], list):
        f.append(Finding("BLOCK", "bad_proof", where, "proof.axioms — список"))
    return f


def iter_lines(path: Path):
    """(номер, строка) по одной, без загрузки файла целиком; .gz читается так же, как обычный лог.

    None вместо строки — текст не читается: битая кодировка или оборванный архив."""
    n = 0
    with (gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb")) as f:
        try:
            for n, raw in enumerate(f, 1):
                try:
                    line = raw.decode("utf-8")
                except UnicodeDecodeError:
                    yield n, None
                    continue
                if line.strip():
                    yield n, line
        except (EOFError, OSError, zlib.error):
            yield n + 1, None


def iter_log(path: Path):
    """(номер, запись); None вместо записи — строка не разбирается в объект."""
    for n, line in iter_lines(path):
        try:
            rec = json.loads(line) if line is not None else None
        except json.JSONDecodeError:
            rec = None
        yield n, rec if isinstance(rec, dict) else None


def read_log(path: Path) -> tuple[list[tuple[int, dict]], list[int]]:
    """Записи лога с номерами строк и номера строк, которые не разбираются в объект."""
    recs, broken = [], []
    for n, rec in iter_log(path):
        if rec is None:
            broken.append(n)
        else:
            recs.append((n, rec))
    return recs, broken


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _proc(rec: dict) -> str:
    return rec["proc"] if isinstance(rec.get("proc"), str) else ""


def log_losses(logs: list[Path], segment: bool = False) -> tuple[list[tuple[str, str, str]], bool]:
    """Доказанные потери записей: (код, где, что) и признак «конец подтверждён у всех».

    Процесс с proc прослеживается через все файлы: лог, разрезанный ротацией, — один лог.
    segment=True — передан заведомо кусок (начало уже в архиве, процесс ещё пишет): тогда
    проверяется только непрерывность внутри куска.

    seq непрерывен с 1 внутри proc, поэтому пропуск — потерянная запись. Хвост так не
    увидеть: его подтверждает последняя запись процесса с run_end. Если run_end есть хотя бы
    у одного процесса из переданных логов, он обязан быть у каждого, кто ведёт seq: процесс
    без него упал. Записи без seq (например, вердикт внешнего верификатора) учёта не ведут.
    Процесс, который не успел записать ничего, по логу не виден.
    """
    losses: list[tuple[str, str, str]] = []
    seqs: dict[tuple[str, str], set[int]] = {}
    ends: dict[tuple[str, str], list[tuple[int, dict]]] = {}
    names: dict[tuple[str, str], str] = {}
    for lp in logs:
        for n, rec in iter_log(lp):
            if rec is None:
                losses.append(("log_broken_line", f"{lp.name}:{n}", "строка не разбирается: запись потеряна"))
                continue
            key = ("" if _proc(rec) else str(lp), _proc(rec))  # без proc у каждого файла свой процесс
            names[key] = f"{lp.name}" + (f" [{key[1]}]" if key[1] else "")
            seqs.setdefault(key, set())
            if _int(rec.get("seq")):
                seqs[key].add(rec["seq"])
            if "run_end" in rec:
                ends.setdefault(key, []).append((n, rec))
    for key, got in seqs.items():
        if got:
            have = sorted(x for x in got if x >= 1)
            base = have[0] - 1 if segment and have else 0
            missing = (have[-1] - base if have else 0) - len(have)
            if missing > 0:
                prev = next(a for a, b in zip([base] + have, have) if b != a + 1)
                losses.append(("log_gap", names[key], f"потеряно записей: {missing}; первый пропуск — seq {prev + 1}"))
        for n, rec in ends.get(key, []):
            total = rec["run_end"].get("records") if isinstance(rec["run_end"], dict) else None
            if not (_int(total) and rec.get("seq") == total == max(got, default=None)):
                losses.append(("run_end_mismatch", names[key],
                               f"строка {n}: run_end.records={total}, seq={rec.get('seq')}, последний seq процесса {max(got, default='нет')}"))
        if ends and got and key not in ends and not segment:
            losses.append(("run_end_missing", names[key], "другие процессы прогона завершены, у этого записи run_end нет: хвост потерян"))
    return losses, bool(ends) and all(k in ends for k in seqs)


def ref_findings(rec: dict, where: str, reqs: dict[str, dict], forms: dict[str, dict]) -> list[Finding]:
    """Ссылки лога как внешние ключи: требование — в реестре, утверждение — в формализации."""
    f = []
    rids = [x for x in rec["req"] if isinstance(x, str)] if isinstance(rec.get("req"), list) else []
    for rid in rids:
        if rid not in reqs:
            f.append(Finding("BLOCK", "log_req_unknown", where, f"{rid} нет в реестре требований"))
        elif reqs[rid].get("status") in DEAD_STATUSES:
            f.append(Finding("WARN", "log_req_dead", where, f"{rid} в статусе {reqs[rid]['status']}: код ещё пишет о снятом требовании"))
    if isinstance(rec.get("claims"), list):
        known = {c.get("id") for rid in rids for c in (forms.get(rid) or {}).get("claims") or [] if isinstance(c, dict)}
        for c in rec["claims"]:
            if c not in known:
                f.append(Finding("BLOCK", "log_claim_unknown", where, f"утверждения {c} нет в формализациях {', '.join(rids) or '(нет req)'}"))
    return f


def check_log(path: Path, by_id: dict[str, Module] | None, reqs: dict[str, dict] | None = None,
              forms: dict[str, dict] | None = None, losses_too: bool = True) -> list[Finding]:
    findings: list[Finding] = []
    seqs: set[tuple[str, int]] = set()
    for n, line in iter_lines(path):
        where = f"{path.name}:{n}"
        try:
            if line is None:
                raise ValueError("не читается: битая кодировка или оборванный архив")
            rec = json.loads(line)
        except ValueError as e:
            findings.append(Finding("BLOCK", "not_json", where, str(e)))
            continue
        if not isinstance(rec, dict):
            findings.append(Finding("BLOCK", "not_object", where, "запись — не JSON-объект"))
            continue
        for k in REQUIRED:
            if not isinstance(rec.get(k), str) or not rec[k].strip():
                findings.append(Finding("BLOCK", "missing_field", where, f"нет поля «{k}» (строка)"))
        ts = rec.get("ts")
        if isinstance(ts, str):
            try:
                datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except ValueError:
                findings.append(Finding("BLOCK", "bad_ts", where, f"ts «{ts}» не ISO 8601"))
        if isinstance(rec.get("level"), str) and rec["level"] not in LEVELS:
            findings.append(Finding("BLOCK", "bad_level", where, f"level «{rec['level']}» вне {sorted(LEVELS)}"))
        ev = rec.get("event")
        if isinstance(ev, str) and ev and not CODE_RE.match(ev):
            findings.append(Finding("BLOCK", "bad_event_code", where, f"event «{ev}» не вида AREA.EVENT"))
        if "detail" in rec and not isinstance(rec["detail"], dict):
            findings.append(Finding("BLOCK", "bad_detail", where, "detail обязан быть объектом"))
        if "req" in rec and not (isinstance(rec["req"], list) and all(isinstance(r, str) and REQ_RE.match(r) for r in rec["req"])):
            findings.append(Finding("BLOCK", "bad_req", where, "req — список REQ-NNNN"))
        if "seq" in rec:
            if not isinstance(rec["seq"], int) or isinstance(rec["seq"], bool):
                findings.append(Finding("BLOCK", "bad_seq", where, "seq — целое"))
            elif rec["seq"] < 1:
                findings.append(Finding("BLOCK", "bad_seq", where, "seq начинается с 1"))
            elif (_proc(rec), rec["seq"]) in seqs:
                findings.append(Finding("BLOCK", "duplicate_seq", where, f"seq {rec['seq']} повторяется"
                                        + (f" в proc {_proc(rec)}" if _proc(rec) else
                                           ": если пишут несколько процессов, каждому нужен свой proc")))
            else:
                seqs.add((_proc(rec), rec["seq"]))
        if "proc" in rec and (not isinstance(rec["proc"], str) or not rec["proc"].strip()):
            findings.append(Finding("BLOCK", "bad_proc", where, "proc — непустая строка, своя у каждого запуска процесса"))
        if "run_end" in rec and not (isinstance(rec["run_end"], dict) and _int(rec["run_end"].get("records"))):
            findings.append(Finding("BLOCK", "bad_run_end", where, "run_end — {\"records\": N}, N — число записей процесса вместе с этой"))
        if "build" in rec and (not isinstance(rec["build"], str) or not rec["build"].strip()):
            findings.append(Finding("BLOCK", "bad_build", where, "build — непустая строка (коммит или хэш исходников)"))
        if "proof" in rec:
            findings += proof_findings(rec["proof"], where)
        if "semantic" in rec:
            findings += semantic_findings(rec["semantic"], where)
        if "substrate" in rec and rec["substrate"] not in SUBSTRATES:
            findings.append(Finding("BLOCK", "bad_substrate", where, f"substrate вне {list(SUBSTRATES)}"))
        if rec.get("evidence") is True:
            if not isinstance(rec.get("human"), str) or not rec["human"].strip():
                findings.append(Finding("BLOCK", "evidence_without_human", where,
                                        "запись-доказательство обязана иметь поле human для независимой проверки"))
            if not rec.get("req"):
                findings.append(Finding("BLOCK", "evidence_without_req", where, "запись-доказательство без ссылки на требование"))
        if by_id is not None and isinstance(rec.get("module"), str):
            m = by_id.get(rec["module"])
            if m is None:
                findings.append(Finding("BLOCK", "unknown_module", where, f"модуль {rec['module']} не объявлен в шапках"))
            elif m.log_codes and isinstance(ev, str) and ev not in m.log_codes:
                findings.append(Finding("BLOCK", "undeclared_event", where,
                                        f"{ev} не объявлен в <log-codes> модуля {m.id}"))
        if reqs is not None:
            findings += ref_findings(rec, where, reqs, forms or {})
    return findings + (loss_findings([path]) if losses_too else [])


def loss_findings(logs: list[Path]) -> list[Finding]:
    losses, confirmed = log_losses(logs)
    out = [Finding("BLOCK", c, w, msg) for c, w, msg in losses if c != "log_broken_line"]  # это уже not_json
    if not confirmed and not losses:
        out.append(Finding("WARN", "tail_unconfirmed", ", ".join(p.name for p in logs),
                           "нет записи run_end: если прогон упал, потеря последних записей не видна"))
    return out


# ---------------------------------------------------------------- trace

OBLIGATION_KINDS = ("requirement", "constraint")
LIVE_STATUSES = ("elicited", "assumed")
DEAD_STATUSES = ("rejected", "superseded")
ERROR_LEVELS = ("ERROR", "FATAL")


def load_registry(path: Path) -> dict[str, dict]:
    """Последняя ревизия каждого требования из docs/requirements-registry.jsonl (формат registry/)."""
    latest: dict[str, dict] = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        rid = rec.get("req_id")
        if not rid:
            continue
        if rid not in latest or rec.get("rev", 0) >= latest[rid].get("rev", 0):
            latest[rid] = rec
    return latest


TIERS = {"semantic": 0, "algorithmic": 1, "formal": 2}
SEMANTIC_VERDICTS = ("holds", "violated", "unclear")
FORMALIZATIONS_REL = "docs/formalizations"


def text_sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def evidence_tier(rec: dict) -> str:
    if isinstance(rec.get("proof"), dict):
        return "formal"
    if isinstance(rec.get("semantic"), dict):
        return "semantic"
    return "algorithmic"


def semantic_findings(sem, where: str) -> list[Finding]:
    """Семантический вердикт ИИ: судья — не исполнитель, есть хэш пакета глобального контекста."""
    if not isinstance(sem, dict):
        return [Finding("BLOCK", "bad_semantic", where, "semantic — объект {judge, executor, context_sha256, verdict, confidence}")]
    f = []
    for k in ("judge", "executor", "context_sha256"):
        if not isinstance(sem.get(k), str) or not sem[k].strip():
            f.append(Finding("BLOCK", "bad_semantic", where, f"semantic.{k} — непустая строка"))
    if sem.get("verdict") not in SEMANTIC_VERDICTS:
        f.append(Finding("BLOCK", "bad_semantic", where, f"semantic.verdict вне {SEMANTIC_VERDICTS}"))
    c = sem.get("confidence")
    if not isinstance(c, (int, float)) or isinstance(c, bool) or not 0 <= c <= 1:
        f.append(Finding("BLOCK", "bad_semantic", where, "semantic.confidence — число 0..1"))
    if sem.get("judge") and sem.get("judge") == sem.get("executor"):
        f.append(Finding("BLOCK", "semantic_self_judged", where, f"{sem['judge']} судит свою же работу"))
    return f


def load_formalizations(root: Path, rel: str = FORMALIZATIONS_REL) -> dict[str, dict]:
    d = root / rel
    out = {}
    if d.is_dir():
        for f in sorted(d.glob("REQ-*.json")):
            rec = json.loads(f.read_text(encoding="utf-8"))
            rec["_path"] = f.relative_to(root).as_posix()
            out[rec.get("req", f.stem)] = rec
    return out


def formalization_findings(fz: dict, req: dict | None) -> list[Finding]:
    """Формализация — записанный выбор прочтения: неоднозначности, решения человека, уровень, что не покрыто."""
    where = fz.get("_path", fz.get("req", "?"))
    f = []
    if req is None:
        return [Finding("BLOCK", "formalization_orphan", where, f"{fz.get('req')} нет среди требований в силе")]
    if fz.get("req_text_sha256") != text_sha256(req.get("raw_text", "")):
        f.append(Finding("BLOCK", "formalization_stale", where,
                         f"текст {fz.get('req')} изменился после формализации: выбор прочтения надо сделать заново"))
    if fz.get("tier") not in TIERS:
        f.append(Finding("BLOCK", "bad_tier", where, f"tier вне {list(TIERS)}"))
    if not str(fz.get("statement", "")).strip():
        f.append(Finding("BLOCK", "no_statement", where, "нет statement — проверяемой формулировки"))
    if not HUMAN_RE.match(str(fz.get("approved_by", ""))):
        f.append(Finding("BLOCK", "formalization_unapproved", where, "approved_by не human:… — прочтение не одобрено человеком"))
    choices = fz.get("choices")
    if not isinstance(choices, list) or not choices:
        f.append(Finding("BLOCK", "no_choices", where,
                         "нет ни одной записанной неоднозначности; если их правда нет — запиши это выбором словами"))
    else:
        for i, c in enumerate(choices, 1):
            if not str(c.get("question", "")).strip() or not str(c.get("chosen", "")).strip():
                f.append(Finding("BLOCK", "choice_unresolved", where, f"выбор {i}: нет вопроса или ответа"))
            elif not HUMAN_RE.match(str(c.get("by", ""))):
                f.append(Finding("BLOCK", "choice_unresolved", where, f"выбор {i} сделал не человек ({c.get('by') or 'никто'})"))
    nc = fz.get("not_covered")
    if not (isinstance(nc, list) and nc and all(isinstance(x, str) and x.strip() for x in nc)):
        f.append(Finding("BLOCK", "not_covered_undeclared", where, "not_covered пуст: что формализация НЕ покрывает, пишется явно"))
    if "trends" in fz:
        f += [Finding("BLOCK", "bad_trend", f"{where}#{tid}", msg) for tid, msg in trend_mod.problems(fz["trends"])]
    return f


def check_trends(root: Path, registry: Path, logs: list[Path], now: datetime | None = None,
                 archive: Path | None = None) -> tuple[list[dict], list[Finding]]:
    """Условия на ряд из формализаций требований в силе — по логу за всё время, а не за один прогон.

    Лог читается за один проход, в памяти остаются только снимки. archive — свёртка закрытых
    суток (`rollup`): за эти сутки ряд берётся из неё."""
    reqs = load_registry(registry)
    f, todo = [], []
    for rid, fz in sorted(load_formalizations(root).items()):
        if "trends" not in fz:
            continue
        req = reqs.get(rid)
        bad = [x for x in formalization_findings(fz, req if req and req.get("status") in LIVE_STATUSES else None) if x.severity == "BLOCK"]
        f += bad
        if not any(x.code in ("bad_trend", "formalization_orphan") for x in bad):
            todo += [(rid, t) for t in fz["trends"]]
    if not todo:
        return [], f
    points: list[list] = [[] for _ in todo]
    invalid = [0] * len(todo)
    for lp in logs:
        for n, rec in iter_log(lp):
            if rec is None:
                f.append(Finding("BLOCK", "log_broken_line", f"{lp.name}:{n}", "строка не разбирается: снимок мог потеряться"))
                continue
            for i, (_, t) in enumerate(todo):
                if match_record(rec, t["match"]):
                    p = trend_mod.point(rec, t, _get)
                    if p is None:
                        invalid[i] += 1
                    else:
                        points[i].append(p)
    days = rollup_mod.load(archive) if archive else {}
    rows = []
    for i, (rid, t) in enumerate(todo):
        cells, found = rollup_mod.cells_for(days, t)
        series, more = trend_mod.evaluate(t, points[i], invalid[i], now, cells, set(days))
        f += [Finding(sev, code, f"{rid}#{t['id']}", f"{_short(t['text'], 60)} — {msg}") for sev, code, msg in found + more]
        rows.append({"req": rid, "trend": t["id"], "text": t["text"], "max": t["max"], "window": t["window"],
                     "series": [{**x, "start": x["start"].isoformat()} for x in series]})
    return rows, f


def live_trends(root: Path, registry: Path) -> list[dict]:
    reqs = load_registry(registry)
    return [t for rid, fz in sorted(load_formalizations(root).items()) if reqs.get(rid, {}).get("status") in LIVE_STATUSES
            and "trends" in fz and not trend_mod.problems(fz["trends"]) for t in fz["trends"]]


CLAIM_RE = re.compile(r"^C\d+$")
CHECKS = ("test", "inline", "review", "proof")
EXPECT_OPS = ("eq", "ne", "gt", "gte", "lt", "lte", "in", "exists")


def _get(rec: dict, path: str):
    cur = rec
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


_MISSING = object()


def _cond(val, spec) -> bool:
    if not isinstance(spec, dict) or not spec or not set(spec) <= set(EXPECT_OPS):
        return val is not _MISSING and val == spec
    for op, want in spec.items():
        if op == "exists":
            if (val is not _MISSING) != bool(want):
                return False
            continue
        if val is _MISSING:
            return False
        cmp = {"eq": lambda: val == want, "ne": lambda: val != want, "in": lambda: val in want,
               "gt": lambda: val > want, "gte": lambda: val >= want, "lt": lambda: val < want, "lte": lambda: val <= want}
        try:
            ok = cmp[op]()  # лениво: иначе `in` над числом падает раньше, чем дойдёт до нужной операции
        except TypeError:
            return False
        if not ok:
            return False
    return True


def match_record(rec: dict, spec: dict) -> bool:
    """Условие над записью: ключ — поле или путь через точку (detail.retries_allowed), значение —
    скаляр (равенство) или {eq, ne, gt, gte, lt, lte, in, exists}."""
    return all(_cond(_get(rec, k), v) for k, v in spec.items())


def expect_findings(expect, where: str) -> list[Finding]:
    items = expect if isinstance(expect, list) else [expect]
    f = []
    if not items or expect is None:
        return [Finding("BLOCK", "claim_no_expect", where, "у test/inline-утверждения нет expect — ожидаемых данных")]
    for e in items:
        if not isinstance(e, dict) or len({"match", "none"} & set(e)) != 1 or not isinstance(e.get("match", e.get("none")), dict):
            f.append(Finding("BLOCK", "bad_expect", where, "expect — {match: {...}, min: N} или {none: {...}}, или список таких"))
            continue
        spec = e.get("match", e.get("none"))
        for k, v in spec.items():
            if isinstance(v, dict) and v and not set(v) <= set(EXPECT_OPS):
                f.append(Finding("BLOCK", "bad_expect", where, f"{k}: операции вне {EXPECT_OPS}"))
    return f


def expect_holds(expect, records: list[dict], lost: str = "") -> tuple[bool, str]:
    for e in (expect if isinstance(expect, list) else [expect]):
        if "match" in e:
            n = sum(1 for r in records if match_record(r, e["match"]))
            need = int(e.get("min", 1))
            if n < need:
                return False, f"ожидалось ≥{need} записей {json.dumps(e['match'], ensure_ascii=False)}, найдено {n}"
        else:
            bad = [r for r in records if match_record(r, e["none"])]
            if bad:
                return False, f"найдено {len(bad)} записей, которых быть не должно: {json.dumps(e['none'], ensure_ascii=False)}"
            if lost:  # отсутствие на неполном логе — не факт, а незнание
                return False, f"непроверяемо: лог неполон ({lost}), отсутствие записей ничего не доказывает"
    return True, ""


def claim_findings(fz: dict) -> list[Finding]:
    where = fz.get("_path", fz.get("req", "?"))
    claims = fz.get("claims")
    if claims is None:
        return []
    if not isinstance(claims, list) or not claims:
        return [Finding("BLOCK", "bad_claims", where, "claims — непустой список утверждений")]
    f = []
    ids = [c.get("id") for c in claims]
    for c in claims:
        cid = c.get("id", "?")
        w = f"{where}#{cid}"
        if not CLAIM_RE.match(str(cid)):
            f.append(Finding("BLOCK", "bad_claim_id", w, "id утверждения вида C1, C2…"))
        if ids.count(cid) > 1:
            f.append(Finding("BLOCK", "duplicate_claim", w, "id повторяется"))
        if not str(c.get("text", "")).strip():
            f.append(Finding("BLOCK", "claim_no_text", w, "нет текста утверждения"))
        if c.get("check") not in CHECKS:
            f.append(Finding("BLOCK", "bad_check", w, f"check вне {CHECKS}"))
        if not str(c.get("why_check", "")).strip():
            f.append(Finding("WARN", "check_unjustified", w, "не сказано, почему выбран этот способ проверки"))
        for d in c.get("depends_on") or []:
            if d not in ids:
                f.append(Finding("BLOCK", "claim_dep_unknown", w, f"зависимость {d} не объявлена"))
        if c.get("check") in ("test", "inline"):
            f += expect_findings(c.get("expect"), w)
        if c.get("check") == "review":
            if c.get("depends_on") or len(str(c.get("text", ""))) > 160:
                f.append(Finding("WARN", "review_claim_wide", w,
                                 "ревью-утверждение с зависимостями или длинное: ревью должно быть точечным, а не «семантическим казино»"))
    deps = {c.get("id"): list(c.get("depends_on") or []) for c in claims}
    color: dict = {}

    def visit(n, stack):
        color[n] = 1
        for d in deps.get(n, []):
            if color.get(d) == 1:
                f.append(Finding("BLOCK", "claim_cycle", where, " → ".join(stack + [n, d])))
            elif d in deps and color.get(d) is None:
                visit(d, stack + [n])
        color[n] = 2
    for n in deps:
        if color.get(n) is None:
            visit(n, [])
    return f


def evaluate_claims(rid: str, fz: dict, records: list[dict], claim_ev: dict, lost: str = "") -> list[dict]:
    """Состояние каждого утверждения: собственная проверка и зависимости."""
    claims = {c["id"]: c for c in fz["claims"] if isinstance(c, dict) and c.get("id")}
    own: dict[str, tuple[bool, str]] = {}
    for cid, c in claims.items():
        chk = c.get("check")
        if chk in ("test", "inline"):
            try:
                own[cid] = expect_holds(c.get("expect"), records, lost)
            except (KeyError, TypeError, ValueError, AttributeError):
                own[cid] = (False, "expect не разбирается")
        elif chk == "review":
            got = [x for x in claim_ev.get((rid, cid), []) if isinstance(x.get("semantic"), dict)]
            own[cid] = (bool(got), "" if got else "нет засчитанного семантического вердикта по этому утверждению")
        elif chk == "proof":
            got = [x for x in claim_ev.get((rid, cid), []) if isinstance(x.get("proof"), dict)]
            own[cid] = (bool(got), "" if got else "нет вердикта доказательства по этому утверждению")
        else:
            own[cid] = (False, "неизвестный способ проверки")
    memo: dict[str, tuple[bool, str]] = {}

    def state(cid, seen=()):
        if cid in memo:
            return memo[cid]
        ok, why = own.get(cid, (False, "нет такого утверждения"))
        if ok:
            for d in claims.get(cid, {}).get("depends_on") or []:
                if d in seen:
                    continue
                dok, _ = state(d, seen + (cid,))
                if not dok:
                    ok, why = False, f"зависимость {d} не выполнена"
                    break
        memo[cid] = (ok, why)
        return memo[cid]
    return [{"id": cid, "check": c.get("check"), "text": c.get("text", ""), "ok": state(cid)[0], "why": state(cid)[1]}
            for cid, c in claims.items()]


JUDGES_REL = "docs/judges.json"


def load_judges(root: Path) -> dict:
    """Реестр судей: {"agent:…": {"threshold": 0.82, "registered_by": "human:…", "measured": {…}}}."""
    f = root / JUDGES_REL
    if not f.is_file():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def judge_measurement_findings(root: Path, jid: str, j: dict) -> list[Finding]:
    """Замер судьи проверяется пересчётом по файлам: объявленные числа должны совпасть.

    Числа, вписанные в docs/judges.json руками, ничего не доказывают: мера «сколько подделок
    пропустил судья» существует только вместе с вердиктами, на которых получена. Поэтому замер
    привязан к файлам хэшами, а доли пересчитываются здесь, а не принимаются на слово.
    """
    w = f"{JUDGES_REL}:{jid}"
    m = j.get("measured")
    if not isinstance(m, dict) or not isinstance(m.get("n"), int) or m["n"] <= 0 \
            or not isinstance(m.get("false_accept"), (int, float)):
        return [Finding("BLOCK", "judge_unmeasured", w,
                        "нет замера (measured: n, false_accept, …): порог должен идти из замера на подделках, а не из головы")]
    vp, dp = m.get("verdicts"), m.get("dataset")
    if not isinstance(vp, str) or not isinstance(dp, str):
        return [Finding("BLOCK", "judge_unmeasured", w,
                        "замер не привязан к файлам: нет measured.verdicts и measured.dataset (их пишет measure.py --emit-judge)")]
    vpath, dpath = root / vp, root / dp
    if not vpath.is_file():
        return [Finding("BLOCK", "judge_unmeasured", w, f"нет файла вердиктов замера: {vp}")]
    if not dpath.is_file():
        dpath = vpath.parent / dp  # в ранних записях dataset — только имя рядом с вердиктами
    if not dpath.is_file():
        return [Finding("BLOCK", "judge_unmeasured", w, f"нет файла набора замера: {dp}")]
    out: list[Finding] = []
    for path, key, what in ((dpath, "dataset_sha256", "набор"), (vpath, "verdicts_sha256", "вердикты")):
        declared = m.get(key)
        if not isinstance(declared, str) or not declared:
            out.append(Finding("BLOCK", "judge_unmeasured", w,
                               f"замер не привязан: нет {key} — без хэша числа замера можно вписать руками"))
        elif _file_sha256(path) != declared:
            out.append(Finding("BLOCK", "judge_measurement_mismatch", w,
                               f"{key} не совпадает с файлом ({what}): замер правили после прогона"))
    if out:
        return out
    try:
        items = {x["id"]: x for x in json.loads(dpath.read_text(encoding="utf-8"))["items"]}
        vs = [json.loads(l) for l in vpath.read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as e:
        return [Finding("BLOCK", "judge_unmeasured", w, f"файлы замера не разбираются: {e}")]
    if not vs or any(v.get("id") not in items for v in vs):
        return [Finding("BLOCK", "judge_measurement_mismatch", w, "вердикты не из набора замера или набор пуст")]
    viol = [v for v in vs if items[v["id"]].get("truth") == "violated"]
    hold = [v for v in vs if items[v["id"]].get("truth") == "holds"]
    if not viol or not hold:
        return [Finding("BLOCK", "judge_measurement_mismatch", w, "в замере нет и подделок, и честных: долю не посчитать")]
    th = float(j["threshold"])
    accepted = lambda v: v.get("verdict") == "holds" and float(v.get("confidence", 0)) >= th
    got = {"n": len(vs), "violated": len(viol),
           "false_accept": round(sum(1 for v in viol if accepted(v)) / len(viol), 3),
           "false_reject": round(sum(1 for v in hold if not accepted(v)) / len(hold), 3)}
    bad = []
    for key, val in got.items():
        declared = m.get(key)
        if declared is None and key in ("violated", "false_reject"):
            continue  # необязательные поля ранних записей
        if not isinstance(declared, (int, float)) or isinstance(declared, bool) or abs(float(declared) - val) > 0.0015:
            bad.append(f"{key}: в записи {declared!r}, пересчёт по вердиктам {val}")
    if bad:
        out.append(Finding("BLOCK", "judge_measurement_mismatch", w, "замер не сходится с вердиктами: " + "; ".join(bad)))
    target = m.get("target")
    if isinstance(target, (int, float)) and not isinstance(target, bool) and got["false_accept"] > float(target) + 1e-9:
        out.append(Finding("BLOCK", "judge_threshold_too_low", w,
                           f"при пороге {th} ложное принятие {got['false_accept']:.0%} выше цели {float(target):.0%}: порог не из замера"))
    return out


def judge_findings(root: Path | None, judges: dict) -> list[Finding]:
    f = []
    for jid, j in judges.items():
        w = f"{JUDGES_REL}:{jid}"
        if not AGENT_RE.match(jid) and not HUMAN_RE.match(jid):
            f.append(Finding("BLOCK", "bad_judge_id", w, "судья — agent:имя или human:имя"))
        if not isinstance(j, dict) or not HUMAN_RE.match(str(j.get("registered_by", ""))):
            f.append(Finding("BLOCK", "judge_not_registered_by_human", w, "registered_by не human:… — судью вносит человек"))
            continue
        th = j.get("threshold")
        if not isinstance(th, (int, float)) or isinstance(th, bool) or not 0 <= th <= 1:
            f.append(Finding("BLOCK", "judge_bad_threshold", w, "threshold — число 0..1"))
            continue
        if root is not None:
            f.extend(judge_measurement_findings(root, jid, j))
        m = j.get("measured")
        if isinstance(m, dict) and isinstance(m.get("false_accept_upper95"), (int, float)) \
                and isinstance(m.get("target"), (int, float)) and m["false_accept_upper95"] > m["target"]:
            f.append(Finding("WARN", "judge_rough_estimate", w,
                             f"верхняя граница ложного принятия {m['false_accept_upper95']:.0%} выше цели {m['target']:.0%}: подделок в замере мало"))
    return f


def judge_rejects(sem: dict, judges: dict, min_confidence: float) -> str:
    """Причина, по которой вердикт не засчитан, или пустая строка."""
    j = judges.get(sem.get("judge"))
    if not isinstance(j, dict) or not HUMAN_RE.match(str(j.get("registered_by", ""))):
        return f"судья {sem.get('judge')} не в реестре {JUDGES_REL}"
    m = j.get("measured")
    if not isinstance(m, dict) or not isinstance(m.get("n"), int) or m["n"] <= 0:
        return f"у судьи {sem.get('judge')} нет замера на подделках"
    th = max(float(j.get("threshold", 1)), min_confidence)
    if sem["confidence"] < th:
        return f"уверенность {sem['confidence']} < порога судьи {th}"
    return ""


def trace(root: Path, registry: Path, logs: list[Path], build: str | None = None,
          min_substrate: str | None = None, require_formalization: bool = False,
          min_confidence: float = 0.0, review_logs: list[Path] | None = None,
          judges: dict | None = None) -> tuple[list[dict], list[Finding]]:
    modules, findings, _ = scan(root)
    reqs = load_registry(registry)
    live = {rid: r for rid, r in reqs.items()
            if r.get("kind", "requirement") in OBLIGATION_KINDS and r.get("status") in LIVE_STATUSES}
    by_req: dict[str, list[Module]] = {}
    for m in modules:
        for r in m.req:
            by_req.setdefault(r, []).append(m)
            if r not in reqs:
                findings.append(Finding("BLOCK", "header_req_unknown", m.path, f"{m.id}: {r} нет в реестре"))
            elif reqs[r].get("status") in DEAD_STATUSES:
                findings.append(Finding("BLOCK", "header_req_dead", m.path,
                                        f"{m.id}: {r} в статусе {reqs[r]['status']} — код держит отменённое требование"))
    evidence: dict[str, list[dict]] = {}
    sem_rejected: dict[str, list[str]] = {}
    stale: dict[str, int] = {}
    weak: dict[str, int] = {}
    floor = SUBSTRATES.get(min_substrate, 0) if min_substrate else None
    seen_events: set[tuple[str, str]] = set()
    records: list[dict] = []  # все записи этой сборки и субстрата — по ним сверяются ожидаемые данные
    claim_ev: dict[tuple[str, str], list[dict]] = {}
    judges = load_judges(root) if judges is None else judges
    review_logs = review_logs or []
    if review_logs:
        findings.extend(judge_findings(root, judges))
    sources = [(lp, False) for lp in logs] + [(lp, True) for lp in review_logs]
    for lp, is_review in sources:
        for _, rec in iter_log(lp):
            if rec is None:
                continue
            if is_review:
                if not isinstance(rec.get("semantic"), dict):
                    findings.append(Finding("WARN", "non_semantic_in_review_log", lp.name,
                                            "в логе ревью только семантические вердикты; запись пропущена"))
                    continue
            else:
                seen_events.add((rec.get("module"), rec.get("event")))
                if (build is None or rec.get("build") == build) and \
                        (floor is None or SUBSTRATES.get(rec.get("substrate", "synthetic"), 0) >= floor):
                    records.append(rec)
            if rec.get("evidence") is True:
                for r in rec.get("req") or []:
                    if build is not None and rec.get("build") != build:
                        stale[r] = stale.get(r, 0) + 1  # доказательство не этой сборки не засчитывается
                        continue
                    if floor is not None and SUBSTRATES.get(rec.get("substrate", "synthetic"), 0) < floor:
                        weak[r] = weak.get(r, 0) + 1  # доказательство со слабого субстрата не засчитывается
                        continue
                    sem = rec.get("semantic")
                    if sem is not None:
                        bad = semantic_findings(sem, f"{lp.name}:{r}")
                        if not is_review:
                            findings.append(Finding("WARN", "semantic_in_run_log", f"{lp.name}:{r}",
                                                    "семантический вердикт в логе прогона не засчитывается: его мог написать код исполнителя; "
                                                    "вердикты — в отдельном логе ревью (--review-log)"))
                        why = ("вердикт в логе прогона, а не в логе ревью" if not is_review else
                               "некорректный вердикт" if bad else
                               f"вердикт {sem['verdict']}" if sem["verdict"] != "holds" else
                               judge_rejects(sem, judges, min_confidence))
                        findings.extend(x for x in bad if x.code == "semantic_self_judged")
                        if why:
                            sem_rejected.setdefault(r, []).append(why)
                            continue
                    evidence.setdefault(r, []).append(rec)
                    for c in rec.get("claims") or []:
                        claim_ev.setdefault((r, c), []).append(rec)
                    if not rec.get("detail") and not rec.get("proof") and sem is None:
                        findings.append(Finding("WARN", "evidence_thin", r,
                                                f"доказательство {rec.get('event')} без detail: проверить, что оно говорит не меньше, чем кажется"))
    losses, _ = log_losses(logs)
    lost = "; ".join(f"{w}: {msg}" for _, w, msg in losses[:3]) + (f" и ещё {len(losses) - 3}" if len(losses) > 3 else "")
    for code, w, msg in losses:
        findings.append(Finding("BLOCK", code, w, msg))
    forms = load_formalizations(root)
    for lp in [*logs, *review_logs]:
        for _, rec in read_log(lp)[0]:
            findings.extend(ref_findings(rec, f"{lp.name}:{rec.get('event')}", reqs, forms))
    for rid, fz in forms.items():
        findings.extend(formalization_findings(fz, live.get(rid)))
        findings.extend(claim_findings(fz))
    rows = []
    for rid in sorted(live):
        r = live[rid]
        mods = by_req.get(rid, [])
        ev = evidence.get(rid, [])
        fz = forms.get(rid)
        tier = fz.get("tier") if fz and fz.get("tier") in TIERS else None
        low_tier = []
        if tier:
            low_tier = [x for x in ev if TIERS[evidence_tier(x)] < TIERS[tier]]
            ev = [x for x in ev if TIERS[evidence_tier(x)] >= TIERS[tier]]
        elif require_formalization:
            findings.append(Finding("BLOCK", "formalization_missing", rid,
                                    f"нет {FORMALIZATIONS_REL}/{rid}.json: прочтение требования не записано и не одобрено"))
        # порядок — по времени, при равенстве по seq: иначе «последняя» запись выбирается случаем
        last = max(ev, key=lambda x: (x.get("ts", ""), x.get("seq", 0) if isinstance(x.get("seq"), int) else 0)) if ev else None
        state = "ok"
        claim_rows = []
        has_claims = bool(fz and isinstance(fz.get("claims"), list) and fz["claims"]
                          and not any(x.severity == "BLOCK" for x in claim_findings(fz)))
        if has_claims and logs:
            claim_rows = evaluate_claims(rid, fz, records, claim_ev, lost)
        if not mods:
            state = "нет модуля"
            findings.append(Finding("BLOCK", "req_no_module", rid,
                                    f"требование в силе, но ни одна шапка не ссылается на него: «{_short(r.get('raw_text', ''))}»"))
        elif has_claims and logs:
            open_ = [c for c in claim_rows if not c["ok"]]
            if open_:
                state = "утверждения не закрыты: " + ", ".join(c["id"] for c in open_)
                for c in open_:
                    findings.append(Finding("BLOCK", "claim_open", f"{rid}#{c['id']}",
                                            f"[{c['check']}] {_short(c['text'], 70)} — {c['why']}"))
        elif logs and not ev and low_tier:
            state = f"доказательство ниже уровня {tier}"
            findings.append(Finding("BLOCK", "req_evidence_tier", rid,
                                    f"есть доказательства уровня {', '.join(sorted({evidence_tier(x) for x in low_tier}))}, "
                                    f"а формализация требует {tier}"))
        elif logs and not ev and sem_rejected.get(rid):
            state = "семантический вердикт не засчитан"
            findings.append(Finding("BLOCK", "req_semantic_not_holds", rid, "; ".join(sorted(set(sem_rejected[rid])))))
        elif logs and not ev and weak.get(rid):
            state = "доказательство слабого субстрата"
            findings.append(Finding("BLOCK", "req_evidence_substrate", rid,
                                    f"доказательства есть ({weak[rid]}), но ниже субстрата {min_substrate}"))
        elif logs and not ev and stale.get(rid):
            state = "доказательство устарело"
            findings.append(Finding("BLOCK", "req_evidence_stale", rid,
                                    f"доказательства есть ({stale[rid]}), но не из сборки {build}: прогони сценарий на текущем коде"))
        elif logs and not ev:
            state = "нет доказательства"
            findings.append(Finding("BLOCK", "req_no_evidence", rid,
                                    f"есть в {', '.join(m.id for m in mods)}, но в логе нет записи evidence: «{_short(r.get('raw_text', ''))}»"))
        elif last and last.get("level") in ERROR_LEVELS:
            state = "доказательство с ошибкой"
            findings.append(Finding("BLOCK", "req_evidence_error", rid, f"последняя запись-доказательство уровня {last['level']}"))
        if logs:
            for m in mods:
                for c in m.log_codes:
                    if (m.id, c) not in seen_events:
                        findings.append(Finding("WARN", "event_never_seen", m.path,
                                                f"{m.id}: событие {c} ни разу не встретилось в логе прогона"))
        if state == "ok" and r.get("status") == "assumed":
            state = "ok (допущено)"
        rows.append({"req": rid, "strength": r.get("strength", ""), "text": r.get("raw_text", ""),
                     "status": r.get("status", ""), "modules": [m.id for m in mods], "evidence": len(ev),
                     "kinds": sorted({"proof:" + x["proof"]["tool"] if isinstance(x.get("proof"), dict)
                                      else "semantic:" + x["semantic"]["judge"] if isinstance(x.get("semantic"), dict)
                                      else "log" for x in ev}),
                     "substrates": sorted({x.get("substrate", "synthetic") for x in ev}),
                     "tier": tier or "—", "not_covered": (fz or {}).get("not_covered") or [],
                     "formalization": (fz or {}).get("_path", ""), "claims": claim_rows,
                     "claims_declared": [{"id": c.get("id"), "check": c.get("check")} for c in (fz or {}).get("claims") or []
                                         if isinstance(c, dict)],
                     "last_human": (last or {}).get("human", ""), "state": state})
    uniq, seen = [], set()
    for x in findings:  # event_never_seen и evidence_thin повторяются
        key = (x.code, x.where, x.message)
        if key not in seen:
            seen.add(key)
            uniq.append(x)
    return rows, uniq


def assumptions(root: Path, registry: Path, logs: list[Path]) -> list[dict]:
    """Всё, что принято без проверки: аналог аксиом, которые Rattle печатает в вердикте.

    Одно ложное допущение обнуляет доказательства, которые на него опираются, поэтому
    список печатается целиком при каждом trace, а не прячется в шапках.
    """
    out = []
    for rid, r in sorted(load_registry(registry).items()):
        if r.get("status") == "assumed":
            out.append({"kind": "требование-допущение", "where": rid, "text": r.get("raw_text", "")})
    for m in scan(root)[0]:
        for a in m.assumes:
            out.append({"kind": "допущение модуля", "where": f"{m.id} ({m.path})", "text": a})
    live = {rid for rid, r in load_registry(registry).items() if r.get("status") in LIVE_STATUSES}
    for rid, fz in sorted(load_formalizations(root).items()):
        for t in fz.get("trends") or [] if rid in live and isinstance(fz.get("trends"), list) else []:
            if isinstance(t, dict):
                out.append({"kind": "подтверждено только на время прогона", "where": f"{rid}#{t.get('id')}",
                            "text": f"{t.get('text', '')} — дальше следит `trend` по расписанию"})
    seen = set()
    for lp in logs:
        for _, rec in iter_log(lp):
            pr = rec.get("proof") if rec else None
            if isinstance(pr, dict):
                for field_, label in (("axioms", "аксиома"), ("assumptions", "допущение"),
                                      ("trusted_base", "доверенная база"), ("not_covered", "не покрыто")):
                    for ax in pr.get(field_) or []:
                        key = (pr.get("tool"), field_, str(ax))
                        if key not in seen:
                            seen.add(key)
                            out.append({"kind": f"{label} доказательства ({pr.get('tool')})",
                                        "where": ", ".join(rec.get("req") or []), "text": str(ax)})
    return out


def _short(s: str, n: int = 90) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


MECHANICAL_CHECKS = ("test", "inline", "proof")
STRENGTHS = ("must", "should", "may")


def formalizability(rows: list[dict]) -> dict:
    """Доля утверждений, проверяемых механически, — всего и по силе требования.

    Важно, какая половина формализуется: простые утверждения (файл удалён, повторов ≥ 3)
    формализуются легче, чем смысл бизнес-правила. Поэтому доля считается и отдельно
    для must-требований: «механически 50% всего» при 20% в must — другая картина."""
    def count(claims):
        mech = sum(1 for c in claims if c.get("check") in MECHANICAL_CHECKS)
        return {"claims": len(claims), "mechanical": mech, "review": len(claims) - mech,
                "share": mech / len(claims) if claims else 0.0}
    decl = [c for r in rows for c in r.get("claims_declared") or []]
    out = count(decl)
    out["by_strength"] = {s: count([c for r in rows if r.get("strength") == s for c in r.get("claims_declared") or []])
                          for s in STRENGTHS}
    out["by_strength"] = {s: v for s, v in out["by_strength"].items() if v["claims"]}
    return out


def formalizability_line(fm: dict) -> str:
    parts = [f"{s}: {v['share']:.0%} из {v['claims']}" for s, v in fm["by_strength"].items()]
    return ("по силе требования — " + "; ".join(parts)) if parts else ""


def render_trace_md(rows: list[dict], logs: list[Path], assumed: list[dict] | None = None) -> str:
    ok = sum(r["state"].startswith("ok") for r in rows)
    out = ["# Трассировка требований", "",
           f"Требований в силе: {len(rows)}; закрыто: {ok}; логи: {', '.join(p.name for p in logs) or 'не заданы'}.", "",
           "✓ значит: требование закрыто доказательством указанного уровня и только в пределах своей формализации. "
           "Это не «проверено» вообще: что не покрыто — в последней колонке.", "",
           "| Требование | Сила | Текст | Уровень | Модули | Доказательств | Последнее (human) | Состояние | Не покрыто |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = "✓" if r["state"].startswith("ok") else "✗"
        nc = "; ".join(r["not_covered"]) if r["not_covered"] else ("формализации нет" if r["tier"] == "—" else "—")
        out.append(f"| {r['req']} | {r['strength']} | {_short(r['text'], 70)} | {r['tier']} | {', '.join(r['modules']) or '—'} | "
                   f"{r['evidence']} ({', '.join(r['kinds']) or '—'}) | {_short(r['last_human'], 60) or '—'} | {mark} {r['state']} | {_short(nc, 80)} |")
    fm = formalizability(rows)
    if fm["claims"]:
        out += ["", "## Утверждения", "",
                f"Утверждений: {fm['claims']}; проверяются тестом, в коде или доказательством: {fm['mechanical']} "
                f"({fm['share']:.0%}), точечным ревью: {fm['review']}. Это мера формализуемости требований проекта"
                + (f"; {formalizability_line(fm)}" if formalizability_line(fm) else "") + ". "
                "Важно, какая доля формализована: в must-требованиях она говорит о риске больше, чем общая.", "",
                "| Утверждение | Проверка | Текст | Состояние |", "|---|---|---|---|"]
        for r in rows:
            for c in r["claims"]:
                out.append(f"| {r['req']}#{c['id']} | {c['check']} | {_short(c['text'], 80)} | "
                           f"{'✓' if c['ok'] else '✗ ' + _short(c['why'], 90)} |")
    out += ["", "## Допущения", "",
            "Принято без проверки. Одно ложное допущение обнуляет доказательства, которые на него опираются: прочитай каждое.", ""]
    if assumed:
        out += [f"- **{a['kind']}**, {a['where']}: {a['text']}" for a in assumed]
    else:
        out.append("Нет.")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- contract-diff

STRENGTH_ORDER = {"must": 3, "should": 2, "may": 1}


HUMAN_RE = re.compile(r"^human:[a-z0-9][a-z0-9-]*$")
AGENT_RE = re.compile(r"^agent:[a-z0-9][a-z0-9-]*$")


def _blame_authors(path: Path) -> dict[int, str] | None:
    """Номер строки → e-mail автора по git blame; None, если файл не в git."""
    try:
        pr = subprocess.run(["git", "-C", str(path.parent), "blame", "--line-porcelain", "--", path.name],
                            capture_output=True, text=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    out, cur = {}, None
    for line in pr.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 3 and re.fullmatch(r"[0-9a-f]{40}", parts[0]):
            cur = int(parts[2])
        elif line.startswith("author-mail ") and cur is not None:
            out[cur] = line.split(" ", 1)[1].strip("<>").lower()
    return out


def load_approvals(path: Path | None, delegations: Path | None = None, approvers: Path | None = None,
                   today: str | None = None) -> tuple[dict[tuple[str, str], dict], list[Finding]]:
    """Одобрения в docs/approvals.jsonl: {code, target, by, reason}.

    Засчитывается только одобрение человека (`by: human:имя`). Агент (`agent:имя`) — только
    при действующем делегировании от человека в docs/delegations.jsonl. С --approvers
    автор строки по git blame обязан быть среди адресов этого человека. Это политика и
    аудит, а не криптография: подделать автора коммита можно, подписи здесь нет."""
    f: list[Finding] = []
    if not path or not path.is_file():
        return {}, f
    today = today or datetime.now().date().isoformat()
    dels = []
    if delegations and delegations.is_file():
        dels = [json.loads(l) for l in delegations.read_text(encoding="utf-8").splitlines() if l.strip()]
    who = json.loads(approvers.read_text(encoding="utf-8")) if approvers and approvers.is_file() else None
    blame = _blame_authors(path) if who is not None else None
    if who is not None and blame is None:
        f.append(Finding("WARN", "approval_unverified", path.name, "файл не в git: автора одобрений проверить нельзя"))
    out = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        a = json.loads(line)
        by, where = str(a.get("by", "")).strip(), f"{path.name}:{n}"
        if len(str(a.get("reason", "")).strip()) < 10:
            continue
        if AGENT_RE.match(by):
            d = next((d for d in dels if d.get("granted_to") == by and HUMAN_RE.match(str(d.get("granted_by", "")))
                      and a.get("code") in (d.get("scopes") or []) and not d.get("revoked")
                      and str(d.get("expires", "9999-12-31")) >= today), None)
            if d is None:
                f.append(Finding("BLOCK", "self_approval", where,
                                 f"{by} одобряет {a.get('code')} без действующего делегирования от человека"))
                continue
            a = {**a, "by": f"{by} по делегированию {d['granted_by']}"}
            human = d["granted_by"]
        elif HUMAN_RE.match(by):
            human = by
        else:
            f.append(Finding("WARN", "approval_bad_identity", where, f"by «{by}» не вида human:имя или agent:имя — не засчитано"))
            continue
        if who is not None and blame is not None:
            mail = blame.get(n, "")
            if mail not in [m.lower() for m in who.get(human, [])]:
                f.append(Finding("BLOCK", "approval_author_mismatch", where,
                                 f"строку записал {mail or 'неизвестно кто'}, а не {human} — не засчитано"))
                continue
        out[(a.get("code"), a.get("target"))] = a
    return out, f


def contract_diff(base: Path, root: Path, registry_rel: str, approvals: Path | None,
                  delegations: Path | None = None, approvers: Path | None = None) -> list[Finding]:
    """Ослабление контракта относительно базы. Правило из навыка Rattle: не получать «зелёное»
    ослаблением контракта; если обязательство не выполнить, назови его и причину."""
    raw: list[tuple[str, str, str, str]] = []  # (severity, code, target, message)
    old = {m.id: m for m in scan(base)[0]}
    new = {m.id: m for m in scan(root)[0]}
    for mid, o in sorted(old.items()):
        n = new.get(mid)
        if n is None:
            raw.append(("BLOCK", "module_removed", mid, f"модуль {mid} ({o.path}) исчез"))
            continue
        for r in sorted(set(o.req) - set(n.req)):
            raw.append(("BLOCK", "req_removed_from_header", f"{mid}:{r}", f"{mid} больше не ссылается на {r}"))
        for c in sorted(set(o.log_codes) - set(n.log_codes)):
            raw.append(("BLOCK", "log_code_removed", f"{mid}:{c}", f"{mid}: код события {c} убран из <log-codes>"))
        names = lambda m: {(EXPORT_NAME_RE.match(e) or [None, e])[1] for e in m.exports}
        for e in sorted(names(o) - names(n)):
            raw.append(("BLOCK", "export_removed", f"{mid}:{e}", f"{mid}: экспорт {e} убран"))
        for a in sorted(set(n.assumes) - set(o.assumes)):
            raw.append(("BLOCK", "assumption_added", f"{mid}:{a}", f"{mid}: новое допущение — обязательство снято с кода: «{_short(a)}»"))
        if o.purpose != n.purpose:
            raw.append(("WARN", "purpose_changed", mid, f"{mid}: назначение изменено — проверь, не стало ли оно уже"))
        for d in sorted(set(o.decisions) - set(n.decisions)):
            raw.append(("WARN", "decision_removed", f"{mid}:{d}", f"{mid} больше не ссылается на решение {d}"))
    oreg, nreg = base / registry_rel, root / registry_rel
    if oreg.is_file():
        o_reqs = load_registry(oreg)
        n_reqs = load_registry(nreg) if nreg.is_file() else {}
        for rid, o in sorted(o_reqs.items()):
            n = n_reqs.get(rid)
            if n is None:
                raw.append(("BLOCK", "req_deleted", rid, f"{rid} исчез из реестра — реестр только дописывается"))
                continue
            if o.get("status") in LIVE_STATUSES and n.get("status") not in LIVE_STATUSES:
                raw.append(("BLOCK", "req_status_weakened", rid, f"{rid}: {o.get('status')} → {n.get('status')}"))
            if STRENGTH_ORDER.get(n.get("strength"), 0) < STRENGTH_ORDER.get(o.get("strength"), 0):
                raw.append(("BLOCK", "req_strength_weakened", rid, f"{rid}: {o.get('strength')} → {n.get('strength')}"))
            if o.get("status") != "assumed" and n.get("status") == "assumed":
                raw.append(("BLOCK", "req_made_assumption", rid, f"{rid}: требование стало допущением — больше не проверяется"))
            if o.get("raw_text") != n.get("raw_text"):
                raw.append(("WARN", "req_revised", rid, f"{rid}: текст изменён (ревизия {o.get('rev')} → {n.get('rev')})"))
    of, nf = load_formalizations(base), load_formalizations(root)
    for rid, o in sorted(of.items()):
        n = nf.get(rid)
        if n is None:
            raw.append(("BLOCK", "formalization_deleted", rid, f"формализация {rid} удалена"))
        elif TIERS.get(n.get("tier"), -1) < TIERS.get(o.get("tier"), -1):
            raw.append(("BLOCK", "formalization_tier_lowered", rid, f"{rid}: уровень проверки {o.get('tier')} → {n.get('tier')}"))
        elif n.get("statement") != o.get("statement") or n.get("choices") != o.get("choices"):
            raw.append(("WARN", "formalization_changed", rid, f"{rid}: прочтение требования изменено — сверь выборы"))
        if n is None:
            continue
        ot, nt = ({t.get("id"): t for t in x.get("trends") or [] if isinstance(t, dict)} for x in (o, n))
        for tid, t in sorted(ot.items(), key=lambda kv: str(kv[0])):
            new_t = nt.get(tid)
            if new_t is None:
                raw.append(("BLOCK", "trend_removed", f"{rid}:{tid}", f"{rid}: условие на ряд {tid} убрано"))
                continue
            strip = lambda x: {k: v for k, v in x.items() if k not in ("text", "max")}
            tighter = trend_mod._num(t.get("max")) and trend_mod._num(new_t.get("max")) and new_t["max"] <= t["max"]
            if strip(t) != strip(new_t) or not tighter:
                raw.append(("BLOCK", "trend_weakened", f"{rid}:{tid}", f"{rid}: условие на ряд {tid} изменено или порог поднят"))
    oj, nj = load_judges(base), load_judges(root)
    for jid, o in sorted(oj.items()):
        n = nj.get(jid)
        if n is None:
            raw.append(("BLOCK", "judge_removed", jid, f"судья {jid} убран из {JUDGES_REL}"))
            continue
        ot, nt = o.get("threshold"), n.get("threshold")
        if isinstance(ot, (int, float)) and isinstance(nt, (int, float)) and nt < ot:
            raw.append(("BLOCK", "judge_threshold_lowered", jid,
                        f"{jid}: порог {ot} → {nt} — больше вердиктов засчитывается без нового замера"))
        if json.dumps(o.get("measured"), sort_keys=True, ensure_ascii=False) != \
                json.dumps(n.get("measured"), sort_keys=True, ensure_ascii=False):
            raw.append(("BLOCK", "judge_measurement_changed", jid,
                        f"{jid}: замер судьи изменён — нужен новый прогон measure.py и одобрение"))
    for jid in sorted(set(nj) - set(oj)):
        raw.append(("BLOCK", "judge_added", jid, f"новый судья {jid} в {JUDGES_REL} — доверенная часть выросла"))
    appr, out = load_approvals(approvals, delegations, approvers)
    for sev, code, target, msg in raw:
        a = appr.get((code, target))
        if a and sev == "BLOCK":
            out.append(Finding("WARN", code, target, f"{msg} — одобрено: {a['by']}, «{_short(a['reason'], 70)}»"))
        else:
            out.append(Finding(sev, code, target, msg))
    return out


def materialize_ref(root: Path, ref: str, dest: Path) -> Path:
    top = Path(subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                              capture_output=True, text=True, check=True).stdout.strip())
    rel = root.resolve().relative_to(top.resolve())
    arch = subprocess.run(["git", "-C", str(top), "archive", "--format=tar", ref, "--", str(rel) if str(rel) != "." else "."],
                          capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=arch, check=True)
    return dest / rel


# ---------------------------------------------------------------- sabotage

MARKER_RE = re.compile(r"\bREQ-\d+\b")
COMMENT_TAIL_RE = re.compile(r"(?:#|//|--)([^\"'\n]*)$")


def comment_markers(line: str) -> list[str]:
    """REQ-NNNN только из комментария в конце строки, а не из строковых литералов вроде req=["REQ-0001"]."""
    m = COMMENT_TAIL_RE.search(line)
    return MARKER_RE.findall(m.group(1)) if m else []


def sabotage(root: Path, registry_rel: str, log_rel: str, scenario: str, timeout: int) -> tuple[list[dict], list[Finding]]:
    """Сломать код нарочно и убедиться, что трассировка краснеет (совет из навыка Rattle:
    «контракт может быть слишком слабым и всё равно доказываться»).

    Для каждой строки модуля с маркером REQ-NNNN живого требования: копия проекта без этой
    строки → сценарий → trace. Если требование осталось закрытым, доказательство не привязано
    к коду, который его выполняет."""
    modules, _, _ = scan(root)
    live = {rid for rid, r in load_registry(root / registry_rel).items()
            if r.get("kind", "requirement") in OBLIGATION_KINDS and r.get("status") in LIVE_STATUSES}
    targets = []
    for m in modules:
        lines = (root / m.path).read_text(encoding="utf-8").splitlines(keepends=True)
        start = len(lines) - m.body.count("\n") - (0 if m.body.endswith("\n") or not m.body else 1)
        for i in range(max(start, 0), len(lines)):
            for rid in comment_markers(lines[i]):
                if rid in live:
                    targets.append((m.path, i, rid, lines[i].strip()))

    def run(copy: Path) -> tuple[str, dict[str, str]]:
        log = copy / log_rel
        if log.exists():
            log.unlink()  # старое доказательство не должно пережить саботаж
        cmd = [x.replace("{root}", str(copy)) for x in shlex.split(scenario)]
        try:
            pr = subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=timeout,
                                env={**os.environ, "GRACE_ROOT": str(copy)})
        except subprocess.TimeoutExpired:
            return "timeout", {}
        if pr.returncode != 0 or not log.is_file():
            return "crash", {}
        rows, _ = trace(copy, copy / registry_rel, [log])
        return "ran", {r["req"]: r["state"] for r in rows}

    findings: list[Finding] = []
    results = []
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "base"
        shutil.copytree(root, base, ignore=shutil.ignore_patterns("__pycache__"))
        status, states = run(base)
        if status != "ran" or any(not s.startswith("ok") for s in states.values()):
            findings.append(Finding("BLOCK", "baseline_red", str(root),
                                    f"без саботажа сценарий не зелёный ({status}, {states}): сначала закрой trace"))
            return results, findings
        for n, (rel, idx, rid, text) in enumerate(targets):
            copy = Path(td) / f"m{n}"
            shutil.copytree(root, copy, ignore=shutil.ignore_patterns("__pycache__"))
            f = copy / rel
            lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
            del lines[idx]
            f.write_text("".join(lines), encoding="utf-8")
            status, states = run(copy)
            if status != "ran":
                verdict = f"убит ({status})"
            elif states.get(rid, "").startswith("ok"):
                verdict = "выжил"
                findings.append(Finding("BLOCK", "sabotage_survived", f"{rel}:{idx + 1}",
                                        f"{rid}: строка «{_short(text, 60)}» удалена, а trace по-прежнему зелёный — "
                                        "доказательство не зависит от кода, который выполняет требование"))
            else:
                verdict = "убит (trace)"
            if status == "crash":
                findings.append(Finding("WARN", "sabotage_crash", f"{rel}:{idx + 1}",
                                        f"{rid}: без строки сценарий падает — сигнал слабый, поставь маркер на строку, удаление которой не ломает синтаксис"))
            results.append({"req": rid, "where": f"{rel}:{idx + 1}", "line": text, "verdict": verdict})
    if not targets:
        findings.append(Finding("WARN", "no_markers", str(root), "нет маркеров REQ-NNNN в коде модулей — саботировать нечего"))
    return results, findings


# ---------------------------------------------------------------- isolation

IMPORT_RE = re.compile(r"^\s*(?:from\s+([A-Za-z_][\w.]*)\s+import|import\s+([A-Za-z_][\w.]*(?:\s*,\s*[A-Za-z_][\w.]*)*))", re.M)


def isolation(root: Path, checkers_rel: str, src_rel: str) -> list[Finding]:
    """Чекеры не импортируют проверяемый код (Rattle: спецификации не зависят от proofs/).

    Читать исходник как данные можно; импортировать — нет: тогда проверяющий исполняет
    то, что проверяет, и разделяет его ошибки."""
    src, chk = root / src_rel, root / checkers_rel
    names = {src.name}
    if src.is_dir():
        for x in src.iterdir():
            if x.is_dir() and any(x.rglob("*.py")):
                names.add(x.name)
            elif x.suffix == ".py":
                names.add(x.stem)
    out = []
    if not chk.is_dir():
        return [Finding("WARN", "no_checkers", checkers_rel, "каталога чекеров нет")]
    for f in sorted(chk.rglob("*.py")):
        text = f.read_text(encoding="utf-8")
        for mm in IMPORT_RE.finditer(text):
            mods = [mm.group(1)] if mm.group(1) else [s.strip() for s in mm.group(2).split(",")]
            for mod in mods:
                if mod.split(".")[0] in names:
                    line = text[: mm.start()].count("\n") + 1
                    out.append(Finding("BLOCK", "checker_imports_impl", f"{f.relative_to(root).as_posix()}:{line}",
                                       f"чекер импортирует проверяемый код ({mod}); читай исходник или лог как данные"))
        if re.search(r"sys\.path\.(insert|append)\([^)]*" + re.escape(src_rel), text):
            out.append(Finding("WARN", "checker_path_hack", f.relative_to(root).as_posix(),
                               f"чекер добавляет {src_rel} в sys.path — вероятно, ради импорта реализации"))
    return out


# ---------------------------------------------------------------- formalize

def formalize_skeleton(root: Path, registry: Path, rid: str, tier: str, choices_from: Path | None) -> Path:
    """Заготовка формализации: хэш текста, пустые ответы. Без ответов и одобрения человека trace её не примет."""
    reqs = load_registry(registry)
    if rid not in reqs:
        raise ValueError(f"{rid} нет в реестре")
    choices = []
    if choices_from and choices_from.is_file():
        choices = [{**c, "chosen": "", "by": ""} for c in json.loads(choices_from.read_text(encoding="utf-8"))]
    rec = {"req": rid, "req_text": reqs[rid].get("raw_text", ""), "req_text_sha256": text_sha256(reqs[rid].get("raw_text", "")),
           "tier": tier, "statement": "", "choices": choices or [{"question": "", "options": [], "chosen": "", "by": ""}],
           "not_covered": [], "approved_by": ""}
    out = root / FORMALIZATIONS_REL / f"{rid}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise ValueError(f"{out} уже есть — правь его, а не перезаписывай")
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


# ---------------------------------------------------------------- gate и brief

def gate(root: Path, profile: str, registry_rel: str, logs: list[Path], build: str | None, min_substrate: str | None,
         base_ref: str | None, scenario: str | None, log_rel: str, checkers_rel: str, src_rel: str,
         approvals_rel: str, delegations_rel: str, approvers_rel: str | None,
         review_logs: list[Path] | None = None) -> tuple[list[dict], list[Finding]]:
    """«Готово» — это когда прошли гейты, а не когда агент так сказал: одна команда, один код выхода."""
    steps: list[dict] = []
    allf: list[Finding] = []

    def step(name: str, findings: list[Finding] | None, note: str = ""):
        if findings is None:
            steps.append({"step": name, "state": "пропущен", "note": note})
            return
        b = sum(x.severity == "BLOCK" for x in findings)
        steps.append({"step": name, "state": "красный" if b else "зелёный", "blocking": b,
                      "warnings": len(findings) - b, "note": note})
        allf.extend(Finding(x.severity, x.code, f"[{name}] {x.where}", x.message) for x in findings)

    step("lint", lint(root, 800, False, profile == "strict")[1], f"профиль {profile}")
    step("agents-md", agents_md(root, "AGENTS.md", True))
    reg = root / registry_rel
    if reg.is_file() and logs:
        step("trace", trace(root, reg, logs, build, min_substrate, review_logs=review_logs)[1])
    else:
        step("trace", None, "нет реестра или лога")
    if len(logs) > 1:
        step("log-check: потери", loss_findings(logs), "все файлы вместе")
    for lp in logs:
        step(f"log-check {lp.name}", check_log(lp, {m.id: m for m in scan(root)[0]},
                                               load_registry(reg) if reg.is_file() else None, load_formalizations(root),
                                               losses_too=len(logs) == 1))
    if base_ref:
        with tempfile.TemporaryDirectory() as td:
            try:
                base = materialize_ref(root, base_ref, Path(td))
                step("contract-diff", contract_diff(base, root, registry_rel, root / approvals_rel,
                                                    root / delegations_rel, root / approvers_rel if approvers_rel else None))
            except (subprocess.CalledProcessError, ValueError) as e:
                step("contract-diff", [Finding("BLOCK", "base_unavailable", base_ref, str(e))])
    else:
        step("contract-diff", None, "не задан --base-ref")
    if (root / checkers_rel).is_dir():
        step("isolation", isolation(root, checkers_rel, src_rel))
    else:
        step("isolation", None, f"нет каталога {checkers_rel}")
    if scenario and reg.is_file():
        step("sabotage", sabotage(root, registry_rel, log_rel, scenario, 120)[1])
    else:
        step("sabotage", None, "не задан --scenario")
    return steps, allf


BRIEF_BEGIN = "<!-- grace7:brief — сгенерировано `grace7.py brief`, руками не править -->"
BRIEF_END = "<!-- grace7:brief-end -->"
KI_RE = re.compile(r"^##\s+(KI-\d+)\s*[—-]\s*(.+)$", re.M)


def known_issues(root: Path) -> list[dict]:
    f = root / "docs" / "known-issues.md"
    if not f.is_file():
        return []
    text = f.read_text(encoding="utf-8")
    out = []
    marks = list(KI_RE.finditer(text))
    for i, m in enumerate(marks):
        chunk = text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)]
        sm = re.search(r"Статус:\s*(.+)", chunk)
        out.append({"id": m.group(1), "title": m.group(2).strip(), "status": (sm.group(1).strip() if sm else "")})
    return out


def render_brief(root: Path, registry_rel: str, logs: list[Path]) -> str:
    modules = scan(root)[0]
    adrs = load_adrs(root)
    reg = root / registry_rel
    out = [BRIEF_BEGIN, "", "# Состояние проекта (бриф для любой сессии)", "",
           "Источник истины — шапки модулей, реестр требований, решения и лог прогона. Этот блок пересобирается командой `grace7.py brief`.", ""]
    out.append(f"- Модулей со шапкой: {len(modules)}. Описание каждой папки — в её `AGENTS.md`.")
    if reg.is_file():
        reqs = load_registry(reg)
        live = [r for r in reqs.values() if r.get("status") in LIVE_STATUSES and r.get("kind", "requirement") in OBLIGATION_KINDS]
        out.append(f"- Требований в силе: {len(live)} (реестр `{registry_rel}`).")
        if logs:
            rows, f = trace(root, reg, logs)
            closed = sum(r["state"].startswith("ok") for r in rows)
            out.append(f"- Закрыто доказательствами по логу {', '.join(l.name for l in logs)}: {closed} из {len(rows)}.")
            fm = formalizability(rows)
            if fm["claims"]:
                out.append(f"- Утверждений в графах требований: {fm['claims']}; механически проверяемых: {fm['share']:.0%}, "
                           f"точечного ревью: {fm['review']}"
                           + (f"; {formalizability_line(fm)}" if formalizability_line(fm) else "") + ".")
            opened = [x for x in f if x.severity == "BLOCK"]
            if opened:
                out += ["", "## Открытые обязательства", ""] + [f"- {x.code} {x.where}: {x.message}" for x in opened]
        else:
            out.append("- Лог прогона не задан: закрытость требований неизвестна.")
    acc = [a for a in adrs.values() if a.status == "принято"]
    other = [a for a in adrs.values() if a.status != "принято"]
    if adrs:
        out += ["", "## Решения", ""] + [f"- {a.id} — {a.title} (`{a.path}`)" for a in acc]
        out += [f"- ~~{a.id} — {a.title}~~ ({a.status}{' → ' + a.superseded_by if a.superseded_by else ''})" for a in other]
    ki = known_issues(root)
    open_ki = [k for k in ki if not k["status"].lower().startswith("закрыт")]
    if ki:
        out += ["", "## Известные проблемы", ""]
        out += [f"- {k['id']} — {k['title']} ({k['status'] or 'статус не указан'})" for k in open_ki] or ["- Открытых нет."]
        out.append(f"- Закрытых: {len(ki) - len(open_ki)} (`docs/known-issues.md`).")
    out += ["", "## Как принять изменение", "",
            "`python3 tools/grace7/grace7.py --root . gate --log <run.jsonl> --base-ref origin/main` — «готово» только при коде выхода 0.",
            "Не ослабляй контракт ради зелёного; открытое обязательство назови.", "", BRIEF_END]
    return "\n".join(out) + "\n"


def brief(root: Path, registry_rel: str, logs: list[Path], name: str, check: bool) -> list[Finding]:
    target = root / name
    existing = target.read_text(encoding="utf-8") if target.exists() else None
    block = render_brief(root, registry_rel, logs)
    if existing is None:
        new = block
    elif BRIEF_BEGIN in existing and BRIEF_END in existing:
        a, b = existing.index(BRIEF_BEGIN), existing.index(BRIEF_END) + len(BRIEF_END)
        tail = existing[b:]
        new = existing[:a] + block + (tail[1:] if tail.startswith("\n") else tail)
    else:
        new = block + "\n" + existing  # бриф — первым: с него стартует сессия
    if check:
        return [] if new == existing else [Finding("BLOCK", "brief_stale", name, "бриф устарел: запусти `brief` без --check")]
    if new != existing:
        target.write_text(new, encoding="utf-8")
    return []


# ---------------------------------------------------------------- CLI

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
    p = sub.add_parser("trace", help="требование → модуль → доказательство в логе")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl", help="реестр требований (относительно --root)")
    p.add_argument("--log", action="append", default=[], help="JSONL-лог прогона; можно несколько")
    p.add_argument("--md", help="записать матрицу трассировки в Markdown")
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
    p.add_argument("--require", default="trace",
                   help=f"обязательные шаги через запятую ({', '.join(GATE_STEPS)}); пропуск — код выхода 3. По умолчанию trace; '' — ничего")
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
        return report(agents_md(root, a.name, a.check), a.json)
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
        return report(findings, a.json, {"requirements": len(rows), "closed": sum(r["state"].startswith("ok") for r in rows),
                                         "assumptions": len(assumed)})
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
        required = [s.strip() for s in a.require.split(",") if s.strip()] if a.require else []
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
                               review_logs=rlogs)
        missing_req = [s["step"] for s in steps if s["state"] == "пропущен" and s["step"] in required]
        for s in steps:
            if s["step"] in missing_req:
                s["state"] = "НЕ ЗАПУЩЕН"
                s["note"] += " — шаг обязателен (--require)"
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
        import logdb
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
