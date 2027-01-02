from __future__ import annotations

import math
import re

import numpy as np
from probe import emit


def _crs_str(crs) -> str:
    s = str(crs)
    if s.startswith("EPSG:"):
        return s
    if s.isdigit():
        return f"EPSG:{s}"
    return s


def _xy_rel(coords, crs, site_xy) -> np.ndarray:
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    site = np.asarray(site_xy, dtype=float)
    out = []
    for c in coords:
        x, y = tr.transform(float(c[0]), float(c[1]))
        out.append((x - site[0], y - site[1]))
    return np.asarray(out, dtype=float)


def _poly_area(p: np.ndarray) -> float:
    if p is None or len(p) < 3:
        return 0.0
    x, y = p[:, 0], p[:, 1]
    return float(abs(np.dot(x[:-1], y[1:]) - np.dot(y[:-1], x[1:])) / 2.0)


def _point_in_ring(x: float, y: float, poly: np.ndarray) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1
            if x < xin:
                inside = not inside
    return inside


def _segment_length_inside_circle(p: np.ndarray, q: np.ndarray, radius: float) -> float:
    d = q - p
    a = float(np.dot(d, d))
    if a <= 1e-18:
        return 0.0
    b = 2.0 * float(np.dot(p, d))
    c = float(np.dot(p, p)) - radius * radius
    disc = b * b - 4.0 * a * c
    seg_len = math.sqrt(a)
    if disc < 0.0:
        if float(np.dot(p, p)) <= radius * radius and float(np.dot(q, q)) <= radius * radius:
            return seg_len
        return 0.0
    root = math.sqrt(max(0.0, disc))
    r1 = (-b - root) / (2.0 * a)
    r2 = (-b + root) / (2.0 * a)
    lo = max(0.0, min(r1, r2))
    hi = min(1.0, max(r1, r2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * seg_len


def _seg_distance_origin(p: np.ndarray, q: np.ndarray) -> float:
    d = q - p
    a = float(np.dot(d, d))
    if a <= 1e-18:
        return float(np.hypot(p[0], p[1]))
    t = max(0.0, min(1.0, -float(np.dot(p, d)) / a))
    z = p + d * t
    return float(np.hypot(z[0], z[1]))


def _dist_point_to_polyline_local(point, line) -> float:
    lon0, lat0 = float(point[0]), float(point[1])
    if not line:
        return float("inf")
    coslat = math.cos(math.radians(lat0))
    pts = []
    for lo, la in line:
        dx = math.radians(float(lo) - lon0) * coslat * 6371000.0
        dy = math.radians(float(la) - lat0) * 6371000.0
        pts.append((dx, dy))
    pts = np.asarray(pts, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(pts[0, 0], pts[0, 1]))
    best = float("inf")
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 1e-18:
            dist = float(np.hypot(a[0], a[1]))
        else:
            t = max(0.0, min(1.0, -float(np.dot(a, d)) / aa))
            z = a + d * t
            dist = float(np.hypot(z[0], z[1]))
        if dist < best:
            best = dist
    return best


def prove_query(args, result):
    q = result if isinstance(result, str) else ""
    has_way = bool(
        re.search(r'way\(around:[^)]*\)\["landuse"', q)
        or re.search(r'\bway\[[^\]]*\]\["landuse"', q)
    )
    has_rel = bool(re.search(r'relation\(around:[^)]*\)\["landuse"', q))
    emit("QUERY.CHECK", req=["REQ-0007"],
         detail={"has_way_landuse": has_way, "has_relation_landuse": has_rel})


def prove_assemble(args, result):
    el = args.get("el") or {}
    members = el.get("members") or []
    geoms = []
    for m in members:
        if m.get("type") != "way":
            continue
        role = (m.get("role") or "").lower()
        if role == "inner":
            continue
        geom = m.get("geometry") or []
        if len(geom) >= 2:
            geoms.append(geom)
    if not geoms:
        return
    closed = []
    for g in geoms:
        if len(g) < 4:
            closed.append(False)
            continue
        try:
            same = (
                abs(float(g[0]["lon"]) - float(g[-1]["lon"])) < 1e-12
                and abs(float(g[0]["lat"]) - float(g[-1]["lat"])) < 1e-12
            )
        except Exception:
            same = False
        closed.append(bool(same))
    if not all(closed):
        return
    returned = len(result or [])
    count = len(geoms)
    emit("RELATION.ASSEMBLED", req=["REQ-0005"],
         detail={
             "ring_count": int(count),
             "returned_count": int(returned),
             "truncated": bool(returned < count),
         })


def prove_coverage(args, result):
    coords = args.get("coords")
    if coords is None:
        return
    try:
        if len(coords) != 2:
            return
    except Exception:
        return
    try:
        crs = args.get("crs")
        site_xy = args.get("site_xy")
        radius = float(args.get("radius_m"))
        pts = _xy_rel(coords, crs, site_xy)
        exact = _segment_length_inside_circle(pts[0], pts[1], radius)
        reported = float(result)
        emit("WATER.COVERAGE", req=["REQ-0001"],
             detail={
                 "segments": 1,
                 "reported_m": round(reported, 3),
                 "exact_m": round(exact, 3),
                 "abs_diff_m": round(abs(reported - exact), 3),
             })
    except Exception:
        return


def prove_coast_distance(args, result):
    coast = args.get("coast") or []
    points = args.get("points") or []
    if not coast or not points:
        return
    try:
        maxv = max(len(line) for line in coast)
    except Exception:
        return
    if maxv > 2:
        return
    try:
        # Для разреженного синтетического отрезка; не тащим сюда линии через дату.
        for line in coast:
            if len(line) < 2:
                continue
            lons = [float(c[0]) for c in line]
            lats = [float(c[1]) for c in line]
            if max(lons) - min(lons) > 1.0 or max(lats) - min(lats) > 1.0:
                return
        exact = None
        for line in coast:
            for pt in points:
                d = _dist_point_to_polyline_local(pt, line)
                if exact is None or d < exact:
                    exact = d
        if exact is None or result is None:
            return
        reported = float(result)
        emit("COAST.DIST", req=["REQ-0003"],
             detail={
                 "max_vertices": int(maxv),
                 "reported_m": round(reported, 3),
                 "exact_m": round(exact, 3),
                 "abs_diff_m": round(abs(reported - exact), 3),
             })
    except Exception:
        return


def prove_clip_runs(args, result):
    pts = args.get("pts")
    if pts is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        if len(arr) != 3:
            return
        limit = float(args.get("limit_m"))
    except Exception:
        return
    intersects = False
    for a, b in zip(arr[:-1], arr[1:]):
        if _seg_distance_origin(a, b) <= limit + 1e-9:
            intersects = True
            break
    empty = len(result or []) == 0
    emit("CLIP.RUNS", req=["REQ-0002"],
         detail={
             "segments": int(len(arr) - 1),
             "empty": bool(empty),
             "intersects": bool(intersects),
         })


def prove_clip_coast(args, result):
    payload = args.get("payload") or {}
    elements = payload.get("elements") or []
    if len(elements) != 1:
        return
    geom = elements[0].get("geometry") or []
    if len(geom) < 2:
        return
    try:
        lat = float(args.get("lat"))
        lon = float(args.get("lon"))
        max_m = float(args.get("max_m", 9000.0))
        line = [(g.get("lon"), g.get("lat")) for g in geom if g.get("lon") is not None]
        if len(line) < 2:
            return
        lons = [float(c[0]) for c in line]
        lats = [float(c[1]) for c in line]
        if max(lons) - min(lons) > 1.0 or max(lats) - min(lats) > 1.0:
            return
        near = _dist_point_to_polyline_local((lon, lat), line)
        kept = len(((result or {}).get("elements") or []))
        emit("CLIP.COAST", req=["REQ-0004"],
             detail={
                 "line_vertices": int(len(line)),
                 "near_m": round(near, 3),
                 "kept_count": int(kept),
                 "dropped_near": bool(near <= max_m and kept == 0),
             })
    except Exception:
        return


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    width = float(result.get("width_m") or 0.0)
    capped = int(result.get("capped_sides") or 0)
    ci = result.get("closure_index")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")
    enc = result.get("enclosure")
    double_cap_bad = bool(capped >= 2 and not (reason == "flat_valley" and ci is None))
    cap_conf_bad = bool(capped > 0 and conf != "low")
    width_cap_bad = bool(result.get("width_capped") and width < 3000.0 - 1e-6)
    low_enc_conf_bad = bool(enc is not None and float(enc) < 0.05 and conf != "low")
    closure_pair_bad = bool(ci is not None and conf is None)
    emit("WATER.MOUTH", req=["REQ-0008"],
         detail={
             "width_m": round(width, 3),
             "capped_sides": capped,
             "width_capped": bool(result.get("width_capped")),
             "closure_reason": reason,
             "closure_confidence": conf,
             "enclosure": None if enc is None else float(enc),
             "double_cap_bad": double_cap_bad,
             "cap_conf_bad": cap_conf_bad,
             "width_cap_bad": width_cap_bad,
             "low_enc_conf_bad": low_enc_conf_bad,
             "closure_pair_bad": closure_pair_bad,
         })


def prove_measure_feature(args, result):
    if result is None:
        return
    feature = args.get("feature")
    geom = getattr(result, "geom", None)
    in_m = getattr(result, "in_mountain", None)
    out_m = getattr(result, "out_mountain", None)
    bend = getattr(result, "bend", None)
    loop = getattr(result, "loop", None)
    flow_chosen = getattr(result, "flow_chosen", None)
    mouth = getattr(result, "water_mouth", None)

    area_river_fields_present = bool(
        geom == "area"
        and any(v is not None for v in (in_m, out_m, bend, loop, flow_chosen, mouth))
    )

    length_2km = getattr(result, "length_2km_m", None)
    visible = getattr(result, "visible", None)
    outside_entry_bad = bool(
        geom == "line"
        and visible is not False
        and length_2km is not None
        and float(length_2km) <= 1e-9
        and (in_m is not None or out_m is not None)
    )

    # Труба — свойство линейного русла (hidden_share >= 0.8). У площадных контуров
    # водоёма полей трубы нет по смыслу: это вода, а не труба.
    share = getattr(result, "hidden_share", None)
    hidden_contract_bad = False
    if geom == "line" and share is not None:
        if float(share) >= 0.8:
            hidden_contract_bad = bool(
                getattr(result, "kind", None) != "culvert"
                or getattr(result, "visible", None) is not False
            )
        else:
            hidden_contract_bad = bool(getattr(result, "kind", None) == "culvert")

    loop_contract_bad = False
    bend_kind = getattr(result, "bend_kind", None)
    if loop is not None:
        try:
            ratio = float(loop.get("ratio"))
            turn = float(loop.get("turn_deg"))
            area_k = float(loop.get("area_k"))
            loop_contract_bad = bool(
                ratio < 3.0 - 1e-6
                or turn < 180.0 - 1e-6
                or area_k < 0.05 - 1e-6
                or bend_kind != "loop"
            )
        except Exception:
            loop_contract_bad = True
    elif bend_kind == "loop":
        loop_contract_bad = True

    site_inside_hole_bad = False
    area_hole_mismatch = False
    if geom == "area":
        try:
            site_xy = args.get("site_xy")
            crs = args.get("crs")
            coords = getattr(feature, "coords", None) or []
            holes = getattr(feature, "holes", None) or []
            outer_xy = _xy_rel(coords, crs, site_xy)
            hole_xys = [_xy_rel(h, crs, site_xy) for h in holes]
            if hole_xys and getattr(result, "site_inside", None) is True:
                for h in hole_xys:
                    if len(h) >= 3 and _point_in_ring(0.0, 0.0, h):
                        site_inside_hole_bad = True
                        break
            got_area = getattr(result, "area_m2", None)
            if got_area is not None and len(outer_xy) >= 3:
                expected = max(0.0, _poly_area(outer_xy) - sum(_poly_area(h) for h in hole_xys))
                tol = max(5.0, 0.01 * expected)
                if abs(float(got_area) - expected) > tol:
                    area_hole_mismatch = True
        except Exception:
            pass

    flow_pair_bad = bool(
        flow_chosen is not None and getattr(result, "flow_confidence", None) is None
    )

    # Правило 2 (tidal=yes, без явного направления): flow_rule=2, направление по OSM.
    # I-07b осознанно понижает уверенность до low, когда вход и выход совпали в горе
    # (петля / короткий кусок / касательная), а при «вне круга выборки» направление
    # и уверенность не пишутся вовсе. Проверка обязана учитывать это не как ошибку.
    tidal_rule_bad = False
    try:
        tags = getattr(feature, "tags", {}) or {}
        direction = str(tags.get("direction") or "").lower()
        explicit = direction in {"up", "down", "forward", "backward"} or bool(tags.get("oneway"))
        tidal_tag = str(tags.get("tidal") or "").lower() == "yes"
        if (
            tidal_tag
            and not explicit
            and getattr(result, "tidal", None) is True
            and getattr(result, "kind", None) in {"river", "stream"}
        ):
            rule = getattr(result, "flow_rule", None)
            conf = getattr(result, "flow_confidence", None)
            chosen = getattr(result, "flow_chosen", None)
            reason = getattr(result, "same_mountain_reason", None)
            if rule != 2:
                tidal_rule_bad = True
            elif reason == "вне круга выборки":
                tidal_rule_bad = bool(conf is not None or chosen is not None)
            elif reason:
                tidal_rule_bad = bool(conf != "low" or chosen != "downstream_toward_end")
            else:
                tidal_rule_bad = bool(conf != "medium" or chosen != "downstream_toward_end")
    except Exception:
        pass

    emit("WATER.METRIC",
         req=["REQ-0006", "REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012", "REQ-0017"],
         detail={
             "geom": geom,
             "kind": getattr(result, "kind", None),
             "hidden_share_present": bool(share is not None),
             "area_river_fields_present": area_river_fields_present,
             "outside_entry_bad": outside_entry_bad,
             "hidden_contract_bad": hidden_contract_bad,
             "loop_contract_bad": loop_contract_bad,
             "site_inside_hole_bad": site_inside_hole_bad,
             "area_hole_mismatch": area_hole_mismatch,
             "flow_pair_bad": flow_pair_bad,
             "tidal_rule_bad": tidal_rule_bad,
         })


def prove_loop_confidence(args, result):
    try:
        ratio = float(args.get("ratio"))
        turn = float(args.get("turn_deg"))
        area_k = float(args.get("area_k"))
        worst = min(ratio / 3.0 - 1.0, turn / 180.0 - 1.0, area_k / 0.05 - 1.0)
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        actual = result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else None
        emit("LOOP.CONF", req=["REQ-0012"],
             detail={
                 "worst": round(float(worst), 6),
                 "expected": expected,
                 "actual": actual,
                 "conf_mismatch": bool(actual != expected),
             })
    except Exception:
        return


def prove_kind_of(args, result):
    tags = args.get("tags") or {}
    probe = tags.get("_probe") if isinstance(tags, dict) else None
    if not probe:
        return
    emit("WATER.KIND", req=["REQ-0013"],
         detail={"probe": str(probe), "result": str(result)})


def prove_geom_of(args, result):
    tags = args.get("tags") or {}
    probe = tags.get("_probe") if isinstance(tags, dict) else None
    if not probe:
        return
    emit("WATER.GEOM", req=["REQ-0013"],
         detail={"probe": str(probe), "result": str(result)})


def prove_model_facing(args, result):
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    expected = None
    try:
        seen = [
            s for s in sectors
            if isinstance(((s.get("rings") or [None, None, None])[2] or {}).get("max_rel_elev_m"), (int, float))
        ]
        if seen:
            from geosite import geo as geo_mod

            best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
            idx = geo_mod.MOUNTAINS.index(best["mountain"])
            expected = float(geo_mod.normalize_deg(idx * 15.0 + 180.0))
        actual = result[0] if isinstance(result, (tuple, list)) and len(result) > 0 else None
        if expected is None or actual is None:
            matches = expected is None and actual is None
        else:
            diff = abs(((float(actual) - expected + 180.0) % 360.0) - 180.0)
            matches = bool(diff < 1e-6)
        why = result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else None
        emit("MODEL.FACING", req=["REQ-0014"],
             detail={
                 "expected": expected,
                 "actual": None if actual is None else float(actual),
                 "matches": matches,
                 "why": None if why is None else str(why),
             })
    except Exception:
        return


def prove_truncated(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict) or "_probe" not in payload:
        return
    emit("TRUNCATED", req=["REQ-0015"],
         detail={"probe": str(payload.get("_probe")), "result": bool(result)})


def prove_merge_payloads(args, result):
    elements = (result or {}).get("elements") or []
    emit("MERGE.PAYLOAD", req=["REQ-0015"],
         detail={
             "unique_count": int(len(elements)),
             "has_remark": bool((result or {}).get("remark")),
         })


def prove_fetch_raw(args, result):
    if not isinstance(result, dict):
        return
    elements = result.get("elements") or []
    marker = False
    for el in elements:
        try:
            if int(el.get("id") or 0) == 770002:
                marker = True
                break
        except Exception:
            continue
    if not marker:
        return
    emit("FETCH.RAW", req=["REQ-0016"],
         detail={
             "marker_scenario": True,
             "has_remark": bool(result.get("remark")),
         })


PROVE = {
    "geosite.water:_query": prove_query,
    "geosite.water:_assemble_relation": prove_assemble,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_coast_distance_m": prove_coast_distance,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.water:clip_coast": prove_clip_coast,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_kind_of": prove_kind_of,
    "geosite.water:_geom_of": prove_geom_of,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.water:truncated": prove_truncated,
    "geosite.water:merge_payloads": prove_merge_payloads,
    "geosite.water:fetch_raw": prove_fetch_raw,
}
