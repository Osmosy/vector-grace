from __future__ import annotations

import math

import numpy as np
from probe import emit


def _req(value):
    return [value] if isinstance(value, str) else list(value)


def _crs_str(crs):
    if isinstance(crs, (int, np.integer)):
        return f"EPSG:{int(crs)}"
    text = str(crs)
    if text.upper().startswith("EPSG:"):
        return text
    return f"EPSG:{text}"


def _coords_rel(coords, site_xy, crs):
    from pyproj import Transformer

    arr = np.asarray(coords, dtype=float)
    tr = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    xs, ys = tr.transform(arr[:, 0].tolist(), arr[:, 1].tolist())
    return np.column_stack([np.asarray(xs, dtype=float) - float(site_xy[0]),
                            np.asarray(ys, dtype=float) - float(site_xy[1])])


def _shoelace(points):
    pts = np.asarray(points, dtype=float)
    if len(pts) > 1 and np.allclose(pts[0], pts[-1]):
        pts = pts[:-1]
    if len(pts) < 3:
        return 0.0
    x = pts[:, 0]
    y = pts[:, 1]
    return float(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2.0)


def _point_in_poly(x, y, points):
    poly = np.asarray(points, dtype=float)
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return bool(inside)


def _exact_coverage(pts, radius):
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 2:
        return 0.0
    r2 = float(radius) * float(radius)
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 0.0:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - r2
        disc = bb * bb - 4.0 * aa * cc
        seg_len = math.sqrt(aa)
        if disc < 0.0:
            if cc <= 0.0:
                total += seg_len
            continue
        root = math.sqrt(max(0.0, disc))
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        lo = max(0.0, min(t1, t2))
        hi = min(1.0, max(t1, t2))
        if hi > lo:
            total += (hi - lo) * seg_len
    return float(total)


def _circle_crossings(pts, radius):
    pts = np.asarray(pts, dtype=float)
    out = []
    r2 = float(radius) * float(radius)
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 0.0:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - r2
        disc = bb * bb - 4.0 * aa * cc
        if disc < 0.0:
            continue
        root = math.sqrt(max(0.0, disc))
        roots = [(-bb - root) / (2.0 * aa), (-bb + root) / (2.0 * aa)]
        for t in roots:
            if -1e-9 <= t <= 1.0 + 1e-9:
                point = a + d * min(1.0, max(0.0, t))
                if not out or float(np.hypot(*(point - out[-1]))) > 1e-6:
                    out.append(point)
    return out


