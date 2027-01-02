import math

import numpy as np
from probe import emit

_MISSING = object()


def _arg(args, name, idx=None, default=_MISSING):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        if idx is not None:
            for k in (idx, str(idx), f"arg{idx}", f"pos{idx}"):
                if k in args:
                    return args[k]
            pos = args.get("args")
            if isinstance(pos, (list, tuple)) and idx < len(pos):
                return pos[idx]
    elif isinstance(args, (list, tuple)) and idx is not None and idx < len(args):
        return args[idx]
    return default


def _attr(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _haversine(a, b):
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371008.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def _transform_coords(coords, epsg):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    return np.column_stack([xs, ys])


def _min_segment_distance(pts, point):
    pts = np.asarray(pts, dtype=float)
    p = np.asarray(point, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(*(pts[0] - p)))
    best = float("inf")
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        denom = float(np.dot(ab, ab))
        if denom <= 1e-18:
            q = a
        else:
            t = float(np.dot(p - a, ab) / denom)
            t = max(0.0, min(1.0, t))
            q = a + ab * t
        best = min(best, float(np.hypot(*(q - p))))
    return best


def _dedupe_points(points, tol=0.05):
    out = []
    for p in points:
        arr = np.asarray(p, dtype=float)
        if not any(float(np.hypot(*(arr - q))) <= tol for q in out):
            out.append(arr)
    return out


def _circle_intersections(pts, radius):
    pts = np.asarray(pts, dtype=float)
    out = []
    r2 = float(radius) ** 2
    if len(pts) < 2:
        return out
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 1e-18:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - r2
        disc = bb * bb - 4.0 * aa * cc
        if disc < -1e-7:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        if root <= 1e-9:
            ts = [-bb / (2.0 * aa)]
        else:
            ts = [(-bb - root) / (2.0 * aa), (-bb + root) / (2.0 * aa)]
        for t in ts:
            if -1e-7 <= t <= 1.0 + 1e-7:
                tc = max(0.0, min(1.0, t))
                out.append(a + d * tc)
    return _dedupe_points(out)


def _polyline_cum(pts):
    diffs = np.diff(pts, axis=0)
    seg = np.hypot(diffs[:, 0], diffs[:, 1])
    return np.concatenate([[0.0], np.cumsum(seg)])


def _expected_los(grid, start, end, eye_m=2.0, step_m=50.0):
    dx = float(end[0] - start[0])
    dy = float(end[1] - start[1])
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = float(grid.point_value(float(start[0]), float(start[1])))
    z1 = float(grid.point_value(float(end[0]), float(end[1])))
    if math.isnan(z0) or math.isnan(z1):
        return None
    h0 = z0 + eye_m
    h1 = z1 + 0.5
    n = max(2, int(length / step_m))
    for k in range(1, n):
        t = k / n
        z = float(grid.point_value(float(start[0] + dx * t), float(start[1] + dy * t)))
        if math.isnan(z):
            continue
        if z > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def _expected_mouth_width(grid, feature, site_xy, epsg, flow_chosen):
    coords = _attr(feature, "coords", None)
    if not coords or len(coords) < 2 or site_xy is None or epsg is None:
        return None
    abs_pts = _transform_coords(coords, epsg)
    rel = abs_pts - np.asarray(site_xy, dtype=float)
    crosses = _circle_intersections(rel, 8000.0)
    if not crosses:
        return None
    if flow_chosen == "downstream_toward_start":
        exit_rel = crosses[0]
    else:
        exit_rel = crosses[-1]

    best_idx = None
    best_dist = float("inf")
    for idx, (a, b) in enumerate(zip(rel[:-1], rel[1:])):
        ab = b - a
        denom = float(np.dot(ab, ab))
        if denom <= 1e-18:
            q = a
        else:
            t = float(np.dot(exit_rel - a, ab) / denom)
            t = max(0.0, min(1.0, t))
            q = a + ab * t
        d = float(np.hypot(*(exit_rel - q)))
        if d < best_dist:
            best_dist = d
            best_idx = idx
    if best_idx is None:
        return None

    a = rel[best_idx]
    b = rel[best_idx + 1]
    tangent = b - a
    norm = float(np.hypot(*tangent))
    if norm < 1e-9:
        return None
    tangent = tangent / norm
    if flow_chosen == "downstream_toward_start":
        tangent = -tangent
    perp = np.array([-tangent[1], tangent[0]], dtype=float)

    exit_abs = exit_rel + np.asarray(site_xy, dtype=float)
    z0 = float(grid.point_value(float(exit_abs[0]), float(exit_abs[1])))
    if math.isnan(z0):
        return None

    widths = []
    for sign in (1.0, -1.0):
        width = 0.0
        for step in range(1, 61):
            d = step * 50.0
            p = exit_abs + perp * sign * d
            z = float(grid.point_value(float(p[0]), float(p[1])))
            if math.isnan(z):
                break
            width = d
            if z - z0 > 20.0:
                break
        widths.append(width)
    return float(widths[0] + widths[1])


def prove_is_hidden(args, result):
    tags = _arg(args, "tags", 0, None)
    if not isinstance(tags, dict):
        expected = None
    else:
        expected = (
            (tags.get("tunnel") or "").lower() == "culvert"
            or (tags.get("covered") or "").lower() in {"yes", "culvert"}
            or (tags.get("location") or "").lower() == "underground"
        )
    emit(
        "WATER.HIDDEN",
        req=["REQ-0002"],
        detail={
            "expected_hidden": expected,
            "recognized": bool(result),
        },
    )


def _is_anonymous_line(m):
    name = _attr(m, "name", None)
    if name is None:
        return True
    s = str(name)
    return s == "" or s.startswith("#")


def prove_merge_by_name(args, result):
    features = _arg(args, "features", 0, None)
    if features is None:
        return
    max_gap_raw = _arg(args, "max_gap_m", None, 150.0)
    max_gap = 150.0 if max_gap_raw is None else float(max_gap_raw)

    relevant_kinds = {"river", "stream", "canal", "lake", "sea", "dock"}
    relevant = []
    for f in features:
        kind = _attr(f, "kind", None)
        if kind in relevant_kinds:
            relevant.append(f)

    named_groups = {}
    anonymous_count = 0
    has_named = False
    has_anonymous = False

    for f in relevant:
        fname = _attr(f, "name", None)
        fkind = _attr(f, "kind", "")
        if fname:
            has_named = True
            named_groups.setdefault((fname, fkind), []).append(f)
        else:
            has_anonymous = True
            anonymous_count += 1

    expected_total = anonymous_count

    for items in named_groups.values():
        n = len(items)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        endpoints = []
        for f in items:
            coords = _attr(f, "coords", []) or []
            if coords:
                endpoints.append((coords[0], coords[-1]))
            else:
                endpoints.append((None, None))

        for i in range(n):
            for j in range(i + 1, n):
                ei = endpoints[i]
                ej = endpoints[j]
                close = False
                for pi in ei:
                    if pi is None:
                        continue
                    for pj in ej:
                        if pj is None:
                            continue
                        if _haversine(pi, pj) <= max_gap:
                            close = True
                            break
                    if close:
                        break
                if close:
                    union(i, j)

        roots = {find(i) for i in range(n)}
        expected_total += len(roots)

    result_list = list(result) if result is not None else []
    actual_total = len(result_list)
    actual_anonymous = sum(1 for m in result_list if _is_anonymous_line(m))

    emit(
        "WATER.MERGE",
        req=["REQ-0001"],
        detail={
            "n_input": len(features),
            "has_named": bool(has_named),
            "has_anonymous": bool(has_anonymous),
            "expected_lines": int(expected_total),
            "actual_lines": int(actual_total),
            "split_connected": bool(actual_total > expected_total),
            "overmerged": bool(actual_total < expected_total),
            "anonymous_expected": int(anonymous_count),
            "anonymous_actual": int(actual_anonymous),
            "anonymous_overmerged": bool(anonymous_count > actual_anonymous),
        },
    )


def prove_circle_crossings(args, result):
    pts = _arg(args, "pts", 0, None)
    radius = _arg(args, "radius", 1, None)
    if pts is None or radius is None:
        return
    pts_arr = np.asarray(pts, dtype=float)
    radius = float(radius)
    expected = _circle_intersections(pts_arr, radius)
    actual_raw = list(result) if result is not None else []
    actual = _dedupe_points(actual_raw, tol=0.05)

    off_circle = False
    for p in actual:
        if abs(float(np.hypot(*p)) - radius) > 0.5:
            off_circle = True
            break

    emit(
        "WATER.CIRCLE",
        req=["REQ-0003"],
        detail={
            "radius_m": radius,
            "expected_count": int(len(expected)),
            "actual_count": int(len(actual)),
            "missing_crossings": bool(len(actual) < len(expected)),
            "off_circle": bool(off_circle),
        },
    )


def prove_measure_feature(args, result):
    if result is None:
        return
    feature = _arg(args, "feature", 0, None)
    site_xy = _arg(args, "site_xy", 1, None)
    epsg = _arg(args, "epsg", 4, None)
    grid = _arg(args, "grid", 5, None)

    tags = _attr(feature, "tags", {}) or {}
    if isinstance(tags, dict):
        hidden_expected = (
            (tags.get("tunnel") or "").lower() == "culvert"
            or (tags.get("covered") or "").lower() in {"yes", "culvert"}
            or (tags.get("location") or "").lower() == "underground"
        )
    else:
        hidden_expected = False

    hidden_kind_ok = None
    if hidden_expected:
        hidden_kind_ok = bool(_attr(result, "kind", None) == "culvert")

    nearest_expected = None
    nearest_mismatch = None
    coords = _attr(feature, "coords", None)
    if coords and site_xy is not None and epsg is not None:
        try:
            abs_pts = _transform_coords(coords, epsg)
            rel = abs_pts - np.asarray(site_xy, dtype=float)
            nearest_expected = _min_segment_distance(rel, np.zeros(2))
            actual_nearest = _attr(result, "nearest_m", None)
            if actual_nearest is not None:
                nearest_mismatch = bool(abs(float(actual_nearest) - nearest_expected) > 2.0)
        except Exception:
            nearest_expected = None

    mouth = _attr(result, "water_mouth", None)
    has_mouth = mouth is not None
    mouth_width = _attr(mouth, "width_m", None) if mouth is not None else None
    mouth_closure = _attr(mouth, "closure_index", None) if mouth is not None else None
    banks_present = False
    if mouth is not None:
        banks_present = (
            _attr(mouth, "left_hill_m", None) is not None
            and _attr(mouth, "right_hill_m", None) is not None
        )

    closure_checked = False
    closure_mismatch = None
    if mouth_width is not None and float(mouth_width) <= 4000.0 and mouth_closure is not None:
        closure_checked = True
        expected_closure = 1.0 - float(mouth_width) / 4000.0
        closure_mismatch = bool(abs(float(mouth_closure) - expected_closure) > 0.02)

    role = _attr(grid, "probe_role", None) if grid is not None else None

    visibility_checked = False
    visibility_mismatch = None
    if role == "visibility_wall" and site_xy is not None:
        try:
            exit_xy = np.asarray(_attr(grid, "probe_exit_xy", None), dtype=float)
            expected_visible = _expected_los(grid, np.asarray(site_xy, dtype=float), exit_xy)
            actual_visible = _attr(result, "outflow_visible", None)
            visibility_checked = True
            if expected_visible is not None and actual_visible is not None:
                visibility_mismatch = bool(bool(actual_visible) != bool(expected_visible))
        except Exception:
            visibility_checked = False

    mouth_width_expected = None
    mouth_width_mismatch = None
    if role == "mouth_orientation" and site_xy is not None and epsg is not None:
        try:
            expected_width = _expected_mouth_width(
                grid, feature, site_xy, epsg, _attr(result, "flow_chosen", None)
            )
            if expected_width is not None and mouth_width is not None:
                mouth_width_expected = expected_width
                mouth_width_mismatch = bool(abs(float(mouth_width) - expected_width) > 50.0)
        except Exception:
            mouth_width_expected = None

    emit(
        "WATER.MEASURE",
        req=["REQ-0002", "REQ-0004", "REQ-0008", "REQ-0009", "REQ-0011"],
        detail={
            "feature_name": _attr(feature, "name", None),
            "kind": _attr(result, "kind", None),
            "hidden_expected": bool(hidden_expected),
            "hidden_kind_ok": hidden_kind_ok,
            "nearest_m": _attr(result, "nearest_m", None),
            "nearest_expected_m": nearest_expected,
            "nearest_mismatch": nearest_mismatch,
            "bend": _attr(result, "bend", None),
            "curvature_radius_m": _attr(result, "curvature_radius_m", None),
            "straight_at_site": _attr(result, "straight_at_site", None),
            "has_mouth": bool(has_mouth),
            "banks_present": bool(banks_present),
            "mouth_width_m": mouth_width,
            "mouth_closure_index": mouth_closure,
            "closure_checked": bool(closure_checked),
            "closure_mismatch": closure_mismatch,
            "outflow_visible": _attr(result, "outflow_visible", None),
            "visibility_checked": bool(visibility_checked),
            "visibility_mismatch": visibility_mismatch,
            "mouth_width_expected_m": mouth_width_expected,
            "mouth_width_mismatch": mouth_width_mismatch,
            "order_present": bool(_attr(result, "order", None) is not None),
            "has_water_share": bool(hasattr(result, "water_share")),
        },
    )


def prove_find_confluences(args, result):
    if not isinstance(result, dict):
        return
    reported = 0
    bad_entry = False
    radius_raw = _arg(args, "radius_m", None, 8000.0)
    radius = 8000.0 if radius_raw is None else float(radius_raw)

    for entries in result.values():
        if not isinstance(entries, list):
            bad_entry = True
            continue
        for entry in entries:
            reported += 1
            if not isinstance(entry, dict):
                bad_entry = True
                continue
            if "with" not in entry or "dist_m" not in entry or "mountain" not in entry:
                bad_entry = True
                continue
            try:
                dist = float(entry["dist_m"])
                if dist < 0.0 or dist > radius + 0.01:
                    bad_entry = True
            except Exception:
                bad_entry = True

    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0005"],
        detail={
            "reported": int(reported),
            "bad_entry": bool(bad_entry),
        },
    )


