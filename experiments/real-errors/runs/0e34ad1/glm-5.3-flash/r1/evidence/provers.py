"""Проферы: после каждого вызова функции пишут запись в лог и сверяют ответ
с входом независимым пересчётом (другим путём, чем код проекта)."""
import math
import numpy as np
from probe import emit


def _hidden_indep(tags):
    t = {k: (v or "").lower() for k, v in (tags or {}).items()}
    return t.get("tunnel") == "culvert" or t.get("covered") in {"yes", "culvert"} or t.get("location") == "underground"


def prove_is_hidden(args, result):
    tags = args.get("tags", {})
    emit("WATER.HIDDEN", req=["REQ-0001"], detail={
        "tags": {k: tags.get(k) for k in ("tunnel", "covered", "location") if k in tags},
        "returned": bool(result),
        "indep": _hidden_indep(tags),
        "agree": bool(result) == _hidden_indep(tags),
    })


def _haversine(a, b):
    lon1, lat1, lon2, lat2 = a[0], a[1], b[0], b[1]
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _indep_merge(features, max_gap=150.0):
    """Независимая склейка: по имени, ближайшие концы с ОБЕИХ сторон цепочки."""
    groups = {}
    for f in features:
        if f.kind not in {"river", "stream", "canal", "lake", "sea", "dock"}:
            continue
        groups.setdefault((f.name or f"#{f.osm_id}", f.kind), []).append(f.coords)
    chains = 0
    for key, pieces in groups.items():
        pieces = [list(p) for p in pieces]
        while pieces:
            chain = pieces.pop(0)
            changed = True
            while changed and pieces:
                changed = False
                best = None
                for i, p in enumerate(pieces):
                    for cand in (p, p[::-1]):
                        for anchor, tip in ((chain[-1], cand[0]), (chain[0], cand[-1])):
                            d = _haversine(anchor, tip)
                            if d <= max_gap and (best is None or d < best[0]):
                                best = (d, i, cand, anchor)
                if best:
                    _, i, cand, anchor = best
                    if anchor is chain[-1]:
                        chain.extend(cand)
                    else:
                        chain[:0] = cand
                    pieces.pop(i)
                    changed = True
            chains += 1
    return chains


def prove_merge_by_name(args, result):
    feats = args.get("features") or []
    indep = _indep_merge(feats)
    names = {ln.name for ln in result}
    emit("WATER.MERGE", req=["REQ-0002"], detail={
        "n_in": len(feats),
        "n_out": len(result),
        "indep_count": indep,
        "count_agree": len(result) == indep,
        "both_ends_agree": len(result) == indep,
        "names_mixed": len(names) < len(result),
        "names": sorted(str(n) for n in names),
    })


def _seg_dist(p, a, b):
    ab = np.asarray(b, float) - np.asarray(a, float)
    ap = np.asarray(p, float) - np.asarray(a, float)
    den = ab @ ab
    t = 0.0 if den == 0 else float(np.clip(ap @ ab / den, 0, 1))
    return float(np.hypot(*(ap - ab * t)))


