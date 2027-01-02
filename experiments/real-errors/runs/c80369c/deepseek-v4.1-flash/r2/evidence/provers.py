from __future__ import annotations

import math

import numpy as np

from probe import emit


R_EARTH = 6371008.8
MERGEABLE = {"river", "stream", "canal", "lake", "sea", "dock"}


def _lower(value) -> str:
    return str(value or "").lower()


def _is_hidden_tags(tags) -> bool:
    tags = tags or {}
    if _lower(tags.get("tunnel")) == "culvert":
        return True
    if _lower(tags.get("covered")) in {"yes", "culvert"}:
        return True
    return _lower(tags.get("location")) == "underground"


def _haversine_m(a, b) -> float:
    lon1, lat1 = math.radians(float(a[0])), math.radians(float(a[1]))
    lon2, lat2 = math.radians(float(b[0])), math.radians(float(b[1]))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2.0) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2.0) ** 2
    return 2.0 * R_EARTH * math.asin(min(1.0, math.sqrt(h)))


def _to_utm(coords, epsg: int) -> np.ndarray:
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([float(c[0]) for c in coords], [float(c[1]) for c in coords])
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _nearest_to_polyline_m(coords, epsg: int, site_xy: np.ndarray) -> float | None:
    if not coords:
        return None
    pts = _to_utm(coords, epsg) - np.asarray(site_xy, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(pts[0, 0], pts[0, 1]))
    best = float("inf")
    p = np.zeros(2, dtype=float)
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        denom = float(np.dot(ab, ab))
        if denom <= 1e-12:
            d = float(np.hypot(a[0], a[1]))
        else:
            t = float(np.dot(p - a, ab) / denom)
            t = min(1.0, max(0.0, t))
            q = a + ab * t
            d = float(np.hypot(q[0], q[1]))
        if d < best:
            best = d
    return best if math.isfinite(best) else None


def _circle_crossings_with_tangent(pts: np.ndarray, radius: float):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        da = float(np.hypot(a[0], a[1]))
        db = float(np.hypot(b[0], b[1]))
        if (da - radius) * (db - radius) > 0:
            continue
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2.0
            m = a + (b - a) * mid
            dm = float(np.hypot(m[0], m[1]))
            if (dm - radius) * (da - radius) > 0:
                lo = mid
            else:
                hi = mid
        t = (lo + hi) / 2.0
        point = a + (b - a) * t
        tangent = b - a
        norm = float(np.hypot(tangent[0], tangent[1]))
        if norm > 1e-12:
            tangent = tangent / norm
            out.append((point, tangent))
    return out


def _expected_local_width(grid, coords, epsg, site_xy, flow_chosen, radius: float):
    try:
        pts = _to_utm(coords, epsg) - np.asarray(site_xy, dtype=float)
        crossings = _circle_crossings_with_tangent(pts, float(radius))
        if not crossings:
            return None
        if flow_chosen == "downstream_toward_start":
            exit_pt, tangent = crossings[0]
        else:
            exit_pt, tangent = crossings[-1]
        norm = float(np.hypot(tangent[0], tangent[1]))
        if norm < 1e-12:
            return None
        flow_dir = tangent / norm
        perp = np.array([-flow_dir[1], flow_dir[0]], dtype=float)
        sx, sy = float(site_xy[0]), float(site_xy[1])
        z0 = grid.point_value(sx + float(exit_pt[0]), sy + float(exit_pt[1]))
        if z0 is None or math.isnan(float(z0)):
            return None
        z0 = float(z0)
        half_widths = []
        for sign in (1.0, -1.0):
            half = 0.0
            for step in range(1, 61):
                d = step * 50.0
                q = exit_pt + perp * sign * d
                z = grid.point_value(sx + float(q[0]), sy + float(q[1]))
                if z is None or math.isnan(float(z)):
                    break
                z = float(z)
                half = d
                if z - z0 > 20.0:
                    break
            half_widths.append(half)
        return float(sum(half_widths))
    except Exception:
        return None


def _seg_intersect_xy(p, q, r, s):
    rx, ry = q[0] - p[0], q[1] - p[1]
    sx, sy = s[0] - r[0], s[1] - r[1]
    denom = rx * sy - ry * sx
    if abs(denom) < 1e-12:
        return None
    qpx, qpy = r[0] - p[0], r[1] - p[1]
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * ry - qpy * rx) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return np.array([p[0] + rx * t, p[1] + ry * t], dtype=float)
    return None


