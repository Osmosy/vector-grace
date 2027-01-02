from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from probe import emit

_SEEN: set[tuple[str, str]] = set()


def _arg(args, name, pos=None, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        inner = args.get("args")
        if isinstance(inner, dict) and name in inner:
            return inner[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
            if isinstance(inner, (list, tuple)) and len(inner) > pos:
                return inner[pos]
    elif isinstance(args, (list, tuple)):
        if pos is not None and len(args) > pos:
            return args[pos]
    return default


def _record(event: str, req: list[str], detail: dict, bad: bool) -> None:
    kind = "bad" if bad else "good"
    key = (event, kind)
    if key in _SEEN:
        return
    _SEEN.add(key)
    emit(event, req=req, detail=detail)


def _crs_str(crs) -> str:
    if crs is None:
        raise ValueError("crs is None")
    if isinstance(crs, int):
        return f"EPSG:{crs}"
    text = str(crs)
    if text.isdigit():
        return f"EPSG:{text}"
    return text


def _transform_lonlat(points, crs) -> np.ndarray:
    points = list(points or [])
    if not points:
        return np.empty((0, 2), dtype=float)
    transformer = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    lons = np.array([float(p[0]) for p in points], dtype=float)
    lats = np.array([float(p[1]) for p in points], dtype=float)
    xs, ys = transformer.transform(lons, lats)
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _point_in_ring(x: float, y: float, ring) -> bool:
    ring = list(ring or [])
    if len(ring) < 3:
        return False
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = float(ring[i][0]), float(ring[i][1])
        x2, y2 = float(ring[(i + 1) % n][0]), float(ring[(i + 1) % n][1])
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1
            if x < xin:
                inside = not inside
    return inside


def prove_crossings(args, result) -> None:
    try:
        raw_pts = _arg(args, "pts", 0)
        radius = float(_arg(args, "radius", 1))
        if raw_pts is None:
            return
        pts = np.asarray(raw_pts, dtype=float)
        if pts.ndim != 2 or len(pts) < 2:
            return

        expected: list[np.ndarray] = []
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            aa = float(np.dot(d, d))
            if aa < 1e-18:
                continue
            bb = 2.0 * float(np.dot(a, d))
            cc = float(np.dot(a, a)) - radius * radius
            disc = bb * bb - 4.0 * aa * cc
            if disc < -1e-6:
                continue
            sq = math.sqrt(max(0.0, disc))
            roots = [(-bb - sq) / (2.0 * aa), (-bb + sq) / (2.0 * aa)]
            for t in roots:
                if -1e-9 <= t <= 1.0 + 1e-9:
                    tt = min(1.0, max(0.0, t))
                    p = a + d * tt
                    if all(float(np.hypot(*(p - q))) > 1e-3 for q in expected):
                        expected.append(p)

        reported: list[np.ndarray] = []
        for item in result or []:
            arr = np.asarray(item, dtype=float).reshape(-1)
            if arr.size >= 2:
                reported.append(arr[:2])

        all_found = all(
            any(float(np.hypot(*(e - r))) <= 0.25 for r in reported)
            for e in expected
        )
        no_extra = all(
            any(float(np.hypot(*(r - e))) <= 0.25 for e in expected)
            for r in reported
        )
        bad = not (all_found and no_extra)
        _record(
            "WATER.CIRCLE",
            ["REQ-0001"],
            {
                "checked": True,
                "expected_count": len(expected),
                "reported_count": len(reported),
                "bad": bool(bad),
            },
            bad=bool(bad),
        )
    except Exception:
        return


def prove_coverage(args, result) -> None:
    try:
        coords = _arg(args, "coords", 0)
        if not coords or len(coords) < 2:
            return
        site_raw = _arg(args, "site_xy", 1)
        crs = _arg(args, "crs", 2)
        radius = float(_arg(args, "radius_m", 3, 2000.0))
        if site_raw is None or crs is None:
            return
        site_xy = np.asarray(site_raw, dtype=float).reshape(-1)[:2]
        if site_xy.size < 2 or not np.isfinite(site_xy).all():
            return

        pts = _transform_lonlat(coords, crs) - site_xy
        r2 = radius * radius
        expected = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            aa = float(np.dot(d, d))
            if aa < 1e-18:
                continue
            seg_len = math.sqrt(aa)
            bb = 2.0 * float(np.dot(a, d))
            cc = float(np.dot(a, a)) - r2
            disc = bb * bb - 4.0 * aa * cc
            if disc < 0.0:
                mid = (a + b) * 0.5
                if float(np.dot(mid, mid)) <= r2:
                    expected += seg_len
                continue
            sq = math.sqrt(disc)
            t0 = (-bb - sq) / (2.0 * aa)
            t1 = (-bb + sq) / (2.0 * aa)
            lo = max(0.0, min(t0, t1))
            hi = min(1.0, max(t0, t1))
            if hi > lo:
                expected += seg_len * (hi - lo)

        reported = float(result) if result is not None else 0.0
        error = abs(reported - expected)
        bad = error > 1.0
        _record(
            "WATER.COVERAGE",
            ["REQ-0002"],
            {
                "checked": True,
                "reported_m": round(reported, 3),
                "expected_m": round(expected, 3),
                "error_m": round(error, 3),
                "bad": bool(bad),
            },
            bad=bool(bad),
        )
    except Exception:
        return


def prove_coast_distance(args, result) -> None:
    try:
        coast = _arg(args, "coast", 0) or []
        points = _arg(args, "points", 1) or []
        total_vertices = sum(len(line) for line in coast)
        if not coast or not points or total_vertices > 20 or len(points) > 10:
            return

        radius_m = 6371008.8
        expected = None
        for lon_p, lat_p in points:
            lon_p = float(lon_p)
            lat_p = float(lat_p)
            lat0 = math.radians(lat_p)
            for line in coast:
                if not line:
                    continue
                if len(line) == 1:
                    pairs = [(line[0], line[0])]
                else:
                    pairs = list(zip(line[:-1], line[1:]))
                for p1, p2 in pairs:
                    coords = []
                    for lon, lat in (p1, p2):
                        dlon = math.radians(float(lon) - lon_p)
                        dlon = (dlon + math.pi) % (2.0 * math.pi) - math.pi
                        x = radius_m * dlon * math.cos(lat0)
                        y = radius_m * (math.radians(float(lat)) - lat0)
                        coords.append((x, y))
                    ax, ay = coords[0]
                    bx, by = coords[1]
                    dx, dy = bx - ax, by - ay
                    den = dx * dx + dy * dy
                    if den <= 1e-18:
                        dist = math.hypot(ax, ay)
                    else:
                        t = max(0.0, min(1.0, -(ax * dx + ay * dy) / den))
                        dist = math.hypot(ax + t * dx, ay + t * dy)
                    if expected is None or dist < expected:
                        expected = dist

        if expected is None:
            return
        reported = None if result is None else float(result)
        bad = reported is None or abs(reported - expected) > max(50.0, 0.05 * max(expected, 1.0))
        _record(
            "COAST.DISTANCE",
            ["REQ-0003"],
            {
                "checked": True,
                "reported_m": None if reported is None else round(reported, 3),
                "expected_m": round(expected, 3),
                "bad": bool(bad),
            },
            bad=bool(bad),
        )
    except Exception:
        return


def prove_waterbody_links(args, result) -> None:
    try:
        raw_features = _arg(args, "features", 0)
        if raw_features is None:
            return
        features = list(raw_features)
        site_raw = _arg(args, "site_xy", None)
        crs = _arg(args, "crs", None)
        if site_raw is None or crs is None:
            return
        site_xy = np.asarray(site_raw, dtype=float).reshape(-1)[:2]
        if site_xy.size < 2 or not np.isfinite(site_xy).all():
            return
        result = result or {}

        def label(feature, index: int) -> str:
            uid = getattr(feature, "uid", None) or getattr(feature, "key", None)
            if uid:
                return uid
            if hasattr(feature, "osm_id"):
                return (
                    f"osm-{getattr(feature, 'osm_type', 'way')}-"
                    f"{getattr(feature, 'osm_id')}-{index}"
                )
            return f"line-{index}"

        areas = []
        for index, feature in enumerate(features):
            if getattr(feature, "geom", "line") != "area":
                continue
            holes = getattr(feature, "holes", None) or []
            coords = getattr(feature, "coords", None) or []
            if not holes or len(coords) < 4:
                continue
            area_label = getattr(feature, "name", None) or label(feature, index)
            transformed_holes = []
            for hole in holes:
                ring = _transform_lonlat(hole, crs) - site_xy
                if len(ring) >= 3:
                    transformed_holes.append(ring)
            if transformed_holes:
                areas.append((area_label, transformed_holes))

        if not areas:
            return

        lines_present = any(
            getattr(feature, "geom", "line") == "line"
            and getattr(feature, "kind", None) in {"river", "stream", "canal"}
            and len(getattr(feature, "coords", None) or []) >= 2
            for feature in features
        )
        if not lines_present:
            return

        bad = False
        checked = False
        for index, feature in enumerate(features):
            if getattr(feature, "geom", "line") != "line":
                continue
            if getattr(feature, "kind", None) not in {"river", "stream", "canal"}:
                continue
            coords = getattr(feature, "coords", None) or []
            if len(coords) < 2:
                continue
            uid = label(feature, index)
            title = getattr(feature, "name", None) or uid
            ends = _transform_lonlat([coords[0], coords[-1]], crs) - site_xy
            entries = result.get(uid) or []
            for area_label, holes in areas:
                if area_label == title:
                    continue
                in_hole = any(
                    _point_in_ring(float(p[0]), float(p[1]), hole)
                    for p in ends
                    for hole in holes
                )
                if not in_hole:
                    continue
                checked = True
                if any(
                    isinstance(item, dict) and item.get("water") == area_label
                    for item in entries
                ):
                    bad = True

        if not checked:
            return
        _record(
            "WATER.LINK",
            ["REQ-0004"],
            {"checked": True, "bad": bool(bad)},
            bad=bool(bad),
        )
    except Exception:
        return


def prove_line_of_sight(args, result) -> None:
    try:
        start_raw = _arg(args, "start", 1)
        end_raw = _arg(args, "end", 2)
        if start_raw is None or end_raw is None:
            return
        start = np.asarray(start_raw, dtype=float).reshape(-1)[:2]
        end = np.asarray(end_raw, dtype=float).reshape(-1)[:2]
        if start.size < 2 or end.size < 2:
            return
        span = float(np.hypot(*(end - start)))
        suspicious = bool(span > 9000.0)
        _record(
            "WATER.LOS",
            ["REQ-0005"],
            {
                "checked": True,
                "span_m": round(span, 3),
                "suspicious_span": suspicious,
            },
            bad=suspicious,
        )
    except Exception:
        return


def prove_water_mouth(args, result) -> None:
    try:
        if not isinstance(result, dict):
            return

        capped_sides = int(result.get("capped_sides") or 0)
        width = float(result.get("width_m") or 0.0)
        cap2_bad = bool(capped_sides >= 2 and abs(width - 6000.0) > 1.0)
        _record(
            "WATER.MOUTH.CAP",
            ["REQ-0006"],
            {
                "checked": True,
                "capped_sides": capped_sides,
                "width_m": round(width, 3),
                "cap2_width_bad": cap2_bad,
            },
            bad=cap2_bad,
        )

        contract_bad = False
        width_capped = result.get("width_capped")
        if bool(width_capped) != bool(capped_sides > 0):
            contract_bad = True

        closure_index = result.get("closure_index")
        enclosure = result.get("enclosure")
        reason = result.get("closure_reason")
        if capped_sides >= 2:
            if closure_index is not None or reason != "flat_valley":
                contract_bad = True

        if closure_index is not None and enclosure is not None:
            c = float(closure_index)
            e = float(enclosure)
            if not (0.0 <= c < 1.0):
                contract_bad = True
            if abs(c - e / (1.0 + e)) > 0.002:
                contract_bad = True

        confidence = result.get("closure_confidence")
        if capped_sides > 0:
            if confidence != "low":
                contract_bad = True
        elif enclosure is not None:
            e = float(enclosure)
            if e < 0.045 and confidence != "low":
                contract_bad = True
            elif 0.055 <= e < 0.195 and confidence != "medium":
                contract_bad = True
            elif e > 0.205 and confidence != "high":
                contract_bad = True

        _record(
            "WATER.MOUTH.CONTRACT",
            ["REQ-0007"],
            {
                "checked": True,
                "capped_sides": capped_sides,
                "enclosure": None if enclosure is None else float(enclosure),
                "closure_index": None if closure_index is None else float(closure_index),
                "closure_confidence": confidence,
                "contract_bad": bool(contract_bad),
            },
            bad=bool(contract_bad),
        )
    except Exception:
        return


def prove_measure_feature(args, result) -> None:
    try:
        feature = _arg(args, "feature", 0)
        if feature is None or result is None:
            return
        if getattr(feature, "geom", "line") != "area":
            return

        forbidden = [
            "in_mountain", "out_mountain", "bend", "bend_kind",
            "curvature_radius_m", "straight_at_site", "water_mouth",
            "outflow_visible", "flow_dem_dir", "flow_osm_dir",
            "flow_agree", "flow_chosen", "flow_rule", "flow_confidence",
            "dem_slope_m_per_km", "dem_slope_snr", "dem_reason",
            "loop", "site_position", "between_branches",
        ]
        clean = getattr(result, "geom", None) == "area"
        for name in forbidden:
            if getattr(result, name, None) is not None:
                clean = False
        if getattr(result, "confluences", None) not in (None, []):
            clean = False

        _record(
            "WATER.AREA",
            ["REQ-0008"],
            {"checked": True, "clean": bool(clean)},
            bad=not clean,
        )
    except Exception:
        pass

    try:
        feature = _arg(args, "feature", 0)
        if feature is None or result is None:
            return
        if getattr(feature, "geom", "line") != "area":
            return

        holes = getattr(feature, "holes", None) or []
        if not holes:
            return
        site_raw = _arg(args, "site_xy", None)
        crs = _arg(args, "crs", None)
        if site_raw is None or crs is None:
            return
        site_xy = np.asarray(site_raw, dtype=float).reshape(-1)[:2]
        if site_xy.size < 2 or not np.isfinite(site_xy).all():
            return

        in_hole = False
        for hole in holes:
            ring = _transform_lonlat(hole, crs) - site_xy
            if _point_in_ring(0.0, 0.0, ring):
                in_hole = True
                break

        site_inside = getattr(result, "site_inside", None)
        bad = bool(in_hole and site_inside is True)
        _record(
            "WATER.AREA.SITE",
            ["REQ-0009"],
            {"checked": True, "in_hole": bool(in_hole), "bad": bad},
            bad=bad,
        )
    except Exception:
        return


PROVE = {
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_coast_distance_m": prove_coast_distance,
    "geosite.water:find_waterbody_links": prove_waterbody_links,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
}
