from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from probe import emit


def _arg(args, name, default=None):
    if isinstance(args, dict):
        return args.get(name, default)
    return default


def _feature_name(obj):
    return getattr(obj, "name", None)


def _feature_coords(obj):
    return list(getattr(obj, "coords", []) or [])


def _rel_coords(obj, site_xy, epsg):
    coords = _feature_coords(obj)
    if len(coords) < 1:
        return np.zeros((0, 2), dtype=float)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    arr = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])
    return arr - np.asarray(site_xy, dtype=float)


def _abs_coords(obj, epsg):
    coords = _feature_coords(obj)
    if not coords:
        return np.zeros((0, 2), dtype=float)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _min_dist_to_origin(pts):
    pts = np.asarray(pts, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(pts[0, 0], pts[0, 1])), 0
    best = float("inf")
    best_idx = 0
    p = np.zeros(2, dtype=float)
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        ab = b - a
        den = float(np.dot(ab, ab))
        if den <= 1e-18:
            proj = a
        else:
            t = float(np.dot(p - a, ab) / den)
            t = max(0.0, min(1.0, t))
            proj = a + ab * t
        d = float(np.hypot(proj[0], proj[1]))
        if d < best:
            best = d
            best_idx = i
    return best, best_idx


def _circle_hits(pts, radius):
    pts = np.asarray(pts, dtype=float)
    radius = float(radius)
    out = []
    for i in range(max(0, len(pts) - 1)):
        a = pts[i]
        b = pts[i + 1]
        d = b - a
        A = float(np.dot(d, d))
        if A <= 1e-18:
            continue
        B = float(2.0 * np.dot(a, d))
        C = float(np.dot(a, a) - radius * radius)
        disc = B * B - 4.0 * A * C
        if disc < -1e-6:
            continue
        if disc < 0.0:
            disc = 0.0
        root = math.sqrt(disc)
        roots = [(-B - root) / (2.0 * A)]
        if root > 1e-9:
            roots.append((-B + root) / (2.0 * A))
        for t in roots:
            if -1e-9 <= t <= 1.0 + 1e-9:
                tt = max(0.0, min(1.0, float(t)))
                out.append(a + d * tt)
    return out