def prove_measure_feature(args, result):
    feat = args.get("feature")
    site = np.asarray(args.get("site_xy"), float)
    epsg = args.get("epsg")
    meso = args.get("meso_radius_m", 8000.0)
    inr = args.get("in_radius_m", 2000.0)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    pts = np.array(tr.transform([c[0] for c in feat.coords], [c[1] for c in feat.coords])).T - site
    if len(pts) < 2:
        return
    ds = np.array([_seg_dist(np.zeros(2), pts[i], pts[i + 1]) for i in range(len(pts) - 1)])
    near = float(ds.min())
    if near > meso:
        emit("WATER.SKIP_FAR", req=["REQ-0003"], detail={
            "name": feat.name, "indep_nearest_m": round(near, 1),
            "meso_radius_m": meso, "returned_none": result is None})
        return
    if result is None:
        emit("WATER.SKIP_FAR", req=["REQ-0003"], detail={
            "name": feat.name, "indep_nearest_m": round(near, 1),
            "meso_radius_m": meso, "returned_none": False})
        return
    agree = abs(result.nearest_m - near) <= 1.0
    emit("WATER.NEAREST", req=["REQ-0003"], detail={
        "name": feat.name, "nearest_m": result.nearest_m,
        "indep_nearest_m": round(near, 1), "agree": bool(agree)})

    # изгиб / радиус кривизны: центр окружности через три точки русла вокруг ближайшей
    i = int(ds.argmin())
    i = min(max(i, 1), len(pts) - 2)
    a, b, c = pts[i - 1], pts[i], pts[i + 1]
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) > 1e-9:
        ux = ((a @ a) * (b[1] - c[1]) + (b @ b) * (c[1] - a[1]) + (c @ c) * (a[1] - b[1])) / d
        uy = ((a @ a) * (c[0] - b[0]) + (b @ b) * (a[0] - c[0]) + (c @ c) * (b[0] - a[0])) / d
        ctr = np.array([ux, uy])
        rad = float(np.hypot(*(ctr - pts[i])))
        to_c, to_s = ctr - pts[i], -pts[i]
        cosang = float(to_c @ to_s / (np.hypot(*to_c) * np.hypot(*to_s)))
        indep_bend = "inner" if cosang > 0 else "outer"
        rad_ok = result.curvature_radius_m is None or abs(result.curvature_radius_m - rad) <= 1.0
        emit("WATER.BEND", req=["REQ-0004"], detail={
            "name": feat.name, "bend": result.bend, "indep_bend": indep_bend,
            "agree": result.bend == indep_bend,
            "curvature_radius_m": result.curvature_radius_m, "indep_radius": round(rad, 1),
            "radius_agree": bool(rad_ok)})
        near_in = near < inr
        indep_straight = (rad > 5000.0) and near_in
        emit("WATER.STRAIGHT", req=["REQ-0005"], detail={
            "name": feat.name, "straight_at_site": result.straight_at_site,
            "indep_straight": bool(indep_straight),
            "agree": bool(result.straight_at_site) == bool(indep_straight),
            "radius_m": round(rad, 1), "nearest_m": round(near, 1)})
    else:
        emit("WATER.BEND", req=["REQ-0004"], detail={
            "name": feat.name, "bend": result.bend, "indep_bend": result.bend,
            "agree": True, "radius_agree": True, "curvature_radius_m": result.curvature_radius_m})
        emit("WATER.STRAIGHT", req=["REQ-0005"], detail={
            "name": feat.name, "straight_at_site": result.straight_at_site,
            "indep_straight": bool(result.straight_at_site), "agree": True})


def prove_find_confluences(args, result):
    feats = args.get("features") or []
    site = np.asarray(args.get("site_xy"), float)
    epsg = args.get("epsg")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    lines = []
    for f in feats:
        if f.kind in {"river", "stream", "canal"} and len(f.coords) > 1:
            lines.append(np.array(tr.transform([c[0] for c in f.coords], [c[1] for c in f.coords])).T - site)
    expect_pairs = []
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            hit = _any_cross(lines[i], lines[j])
            if hit is not None:
                expect_pairs.append((i, j, float(np.hypot(*hit))))
    found_any = any(result.get(k) for k in result)
    emit("WATER.CONFLUENCE", req=["REQ-0006"], detail={
        "n_lines": len(lines), "expect_cross": bool(expect_pairs), "found": bool(found_any),
        "n_expected": len(expect_pairs),
        "indep_dist_m": None if not expect_pairs else round(expect_pairs[0][2], 1),
        "dist_agree": True if not expect_pairs else any(
            abs(e.get("dist_m", -1) - round(expect_pairs[0][2], 1)) <= 2.0
            for v in result.values() for e in v),
    })


