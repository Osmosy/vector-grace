# <module-contract id="M-G7-CLAIMS" version="1.0.0" role="lib">
#   <purpose>Сверяет граф утверждений с записями лога</purpose>
#   <depends>M-G7-CORE</depends>
#   <export>match_record</export>
#   <export>expect_findings</export>
#   <export>expect_holds</export>
#   <export>claim_findings</export>
#   <export>evaluate_claims</export>
# </module-contract>
"""Сверяет граф утверждений с записями лога."""
from __future__ import annotations

import json
import re

from .core import Finding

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
