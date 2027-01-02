from __future__ import annotations

import math

import numpy as np

from probe import emit


def _arr(value):
    return np.asarray(value, dtype=float)


def _to_utm(coords, epsg):
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack([xs, ys])


def _exact_circle_intersections(pts, radius):
    pts = _arr(pts)
    out = []
    for i in range(len(pts) - 1):
        p = pts[i]
        d = pts[i + 1] - p
        a = float(np.dot(d, d))
        if a < 1e-18:
            continue
        b = 2.0 * float(np.dot(p, d))
        c = float(np.dot(p, p) - radius * radius)
        disc = b * b - 4.0 * a * c
        if disc < -1e-8:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        roots = [(-b - root) / (2.0 * a)]
        other = (-b + root) / (2.0 * a)
        if abs(other - roots[0]) > 1e-10:
            roots.append(other)
        for t in sorted(roots):
            if -1e-9 <= t <= 1.0 + 1e-9:
                tt = min(1.0, max(0.0, t))
                out.append(p + d * tt)
    return out


def _segment_inside_length(p, q, radius):
    p = _arr(p)
    q = _arr(q)
    d = q - p
    a = float(np.dot(d, d))
    if a < 1e-18:
        return 0.0
    length = math.sqrt(a)
    b = 2.0 * float(np.dot(p, d))
    c = float(np.dot(p, p) - radius * radius)
    disc = b * b - 4.0 * a * c
    if disc < -1e-8:
        return length if c <= 0.0 else 0.0
    disc = max(0.0, disc)
    root = math.sqrt(disc)
    t1 = (-b - root) / (2.0 * a)
    t2 = (-b + root) / (2.0 * a)
    lo = max(0.0, min(t1, t2))
    hi = min(1.0, max(t1, t2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * length


def _inside_length(pts, radius):
    pts = _arr(pts)
    if len(pts) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        total += _segment_inside_length(a, b, radius)
    return total


def _is_nan(value):
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return True


def _independent_los(grid, start, end, *, eye_m=2.0, step_m=50.0):
    start = _arr(start)
    end = _arr(end)
    dx, dy = float(end[0] - start[0]), float(end[1] - start[1])
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = grid.point_value(float(start[0]), float(start[1]))
    z1 = grid.point_value(float(end[0]), float(end[1]))
    if _is_nan(z0) or _is_nan(z1):
        return None
    h0, h1 = float(z0) + eye_m, float(z1) + 0.5
    n = max(2, int(length / step_m))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(float(start[0]) + dx * t, float(start[1]) + dy * t)
        if _is_nan(z):
            continue
        if float(z) > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def _metric_get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def prove_water_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0001"], detail={"result_none": True})
        return

    capped = result.get("capped_sides")
    width_capped = bool(result.get("width_capped"))
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    reason = result.get("closure_reason")
    lh = result.get("left_hill_m")
    rh = result.get("right_hill_m")
    width = result.get("width_m")
    conf = result.get("closure_confidence")

    bad_cap_state = capped not in (0, 1, 2) or width_capped != (capped > 0)
    bad_flat_state = capped == 2 and not (ci is None and reason == "flat_valley")
    bad_index_range = ci is not None and not (0.0 <= float(ci) <= 1.0)

    bad_formula = False
    if enc is not None:
        if width is None or float(width) <= 0.0 or lh is None or rh is None:
            bad_formula = True
        else:
            expected_enc = (float(lh) + float(rh)) / float(width)
            if abs(float(enc) - expected_enc) > max(0.002, abs(expected_enc) * 0.005):
                bad_formula = True
            if ci is not None:
                expected_ci = expected_enc / (1.0 + expected_enc)
                if abs(float(ci) - expected_ci) > 0.003:
                    bad_formula = True
    if ci is not None and enc is None:
        bad_formula = True

    if capped and capped > 0:
        expected_conf = "low"
    elif enc is not None and float(enc) < 0.05:
        expected_conf = "low"
    elif enc is not None and float(enc) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    bad_confidence = conf != expected_conf

    flat_ok = (
        capped == 2
        and ci is None
        and reason == "flat_valley"
        and width_capped is True
        and conf == "low"
    )
    v_ok = ci is not None and float(ci) >= 0.7 and not width_capped

    emit(
        "WATER.MOUTH",
        req=["REQ-0001"],
        detail={
            "bad_cap_state": bool(bad_cap_state),
            "bad_flat_state": bool(bad_flat_state),
            "bad_index_range": bool(bad_index_range),
            "bad_formula": bool(bad_formula),
            "bad_confidence": bool(bad_confidence),
            "flat_valley_ok": bool(flat_ok),
            "v_valley_ok": bool(v_ok),
        },
    )


def prove_measure_feature(args, result):
    if result is None:
        emit("WATER.MEASURE_FEATURE", req=["REQ-0002", "REQ-0003", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0015"],
             detail={"result_none": True})
        return

    feature = args.get("feature")
    grid = args.get("grid")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    meso_radius = args.get("meso_radius_m", 8000.0)

    geom = _metric_get(result, "geom", "line")
    visible = _metric_get(result, "visible")
    hidden_share = _metric_get(result, "hidden_share")
    kind = _metric_get(result, "kind")
    in_m = _metric_get(result, "in_mountain")
    out_m = _metric_get(result, "out_mountain")
    length_2km = _metric_get(result, "length_2km_m")
    flow_chosen = _metric_get(result, "flow_chosen")
    flow_conf = _metric_get(result, "flow_confidence")
    same_reason = _metric_get(result, "same_mountain_reason")
    mouth = _metric_get(result, "water_mouth")
    outflow_visible = _metric_get(result, "outflow_visible")

    no_circle_has_flow_fields = bool(
        length_2km is not None
        and float(length_2km) <= 0.0
        and (in_m is not None or out_m is not None or flow_chosen is not None or flow_conf is not None)
    )

    visibility_mismatch = False
    if grid is not None and mouth is not None and feature is not None and site_xy is not None and epsg is not None:
        try:
            coords = list(getattr(feature, "coords", []) or [])
            if len(coords) >= 2:
                site_abs = _arr(site_xy)
                pts = _to_utm(coords, epsg) - site_abs
                cross = _exact_circle_intersections(pts, float(meso_radius))
                if cross:
                    if flow_chosen == "downstream_toward_start":
                        exit_rel = cross[0]
                    else:
                        exit_rel = cross[-1]
                    exit_abs = site_abs + _arr(exit_rel)
                    expected = _independent_los(grid, site_abs, exit_abs)
                    if expected is not None:
                        if outflow_visible is None or bool(outflow_visible) != bool(expected):
                            visibility_mismatch = True
        except Exception:
            pass

    # «Труба — свойство всей линии»: правило про culvert относится к линейным водотокам.
    # Контур водоёма (geom == "area") своих речных полей не получает (E-018), и вид у него —
    # вид водоёма (lake / dock / sea), а не culvert, поэтому это правило к нему не применяем.
    hidden_state_mismatch = False
    if geom == "line" and hidden_share is not None:
        share = float(hidden_share)
        if share >= 0.8:
            if kind != "culvert" or visible is not False:
                hidden_state_mismatch = True
        elif getattr(feature, "kind", None) in {"river", "stream", "canal"}:
            if kind == "culvert" or visible is not True:
                hidden_state_mismatch = True

    area_has_river_fields = False
    area_shape_bad = False
    if geom == "area":
        river_values = [
            _metric_get(result, "in_mountain"),
            _metric_get(result, "out_mountain"),
            _metric_get(result, "bend"),
            _metric_get(result, "bend_kind"),
            _metric_get(result, "curvature_radius_m"),
            _metric_get(result, "straight_at_site"),
            _metric_get(result, "water_mouth"),
            _metric_get(result, "outflow_visible"),
            _metric_get(result, "flow_chosen"),
            _metric_get(result, "flow_rule"),
            _metric_get(result, "flow_confidence"),
            _metric_get(result, "tidal"),
            _metric_get(result, "loop"),
        ]
        area_has_river_fields = any(value is not None for value in river_values)
        try:
            coords = list(getattr(feature, "coords", []) or [])
            closed = len(coords) >= 4 and coords[0] == coords[-1]
            if closed:
                area_m2 = _metric_get(result, "area_m2")
                inside = _metric_get(result, "site_inside")
                if area_m2 is None or float(area_m2) < 0.0 or not isinstance(inside, bool):
                    area_shape_bad = True
        except Exception:
            pass

    bad_same_mountain_no_reason = bool(
        geom == "line"
        and visible is True
        and in_m is not None
        and in_m == out_m
        and length_2km is not None
        and float(length_2km) > 0.0
        and same_reason is None
    )

    bad_short_tangent_confidence = bool(
        same_reason in {"короткий кусок", "касательная"}
        and getattr(feature, "kind", None) in {"river", "stream"}
        and flow_chosen is not None
        and flow_conf != "low"
    )

    bad_reason_hidden = bool(geom == "line" and visible is False and same_reason is not None)

    bad_flow_conf_missing = flow_chosen is not None and flow_conf not in {"low", "medium", "high"}

    bad_mouth_conf_missing = False
    if mouth is not None and (mouth.get("closure_index") is not None or mouth.get("enclosure") is not None):
        bad_mouth_conf_missing = mouth.get("closure_confidence") not in {"low", "medium", "high"}

    bad_tidal_rule = bool(
        _metric_get(result, "tidal") is True
        and kind in {"river", "stream"}
        and _metric_get(result, "flow_rule") != 2
    )

    emit(
        "WATER.MEASURE_FEATURE",
        req=["REQ-0002", "REQ-0003", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0015"],
        detail={
            "visibility_mismatch": bool(visibility_mismatch),
            "no_circle_has_flow_fields": bool(no_circle_has_flow_fields),
            "hidden_state_mismatch": bool(hidden_state_mismatch),
            "area_has_river_fields": bool(area_has_river_fields),
            "area_shape_bad": bool(area_shape_bad),
            "bad_same_mountain_no_reason": bool(bad_same_mountain_no_reason),
            "bad_short_tangent_confidence": bool(bad_short_tangent_confidence),
            "bad_reason_hidden": bool(bad_reason_hidden),
            "bad_flow_conf_missing": bool(bad_flow_conf_missing),
            "bad_mouth_conf_missing": bool(bad_mouth_conf_missing),
            "bad_tidal_rule": bool(bad_tidal_rule),
        },
    )


def prove_coverage(args, result):
    coords = args.get("coords")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    radius = float(args.get("radius_m", 2000.0))
    expected = None
    try:
        if not coords or len(coords) < 2 or site_xy is None or epsg is None:
            expected = 0.0
        else:
            pts = _to_utm(coords, epsg) - _arr(site_xy)
            expected = _inside_length(pts, radius)
    except Exception:
        expected = None
    mismatch = False
    if expected is not None and result is not None:
        mismatch = abs(float(result) - float(expected)) > 1.0
    emit(
        "WATER.COVERAGE",
        req=["REQ-0004"],
        detail={"coverage_mismatch": bool(mismatch), "expected": expected, "result": result},
    )


def prove_crossings(args, result):
    pts = args.get("pts")
    radius = float(args.get("radius", args.get("radius_m", 0.0)))
    expected = []
    try:
        if pts is not None and radius > 0.0:
            expected = _exact_circle_intersections(pts, radius)
    except Exception:
        expected = []
    missed = bool(len(expected) > 0 and len(result or []) == 0)
    emit(
        "WATER.CROSSINGS",
        req=["REQ-0005"],
        detail={"crossing_missed": missed, "expected_n": len(expected), "result_n": len(result or [])},
    )


def prove_clip(args, result):
    pts = args.get("pts")
    limit = float(args.get("limit_m", 0.0))
    pieces = result or []
    outside = False
    for piece in pieces:
        try:
            arr = _arr(piece)
            if len(arr):
                if float(np.max(np.hypot(arr[:, 0], arr[:, 1]))) > limit + 1e-3:
                    outside = True
                    break
        except Exception:
            continue
    expected_len = 0.0
    try:
        if pts is not None and limit > 0.0:
            expected_len = _inside_length(pts, limit)
    except Exception:
        expected_len = 0.0
    missed = bool(expected_len > 1.0 and len(pieces) == 0)
    emit(
        "WATER.CLIP",
        req=["REQ-0006"],
        detail={"clip_outside": bool(outside), "clip_missed": missed, "expected_inside_len": expected_len},
    )


def prove_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0010"], detail={"result_none": True})
        return

    ratio = float(result.get("ratio", 0.0))
    turn = float(result.get("turn_deg", 0.0))
    area_k = float(result.get("area_k", 0.0))
    is_loop = bool(result.get("is_loop"))
    position = result.get("site_position")
    confidence = result.get("confidence")
    margin = result.get("margin")

    bad_threshold = False
    if is_loop:
        if ratio < 2.99 or turn < 179.0 or area_k < 0.049:
            bad_threshold = True
    else:
        if ratio > 3.05 and turn > 185.0 and area_k > 0.055:
            bad_threshold = True

    bad_position = position not in {"inside", "outside_convex", "outside_concave"}
    bad_confidence = (
        confidence not in {"low", "medium", "high"}
        or not isinstance(margin, dict)
        or not {"ratio", "turn", "area"}.issubset(set(margin))
    )
    emit(
        "WATER.LOOP",
        req=["REQ-0010"],
        detail={
            "bad_loop_threshold": bool(bad_threshold),
            "bad_loop_position": bool(bad_position),
            "bad_loop_confidence": bool(bad_confidence),
        },
    )


def prove_confluences(args, result):
    if not isinstance(result, dict):
        emit("WATER.CONFLUENCES", req=["REQ-0011"], detail={})
        return

    radius = float(args.get("radius_m", 8000.0))
    max_per_line = int(args.get("max_per_line", 5))

    bad_sort = bad_cap = bad_bounds = bad_kind = False
    allowed = {"culvert_outfall", "canal_junction", "confluence"}
    for items in result.values():
        if len(items) > max_per_line:
            bad_cap = True
        dists = [float(item.get("dist_m")) for item in items]
        # список обязан идти по возрастанию расстояния: следующий не меньше предыдущего
        if any(b < a - 1e-9 for a, b in zip(dists, dists[1:])):
            bad_sort = True
        for item in items:
            dist = float(item.get("dist_m"))
            if dist < 0.0 or dist > radius + 0.2:
                bad_bounds = True
            if item.get("kind") not in allowed:
                bad_kind = True

    emit(
        "WATER.CONFLUENCES",
        req=["REQ-0011"],
        detail={
            "bad_confluence_sort": bool(bad_sort),
            "bad_confluence_cap": bool(bad_cap),
            "bad_confluence_bounds": bool(bad_bounds),
            "bad_confluence_kind": bool(bad_kind),
        },
    )


def prove_links(args, result):
    if not isinstance(result, dict):
        emit("WATER.LINKS", req=["REQ-0012"], detail={})
        return
    radius = float(args.get("radius_m", 8000.0))
    bad = False
    for items in result.values():
        for item in items:
            if (
                item.get("kind") != "enters_waterbody"
                or item.get("water") in (None, "")
                or float(item.get("dist_m", -1.0)) < 0.0
                or float(item.get("dist_m", 1e18)) > radius + 0.2
            ):
                bad = True
    emit("WATER.LINKS", req=["REQ-0012"], detail={"bad_waterbody_link": bool(bad)})


def prove_merge(args, result):
    lines = result or []
    uids = [getattr(line, "uid", None) for line in lines]
    bad_uid = len(uids) != len(set(uids))
    bad_hidden = False
    bad_kind = False
    allowed = {"river", "stream", "canal", "lake", "sea", "dock"}
    for line in lines:
        share = getattr(line, "hidden_share", None)
        if share is not None and not (0.0 <= float(share) <= 1.0):
            bad_hidden = True
        if getattr(line, "kind", None) not in allowed:
            bad_kind = True
    emit(
        "WATER.MERGE",
        req=["REQ-0013"],
        detail={
            "bad_merge_uid": bool(bad_uid),
            "bad_merge_hidden_share": bool(bad_hidden),
            "bad_merge_kind": bool(bad_kind),
        },
    )


def prove_measure_water(args, result):
    metrics = result or []
    bad_duplicate = False
    bad_cap = False
    bad_measure_confluence_duplicate = False
    try:
        from geosite import hydronym

        seen = set()
        for metric in metrics:
            name = getattr(metric, "name", None)
            geom = getattr(metric, "geom", "line")
            if name:
                key = (hydronym.normalize_name(name), geom)
                if key in seen:
                    bad_duplicate = True
                seen.add(key)
            confluences = getattr(metric, "confluences", []) or []
            links = getattr(metric, "waterbody_links", []) or []
            if len(confluences) > 4 or len(links) > 4:
                bad_cap = True
            # Итоговые слияния уже прошли _dedupe_confluences; здесь и проверяем их
            # на близкие дубли одной пары.
            for i in range(len(confluences)):
                for j in range(i + 1, len(confluences)):
                    a, b = confluences[i], confluences[j]
                    if (
                        a.get("with") == b.get("with")
                        and abs(float(a.get("dist_m", 0.0)) - float(b.get("dist_m", 0.0))) <= 50.0
                    ):
                        bad_measure_confluence_duplicate = True
    except Exception:
        pass
    emit(
        "WATER.MEASURE_WATER",
        req=["REQ-0011", "REQ-0014"],
        detail={
            "bad_measure_duplicate": bool(bad_duplicate),
            "bad_measure_cap": bool(bad_cap),
            "bad_measure_confluence_duplicate": bool(bad_measure_confluence_duplicate),
        },
    )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:find_waterbody_links": prove_links,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_water": prove_measure_water,
}
