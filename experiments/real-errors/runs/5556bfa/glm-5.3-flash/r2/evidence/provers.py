"""Профы: записи в лог после вызовов функций geosite.water.

Каждая проверка пересчитывает обещанный результат своим путём (по входу и готовому
ответу функции) и пишет факт в detail — сверка с требованиями идёт по claims.json.
"""
from __future__ import annotations

import numpy as np

from probe import emit

from geosite import hydronym


def prove_merge(args, result):
    feats = args.get("features") or []
    names = [hydronym.normalize_name(f.name) or f"#{f.osm_id}" for f in feats]
    same_name = len(names) != len(set(names))
    lines = len(result)
    ways = sum(m.ways for m in result)
    uids = [m.uid for m in result]
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "lines": lines,
        "ways": ways,
        "same_name_inputs": same_name,
        "uids_unique": len(set(uids)) == len(uids),
    })


def prove_measure(args, result):
    f = args.get("feature")
    share = getattr(f, "hidden_share", None)
    hidden_flag = bool(getattr(f, "hidden", False))
    expected_kind = "culvert" if (share is not None and share >= 0.8) or hidden_flag else f.kind
    kind_ok = result.kind == expected_kind
    vis_ok = result.visible == ((share or 0.0) < 0.8)
    rule_culvert_ok = True
    if result.kind == "culvert":
        rule_culvert_ok = result.flow_rule == 0 and result.flow_chosen is None
    emit("WATER.MEASURE", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "kind": result.kind,
        "kind_ok": kind_ok,
        "visible": result.visible,
        "vis_ok": vis_ok,
        "hidden_share": share,
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "flow_chosen": result.flow_chosen,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "rule_culvert_ok": rule_culvert_ok,
    })


def prove_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0005"], detail={"detected": False})
        return
    loop_ok = (not result["is_loop"]) or (
        result["ratio"] >= 3.0
        and result["turn_deg"] >= 180.0
        and result["area_k"] >= 0.05
    )
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "detected": True,
        "is_loop": result["is_loop"],
        "ratio": result["ratio"],
        "turn_deg": result["turn_deg"],
        "area_k": result["area_k"],
        "site_position": result["site_position"],
        "loop_ok": loop_ok,
    })


def prove_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0006"], detail={"present": False})
        return
    capped = result["capped_sides"]
    conf = result["closure_confidence"]
    conf_low_required = capped > 0 or (
        result.get("enclosure") is not None and result["enclosure"] < 0.05)
    conf_ok = (not conf_low_required) or conf == "low"
    emit("WATER.MOUTH", req=["REQ-0006"], detail={
        "present": True,
        "closure_index": result["closure_index"],
        "closure_reason": result["closure_reason"],
        "closure_confidence": conf,
        "capped_sides": capped,
        "width_capped": result["width_capped"],
        "enclosure": result["enclosure"],
        "conf_ok": conf_ok,
    })


def prove_confluence(args, result):
    pairs = sum(1 for items in result.values() if items)
    cap_ok = all(len(items) <= 5 for items in result.values())
    sorted_ok = all(
        [it["dist_m"] for it in items] == sorted(it["dist_m"] for it in items)
        for items in result.values())
    emit("WATER.CONFLUENCE", req=["REQ-0007"], detail={
        "pairs": pairs,
        "max_per_line": max((len(items) for items in result.values()), default=0),
        "cap_ok": cap_ok,
        "sorted_ok": sorted_ok,
    })


def prove_one_entry(args, result):
    groups = len(result)
    kept_pieces = max((m.pieces for m in result), default=0)
    kept_is_main = any(m.pieces >= 2 for m in result)
    hidden_ok = all(
        m.hidden_share is None or m.visible == (m.hidden_share < 0.8) for m in result)
    emit("WATER.ONE_ENTRY", req=["REQ-0008"], detail={
        "groups": groups,
        "kept_pieces": kept_pieces,
        "kept_is_main": kept_is_main,
        "hidden_max_ok": hidden_ok,
    })


def prove_clip(args, result):
    limit = float(args.get("limit_m", 0.0))
    boundary_ok = True
    for piece in result:
        for end in (piece[0], piece[-1]):
            if abs(float(np.hypot(end[0], end[1])) - limit) > 1.0:
                boundary_ok = False
    emit("WATER.CLIP", req=["REQ-0009"], detail={
        "pieces": len(result),
        "boundary_ok": boundary_ok,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluence,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:clip_near": prove_clip,
}
