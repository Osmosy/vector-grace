#!/usr/bin/env python3
"""rubric — рубрики для мозгового штурма: задания судье, подсчёт, калибровка, коллапс.

Реализация репозитория vector-grace, а не техника автора GRACE (её детали автор
показывает только на обучении). Категории и веса критериев взяты из Rubrics as
Rewards (Scale AI, arXiv:2507.17746): essential / important / optional / pitfall.

Что инструмент делает механически:
- рубрика замораживается хэшем до оценки; правка после оценки — блокирующая находка;
- каждый вариант оценивается по каждому критерию отдельно, итог считает код, не модель;
- несколько проходов в разном порядке: видны шум судьи и смещение от позиции;
- заведомо плохой калибровочный вариант обязан проиграть, иначе рубрика сломана;
- коллапс делает человек: команда требует выбранный вариант и основание.

Модель не вызывается: `plan` готовит задания для любой LLM, `score` читает её ответы.
Зависимостей нет: только stdlib, Python 3.10+.
Коды выхода: 0 чисто, 1 блокирующие находки, 2 плохой вход.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

CATEGORIES = {"essential", "important", "optional", "pitfall"}
WEIGHT_HINT = {"essential": (5, 5), "important": (3, 4), "optional": (1, 2), "pitfall": (-2, -1)}
ID_RE = re.compile(r"^[A-Z][A-Z0-9-]*$")
EXIT_OK, EXIT_BLOCK, EXIT_BAD_INPUT = 0, 1, 2


class BadInput(Exception):
    pass


@dataclass
class Finding:
    severity: str
    code: str
    where: str
    message: str

    def as_dict(self):
        return self.__dict__


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise BadInput(f"{path}: {e}")


def load_jsonl(path: Path) -> list[dict]:
    out = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as e:
        raise BadInput(f"{path}: {e}")
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as e:
            raise BadInput(f"{path}:{n}: {e}")
        if not isinstance(rec, dict):
            raise BadInput(f"{path}:{n}: запись — не объект")
        rec["_line"] = n
        out.append(rec)
    return out


def rubric_hash(rubric: dict) -> str:
    canon = json.dumps(rubric, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def scale(rubric: dict) -> tuple[int, int]:
    s = rubric.get("scale", {"min": 0, "max": 2})
    return int(s.get("min", 0)), int(s.get("max", 2))


# ---------------------------------------------------------------- lint

def lint_rubric(rubric: dict) -> list[Finding]:
    f: list[Finding] = []
    lo, hi = scale(rubric)
    if not rubric.get("id"):
        f.append(Finding("BLOCK", "no_id", "rubric", "у рубрики нет id"))
    if not rubric.get("goal"):
        f.append(Finding("BLOCK", "no_goal", "rubric", "нет goal: без цели модель подставит свою"))
    if hi <= lo:
        f.append(Finding("BLOCK", "bad_scale", "rubric", "scale.max должен быть больше scale.min"))
    crit = rubric.get("criteria") or []
    if len(crit) < 3:
        f.append(Finding("WARN", "few_criteria", "rubric", f"критериев {len(crit)}; рабочий диапазон 5–12"))
    if len(crit) > 20:
        f.append(Finding("WARN", "many_criteria", "rubric", f"критериев {len(crit)}; оценка размоется"))
    seen = set()
    cats = set()
    for c in crit:
        cid = c.get("id", "?")
        where = f"criterion {cid}"
        if not ID_RE.match(str(cid)):
            f.append(Finding("BLOCK", "bad_criterion_id", where, "id вида C-XXX"))
        if cid in seen:
            f.append(Finding("BLOCK", "duplicate_criterion", where, "id повторяется"))
        seen.add(cid)
        cat = c.get("category")
        cats.add(cat)
        if cat not in CATEGORIES:
            f.append(Finding("BLOCK", "bad_category", where, f"категория «{cat}» вне {sorted(CATEGORIES)}"))
            continue
        w = c.get("weight")
        if not isinstance(w, (int, float)) or isinstance(w, bool) or w == 0:
            f.append(Finding("BLOCK", "bad_weight", where, "вес — ненулевое число"))
        elif (cat == "pitfall") != (w < 0):
            f.append(Finding("BLOCK", "bad_weight_sign", where, "у pitfall вес отрицательный, у остальных — положительный"))
        else:
            a, b = WEIGHT_HINT[cat]
            if not a <= w <= b:
                f.append(Finding("WARN", "weight_off_hint", where, f"для {cat} в RaR принят вес {a}…{b}, здесь {w}"))
        text = (c.get("text") or "").strip()
        if not text:
            f.append(Finding("BLOCK", "no_text", where, "пустой текст критерия"))
        elif re.search(r"\b(удобн|качествен|хорош|красив)", text.lower()) and not c.get("levels"):
            f.append(Finding("WARN", "vague_criterion", where, "размытое слово без описания баллов — критерий не проверяем"))
        levels = c.get("levels") or {}
        missing = [str(v) for v in range(lo, hi + 1) if not str(levels.get(str(v), "")).strip()]
        if missing:
            f.append(Finding("BLOCK", "levels_missing", where, f"нет описания баллов {', '.join(missing)}: шкала поплывёт"))
    if "essential" not in cats:
        f.append(Finding("WARN", "no_essential", "rubric", "нет отсекающих критериев: любой вариант можно «докупить» опциональными"))
    if "pitfall" not in cats:
        f.append(Finding("WARN", "no_pitfall", "rubric", "нет pitfall: сюда идут «битые идеи» и типовые ошибки"))
    return f


def lint_variants(variants: dict, rubric: dict) -> list[Finding]:
    f: list[Finding] = []
    vs = variants.get("variants") or []
    if len(vs) < 3:
        f.append(Finding("WARN", "narrow_scan", "variants", f"вариантов {len(vs)}; ширина важнее глубины, обычно 8–15"))
    ids = set()
    for v in vs:
        vid = v.get("id", "?")
        if not ID_RE.match(str(vid)):
            f.append(Finding("BLOCK", "bad_variant_id", f"variant {vid}", "id вида V-XXX"))
        if vid in ids:
            f.append(Finding("BLOCK", "duplicate_variant", f"variant {vid}", "id повторяется"))
        ids.add(vid)
        if v.get("calibration") not in (None, "bad", "good"):
            f.append(Finding("BLOCK", "bad_calibration", f"variant {vid}", "calibration: bad | good | нет"))
        if not (v.get("summary") or "").strip():
            f.append(Finding("BLOCK", "no_summary", f"variant {vid}", "пустое описание варианта"))
    if not any(v.get("calibration") == "bad" for v in vs):
        f.append(Finding("BLOCK", "no_calibration", "variants", "нет калибровочного варианта calibration=bad"))
    frozen = rubric.get("frozen_at")
    if frozen:
        for v in vs:
            ca = v.get("created_at")
            if ca and ca < frozen:
                f.append(Finding("WARN", "rubric_after_variants", f"variant {v.get('id')}",
                                 "вариант появился раньше, чем рубрика заморожена: риск подгонки критериев под фаворита"))
    else:
        f.append(Finding("WARN", "rubric_not_frozen", "rubric", "нет frozen_at: не видно, что рубрика написана до вариантов"))
    return f


# ---------------------------------------------------------------- plan

PROMPT_HEAD = """Ты — судья. Оцени варианты строго по рубрике ниже. Не выбирай победителя и не пиши общий балл: оценку
считает код. Для каждой пары (вариант, критерий) верни одну строку JSON:
{{"pass": "{pass_id}", "variant": "<id>", "criterion": "<id>", "score": <{lo}..{hi}>, "reason": "<одна фраза: что в варианте дало этот балл>", "judge": "<имя модели>", "rubric_sha256": "{sha}"}}
Для pitfall-критериев балл — степень нарушения: {lo} — нарушения нет, {hi} — нарушение полное.
Оценивай только то, что написано в варианте; домыслы не засчитываются.

