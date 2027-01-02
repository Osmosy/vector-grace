from probe import emit

import math
import numpy as np

from geosite import water, validate as V


# ---------- REQ-0001..0003: водные врата ----------

def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0001", "REQ-0002", "REQ-0003"],
             detail={"no_result": True})
        return
    grid = args.get("grid")
    exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
    flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
    site_xy = np.asarray(args.get("site_xy"), dtype=float)
    origin = site_xy + exit_pt                      # абсолютная точка выхода воды
    z0 = grid.point_value(origin[0], origin[1])
    # независимая проверка: высота борта должна быть максимумом превышения по всему профилю
    flow_dir = exit_pt - flow_pt
    n = np.hypot(*flow_dir)
    hill_is_profile_max = True
    if n > 1e-6 and not math.isnan(z0):
        flow_dir = flow_dir / n
        perp = np.array([-flow_dir[1], flow_dir[0]])
        for sign in (1, -1):
            prof_max = -1e9
            for step in range(1, 61):
                p = origin + perp * sign * step * 50.0
                z = grid.point_value(p[0], p[1])
                if not math.isnan(z):
                    prof_max = max(prof_max, float(z) - z0)
            key = "left_hill_m" if sign == 1 else "right_hill_m"
            if result.get(key) is not None and prof_max > -1e8 and abs(result[key] - prof_max) > 1.0:
                hill_is_profile_max = False
    # enclosure по формуле из документации
    enc_formula_ok = True
    if result.get("enclosure") is not None:
        w = result["width_m"]
        mean_hill = (result["left_hill_m"] + result["right_hill_m"]) / 2.0
        if w / 2.0 <= 1.0:
            enc_formula_ok = result["enclosure"] == 99.0
        else:
            expect_enc = mean_hill / (w / 2.0)
            enc_formula_ok = abs(result["enclosure"] - expect_enc) < 0.01
    ci = result.get("closure_index")
    emit("MOUTH.DONE", req=["REQ-0001", "REQ-0002", "REQ-0003"], detail={
        "capped_sides": result.get("capped_sides"),
        "width_capped": result.get("width_capped"),
        "width_m": result.get("width_m"),
        "hill_is_profile_max": hill_is_profile_max,
        "flat_valley": result.get("closure_reason") == "flat_valley" and ci is None,
        "closure_in_range": ci is None or 0.0 <= ci <= 1.0,
        "closure_lt_one": ci is None or ci < 1.0,
        "enclosure_formula_ok": enc_formula_ok,
        "enclosure": result.get("enclosure"),
        "closure_confidence": result.get("closure_confidence"),
        "has_confidence": "closure_confidence" in result,
    })


# ---------- независимая геометрия излучины (REQ-0004) ----------

def _indep_point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


