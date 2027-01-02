from __future__ import annotations

import math

from probe import emit


def _get(args, name, pos=0, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
        return default
    if isinstance(args, (list, tuple)) and pos is not None and 0 <= pos < len(args):
        return args[pos]
    return default


def _len(value):
    try:
        return len(value)
    except Exception:
        return 0


def prove_merge_by_name(args, result):
    features = _get(args, "features", 0, []) or []
    lines = result or []
    names = [getattr(f, "name", None) for f in features]
    has_prepend = any(n == "Prepend" for n in names)
    max_ways = 0
    for line in lines:
        try:
            max_ways = max(max_ways, int(getattr(line, "ways", 0) or 0))
        except Exception:
            pass
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "input_count": _len(features),
        "output_count": _len(lines),
        "has_prepend": bool(has_prepend),
        "max_output_ways": max_ways,
    })


def prove_one_entry_per_name(args, result):
    metrics = _get(args, "metrics", 0, []) or []
    out = result or []
    pairs = [(getattr(m, "name", None), getattr(m, "kind", None)) for m in metrics]
    names = [p[0] for p in pairs]
    kinds = [p[1] for p in pairs]

    all_same_name = bool(metrics) and len(set(names)) == 1
    all_same_kind = bool(metrics) and len(set(kinds)) == 1
    all_same_name_same_kind = all_same_name and all_same_kind

    same_name_diff_kind = False
    for name in set(names):
        if name is None:
            continue
        ks = {k for n, k in pairs if n == name}
        if len(ks) > 1:
            same_name_diff_kind = True
            break

    single_mixed_pair = (
        len(metrics) == 2
        and names[0] == names[1]
        and names[0] is not None
        and kinds[0] != kinds[1]
    )

    max_pieces = 0
    for m in out:
        try:
            max_pieces = max(max_pieces, int(getattr(m, "pieces", 1) or 1))
        except Exception:
            pass

    emit("WATER.ONE_ENTRY", req=["REQ-0002"], detail={
        "input_count": _len(metrics),
        "output_count": _len(out),
        "all_same_name_same_kind": bool(all_same_name_same_kind),
        "same_name_diff_kind": bool(same_name_diff_kind),
        "single_mixed_pair": bool(single_mixed_pair),
        "max_pieces": max_pieces,
    })


def prove_find_confluences(args, result):
    features = _get(args, "features", 0, []) or []
    names = [getattr(f, "name", None) for f in features]
    all_same_name = (
        len(names) >= 2
        and names[0] is not None
        and len(set(names)) == 1
    )
    total_entries = 0
    if isinstance(result, dict):
        for value in result.values():
            try:
                total_entries += len(value or [])
            except Exception:
                pass
    selfriver_pair = (
        len(names) == 2 and names[0] == "SelfRiver" and names[1] == "SelfRiver"
    )
    is_cross_ab = set(names) == {"CrossA", "CrossB"}
    emit("WATER.CONFLUENCES", req=["REQ-0003"], detail={
        "input_count": _len(features),
        "all_same_name": bool(all_same_name),
        "total_entries": int(total_entries),
        "selfriver_pair": bool(selfriver_pair),
        "is_cross_ab": bool(is_cross_ab),
    })


def prove_measure_water(args, result):
    metrics = result or []
    fara = None
    for m in metrics:
        if getattr(m, "name", None) == "FarA":
            fara = m
            break
    emit("WATER.MEASURE_WATER", req=["REQ-0003"], detail={
        "count": _len(metrics),
        "has_fara": bool(fara is not None),
        "fara_confluences": len(getattr(fara, "confluences", []) or []) if fara is not None else -1,
    })


def prove_water_mouth(args, result):
    r = result if isinstance(result, dict) else {}
    closure_index = r.get("closure_index")
    enclosure = r.get("enclosure")
    conf = r.get("closure_confidence")
    confidence_missing = (
        result is not None
        and (closure_index is not None or enclosure is not None)
        and not conf
    )
    emit("WATER.MOUTH", req=["REQ-0004", "REQ-0011"], detail={
        "present": bool(result is not None),
        "width_m": r.get("width_m"),
        "capped_sides": r.get("capped_sides"),
        "width_capped": r.get("width_capped"),
        "closure_index": closure_index,
        "closure_reason": r.get("closure_reason"),
        "closure_confidence": conf,
        "enclosure": enclosure,
        "left_hill_m": r.get("left_hill_m"),
        "right_hill_m": r.get("right_hill_m"),
        "confidence_missing": bool(confidence_missing),
    })