def _expected_confluence_entries(payload, site_xy, epsg, radius):
    try:
        ways = []
        for el in payload.get("elements", []):
            if el.get("type") != "way" or not el.get("geometry"):
                continue
            tags = el.get("tags", {}) or {}
            if tags.get("waterway") not in {"river", "stream", "canal"}:
                continue
            geom = el["geometry"]
            coords = [(g["lon"], g["lat"]) for g in geom if g]
            if len(coords) < 2:
                continue
            pts = _to_utm(coords, epsg) - np.asarray(site_xy, dtype=float)
            ways.append({
                "id": el.get("id"),
                "name": tags.get("name"),
                "pts": pts,
            })
        hits = 0
        for i in range(len(ways)):
            for j in range(i + 1, len(ways)):
                a, b = ways[i], ways[j]
                if a["name"] is not None and a["name"] == b["name"]:
                    continue
                for p, q in zip(a["pts"][:-1], a["pts"][1:]):
                    for r, s in zip(b["pts"][:-1], b["pts"][1:]):
                        hit = _seg_intersect_xy(p, q, r, s)
                        if hit is None:
                            continue
                        if float(np.hypot(hit[0], hit[1])) <= float(radius):
                            hits += 1
        return 2 * hits
    except Exception:
        return None


def prove_is_hidden(args, result):
    tags = args.get("tags", {}) or {}
    expected = _is_hidden_tags(tags)
    actual = bool(result)
    emit(
        "HIDDEN.CLASSIFIED",
        req=["REQ-0001"],
        detail={
            "tunnel": _lower(tags.get("tunnel")),
            "covered": _lower(tags.get("covered")),
            "location": _lower(tags.get("location")),
            "actual": actual,
            "expected": expected,
            "consistent": actual == expected,
        },
    )


def prove_merge_by_name(args, result):
    features = list(args.get("features") or [])
    max_gap = float(args.get("max_gap_m", 150.0) or 150.0)
    groups = {}
    eligible_count = 0
    for f in features:
        kind = getattr(f, "kind", None)
        if kind not in MERGEABLE:
            continue
        eligible_count += 1
        name = getattr(f, "name", None)
        osm_id = getattr(f, "osm_id", 0)
        key = (name or f"#{osm_id}", kind)
        groups.setdefault(key, []).append(f)

    expected_components = 0
    expected_hidden_components = 0
    homogeneous = True

    for key, items in groups.items():
        n = len(items)
        adj = [set() for _ in range(n)]
        for i in range(n):
            ci = getattr(items[i], "coords", []) or []
            if not ci:
                continue
            ei = (ci[0], ci[-1])
            for j in range(i + 1, n):
                cj = getattr(items[j], "coords", []) or []
                if not cj:
                    continue
                ej = (cj[0], cj[-1])
                close = False
                for a in ei:
                    for b in ej:
                        if _haversine_m(a, b) <= max_gap:
                            close = True
                            break
                    if close:
                        break
                if close:
                    adj[i].add(j)
                    adj[j].add(i)

        seen = [False] * n
        for start in range(n):
            if seen[start]:
                continue
            stack = [start]
            seen[start] = True
            comp = []
            while stack:
                v = stack.pop()
                comp.append(v)
                for w in adj[v]:
                    if not seen[w]:
                        seen[w] = True
                        stack.append(w)
            expected_components += 1
            hidden_flags = [_is_hidden_tags(getattr(items[v], "tags", {}) or {}) for v in comp]
            hidden_count = sum(1 for x in hidden_flags if x)
            if hidden_count not in (0, len(comp)):
                homogeneous = False
            if hidden_count == len(comp):
                expected_hidden_components += 1

    merged = list(result or [])
    actual_components = len(merged)
    ways_sum = sum(int(getattr(m, "ways", 0) or 0) for m in merged)
    actual_hidden = sum(1 for m in merged if bool(getattr(m, "hidden", False)))

    ways_sum_ok = ways_sum == eligible_count
    component_count_ok = actual_components == expected_components
    hidden_components_ok = (not homogeneous) or (actual_hidden == expected_hidden_components)

    emit(
        "MERGE.RESULT",
        req=["REQ-0001", "REQ-0002"],
        detail={
            "input_count": len(features),
            "eligible_count": eligible_count,
            "expected_component_count": expected_components,
            "actual_component_count": actual_components,
            "component_count_ok": component_count_ok,
            "expected_ways_sum": eligible_count,
            "ways_sum": ways_sum,
            "ways_sum_ok": ways_sum_ok,
            "hidden_expected": expected_hidden_components,
            "hidden_actual": actual_hidden,
            "hidden_components_ok": hidden_components_ok,
        },
    )


