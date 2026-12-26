# <module-contract id="M-G7-PROBES" version="1.0.0" role="lib">
#   <purpose>Саботаж, изоляция чекеров и заготовка формализации</purpose>
#   <depends>M-G7-CORE M-G7-HEADERS M-G7-REGISTRY M-G7-TRACING</depends>
#   <export>comment_markers</export>
#   <export>sabotage</export>
#   <export>isolation</export>
#   <export>formalize_skeleton</export>
# </module-contract>
"""Саботаж, изоляция чекеров и заготовка формализации."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

from .core import Finding, LIVE_STATUSES, OBLIGATION_KINDS, _short, text_sha256
from .headers import scan
from .registry import FORMALIZATIONS_REL, load_registry
from .tracing import trace

MARKER_RE = re.compile(r"\bREQ-\d+\b")
COMMENT_TAIL_RE = re.compile(r"(?:#|//|--)([^\"'\n]*)$")


def comment_markers(line: str) -> list[str]:
    """REQ-NNNN только из комментария в конце строки, а не из строковых литералов вроде req=["REQ-NNNN"]."""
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
