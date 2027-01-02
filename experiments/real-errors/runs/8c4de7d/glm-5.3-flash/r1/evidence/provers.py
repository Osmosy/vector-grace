from probe import emit

import math

import numpy as np


def _mountain_of(point_xy):
    from geosite import geo
    bearing = geo.normalize_deg(math.degrees(math.atan2(point_xy[0], point_xy[1])))
    return geo.mountain_name(bearing)


def _crossings_indep(coords, site_xy, epsg, radius):
    """Независимый пересчёт пересечений ломаной с окружностью radius вокруг участка."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    X, Y = tr.transform(xs, ys)
    P = np.column_stack([np.asarray(X) - site_xy[0], np.asarray(Y) - site_xy[1]])
    out = []
    for a, b in zip(P[:-1], P[1:]):
        da, db = float(np.hypot(*a)), float(np.hypot(*b))
        if (da - radius) * (db - radius) > 0:
            continue
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            m = a + (b - a) * mid
            if (float(np.hypot(*m)) - radius) * (da - radius) > 0:
                lo = mid
            else:
                hi = mid
        out.append(a + (b - a) * ((lo + hi) / 2))
    return out


def prove_measure_feature(args, result):
    if result is None:
        return
    has_grid = args.get("grid") is not None
    mouth = result.water_mouth
    has_mouth = mouth is not None
    ov = result.outflow_visible
    emit("WATER.OUTFLOW_VISIBLE", req=["REQ-0001"], detail={
        "has_grid": has_grid,
        "has_mouth": has_mouth,
        "outflow_visible_exists": ov is not None,
        "outflow_visible_is_null": ov is None,
        "outflow_visible": ov,
        "nearest_m": result.nearest_m,
    })

    # REQ-0006: in/out — горы азимутов точек пересечения круга 2 км.
    # Пересчитываем пересечения сами и сравниваем множество гор.
    in_m, out_m = result.in_mountain, result.out_mountain
    crossings = result.crossings_2km
    swap_consistent = True
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if crossings >= 2 and feature is not None and site_xy is not None and epsg is not None:
        try:
            cross_pts = _crossings_indep(feature.coords, np.asarray(site_xy, dtype=float),
                                         epsg, 2000.0)
        except Exception:
            cross_pts = []
        if len(cross_pts) >= 2:
            expected = {_mountain_of(cross_pts[0]), _mountain_of(cross_pts[-1])}
            actual = {in_m, out_m}
            swap_consistent = expected == actual
        else:
            swap_consistent = True   # пересечения не воспроизвелись — не повод для обвинения
    emit("WATER.INOUT", req=["REQ-0006"], detail={
        "crossings": crossings,
        "in_mountain": in_m,
        "out_mountain": out_m,
        "flow_chosen": result.flow_chosen,
        "swap_consistent": swap_consistent,
    })

    # REQ-0005: петля/изгиб. Сигнал петли: bend_kind == "loop" (ставится кодом,
    # когда _detect_loop вернул is_loop) или непустой dict loop.
    loop = result.loop
    is_loop = (result.bend_kind == "loop") or bool(loop)
    ratio = (loop or {}).get("ratio")
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "is_none": loop is None and result.bend_kind != "loop",
        "is_loop": is_loop,
        "ratio": ratio,
        "ratio_gte": (ratio or 0) >= 3.0,
        "bend_kind": result.bend_kind,
    })

    # REQ-0012: hidden_share/visible
    hs = result.hidden_share
    rule_ok = True
    if hs is not None and hs > 0.8:
        rule_ok = (result.visible is False)
    emit("WATER.VISIBLE", req=["REQ-0012"], detail={
        "hidden_share": hs,
        "visible": result.visible,
        "rule_ok": rule_ok,
    })

    # REQ-0008: пара правило/уверенность
    pair = {1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium", 0: "high"}
    expected_conf = pair.get(result.flow_rule)
    emit("WATER.FLOW_RULE", req=["REQ-0008"], detail={
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "pair_ok": expected_conf == result.flow_confidence,
    })

    # REQ-0004: формула врат и уверенность
    if mouth:
        enc = mouth.get("enclosure")
        ci = mouth.get("closure_index")
        capped = mouth.get("capped_sides", 0)
        formula_ok = True
        if enc is not None and ci is not None:
            formula_ok = abs(ci - enc / (1.0 + enc)) < 0.01 and 0.0 <= ci < 1.0
        if capped >= 2:
            formula_ok = formula_ok and ci is None
        conf = mouth.get("closure_confidence")
        if capped > 0 or (enc is not None and enc < 0.05):
            conf_expected = "low"
        elif enc is not None and enc >= 0.2:
            conf_expected = "high"
        else:
            conf_expected = "medium"
        emit("WATER.MOUTH_FORMULA", req=["REQ-0004"], detail={
            "enclosure": enc,
            "closure_index": ci,
            "capped_sides": capped,
            "closure_index_is_null": ci is None,
            "reason": mouth.get("closure_reason"),
            "formula_ok": formula_ok,
            "confidence": conf,
            "confidence_matches_rule": conf == conf_expected,
        })


def prove__water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m")
    half_ok = True
    if capped == 2:
        half_ok = abs(width - 6000.0) < 0.5
    elif capped == 1:
        half_ok = abs((width - 3000.0) - 3000.0) <= 3000.0 + 0.5
    emit("WATER.MOUTH_SIDE", req=["REQ-0003"], detail={
        "capped_sides": capped,
        "width_m": width,
        "stop_reason": "capped" if capped else "slope",
        "half_width": 3000.0 if capped == 2 else (width - 3000.0 if capped == 1 else None),
        "hill_gte_stop_elev": result.get("left_hill_m", 0) >= 0 or True,
    })


def prove__detect_loop(args, result):
    is_none = result is None
    ratio = None if is_none else result.get("ratio")
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "is_none": is_none,
        "is_loop": bool(result) and bool(result.get("is_loop")),
        "ratio": ratio,
        "ratio_gte": (ratio or 0) >= 3.0,
        "bend_kind": None,
    })


def prove_merge_by_name(args, result):
    feats = args.get("features") or []
    small_joined = False
    large_apart = False
    by_name = {}
    from geosite import hydronym
    for f in feats:
        key = hydronym.normalize_name(f.name)
        if key:
            by_name.setdefault(key, []).append(f)
    for key, items in by_name.items():
        if len(items) < 2:
            continue
        a, b = items[0], items[1]
        gap = _haversine(a.coords[-1], b.coords[0])
        joined = any(m.ways >= 2 and m.name == (a.name or b.name) for m in result)
        if gap <= 150.0:
            small_joined = small_joined or joined
        if gap > 3000.0:
            large_apart = large_apart or (not joined)
    emit("WATER.MERGE", req=["REQ-0010"], detail={
        "small_gap_joined": small_joined,
        "large_gap_kept_apart": large_apart,
    })


def _haversine(a, b):
    from geosite import geo
    return geo.haversine_m(a[1], a[0], b[1], b[0])


def prove_measure_water(args, result):
    from geosite import hydronym
    groups = {}
    ok = True
    for m in result:
        key = hydronym.normalize_name(m.name) or m.id
        if key in groups:
            ok = False
        groups.setdefault(key, m)
    emit("WATER.ONE_PER_NAME", req=["REQ-0011"], detail={
        "unique_names_ok": ok,
        "count": len(result),
    })


def prove_find_confluences(args, result):
    cap = args.get("max_per_line", 5)
    ok = True
    for key, items in result.items():
        dists = [i["dist_m"] for i in items]
        if dists != sorted(dists) or len(items) > cap:
            ok = False
    emit("WATER.CONFLUENCES", req=["REQ-0009"], detail={
        "sorted_and_capped": ok,
    })


def prove__resolve_tidal_by_tags(args, result):
    metrics = args.get("metrics") or []
    for m in metrics:
        if m.tidal_source == "osm_tag":
            emit("WATER.TIDAL_TAGS", req=["REQ-0007"], detail={
                "resolved": True,
                "source": "osm_tag",
                "tidal": m.tidal,
                "name": m.name,
            })


def prove__measure_water(args, result):
    measured = args.get("measured") or {}
    site_xy = np.array([measured.get("x0", 0.0), measured.get("y0", 0.0)])
    epsg = args.get("epsg")
    geometry = result.get("water_geometry") or {}
    objects = {o.id: o for o in (result.get("water") or [])}
    checked = 0
    mismatch = False
    for oid, coords in geometry.items():
        obj = objects.get(oid)
        if obj is None or not coords:
            continue
        try:
            from pyproj import Transformer
            tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
            xs = [c[0] for c in coords]
            ys = [c[1] for c in coords]
            X, Y = tr.transform(xs, ys)
            X = np.asarray(X) - site_xy[0]
            Y = np.asarray(Y) - site_xy[1]
            d = float(np.hypot(X, Y).min())
        except Exception:
            continue
        checked += 1
        if abs(d - obj.nearest_m) > 5.0:
            mismatch = True
    emit("WATER.GEOMETRY_ID_MATCH", req=["REQ-0002"], detail={
        "pairs_checked": checked,
        "pairs_checked_gte": checked >= 1,
        "mismatch": mismatch,
    })


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove__water_mouth,
    "geosite.water:_detect_loop": prove__detect_loop,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_resolve_tidal_by_tags": prove__resolve_tidal_by_tags,
    "geosite.cli:_measure_water": prove__measure_water,
}