def prove_measure_feature(args, result):
    feature = args.get("feature")
    grid = args.get("grid")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if result is None:
        emit("FEATURE.RESULT", req=["REQ-0003", "REQ-0006", "REQ-0007"], detail={"result_present": False})
        return

    coords = list(getattr(feature, "coords", []) or [])
    feature_name = getattr(feature, "name", None)

    nearest_expected = None
    nearest_ok = True
    if coords and site_xy is not None and epsg is not None:
        nearest_expected = _nearest_to_polyline_m(coords, int(epsg), np.asarray(site_xy, dtype=float))
        if nearest_expected is not None:
            nearest_ok = abs(float(result.nearest_m) - nearest_expected) <= 0.3

    has_grid = grid is not None
    mouth = getattr(result, "water_mouth", None)
    has_mouth = mouth is not None
    visible = getattr(result, "outflow_visible", None)
    visible_is_bool = isinstance(visible, (bool, np.bool_))
    visibility_missing = bool(has_grid and has_mouth and not visible_is_bool)

    mouth_width_actual = None
    mouth_width_expected = None
    mouth_local_width_ok = True
    if has_grid and has_mouth:
        mouth_width_actual = mouth.get("width_m") if isinstance(mouth, dict) else None
        meso = float(args.get("meso_radius_m", 8000.0) or 8000.0)
        mouth_width_expected = _expected_local_width(
            grid,
            coords,
            int(epsg),
            np.asarray(site_xy, dtype=float),
            getattr(result, "flow_chosen", None),
            meso,
        )
        if mouth_width_expected is not None and mouth_width_actual is not None:
            mouth_local_width_ok = abs(float(mouth_width_actual) - float(mouth_width_expected)) <= 25.0

    emit(
        "FEATURE.RESULT",
        req=["REQ-0003", "REQ-0004", "REQ-0006", "REQ-0007"],
        detail={
            "feature_name": feature_name or "",
            "nearest_m": float(result.nearest_m),
            "nearest_expected": None if nearest_expected is None else float(nearest_expected),
            "nearest_ok": bool(nearest_ok),
            "in_mountain": getattr(result, "in_mountain", None),
            "out_mountain": getattr(result, "out_mountain", None),
            "mountains_present": bool(getattr(result, "in_mountain", None) and getattr(result, "out_mountain", None)),
            "bend": getattr(result, "bend", None),
            "curvature_radius_m": getattr(result, "curvature_radius_m", None),
            "straight_at_site": bool(getattr(result, "straight_at_site", False)),
            "has_grid": bool(has_grid),
            "has_mouth": bool(has_mouth),
            "outflow_visible": None if visible is None else bool(visible) if visible_is_bool else str(visible),
            "visibility_missing": visibility_missing,
            "mouth_width_actual": None if mouth_width_actual is None else float(mouth_width_actual),
            "mouth_width_expected_local": None if mouth_width_expected is None else float(mouth_width_expected),
            "mouth_local_width_ok": bool(mouth_local_width_ok),
        },
    )


