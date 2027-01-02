from __future__ import annotations

import math

import numpy as np

from probe import emit


def _get(args, name, pos=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            inner = args.get("args")
            if isinstance(inner, (list, tuple)) and len(inner) > pos:
                return inner[pos]
    elif isinstance(args, (list, tuple)) and pos is not None and len(args) > pos:
        return args[pos]
    return None


def prove_is_hidden(args, result):
    tags = _get(args, "tags", 0)
    if not isinstance(tags, dict):
        return
    probe = tags.get("_probe")
    interesting = bool(probe) or any(k in tags for k in ("tunnel", "covered", "location"))
    if not interesting:
        return
    detail = {"hidden": bool(result), "probe": probe}
    for key in ("tunnel", "covered", "location", "waterway"):
        if key in tags:
            detail[key] = tags[key]
    emit("WATER.HIDDEN", req=["REQ-0001", "REQ-0010"], detail=detail)


def prove_merge_by_name(args, result):
    features = _get(args, "features", 0) or []
    result = result or []
    names = sorted({
        str(getattr(f, "name", ""))
        for f in features
        if getattr(f, "name", None) and str(getattr(f, "name", "")).startswith("Probe")
    })
    for name in names:
        pieces_in = sum(1 for f in features if getattr(f, "name", None) == name)
        outs = [m for m in result if getattr(m, "name", None) == name]
        out_ways = sum(int(getattr(m, "ways", 0) or 0) for m in outs)
        out_kind = getattr(outs[0], "kind", None) if len(outs) == 1 else None
        emit("WATER.MERGE_GROUP", req=["REQ-0002"], detail={
            "name": name,
            "pieces_in": int(pieces_in),
            "lines_out": int(len(outs)),
            "out_ways": int(out_ways),
            "out_kind": out_kind,
        })


def prove_crossings_with_circle(args, result):
    pts = _get(args, "pts", 0)
    radius = _get(args, "radius", 1)
    if pts is None or radius is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        r = float(radius)
    except Exception:
        return
    if arr.ndim == 2 and len(arr) == 2 and abs(r - 2000.0) < 1e-6:
        if float(arr[0, 0]) < -9000.0 and float(arr[-1, 0]) > 9000.0:
            n = len(result) if result is not None else 0
            emit("WATER.CIRCLE", req=["REQ-0003"], detail={
                "probe": "ChordProbe",
                "n_crossings": int(n),
            })


def prove_clip_near(args, result):
    pts = _get(args, "pts", 0)
    limit = _get(args, "limit_m", 1)
    if pts is None or limit is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        lim = float(limit)
    except Exception:
        return
    if arr.ndim == 2 and len(arr) == 2 and abs(lim - 12000.0) < 1e-6:
        if float(arr[0, 0]) < -19000.0 and float(arr[-1, 0]) > 19000.0:
            emit("WATER.CLIP", req=["REQ-0003"], detail={
                "probe": "ClipChordProbe",
                "n_pieces": int(len(result or [])),
            })


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    ci = result.get("closure_index")
    enclosure = result.get("enclosure")
    capped = int(result.get("capped_sides") or 0)
    confidence = result.get("closure_confidence")

    out_of_range = bool(ci is not None and not (0.0 <= float(ci) < 1.0))
    if capped > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None and float(enclosure) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    bad_confidence = confidence != expected_conf

    emit("WATER.MOUTH", req=["REQ-0004"], detail={
        "closure_index": ci,
        "enclosure": enclosure,
        "width_m": result.get("width_m"),
        "width_capped": result.get("width_capped"),
        "capped_sides": capped,
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": confidence,
        "out_of_range": out_of_range,
        "bad_confidence": bad_confidence,
    })


def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0005"], detail={
            "is_none": True,
            "invalid_loop": False,
        })
        return
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area_k = result.get("area_k")
    invalid = bool(
        is_loop and (
            ratio is None or float(ratio) < 3.0
            or turn is None or float(turn) < 180.0
            or area_k is None or float(area_k) < 0.05
        )
    )
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "is_none": False,
        "is_loop": is_loop,
        "ratio": ratio,
        "turn_deg": turn,
        "area_k": area_k,
        "site_position": result.get("site_position"),
        "invalid_loop": invalid,
    })


