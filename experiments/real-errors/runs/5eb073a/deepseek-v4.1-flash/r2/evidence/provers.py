from __future__ import annotations

import re

import numpy as np

from probe import emit


def _arg(args, name, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
    return default


def _clause(query: str, kind: str, key: str) -> bool:
    if not isinstance(query, str):
        return False
    pat = (
        r"(?:[;(])"
        + re.escape(kind)
        + r"(?:\(around:[^)]*\))?\[\""
        + re.escape(key)
        + r"\""
    )
    return re.search(pat, query) is not None


def _qdetail(query: str) -> dict:
    return {
        "has_way_landuse": _clause(query, "way", "landuse"),
        "has_relation_landuse": _clause(query, "relation", "landuse"),
        "has_way_waterway": _clause(query, "way", "waterway"),
        "has_relation_waterway": _clause(query, "relation", "waterway"),
        "has_way_natural": _clause(query, "way", "natural"),
        "has_relation_natural": _clause(query, "relation", "natural"),
    }


def prove_query(args, result):
    detail = _qdetail(result)
    emit("WATER.QUERY", req=["REQ-0001"], detail=detail)


def prove_query_bbox(args, result):
    detail = _qdetail(result)
    emit("WATER.TILE_QUERY", req=["REQ-0001"], detail=detail)


def prove_ask(args, result):
    query = _arg(args, "query", "") or ""
    elements = 0
    if isinstance(result, dict):
        elements = len(result.get("elements") or [])
    emit(
        "WATER.ASK",
        req=["REQ-0002"],
        detail={
            "elements": int(elements),
            "marker_nonempty": "PROBE_NONEMPTY" in str(query),
            "marker_partial": "PROBE_PARTIAL_EMPTY" in str(query),
        },
    )


def prove_crossings_with_circle(args, result):
    radius = _arg(args, "radius")
    pts = _arg(args, "pts")
    try:
        radius_f = float(radius)
    except Exception:
        return
    if pts is None or len(pts) != 2 or abs(radius_f - 2345.0) > 1e-9:
        return
    emit(
        "WATER.CIRCLE_CHORD",
        req=["REQ-0003"],
        detail={"count": len(result) if result is not None else 0, "radius": radius_f},
    )


def prove_coverage_m(args, result):
    radius = _arg(args, "radius_m")
    coords = _arg(args, "coords")
    try:
        radius_f = float(radius)
    except Exception:
        return
    if coords is None or len(coords) != 2 or abs(radius_f - 2023.0) > 1e-9:
        return
    length = float(result) if result is not None else float("nan")
    emit(
        "WATER.COVERAGE_CHORD",
        req=["REQ-0004"],
        detail={
            "length": length,
            "in_expected": bool(length == length and 3900.0 <= length <= 4200.0),
        },
    )


def prove_clip_near(args, result):
    limit = _arg(args, "limit_m")
    pts = _arg(args, "pts")
    try:
        limit_f = float(limit)
    except Exception:
        return
    if pts is None or len(pts) != 2 or abs(limit_f - 2346.0) > 1e-9:
        return
    emit(
        "WATER.CLIP_NEAR_CHORD",
        req=["REQ-0005"],
        detail={"pieces": len(result) if result is not None else 0},
    )


def prove_clip_runs_near(args, result):
    limit = _arg(args, "limit_m")
    pts = _arg(args, "pts")
    try:
        limit_f = float(limit)
    except Exception:
        return
    if pts is None or len(pts) != 2 or abs(limit_f - 2347.0) > 1e-9:
        return
    emit(
        "WATER.CLIP_RUNS_CHORD",
        req=["REQ-0005"],
        detail={"count": len(result) if result is not None else 0},
    )


def prove_measure_waterbody(args, result):
    feature = _arg(args, "feature")
    if getattr(feature, "name", None) != "PROBE_HOLE_POND":
        return
    site_inside = None if result is None else getattr(result, "site_inside", None)
    area = None if result is None else getattr(result, "area_m2", None)
    try:
        area_f = float(area)
        area_ok = 38300.0 <= area_f <= 38500.0
    except Exception:
        area_ok = False
    emit(
        "WATER.BODY_HOLE",
        req=["REQ-0006"],
        detail={
            "site_inside": site_inside,
            "area_m2": area,
            "area_ok": bool(area_ok),
        },
    )


def prove_find_waterbody_links(args, result):
    features = _arg(args, "features") or []
    marked = any(str(getattr(f, "name", "") or "").startswith("PROBE_") for f in features)
    if not marked:
        return
    count = 0
    if isinstance(result, dict):
        for items in result.values():
            count += len(items or [])
    emit(
        "WATER.WBLINK_HOLE",
        req=["REQ-0006"],
        detail={"count": int(count)},
    )


def prove_measure_feature(args, result):
    feature = _arg(args, "feature")
    name = getattr(feature, "name", None) if feature is not None else None
    m = result

    detail = {
        "exists": m is not None,
        "probe_outside": name == "PROBE_OUTSIDE",
        "outside_fields_cleared": False,
        "outside_reason_ok": False,
        "outside_length_zero": False,
        "hidden_checked": False,
        "hidden_culvert_violation": False,
        "hidden_partial_violation": False,
        "same_reason_violation": False,
        "tidal_rule_checked": False,
        "tidal_rule_violation": False,
        "canal_rule_checked": False,
        "canal_rule_violation": False,
        "tidal_known_limit": False,
    }

    if m is None:
        emit("WATER.METRIC", req=["REQ-0007", "REQ-0008", "REQ-0012"], detail=detail)
        return

    geom = getattr(m, "geom", "line")
    kind = getattr(m, "kind", None)
    share = getattr(m, "hidden_share", None)
    in_m = getattr(m, "in_mountain", None)
    out_m = getattr(m, "out_mountain", None)
    reason = getattr(m, "same_mountain_reason", None)
    length = getattr(m, "length_2km_m", None)
    angle = getattr(m, "crossing_angle_deg", None)
    loop = getattr(m, "loop", None)

    if detail["probe_outside"]:
        detail["outside_fields_cleared"] = (in_m is None and out_m is None)
        detail["outside_reason_ok"] = (reason == "вне круга выборки")
        detail["outside_length_zero"] = bool(
            length is not None and abs(float(length)) <= 1e-9
        )

    if geom == "line" and share is not None:
        detail["hidden_checked"] = True
        share_f = float(share)
        if share_f >= 0.8 and (
            kind != "culvert" or getattr(m, "visible", None) is not False
        ):
            detail["hidden_culvert_violation"] = True
        if share_f < 0.8 and kind == "culvert":
            detail["hidden_partial_violation"] = True

    if reason == "вне круга выборки":
        if not (
            length is not None
            and float(length) <= 0.0
            and in_m is None
            and out_m is None
        ):
            detail["same_reason_violation"] = True
    elif reason == "короткий кусок":
        if not (length is not None and 0.0 < float(length) < 500.0):
            detail["same_reason_violation"] = True
    elif reason == "касательная":
        if not (
            length is not None
            and float(length) >= 500.0
            and angle is not None
            and float(angle) <= 30.1
        ):
            detail["same_reason_violation"] = True
    elif reason == "петля":
        if loop is None:
            detail["same_reason_violation"] = True

    tidal = getattr(m, "tidal", None)
    flow_rule = getattr(m, "flow_rule", None)
    if geom == "line" and tidal is True and kind in {"river", "stream"}:
        detail["tidal_rule_checked"] = True
        if flow_rule != 2:
            detail["tidal_rule_violation"] = True

    if geom == "line" and kind in {"canal", "culvert"} and flow_rule is not None:
        detail["canal_rule_checked"] = True
        if flow_rule != 0:
            detail["canal_rule_violation"] = True

    detail["tidal_known_limit"] = bool(
        tidal is True and getattr(m, "tidal_source", None) == "known_limit"
    )

    emit("WATER.METRIC", req=["REQ-0007", "REQ-0008", "REQ-0012"], detail=detail)


def prove_measure_water(args, result):
    items = result if isinstance(result, list) else []
    known = any(
        getattr(x, "tidal", None) is True
        and getattr(x, "tidal_source", None) == "known_limit"
        for x in items
    )
    emit(
        "WATER.FINAL",
        req=["REQ-0012"],
        detail={"known_limit": bool(known), "count": len(items)},
    )


def prove_detect_loop(args, result):
    exists = isinstance(result, dict)
    is_loop = bool(result.get("is_loop")) if exists else False
    violation = False
    if exists:
        ratio = float(result.get("ratio", 0.0) or 0.0)
        turn = float(result.get("turn_deg", 0.0) or 0.0)
        area_k = float(result.get("area_k", 0.0) or 0.0)
        if is_loop and not (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05):
            violation = True
        pos = result.get("site_position")
        if pos is not None and pos not in {"inside", "outside_convex", "outside_concave"}:
            violation = True
    emit(
        "WATER.LOOP",
        req=["REQ-0009"],
        detail={
            "called": True,
            "exists": exists,
            "is_loop": is_loop,
            "violation": bool(violation),
        },
    )


def prove_find_confluences(args, result):
    max_per = int(_arg(args, "max_per_line", 5))
    try:
        radius = float(_arg(args, "radius_m", 8000.0))
    except Exception:
        radius = 8000.0

    allowed = {"confluence", "canal_junction", "culvert_outfall"}
    entries = 0
    violation = False
    if isinstance(result, dict):
        for items in result.values():
            items = list(items or [])
            entries += len(items)
            if len(items) > max_per:
                violation = True
            dists = [float(it.get("dist_m", 0.0)) for it in items]
            if dists != sorted(dists):
                violation = True
            for it in items:
                d = float(it.get("dist_m", 0.0))
                if d < 0.0 or d > radius + 0.2:
                    violation = True
                if it.get("kind") not in allowed:
                    violation = True
    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0010"],
        detail={
            "called": True,
            "has_entries": entries > 0,
            "entries": entries,
            "violation": bool(violation),
        },
    )


