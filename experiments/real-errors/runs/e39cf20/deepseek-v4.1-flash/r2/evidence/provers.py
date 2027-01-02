from __future__ import annotations

import math
import re

from probe import emit


def _angle_from_north(az: float) -> float:
    return abs((float(az) + 180.0) % 360.0 - 180.0)


def prove_parse_features(args, result):
    payload = args.get("payload") or {}
    markers = set()
    for el in payload.get("elements") or []:
        tags = el.get("tags") or {}
        name = tags.get("name")
        if name in {"REL_LINE_TEST", "REL_AREA_TEST"}:
            markers.add(name)

    features = list(result or [])
    if "REL_LINE_TEST" in markers:
        has_line = any(
            getattr(f, "name", None) == "REL_LINE_TEST"
            and getattr(f, "geom", "line") == "line"
            and getattr(f, "kind", None) in {"river", "stream", "canal"}
            for f in features
        )
        emit(
            "PARSE.FEATURES",
            req=["REQ-0001"],
            detail={"marker": "REL_LINE_TEST", "has_line": bool(has_line)},
        )

    if "REL_AREA_TEST" in markers:
        has_area_hole = any(
            getattr(f, "name", None) == "REL_AREA_TEST"
            and getattr(f, "geom", "line") == "area"
            and len(getattr(f, "holes", None) or []) > 0
            for f in features
        )
        emit(
            "PARSE.FEATURES",
            req=["REQ-0001"],
            detail={"marker": "REL_AREA_TEST", "has_area_hole": bool(has_area_hole)},
        )


def prove_coverage(args, result):
    coords = args.get("coords")
    if not coords or len(coords) != 2 or result is None:
        return
    site_xy = args.get("site_xy")
    crs = args.get("crs")
    radius = float(args.get("radius_m") or 2000.0)
    if site_xy is None or crs is None:
        return

    try:
        import numpy as np
        from pyproj import Transformer

        from geosite import geo

        tr = Transformer.from_crs(
            "EPSG:4326", geo.crs_str(crs), always_xy=True
        )
        xs, ys = tr.transform([coords[0][0], coords[1][0]],
                              [coords[0][1], coords[1][1]])
        pts = np.column_stack([xs, ys]) - np.asarray(site_xy, dtype=float)
        if float(np.hypot(*(pts[1] - pts[0]))) <= 10000.0:
            return

        exact = 0.0
        r2 = radius * radius
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            aa = float(np.dot(d, d))
            if aa <= 0.0:
                continue
            bb = 2.0 * float(np.dot(a, d))
            cc = float(np.dot(a, a)) - r2
            disc = bb * bb - 4.0 * aa * cc
            if disc <= 0.0:
                continue
            root = math.sqrt(disc)
            t1 = (-bb - root) / (2.0 * aa)
            t2 = (-bb + root) / (2.0 * aa)
            lo = max(0.0, min(t1, t2))
            hi = min(1.0, max(t1, t2))
            if hi > lo:
                exact += (hi - lo) * math.sqrt(aa)

        within = abs(float(result) - exact) <= 10.0
        emit(
            "COVERAGE.CALC",
            req=["REQ-0003"],
            detail={
                "two_point_long": True,
                "within_10m": bool(within),
                "reported": round(float(result), 1),
                "exact": round(exact, 1),
            },
        )
    except Exception:
        return


def prove_nearest_coast(args, result):
    payload = args.get("payload") or {}
    marked = any(
        int(el.get("id") or 0) == 987654
        for el in payload.get("elements") or []
    )
    if not marked:
        return
    dist = None if result is None else float(result)
    within = dist is not None and 50.0 <= dist <= 500.0
    emit(
        "COAST.NEAREST",
        req=["REQ-0006"],
        detail={
            "coast_segment_test": True,
            "within_expected": bool(within),
            "distance_m": None if dist is None else round(dist, 1),
        },
    )


def prove_query(args, result):
    query = result or ""
    has_way_landuse = bool(
        re.search(r'way\(around:[^;]*\["landuse"', query)
    )
    emit(
        "QUERY.MAIN",
        req=["REQ-0007"],
        detail={"way_landuse": has_way_landuse},
    )