def prove_site_between_branches(args, result):
    pts = _get(args, "pts", 0)
    if pts is None or not isinstance(result, dict):
        return
    try:
        n = len(np.asarray(pts))
    except Exception:
        return
    if n not in (41, 82):
        return
    emit("WATER.BETWEEN", req=["REQ-0012"], detail={
        "between": bool(result.get("between_branches")),
        "has_pair": result.get("pair_deg") is not None,
    })


def prove_find_confluences(args, result):
    if not isinstance(result, dict):
        return

    for key, items in result.items():
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            with_name = item.get("with")
            if "Probe" in str(key) or "Probe" in str(with_name):
                emit("WATER.CONFLUENCE_EDGE", req=["REQ-0006"], detail={
                    "line_key": str(key),
                    "with_name": str(with_name),
                    "dist_m": item.get("dist_m"),
                    "kind": item.get("kind"),
                })

    counts = []
    unsorted = False
    for items in result.values():
        if not isinstance(items, list):
            continue
        counts.append(len(items))
        ds = [item.get("dist_m") for item in items if isinstance(item, dict)]
        for a, b in zip(ds, ds[1:]):
            try:
                if float(a) > float(b):
                    unsorted = True
                    break
            except Exception:
                pass

    emit("WATER.CONFLUENCE_SUMMARY", req=["REQ-0006"], detail={
        "max_per_key": int(max(counts) if counts else 0),
        "total_edges": int(sum(counts)),
        "unsorted": bool(unsorted),
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    name = getattr(result, "name", None)
    kind = getattr(result, "kind", None)
    interesting = (kind == "culvert") or (name is not None and str(name).startswith("Probe"))
    if not interesting:
        return

    flow_chosen = getattr(result, "flow_chosen", None)
    flow_confidence = getattr(result, "flow_confidence", None)
    mouth = getattr(result, "water_mouth", None)
    emit("WATER.FEATURE", req=["REQ-0001", "REQ-0008", "REQ-0009"], detail={
        "name": name,
        "kind": kind,
        "visible": getattr(result, "visible", None),
        "hidden_share": getattr(result, "hidden_share", None),
        "flow_rule": getattr(result, "flow_rule", None),
        "flow_chosen": flow_chosen,
        "flow_confidence": flow_confidence,
        "confidence_missing": bool(flow_chosen is not None and not flow_confidence),
        "has_mouth": mouth is not None,
        "outflow_visible": getattr(result, "outflow_visible", None),
    })


def prove_measure_water(args, result):
    for metric in result or []:
        name = getattr(metric, "name", None)
        if not name or not str(name).startswith("Probe"):
            continue
        confs = getattr(metric, "confluences", None) or []
        emit("WATER.MEASURE_METRIC", req=["REQ-0007"], detail={
            "name": name,
            "nearest_m": getattr(metric, "nearest_m", None),
            "confluences_len": int(len(confs)),
            "kind": getattr(metric, "kind", None),
        })


def prove_ask(args, result):
    query = _get(args, "query", 0)
    if query is None or "ASK_EMPTY_PROBE" not in str(query):
        return
    elements = None
    if isinstance(result, dict) and isinstance(result.get("elements"), list):
        elements = len(result.get("elements"))
    emit("WATER.ASK", req=["REQ-0010"], detail={
        "probe": "AskEmptyProbe",
        "elements": elements,
    })


def prove_line_of_sight(args, result):
    start = _get(args, "start", 1)
    end = _get(args, "end", 2)
    try:
        sx = float(np.asarray(start, dtype=float)[0])
    except Exception:
        return
    if sx <= 10000.0:
        return
    try:
        ex = float(np.asarray(end, dtype=float)[0])
    except Exception:
        ex = None
    emit("WATER.LINE_OF_SIGHT", req=["REQ-0009"], detail={
        "start_x": sx,
        "end_x": ex,
        "visible": result,
    })


def prove_relation_ways(args, result):
    for el in result or []:
        if not isinstance(el, dict):
            continue
        tags = el.get("tags") or {}
        name = tags.get("name")
        if name != "Тест":
            continue
        emit("WATER.RELATION_WAY", req=["REQ-0011"], detail={
            "id": el.get("id"),
            "name": name,
            "rel": tags.get("_rel"),
        })


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:relation_ways": prove_relation_ways,
}
