from probe import emit

import math

import numpy as np


def _origin_inside_closed(pts):
    """Независимая проверка: лежит ли начало координат внутри контура из точек pts."""
    ring = np.asarray(pts, dtype=float)
    if len(ring) < 3:
        return False
    if not np.allclose(ring[0], ring[-1]):
        ring = np.vstack([ring, ring[0]])
    inside = False
    x, y = 0.0, 0.0
    n = len(ring)
    for i in range(n - 1):
        x1, y1 = ring[i]
        x2, y2 = ring[i + 1]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


def prove_merge(args, result):
    lines = result if isinstance(result, list) else []
    detail = {
        "lines": len(lines),
        "ways0": lines[0].ways if lines else None,
        "ways1": lines[1].ways if len(lines) > 1 else None,
        "name0": lines[0].name if lines else None,
        "name1": lines[1].name if len(lines) > 1 else None,
        "tidal": lines[0].tags.get("tidal") if lines else None,
    }
    emit("MERGE.RESULT", req=["REQ-0001", "REQ-0003"], detail=detail)


def prove_measure(args, result):
    if result is None:
        return
    detail = {
        "kind": result.kind,
        "visible": result.visible,
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "tidal": result.tidal,
        "dem_reason": result.dem_reason,
        "hidden_share": result.hidden_share,
    }
    emit("MEASURE.DONE", req=["REQ-0002", "REQ-0003", "REQ-0007"], detail=detail)


def prove_mouth(args, result):
    if result is None:
        return
    detail = {
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "width_capped": result.get("width_capped"),
        "capped_sides": result.get("capped_sides"),
        "width_m": result.get("width_m"),
        "max_hill": max(result.get("left_hill_m") or 0.0, result.get("right_hill_m") or 0.0),
    }
    # независимая проверка правила уверенности из docs/calc/water_mouth.md
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0) or 0
    conf = result.get("closure_confidence")
    if capped >= 2:
        ok = conf == "low"
    elif capped > 0 or (enc is not None and enc < 0.05):
        ok = conf == "low"
    elif enc is not None and enc >= 0.2:
        ok = conf == "high"
    else:
        ok = conf == "medium"
    detail["conf_rule_ok"] = bool(ok)
    emit("MOUTH.DONE", req=["REQ-0004"], detail=detail)


def prove_confluences(args, result):
    for uid, items in (result or {}).items():
        dists = sorted(it["dist_m"] for it in items)
        detail = {
            "uid": uid,
            "count": len(items),
            "distinct_dists": len(dists) >= 2 and len(set(dists)) == len(dists),
            "sorted": dists == sorted(dists),
            "by_uid": "#" in str(uid),
        }
        emit("CONFLUENCE.LINE", req=["REQ-0005"], detail=detail)


def prove_loop(args, result):
    detail = {"none": result is None}
    if result is not None:
        pts = args.get("pts")
        detail.update({
            "is_loop": result.get("is_loop"),
            "gap_m": result.get("gap_m"),
            "along_m": result.get("along_m"),
            "pos": result.get("site_position"),
            "origin_inside": _origin_inside_closed(pts) if pts is not None else None,
        })
    emit("LOOP.DONE", req=["REQ-0006"], detail=detail)


def prove_measure_water(args, result):
    detail = {
        "entries": len(result or []),
        "pieces0": result[0].pieces if result else None,
        "name0": result[0].name if result else None,
    }
    emit("MEASURE_WATER.DONE", req=["REQ-0008"], detail=detail)


def prove_relation_ways(args, result):
    detail = {
        "ids": [el.get("id") for el in (result or [])],
        "name0": (result[0]["tags"].get("name") if result else None),
        "rel0": (result[0]["tags"].get("_rel") if result else None),
    }
    emit("RELWAYS.DONE", req=["REQ-0009"], detail=detail)


def prove_parse(args, result):
    emit("PARSE.CLOSED", req=["REQ-0010"], detail={"closed": [bool(f.closed) for f in result]})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:parse_features": prove_parse,
}
