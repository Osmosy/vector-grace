# <module-contract id="M-G7-PASSPORT" version="1.0.0" role="lib">
#   <purpose>Паспорт проекта: по нему выбирают глубину проверок и видят, когда проект её перерос</purpose>
#   <depends>M-G7-CORE M-G7-HEADERS M-G7-REGISTRY</depends>
#   <export>measure</export>
#   <export>recommend</export>
#   <export>check</export>
#   <export>weakened</export>
#   <export>skeleton</export>
#   <export>load</export>
#   <export>brief_lines</export>
# </module-contract>
"""Паспорт — то, чего агент не узнает из кода: каким проект станет, чем грозит ошибка, кто принимает.

Агент предлагает уровень и объясняет, человек утверждает. Уровень, выбранный в начале,
устаревает вместе с проектом, поэтому размер измеряется при каждой проверке.
Пороги LIMITS — стартовые, взяты нами и не измерены; проект меняет их полем `limits`.
"""
from __future__ import annotations

import json
from pathlib import Path

from .core import AGENT_RE, Finding, HUMAN_RE, LIVE_STATUSES, OBLIGATION_KINDS
from .headers import scan
from .registry import load_registry

PASSPORT_REL = "docs/project.json"
LEVELS = {"none": "без доказательств", "light": "облегчённый", "full": "полный"}
ORDER = list(LEVELS)
REQUIRE = {"none": ("lint",), "light": ("lint", "trace"), "full": ("lint", "trace", "contract-diff", "sabotage")}
LIMITS = {"none": {"modules": 3, "requirements": 10}, "light": {"modules": 20, "requirements": 100}}
VALUES = {
    "horizon": {"once": "разово или на пробу", "months": "месяцы", "years": "годы"},
    "failure_cost": {"low": "неудобство", "medium": "время и деньги на переделку", "high": "здоровье, безопасность, крупные деньги, необратимое"},
    "logic": {"linear": "линейная", "branching": "ветвления и состояния", "calc": "расчёты, управление устройствами"},
}
TEXTS = {"purpose": "что это и для кого", "acceptance": "как и на чём принимают работу"}


def load(root: Path) -> dict | None:
    """Паспорт или None, если его нет. Битый файл — ValueError: молча считать, что паспорта нет, нельзя."""
    p = root / PASSPORT_REL
    if not p.is_file():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ValueError("паспорт — объект JSON")
    return d


def measure(root: Path, registry: Path) -> dict:
    modules = scan(root)[0]
    reqs = load_registry(registry) if registry.is_file() else {}
    return {"modules": len(modules), "links": sum(len(m.depends) for m in modules), "lines": sum(m.lines for m in modules),
            "requirements": sum(r.get("status") in LIVE_STATUSES and r.get("kind", "requirement") in OBLIGATION_KINDS for r in reqs.values())}


