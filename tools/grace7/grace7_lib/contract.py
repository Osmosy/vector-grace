# <module-contract id="M-G7-CONTRACT" version="1.0.0" role="lib">
#   <purpose>Находит ослабление контракта относительно базы и проверяет одобрения</purpose>
#   <depends>M-G7-CORE M-G7-HEADERS M-G7-JUDGES M-G7-PASSPORT M-G7-REGISTRY M-G7-TREND</depends>
#   <export>load_approvals</export>
#   <export>contract_diff</export>
#   <export>materialize_ref</export>
# </module-contract>
"""Находит ослабление контракта относительно базы и проверяет одобрения."""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

from . import trend as trend_mod
from . import passport as passport_mod
from .core import AGENT_RE, Finding, HUMAN_RE, LIVE_STATUSES, _short
from .headers import EXPORT_NAME_RE, scan
from .judges import JUDGES_REL, load_judges
from .registry import TIERS, load_formalizations, load_registry

STRENGTH_ORDER = {"must": 3, "should": 2, "may": 1}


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
        oc, nc = ({c.get("id"): c for c in x.get("claims") or [] if isinstance(c, dict)} for x in (o, n))
        for cid, c in sorted(oc.items(), key=lambda kv: str(kv[0])):
            new_c = nc.get(cid)
            if new_c is None:
                raw.append(("BLOCK", "claim_removed", f"{rid}:{cid}", f"{rid}: утверждение {cid} убрано — «{_short(c.get('text', ''), 60)}»"))
                continue
            if any(c.get(k) != new_c.get(k) for k in ("check", "expect", "depends_on")):
                raw.append(("BLOCK", "claim_changed", f"{rid}:{cid}", f"{rid}: у утверждения {cid} изменён способ проверки или ожидаемые данные"))
            gone = [k for k in ("counterexample", "tests") if c.get(k) and not new_c.get(k)]
            if gone or (c.get("shows") != new_c.get("shows") and c.get("shows") is not None):
                raw.append(("BLOCK", "claim_weakened", f"{rid}:{cid}", f"{rid}: у утверждения {cid} убрано или изменено: {', '.join(gone) or 'shows'}"))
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
    try:
        lost = passport_mod.weakened(passport_mod.load(base), passport_mod.load(root))
    except ValueError as e:
        lost = f"паспорт не читается ({e})"
    if lost:
        raw.append(("BLOCK", "passport_weakened", "passport", lost))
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