def prove_water_mouth(args, result):
    exists = isinstance(result, dict)
    violation = False
    if exists:
        d = result
        capped = int(d.get("capped_sides", 0) or 0)
        encl = d.get("enclosure")
        ci = d.get("closure_index")
        conf = d.get("closure_confidence")

        if bool(d.get("width_capped")) != (capped > 0):
            violation = True

        if capped >= 2 and (ci is not None or d.get("closure_reason") != "flat_valley"):
            violation = True

        if ci is not None:
            try:
                ci_f = float(ci)
                if not (0.0 <= ci_f < 1.0):
                    violation = True
                if encl is not None:
                    e = float(encl)
                    approx = e / (1.0 + e)
                    if abs(ci_f - approx) > 0.006:
                        violation = True
            except Exception:
                violation = True

        encl_f = None
        try:
            encl_f = None if encl is None else float(encl)
        except Exception:
            encl_f = None

        if capped > 0 or (encl_f is not None and encl_f < 0.05):
            expected_conf = "low"
        elif encl_f is not None and encl_f >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
        if conf != expected_conf:
            violation = True

        for key in ("left_hill_m", "right_hill_m"):
            val = d.get(key)
            if val is not None:
                try:
                    if abs(float(val)) < 1e-12:
                        violation = True
                except Exception:
                    violation = True

    emit(
        "WATER.MOUTH",
        req=["REQ-0011"],
        detail={
            "called": True,
            "result_exists": exists,
            "violation": bool(violation),
        },
    )