def _segment_intersections(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    out = []
    for i in range(max(0, len(a) - 1)):
        p = a[i]
        q = a[i + 1]
        rv = q - p
        for j in range(max(0, len(b) - 1)):
            r = b[j]
            s = b[j + 1]
            sv = s - r
            den = float(rv[0] * sv[1] - rv[1] * sv[0])
            if abs(den) < 1e-12:
                continue
            qp = r - p
            t = float((qp[0] * sv[1] - qp[1] * sv[0]) / den)
            u = float((qp[0] * rv[1] - qp[1] * rv[0]) / den)
            if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
                out.append(p + rv * t)
    return out


def _circumcenter_ind(a, b, c):
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    cx, cy = float(c[0]), float(c[1])
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    a2 = ax * ax + ay * ay
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return np.array([ux, uy], dtype=float)


def _mountain_of(point):
    from geosite import geo

    x, y = float(point[0]), float(point[1])
    bearing = math.degrees(math.atan2(x, y)) % 360.0
    return geo.mountain_name(bearing)


def _geo_distance_m(a, b):
    # a and b are (lon, lat)
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371008.8
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def _expected_hidden(tags):
    tags = tags or {}
    if (str(tags.get("tunnel") or "").lower() == "culvert"):
        return True
    if (str(tags.get("covered") or "").lower() in {"yes", "culvert"}):
        return True
    if (str(tags.get("location") or "").lower() == "underground"):
        return True
    return False


def prove_is_hidden(args, result):
    try:
        tags = _arg(args, "tags", {}) or {}
        expected = _expected_hidden(tags)
        actual = bool(result)
        emit(
            "WATER.HIDDEN",
            req=["REQ-0001"],
            detail={
                "expected": bool(expected),
                "actual": bool(actual),
                "agrees": bool(actual == expected),
            },
        )
    except Exception:
        return


def _piece_touches(f1, f2, max_gap):
    c1 = _feature_coords(f1)
    c2 = _feature_coords(f2)
    if not c1 or not c2:
        return False
    ends1 = [c1[0], c1[-1]]
    ends2 = [c2[0], c2[-1]]
    best = float("inf")
    for p in ends1:
        for q in ends2:
            d = _geo_distance_m(p, q)
            if d < best:
                best = d
    return best <= float(max_gap)


def prove_merge_by_name(args, result):
    try:
        features = list(_arg(args, "features", []) or [])
        if not features:
            return
        names = [str(_feature_name(f)) for f in features if _feature_name(f) is not None]
        if not any(n.startswith("Probe") for n in names):
            return

        max_gap = float(_arg(args, "max_gap_m", 150.0))
        lines = list(result or [])

        groups = {}
        anonymous = []
        for f in features:
            name = _feature_name(f)
            kind = str(getattr(f, "kind", ""))
            if name is not None and str(name).startswith("Probe"):
                groups.setdefault((str(name), kind), []).append(f)
            elif name is None:
                anonymous.append(f)

        for (name, kind), items in groups.items():
            n = len(items)
            parent = list(range(n))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            def union(x, y):
                rx, ry = find(x), find(y)
                if rx != ry:
                    parent[ry] = rx

            for i in range(n):
                for j in range(i + 1, n):
                    if _piece_touches(items[i], items[j], max_gap):
                        union(i, j)
            expected_count = len({find(i) for i in range(n)})
            matched = [
                ln for ln in lines
                if _feature_name(ln) == name and str(getattr(ln, "kind", "")) == kind
            ]
            ways_sum = sum(int(getattr(ln, "ways", 0) or 0) for ln in matched)
            emit(
                "WATER.MERGE",
                req=["REQ-0002"],
                detail={
                    "group": name,
                    "anonymous": False,
                    "input": int(n),
                    "actual_lines": int(len(matched)),
                    "expected_lines": int(expected_count),
                    "component_count_ok": bool(len(matched) == expected_count),
                    "ways_sum": int(ways_sum),
                    "ways_sum_ok": bool(ways_sum == n),
                },
            )

        if anonymous:
            by_kind = {}
            for f in anonymous:
                by_kind.setdefault(str(getattr(f, "kind", "")), []).append(f)

            def is_anonymous_line(ln):
                nm = _feature_name(ln)
                return nm is None or str(nm).startswith("#")

            for kind, items in by_kind.items():
                # Анонимные куски не склеиваются: каждый исходный кусок должен остаться
                # отдельной линией. В ключе группы анонимный кусок получает синтетическое
                # имя "#<osm_id>", поэтому отдельную линию ищем и по такому имени.
                expected_count = len(items)
                matched = [
                    ln for ln in lines
                    if is_anonymous_line(ln) and str(getattr(ln, "kind", "")) == kind
                ]
                ways_sum = sum(int(getattr(ln, "ways", 0) or 0) for ln in matched)
                emit(
                    "WATER.MERGE",
                    req=["REQ-0002"],
                    detail={
                        "group": "__anonymous__",
                        "anonymous": True,
                        "input": int(len(items)),
                        "actual_lines": int(len(matched)),
                        "expected_lines": int(expected_count),
                        "component_count_ok": bool(len(matched) == expected_count),
                        "ways_sum": int(ways_sum),
                        "ways_sum_ok": bool(ways_sum == len(items)),
                    },
                )
    except Exception:
        return


def prove_crossings_with_circle(args, result):
    try:
        pts = np.asarray(_arg(args, "pts"), dtype=float)
        radius = float(_arg(args, "radius"))
        if len(pts) != 2 or radius <= 0.0:
            return
        d0 = float(np.hypot(pts[0, 0], pts[0, 1]))
        d1 = float(np.hypot(pts[1, 0], pts[1, 1]))
        if not (d0 > radius * (1.0 + 1e-12) and d1 > radius * (1.0 + 1e-12)):
            return
        expected = _circle_hits(pts, radius)
        if len(expected) < 2:
            return
        actual = list(result or [])
        ok = len(actual) == len(expected)
        if ok:
            for k in range(len(expected)):
                a = np.asarray(actual[k], dtype=float)
                e = np.asarray(expected[k], dtype=float)
                if float(np.hypot(a[0] - e[0], a[1] - e[1])) > 1.0:
                    ok = False
                    break
        emit(
            "WATER.CROSSING",
            req=["REQ-0004"],
            detail={
                "chord_case": True,
                "chord_ok": bool(ok),
                "expected_count": int(len(expected)),
                "actual_count": int(len(actual)),
            },
        )
    except Exception:
        return


def prove_measure_feature(args, result):
    try:
        feature = _arg(args, "feature")
        name = _feature_name(feature)
        if name is None or not str(name).startswith("Probe"):
            return

        site_xy = np.asarray(_arg(args, "site_xy"), dtype=float)
        epsg = int(_arg(args, "epsg"))
        pts = _rel_coords(feature, site_xy, epsg)
        detail = {"name": str(name)}

        if result is None:
            detail["discarded"] = True
            emit("WATER.FEATURE", req=["REQ-0003"], detail=detail)
            return

        if len(pts) >= 2:
            nearest_ind, seg_idx = _min_dist_to_origin(pts)
            nearest_res = float(getattr(result, "nearest_m", float("nan")))
            detail["nearest_ok"] = bool(abs(nearest_res - nearest_ind) <= 0.2)
        else:
            seg_idx = 0

        bend = getattr(result, "bend", None)
        detail["bend_allowed"] = bool(bend in {None, "inner", "outer"})
        detail["order_present"] = bool(getattr(result, "order", None) is not None)

        # Горы входа/выхода по независимо найденным пересечениям круга 2 км.
        if len(pts) >= 2:
            r_in = float(_arg(args, "in_radius_m", 2000.0))
            hits = _circle_hits(pts, r_in)
            if len(hits) >= 2:
                a, b = hits[0], hits[-1]
            else:
                a, b = pts[0], pts[-1]
            if getattr(result, "flow_chosen", None) == "downstream_toward_start":
                a, b = b, a
            exp_in = _mountain_of(a)
            exp_out = _mountain_of(b)
            detail["az_ok"] = bool(
                getattr(result, "in_mountain", None) == exp_in
                and getattr(result, "out_mountain", None) == exp_out
            )

        # Кривизна на дуге окружности.
        if str(name).startswith("ProbeBend") and len(pts) >= 3:
            i = min(max(int(seg_idx), 1), len(pts) - 2)
            center = _circumcenter_ind(pts[i - 1], pts[i], pts[i + 1])
            if center is not None:
                rad = float(np.hypot(center[0] - pts[i, 0], center[1] - pts[i, 1]))
                rad_res = getattr(result, "curvature_radius_m", None)
                rad_ok = rad_res is not None and abs(float(rad_res) - rad) <= 1.0
                to_center = center - pts[i]
                to_site = -pts[i]
                if float(np.hypot(to_site[0], to_site[1])) > 1.0 and float(np.hypot(to_center[0], to_center[1])) > 1.0:
                    expected_bend = "inner" if float(np.dot(to_center, to_site)) > 0.0 else "outer"
                    bend_ok = (bend == expected_bend)
                else:
                    bend_ok = False
                detail["bend_calc_ok"] = bool(rad_ok and bend_ok)
            else:
                detail["bend_calc_ok"] = False

        # Прямой участок у участка.
        nearest_val = getattr(result, "nearest_m", None)
        if nearest_val is not None and float(nearest_val) < 2000.0:
            rr = getattr(result, "curvature_radius_m", None)
            expected_straight = (rr is None) or (float(rr) > 5000.0)
            detail["straight_ok"] = bool(bool(getattr(result, "straight_at_site", False)) == expected_straight)

        # Скрытая вода.
        tags = getattr(feature, "tags", {}) or {}
        expected_hidden = bool(getattr(feature, "hidden", False)) or _expected_hidden(tags)
        if expected_hidden:
            detail["hidden_kind_ok"] = bool(getattr(result, "kind", None) == "culvert")

        mouth = getattr(result, "water_mouth", None)
        detail["mouth_present"] = bool(mouth is not None)

        # Видимость ухода воды: проверяем только на заведомо валидном плоском рельефе.
        grid = _arg(args, "grid")
        if str(name) == "ProbeGate" and grid is not None and mouth is not None and len(pts) >= 2:
            r_meso = float(_arg(args, "meso_radius_m", 8000.0))
            outer = _circle_hits(pts, r_meso)
            if outer:
                if getattr(result, "flow_chosen", None) == "downstream_toward_start":
                    exit_pt = outer[0]
                else:
                    exit_pt = outer[-1]
                start_abs = site_xy.copy()
                end_abs = site_xy + exit_pt
                vals = []
                for t in np.linspace(0.0, 1.0, 41):
                    p = start_abs + (end_abs - start_abs) * float(t)
                    vals.append(float(grid.point_value(float(p[0]), float(p[1]))))
                if all(math.isfinite(z) and abs(z) < 0.05 for z in vals):
                    detail["visibility_case"] = True
                    detail["bad_visibility"] = bool(getattr(result, "outflow_visible", None) is not True)

        # Направление по DEM должно соответствовать знаку наклона.
        slope = getattr(result, "dem_slope_m_per_km", None)
        fdir = getattr(result, "flow_dem_dir", None)
        if slope is not None and fdir is not None:
            expected_dir = "downstream_toward_end" if float(slope) < 0.0 else "downstream_toward_start"
            detail["dem_flow_sign_ok"] = bool(fdir == expected_dir)

        emit("WATER.FEATURE", req=["REQ-0003", "REQ-0004", "REQ-0005", "REQ-0006"], detail=detail)
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        width = float(result.get("width_m", 0.0))
        closure = float(result.get("closure_index", 0.0))
        left_hill = float(result.get("left_hill_m", 0.0))
        right_hill = float(result.get("right_hill_m", 0.0))
        expected_closure = 1.0 - width / 4000.0
        emit(
            "WATER.MOUTH",
            req=["REQ-0008"],
            detail={
                "width_m": width,
                "closure_index": closure,
                "width_nonneg": bool(width >= 0.0),
                "hills_nonneg": bool(left_hill >= 0.0 and right_hill >= 0.0),
                "closure_formula_ok": bool(abs(closure - expected_closure) <= 0.015),
            },
        )
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        if result is None or not isinstance(result, dict):
            return
        gap = float(result.get("gap_m", 0.0))
        along = float(result.get("along_m", 0.0))
        ratio = float(result.get("ratio", 0.0))
        apart = float(_arg(args, "apart_m", 1500.0))
        ratio_expected = along / max(gap, 1.0)
        rules_ok = (
            along >= apart - 0.11
            and gap >= 0.0
            and abs(ratio - ratio_expected) <= 0.02
        )
        emit(
            "WATER.LOOP",
            req=["REQ-0010"],
            detail={
                "gap_m": gap,
                "along_m": along,
                "ratio": ratio,
                "site_inside": bool(result.get("site_inside", False)),
                "loop_rules_ok": bool(rules_ok),
            },
        )
    except Exception:
        return


def prove_flow_convention_share(args, result):
    try:
        features = list(_arg(args, "features", []) or [])
        if not any(
            _feature_name(f) is not None and str(_feature_name(f)).startswith("ProbeShare")
            for f in features
        ):
            return
        grid = _arg(args, "grid")
        epsg = int(_arg(args, "epsg"))
        min_drop = float(_arg(args, "min_drop_m", 1.0))
        if grid is None:
            return

        tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        agree = 0
        total = 0
        for f in features:
            if str(getattr(f, "kind", "")) not in {"river", "stream"}:
                continue
            coords = _feature_coords(f)
            if len(coords) < 2:
                continue
            first = coords[0]
            last = coords[-1]
            xs, ys = tr.transform([float(first[0]), float(last[0])], [float(first[1]), float(last[1])])
            z0 = float(grid.point_value(float(xs[0]), float(ys[0])))
            z1 = float(grid.point_value(float(xs[1]), float(ys[1])))
            if not (math.isfinite(z0) and math.isfinite(z1)):
                continue
            total += 1
            if z1 < z0 - min_drop:
                agree += 1

        expected = None if total == 0 else round(agree / total, 2)
        ok = (result is None and expected is None) or (
            result is not None and expected is not None and abs(float(result) - expected) <= 1e-9
        )
        emit(
            "WATER.FLOW_SHARE",
            req=["REQ-0011"],
            detail={
                "expected": expected,
                "actual": result,
                "share_ok": bool(ok),
            },
        )
    except Exception:
        return


def prove_find_confluences(args, result):
    try:
        features = list(_arg(args, "features", []) or [])
        names = [str(_feature_name(f)) for f in features if _feature_name(f) is not None]
        if not any(n.startswith("ProbeConf") for n in names):
            return

        res = result if isinstance(result, dict) else {}
        sym_ok = True
        actual_entries = []
        for key, entries in res.items():
            for entry in entries or []:
                actual_entries.append((float(entry.get("dist_m", 0.0)), entry.get("mountain")))
                other = entry.get("with")
                reciprocal = False
                for back in res.get(other, []) or []:
                    if (
                        back.get("with") == key
                        and abs(float(back.get("dist_m", 0.0)) - float(entry.get("dist_m", 0.0))) <= 0.2
                        and back.get("mountain") == entry.get("mountain")
                    ):
                        reciprocal = True
                        break
                if not reciprocal:
                    sym_ok = False

        probe_ok = None
        probe_feats = [
            f for f in features
            if _feature_name(f) is not None and str(_feature_name(f)).startswith("ProbeConf")
        ]
        if len(probe_feats) == 2:
            site_xy = np.asarray(_arg(args, "site_xy"), dtype=float)
            epsg = int(_arg(args, "epsg"))
            radius = float(_arg(args, "radius_m", 8000.0))
            a = _rel_coords(probe_feats[0], site_xy, epsg)
            b = _rel_coords(probe_feats[1], site_xy, epsg)
            hits = [h for h in _segment_intersections(a, b) if float(np.hypot(h[0], h[1])) <= radius]
            expected_entries = []
            for h in hits:
                d = round(float(np.hypot(h[0], h[1])), 1)
                m = _mountain_of(h)
                expected_entries.append((d, m))
                expected_entries.append((d, m))
            expected_entries.sort(key=lambda x: (x[0], str(x[1])))
            actual_sorted = sorted(actual_entries, key=lambda x: (x[0], str(x[1])))
            probe_ok = len(actual_sorted) == len(expected_entries)
            if probe_ok:
                for (ad, am), (ed, em) in zip(actual_sorted, expected_entries):
                    if abs(ad - ed) > 0.2 or am != em:
                        probe_ok = False
                        break

        emit(
            "WATER.CONFLUENCE",
            req=["REQ-0007"],
            detail={
                "sym_ok": bool(sym_ok),
                "probe_conf_ok": None if probe_ok is None else bool(probe_ok),
                "entries": int(len(actual_entries)),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        items = list(result or [])
        probe_items = [
            m for m in items
            if _feature_name(m) is not None and str(_feature_name(m)).startswith("Probe")
        ]
        if not probe_items:
            return

        counts = {}
        for m in probe_items:
            nm = str(_feature_name(m))
            counts[nm] = counts.get(nm, 0) + 1

        for m in probe_items:
            nm = str(_feature_name(m))
            fdem = getattr(m, "flow_dem_dir", None)
            fosm = getattr(m, "flow_osm_dir", None)
            bad_flow_agree = None
            if fdem is not None and fosm is not None:
                expected = (fdem == fosm)
                bad_flow_agree = bool(getattr(m, "flow_agree", None) != expected)
            confs = list(getattr(m, "confluences", []) or [])
            emit(
                "WATER.ITEM",
                req=["REQ-0002", "REQ-0007", "REQ-0012"],
                detail={
                    "name": nm,
                    "kind": getattr(m, "kind", None),
                    "duplicate_name": bool(counts.get(nm, 0) > 1),
                    "has_confluence": bool(len(confs) > 0),
                    "confluence_count": int(len(confs)),
                    "bad_flow_agree": bad_flow_agree,
                },
            )
    except Exception:
        return


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
}
