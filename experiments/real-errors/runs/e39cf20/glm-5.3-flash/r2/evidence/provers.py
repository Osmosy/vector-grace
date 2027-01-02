"""Проферы: снимают записи лога после вызовов функций geosite."""

from __future__ import annotations

import math

from probe import emit


def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# --- REQ-0001 / REQ-0002: водные врата ---

def prove_water_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0001"], detail={"none": True})
        return
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    detail = {
        "width_m": result.get("width_m"),
        "capped_sides": result.get("capped_sides"),
        "width_capped": result.get("width_capped"),
        "closure_index": ci,
        "closure_index_exists": ci is not None,
        "closure_index_gte": ci,
        "closure_index_lt": ci,
        "reason": result.get("closure_reason"),
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": result.get("closure_confidence"),
        "enclosure": enc,
        "enclosure_gte": enc,
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "formula_ok": (ci is not None and enc is not None
                       and abs(ci - enc / (1.0 + enc)) < 0.002),
    }
    emit("WATER.MOUTH", req=["REQ-0001", "REQ-0002"], detail=detail)


# --- REQ-0003: петля ---

def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0003"], detail={"none": True, "is_loop": False})
        return
    emit("WATER.LOOP", req=["REQ-0003"], detail={
        "is_loop": bool(result.get("is_loop")),
        "ratio": result.get("ratio"),
        "ratio_gte": result.get("ratio"),
        "turn_deg": result.get("turn_deg"),
        "turn_deg_gte": result.get("turn_deg"),
        "area_k": result.get("area_k"),
        "site_position": result.get("site_position"),
        "site_position_exists": result.get("site_position") is not None,
        "confidence": result.get("confidence"),
    })


# --- REQ-0004 / REQ-0005 / REQ-0007: метрики воды ---

def prove_measure_feature(args, result):
    if result is None:
        return
    kind = getattr(result, "kind", None)
    share = getattr(result, "hidden_share", None)
    inm = getattr(result, "in_mountain", None)
    outm = getattr(result, "out_mountain", None)
    reason = getattr(result, "same_mountain_reason", None)
    emit("WATER.KIND", req=["REQ-0004"], detail={
        "kind": kind,
        "visible": getattr(result, "visible", None),
        "hidden_share": share,
        "hidden_share_gte": share,
        "hidden_share_lte": share,
    })
    emit("WATER.FLOW", req=["REQ-0007"], detail={
        "rule": getattr(result, "flow_rule", None),
        "confidence": getattr(result, "flow_confidence", None),
        "chosen": getattr(result, "flow_chosen", None),
        "chosen_exists": getattr(result, "flow_chosen", None) is not None,
    })
    if inm is not None and outm is not None:
        emit("WATER.I07", req=["REQ-0005"], detail={
            "same_mountain": inm == outm,
            "reason": reason,
            "reason_in": reason,
            "reason_ne": reason,
            "flow_confidence": getattr(result, "flow_confidence", None),
            "in_mountain": inm,
            "out_mountain": outm,
            "in_mountain_exists": True,
            "out_mountain_exists": True,
            "flow_chosen": getattr(result, "flow_chosen", None),
            "flow_chosen_exists": getattr(result, "flow_chosen", None) is not None,
            "flow_confidence_exists": getattr(result, "flow_confidence", None) is not None,
        })


# --- REQ-0006: приливность (решается после measure_feature, внутри measure_water) ---

def prove_measure_water(args, result):
    for metric in result or []:
        reason = getattr(metric, "tidal_reason", None)
        emit("WATER.TIDAL", req=["REQ-0006"], detail={
            "tidal": getattr(metric, "tidal", None),
            "tidal_exists": getattr(metric, "tidal", None) is not None,
            "source": getattr(metric, "tidal_source", None),
            "reason": reason,
            "reason_exists": reason is not None,
            "name": getattr(metric, "name", None),
        })


# --- REQ-0008: расстояние до берега ---

def prove_nearest_coast_m(args, result):
    payload = args.get("payload")
    lat = args.get("lat")
    lon = args.get("lon")
    detail = {"module_result": result}
    try:
        from geosite import water as w
        lines = w.coast_lines(payload)
        best = None
        for line in lines:
            for clon, clat in line:
                d = _haversine_m(lat, lon, clat, clon)
                if best is None or d < best:
                    best = d
        detail["bruteforce_m"] = best
        diff = None if (best is None or result is None) else abs(best - result)
        detail["diff_m"] = diff
        detail["diff_m_lte"] = diff
    except Exception as exc:  # pragma: no cover
        detail["error"] = str(exc)
    emit("WATER.COAST", req=["REQ-0008"], detail=detail)


# --- REQ-0009: склейка ---

def prove_merge_by_name(args, result):
    features = args.get("features") or []
    names = {getattr(f, "name", None) for f in features}
    case = "different_rivers" if len(names) > 1 else None
    if case is None:
        # одна река: случай определяется максимальным разрывом между концами кусков
        max_gap = 0.0
        pieces = [getattr(f, "coords", []) for f in features]
        for i in range(len(pieces)):
            for j in range(i + 1, len(pieces)):
                if len(pieces[i]) < 2 or len(pieces[j]) < 2:
                    continue
                for a in (pieces[i][0], pieces[i][-1]):
                    for b in (pieces[j][0], pieces[j][-1]):
                        d = _haversine_m(a[1], a[0], b[1], b[0])
                        if d > max_gap:
                            max_gap = d
        case = "distant" if max_gap > 1000.0 else "contiguous"
    emit("WATER.MERGE", req=["REQ-0009"], detail={
        "case": case,
        "lines": len(result),
        "points": len(result[0].coords) if result else 0,
        "input_features": len(features),
    })


# --- REQ-0010: слияния ---

def prove_find_confluences(args, result):
    for key, items in (result or {}).items():
        for item in items:
            emit("WATER.CONFLUENCE", req=["REQ-0010"], detail={
                "line": key,
                "with": item.get("with"),
                "dist_m": item.get("dist_m"),
                "dist_m_lt": item.get("dist_m"),
                "entries_gte": len(items),
                "kind": item.get("kind"),
            })


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:nearest_coast_m": prove_nearest_coast_m,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
}