def prove_measure_feature(args, result):
    feature = _get(args, "feature", 0, None)
    r = result
    if r is not None:
        share = getattr(r, "hidden_share", None)
        kind = getattr(r, "kind", None)
        visible = getattr(r, "visible", None)
        flow_rule = getattr(r, "flow_rule", None)
        flow_conf = getattr(r, "flow_confidence", None)
        flow_chosen = getattr(r, "flow_chosen", None)
        tidal = getattr(r, "tidal", None)
        crossings = getattr(r, "crossings_2km", None)
        mouth = getattr(r, "water_mouth", None)
        outflow_visible = getattr(r, "outflow_visible", None)
        nearest_m = getattr(r, "nearest_m", None)
        name = getattr(r, "name", None) or getattr(feature, "name", None)
    else:
        share = getattr(feature, "hidden_share", None)
        kind = None
        visible = None
        flow_rule = None
        flow_conf = None
        flow_chosen = None
        tidal = None
        crossings = None
        mouth = None
        outflow_visible = None
        nearest_m = None
        name = getattr(feature, "name", None)

    hidden_flag = bool(getattr(feature, "hidden", False))
    share_missing = share is None
    share_gte = False
    share_below = False
    if share is not None:
        try:
            s = float(share)
            share_gte = s >= 0.8
            share_below = 0.0 < s < 0.8
        except Exception:
            pass

    flow_confidence_missing = flow_chosen is not None and not flow_conf

    emit("WATER.FEATURE", req=["REQ-0005", "REQ-0006", "REQ-0010", "REQ-0011"], detail={
        "present": bool(r is not None),
        "name": name,
        "kind": kind,
        "visible": visible,
        "hidden_share": None if share is None else float(share),
        "hidden_share_missing": bool(share_missing),
        "hidden_share_gte_08": bool(share_gte),
        "hidden_share_below_08": bool(share_below),
        "hidden_flag": hidden_flag,
        "flow_rule": flow_rule,
        "flow_confidence": flow_conf,
        "flow_chosen": flow_chosen,
        "flow_confidence_missing": bool(flow_confidence_missing),
        "tidal": tidal,
        "crossings_2km": crossings,
        "has_mouth": bool(mouth is not None),
        "outflow_visible": outflow_visible,
        "nearest_m": nearest_m,
    })


def prove_detect_loop(args, result):
    pts = _get(args, "pts", 0, None)
    near_site_m = _get(args, "near_site_m", None, 8000.0)
    try:
        near_site_m = float(near_site_m)
    except Exception:
        near_site_m = 8000.0

    if isinstance(result, dict):
        found = True
        is_loop = bool(result.get("is_loop"))
        ratio = result.get("ratio")
        turn_deg = result.get("turn_deg")
        area_k = result.get("area_k")
        site_position = result.get("site_position")
    else:
        found = False
        is_loop = False
        ratio = None
        turn_deg = None
        area_k = None
        site_position = None

    emit("WATER.LOOP", req=["REQ-0007"], detail={
        "found": bool(found),
        "is_loop": bool(is_loop),
        "ratio": ratio,
        "turn_deg": turn_deg,
        "area_k": area_k,
        "site_position": site_position,
        "point_count": _len(pts),
        "near_site_m": near_site_m,
    })


def prove_clip_runs_near(args, result):
    pts = _get(args, "pts", 0, None)
    limit_m = _get(args, "limit_m", 1, 0.0)
    try:
        limit = float(limit_m)
    except Exception:
        limit = 0.0

    n = _len(pts)
    inside_count = 0
    if pts is not None:
        try:
            for point in pts:
                x = float(point[0])
                y = float(point[1])
                if math.hypot(x, y) <= limit:
                    inside_count += 1
        except Exception:
            inside_count = 0

    runs = result or []
    run_count = _len(runs)
    whole = False
    if run_count == 1 and n > 0:
        try:
            whole = int(runs[0][0]) == 0 and int(runs[0][1]) == n - 1
        except Exception:
            whole = False

    emit("WATER.CLIP_RUNS", req=["REQ-0008"], detail={
        "point_count": n,
        "limit_m": limit,
        "inside_vertex_count": inside_count,
        "all_inside": bool(n > 0 and inside_count == n),
        "run_count": run_count,
        "whole_preserved": bool(whole),
    })


def prove_relation_ways(args, result):
    elements = result or []
    with_rel = 0
    empty_name = 0
    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if tags.get("_rel"):
            with_rel += 1
        if not str(tags.get("name") or "").strip():
            empty_name += 1
    emit("WATER.RELATION_WAYS", req=["REQ-0009"], detail={
        "result_count": _len(elements),
        "with_rel_count": with_rel,
        "empty_name_count": empty_name,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:relation_ways": prove_relation_ways,
}
