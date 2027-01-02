from __future__ import annotations

import math

import numpy as np
from probe import emit

_TRANSFORMERS: dict[str, object] = {}


def _transformer(src: str, dst: str):
    key = f"{src}->{dst}"
    tr = _TRANSFORMERS.get(key)
    if tr is None:
        from pyproj import Transformer

        tr = Transformer.from_crs(src, dst, always_xy=True)
        _TRANSFORMERS[key] = tr
    return tr


def _polyline_point_inside(x: float, y: float, poly: np.ndarray) -> bool:
    inside = False
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        x1, y1 = float(poly[i][0]), float(poly[i][1])
        x2, y2 = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1
            if x < xin:
                inside = not inside
    return inside


def _point_segment_distance(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    d = b - a
    denom = float(np.dot(d, d))
    if denom <= 1e-18:
        return float(np.hypot(*(p - a)))
    t = float(np.dot(p - a, d) / denom)
    t = max(0.0, min(1.0, t))
    proj = a + d * t
    return float(np.hypot(*(p - proj)))


def _circle_crossings_exact(pts: np.ndarray, radius: float) -> int:
    roots: list[np.ndarray] = []
    r2 = float(radius) ** 2
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        A = float(np.dot(d, d))
        if A <= 1e-18:
            continue
        B = 2.0 * float(np.dot(a, d))
        C = float(np.dot(a, a)) - r2
        disc = B * B - 4.0 * A * C
        if disc < -1e-7:
            continue
        disc = max(0.0, disc)
        sq = math.sqrt(disc)
        ts = [(-B - sq) / (2.0 * A)]
        if sq > 1e-9:
            ts.append((-B + sq) / (2.0 * A))
        for t in ts:
            if -1e-9 <= t <= 1.0 + 1e-9:
                tc = max(0.0, min(1.0, t))
                point = a + d * tc
                if not any(float(np.hypot(*(point - old))) <= 1e-3 for old in roots):
                    roots.append(point)
    return len(roots)


def prove_parse_features(args, result):
    try:
        payload = args.get("payload") or {}
        lat = args.get("lat")
        lon = args.get("lon")
        if lat is None or lon is None or not isinstance(payload, dict):
            return
        expected = 0
        for el in payload.get("elements") or []:
            if el.get("type") != "relation":
                continue
            members = el.get("members") or []
            if not members:
                continue
            rings = []
            applicable = True
            for member in members:
                if member.get("type") != "way":
                    applicable = False
                    break
                role = (member.get("role") or "").lower()
                if role not in {"", "outer"}:
                    applicable = False
                    break
                geom = member.get("geometry") or []
                if len(geom) < 4:
                    applicable = False
                    break
                first, last = geom[0], geom[-1]
                if abs(float(first["lon"]) - float(last["lon"])) > 1e-10 or \
                   abs(float(first["lat"]) - float(last["lat"])) > 1e-10:
                    applicable = False
                    break
                rings.append([(float(p["lon"]), float(p["lat"])) for p in geom])
            if not applicable or len(rings) < 2:
                continue
            boxes = []
            for ring in rings:
                xs = [p[0] for p in ring]
                ys = [p[1] for p in ring]
                boxes.append((min(xs), max(xs), min(ys), max(ys)))
            disjoint = True
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    ax0, ax1, ay0, ay1 = boxes[i]
                    bx0, bx1, by0, by1 = boxes[j]
                    if not (ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0):
                        disjoint = False
                        break
                if not disjoint:
                    break
            if disjoint:
                expected += len(rings)
        if expected <= 0:
            return
        got = sum(1 for f in list(result or [])
                  if getattr(f, "geom", None) == "area"
                  and getattr(f, "source", "") == "osm_relation")
        violation = bool(got < expected)
        emit("R0001.CHECK", req=["REQ-0001"],
             detail={"expected": int(expected), "got": int(got)})
        if violation:
            emit("R0001.VIOLATION", req=["REQ-0001"],
                 detail={"expected": int(expected), "got": int(got)})
    except Exception:
        return


def prove_coverage(args, result):
    try:
        coords = args.get("coords")
        site_xy = args.get("site_xy")
        crs = args.get("crs")
        radius = args.get("radius_m")
        if not coords or len(coords) < 2 or site_xy is None or crs is None or radius is None:
            return
        crs_str = crs if isinstance(crs, str) else f"EPSG:{int(crs)}"
        tr = _transformer("EPSG:4326", crs_str)
        xs, ys = tr.transform([float(c[0]) for c in coords], [float(c[1]) for c in coords])
        pts = np.column_stack([np.asarray(xs, float), np.asarray(ys, float)])
        pts -= np.asarray(site_xy, float)
        r2 = float(radius) ** 2
        exact = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            A = float(np.dot(d, d))
            if A <= 1e-18:
                continue
            B = 2.0 * float(np.dot(a, d))
            C = float(np.dot(a, a)) - r2
            disc = B * B - 4.0 * A * C
            seg_len = math.sqrt(A)
            inside = 0.0
            if disc > 0.0:
                sq = math.sqrt(disc)
                t1 = (-B - sq) / (2.0 * A)
                t2 = (-B + sq) / (2.0 * A)
                lo = max(0.0, min(t1, t2))
                hi = min(1.0, max(t1, t2))
                if hi > lo:
                    inside = hi - lo
            exact += seg_len * inside
        got = float(result) if result is not None else float("nan")
        violation = not math.isfinite(got) or abs(got - exact) > 1.0
        detail = {
            "result_m": None if not math.isfinite(got) else round(got, 3),
            "exact_m": round(exact, 3),
            "delta_m": None if not math.isfinite(got) else round(abs(got - exact), 3),
        }
        emit("R0002.CHECK", req=["REQ-0002"], detail=detail)
        if violation:
            emit("R0002.VIOLATION", req=["REQ-0002"], detail=detail)
    except Exception:
        return


def prove_coast_distance(args, result):
    try:
        coast = args.get("coast") or []
        points = args.get("points") or []
        if len(coast) != 1 or len(coast[0]) > 4 or len(points) != 1:
            return
        line = [(float(lon), float(lat)) for lon, lat in coast[0]]
        if len(line) < 2:
            return
        plon, plat = float(points[0][0]), float(points[0][1])
        if abs(plat) > 80.0:
            return
        if any(abs(lon - plon) > 2.0 or abs(lat - plat) > 2.0 for lon, lat in line):
            return
        zone = int((plon + 180.0) // 6.0) + 1
        epsg = (32600 if plat >= 0 else 32700) + zone
        tr = _transformer("EPSG:4326", f"EPSG:{epsg}")
        px, py = tr.transform(plon, plat)
        cxs, cys = tr.transform([p[0] for p in line], [p[1] for p in line])
        cpts = [np.array([float(x), float(y)]) for x, y in zip(cxs, cys)]
        p = np.array([float(px), float(py)])
        exact = min(_point_segment_distance(p, cpts[i], cpts[i + 1])
                    for i in range(len(cpts) - 1))
        got = None if result is None else float(result)
        violation = got is None or abs(got - exact) > 25.0
        detail = {
            "result_m": None if got is None else round(got, 3),
            "exact_m": round(exact, 3),
            "delta_m": None if got is None else round(abs(got - exact), 3),
        }
        emit("R0003.CHECK", req=["REQ-0003"], detail=detail)
        if violation:
            emit("R0003.VIOLATION", req=["REQ-0003"], detail=detail)
    except Exception:
        return


def prove_crossings(args, result):
    try:
        pts = args.get("pts")
        radius = args.get("radius")
        if pts is None or radius is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return
        expected = _circle_crossings_exact(arr, float(radius))
        got = len(result or [])
        violation = bool(expected > got)
        detail = {"expected": int(expected), "got": int(got)}
        emit("R0004.CHECK", req=["REQ-0004"], detail=detail)
        if violation:
            emit("R0004.VIOLATION", req=["REQ-0004"], detail=detail)
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        metrics = list(result or [])
        checked = 0
        mismatches = 0
        for m in metrics:
            dem = getattr(m, "flow_dem_dir", None)
            osm = getattr(m, "flow_osm_dir", None)
            if not dem or not osm:
                continue
            checked += 1
            expected = bool(dem == osm)
            actual = getattr(m, "flow_agree", None)
            if actual is None or bool(actual) != expected:
                mismatches += 1
        if checked:
            detail = {"checked": int(checked), "mismatches": int(mismatches)}
            emit("R0005.CHECK", req=["REQ-0005"], detail=detail)
            if mismatches > 0:
                emit("R0005.VIOLATION", req=["REQ-0005"], detail=detail)

        counts: dict[str, int] = {}
        watercourse_kinds = {"river", "stream", "canal", "culvert"}
        for m in metrics:
            name = getattr(m, "name", None)
            if not name:
                continue
            if str(getattr(m, "geom", "line")) != "line":
                continue
            if str(getattr(m, "kind", "")) not in watercourse_kinds:
                continue
            key = str(name)
            counts[key] = counts.get(key, 0) + 1
        if counts:
            duplicates = sum(1 for value in counts.values() if value > 1)
            detail = {"named_keys": int(len(counts)), "duplicates": int(duplicates)}
            emit("R0010.CHECK", req=["REQ-0010"], detail=detail)
            if duplicates > 0:
                emit("R0010.VIOLATION", req=["REQ-0010"], detail=detail)

        seen_hidden = False
        hidden_bad = 0
        for m in metrics:
            share = getattr(m, "hidden_share", None)
            if share is None:
                continue
            seen_hidden = True
            if float(share) >= 0.8 and getattr(m, "visible", None) is not False:
                hidden_bad += 1
        if seen_hidden:
            detail = {"bad": int(hidden_bad)}
            emit("R0009.CHECK", req=["REQ-0009"], detail=detail)
            if hidden_bad > 0:
                emit("R0009.VIOLATION", req=["REQ-0009"], detail=detail)
    except Exception:
        return


def prove_measure_waterbody(args, result):
    try:
        pts_arg = args.get("pts")
        if pts_arg is None:
            return
        pts = np.asarray(pts_arg, dtype=float)
        holes = [np.asarray(h, dtype=float) for h in (args.get("hole_pts") or [])]
        if len(pts) > 20 or any(len(h) > 20 for h in holes):
            return
        if len(pts) < 4:
            return
        expected = _polyline_point_inside(0.0, 0.0, pts)
        if expected and any(_polyline_point_inside(0.0, 0.0, h) for h in holes):
            expected = False
        actual = getattr(result, "site_inside", None)
        if actual is None:
            return
        violation = bool(bool(actual) != expected)
        detail = {"expected": bool(expected), "actual": bool(actual)}
        emit("R0006.CHECK", req=["REQ-0006"], detail=detail)
        if violation:
            emit("R0006.VIOLATION", req=["REQ-0006"], detail=detail)
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        capped = int(result.get("capped_sides") or 0)
        width_capped = bool(result.get("width_capped"))
        ci = result.get("closure_index")
        reason = result.get("closure_reason")
        confidence = result.get("closure_confidence")
        violation = False
        if capped >= 2 and (ci is not None or reason != "flat_valley"):
            violation = True
        if capped > 0 and confidence != "low":
            violation = True
        if width_capped != (capped > 0):
            violation = True
        if ci is not None:
            try:
                if float(ci) < 0.0 or float(ci) >= 1.0:
                    violation = True
            except Exception:
                violation = True
        detail = {
            "capped_sides": capped,
            "closure_index": ci,
            "closure_reason": reason,
            "closure_confidence": confidence,
        }
        emit("R0007.CHECK", req=["REQ-0007"], detail=detail)
        if violation:
            emit("R0007.VIOLATION", req=["REQ-0007"], detail=detail)
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        if not isinstance(result, dict):
            return
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        is_loop = bool(result.get("is_loop"))
        if is_loop:
            violation = ratio < 2.99 or turn < 179.0 or area_k < 0.049
        else:
            violation = ratio > 3.05 and turn > 181.0 and area_k > 0.055
        detail = {"ratio": ratio, "turn_deg": turn, "area_k": area_k, "is_loop": is_loop}
        emit("R0008.CHECK", req=["REQ-0008"], detail=detail)
        if violation:
            emit("R0008.VIOLATION", req=["REQ-0008"], detail=detail)
    except Exception:
        return


PROVE = {
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_coast_distance_m": prove_coast_distance,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_measure_waterbody": prove_measure_waterbody,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
}