def prove_query_bbox(args, result):
    query = result or ""
    has_way_landuse = bool(re.search(r'way\["landuse"', query))
    emit(
        "QUERY.BBOX",
        req=["REQ-0007"],
        detail={"way_landuse": has_way_landuse},
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    confidence = result.get("closure_confidence")
    capped_sides = int(result.get("capped_sides") or 0)

    if closure is None or enclosure is None:
        formula_ok = True
    else:
        expected = float(enclosure) / (1.0 + float(enclosure))
        formula_ok = abs(float(closure) - expected) <= 0.002

    pair_needed = closure is not None or enclosure is not None
    pair_ok = (not pair_needed) or confidence in {"low", "medium", "high"}

    if capped_sides > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None and float(enclosure) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    confidence_rule_ok = confidence == expected_conf

    emit(
        "MOUTH.CALC",
        req=["REQ-0008"],
        detail={
            "closure_ge_0_7": closure is not None and float(closure) >= 0.7,
            "not_capped": (
                result.get("width_capped") is False and capped_sides == 0
            ),
            "flat_valley": result.get("closure_reason") == "flat_valley",
            "capped_two": capped_sides == 2,
            "closure_null": closure is None,
            "formula_ok": bool(formula_ok),
            "confidence_pair_ok": bool(pair_ok),
            "confidence_rule_ok": bool(confidence_rule_ok),
        },
    )


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    violation = False
    if is_loop:
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        violation = not (
            ratio >= 2.995 and turn >= 179.9 and area_k >= 0.049
        )
    emit(
        "LOOP.DETECT",
        req=["REQ-0010"],
        detail={
            "is_loop": is_loop,
            "threshold_violation": bool(violation),
        },
    )


def prove_measure_water(args, result):
    if not isinstance(result, (list, tuple)):
        return
    thames = [
        m for m in result if getattr(m, "name", None) == "River Thames"
    ]
    if not thames:
        return
    emit(
        "WATER.MEASURE",
        req=["REQ-0011"],
        detail={
            "thames_present": True,
            "thames_tidal_true": any(
                getattr(m, "tidal", None) is True for m in thames
            ),
            "thames_tidal_none": any(
                getattr(m, "tidal", None) is None for m in thames
            ),
            "thames_known_limit": any(
                getattr(m, "tidal_source", None) == "known_limit"
                for m in thames
            ),
            "thames_no_wide_reason": any(
                getattr(m, "tidal_reason", None) == "no_wide_payload"
                for m in thames
            ),
        },
    )


def prove_measure_feature(args, result):
    feature = args.get("feature")
    marker = getattr(feature, "name", None)
    if marker not in {
        "NEAR_AZ_TEST",
        "NO_CIRCLE_TEST",
        "VISIBILITY_TEST",
        "HIDDEN_LOW_TEST",
        "HIDDEN_HIGH_TEST",
    }:
        return
    if result is None:
        return

    detail = {"marker": marker}

    if marker == "NEAR_AZ_TEST":
        nearest_m = getattr(result, "nearest_m", None)
        detail["nearest_m_ok"] = (
            nearest_m is not None and 400.0 <= float(nearest_m) <= 700.0
        )
        az = getattr(result, "nearest_azimuth_deg", None)
        detail["nearest_az_north_ok"] = (
            az is not None and _angle_from_north(float(az)) <= 7.5
        )

    elif marker == "NO_CIRCLE_TEST":
        length = getattr(result, "length_2km_m", None)
        detail["length_zero"] = (
            length is not None and abs(float(length)) < 0.1
        )
        detail["in_out_absent"] = (
            getattr(result, "in_mountain", None) is None
            and getattr(result, "out_mountain", None) is None
        )

    elif marker == "VISIBILITY_TEST":
        detail["mouth_present"] = (
            getattr(result, "water_mouth", None) is not None
        )
        detail["visible_boolean"] = isinstance(
            getattr(result, "outflow_visible", None), bool
        )

    elif marker in {"HIDDEN_LOW_TEST", "HIDDEN_HIGH_TEST"}:
        detail["kind"] = getattr(result, "kind", None)
        visible = getattr(result, "visible", None)
        detail["visible"] = visible if isinstance(visible, bool) else None

    emit("FEATURE.MEASURE", req=["REQ-0002", "REQ-0004", "REQ-0005", "REQ-0009"], detail=detail)


PROVE = {
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:nearest_coast_m": prove_nearest_coast,
    "geosite.water:_query": prove_query,
    "geosite.water:_query_bbox": prove_query_bbox,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:measure_feature": prove_measure_feature,
}