def prove_reason_for(args, result):
    osm = float(_arg(args, "osm", 0.0))
    wc = float(_arg(args, "wc", 0.0))
    linear = _arg(args, "linear_km", None)
    diff = abs(osm - wc)
    violation = False

    allowed = {"axis_line", "bridge", "dock_lock", "tidal_flat", "stale_osm", "shadow"}
    if diff <= 0.03 + 1e-12:
        if result is not None:
            violation = True
    else:
        if result is None or result not in allowed:
            violation = True
        elif osm < 0.005 and wc >= 0.01:
            expected = "axis_line" if (float(linear or 0.0) >= 0.3) else "stale_osm"
            if result != expected:
                violation = True

    emit(
        "CAL.REASON",
        req=["REQ-0013"],
        detail={"called": True, "result": result, "violation": bool(violation)},
    )


def prove_confidence_for(args, result):
    osm = float(_arg(args, "osm", 0.0))
    wc = float(_arg(args, "wc", 0.0))
    ring_diff = float(_arg(args, "ring_diff", 0.0))
    reason = _arg(args, "reason", None)
    if abs(osm - wc) > 0.03 or reason is not None:
        expected = "low"
    elif abs(ring_diff) > 0.01:
        expected = "medium"
    else:
        expected = "high"
    violation = result != expected
    emit(
        "CAL.CONF",
        req=["REQ-0013"],
        detail={"called": True, "result": result, "violation": bool(violation)},
    )


