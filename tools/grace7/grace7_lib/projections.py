# <module-contract id="M-G7-PROJECTIONS" version="1.0.0" role="lib">
#   <purpose>Собирает AGENTS.md по папкам из шапок</purpose>
#   <depends>M-G7-CORE M-G7-HEADERS</depends>
#   <export>render_block</export>
#   <export>merge</export>
#   <export>agents_md</export>
# </module-contract>
"""Собирает AGENTS.md по папкам из шапок."""
from __future__ import annotations

import re
from pathlib import Path

from .core import Finding, Module
from .headers import Adr, load_adrs, scan

BEGIN = "<!-- grace7:begin — сгенерировано `grace7.py agents-md`, руками не править -->"
END = "<!-- grace7:end -->"
COMPACT = "<!-- grace7:compact -->"  # строка в самом блоке: режим помнит файл, а не команда, поэтому --check и gate его знают
LIMIT = 12_000  # знаков на файл; порог наш, не измерен
OVERVIEW_RE = re.compile(r"<!-- grace7:overview -->(.*?)<!-- /grace7:overview -->", re.S)
MODULE_RE = re.compile(r"(?<![\w-])M-[A-Z0-9]+(?:-[A-Z0-9]+)*(?![\w-])")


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


def render_compact(folder: str, modules: list[Module]) -> str:
    """По строке на модуль: имя, файл, назначение. Остальное агент находит по id через grep в шапке."""
    here = sorted((m for m in modules if Path(m.path).parent.as_posix() == folder), key=lambda m: m.path)
    out = [BEGIN, COMPACT, "", f"# Модули папки `{folder}/`" if folder != "." else "# Модули корня проекта", ""]
    out += [f"- {m.id} — `{Path(m.path).name}`: {m.purpose}" for m in here]
    out += ["", "Экспорт, связи, требования и коды событий — в шапке `<module-contract>` файла; ищи по id модуля.", "", END]
    return "\n".join(out) + "\n"


def overview_findings(text: str, rel: str, by_id: dict[str, Module]) -> list[Finding]:
    """Обзор пишет модель, и сверить его смысл программа не может. Может — что названные модули существуют."""
    named = {i for part in OVERVIEW_RE.findall(text) for i in MODULE_RE.findall(part)}
    return [Finding("BLOCK", "overview_unknown_module", rel, f"в обзоре назван {i}, такого модуля нет: обзор устарел или выдуман")
            for i in sorted(named - set(by_id))]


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


def agents_md(root: Path, name: str, check: bool, compact: bool = False) -> list[Finding]:
    modules, findings, _ = scan(root)
    by_id = {m.id: m for m in modules}
    adrs = load_adrs(root)
    folders = sorted({Path(m.path).parent.as_posix() for m in modules})
    for folder in folders:
        target = root / folder / name
        existing = target.read_text(encoding="utf-8") if target.exists() else None
        full = render_block(folder, modules, by_id, adrs)
        short = COMPACT in (existing or "") or (compact and len(full) > LIMIT)
        new = merge(existing, render_compact(folder, modules) if short else full)
        rel = (Path(folder) / name).as_posix()
        findings += overview_findings(new, rel, by_id)
        if len(new) > LIMIT:
            hint = "раздели папку" if short else "собери с --compact и добавь короткий обзор"
            findings.append(Finding("WARN", "agents_md_large", rel, f"{len(new)} знаков при пороге {LIMIT}: агент получает этот файл целиком; {hint}"))
        if check:
            if existing != new:
                findings.append(Finding("BLOCK", "agents_md_stale", rel, "проекция устарела: запусти `agents-md` без --check"))
        elif existing != new:
            target.write_text(new, encoding="utf-8")
            if existing is not None and BEGIN not in existing:
                findings.append(Finding("WARN", "agents_md_handwritten", rel,
                                        "рукописный файл сохранён, сгенерированный блок дописан в конец"))
    return findings
