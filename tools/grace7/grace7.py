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

Зависимостей нет: только stdlib, Python 3.10+.

Коды выхода: 0 чисто (предупреждения допустимы), 1 блокирующие находки,
2 плохой вход.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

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
EXIT_OK, EXIT_BLOCK, EXIT_BAD_INPUT = 0, 1, 2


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

def render_block(folder: str, modules: list[Module], by_id: dict[str, Module]) -> str:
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
    folders = sorted({Path(m.path).parent.as_posix() for m in modules})
    for folder in folders:
        target = root / folder / name
        existing = target.read_text(encoding="utf-8") if target.exists() else None
        new = merge(existing, render_block(folder, modules, by_id))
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


def check_log(path: Path, by_id: dict[str, Module] | None) -> list[Finding]:
    findings: list[Finding] = []
    seqs: set[int] = set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        where = f"{path.name}:{n}"
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as e:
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
            elif rec["seq"] in seqs:
                findings.append(Finding("BLOCK", "duplicate_seq", where, f"seq {rec['seq']} повторяется"))
            else:
                seqs.add(rec["seq"])
        if "build" in rec and (not isinstance(rec["build"], str) or not rec["build"].strip()):
            findings.append(Finding("BLOCK", "bad_build", where, "build — непустая строка (коммит или хэш исходников)"))
        if "proof" in rec:
            pr = rec["proof"]
            if not (isinstance(pr, dict) and isinstance(pr.get("tool"), str) and isinstance(pr.get("verdict_sha256"), str)
                    and isinstance(pr.get("axioms", []), list)):
                findings.append(Finding("BLOCK", "bad_proof", where, "proof — объект {tool, verdict_sha256, axioms: []}"))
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
    return findings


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


def trace(root: Path, registry: Path, logs: list[Path], build: str | None = None) -> tuple[list[dict], list[Finding]]:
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
    stale: dict[str, int] = {}
    seen_events: set[tuple[str, str]] = set()
    for lp in logs:
        for line in lp.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            seen_events.add((rec.get("module"), rec.get("event")))
            if rec.get("evidence") is True:
                for r in rec.get("req") or []:
                    if build is not None and rec.get("build") != build:
                        stale[r] = stale.get(r, 0) + 1  # доказательство не этой сборки не засчитывается
                        continue
                    evidence.setdefault(r, []).append(rec)
                    if not rec.get("detail") and not rec.get("proof"):
                        findings.append(Finding("WARN", "evidence_thin", r,
                                                f"доказательство {rec.get('event')} без detail: проверить, что оно говорит не меньше, чем кажется"))
    rows = []
    for rid in sorted(live):
        r = live[rid]
        mods = by_req.get(rid, [])
        ev = evidence.get(rid, [])
        last = max(ev, key=lambda x: x.get("ts", "")) if ev else None
        state = "ok"
        if not mods:
            state = "нет модуля"
            findings.append(Finding("BLOCK", "req_no_module", rid,
                                    f"требование в силе, но ни одна шапка не ссылается на него: «{_short(r.get('raw_text', ''))}»"))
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
                     "kinds": sorted({"proof:" + x["proof"]["tool"] if isinstance(x.get("proof"), dict) else "log" for x in ev}),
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
    seen = set()
    for lp in logs:
        for line in lp.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            pr = rec.get("proof") if isinstance(rec, dict) else None
            if isinstance(pr, dict):
                for ax in pr.get("axioms") or []:
                    key = (pr.get("tool"), str(ax))
                    if key not in seen:
                        seen.add(key)
                        out.append({"kind": f"аксиома доказательства ({pr.get('tool')})",
                                    "where": ", ".join(rec.get("req") or []), "text": str(ax)})
    return out