def prove_find_confluences(args, result):
    data = result or {}
    entry_count = 0
    entries_valid = True
    for entries in data.values():
        for entry in entries or []:
            entry_count += 1
            if not isinstance(entry, dict):
                entries_valid = False
                continue
            if "dist_m" not in entry or "mountain" not in entry:
                entries_valid = False
                continue
            try:
                if float(entry["dist_m"]) < 0:
                    entries_valid = False
            except Exception:
                entries_valid = False
            if not entry.get("mountain"):
                entries_valid = False
    emit(
        "CONFLUENCE.RESULT",
        req=["REQ-0005"],
        detail={
            "line_count": len(data),
            "entry_count": entry_count,
            "entries_valid": bool(entries_valid),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit("MOUTH.RESULT", req=["REQ-0006"], detail={"result_present": False, "invariants_ok": True})
        return

    width = float(result.get("width_m", 0.0) or 0.0)
    capped = int(result.get("capped_sides", 0) or 0)
    width_capped = bool(result.get("width_capped", False))
    closure = result.get("closure_index")
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")

    ok = True
    if not (0.0 <= width <= 6000.0 + 1e-6):
        ok = False
    if width_capped != (capped > 0):
        ok = False
    if capped >= 2:
        if closure is not None or reason != "flat_valley":
            ok = False
    if closure is not None:
        try:
            c = float(closure)
            if not (-1e-9 <= c <= 1.0 + 1e-9):
                ok = False
        except Exception:
            ok = False
    if capped > 0 and confidence != "low":
        ok = False
    if capped == 0 and closure is not None and confidence not in {"high", "medium"}:
        ok = False

    emit(
        "MOUTH.RESULT",
        req=["REQ-0006"],
        detail={
            "result_present": True,
            "width_m": width,
            "capped_sides": capped,
            "width_capped": width_capped,
            "closure_index": None if closure is None else float(closure),
            "closure_reason": reason,
            "closure_confidence": confidence,
            "invariants_ok": bool(ok),
        },
    )


def prove_detect_loop(args, result):
    if result is None:
        emit(
            "LOOP.RESULT",
            req=["REQ-0008"],
            detail={"detected": False, "loop_invariants_ok": True, "site_inside": None},
        )
        return

    along = float(result.get("along_m", 0.0) or 0.0)
    gap = float(result.get("gap_m", 0.0) or 0.0)
    ratio = float(result.get("ratio", 0.0) or 0.0)
    site_inside = result.get("site_inside")

    expected_ratio = along / max(gap, 1.0)
    ok = True
    if along < 1499.9:
        ok = False
    if gap < 0.0:
        ok = False
    if abs(ratio - expected_ratio) > 0.2:
        ok = False
    if not isinstance(site_inside, bool):
        ok = False

    emit(
        "LOOP.RESULT",
        req=["REQ-0008"],
        detail={
            "detected": True,
            "gap_m": gap,
            "along_m": along,
            "ratio": ratio,
            "expected_ratio": expected_ratio,
            "site_inside": site_inside,
            "loop_invariants_ok": bool(ok),
        },
    )


def prove_site_between(args, result):
    result = result or {}
    emit(
        "BETWEEN.RESULT",
        req=["REQ-0009"],
        detail={
            "between_branches": bool(result.get("between_branches", False)),
            "pair_deg": result.get("pair_deg"),
        },
    )


def prove_flow_convention_share(args, result):
    features = list(args.get("features") or [])
    grid = args.get("grid")
    epsg = args.get("epsg")
    min_drop = float(args.get("min_drop_m", 1.0) or 1.0)

    expected = None
    if grid is not None and epsg is not None:
        agree = 0
        total = 0
        for f in features:
            if getattr(f, "kind", None) not in {"river", "stream"}:
                continue
            coords = list(getattr(f, "coords", []) or [])
            if len(coords) < 2:
                continue
            try:
                pts = _to_utm([coords[0], coords[-1]], int(epsg))
                z0 = float(grid.point_value(float(pts[0, 0]), float(pts[0, 1])))
                z1 = float(grid.point_value(float(pts[1, 0]), float(pts[1, 1])))
            except Exception:
                continue
            if math.isnan(z0) or math.isnan(z1):
                continue
            total += 1
            if z1 < z0 - min_drop:
                agree += 1
        if total > 0:
            expected = round(agree / total, 2)

    actual = None if result is None else float(result)
    share_ok = actual == expected
    emit(
        "FLOW.SHARE",
        req=["REQ-0010"],
        detail={
            "share": actual,
            "expected_share": expected,
            "share_ok": bool(share_ok),
        },
    )


def prove_measure_water(args, result):
    metrics = list(result or [])
    nearest = [float(getattr(m, "nearest_m", 0.0)) for m in metrics]
    sorted_ok = all(nearest[i] <= nearest[i + 1] + 1e-6 for i in range(len(nearest) - 1))

    actual_confluences = sum(len(getattr(m, "confluences", []) or []) for m in metrics)
    payload = args.get("payload")
    expected_confluences = None
    if payload is not None and args.get("site_xy") is not None and args.get("epsg") is not None:
        expected_confluences = _expected_confluence_entries(
            payload,
            np.asarray(args.get("site_xy"), dtype=float),
            int(args.get("epsg")),
            float(args.get("radius_m", 8000.0) or 8000.0),
        )

    confluence_ok = True
    if expected_confluences is not None:
        confluence_ok = actual_confluences == expected_confluences

    mismatches = 0
    checked = 0
    for m in metrics:
        dem_dir = getattr(m, "flow_dem_dir", None)
        osm_dir = getattr(m, "flow_osm_dir", None)
        if dem_dir and osm_dir:
            checked += 1
            expected_agree = (dem_dir == osm_dir)
            if getattr(m, "flow_agree", None) != expected_agree:
                mismatches += 1

    emit(
        "WATER.MEASURED",
        req=["REQ-0005", "REQ-0011"],
        detail={
            "count": len(metrics),
            "sorted_ok": bool(sorted_ok),
            "actual_confluence_entries": int(actual_confluences),
            "expected_confluence_entries": None if expected_confluences is None else int(expected_confluences),
            "confluence_ok": bool(confluence_ok),
            "flow_agreement_checked": checked,
            "flow_agree_mismatches": mismatches,
            "flow_agree_ok": mismatches == 0,
        },
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:measure_water": prove_measure_water,
}
