# <module-contract id="M-G7-GATES" version="1.0.0" role="lib">
#   <purpose>Единый гейт и бриф проекта</purpose>
#   <depends>M-G7-CONTRACT M-G7-CORE M-G7-HEADERS M-G7-LOGS M-G7-PASSPORT M-G7-PROBES M-G7-PROJECTIONS M-G7-QUALITY M-G7-REGISTRY M-G7-TRACING</depends>
#   <export>gate</export>
#   <export>known_issues</export>
#   <export>render_brief</export>
#   <export>brief</export>
# </module-contract>
"""Единый гейт и бриф проекта."""
from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

from .contract import contract_diff, materialize_ref
from . import passport as passport_mod
from .core import Finding, LIVE_STATUSES, OBLIGATION_KINDS
from .headers import lint, load_adrs, scan
from .logs import check_log, loss_findings
from .probes import isolation, sabotage
from .projections import agents_md
from .quality import check_quality
from .registry import load_formalizations, load_registry
from .tracing import formalizability, formalizability_line, trace

GATE_STEPS = ("lint", "agents-md", "trace", "claims", "contract-diff", "isolation", "sabotage")


def gate(root: Path, profile: str, registry_rel: str, logs: list[Path], build: str | None, min_substrate: str | None,
         base_ref: str | None, scenario: str | None, log_rel: str, checkers_rel: str, src_rel: str,
         approvals_rel: str, delegations_rel: str, approvers_rel: str | None,
         review_logs: list[Path] | None = None, passport: dict | None = None) -> tuple[list[dict], list[Finding]]:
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

    if passport is not None:
        step("passport", passport_mod.check(passport, passport_mod.measure(root, root / registry_rel)),
             f"уровень {passport_mod.LEVELS.get(passport.get('level'), 'не выбран')}")
    step("lint", lint(root, 800, False, profile == "strict")[1], f"профиль {profile}")
    step("agents-md", agents_md(root, "AGENTS.md", True))
    reg = root / registry_rel
    if reg.is_file() and logs:
        step("trace", trace(root, reg, logs, build, min_substrate, bool(passport and passport.get("level") == "full"),
                            review_logs=review_logs)[1])
    else:
        step("trace", None, "нет реестра или лога")
    if reg.is_file() and any(fz.get("claims") for fz in load_formalizations(root).values()):
        stat, found = check_quality(root, reg, logs, bool(passport and passport.get("level") == "full"))
        step("claims", found, f"с контрпримером {stat['with_counterexample']} из {stat['requirements']}")
    else:
        step("claims", None, "нет утверждений в формализациях")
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
    card = passport_mod.load(root)
    if card is not None:
        out += ["", *passport_mod.brief_lines(card)]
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
            "`python3 tools/grace7/grace7.py --root . gate --log <run.jsonl> --base-ref origin/main` — «проверено» только при коде выхода 0.",
            "Проверено — ещё не «можно выпускать»: это решает человек, `grace7.py acceptance-check`.",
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
