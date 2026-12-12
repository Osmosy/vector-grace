#!/usr/bin/env python3
"""grace7 — шапки модулей, проекции графа в AGENTS.md по папкам, проверка JSON-конверта логов.

Это реализация репозитория vector-grace, а не код автора GRACE. Она воплощает три
тезиса из его поста о GRACE 7 (декабрь 2026) так, как мы их поняли:

1. Контракт живёт только в шапке модуля, в стандартном XML.
2. Граф приложения не материализуется файлом: линтер проверяет, что все логические
   ссылки в шапках разрешаются, а агенты получают проекции — AGENTS.md в каждой папке
   с модулями, синтезированный из шапок.
3. Лог — JSONL-конверт с классификаторами, а не плоские строки.

Зависимостей нет: только stdlib, Python 3.10+.

Коды выхода: 0 чисто (предупреждения допустимы), 1 блокирующие находки,
2 плохой вход.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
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
        m, f = parse_module(rel, text)
        findings += f
        if m:
            modules.append(m)
        elif not f:
            headerless.append(rel)
    return modules, findings, headerless


def lint(root: Path, max_lines: int, require_header: bool) -> tuple[list[Module], list[Finding]]:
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
        if m.lines > max_lines:
            findings.append(Finding("WARN", "module_too_large", m.path,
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
    p = sub.add_parser("agents-md", help="собрать проекции AGENTS.md по папкам")
    p.add_argument("--name", default="AGENTS.md")
    p.add_argument("--check", action="store_true", help="только проверить актуальность, ничего не писать")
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
        print(json.dumps([m.__dict__ for m in modules], ensure_ascii=False, indent=2))
        return EXIT_BLOCK if any(f.severity == "BLOCK" for f in findings) else EXIT_OK
    if a.cmd == "lint":
        modules, findings = lint(root, a.max_lines, a.require_header)
        return report(findings, a.json, {"modules": len(modules)})
    if a.cmd == "agents-md":
        return report(agents_md(root, a.name, a.check), a.json)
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
