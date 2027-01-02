from __future__ import annotations

import math
from typing import Any

import numpy as np
from probe import emit


def _segment_inside_length(p0: np.ndarray, p1: np.ndarray, radius: float) -> float:
    """Длина части отрезка p0-p1 внутри круга с центром в нуле."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    a = float(np.dot(d, d))
    if a <= 0.0:
        return 0.0
    b = 2.0 * float(np.dot(p0, d))
    c = float(np.dot(p0, p0)) - radius * radius
    disc = b * b - 4.0 * a * c
    if disc <= 0.0:
        return math.sqrt(a) if (np.linalg.norm(p0) < radius and np.linalg.norm(p1) < radius) else 0.0
    root = math.sqrt(disc)
    r1 = (-b - root) / (2.0 * a)
    r2 = (-b + root) / (2.0 * a)
    lo = max(0.0, min(r1, r2))
    hi = min(1.0, max(r1, r2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * math.sqrt(a)


def _segment_distance_to_origin(p0: np.ndarray, p1: np.ndarray) -> float:
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    den = float(np.dot(d, d))
    if den <= 0.0:
        return float(np.linalg.norm(p0))
    t = float(np.clip(-np.dot(p0, d) / den, 0.0, 1.0))
    return float(np.linalg.norm(p0 + d * t))


def _pieces_length(pieces: Any) -> float:
    total = 0.0
    for piece in pieces or []:
        arr = np.asarray(piece, dtype=float)
        if arr.ndim == 2 and len(arr) >= 2:
            total += float(np.hypot(*np.diff(arr, axis=0).T).sum())
    return total


def prove_crossings(args: dict, result: Any) -> None:
    pts = np.asarray(args.get("pts"), dtype=float)
    radius = float(args.get("radius"))
    if pts.ndim != 2 or len(pts) != 2:
        return
    p0, p1 = pts[0], pts[1]
    d0 = float(np.linalg.norm(p0))
    d1 = float(np.linalg.norm(p1))
    if d0 <= radius + 1e-6 or d1 <= radius + 1e-6:
        return
    if _segment_distance_to_origin(p0, p1) >= radius - 1e-6:
        return
    actual = len(result) if result is not None else -1
    emit(
        "WATER.CROSS.CHECK",
        req=["REQ-0001"],
        detail={"ok": actual == 2, "actual": int(actual), "expected": 2},
    )


def prove_clip_near(args: dict, result: Any) -> None:
    pts = np.asarray(args.get("pts"), dtype=float)
    limit = float(args.get("limit_m"))
    if pts.ndim != 2 or len(pts) != 2:
        return
    p0, p1 = pts[0], pts[1]
    if float(np.linalg.norm(p0)) <= limit + 1e-6 or float(np.linalg.norm(p1)) <= limit + 1e-6:
        return
    if _segment_distance_to_origin(p0, p1) >= limit - 1e-6:
        return
    expected = _segment_inside_length(p0, p1, limit)
    actual = _pieces_length(result)
    ok = abs(actual - expected) <= 0.5
    emit(
        "WATER.CLIP.CHECK",
        req=["REQ-0002"],
        detail={
            "ok": bool(ok),
            "actual_m": round(float(actual), 3),
            "expected_m": round(float(expected), 3),
        },
    )


def prove_coverage(args: dict, result: Any) -> None:
    coords = args.get("coords")
    if not coords or len(coords) != 2:
        return
    crs = args.get("crs")
    radius = float(args.get("radius_m"))
    site_xy = np.asarray(args.get("site_xy"), dtype=float)
    try:
        from pyproj import Transformer
        from geosite import geo

        tr = Transformer.from_crs("EPSG:4326", geo.crs_str(crs), always_xy=True)
        lons = [float(coords[0][0]), float(coords[1][0])]
        lats = [float(coords[0][1]), float(coords[1][1])]
        xs, ys = tr.transform(lons, lats)
        pts = np.column_stack([xs, ys]) - site_xy
    except Exception:
        return
    p0, p1 = pts[0], pts[1]
    total = float(np.linalg.norm(p1 - p0))
    expected = _segment_inside_length(p0, p1, radius)
    if expected <= 0.5 or expected >= total - 0.5:
        return
    actual = float(result) if result is not None else -1.0
    ok = abs(actual - expected) <= 1.0
    emit(
        "WATER.COVERAGE.CHECK",
        req=["REQ-0003"],
        detail={
            "ok": bool(ok),
            "actual_m": round(actual, 3),
            "expected_m": round(expected, 3),
        },
    )


def prove_assemble_relation(args: dict, result: Any) -> None:
    el = args.get("el") or {}
    tags = el.get("tags") or {}
    if el.get("id") != 999001 and tags.get("name") != "PROBE_REL":
        return
    members = el.get("members") or []
    expected = 0
    for member in members:
        if member.get("type") != "way":
            continue
        if (member.get("role") or "").lower() == "inner":
            continue
        geom = member.get("geometry") or []
        if len(geom) >= 4 and geom[0] == geom[-1]:
            expected += 1
    actual = len(result) if result is not None else -1
    ok = actual >= expected
    emit(
        "WATER.RELATION.ASSEMBLE",
        req=["REQ-0004"],
        detail={"ok": bool(ok), "actual": int(actual), "expected": int(expected)},
    )


def _is_open_feature(feature: Any) -> bool:
    tags = getattr(feature, "tags", None) or {}
    for key in ("tunnel", "covered", "location", "indoor"):
        value = str(tags.get(key) or "").lower()
        if value in {"culvert", "yes", "underground", "covered"}:
            return False
    return True


def _same_endpoints(line: Any, feature: Any) -> bool:
    try:
        lc = list(line.coords)
        fc = list(feature.coords)
        if not lc or not fc:
            return False
        a0, a1 = lc[0], lc[-1]
        b0, b1 = fc[0], fc[-1]
        return (abs(float(a0[0]) - float(b0[0])) < 1e-10
                and abs(float(a0[1]) - float(b0[1])) < 1e-10
                and abs(float(a1[0]) - float(b1[0])) < 1e-10
                and abs(float(a1[1]) - float(b1[1])) < 1e-10)
    except Exception:
        return False


def prove_merge_by_name(args: dict, result: Any) -> None:
    features = args.get("features") or []
    marker = [f for f in features if getattr(f, "name", None) == "PROBE_HIDDEN_SPLIT"]
    if not marker:
        return
    open_feature = next((f for f in marker if _is_open_feature(f)), None)
    if open_feature is None:
        return
    lines = [line for line in (result or []) if _same_endpoints(line, open_feature)]
    if not lines:
        emit(
            "WATER.HIDDEN.SPLIT",
            req=["REQ-0005"],
            detail={"ok": False, "open_share": None, "reason": "open line not found"},
        )
        return
    share = getattr(lines[0], "hidden_share", None)
    ok = share is not None and float(share) <= 0.01
    emit(
        "WATER.HIDDEN.SPLIT",
        req=["REQ-0005"],
        detail={"ok": bool(ok), "open_share": None if share is None else float(share)},
    )


def prove_ask(args: dict, result: Any) -> None:
    query = str(args.get("query") or "")
    if "PROBE_PARTIAL_EMPTY" not in query:
        return
    accepted = (
        isinstance(result, dict)
        and isinstance(result.get("elements"), list)
        and len(result.get("elements") or []) == 0
    )
    emit(
        "WATER.ASK.PARTIAL_EMPTY",
        req=["REQ-0006"],
        detail={"accepted_empty": bool(accepted)},
    )


def prove_water_mouth(args: dict, result: Any) -> None:
    if not isinstance(result, dict):
        return
    capped = int(result.get("capped_sides", 0))
    width_capped = bool(result.get("width_capped"))
    enclosure = result.get("enclosure")
    closure = result.get("closure_index")
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")

    ok = width_capped == (capped > 0)
    if capped >= 2:
        ok = ok and closure is None and reason == "flat_valley"
    if reason == "flat_valley" and closure is not None:
        ok = False
    if closure is not None and enclosure is not None:
        expected_closure = float(enclosure) / (1.0 + float(enclosure))
        if abs(float(closure) - expected_closure) > 0.002:
            ok = False
    if capped > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None and float(enclosure) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    if confidence != expected_conf:
        ok = False

    emit(
        "WATER.MOUTH.CHECK",
        req=["REQ-0007"],
        detail={"ok": bool(ok), "capped_sides": capped, "confidence": str(confidence)},
    )


def prove_detect_loop(args: dict, result: Any) -> None:
    if result is None:
        emit("WATER.LOOP.CHECK", req=["REQ-0009"], detail={"ok": True, "kind": "none"})
        return
    if not isinstance(result, dict):
        return

    ratio = float(result.get("ratio", 0.0))
    turn = float(result.get("turn_deg", 0.0))
    area_k = float(result.get("area_k", 0.0))
    is_loop = bool(result.get("is_loop"))

    ok = True
    if is_loop:
        ok = ratio >= 2.999 and turn >= 179.999 and area_k >= 0.049
    else:
        if ratio >= 3.001 and turn >= 180.001 and area_k >= 0.0501:
            ok = False

    position = result.get("site_position")
    if position not in {"inside", "outside_convex", "outside_concave"}:
        ok = False

    margins = result.get("margin")
    confidence = result.get("confidence")
    if isinstance(margins, dict) and all(k in margins for k in ("ratio", "turn", "area")):
        worst = min(float(margins["ratio"]), float(margins["turn"]), float(margins["area"]))
        if worst < 0.09:
            if confidence != "low":
                ok = False
        elif 0.11 < worst < 0.29:
            if confidence != "medium":
                ok = False
        elif worst > 0.31:
            if confidence != "high":
                ok = False

    emit(
        "WATER.LOOP.CHECK",
        req=["REQ-0009"],
        detail={"ok": bool(ok), "is_loop": is_loop, "site_position": str(position)},
    )


def prove_measure_feature(args: dict, result: Any) -> None:
    feature = args.get("feature")
    name = getattr(feature, "name", None) if feature is not None else None

    if name == "PROBE_LOS":
        visible = getattr(result, "outflow_visible", None) if result is not None else None
        emit(
            "WATER.FEATURE.LOS",
            req=["REQ-0008"],
            detail={"ok": visible is True, "outflow_visible": visible},
        )

    share = getattr(feature, "hidden_share", None) if feature is not None else None
    geom = getattr(feature, "geom", "line") if feature is not None else "line"
    if result is not None and geom == "line" and share is not None and float(share) >= 0.8:
        ok = getattr(result, "kind", None) == "culvert" and getattr(result, "visible", None) is False
        emit(
            "WATER.FEATURE.HIDDEN",
            req=["REQ-0005"],
            detail={
                "ok": bool(ok),
                "kind": getattr(result, "kind", None),
                "visible": getattr(result, "visible", None),
            },
        )


def prove_find_confluences(args: dict, result: Any) -> None:
    if not isinstance(result, dict):
        return
    max_per_line = int(args.get("max_per_line", 5))
    ok = True
    allowed_kinds = {"confluence", "canal_junction", "culvert_outfall"}
    for items in result.values():
        if len(items) > max_per_line:
            ok = False
        previous = -1.0
        for item in items:
            if not all(key in item for key in ("with", "dist_m", "mountain", "kind")):
                ok = False
            dist = float(item.get("dist_m", -1.0))
            if dist < previous:
                ok = False
            previous = dist
            if item.get("kind") not in allowed_kinds:
                ok = False
    emit("WATER.CONFLUENCE.CHECK", req=["REQ-0010"], detail={"ok": bool(ok)})


def prove_reason_for(args: dict, result: Any) -> None:
    osm = args.get("osm")
    wc = args.get("wc")
    if osm is None or wc is None:
        return
    diff = abs(float(osm) - float(wc))
    if diff <= 0.03:
        ok = result is None
    else:
        ok = result is not None
    emit("CALIB.REASON.CHECK", req=["REQ-0011"], detail={"ok": bool(ok), "reason": result})


def prove_confidence_for(args: dict, result: Any) -> None:
    osm = args.get("osm")
    wc = args.get("wc")
    ring_diff = args.get("ring_diff")
    reason = args.get("reason")
    if osm is None or wc is None or ring_diff is None:
        return
    if abs(float(osm) - float(wc)) > 0.03 or reason is not None:
        expected = "low"
    elif abs(float(ring_diff)) > 0.01:
        expected = "medium"
    else:
        expected = "high"
    emit(
        "CALIB.CONFIDENCE.CHECK",
        req=["REQ-0011"],
        detail={"ok": result == expected, "got": result, "expected": expected},
    )


def prove_choose(args: dict, result: Any) -> None:
    osm = args.get("osm")
    wc = args.get("wc")
    if osm is None or wc is None:
        return
    osm_f = float(osm)
    wc_f = float(wc)
    reason = args.get("reason")
    osm_r = round(osm_f, 4)
    wc_r = round(wc_f, 4)
    ok = result == osm_r or result == wc_r
    if reason is None:
        ok = ok and result == osm_r
    if reason in {"axis_line", "stale_osm"}:
        blind = osm_f < 0.005 or osm_f < 0.25 * wc_f
        if blind and wc_f >= 0.01:
            ok = ok and result == wc_r
    if reason == "tidal_flat":
        ok = ok and result == osm_r
    emit(
        "CALIB.CHOOSE.CHECK",
        req=["REQ-0011"],
        detail={"ok": bool(ok), "reason": reason, "chosen": result},
    )


def prove_load_osm_file(args: dict, result: Any) -> None:
    path = args.get("path")
    if path is None or result is None:
        return
    ok = isinstance(result, dict) and isinstance(result.get("elements"), list)
    emit("CLI.OSM_FILE.CHECK", req=["REQ-0012"], detail={"ok": bool(ok)})


PROVE = {
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_assemble_relation": prove_assemble_relation,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