def prove_choose(args, result):
    osm = float(_arg(args, "osm", 0.0))
    wc = float(_arg(args, "wc", 0.0))
    reason = _arg(args, "reason", None)

    blind = (osm < 0.005) or (osm < 0.25 * wc)
    replace = (
        wc >= 0.01
        and blind
        and abs(osm - wc) > 0.03
        and reason in {"axis_line", "stale_osm"}
    )
    target = round(wc, 4) if replace else round(osm, 4)
    try:
        got = float(result)
        violation = abs(got - target) > 1e-9
    except Exception:
        violation = True

    emit(
        "CAL.CHOOSE",
        req=["REQ-0013"],
        detail={"called": True, "result": result, "violation": bool(violation)},
    )


def prove_load_osm_file(args, result):
    path = str(_arg(args, "path", "") or "")
    count = len(result.get("elements") or []) if isinstance(result, dict) else 0
    emit(
        "CLI.LOAD_OSM",
        req=["REQ-0014"],
        detail={"gz": path.endswith(".gz"), "count": int(count)},
    )


def prove_cli_measure_water(args, result):
    from_payload = _arg(args, "payload", None) is not None
    water_items = []
    error = None
    if isinstance(result, dict):
        water_items = result.get("water") or []
        error = result.get("water_error")
    thames_ok = False
    for obj in water_items:
        if getattr(obj, "name", None) == "River Thames":
            nm = getattr(obj, "nearest_m", None)
            try:
                if nm is not None and 150.0 <= float(nm) <= 900.0:
                    thames_ok = True
                    break
            except Exception:
                pass
    emit(
        "CLI.MEASURE_WATER",
        req=["REQ-0014"],
        detail={
            "from_payload": bool(from_payload),
            "error_present": error is not None,
            "count": len(water_items),
            "thames_in_range": bool(thames_ok),
        },
    )


def prove_model_facing(args, result):
    facing = None
    why = ""
    if isinstance(result, tuple) and len(result) >= 2:
        facing = float(result[0])
        why = str(result[1])
    emit(
        "CLI.FACING",
        req=["REQ-0015"],
        detail={"facing": facing, "why_wu": "午" in why},
    )


def prove_merge_by_name(args, result):
    items = result if isinstance(result, list) else []
    uids = []
    violation = False
    for line in items:
        uid = getattr(line, "uid", None)
        uids.append(uid)
        if not uid:
            violation = True
        coords = getattr(line, "coords", None) or []
        if len(coords) < 2:
            violation = True
        try:
            if int(getattr(line, "ways", 0)) < 1:
                violation = True
        except Exception:
            violation = True
        share = getattr(line, "hidden_share", None)
        if share is not None:
            try:
                if not (0.0 <= float(share) <= 1.0):
                    violation = True
            except Exception:
                violation = True
    if len(uids) != len(set(uids)):
        violation = True
    emit(
        "WATER.MERGE",
        req=["REQ-0016"],
        detail={"called": True, "violation": bool(violation), "count": len(items)},
    )


PROVE = {
    "geosite.water:_query": prove_query,
    "geosite.water:_query_bbox": prove_query_bbox,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:_coverage_m": prove_coverage_m,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:_measure_waterbody": prove_measure_waterbody,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_cli_measure_water,
    "geosite.cli:_model_facing": prove_model_facing,
}