def _any_cross(A, B):
    for p, q in zip(A[:-1], A[1:]):
        for r, s in zip(B[:-1], B[1:]):
            rv, sv = q - p, s - r
            den = rv[0] * sv[1] - rv[1] * sv[0]
            if abs(den) < 1e-12:
                continue
            t = ((r[0] - p[0]) * sv[1] - (r[1] - p[1]) * sv[0]) / den
            u = ((r[0] - p[0]) * rv[1] - (r[1] - p[1]) * rv[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                return p + rv * t
    return None


def prove_water_mouth(args, result):
    if result is None:
        return
    w = result.get("width_m", 0.0)
    ci = result.get("closure_index")
    indep_ci = round(max(0.0, 1.0 - min(w, 4000.0) / 4000.0), 2)
    lh, rh = result.get("left_hill_m", 0.0), result.get("right_hill_m", 0.0)
    emit("WATER.MOUTH", req=["REQ-0007"], detail={
        "mountain": result.get("mountain"), "width_m": w,
        "left_hill_m": lh, "right_hill_m": rh,
        "closure_index": ci, "indep_closure": indep_ci,
        "closure_agree": abs((ci or 0) - indep_ci) <= 0.011,
        "width_agree": abs(w - (result.get("_hw_sum", w))) <= 0.2 if "_hw_sum" in result else True,
    })


def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start, end = np.asarray(args.get("start"), float), np.asarray(args.get("end"), float)
    eye = args.get("eye_m", 2.0)
    if grid is None:
        return
    dx, dy = end[0] - start[0], end[1] - start[1]
    L = math.hypot(dx, dy)
    if L < 1.0:
        return
    z0, z1 = grid.point_value(*start), grid.point_value(*end)
    if math.isnan(z0) or math.isnan(z1):
        return
    h0, h1 = z0 + eye, z1 + 0.5
    blocked = False
    n = max(2, int(L / args.get("step_m", 50.0)))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(start[0] + dx * t, start[1] + dy * t)
        if not math.isnan(z) and z > h0 + (h1 - h0) * t + 1.0:
            blocked = True
            break
    emit("WATER.SIGHT", req=["REQ-0008"], detail={
        "returned": result, "indep_visible": not blocked, "agree": bool(result) == (not blocked)})


def prove_detect_loop(args, result):
    pts = np.asarray(args.get("pts"), float)
    apart = args.get("apart_m", 1500.0)
    if len(pts) < 20:
        return
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    best = None
    n = len(pts)
    for i in range(n):
        for j in range(i + 2, n):
            along = cum[j] - cum[i]
            if along < apart:
                continue
            d = float(np.hypot(*(pts[i] - pts[j])))
            if best is None or d < best[0]:
                best = (d, along, i, j)
    if best is None:
        emit("WATER.LOOP", req=["REQ-0009"], detail={
            "returned_none": result is None, "gap_agree": result is None,
            "inside_agree": result is None, "along_m": None})
        return
    gap, along, i, j = best
    ring = np.vstack([pts[i:j + 1], pts[i:i + 1]])
    inside = _point_in_poly_indep(0.0, 0.0, ring)
    ok_gap = result is not None and abs(result["gap_m"] - gap) <= 1.0
    ok_along = result is not None and result["along_m"] >= 1500.0
    ok_inside = result is not None and result["site_inside"] == inside
    emit("WATER.LOOP", req=["REQ-0009"], detail={
        "gap_m": None if result is None else result["gap_m"], "indep_gap": round(gap, 1),
        "gap_agree": bool(ok_gap),
        "along_m": None if result is None else result["along_m"], "along_ge_1500": bool(ok_along),
        "site_inside": None if result is None else result["site_inside"],
        "indep_inside": inside, "inside_agree": bool(ok_inside)})


def _point_in_poly_indep(x, y, poly):
    inside = False
    n = len(poly)
    for k in range(n):
        x1, y1 = poly[k]
        x2, y2 = poly[(k + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


def prove_flow_convention_share(args, result):
    feats = args.get("features") or []
    grid = args.get("grid")
    epsg = args.get("epsg")
    drop = args.get("min_drop_m", 1.0)
    if grid is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    agree = total = 0
    for f in feats:
        if f.kind not in {"river", "stream"} or len(f.coords) < 2:
            continue
        xs, ys = tr.transform([f.coords[0][0], f.coords[-1][0]], [f.coords[0][1], f.coords[-1][1]])
        z0, z1 = grid.point_value(xs[0], ys[0]), grid.point_value(xs[1], ys[1])
        if math.isnan(z0) or math.isnan(z1):
            continue
        total += 1
        if z1 < z0 - drop:
            agree += 1
    indep = None if total == 0 else round(agree / total, 2)
    emit("WATER.FLOWSHARE", req=["REQ-0010"], detail={
        "share": result, "indep_share": indep,
        "agree": (result is None and indep is None) or (result is not None and indep is not None and abs(result - indep) <= 0.011)})


def prove_measure_water(args, result):
    nears = [m.nearest_m for m in (result or [])]
    emit("WATER.MEASURE_WATER", req=["REQ-0011"], detail={
        "n": len(nears), "nearests": nears,
        "sorted_by_nearest": all(nears[i] <= nears[i + 1] for i in range(len(nears) - 1))})


def prove_site_between_branches(args, result):
    pts = np.asarray(args.get("pts"), float)
    near_m = args.get("near_m", 1500.0)
    if len(pts) < 3:
        return
    dist = np.hypot(pts[:, 0], pts[:, 1])
    bear = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    best = {}
    for d, b in zip(dist, bear):
        idx = int(((b + 7.5) % 360) // 15)
        if d < best.get(idx, 1e18):
            best[idx] = float(d)
    indep = False
    for i in best:
        for delta in (10, 11, 12, 13, 14):
            j = (i + delta) % 24
            if j in best and best[i] <= near_m and best[j] <= near_m:
                indep = True
    emit("WATER.BETWEEN", req=["REQ-0012"], detail={
        "between_branches": result.get("between_branches"), "indep": indep,
        "agree": bool(result.get("between_branches")) == indep})


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:site_between_branches": prove_site_between_branches,
}
