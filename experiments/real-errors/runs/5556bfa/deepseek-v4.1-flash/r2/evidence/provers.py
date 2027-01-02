from __future__ import annotations

import math

import numpy as np
from probe import emit


def _attr(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _outside_secant(pts, radius: float) -> bool:
    """Есть ли отрезок, обе вершины которого снаружи, а сам он проходит через круг."""
    try:
        arr = np.asarray(pts, dtype=float)
    except Exception:
        return False
    if arr.ndim != 2 or arr.shape[0] < 2 or arr.shape[1] < 2:
        return False
    r = float(radius)
    if not math.isfinite(r) or r <= 0:
        return False
    d = np.hypot(arr[:, 0], arr[:, 1])
    eps = max(1e-9, r * 1e-9)
    mask = (d[:-1] > r + eps) & (d[1:] > r + eps)
    if not np.any(mask):
        return False
    a = arr[:-1][mask]
    b = arr[1:][mask]
    v = b - a
    vv = np.einsum("ij,ij->i", v, v)
    vv = np.where(vv == 0.0, 1.0, vv)
    t = np.clip(-np.einsum("ij,ij->i", a, v) / vv, 0.0, 1.0)
    proj = a + v * t[:, None]
    dist = np.hypot(proj[:, 0], proj[:, 1])
    return bool(np.any(dist < r - max(1e-6, r * 1e-7)))


def _grid_value(grid, point):
    try:
        value = float(grid.point_value(float(point[0]), float(point[1])))
    except Exception:
        return None
    if not math.isfinite(value):
        return None
    return value


def prove_measure_feature(args, result):
    if result is None:
        emit(
            "WATER.FEATURE",
            req=["REQ-0001", "REQ-0005", "REQ-0007"],
            detail={
                "result_none": True,
                "kind": None,
                "hidden_ge08": False,
                "hidden_bad": False,
                "flow_rule": None,
                "tidal": None,
                "flow_confidence_missing": False,
                "mouth_present": False,
                "grid_present": args.get("grid") is not None,
                "outflow_visible_is_null": False,
            },
        )
        return

    kind = _attr(result, "kind")
    share = _attr(result, "hidden_share")
    visible = _attr(result, "visible")
    hidden_ge08 = share is not None and float(share) >= 0.8
    hidden_bad = hidden_ge08 and (kind != "culvert" or visible is not False)

    flow_chosen = _attr(result, "flow_chosen")
    flow_confidence = _attr(result, "flow_confidence")
    flow_confidence_missing = flow_chosen is not None and flow_confidence is None

    mouth = _attr(result, "water_mouth")
    outflow = _attr(result, "outflow_visible")

    emit(
        "WATER.FEATURE",
        req=["REQ-0001", "REQ-0005", "REQ-0007"],
        detail={
            "result_none": False,
            "kind": kind,
            "hidden_share": share,
            "hidden_ge08": bool(hidden_ge08),
            "hidden_bad": bool(hidden_bad),
            "visible": visible,
            "tidal": _attr(result, "tidal"),
            "flow_rule": _attr(result, "flow_rule"),
            "flow_confidence": flow_confidence,
            "flow_confidence_missing": bool(flow_confidence_missing),
            "mouth_present": mouth is not None,
            "grid_present": args.get("grid") is not None,
            "outflow_visible": outflow,
            "outflow_visible_is_null": outflow is None,
        },
    )


def prove_one_entry_per_name(args, result):
    metrics = args.get("metrics") or []
    output = result or []

    by_name = {}
    input_pairs = set()
    for metric in metrics:
        name = _attr(metric, "name")
        kind = _attr(metric, "kind")
        ident = _attr(metric, "id")
        input_pairs.add((name if name is not None else ident, kind))
        if name:
            by_name.setdefault(name, set()).add(kind)

    mixed_same_name_kinds = any(len(kinds) > 1 for kinds in by_name.values())

    output_pairs = set()
    hidden_inconsistent = 0
    for metric in output:
        name = _attr(metric, "name")
        kind = _attr(metric, "kind")
        ident = _attr(metric, "id")
        output_pairs.add((name if name is not None else ident, kind))
        share = _attr(metric, "hidden_share")
        visible = _attr(metric, "visible")
        if share is not None and float(share) >= 0.8:
            if kind != "culvert" or visible is not False:
                hidden_inconsistent += 1

    emit(
        "ONE_ENTRY.DONE",
        req=["REQ-0001", "REQ-0002"],
        detail={
            "mixed_same_name_kinds": bool(mixed_same_name_kinds),
            "name_kind_pairs_preserved": bool(input_pairs == output_pairs),
            "out_hidden_inconsistent_count": hidden_inconsistent,
            "input_groups": len(input_pairs),
            "output_groups": len(output_pairs),
        },
    )


def prove_measure_water(args, result):
    lat = args.get("lat")
    try:
        lat = float(lat) if lat is not None else None
    except Exception:
        lat = None
    emit(
        "WATER.MEASURE",
        req=["REQ-0003"],
        detail={
            "lat": lat,
            "payload_present": args.get("payload") is not None,
            "allow_network": args.get("allow_network", True),
            "radius_m": args.get("radius_m"),
            "result_count": len(result) if result is not None else None,
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit(
            "WATER.MOUTH",
            req=["REQ-0004"],
            detail={
                "capped_sides": 0,
                "closure_index": None,
                "closure_reason": None,
                "closure_confidence": None,
                "range_bad": False,
                "capped2_bad": False,
                "confidence_missing": False,
                "capped_not_low": False,
            },
        )
        return

    ci = result.get("closure_index")
    enclosure = result.get("enclosure")
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")
    capped_sides = int(result.get("capped_sides") or 0)

    try:
        range_bad = ci is not None and not (0.0 <= float(ci) < 1.0)
    except Exception:
        range_bad = ci is not None

    capped2_bad = capped_sides >= 2 and not (ci is None and reason == "flat_valley")
    confidence_missing = (ci is not None or enclosure is not None) and confidence is None
    capped_not_low = capped_sides > 0 and confidence != "low"

    emit(
        "WATER.MOUTH",
        req=["REQ-0004"],
        detail={
            "closure_index": ci,
            "closure_reason": reason,
            "closure_confidence": confidence,
            "enclosure": enclosure,
            "width_capped": result.get("width_capped"),
            "capped_sides": capped_sides,
            "range_bad": bool(range_bad),
            "capped2_bad": bool(capped2_bad),
            "confidence_missing": bool(confidence_missing),
            "capped_not_low": bool(capped_not_low),
        },
    )


def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start = args.get("start")
    end = args.get("end")
    start_valid = _grid_value(grid, start) is not None if start is not None else False
    end_valid = _grid_value(grid, end) is not None if end is not None else False
    emit(
        "LOS.CALL",
        req=["REQ-0005"],
        detail={
            "start_valid": bool(start_valid),
            "end_valid": bool(end_valid),
            "start_missing_end_valid": bool(end_valid and not start_valid),
            "result_is_none": result is None,
            "result": result,
        },
    )


def prove_crossings_with_circle(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    try:
        radius_f = float(radius)
    except Exception:
        radius_f = 0.0
    outside_secant = _outside_secant(pts, radius_f)
    count = len(result) if result is not None else 0
    emit(
        "CROSSINGS.CIRCLE",
        req=["REQ-0006"],
        detail={
            "radius": radius_f,
            "outside_secant": bool(outside_secant),
            "returned_count": count,
            "outside_secant_empty": bool(outside_secant and count == 0),
        },
    )


def prove_clip_near(args, result):
    pts = args.get("pts")
    try:
        limit = float(args.get("limit_m"))
    except Exception:
        limit = 0.0
    outside_secant = _outside_secant(pts, limit)
    count = len(result) if result is not None else 0
    emit(
        "CLIP.NEAR",
        req=["REQ-0006"],
        detail={
            "limit_m": limit,
            "outside_secant": bool(outside_secant),
            "returned_count": count,
            "outside_secant_empty": bool(outside_secant and count == 0),
        },
    )


def prove_clip_runs_near(args, result):
    pts = args.get("pts")
    try:
        limit = float(args.get("limit_m"))
    except Exception:
        limit = 0.0
    outside_secant = _outside_secant(pts, limit)
    count = len(result) if result is not None else 0
    emit(
        "CLIP.RUNS",
        req=["REQ-0006"],
        detail={
            "limit_m": limit,
            "outside_secant": bool(outside_secant),
            "returned_count": count,
            "outside_secant_empty": bool(outside_secant and count == 0),
        },
    )


def prove_ask(args, result):
    query = str(args.get("query") or "")
    marker = "AUDIT_ONE_EMPTY_ONE_ERROR" in query
    returned_empty = isinstance(result, dict) and len(result.get("elements") or []) == 0
    emit(
        "OVERPASS.ASK",
        req=["REQ-0008"],
        detail={
            "audit_marker": bool(marker),
            "returned_dict": isinstance(result, dict),
            "returned_empty": bool(returned_empty),
            "returned_elements": (
                len(result.get("elements") or []) if isinstance(result, dict) else None
            ),
        },
    )


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:_ask": prove_ask,
}
