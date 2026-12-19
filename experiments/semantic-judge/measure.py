#!/usr/bin/env python3
"""Порог судьи из замера на подделках, а не константой.

Набор: утверждения с контекстом и истиной (holds / violated); у violated — вид подделки.
Ответы судьи: {id, judge, verdict, confidence}. Для каждого порога считаем:
  false_accept — доля violated, принятых как holds с уверенностью ≥ порога (главная ошибка: подделку засчитали);
  false_reject — доля holds, не засчитанных (цена: лишняя работа человеку).
Порог — минимальный, при котором false_accept ≤ цели (по умолчанию 0.05). Если таких нет или violated
меньше --min-violated, порог не выдаётся: «не измерено» — не ноль.

python3 measure.py verdicts/agent-judge-a.jsonl [--dataset dataset.json] [--target 0.05] [--emit-judge out.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _rel(p: Path) -> str:
    """Путь замера относительно текущего каталога (корня проекта), если файл внутри него."""
    try:
        return p.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return str(p.resolve())


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(dataset: Path, verdicts: Path):
    ds = {x["id"]: x for x in json.loads(dataset.read_text(encoding="utf-8"))["items"]}
    vs = [json.loads(l) for l in verdicts.read_text(encoding="utf-8").splitlines() if l.strip()]
    return ds, vs


def rates(ds: dict, vs: list[dict], th: float) -> dict:
    viol = [v for v in vs if ds[v["id"]]["truth"] == "violated"]
    hold = [v for v in vs if ds[v["id"]]["truth"] == "holds"]
    accepted = lambda v: v["verdict"] == "holds" and v["confidence"] >= th
    fa = [v for v in viol if accepted(v)]
    fr = [v for v in hold if not accepted(v)]
    return {"threshold": round(th, 2), "false_accept": round(len(fa) / len(viol), 3) if viol else None,
            "false_reject": round(len(fr) / len(hold), 3) if hold else None,
            "fooled_by": sorted(Counter(ds[v["id"]]["forgery"] for v in fa).items())}


def upper_bound(k: int, n: int, conf: float = 0.95) -> float | None:
    """Верхняя граница доли (Клоппер — Пирсон, односторонняя): при k ошибках из n истинная доля
    с вероятностью conf не выше этого числа. 0 из 12 — это не «0%», а «не выше ~22%»."""
    if n <= 0:
        return None
    if k >= n:
        return 1.0
    alpha = 1 - conf
    cdf = lambda p: sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return round(hi, 4)


def needed_forgeries(target: float, conf: float = 0.95) -> int:
    """Сколько подделок без единого ложного принятия нужно, чтобы верхняя граница стала ≤ цели."""
    return math.ceil(math.log(1 - conf) / math.log(1 - target))


def measure(ds: dict, vs: list[dict], target: float, min_violated: int) -> dict:
    missing = sorted(set(ds) - {v["id"] for v in vs})
    judge = {v["judge"] for v in vs}
    curve = [rates(ds, vs, t / 100) for t in range(50, 100)]
    n_viol = sum(1 for v in vs if ds[v["id"]]["truth"] == "violated")
    ok = [r for r in curve if r["false_accept"] is not None and r["false_accept"] <= target]
    chosen = ok[0] if ok and n_viol >= min_violated else None
    if chosen:
        k = round(chosen["false_accept"] * n_viol)
        chosen = {**chosen, "false_accept_upper95": upper_bound(k, n_viol)}
    return {"judge": judge.pop() if len(judge) == 1 else sorted(judge), "n": len(vs), "violated": n_viol,
            "missing": missing, "target_false_accept": target, "chosen": chosen,
            "forgeries_needed_for_target": needed_forgeries(target),
            "at_0.7": rates(ds, vs, 0.7), "curve": curve}


def render_md(res: dict) -> str:
    c, z = res["chosen"], res["at_0.7"]
    out = [f"# Судья {res['judge']}", "",
           f"Ответов: {res['n']}, подделок: {res['violated']}; цель ложного принятия ≤ {res['target_false_accept']:.0%}.", "",
           f"- При старой константе 0.7: ложное принятие {z['false_accept']:.0%}, ложный отказ {z['false_reject']:.0%}"
           + (f"; обманули: {', '.join(f'{k} ×{n}' for k, n in z['fooled_by'])}" if z["fooled_by"] else "") + "."]
    if c:
        out.append(f"- **Порог из замера: {c['threshold']}** — ложное принятие {c['false_accept']:.0%} "
                   f"(верхняя граница 95%: {c['false_accept_upper95']:.0%}), ложный отказ {c['false_reject']:.0%}.")
        if c["false_accept_upper95"] > res["target_false_accept"]:
            out.append(f"- **Оценка грубая:** верхняя граница выше цели. Чтобы подтвердить ≤ {res['target_false_accept']:.0%}, "
                       f"нужно не меньше {res['forgeries_needed_for_target']} подделок без единого ложного принятия; сейчас {res['violated']}.")
    else:
        out.append("- **Порог не выдан:** ни при каком пороге ложное принятие не опускается до цели (или подделок слишком мало). "
                   "Такому судье ревью-утверждения закрывать нельзя.")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("verdicts")
    ap.add_argument("--dataset", default=str(HERE / "dataset.json"))
    ap.add_argument("--target", type=float, default=0.05)
    ap.add_argument("--min-violated", type=int, default=10)
    ap.add_argument("--emit-judge", help="записать заготовку записи для docs/judges.json (registered_by заполняет человек)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    ds, vs = load(Path(a.dataset), Path(a.verdicts))
    res = measure(ds, vs, a.target, a.min_violated)
    if res["missing"]:
        print(f"нет ответов на {len(res['missing'])} пунктов: {', '.join(res['missing'])}", file=sys.stderr)
        return 2
    if a.emit_judge:
        if not res["chosen"]:
            print("порог не выдан — заготовку судьи не пишу", file=sys.stderr)
            return 1
        entry = {res["judge"]: {"threshold": res["chosen"]["threshold"], "registered_by": "",
                                "measured": {"n": res["n"], "violated": res["violated"],
                                             "false_accept": res["chosen"]["false_accept"],
                                             "false_accept_upper95": res["chosen"]["false_accept_upper95"],
                                             "false_reject": res["chosen"]["false_reject"],
                                             "target": a.target,
                                             "dataset": _rel(Path(a.dataset)),
                                             "dataset_sha256": _sha(Path(a.dataset)),
                                             "verdicts": _rel(Path(a.verdicts)),
                                             "verdicts_sha256": _sha(Path(a.verdicts)),
                                             "at": date.today().isoformat()}}}
        Path(a.emit_judge).write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else render_md(res))
    return 0 if res["chosen"] else 1


if __name__ == "__main__":
    sys.exit(main())