def prove_detect_loop(args, result):
    pts = _arg(args, "pts", 0, None)
    if pts is None:
        return
    pts_arr = np.asarray(pts, dtype=float)
    near_raw = _arg(args, "near_m", None, 1400.0)
    apart_raw = _arg(args, "apart_m", None, 1500.0)
    near_m = 1400.0 if near_raw is None else float(near_raw)
    apart_m = 1500.0 if apart_raw is None else float(apart_raw)

    expected_detected = False
    expected_gap = None
    if len(pts_arr) >= 2:
        cum = _polyline_cum(pts_arr)
        stride = max(1, len(pts_arr) // 500)
        for i in range(0, len(pts_arr), stride):
            for j in range(i + 2, len(pts_arr), stride):
                along = float(cum[j] - cum[i])
                if along < apart_m:
                    continue
                gap = float(np.hypot(*(pts_arr[i] - pts_arr[j])))
                if gap <= near_m and (expected_gap is None or gap < expected_gap):
                    expected_gap = gap
                    expected_detected = True

    detected = result is not None
    actual_gap = None
    site_inside = None
    if isinstance(result, dict):
        actual_gap = result.get("gap_m")
        site_inside = result.get("site_inside")

    emit(
        "WATER.LOOP",
        req=["REQ-0006"],
        detail={
            "expected_detected": bool(expected_detected),
            "detected": bool(detected),
            "expected_gap_m": expected_gap,
            "gap_m": actual_gap,
            "site_inside": site_inside,
            "mismatch": bool(expected_detected != detected),
        },
    )


def prove_site_between_branches(args, result):
    pts = _arg(args, "pts", 0, None)
    n_points = len(pts) if pts is not None else 0
    between = bool(result.get("between_branches")) if isinstance(result, dict) else False
    emit(
        "WATER.BETWEEN",
        req=["REQ-0007"],
        detail={
            "n_points": int(n_points),
            "between_branches": between,
        },
    )


def prove_flow_convention_share(args, result):
    features = _arg(args, "features", 0, None)
    grid = _arg(args, "grid", 1, None)
    epsg = _arg(args, "epsg", 2, None)
    min_drop_raw = _arg(args, "min_drop_m", None, 1.0)
    min_drop = 1.0 if min_drop_raw is None else float(min_drop_raw)

    total = 0
    agree = 0
    expected = None

    if features is not None and grid is not None and epsg is not None:
        try:
            for f in features:
                kind = _attr(f, "kind", None)
                coords = _attr(f, "coords", None)
                if kind not in {"river", "stream"} or not coords or len(coords) < 2:
                    continue
                abs_pts = _transform_coords([coords[0], coords[-1]], epsg)
                z0 = float(grid.point_value(float(abs_pts[0][0]), float(abs_pts[0][1])))
                z1 = float(grid.point_value(float(abs_pts[1][0]), float(abs_pts[1][1])))
                if math.isnan(z0) or math.isnan(z1):
                    continue
                total += 1
                if z1 < z0 - min_drop:
                    agree += 1
            if total > 0:
                expected = round(agree / total, 2)
        except Exception:
            expected = None

    actual = result if result is not None else None
    mismatch = None
    if expected is not None and actual is not None:
        mismatch = bool(abs(float(actual) - float(expected)) > 0.011)

    emit(
        "WATER.FLOW_SHARE",
        req=["REQ-0010"],
        detail={
            "total": int(total),
            "agree": int(agree),
            "expected": expected,
            "actual": actual,
            "mismatch": mismatch,
        },
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_crossings_with_circle": prove_circle_crossings,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
}
