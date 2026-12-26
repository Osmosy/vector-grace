# <module-contract id="M-G7-HEADERS" version="1.0.0" role="lib">
#   <purpose>Читает шапки module-contract, проверяет их ссылки и решения ADR</purpose>
#   <depends>M-G7-CORE</depends>
#   <export>extract_header</export>
#   <export>parse_module</export>
#   <export>iter_sources</export>
#   <export>scan</export>
#   <export>body_checks</export>
#   <export>Adr</export>
#   <export>load_adrs</export>
#   <export>decision_checks</export>
#   <export>lint</export>
# </module-contract>
"""Читает шапки module-contract, проверяет их ссылки и решения ADR."""
from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .core import CODE_RE, Finding, HEADER_SCAN_LINES, ID_RE, Module, REQ_RE, SKIP_DIRS, SOURCE_EXT, _split

PREFIX_RE = re.compile(r"^\s*(?:#+|//+|--|;+|/\*+|\*/|\*)?\s?")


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