def _count(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def _limits(d: dict) -> dict:
    own = d.get("limits") if isinstance(d.get("limits"), dict) else {}
    return {lv: {**v, **{k: n for k, n in (own.get(lv) or {}).items() if k in v and _count(n)}} for lv, v in LIMITS.items()}


def recommend(d: dict, size: dict) -> tuple[str, list[str]]:
    """Уровень и причины. Размер — больший из нынешнего и ожидаемого: в начале любой проект мал."""
    exp = d.get("expected") if isinstance(d.get("expected"), dict) else {}
    big = {k: max(size[k], exp[k] if _count(exp.get(k)) else 0) for k in ("modules", "requirements")}
    names, lim = {"modules": "модулей", "requirements": "требований"}, _limits(d)
    def over(level):
        return [f"{names[k]} {n}{'' if n == size[k] else ' (ожидается)'} — больше {lim[level][k]}" for k, n in big.items() if n > lim[level][k]]

    why = []
    if d.get("failure_cost") == "high":
        why.append(f"ошибка стоит дорого: {VALUES['failure_cost']['high']}")
    if d.get("logic") == "calc":
        why.append(f"логика — {VALUES['logic']['calc']}")
    why += over("light")
    if why:
        return "full", why
    if d.get("failure_cost") != "low":
        why.append("ошибка стоит времени и денег")
    if d.get("horizon") != "once":
        why.append("проект живёт дольше одного раза")
    if d.get("logic") != "linear":
        why.append("логика не линейная")
    why += over("none")
    return ("light", why) if why else ("none", ["маленький, разовый, линейный, ошибка дешёвая"])


def check(d: dict, size: dict) -> list[Finding]:
    f: list[Finding] = []

    def add(sev: str, code: str, msg: str) -> None:
        f.append(Finding(sev, code, PASSPORT_REL, msg))

    for k, allowed in VALUES.items():
        if d.get(k) not in allowed:
            add("BLOCK", "passport_incomplete", f"{k}: одно из {', '.join(f'{a} ({t})' for a, t in allowed.items())}; не знаешь — спроси человека")
    for k, t in TEXTS.items():
        if not str(d.get(k) or "").strip():
            add("BLOCK", "passport_incomplete", f"{k}: {t}")
    exp = d.get("expected")
    if not isinstance(exp, dict) or not all(_count(exp.get(k)) for k in ("modules", "requirements")):
        add("BLOCK", "passport_incomplete", "expected: сколько modules и requirements ожидается, хотя бы порядок")
        exp = None
    nt = d.get("not_taken")
    if not isinstance(nt, list) or not nt or not all(isinstance(x, dict) and str(x.get("practice", "")).strip() and str(x.get("why", "")).strip() for x in nt):
        add("BLOCK", "passport_incomplete", "not_taken: от каких практик отказались и почему, [{practice, why}]")
    if not (AGENT_RE.match(str(d.get("proposed_by", ""))) or HUMAN_RE.match(str(d.get("proposed_by", "")))):
        add("BLOCK", "passport_incomplete", "proposed_by — agent:… или human:…")
    level = d.get("level")
    if level not in LEVELS:
        add("BLOCK", "passport_incomplete", f"level: одно из {', '.join(f'{a} ({t})' for a, t in LEVELS.items())}")
    if not HUMAN_RE.match(str(d.get("approved_by") or "")):
        add("BLOCK", "passport_unapproved", "уровень предлагает агент, а утверждает human:… в approved_by")
    if any(x.code == "passport_incomplete" for x in f):
        return f
    best, why = recommend(d, size)
    gap = ORDER.index(level) - ORDER.index(best)
    if gap < 0:
        reason = str(d.get("level_reason") or "").strip()
        msg = f"уровень «{LEVELS[level]}», а по правилам «{LEVELS[best]}»: {'; '.join(why)}"
        add("WARN" if reason else "BLOCK", "passport_level_low", msg + (f". Принято сознательно: {reason}" if reason else
                                                                       ". Подними уровень или объясни в level_reason"))
    elif gap > 0:
        add("WARN", "passport_level_high", f"уровень «{LEVELS[level]}» строже нужного «{LEVELS[best]}»: проверь, окупается ли")
    grown = [f"{n} {size[k]} при ожидаемых {exp[k]}" for k, n in (("modules", "модулей"), ("requirements", "требований")) if size[k] > exp[k]]
    if grown:
        add("WARN", "passport_outgrown", f"проект перерос паспорт: {'; '.join(grown)} — обнови expected и пересмотри уровень")
    return f


def weakened(old: dict | None, new: dict | None) -> str:
    """Чем паспорт слабее прежнего: пустая строка — ничем. Новый паспорт ослаблением не считается."""
    if old is None:
        return ""
    if new is None:
        return "паспорт удалён"
    out = []
    for k, order, names in (("level", ORDER, LEVELS), ("failure_cost", list(VALUES["failure_cost"]), VALUES["failure_cost"])):
        a, b = old.get(k), new.get(k)
        if a in order and (b not in order or order.index(b) < order.index(a)):
            out.append(f"{k}: было «{names[a]}», стало «{names.get(b, 'не указано')}»")
    if any(_limits(new)[lv][k] > n for lv, v in _limits(old).items() for k, n in v.items()):
        out.append("подняты пороги limits")
    return "; ".join(out)


def skeleton(size: dict) -> dict:
    """Заготовка для агента: пустое он узнаёт у человека, а не выдумывает."""
    return {"purpose": "", "horizon": None, "failure_cost": None, "logic": None,
            "expected": {"modules": None, "requirements": None}, "acceptance": "", "level": None, "level_reason": "",
            "not_taken": [{"practice": "", "why": ""}], "proposed_by": "", "approved_by": "", "measured_at_start": size}


def brief_lines(d: dict) -> list[str]:
    def val(k):
        return VALUES[k].get(d.get(k), "не указано")
    exp = d.get("expected") if isinstance(d.get("expected"), dict) else {}
    return ["## Паспорт", "", f"- Что это: {d.get('purpose') or 'не указано'}",
            f"- Срок: {val('horizon')}. Цена ошибки: {val('failure_cost')}. Логика: {val('logic')}.",
            f"- Каким станет: модулей до {exp.get('modules')}, требований до {exp.get('requirements')}.",
            f"- Принимают так: {d.get('acceptance') or 'не указано'}",
            f"- Уровень проверок: {LEVELS.get(d.get('level'), 'не выбран')} (`{PASSPORT_REL}`)."
            + ("" if HUMAN_RE.match(str(d.get("approved_by") or "")) else " **Человеком не утверждён.**"), ""]