def _short(s: str, n: int = 90) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def render_trace_md(rows: list[dict], logs: list[Path], assumed: list[dict] | None = None) -> str:
    ok = sum(r["state"].startswith("ok") for r in rows)
    out = ["# Трассировка требований", "",
           f"Требований в силе: {len(rows)}; закрыто: {ok}; логи: {', '.join(p.name for p in logs) or 'не заданы'}.", "",
           "| Требование | Сила | Текст | Модули | Доказательств | Последнее (human) | Состояние |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = "✓" if r["state"].startswith("ok") else "✗"
        out.append(f"| {r['req']} | {r['strength']} | {_short(r['text'], 70)} | {', '.join(r['modules']) or '—'} | "
                   f"{r['evidence']} ({', '.join(r['kinds']) or '—'}) | {_short(r['last_human'], 60) or '—'} | {mark} {r['state']} |")
    out += ["", "## Допущения", "",
            "Принято без проверки. Одно ложное допущение обнуляет доказательства, которые на него опираются: прочитай каждое.", ""]
    if assumed:
        out += [f"- **{a['kind']}**, {a['where']}: {a['text']}" for a in assumed]
    else:
        out.append("Нет.")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- contract-diff

STRENGTH_ORDER = {"must": 3, "should": 2, "may": 1}


def load_approvals(path: Path | None) -> dict[tuple[str, str], dict]:
    """Одобрения человека: docs/approvals.jsonl, {code, target, by, reason}."""
    if not path or not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        a = json.loads(line)
        if str(a.get("by", "")).strip() and len(str(a.get("reason", "")).strip()) >= 10:
            out[(a.get("code"), a.get("target"))] = a
    return out


def contract_diff(base: Path, root: Path, registry_rel: str, approvals: Path | None) -> list[Finding]:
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
    appr = load_approvals(approvals)
    out = []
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


# ---------------------------------------------------------------- CLI

def report(findings: list[Finding], as_json: bool, extra: dict | None = None) -> int:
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
        print(f"итог: блокирующих {len(blocks)}, предупреждений {len(findings) - len(blocks)}")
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
    p = sub.add_parser("contract-diff", help="ослабление контракта относительно базы")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--base-ref", help="git-ревизия базы, например origin/main")
    g.add_argument("--base-dir", help="каталог с базовой версией проекта")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--approvals", default="docs/approvals.jsonl", help="одобрения человека (относительно --root)")
    p = sub.add_parser("sabotage", help="удалить строки с маркерами REQ и проверить, что trace краснеет")
    p.add_argument("--scenario", required=True, help="команда прогона; {root} — путь к копии проекта")
    p.add_argument("--log", default="logs/run.jsonl", help="куда сценарий пишет лог (относительно корня)")
    p.add_argument("--registry", default="docs/requirements-registry.jsonl")
    p.add_argument("--timeout", type=int, default=120)
    p = sub.add_parser("isolation", help="чекеры не импортируют проверяемый код")
    p.add_argument("--checkers", default="checkers")
    p.add_argument("--src", default="src")
    p = sub.add_parser("log-check", help="проверить JSONL-конверт лога")
    p.add_argument("log")
    p.add_argument("--no-headers", action="store_true", help="не сверять module/event со шапками")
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
        reg = Path(a.registry) if Path(a.registry).is_absolute() else root / a.registry
        logs = [Path(x) for x in a.log]
        missing = [str(x) for x in [reg, *logs] if not x.is_file()]
        if missing:
            print("нет файла: " + ", ".join(missing), file=sys.stderr)
            return EXIT_BAD_INPUT
        rows, findings = trace(root, reg, logs, a.build)
        assumed = assumptions(root, reg, logs)
        if a.md:
            Path(a.md).write_text(render_trace_md(rows, logs, assumed), encoding="utf-8")
        return report(findings, a.json, {"requirements": len(rows), "closed": sum(r["state"].startswith("ok") for r in rows),
                                         "assumptions": len(assumed)})
    if a.cmd == "contract-diff":
        appr = root / a.approvals
        if a.base_dir:
            base = Path(a.base_dir)
            if not base.is_dir():
                print(f"нет каталога {base}", file=sys.stderr)
                return EXIT_BAD_INPUT
            return report(contract_diff(base, root, a.registry, appr), a.json)
        with tempfile.TemporaryDirectory() as td:
            try:
                base = materialize_ref(root, a.base_ref, Path(td))
            except (subprocess.CalledProcessError, ValueError) as e:
                print(f"не удалось достать {a.base_ref}: {e}", file=sys.stderr)
                return EXIT_BAD_INPUT
            return report(contract_diff(base, root, a.registry, appr), a.json)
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
        log = Path(a.log)
        if not log.is_file():
            print(f"нет файла {log}", file=sys.stderr)
            return EXIT_BAD_INPUT
        by_id = None if a.no_headers else {m.id: m for m in scan(root)[0]}
        return report(check_log(log, by_id), a.json)
    return EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