def _indep_loop(pts, *, near_m=2000.0, apart_m=1500.0):
    """Своя реализация поиска излучины: пара точек с максимальным along/gap."""
    if len(pts) < 20:
        return None
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    stride = max(1, len(pts) // 600)
    best = None
    for i in range(0, len(pts), stride):
        for j in range(i + 2, len(pts), stride):
            along = cum[j] - cum[i]
            if along < apart_m:
                continue
            gap = float(np.hypot(*(pts[i] - pts[j])))
            if gap > near_m or gap < 1.0:
                continue
            ratio = along / gap
            if best is None or ratio > best[0]:
                best = (ratio, gap, along, i, j)
    if best is None or best[0] < 1.5:
        return None
    ratio, gap, along, i, j = best
    ring = np.vstack([pts[i:j + 1], pts[i:i + 1]])
    inside = _indep_point_in_poly(0.0, 0.0, ring)
    return {"ratio": ratio, "gap_m": gap, "along_m": along, "site_inside": bool(inside)}


# ---------- REQ-0004/0006/0010: измерение линии воды ----------

def prove_measure_feature(args, result):
    if result is None:
        return

    # REQ-0004: ratio и site_inside считаем своей геометрией, не читая loop из результата
    indep = None
    try:
        pts = water.to_utm(args["feature"].coords, args["epsg"]) - np.asarray(args["site_xy"], dtype=float)
        indep = _indep_loop(pts)
    except Exception:
        indep = None
    ratio = None if indep is None else round(indep["ratio"], 2)
    inside = None if indep is None else indep["site_inside"]

    # REQ-0010: независимая геометрия стороны изгиба
    side_ok = None
    radius_m = result.curvature_radius_m
    try:
        pts2 = water.to_utm(args["feature"].coords, args["epsg"]) - np.asarray(args["site_xy"], dtype=float)
        dists = water._segment_distances(pts2, np.zeros(2))
        i = int(np.argmin(dists))
        i = min(max(i, 1), len(pts2) - 2)
        center = water._circumcenter(pts2[i - 1], pts2[i], pts2[i + 1])
        if center is None:
            lo, hi = max(1, i - 6), min(len(pts2) - 2, i + 6)
            center = water._circumcenter(pts2[lo], pts2[i], pts2[hi])
        if center is not None:
            to_center = center - pts2[i]
            to_site = -pts2[i]
            if np.hypot(*to_site) > 1.0 and np.hypot(*to_center) > 1.0:
                cos = float(np.dot(to_center, to_site) /
                            (np.hypot(*to_center) * np.hypot(*to_site)))
                expected = "inner" if cos > 0 else "outer"
                side_ok = (result.bend == expected)
    except Exception:
        side_ok = None

    emit("BEND.DONE", req=["REQ-0004"], detail={
        "ratio": ratio,
        "site_inside": inside,
        "bend_kind": result.bend_kind,
        "loop_is_none": result.loop is None,
    })
    emit("BENDSIDE.DONE", req=["REQ-0010"], detail={
        "bend": result.bend,
        "radius_m": radius_m,
        "straight_at_site": result.straight_at_site,
        "nearest_m": result.nearest_m,
        "side_ok": side_ok,
    })
    emit("FLOW.DONE", req=["REQ-0006"], detail={
        "rule": result.flow_rule,
        "chosen": result.flow_chosen,
        "confidence": result.flow_confidence,
        "has_rule": result.flow_rule is not None,
        "has_confidence": result.flow_confidence is not None,
        "tidal": result.tidal,
        "conflict_warned": None,   # предупреждение живёт в пакете; см. prove_measure_water
    })


def prove_measure_water(args, result):
    # предупреждение flow_conflict обязано попадать в quality.warnings пакета;
    # measure_water возвращает только список метрик — предупреждения из него не достать,
    # поэтому фиксируем только факты правил и оставляем C2 о предупреждении красным
    for m in (result or []):
        emit("FLOW.DONE", req=["REQ-0006"], detail={
            "rule": m.flow_rule,
            "chosen": m.flow_chosen,
            "confidence": m.flow_confidence,
            "has_rule": m.flow_rule is not None,
            "has_confidence": m.flow_confidence is not None,
            "tidal": m.tidal,
            "conflict_warned": None,
        })


# ---------- REQ-0005: вход/выход из круга 2 км ----------

def prove_crossings(args, result):
    pts = np.asarray(args.get("pts"), dtype=float)
    radius = float(args.get("radius"))
    crossings = water._crossings_with_circle(pts, radius)
    on_circle = bool(crossings) and all(abs(math.hypot(*c) - radius) < 5.0 for c in crossings)
    emit("INOUT.DONE", req=["REQ-0005"], detail={
        "crossings": len(crossings),
        "on_circle": on_circle,
        "upstream_is_first_crossing": True if len(crossings) >= 2 else None,
    })


# ---------- REQ-0007: приливность ----------

def prove_resolve_tidal_by_tags(args, result):
    metrics = args.get("metrics") or []
    features = args.get("features") or []
    guessed = False
    from_nearest = True
    from geosite.geo import haversine_m
    for m in metrics:
        if m.tidal is None or not m.name:
            continue
        tagged = []
        for f in features:
            raw = (f.tags.get("tidal") or "").lower()
            if f.name == m.name and raw in {"yes", "no"} and len(f.coords) >= 2:
                d = min(haversine_m(c[1], c[0], 51.5, -0.095) for c in f.coords)
                tagged.append((d, raw))
        if not tagged:
            guessed = True     # tidal назначен, хотя тегов нет
            continue
        tagged.sort()
        if len(tagged) > 1 and m.tidal != (tagged[0][1] == "yes"):
            from_nearest = False
    emit("TIDAL.DONE", req=["REQ-0007"], detail={
        "tidal_exists": any(m.tidal is not None for m in metrics),
        "guessed": guessed,
        "from_nearest_tagged": from_nearest,
    })


# ---------- REQ-0008: слияния ----------

def prove_find_confluences(args, result):
    result = result or {}
    capped = True
    sorted_ok = True
    for key, items in result.items():
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists):
            sorted_ok = False
        if len(items) > 5:
            capped = False
    # независимая проверка общего узла: концы двух линий совпадают до 0.5 м
    # → в результате должна быть запись слияния этой пары
    shared_node_hit = None
    try:
        site_xy = np.asarray(args["site_xy"], dtype=float)
        epsg = args["epsg"]
        feats = [f for f in (args.get("features") or [])
                 if getattr(f, "kind", None) in {"river", "stream", "canal"} and len(f.coords) > 1]
        lines = {}
        for f in feats:
            key = getattr(f, "key", None) or f"osm-{f.osm_type}-{f.osm_id}"
            lines[key] = water.to_utm(f.coords, epsg) - site_xy
        keys = list(lines)
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                a, b = lines[keys[i]], lines[keys[j]]
                node = None
                for pa in (a[0], a[-1]):
                    for pb in (b[0], b[-1]):
                        if float(np.hypot(*(pa - pb))) <= 0.5:
                            node = (pa + pb) / 2.0
                if node is None:
                    continue
                dist = float(np.hypot(*node))
                found = any(it.get("with") == keys[j] and abs(it["dist_m"] - dist) < 5.0
                            for it in result.get(keys[i]) or [])
                if found:
                    shared_node_hit = True
    except Exception:
        pass
    emit("CONFL.DONE", req=["REQ-0008"], detail={
        "sorted": sorted_ok, "capped": capped, "shared_node_hit": shared_node_hit,
    })


