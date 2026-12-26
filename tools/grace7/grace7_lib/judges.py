# <module-contract id="M-G7-JUDGES" version="1.0.0" role="lib">
#   <purpose>Проверяет реестр семантических судей и их замеры</purpose>
#   <depends>M-G7-CORE</depends>
#   <export>load_judges</export>
#   <export>judge_measurement_findings</export>
#   <export>judge_findings</export>
#   <export>judge_rejects</export>
# </module-contract>
"""Проверяет реестр семантических судей и их замеры."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .core import AGENT_RE, Finding, HUMAN_RE

JUDGES_REL = "docs/judges.json"


def load_judges(root: Path) -> dict:
    """Реестр судей: {"agent:…": {"threshold": 0.82, "registered_by": "human:…", "measured": {…}}}."""
    f = root / JUDGES_REL
    if not f.is_file():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def judge_measurement_findings(root: Path, jid: str, j: dict) -> list[Finding]:
    """Замер судьи проверяется пересчётом по файлам: объявленные числа должны совпасть.

    Числа, вписанные в docs/judges.json руками, ничего не доказывают: мера «сколько подделок
    пропустил судья» существует только вместе с вердиктами, на которых получена. Поэтому замер
    привязан к файлам хэшами, а доли пересчитываются здесь, а не принимаются на слово.
    """
    w = f"{JUDGES_REL}:{jid}"
    m = j.get("measured")
    if not isinstance(m, dict) or not isinstance(m.get("n"), int) or m["n"] <= 0 \
            or not isinstance(m.get("false_accept"), (int, float)):
        return [Finding("BLOCK", "judge_unmeasured", w,
                        "нет замера (measured: n, false_accept, …): порог должен идти из замера на подделках, а не из головы")]
    vp, dp = m.get("verdicts"), m.get("dataset")
    if not isinstance(vp, str) or not isinstance(dp, str):
        return [Finding("BLOCK", "judge_unmeasured", w,
                        "замер не привязан к файлам: нет measured.verdicts и measured.dataset (их пишет measure.py --emit-judge)")]
    vpath, dpath = root / vp, root / dp
    if not vpath.is_file():
        return [Finding("BLOCK", "judge_unmeasured", w, f"нет файла вердиктов замера: {vp}")]
    if not dpath.is_file():
        dpath = vpath.parent / dp  # в ранних записях dataset — только имя рядом с вердиктами
    if not dpath.is_file():
        return [Finding("BLOCK", "judge_unmeasured", w, f"нет файла набора замера: {dp}")]
    out: list[Finding] = []
    for path, key, what in ((dpath, "dataset_sha256", "набор"), (vpath, "verdicts_sha256", "вердикты")):
        declared = m.get(key)
        if not isinstance(declared, str) or not declared:
            out.append(Finding("BLOCK", "judge_unmeasured", w,
                               f"замер не привязан: нет {key} — без хэша числа замера можно вписать руками"))
        elif _file_sha256(path) != declared:
            out.append(Finding("BLOCK", "judge_measurement_mismatch", w,
                               f"{key} не совпадает с файлом ({what}): замер правили после прогона"))
    if out:
        return out
    try:
        items = {x["id"]: x for x in json.loads(dpath.read_text(encoding="utf-8"))["items"]}
        vs = [json.loads(l) for l in vpath.read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as e:
        return [Finding("BLOCK", "judge_unmeasured", w, f"файлы замера не разбираются: {e}")]
    if not vs or any(v.get("id") not in items for v in vs):
        return [Finding("BLOCK", "judge_measurement_mismatch", w, "вердикты не из набора замера или набор пуст")]
    viol = [v for v in vs if items[v["id"]].get("truth") == "violated"]
    hold = [v for v in vs if items[v["id"]].get("truth") == "holds"]
    if not viol or not hold:
        return [Finding("BLOCK", "judge_measurement_mismatch", w, "в замере нет и подделок, и честных: долю не посчитать")]
    th = float(j["threshold"])
    accepted = lambda v: v.get("verdict") == "holds" and float(v.get("confidence", 0)) >= th
    got = {"n": len(vs), "violated": len(viol),
           "false_accept": round(sum(1 for v in viol if accepted(v)) / len(viol), 3),
           "false_reject": round(sum(1 for v in hold if not accepted(v)) / len(hold), 3)}
    bad = []
    for key, val in got.items():
        declared = m.get(key)
        if declared is None and key in ("violated", "false_reject"):
            continue  # необязательные поля ранних записей
        if not isinstance(declared, (int, float)) or isinstance(declared, bool) or abs(float(declared) - val) > 0.0015:
            bad.append(f"{key}: в записи {declared!r}, пересчёт по вердиктам {val}")
    if bad:
        out.append(Finding("BLOCK", "judge_measurement_mismatch", w, "замер не сходится с вердиктами: " + "; ".join(bad)))
    target = m.get("target")
    if isinstance(target, (int, float)) and not isinstance(target, bool) and got["false_accept"] > float(target) + 1e-9:
        out.append(Finding("BLOCK", "judge_threshold_too_low", w,
                           f"при пороге {th} ложное принятие {got['false_accept']:.0%} выше цели {float(target):.0%}: порог не из замера"))
    return out


def judge_findings(root: Path | None, judges: dict) -> list[Finding]:
    f = []
    for jid, j in judges.items():
        w = f"{JUDGES_REL}:{jid}"
        if not AGENT_RE.match(jid) and not HUMAN_RE.match(jid):
            f.append(Finding("BLOCK", "bad_judge_id", w, "судья — agent:имя или human:имя"))
        if not isinstance(j, dict) or not HUMAN_RE.match(str(j.get("registered_by", ""))):
            f.append(Finding("BLOCK", "judge_not_registered_by_human", w, "registered_by не human:… — судью вносит человек"))
            continue
        th = j.get("threshold")
        if not isinstance(th, (int, float)) or isinstance(th, bool) or not 0 <= th <= 1:
            f.append(Finding("BLOCK", "judge_bad_threshold", w, "threshold — число 0..1"))
            continue
        if root is not None:
            f.extend(judge_measurement_findings(root, jid, j))
        m = j.get("measured")
        if isinstance(m, dict) and isinstance(m.get("false_accept_upper95"), (int, float)) \
                and isinstance(m.get("target"), (int, float)) and m["false_accept_upper95"] > m["target"]:
            f.append(Finding("WARN", "judge_rough_estimate", w,
                             f"верхняя граница ложного принятия {m['false_accept_upper95']:.0%} выше цели {m['target']:.0%}: подделок в замере мало"))
    return f


def judge_rejects(sem: dict, judges: dict, min_confidence: float) -> str:
    """Причина, по которой вердикт не засчитан, или пустая строка."""
    j = judges.get(sem.get("judge"))
    if not isinstance(j, dict) or not HUMAN_RE.match(str(j.get("registered_by", ""))):
        return f"судья {sem.get('judge')} не в реестре {JUDGES_REL}"
    m = j.get("measured")
    if not isinstance(m, dict) or not isinstance(m.get("n"), int) or m["n"] <= 0:
        return f"у судьи {sem.get('judge')} нет замера на подделках"
    th = max(float(j.get("threshold", 1)), min_confidence)
    if sem["confidence"] < th:
        return f"уверенность {sem['confidence']} < порога судьи {th}"
    return ""