def _expected_los(grid, start, end):
    dx = float(end[0] - start[0])
    dy = float(end[1] - start[1])
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = grid.point_value(float(start[0]), float(start[1]))
    z1 = grid.point_value(float(end[0]), float(end[1]))
    if math.isnan(z0) or math.isnan(z1):
        return None
    h0, h1 = float(z0) + 2.0, float(z1) + 0.5
    n = max(2, int(length / 50.0))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(float(start[0]) + dx * t, float(start[1]) + dy * t)
        if math.isnan(z):
            continue
        if z > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def prove_loop_confidence(args, result):
    try:
        ratio = float(args["ratio"])
        turn = float(args["turn_deg"])
        area = float(args["area_k"])
        margins = {
            "ratio": ratio / 3.0 - 1.0,
            "turn": turn / 180.0 - 1.0,
            "area": area / 0.05 - 1.0,
        }
        worst = min(margins.values())
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        got_margins, got_conf = result
        margins_ok = True
        for key in ("ratio", "turn", "area"):
            if abs(float(got_margins.get(key, 1e9)) - margins[key]) > 0.0015:
                margins_ok = False
        ok = bool(margins_ok and got_conf == expected)
        emit("WATER.LOOP_CONF", req=_req("REQ-0001"), detail={
            "expected": expected,
            "actual": str(got_conf),
            "margins_ok": bool(margins_ok),
            "ok": ok,
        })
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        pts = np.asarray(args.get("pts"), dtype=float)
        if pts.ndim != 2 or len(pts) < 2:
            return
        case = None
        if len(pts) == 60 and abs(float(pts[0, 0]) - 500.0) < 1e-3 and abs(float(pts[0, 1])) < 1e-3:
            case = "full"
        elif len(pts) == 30 and abs(float(pts[0, 0]) - 500.0) < 1e-3 and abs(float(pts[0, 1])) < 1e-3:
            case = "half"
        if case is None:
            return
        if result is None:
            emit("WATER.LOOP", req=_req("REQ-0002"), detail={
                "case": case,
                "is_loop": False,
                "conditions_ok": False,
                "ratio_bend": False,
            })
            return
        is_loop = bool(result.get("is_loop"))
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        conditions_ok = (not is_loop) or (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
        emit("WATER.LOOP", req=_req("REQ-0002"), detail={
            "case": case,
            "is_loop": is_loop,
            "ratio": ratio,
            "turn_deg": turn,
            "area_k": area_k,
            "conditions_ok": bool(conditions_ok),
            "ratio_bend": bool(ratio >= 1.5),
        })
    except Exception:
        return


def prove_site_position(args, result):
    try:
        ring = np.asarray(args.get("ring"), dtype=float)
        mid = np.asarray(args.get("mid"), dtype=float)
        far = np.asarray(args.get("far"), dtype=float)
        if _point_in_poly(0.0, 0.0, ring):
            expected = "inside"
        else:
            bulge = far - mid
            expected = "outside_convex" if float(np.dot(-mid, bulge)) > 0.0 else "outside_concave"
        actual = str(result)
        emit("WATER.SITE_POSITION", req=_req("REQ-0003"), detail={
            "expected": expected,
            "actual": actual,
            "ok": bool(expected == actual),
        })
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        grid = args.get("grid")
        case = getattr(grid, "probe_mouth", None)
        if case is None or not isinstance(result, dict):
            return
        exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
        flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        max_steps = int(args.get("max_steps", 60))
        step_m = float(args.get("step_m", 50.0))

        flow_dir = exit_pt - flow_pt
        norm = float(np.hypot(*flow_dir))
        if norm < 1e-9:
            return
        flow_dir = flow_dir / norm
        perp = np.array([-flow_dir[1], flow_dir[0]])
        exit_abs = site_xy + exit_pt
        z0 = float(grid.point_value(float(exit_abs[0]), float(exit_abs[1])))

        halfs, tops = [], []
        capped = 0
        for sign in (1.0, -1.0):
            half = 0.0
            top = 0.0
            rose = False
            for step_index in range(1, max_steps + 1):
                d = step_index * step_m
                z = float(grid.point_value(
                    float(exit_abs[0] + perp[0] * sign * d),
                    float(exit_abs[1] + perp[1] * sign * d),
                ))
                if math.isnan(z):
                    break
                top = max(top, z - z0)
                half = d
                if z - z0 > 20.0:
                    rose = True
                    for k2 in range(step_index + 1, max_steps + 1):
                        d2 = k2 * step_m
                        z2 = float(grid.point_value(
                            float(exit_abs[0] + perp[0] * sign * d2),
                            float(exit_abs[1] + perp[1] * sign * d2),
                        ))
                        if not math.isnan(z2):
                            top = max(top, z2 - z0)
                    break
            if not rose:
                capped += 1
            halfs.append(half)
            tops.append(top)

        width = halfs[0] + halfs[1]
        expected_reason = "flat_valley" if capped >= 2 else None
        expected_enclosure = None
        expected_closure = None
        if expected_reason is None:
            half_width = width / 2.0
            if half_width <= 1.0:
                expected_enclosure = 99.0
                expected_closure = 1.0
            else:
                expected_enclosure = ((tops[0] + tops[1]) / 2.0) / half_width
                expected_closure = round(expected_enclosure / (1.0 + expected_enclosure), 3)
        expected_conf = (
            "low" if (capped > 0 or (expected_enclosure is not None and expected_enclosure < 0.05))
            else ("high" if (expected_enclosure or 0.0) >= 0.2 else "medium")
        )

        got_width = float(result.get("width_m", -1.0))
        got_capped = int(result.get("capped_sides", -1))
        got_closure = result.get("closure_index")
        got_reason = result.get("closure_reason")
        got_conf = result.get("closure_confidence")

        width_ok = abs(got_width - width) <= 0.2
        capped_ok = got_capped == capped
        if case == "profile":
            hills_ok = (
                result.get("left_hill_m") is not None
                and result.get("right_hill_m") is not None
                and abs(float(result.get("left_hill_m")) - round(tops[0], 1)) <= 0.2
                and abs(float(result.get("right_hill_m")) - round(tops[1], 1)) <= 0.2
            )
        else:
            hills_ok = True
        if expected_closure is None:
            closure_ok = got_closure is None
        else:
            closure_ok = got_closure is not None and abs(float(got_closure) - expected_closure) <= 0.0015
        reason_ok = got_reason == expected_reason
        confidence_ok = got_conf == expected_conf

        emit("WATER.MOUTH", req=_req(["REQ-0004", "REQ-0005"]), detail={
            "case": case,
            "width_ok": bool(width_ok),
            "hills_ok": bool(hills_ok),
            "capped_ok": bool(capped_ok),
            "closure_ok": bool(closure_ok),
            "reason_ok": bool(reason_ok),
            "confidence_ok": bool(confidence_ok),
            "capped_sides": got_capped,
            "closure_null": bool(got_closure is None),
            "reason": None if got_reason is None else str(got_reason),
            "confidence": None if got_conf is None else str(got_conf),
            "width_capped": bool(result.get("width_capped")),
        })
    except Exception:
        return


def prove_measure_feature(args, result):
    try:
        if result is None:
            return
        feature = args.get("feature")
        tags = getattr(feature, "tags", None) or {}
        probe = tags.get("probe")
        if probe is None:
            return
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        crs = args.get("crs")

        if probe == "hidden":
            share = getattr(feature, "hidden_share", None)
            if share is None:
                return
            share = float(share)
            expected_kind = "culvert" if share >= 0.8 else str(feature.kind)
            expected_visible = bool(share < 0.8)
            actual_kind = str(getattr(result, "kind", ""))
            actual_visible = bool(getattr(result, "visible", False))
            case = "hidden" if share >= 0.8 else "surface"
            ok = actual_kind == expected_kind and actual_visible is expected_visible
            emit("WATER.HIDDEN", req=_req("REQ-0006"), detail={
                "case": case,
                "share": share,
                "expected_kind": expected_kind,
                "actual_kind": actual_kind,
                "expected_visible": expected_visible,
                "actual_visible": actual_visible,
                "ok": bool(ok),
            })
            return

        if probe in ("area", "area_hole"):
            pts = _coords_rel(feature.coords, site_xy, crs)
            expected_area = _shoelace(pts)
            holes = []
            for hole in (getattr(feature, "holes", None) or []):
                hole_pts = _coords_rel(hole, site_xy, crs)
                holes.append(hole_pts)
                expected_area -= _shoelace(hole_pts)
            actual_area = getattr(result, "area_m2", None)
            area_ok = actual_area is not None and abs(float(actual_area) - expected_area) <= 0.6
            outer_inside = _point_in_poly(0.0, 0.0, pts)
            in_hole = any(_point_in_poly(0.0, 0.0, hole_pts) for hole_pts in holes)
            expected_site_inside = bool(outer_inside and not in_hole)
            actual_site_inside = bool(getattr(result, "site_inside", False))
            river_fields = (
                "in_mountain", "out_mountain", "bend", "bend_kind", "curvature_radius_m",
                "straight_at_site", "water_mouth", "outflow_visible", "flow_dem_dir",
                "flow_osm_dir", "flow_agree", "flow_chosen", "flow_rule", "flow_confidence",
                "dem_slope_m_per_km", "dem_slope_snr", "dem_reason", "tidal", "tidal_source",
                "loop", "site_position",
            )
            river_fields_absent = all(getattr(result, key, None) is None for key in river_fields)
            emit("WATER.AREA", req=_req(["REQ-0007", "REQ-0008"]), detail={
                "probe": probe,
                "expected_area_m2": expected_area,
                "actual_area_m2": None if actual_area is None else float(actual_area),
                "area_ok": bool(area_ok),
                "expected_site_inside": expected_site_inside,
                "actual_site_inside": actual_site_inside,
                "site_inside_ok": bool(expected_site_inside == actual_site_inside),
                "river_fields_absent": bool(river_fields_absent),
            })
            return

        if probe == "coverage":
            pts = _coords_rel(feature.coords, site_xy, crs)
            radius = float(args.get("in_radius_m", 2000.0))
            expected = _exact_coverage(pts, radius)
            actual = getattr(result, "length_2km_m", None)
            seg_lengths = [float(np.hypot(*(b - a))) for a, b in zip(pts[:-1], pts[1:])]
            max_seg = max(seg_lengths) if seg_lengths else 0.0
            error = None if actual is None else abs(float(actual) - expected)
            emit("WATER.COVERAGE", req=_req("REQ-0011"), detail={
                "probe": "coverage",
                "expected_m": expected,
                "actual_m": None if actual is None else float(actual),
                "abs_error_m": error,
                "long_segment": bool(max_seg > 4.0 * radius),
                "max_segment_m": max_seg,
            })
            return

        if probe == "far_zero":
            pts = _coords_rel(feature.coords, site_xy, crs)
            radius = float(args.get("in_radius_m", 2000.0))
            expected_cov = _exact_coverage(pts, radius)
            in_out_absent = (
                getattr(result, "in_mountain", None) is None
                and getattr(result, "out_mountain", None) is None
            )
            emit("WATER.FARZERO", req=_req("REQ-0012"), detail={
                "probe": "far_zero",
                "expected_zero": bool(expected_cov < 1e-6),
                "expected_coverage_m": expected_cov,
                "reported_length_m": getattr(result, "length_2km_m", None),
                "in_mountain_present": getattr(result, "in_mountain", None) is not None,
                "out_mountain_present": getattr(result, "out_mountain", None) is not None,
                "in_out_absent": bool(in_out_absent),
            })
            return

        if probe == "visibility":
            if getattr(result, "water_mouth", None) is None:
                emit("WATER.VISIBILITY", req=_req("REQ-0010"), detail={
                    "probe": "visibility",
                    "mouth_present": False,
                    "agree": False,
                })
                return
            grid = args.get("grid")
            if grid is None or not hasattr(grid, "point_value"):
                return
            pts = _coords_rel(feature.coords, site_xy, crs)
            meso = float(args.get("meso_radius_m", 8000.0))
            outer = _circle_crossings(pts, meso)
            if not outer:
                emit("WATER.VISIBILITY", req=_req("REQ-0010"), detail={
                    "probe": "visibility",
                    "mouth_present": False,
                    "agree": False,
                })
                return
            if len(outer) == 1:
                exit_rel = outer[0]
            elif str(getattr(result, "flow_chosen", "")) == "downstream_toward_start":
                exit_rel = outer[0]
            else:
                exit_rel = outer[-1]
            exit_abs = site_xy + exit_rel
            expected = _expected_los(grid, site_xy, exit_abs)
            reported = getattr(result, "outflow_visible", None)
            agree = (expected is reported)
            emit("WATER.VISIBILITY", req=_req("REQ-0010"), detail={
                "probe": "visibility",
                "mouth_present": True,
                "expected_visible": expected,
                "reported_visible": reported,
                "agree": bool(agree),
            })
            return
    except Exception:
        return


def prove_find_confluences(args, result):
    try:
        features = list(args.get("features") or [])
        if len(features) != 3:
            return
        if not all((getattr(f, "tags", None) or {}).get("probe") == "confluence" for f in features):
            return
        if not isinstance(result, dict):
            return
        line_features = [
            f for f in features
            if getattr(f, "geom", "line") == "line"
            and getattr(f, "kind", None) in {"river", "stream", "canal"}
        ]
        entries = [entry for values in result.values() for entry in values]
        only_lines = len(result) == len(line_features)
        pair_found = len(line_features) >= 2 and len(result) >= 2 and all(len(v) > 0 for v in result.values())
        all_kind = bool(entries) and all(entry.get("kind") == "confluence" for entry in entries)
        distances_ok = bool(entries) and all(450.0 <= float(entry.get("dist_m", -1.0)) <= 550.0 for entry in entries)
        emit("WATER.CONFLUENCE", req=_req("REQ-0009"), detail={
            "probe": "confluence",
            "only_lines": bool(only_lines),
            "pair_found": bool(pair_found),
            "all_kind_confluence": bool(all_kind),
            "distances_ok": bool(distances_ok),
            "entries": len(entries),
            "keys": len(result),
        })
    except Exception:
        return


PROVE = {
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_site_position": prove_site_position,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
}
