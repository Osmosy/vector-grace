# <module-contract id="M-G7-ACCEPTANCE" version="1.0.0" role="lib">
#   <purpose>Собирает человеку короткий лист приёмки и проверяет, что он заполнен человеком и относится к этому коду</purpose>
#   <depends>M-G7-CONTRACT M-G7-CORE M-G7-HEADERS M-G7-LOGS M-G7-REGISTRY M-G7-TRACING</depends>
#   <export>questions</export>
#   <export>render</export>
#   <export>check</export>
#   <export>content_sha256</export>
#   <export>verified</export>
# </module-contract>
"""Приёмка: то, чего машина проверить не может.

Неверно понятое требование одинаково испортит и код, и тест, и доказательство. Увидеть это
может только тот, кто ставил задачу. Поэтому «проверено» (trace и log-check без блокировок) и
«разрешено выпускать» (лист принят человеком) — два разных статуса.

Лист — Markdown, человек вписывает ответы в строки «**Ответ:**». Вопросы при проверке
строятся заново и сверяются с листом: переписанный или удалённый вопрос виден.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .contract import _blame_authors
from .core import Finding, HUMAN_RE, LIVE_STATUSES, OBLIGATION_KINDS, SKIP_DIRS
from .headers import scan
from .logs import check_log, iter_log, loss_findings
from .registry import FORMALIZATIONS_REL, load_formalizations, load_registry
from .tracing import assumptions, trace

HEAD_RE = re.compile(r"^<!-- grace7:acceptance build=(\S+) content=([0-9a-f]{64}) log=([0-9a-f]{64}) -->$", re.M)
BLOCK_RE = re.compile(r"^### (\d+)\. .*?<!-- ([0-9a-f]{12}) -->$", re.M)
ANSWER, DECISION, WHO, WHEN = "**Ответ:**", "**Решение:**", "**Кто:**", "**Дата:**"
CARRIED_RE = re.compile(r"^да \(перенесено из \S+\)$")
TOO_MANY = 20


def content_sha256(root: Path, registry: Path) -> str:
    """Хэш того, что принимают: все файлы проекта, кроме docs, logs и *.md, плюс реестр и формализации."""
    files = []
    for d, dirs, names in os.walk(root):
        rel = Path(d).relative_to(root)
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not (rel == Path(".") and x in ("docs", "logs"))]
        files += [Path(d) / n for n in names if not n.endswith((".md", ".pyc"))]
    files += [registry, *(root / FORMALIZATIONS_REL).glob("*.json")]
    h = hashlib.sha256()
    for p in sorted(set(files)):
        h.update(f"{p.relative_to(root).as_posix() if p.is_relative_to(root) else p.name}\0".encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def _log_sha256(logs: list[Path]) -> str:
    h = hashlib.sha256()
    for p in logs:
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def verified(root: Path, registry: Path, logs: list[Path], review_logs: list[Path]) -> list[Finding]:
    """Блокировки trace и log-check. Полный гейт шире — его запускают отдельно."""
    reqs, forms, by_id = load_registry(registry), load_formalizations(root), {m.id: m for m in scan(root)[0]}
    f = [x for lp in logs for x in check_log(lp, by_id, reqs, forms, losses_too=False)] + loss_findings(logs)
    f += trace(root, registry, logs, review_logs=review_logs)[1]
    return [x for x in f if x.severity == "BLOCK"]


def _one_line(s) -> str:
    return " ".join(str(s).split()).replace("<!--", "&lt;!--")  # текст из лога не должен прятаться в комментарий


def questions(root: Path, registry: Path, logs: list[Path]) -> tuple[list[dict], list[str]]:
    """Вопросы человеку и требования, о которых не спрашиваем. Порядок — от дорогой ошибки к дешёвой."""
    reqs, forms = load_registry(registry), load_formalizations(root)
    live = {rid: r for rid, r in sorted(reqs.items())
            if r.get("status") in LIVE_STATUSES and r.get("kind", "requirement") in OBLIGATION_KINDS}
    shown: dict[str, list[str]] = {}
    for lp in logs:
        for _, rec in iter_log(lp):
            if rec and rec.get("evidence") is True and isinstance(rec.get("human"), str):
                for rid in rec["req"] if isinstance(rec.get("req"), list) else []:
                    if rec["human"] not in shown.setdefault(rid, []):
                        shown[rid].append(rec["human"])
    out, silent = [], []

    def ask(kind: str, title: str, lines: list[str], question: str) -> None:
        body = "\n".join([*lines, "", question])
        out.append({"kind": kind, "title": _one_line(title), "body": body,
                    "id": hashlib.sha256(f"{kind}\0{_one_line(title)}\0{body}".encode()).hexdigest()[:12]})

    for rid, r in live.items():
        if r.get("strength") in ("should", "may"):
            silent.append(f"{rid} ({r['strength']}): {_one_line(r.get('raw_text', ''))}")
            continue
        fz = forms.get(rid) or {}
        lines = [f"- Требование: «{_one_line(r.get('raw_text', ''))}»",
                 f"- Как это поняли: {_one_line(fz.get('plain') or fz.get('statement') or 'прочтение не записано')}"]
        lines += [f"- Прогон показал: {_one_line(x)}" for x in shown.get(rid, [])[-3:]] or ["- Прогон показал: словами ничего не записано, посмотрите сами"]
        ask("итог", f"{rid}: итог", lines, "Вы посмотрели на работающий результат, и это то, что вы имели в виду?")
    for rid in live:
        for c in (forms.get(rid) or {}).get("choices") or []:
            if isinstance(c, dict) and str(c.get("by", "")).startswith("agent:") and c.get("effect") == "reversible":
                ask("выбор агента", f"{rid}: агент выбрал сам",
                    [f"- Вопрос: {_one_line(c.get('question', ''))}", f"- Варианты: {'; '.join(map(_one_line, c.get('options') or [])) or 'не записаны'}",
                     f"- Выбрано: {_one_line(c.get('chosen', ''))}", f"- Почему: {_one_line(c.get('why', ''))}"], "Оставляем этот вариант?")
    for rid in live:
        nc = [x for x in (forms.get(rid) or {}).get("not_covered") or [] if isinstance(x, str)]
        if nc:
            ask("не проверено", f"{rid}: что не проверено", [f"- {_one_line(x)}" for x in nc], "С этим можно выпускать?")
    groups: dict[str, list[str]] = {}
    for a in assumptions(root, registry, logs):
        groups.setdefault(a["where"], []).append(f"- {a['kind']}: {_one_line(a['text'])}")
    for where, lines in groups.items():
        ask("допущение", f"{where}: принято без проверки", lines, "Это правда в вашей системе?")
    return out, silent


def render(root: Path, registry: Path, logs: list[Path], build: str, previous: str | None = None) -> tuple[str, dict]:
    """Лист и счёт вопросов. Из прошлого принятого листа переносятся «да» на те же вопросы, кроме итогов."""
    qs, silent = questions(root, registry, logs)
    old, old_build = {}, ""
    if previous is not None:
        p = _parse(previous)
        if p["decision"] == "принято":
            old_build, old = p["build"], {i: a for i, (_, a, _) in p["answers"].items() if a == "да" or CARRIED_RE.match(a)}
    carried = 0
    out = [f"<!-- grace7:acceptance build={build} content={content_sha256(root, registry)} log={_log_sha256(logs)} -->",
           f"# Приёмка сборки {build}", "",
           f"Здесь то, чего проверки доказать не могут. Впишите после «{ANSWER.strip('*:')}» слово `да` или `нет: причина`. "
           "Сам текст вопросов не меняйте.", ""]
    for n, q in enumerate(qs, 1):
        ans = ""
        if q["kind"] != "итог" and q["id"] in old:
            ans, carried = f" да (перенесено из {old_build})", carried + 1
        out += [f"### {n}. {q['title']} <!-- {q['id']} -->", "", q["body"], "", f"{ANSWER}{ans}", ""]
    if silent:
        out += ["## Без вопроса", "", "Необязательные требования — закрыты проверками, смотреть по желанию:", "", *[f"- {x}" for x in silent], ""]
    out += ["## Решение", "", "`принято` или `отклонено`, кто решил (`human:имя`) и дата (ГГГГ-ММ-ДД).", "", DECISION, "", WHO, "", WHEN, ""]
    return "\n".join(out), {"questions": len(qs), "carried": carried}


def _parse(text: str) -> dict:
    lines = text.split("\n")
    head = HEAD_RE.search(text)
    answers, cur, body = {}, None, []
    fields = {DECISION: ("", 0), WHO: ("", 0), WHEN: ("", 0)}
    for n, line in enumerate(lines, 1):
        m = BLOCK_RE.match(line)
        if m:
            cur, body = m[2], [line.split(". ", 1)[1].rsplit(" <!--", 1)[0]]
        elif line.startswith(ANSWER) and cur:
            answers[cur] = ("\n".join(body).strip(), line[len(ANSWER):].strip(), n)
            cur = None
        elif cur:
            body.append(line)
        for k in fields:
            if line.startswith(k):
                fields[k] = (line[len(k):].strip(), n)
    return {"build": head[1] if head else "", "content": head[2] if head else "", "log": head[3] if head else "", "answers": answers,
            "decision": fields[DECISION][0].lower(), "who": fields[WHO][0], "when": fields[WHEN][0], "lines": [v[1] for v in fields.values()]}


def check(root: Path, registry: Path, logs: list[Path], sheet: Path, approvers: Path | None = None) -> list[Finding]:
    p, name, f = _parse(sheet.read_text(encoding="utf-8")), sheet.name, []

    def bad(code: str, where: str, msg: str) -> None:
        f.append(Finding("BLOCK", code, where, msg))

    if not p["build"]:
        bad("acceptance_bad_sheet", name, "нет заголовка grace7:acceptance: это не лист приёмки")
        return f
    if p["content"] != content_sha256(root, registry):
        bad("acceptance_stale", name, f"после приёмки сборки {p['build']} изменились код, реестр или формализации: принято было другое")
        return f
    if p["log"] != _log_sha256(logs):
        bad("acceptance_stale", name, "человек смотрел другой прогон: передай тот же --log, по которому собран лист")
        return f
    qs, _ = questions(root, registry, logs)
    refused = 0
    for n, q in enumerate(qs, 1):
        where = f"{name}, вопрос {n}"
        got = p["answers"].get(q["id"])
        if got is None or got[0] != f"{q['title']}\n\n{q['body']}":
            bad("acceptance_tampered", where, f"вопрос «{q['title']}» удалён или изменён")
        elif not got[1]:
            bad("acceptance_unanswered", where, q["title"])
        elif re.match(r"нет\b", got[1], re.I):
            refused += 1
            if len(re.sub(r"^нет\W*", "", got[1], flags=re.I)) < 5:
                bad("acceptance_unclear", where, "«нет» без причины: что именно не так?")
            else:
                bad("acceptance_refused", where, f"{q['title']} — {got[1]}")
        elif not (got[1].lower().rstrip(".") == "да" or CARRIED_RE.match(got[1])) or (q["kind"] == "итог" and CARRIED_RE.match(got[1])):
            bad("acceptance_unclear", where, f"ответ «{got[1]}»: нужно `да` или `нет: причина`; оговорка — это «нет»")
    if p["decision"] not in ("принято", "отклонено"):
        bad("acceptance_undecided", name, "в строке «Решение» нет `принято` или `отклонено`")
    elif p["decision"] == "отклонено":
        bad("acceptance_rejected", name, f"сборка {p['build']} отклонена, {p['who'] or 'кем — не указано'}")
    elif refused:
        bad("acceptance_contradiction", name, f"«принято», хотя ответов «нет» — {refused}")
    if not HUMAN_RE.match(p["who"]):
        bad("acceptance_not_human", name, f"«Кто» — «{p['who'] or 'пусто'}», а принимает human:имя")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", p["when"]):
        bad("acceptance_no_date", name, "нет даты вида ГГГГ-ММ-ДД")
    if approvers is not None and HUMAN_RE.match(p["who"]):
        mails = [m.lower() for m in json.loads(approvers.read_text(encoding="utf-8")).get(p["who"], [])]
        blame = _blame_authors(sheet)
        if blame is None:
            bad("acceptance_unverified", name, "лист не в git: автора ответов проверить нельзя")
        else:
            wrong = {blame.get(n, "неизвестно кто") for n in [*(a[2] for a in p["answers"].values()), *p["lines"]]} - set(mails)
            if wrong:
                bad("acceptance_author_mismatch", name, f"строки ответов записал {', '.join(sorted(wrong))}, а не {p['who']}")
    return f