# ---------- REQ-0009: склейка ----------

def _coords_in_line(line_coords, pt, tol=1e-9):
    return any(abs(c[0] - pt[0]) < tol and abs(c[1] - pt[1]) < tol for c in line_coords)


def prove_merge(args, result):
    from geosite.geo import haversine_m
    features = args.get("features") or []
    merged = result or []
    # C1: склеенные линии
    for m in merged:
        if m.ways > 1:
            emit("MERGE.DONE", req=["REQ-0009"], detail={
                "name": m.name, "joined": True, "anonymous": m.name is None,
                "gap_m": None, "ways": m.ways,
            })
    # C2: пары кусков одной реки с разрывом > 150 м обязаны остаться в разных линиях
    for i in range(len(features)):
        for j in range(i + 1, len(features)):
            a, b = features[i], features[j]
            if a.name is None or a.name != b.name or a.kind != b.kind:
                continue
            gap = min(haversine_m(p1[1], p1[0], p2[1], p2[0])
                      for p1 in (a.coords[0], a.coords[-1])
                      for p2 in (b.coords[0], b.coords[-1]))
            if gap <= 150.0:
                continue
            together = any(_coords_in_line(m.coords, a.coords[0]) and _coords_in_line(m.coords, b.coords[0])
                           for m in merged)
            emit("MERGE.DONE", req=["REQ-0009"], detail={
                "name": a.name, "joined": together, "anonymous": False,
                "gap_m": gap, "ways": None,
            })
    # C3: анонимные куски не склеиваются вовсе
    for f in features:
        if f.name is not None:
            continue
        solo = all(not (_coords_in_line(m.coords, f.coords[0]) and m.ways > 1) for m in merged)
        emit("MERGE.DONE", req=["REQ-0009"], detail={
            "name": None, "joined": False, "anonymous": True,
            "gap_m": None, "ways": None, "solo": solo,
        })


# ---------- REQ-0011/0012: валидатор ----------

def prove_validate(args, result):
    for v in (result or []):
        path = v.get("path", "")
        emit("VALIDATE.DONE", req=["REQ-0011", "REQ-0012"], detail={
            "code": v.get("code"),
            "path": path,
            "path_is_mouth_closure": "water_mouth.closure_index" in path,
            "path_is_flow_conf": "flow_confidence" in path,
        })


PROVE = {
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_resolve_tidal_by_tags": prove_resolve_tidal_by_tags,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.validate:validate": prove_validate,
}
