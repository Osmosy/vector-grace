from __future__ import annotations

import math
from collections import Counter

import numpy as np
from probe import emit


_COUNTS = {}


def _allow(event: str, bad: bool) -> bool:
    slot = _COUNTS.setdefault(event, [0, 0])
    if bad:
        slot[0] += 1
        return slot[0] <= 25
    slot[1] += 1
    return slot[1] <= 3


def _arg(args, name, default=None):
    if isinstance(args, dict) and name in args:
        return args[name]
    return default


def _crs_text(crs) -> str:
    if isinstance(crs, int):
        return f"EPSG:{crs}"
    text = str(crs)
    if text.isdigit():
        return f"EPSG:{text}"
    try:
        from geosite import geo

        return geo.crs_str(crs)
    except Exception:
        return text


def _to_relative(coords, crs, site_xy) -> np.ndarray:
    if not coords:
        return np.empty((0, 2), dtype=float)
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", _crs_text(crs), always_xy=True)
    xs, ys = tr.transform([p[0] for p in coords], [p[1] for p in coords])
    arr = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])
    return arr - np.asarray(site_xy, dtype=float)


def _inside_length(a: np.ndarray, b: np.ndarray, radius: float) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = b - a
    seg_len = float(np.hypot(d[0], d[1]))
    if seg_len <= 1e-12:
        return 0.0
    A = float(np.dot(d, d))
    B = 2.0 * float(np.dot(a, d))
    C = float(np.dot(a, a)) - radius * radius
    disc = B * B - 4.0 * A * C
    if disc < 0.0:
        return seg_len if C <= 0.0 else 0.0
    root = math.sqrt(max(0.0, disc))
    t1 = (-B - root) / (2.0 * A)
    t2 = (-B + root) / (2.0 * A)
    lo = max(0.0, min(t1, t2))
    hi = min(1.0, max(t1, t2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * seg_len


def _polyline_inside_length(pts: np.ndarray, radius: float) -> float:
    if pts is None or len(pts) < 2:
        return 0.0
    arr = np.asarray(pts, dtype=float)
    total = 0.0
    for a, b in zip(arr[:-1], arr[1:]):
        total += _inside_length(a, b, radius)
    return total


def _point_segment_distance_origin(a: np.ndarray, b: np.ndarray) -> float:
    d = b - a
    denom = float(np.dot(d, d))
    if denom <= 1e-18:
        return float(np.hypot(a[0], a[1]))
    t = -float(np.dot(a, d)) / denom
    t = max(0.0, min(1.0, t))
    q = a + t * d
    return float(np.hypot(q[0], q[1]))


def _payload_geometry_lines(payload):
    out = []
    for el in (payload or {}).get("elements") or []:
        geom = el.get("geometry") or []
        pts = [
            (float(p["lon"]), float(p["lat"]))
            for p in geom
            if p.get("lon") is not None and p.get("lat") is not None
        ]
        if len(pts) >= 2:
            out.append((el, pts))
    return out


def _aeqd_transformer(lat: float, lon: float):
    from pyproj import CRS, Transformer

    crs = CRS.from_proj4(
        f"+proj=aeqd +lat_0={lat:.8f} +lon_0={lon:.8f} "
        "+datum=WGS84 +units=m +no_defs"
    )
    return Transformer.from_crs("EPSG:4326", crs, always_xy=True)


def _transform_line(tr, pts) -> np.ndarray:
    lons = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _min_distance_origin(xy: np.ndarray) -> float | None:
    if len(xy) == 0:
        return None
    if len(xy) == 1:
        return float(np.hypot(xy[0, 0], xy[0, 1]))
    best = None
    for a, b in zip(xy[:-1], xy[1:]):
        d = _point_segment_distance_origin(a, b)
        if best is None or d < best:
            best = d
    return best


def _element_key(el):
    if el.get("id") is not None:
        return ("id", el.get("id"))
    geom = el.get("geometry") or []
    if geom:
        first = geom[0]
        last = geom[-1]
        return (
            "geom",
            round(float(first.get("lon", 0.0)), 7),
            round(float(first.get("lat", 0.0)), 7),
            round(float(last.get("lon", 0.0)), 7),
            round(float(last.get("lat", 0.0)), 7),
        )
    return ("raw", repr(sorted(el.items())))


def _near_lonlat(lon: float, lat: float, lat0: float, lon0: float,
                 radius_m: float) -> bool:
    dy = (lat - lat0) * 111132.0
    dx = (lon - lon0) * 111320.0 * max(0.05, math.cos(math.radians(lat0)))
    return math.hypot(dx, dy) <= radius_m


def _norm_name(name):
    if name is None:
        return None
    try:
        from geosite import hydronym

        return hydronym.normalize_name(name)
    except Exception:
        return str(name).strip().lower()


def _cluster_points(points, tolerance: float):
    out = []
    for point in points:
        p = np.asarray(point, dtype=float)
        if all(float(np.hypot(*(p - q))) > tolerance for q in out):
            out.append(p)
    return out


def prove_coverage_m(args, result):
    coords = _arg(args, "coords")
    site_xy = _arg(args, "site_xy")
    crs = _arg(args, "crs")
    radius = float(_arg(args, "radius_m", 2000.0))
    if coords is None or site_xy is None or crs is None:
        return
    try:
        pts = _to_relative(coords, crs, site_xy)
        expected = _polyline_inside_length(pts, radius)
        got = float(result or 0.0)
        bad = abs(got - expected) > 1.0
        if _allow("WATER.COVERAGE.EXACT", bad):
            emit(
                "WATER.COVERAGE.EXACT",
                req=["REQ-0001"],
                detail={
                    "bad": bool(bad),
                    "got": round(got, 2),
                    "expected": round(expected, 2),
                    "radius_m": radius,
                },
            )
    except Exception:
        return


def _segment_circle_points(a, b, radius):
    d = b - a
    A = float(np.dot(d, d))
    if A <= 1e-18:
        return []
    B = 2.0 * float(np.dot(a, d))
    C = float(np.dot(a, a)) - radius * radius
    disc = B * B - 4.0 * A * C
    if disc < -1e-6:
        return []
    disc = max(0.0, disc)
    root = math.sqrt(disc)
    roots = [(-B - root) / (2.0 * A), (-B + root) / (2.0 * A)]
    out = []
    for t in roots:
        if -1e-9 <= t <= 1.0 + 1e-9:
            tt = max(0.0, min(1.0, t))
            out.append(a + d * tt)
    return out


def prove_crossings(args, result):
    pts = _arg(args, "pts")
    radius = float(_arg(args, "radius", 2000.0))
    if pts is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        if len(arr) < 2:
            return
        expected = []
        for a, b in zip(arr[:-1], arr[1:]):
            expected.extend(_segment_circle_points(a, b, radius))
        tol = max(2.0, radius * 1e-4)
        expected = _cluster_points(expected, tol)
        got = _cluster_points(list(result or []), tol)
        bad = len(expected) != len(got)
        if not bad:
            for p in expected:
                if not any(float(np.hypot(*(p - q))) <= tol for q in got):
                    bad = True
                    break
        if not bad:
            for q in got:
                if not any(float(np.hypot(*(p - q))) <= tol for p in expected):
                    bad = True
                    break
        if _allow("WATER.CROSSINGS.ALL", bad):
            emit(
                "WATER.CROSSINGS.ALL",
                req=["REQ-0002"],
                detail={
                    "bad": bool(bad),
                    "got_count": len(got),
                    "expected_count": len(expected),
                    "radius_m": radius,
                },
            )
    except Exception:
        return


def prove_clip_near(args, result):
    pts = _arg(args, "pts")
    limit = _arg(args, "limit_m")
    if pts is None or limit is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        expected = _polyline_inside_length(arr, float(limit))
        got = 0.0
        for piece in result or []:
            piece_arr = np.asarray(piece, dtype=float)
            if len(piece_arr) >= 2:
                diffs = np.diff(piece_arr, axis=0)
                got += float(np.hypot(diffs[:, 0], diffs[:, 1]).sum())
        bad = abs(got - expected) > 1.0
        if _allow("WATER.CLIP.NEAR", bad):
            emit(
                "WATER.CLIP.NEAR",
                req=["REQ-0003"],
                detail={
                    "bad": bool(bad),
                    "got": round(got, 2),
                    "expected": round(expected, 2),
                    "limit_m": float(limit),
                },
            )
    except Exception:
        return


def prove_measure_feature(args, result):
    if result is None:
        return
    if getattr(result, "geom", "line") != "area":
        return
    feature = _arg(args, "feature")

    river_fields = (
        "in_mountain",
        "out_mountain",
        "bend",
        "bend_kind",
        "curvature_radius_m",
        "straight_at_site",
        "loop",
        "flow_dem_dir",
        "flow_osm_dir",
        "flow_agree",
        "flow_chosen",
        "flow_rule",
        "flow_confidence",
        "water_mouth",
        "outflow_visible",
    )
    bad_fields = any(getattr(result, name, None) is not None for name in river_fields)
    if _allow("WATER.AREA.FIELDS", bad_fields):
        emit(
            "WATER.AREA.FIELDS",
            req=["REQ-0005"],
            detail={"bad": bool(bad_fields)},
        )

    holes = list(getattr(feature, "holes", None) or [])
    if not holes:
        wrong = False
    else:
        try:
            site_xy = np.asarray(_arg(args, "site_xy"), dtype=float)
            crs = _arg(args, "crs")
            exterior = _to_relative(getattr(feature, "coords"), crs, site_xy)
            hole_rings = [
                _to_relative(hole, crs, site_xy).tolist()
                for hole in holes
            ]
            from shapely.geometry import Point, Polygon

            poly = Polygon(exterior.tolist(), hole_rings)
            if not poly.is_valid:
                poly = poly.buffer(0)
            expected = bool(poly.contains(Point(0.0, 0.0)))
            got = getattr(result, "site_inside", None)
            wrong = got is not None and bool(got) != expected
        except Exception:
            wrong = False
    if _allow("WATER.AREA.INSIDE", wrong):
        emit(
            "WATER.AREA.INSIDE",
            req=["REQ-0004"],
            detail={
                "bad": bool(wrong),
                "has_holes": bool(holes),
                "got": getattr(result, "site_inside", None),
            },
        )


def _coast_expected(payload, lat, lon):
    lines = _payload_geometry_lines(payload)
    if not lines:
        return None
    try:
        tr = _aeqd_transformer(lat, lon)
        best = None
        for _, pts in lines:
            xy = _transform_line(tr, pts)
            dist = _min_distance_origin(xy)
            if dist is not None and (best is None or dist < best):
                best = dist
        return best
    except Exception:
        return None


def prove_nearest_coast_m(args, result):
    payload = _arg(args, "payload")
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    if lat is None or lon is None:
        return
    expected = _coast_expected(payload, float(lat), float(lon))
    if expected is None:
        return
    try:
        got = None if result is None else float(result)
        if got is None:
            bad = True
        else:
            tolerance = max(50.0, 0.1 * expected)
            bad = abs(got - expected) > tolerance
        if _allow("WATER.COAST.DIST", bad):
            emit(
                "WATER.COAST.DIST",
                req=["REQ-0006"],
                detail={
                    "bad": bool(bad),
                    "got": None if got is None else round(got, 1),
                    "expected": round(expected, 1),
                },
            )
    except Exception:
        return


def prove_clip_coast(args, result):
    payload = _arg(args, "payload")
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    max_m = float(_arg(args, "max_m", 9000.0))
    if payload is None or lat is None or lon is None:
        return
    lines = _payload_geometry_lines(payload)
    if not lines:
        return
    try:
        tr = _aeqd_transformer(float(lat), float(lon))
        expected_keep = set()
        for el, pts in lines:
            xy = _transform_line(tr, pts)
            dist = _min_distance_origin(xy)
            if dist is not None and dist <= max_m:
                expected_keep.add(_element_key(el))
        kept = set()
        if isinstance(result, dict):
            for el in result.get("elements") or []:
                kept.add(_element_key(el))
        missing = sorted(expected_keep - kept)
        bad = bool(missing)
        if _allow("WATER.CLIP.COAST", bad):
            emit(
                "WATER.CLIP.COAST",
                req=["REQ-0007"],
                detail={
                    "bad": bool(bad),
                    "missing": len(missing),
                    "expected_keep": len(expected_keep),
                    "kept": len(kept),
                },
            )
    except Exception:
        return


def prove_parse_features(args, result):
    payload = _arg(args, "payload")
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    if payload is None or lat is None or lon is None:
        return
    try:
        radius = float(_arg(args, "radius_m", 8000.0))
        way_ids = {
            el.get("id")
            for el in payload.get("elements") or []
            if el.get("type") == "way" and el.get("id") is not None
        }
        relation_only = 0
        waterway_kinds = {"river", "stream", "canal", "drain", "ditch"}
        for el in payload.get("elements") or []:
            if el.get("type") != "relation":
                continue
            tags = el.get("tags") or {}
            ww = tags.get("waterway")
            if ww not in waterway_kinds:
                continue
            if tags.get("natural") == "water" or ww == "riverbank":
                continue
            refs = set()
            for member in el.get("members") or []:
                if member.get("type") != "way":
                    continue
                role = str(member.get("role") or "").lower()
                if role in {"inner", "outer"}:
                    continue
                ref = member.get("ref")
                if ref in way_ids or ref in refs:
                    continue
                geom = member.get("geometry") or []
                near = False
                for point in geom:
                    if point.get("lon") is None or point.get("lat") is None:
                        continue
                    if _near_lonlat(
                        float(point["lon"]), float(point["lat"]),
                        float(lat), float(lon), radius + 100.0
                    ):
                        near = True
                        break
                if near:
                    refs.add(ref)
                    relation_only += 1
        line_near = 0
        for feat in result or []:
            if getattr(feat, "geom", "line") != "line":
                continue
            coords = getattr(feat, "coords", None) or []
            if any(
                _near_lonlat(float(c[0]), float(c[1]), float(lat), float(lon), radius + 100.0)
                for c in coords
            ):
                line_near += 1
        bad = relation_only > 0 and line_near == 0
        if _allow("WATER.PARSE.REL", bad):
            emit(
                "WATER.PARSE.REL",
                req=["REQ-0008"],
                detail={
                    "bad": bool(bad),
                    "relation_only_members": relation_only,
                    "line_features_near": line_near,
                },
            )
    except Exception:
        return


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    try:
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        bad = False
        if bool(result.get("is_loop")):
            if ratio < 2.99 or turn < 179.9 or area_k < 0.0495:
                bad = True
        if result.get("confidence") not in {"low", "medium", "high"}:
            bad = True
        if _allow("WATER.LOOP.CRITERIA", bad):
            emit(
                "WATER.LOOP.CRITERIA",
                req=["REQ-0009"],
                detail={
                    "bad": bool(bad),
                    "is_loop": bool(result.get("is_loop")),
                    "ratio": round(ratio, 3),
                    "turn_deg": round(turn, 1),
                    "area_k": round(area_k, 3),
                },
            )
    except Exception:
        return


def prove_loop_confidence(args, result):
    ratio = _arg(args, "ratio")
    turn = _arg(args, "turn_deg")
    area_k = _arg(args, "area_k")
    if ratio is None or turn is None or area_k is None:
        return
    if not isinstance(result, (tuple, list)) or len(result) != 2:
        return
    try:
        margins, confidence = result
        expected = {
            "ratio": float(ratio) / 3.0 - 1.0,
            "turn": float(turn) / 180.0 - 1.0,
            "area": float(area_k) / 0.05 - 1.0,
        }
        worst = min(expected.values())
        expected_conf = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        bad = confidence != expected_conf
        for key, value in expected.items():
            if abs(float(margins.get(key, 0.0)) - round(value, 3)) > 0.002:
                bad = True
        if _allow("WATER.LOOP.CONF", bad):
            emit(
                "WATER.LOOP.CONF",
                req=["REQ-0009"],
                detail={
                    "bad": bool(bad),
                    "confidence": confidence,
                    "expected_confidence": expected_conf,
                },
            )
    except Exception:
        return


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    try:
        cs = int(result.get("capped_sides") or 0)
        bad = False
        if bool(result.get("width_capped")) != (cs > 0):
            bad = True
        closure = result.get("closure_index")
        enclosure = result.get("enclosure")
        reason = result.get("closure_reason")
        if cs >= 2:
            if closure is not None or reason != "flat_valley":
                bad = True
        else:
            if closure is not None and enclosure is not None:
                expected = round(float(enclosure) / (1.0 + float(enclosure)), 3)
                if abs(float(closure) - expected) > 0.002:
                    bad = True
            if closure is None and reason != "flat_valley":
                bad = True
        if closure is not None and not (0.0 <= float(closure) < 1.0):
            bad = True
        if cs > 0 or (enclosure is not None and float(enclosure) < 0.05):
            expected_conf = "low"
        elif float(enclosure or 0.0) >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
        if result.get("closure_confidence") != expected_conf:
            bad = True
        if _allow("WATER.MOUTH.FORMULA", bad):
            emit(
                "WATER.MOUTH.FORMULA",
                req=["REQ-0010"],
                detail={
                    "bad": bool(bad),
                    "capped_sides": cs,
                    "closure_index": closure,
                    "enclosure": enclosure,
                    "closure_confidence": result.get("closure_confidence"),
                },
            )
    except Exception:
        return


def prove_find_confluences(args, result):
    features = _arg(args, "features") or []
    radius = float(_arg(args, "radius_m", 8000.0))
    max_per_line = int(_arg(args, "max_per_line", 5))
    if not isinstance(result, dict):
        return
    try:
        identifiers = set()
        for idx, feat in enumerate(features):
            for attr in ("uid", "key", "name"):
                value = getattr(feat, attr, None)
                if value:
                    identifiers.add(str(value))
            osm_type = getattr(feat, "osm_type", None)
            osm_id = getattr(feat, "osm_id", None)
            if osm_type and osm_id is not None:
                identifiers.add(f"osm-{osm_type}-{osm_id}-{idx}")
        bad = False
        for key, items in result.items():
            if str(key) not in identifiers:
                bad = True
            if len(items) > max_per_line:
                bad = True
            distances = []
            for item in items:
                dist = item.get("dist_m")
                if dist is None or float(dist) > radius + 1.0:
                    bad = True
                else:
                    distances.append(float(dist))
                if item.get("kind") not in {
                    "confluence", "culvert_outfall", "canal_junction"
                }:
                    bad = True
                if str(item.get("with")) not in identifiers:
                    bad = True
                if not item.get("mountain"):
                    bad = True
            if distances != sorted(distances):
                bad = True
        if _allow("WATER.CONFLUENCES", bad):
            emit(
                "WATER.CONFLUENCES",
                req=["REQ-0011"],
                detail={
                    "bad": bool(bad),
                    "lines_in_result": len(result),
                },
            )
    except Exception:
        return


def prove_measure_water(args, result):
    if result is None:
        return
    try:
        radius = float(_arg(args, "radius_m", 8000.0))
        items = list(result)
        bad = False
        nearest = []
        seen_named = set()
        for metric in items:
            value = getattr(metric, "nearest_m", None)
            if value is None:
                bad = True
            else:
                nearest.append(float(value))
                if float(value) > radius + 1.0:
                    bad = True
            name = getattr(metric, "name", None)
            geom = getattr(metric, "geom", "line")
            if name and geom == "line":
                normalized = _norm_name(name)
                ident = getattr(metric, "id", None)
                key = (normalized if normalized else f"id:{ident}", geom)
                if key in seen_named:
                    bad = True
                seen_named.add(key)
            hidden_share = getattr(metric, "hidden_share", None)
            visible = getattr(metric, "visible", None)
            if hidden_share is not None and visible is not None:
                if bool(visible) != (float(hidden_share) < 0.8):
                    bad = True
            if int(getattr(metric, "pieces", 1) or 1) < 1:
                bad = True
        if nearest != sorted(nearest):
            bad = True
        if _allow("WATER.MEASURE.RESULTS", bad):
            emit(
                "WATER.MEASURE.RESULTS",
                req=["REQ-0012"],
                detail={
                    "bad": bool(bad),
                    "count": len(items),
                },
            )
    except Exception:
        return


def prove_model_facing(args, result):
    measured = _arg(args, "measured")
    if not isinstance(measured, dict):
        return
    try:
        facing = result[0] if isinstance(result, (tuple, list)) and result else None
        sectors = measured.get("sectors") or []
        seen = []
        for sector in sectors:
            rings = sector.get("rings") or []
            if len(rings) <= 2:
                continue
            value = (rings[2] or {}).get("max_rel_elev_m")
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                seen.append(sector)
        if not seen:
            expected = None
        else:
            best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
            from geosite import geo

            idx = geo.MOUNTAINS.index(best["mountain"])
            expected = (idx * 15.0 + 180.0) % 360.0
        if expected is None or facing is None:
            bad = expected is not None or facing is not None
        else:
            diff = abs(((float(facing) - float(expected) + 180.0) % 360.0) - 180.0)
            bad = diff > 0.05
        if _allow("ORIENT.MODEL", bad):
            emit(
                "ORIENT.MODEL",
                req=["REQ-0013"],
                detail={
                    "bad": bool(bad),
                    "facing": None if facing is None else round(float(facing), 2),
                    "expected": None if expected is None else round(float(expected), 2),
                },
            )
    except Exception:
        return


def prove_one_entry_per_name(args, result):
    metrics = _arg(args, "metrics") or []
    if not isinstance(result, list):
        return
    try:
        def key_of(metric):
            name = getattr(metric, "name", None)
            ident = getattr(metric, "id", None)
            geom = getattr(metric, "geom", "line")
            return ((_norm_name(name) or ident), geom)

        input_counts = Counter(key_of(metric) for metric in metrics)
        output_counts = Counter(key_of(metric) for metric in result)
        bad = set(input_counts) != set(output_counts)
        if any(count != 1 for count in output_counts.values()):
            bad = True
        for metric in result:
            key = key_of(metric)
            pieces = int(getattr(metric, "pieces", 1) or 1)
            if pieces < 1:
                bad = True
            expected_pieces = input_counts.get(key, 1)
            if expected_pieces > 1 and pieces != expected_pieces:
                bad = True
        if _allow("WATER.ONE_ENTRY.PIECES", bad):
            emit(
                "WATER.ONE_ENTRY.PIECES",
                req=["REQ-0014"],
                detail={
                    "bad": bool(bad),
                    "input_groups": len(input_counts),
                    "output_groups": len(output_counts),
                },
            )
    except Exception:
        return


PROVE = {
    "geosite.water:_coverage_m": prove_coverage_m,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:nearest_coast_m": prove_nearest_coast_m,
    "geosite.water:clip_coast": prove_clip_coast,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
}