Цель: {goal}

Рубрика:
"""


def render_prompt(rubric: dict, variants: list[dict], pass_id: str, sha: str) -> str:
    lo, hi = scale(rubric)
    out = [PROMPT_HEAD.format(pass_id=pass_id, lo=lo, hi=hi, sha=sha, goal=rubric.get("goal", ""))]
    for c in rubric["criteria"]:
        out.append(f"- {c['id']} [{c['category']}] {c['text']}")
        for k in sorted(c.get("levels", {}), key=lambda x: int(x)):
            out.append(f"    {k}: {c['levels'][k]}")
    out.append("\nВарианты:")
    for v in variants:
        out.append(f"\n### {v['id']}: {v.get('title', '')}\n{v['summary']}")
    return "\n".join(out) + "\n"


def plan(rubric: dict, variants: dict, passes: int, seed: int, mode: str) -> list[dict]:
    sha = rubric_hash(rubric)
    vs = [{k: v for k, v in x.items() if k not in ("calibration", "author", "created_at")} for x in variants["variants"]]
    rng = random.Random(seed)
    tasks = []
    for p in range(1, passes + 1):
        pass_id = f"P{p}"
        order = vs[:]
        rng.shuffle(order)
        if p % 2 == 0:
            order = order[::-1]  # чётный проход — обратный порядок, чтобы смещение от позиции было видно
        if mode == "batch":
            tasks.append({"task": f"{pass_id}", "pass": pass_id, "mode": mode,
                          "order": [v["id"] for v in order], "rubric_sha256": sha,
                          "prompt": render_prompt(rubric, order, pass_id, sha)})
        else:
            for v in order:
                tasks.append({"task": f"{pass_id}-{v['id']}", "pass": pass_id, "mode": mode,
                              "order": [v["id"]], "rubric_sha256": sha,
                              "prompt": render_prompt(rubric, [v], pass_id, sha)})
    return tasks


# ---------------------------------------------------------------- score

def score(rubric: dict, variants: dict, judgments: list[dict], tasks: list[dict] | None,
          bad_max: float, max_unstable: float, bias_warn: float) -> tuple[dict, list[Finding]]:
    f: list[Finding] = lint_rubric(rubric) + lint_variants(variants, rubric)
    lo, hi = scale(rubric)
    sha = rubric_hash(rubric)
    crit = {c["id"]: c for c in rubric.get("criteria", []) if c.get("category") in CATEGORIES}
    vmap = {v["id"]: v for v in variants.get("variants", [])}
    pos_weight = sum(c["weight"] for c in crit.values() if c["category"] != "pitfall") or 1
    position: dict[tuple[str, str], int] = {}
    if tasks:
        for t in tasks:
            if t.get("mode") == "batch":
                for i, vid in enumerate(t["order"], 1):
                    position[(t["pass"], vid)] = i

    cells: dict[tuple[str, str, str], int] = {}
    passes = sorted({j.get("pass") for j in judgments if j.get("pass")})
    for j in judgments:
        where = f"judgments:{j['_line']}"
        if j.get("rubric_sha256") != sha:
            f.append(Finding("BLOCK", "rubric_changed_after_judging", where,
                             "хэш рубрики в оценке не совпадает с текущей рубрикой: правка после оценки"))
            continue
        vid, cid, pid = j.get("variant"), j.get("criterion"), j.get("pass")
        if vid not in vmap or cid not in crit or not pid:
            f.append(Finding("BLOCK", "unknown_ref", where, f"неизвестный вариант/критерий/проход: {vid}/{cid}/{pid}"))
            continue
        s = j.get("score")
        if not isinstance(s, int) or isinstance(s, bool) or not lo <= s <= hi:
            f.append(Finding("BLOCK", "bad_score", where, f"score {s!r} вне {lo}..{hi}"))
            continue
        if (pid, vid, cid) in cells:
            f.append(Finding("BLOCK", "duplicate_judgment", where, f"{pid}/{vid}/{cid} оценён дважды"))
            continue
        cells[(pid, vid, cid)] = s
        if not str(j.get("reason", "")).strip():
            f.append(Finding("WARN", "no_reason", where, "оценка без основания"))
        author = vmap[vid].get("author")
        if author and j.get("judge") == author:
            f.append(Finding("WARN", "self_judging", where, f"{author} оценивает свой же вариант"))
    for pid in passes:
        for vid in vmap:
            for cid in crit:
                if (pid, vid, cid) not in cells:
                    f.append(Finding("BLOCK", "missing_judgment", f"{pid}/{vid}", f"нет оценки по {cid}"))
    if len(passes) < 2:
        f.append(Finding("WARN", "single_pass", "judgments", "один проход: шум судьи и смещение от позиции не измерены"))

    per_variant = {}
    unstable = 0
    total_cells = 0
    for vid, v in vmap.items():
        totals, knocked = [], []
        for pid in passes:
            pos = neg = 0.0
            ko = []
            for cid, c in crit.items():
                s = cells.get((pid, vid, cid))
                if s is None:
                    continue
                share = (s - lo) / (hi - lo)
                if c["category"] == "pitfall":
                    neg += c["weight"] * share
                else:
                    pos += c["weight"] * share
                    if c["category"] == "essential" and s == lo:
                        ko.append(cid)
            totals.append(round((pos + neg) / pos_weight, 4))
            knocked.append(ko)
        spread = {}
        for cid in crit:
            vals = [cells[(p, vid, cid)] for p in passes if (p, vid, cid) in cells]
            if len(vals) >= 2:
                total_cells += 1
                d = max(vals) - min(vals)
                if d > (hi - lo) / 2:
                    unstable += 1
                    spread[cid] = vals
        ko_any = sorted({c for k in knocked for c in k})
        ko_all = sorted(set.intersection(*[set(k) for k in knocked])) if knocked else []
        per_variant[vid] = {
            "title": v.get("title", ""), "calibration": v.get("calibration"),
            "total_mean": round(mean(totals), 4) if totals else None,
            "total_by_pass": dict(zip(passes, totals)),
            "total_spread": round(max(totals) - min(totals), 4) if totals else None,
            "knocked_out_by": ko_all, "knock_out_disputed": [c for c in ko_any if c not in ko_all],
            "unstable_cells": spread,
            "cells_mean": {cid: round(mean(vals), 2) for cid in crit
                           if (vals := [cells[(p, vid, cid)] for p in passes if (p, vid, cid) in cells])},
        }
        if ko_any and not ko_all:
            f.append(Finding("WARN", "knockout_disputed", f"variant {vid}",
                             f"отсечение по {', '.join(ko_any)} есть не во всех проходах — посмотреть руками"))

    unstable_share = round(unstable / total_cells, 4) if total_cells else None
    if unstable_share is not None and unstable_share > max_unstable:
        f.append(Finding("BLOCK", "rubric_noisy", "judgments",
                         f"нестабильных ячеек {unstable_share:.0%} > {max_unstable:.0%}: уточни описания баллов"))

    bias = None
    if position:
        by_pos: dict[int, list[float]] = {}
        for vid, r in per_variant.items():
            for pid, t in r["total_by_pass"].items():
                p = position.get((pid, vid))
                if p:
                    by_pos.setdefault(p, []).append(t)
        if len(by_pos) >= 2:
            first, last = min(by_pos), max(by_pos)
            bias = round(mean(by_pos[first]) - mean(by_pos[last]), 4)
            if abs(bias) > bias_warn:
                f.append(Finding("WARN", "position_bias", "judgments",
                                 f"первые позиции в среднем на {bias:+.2f} к последним; сравни с отдельными вызовами (--mode separate)"))

    real = [r for r in per_variant.values() if not r["calibration"]]
    for vid, r in per_variant.items():
        if r["calibration"] != "bad" or r["total_mean"] is None:
            continue
        beats = [x for x in real if not x["knocked_out_by"] and x["total_mean"] is not None and x["total_mean"] <= r["total_mean"]]
        if not r["knocked_out_by"] and (r["total_mean"] > bad_max or beats):
            f.append(Finding("BLOCK", "rubric_broken", f"variant {vid}",
                             f"калибровочный плохой вариант не проиграл: {r['total_mean']:.2f} (порог {bad_max}), "
                             f"не хуже {len(beats)} реальных вариантов"))
    for vid, r in per_variant.items():
        if r["calibration"] == "good" and r["knocked_out_by"]:
            f.append(Finding("BLOCK", "rubric_broken", f"variant {vid}",
                             f"калибровочный хороший вариант отсечён по {', '.join(r['knocked_out_by'])}"))

    ranking = sorted((vid for vid, r in per_variant.items() if not r["calibration"]),
                     key=lambda v: (bool(per_variant[v]["knocked_out_by"]), -(per_variant[v]["total_mean"] or -9)))
    result = {"rubric": rubric.get("id"), "rubric_sha256": sha, "passes": passes,
              "unstable_share": unstable_share, "position_bias": bias,
              "ranking": ranking, "variants": per_variant}
    return result, f


def render_md(rubric: dict, result: dict) -> str:
    crit = [c for c in rubric["criteria"] if c.get("category") in CATEGORIES]
    out = [f"# Рубрика {result['rubric']}: результаты", "",
           f"Цель: {rubric.get('goal', '')}", "",
           f"Проходов: {len(result['passes'])}; нестабильных ячеек: "
           f"{'—' if result['unstable_share'] is None else format(result['unstable_share'], '.0%')}; "
           f"смещение от позиции: {'—' if result['position_bias'] is None else format(result['position_bias'], '+.2f')}", "",
           "Порядок ниже — подсказка, а не выбор: коллапс делает человек (`rubric.py collapse`).", "",
           "Ячейки — средний балл по проходам (для pitfall — степень нарушения).", "",
           "| Вариант | Итог | Разброс | Отсечён | " + " | ".join(c["id"] for c in crit) + " |",
           "|---|---|---|---|" + "---|" * len(crit)]
    order = result["ranking"] + [v for v in result["variants"] if v not in result["ranking"]]
    for vid in order:
        r = result["variants"][vid]
        label = vid + (f" ({r['calibration']})" if r["calibration"] else "")
        cells = []
        for c in crit:
            m = r["cells_mean"].get(c["id"])
            mark = "⚠" if c["id"] in r["unstable_cells"] else ""
            cells.append(("—" if m is None else f"{m:g}") + mark)
        out.append(f"| {label} | {r['total_mean']:.2f} | {r['total_spread']:.2f} | "
                   f"{', '.join(r['knocked_out_by']) or '—'} | " + " | ".join(cells) + " |")
    out += ["", "⚠ — оценки по проходам расходятся больше чем на полшкалы.", ""]
    return "\n".join(out)


# ---------------------------------------------------------------- collapse

def collapse(rubric: dict, variants: dict, result: dict, choose: str, reason: str, by: str,
             override: str | None) -> tuple[dict, list[Finding]]:
    f: list[Finding] = []
    vmap = {v["id"]: v for v in variants["variants"]}
    if choose not in vmap:
        raise BadInput(f"нет варианта {choose}")
    if vmap[choose].get("calibration"):
        raise BadInput(f"{choose} — калибровочный вариант, его нельзя выбрать")
    if len(reason.strip()) < 20:
        raise BadInput("основание коллапса — хотя бы одно содержательное предложение (≥20 символов)")
    if not by.strip():
        raise BadInput("--by: кто делает коллапс (человек, а не модель)")
    r = result["variants"][choose]
    if r["knocked_out_by"] and not override:
        f.append(Finding("BLOCK", "chosen_knocked_out", choose,
                         f"выбранный вариант отсечён по {', '.join(r['knocked_out_by'])}; нужно --override с основанием"))
    crit = {c["id"]: c for c in rubric["criteria"]}
    rejected = []
    for vid, x in result["variants"].items():
        if vid == choose or x["calibration"]:
            continue
        if x["knocked_out_by"]:
            why = "отсечён: " + ", ".join(f"{c} ({crit[c]['text']})" for c in x["knocked_out_by"])
        else:
            why = f"ниже по рубрике: {x['total_mean']:.2f} против {r['total_mean']:.2f}" \
                if x["total_mean"] is not None and r["total_mean"] is not None and x["total_mean"] < r["total_mean"] \
                else f"выше или равен по рубрике ({x['total_mean']:.2f}), отвергнут человеком — основание в reason"
        rejected.append({"id": vid, "title": x["title"], "why": why})
    req_candidates = [{"criterion": c["id"], "category": c["category"], "text": c["text"],
                       "note": "черновик требования из рубрики; в реестр — через add-req со спаном источника"}
                      for c in rubric["criteria"] if c["category"] in ("essential", "important")]
    rec = {"rubric": rubric.get("id"), "rubric_sha256": result["rubric_sha256"], "chosen": choose,
           "title": vmap[choose].get("title", ""), "reason": reason.strip(), "by": by.strip(),
           "override": override, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "score": {"total_mean": r["total_mean"], "total_spread": r["total_spread"]},
           "rank": result["ranking"].index(choose) + 1, "rejected": rejected,
           "req_candidates": req_candidates}
    if rec["rank"] != 1:
        f.append(Finding("WARN", "not_top_ranked", choose,
                         f"выбран вариант на месте {rec['rank']}: это нормально, если основание объясняет расхождение с рубрикой"))
    return rec, f


# ---------------------------------------------------------------- библиотека битых идей

def import_pitfalls(path: Path, rubric: dict, library: Path, ids: list[str], weight: int, as_json: bool) -> int:
    if rubric.get("frozen_at"):
        raise BadInput("рубрика заморожена: битые идеи добавляют до freeze, иначе это подгонка")
    if weight >= 0:
        raise BadInput("вес pitfall отрицательный")
    lib = {r["id"]: r for r in load_jsonl(library)}
    have = {c["id"] for c in rubric.get("criteria", [])}
    f: list[Finding] = []
    for bid in ids:
        if bid not in lib:
            raise BadInput(f"в библиотеке нет {bid}")
        cid = "C-PIT-" + bid.removeprefix("BI-")
        if cid in have:
            f.append(Finding("WARN", "already_imported", cid, "критерий уже в рубрике"))
            continue
        e = lib[bid]
        rubric.setdefault("criteria", []).append({"id": cid, "category": "pitfall", "weight": weight,
                                                  "text": e["pitfall"], "levels": e["levels"],
                                                  "source": {"library": library.name, "id": bid, "why": e["why"]}})
    path.write_text(json.dumps(rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report(f + lint_rubric(rubric), as_json)


# ---------------------------------------------------------------- CLI

def report(findings: list[Finding], as_json: bool, payload: dict | None = None) -> int:
    blocks = [x for x in findings if x.severity == "BLOCK"]
    if as_json:
        out = {"blocking": len(blocks), "warnings": len(findings) - len(blocks), "findings": [x.as_dict() for x in findings]}
        if payload:
            out.update(payload)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for x in findings:
            print(f"{x.severity:5} {x.code:28} {x.where}: {x.message}")
        print(f"итог: блокирующих {len(blocks)}, предупреждений {len(findings) - len(blocks)}")
    return EXIT_BLOCK if blocks else EXIT_OK


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rubric", description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lint", help="проверить рубрику и варианты до оценки")
    p.add_argument("rubric"); p.add_argument("variants", nargs="?")
    p = sub.add_parser("freeze", help="проставить frozen_at и показать хэш рубрики")
    p.add_argument("rubric")
    p = sub.add_parser("import-pitfalls", help="добавить pitfall-критерии из библиотеки битых идей")
    p.add_argument("rubric"); p.add_argument("library"); p.add_argument("ids", nargs="+")
    p.add_argument("--weight", type=int, default=-2)
    p = sub.add_parser("plan", help="задания для судьи (JSONL)")
    p.add_argument("rubric"); p.add_argument("variants")
    p.add_argument("--passes", type=int, default=2); p.add_argument("--seed", type=int, default=7)
    p.add_argument("--mode", choices=["batch", "separate"], default="batch")
    p.add_argument("--out", required=True)
    for name in ("score", "collapse"):
        p = sub.add_parser(name)
        p.add_argument("rubric"); p.add_argument("variants"); p.add_argument("judgments")
        p.add_argument("--tasks", help="JSONL из plan: нужен для замера смещения от позиции")
        p.add_argument("--bad-max", type=float, default=0.3)
        p.add_argument("--max-unstable", type=float, default=0.2)
        p.add_argument("--bias-warn", type=float, default=0.15)
        if name == "score":
            p.add_argument("--md", help="записать таблицу результатов в Markdown")
            p.add_argument("--out", help="записать результат в JSON")
        else:
            p.add_argument("--choose", required=True); p.add_argument("--reason", required=True)
            p.add_argument("--by", required=True); p.add_argument("--override")
            p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        rubric = load_json(Path(a.rubric))
        if a.cmd == "lint":
            f = lint_rubric(rubric)
            if a.variants:
                f += lint_variants(load_json(Path(a.variants)), rubric)
            return report(f, a.json, {"rubric_sha256": rubric_hash(rubric)})
        if a.cmd == "freeze":
            if not rubric.get("frozen_at"):
                rubric["frozen_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                Path(a.rubric).write_text(json.dumps(rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"frozen_at": rubric["frozen_at"], "rubric_sha256": rubric_hash(rubric)}, ensure_ascii=False))
            return EXIT_OK
        if a.cmd == "import-pitfalls":
            return import_pitfalls(Path(a.rubric), rubric, Path(a.library), a.ids, a.weight, a.json)
        variants = load_json(Path(a.variants))
        if a.cmd == "plan":
            f = lint_rubric(rubric) + lint_variants(variants, rubric)
            if any(x.severity == "BLOCK" for x in f):
                return report(f, a.json)
            tasks = plan(rubric, variants, a.passes, a.seed, a.mode)
            Path(a.out).write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks), encoding="utf-8")
            return report(f, a.json, {"tasks": len(tasks), "out": a.out})
        judgments = load_jsonl(Path(a.judgments))
        tasks = load_jsonl(Path(a.tasks)) if a.tasks else None
        result, f = score(rubric, variants, judgments, tasks, a.bad_max, a.max_unstable, a.bias_warn)
        if a.cmd == "score":
            if a.md:
                Path(a.md).write_text(render_md(rubric, result), encoding="utf-8")
            if a.out:
                Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return report(f, a.json, {"ranking": result["ranking"]})
        if any(x.severity == "BLOCK" for x in f):
            print("коллапс по сломанной или неполной оценке невозможен", file=sys.stderr)
            return report(f, a.json)
        rec, f2 = collapse(rubric, variants, result, a.choose, a.reason, a.by, a.override)
        f += f2
        if not any(x.severity == "BLOCK" for x in f2):
            Path(a.out).write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return report(f, a.json, {"chosen": a.choose, "out": a.out})
    except BadInput as e:
        print(str(e), file=sys.stderr)
        return EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
