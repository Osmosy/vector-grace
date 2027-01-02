"""Профы: независимая сверка ответов geosite.water с документированными требованиями.

Каждая функция получает (args, result) после вызова названной функции и пишет записи
в лог через probe.emit. Пересчёты сделаны своими средствами (pyproj, своя геометрия),
не через пути проверяемого кода.
"""

from __future__ import annotations

import math

import numpy as np

from probe import emit

SAME_REASONS = {"петля", "короткий кусок", "касательная", "вне круга выборки"}
SITE_POSITIONS = {"inside", "outside_convex", "outside_concave"}
TIDAL_SOURCES = {"osm_tag", "known_limit", "coastline"}
FLOW_CONF = {0: "high", 1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium"}
# виды, у которых у ЛИНИИ русла течения нет по смыслу (measure_feature, правило 0)
NO_FLOW_KINDS = {"canal", "culvert", "lake", "sea", "dock"}


def _crs_target(crs):
    """EPSG-код или строка проекции — как пришло, без пересборки."""
    if isinstance(crs, str):
        return crs
    return f"EPSG:{int(crs)}"


def _to_xy(coords, crs, site_xy):
    """Градусы (lon, lat) -> метры относительно участка, своим трансформером."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", _crs_target(crs), always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    return np.column_stack([xs, ys]) - np.asarray(site_xy, dtype=float)


def _seg_dist(pts, p):
    """Расстояние от точки до ломаной: своя реализация."""
    best = None
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        denom = float(ab @ ab)
        ap = p - a
        t = 0.0 if denom == 0 else min(1.0, max(0.0, float(ap @ ab) / denom))
        d = float(np.hypot(*(a + ab * t - p)))
        best = d if best is None else min(best, d)
    return best


def _end_gaps_deg(lines):
    """Минимальное расстояние между концами двух разных линий, в метрах."""
    best = None
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            for a in (lines[i][0], lines[i][-1]):
                for b in (lines[j][0], lines[j][-1]):
                    d = math.hypot(a[0] - b[0], a[1] - b[1]) * 111320.0
                    best = d if best is None else min(best, d)
    return best


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    expected = any(str(tags.get(k) or "").lower() in {"culvert", "yes", "underground"}
                   for k in ("tunnel", "covered", "location"))
    emit("WATER.HIDDEN", req=["REQ-0002"],
         detail={"verdict_ok": bool(result) == expected, "result": bool(result)})


def prove_loop_confidence(args, result):
    ratio, turn, area_k = args["ratio"], args["turn_deg"], args["area_k"]
    margins = {"ratio": ratio / 3.0 - 1.0, "turn": turn / 180.0 - 1.0, "area": area_k / 0.05 - 1.0}
    worst = min(margins.values())
    conf = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    margins_ok = all(abs(result[0][k] - round(v, 3)) < 1e-6 for k, v in margins.items())
    emit("WATER.LOOP.CONF", req=["REQ-0013"],
         detail={"conf_ok": bool(margins_ok and result[1] == conf), "confidence": result[1]})


def prove_detect_loop(args, result):
    if result is None:
        return
    is_loop = bool(result.get("is_loop"))
    expected = (result["ratio"] >= 3.0 and result["turn_deg"] >= 180.0
                and result["area_k"] >= 0.05)
    emit("WATER.LOOP", req=["REQ-0001"],
         detail={"is_loop_ok": is_loop == expected,
                 "site_position_ok": result.get("site_position") in SITE_POSITIONS,
                 "is_loop": is_loop, "ratio": result["ratio"],
                 "turn_deg": result["turn_deg"], "area_k": result["area_k"]})


def prove_water_mouth(args, result):
    if result is None:
        return
    enc = result.get("enclosure")
    capped = int(result.get("capped_sides") or 0)
    ci = result.get("closure_index")
    formula_ok = True
    if enc is not None and ci is not None:
        formula_ok = abs(ci - round(enc / (1.0 + enc), 3)) < 1e-6
    flat_ok = (capped >= 2) == (result.get("closure_reason") == "flat_valley" and ci is None)
    capped_ok = bool(result.get("width_capped")) == (capped > 0)
    if capped > 0 or (enc is not None and enc < 0.05):
        conf_exp = "low"
    elif enc is not None and enc >= 0.2:
        conf_exp = "high"
    else:
        conf_exp = "medium"
    emit("WATER.MOUTH", req=["REQ-0006"],
         detail={"closure_formula_ok": bool(formula_ok), "flat_valley_ok": bool(flat_ok),
                 "width_capped_ok": bool(capped_ok),
                 "confidence_ok": result.get("closure_confidence") == conf_exp,
                 "capped_sides": capped, "closure_index": ci,
                 "closure_reason": result.get("closure_reason")})


def prove_merge_by_name(args, result):
    lines = [l for l in (result or []) if getattr(l, "geom", "line") == "line"]
    by_key = {}
    for line in lines:
        by_key.setdefault(line.key, []).append(line.coords)
    gaps = [(_end_gaps_deg(v), k) for k, v in by_key.items() if len(v) > 1]
    no_mergeable = all(g > 150.0 for g, _ in gaps) if gaps else True
    share_ok = True
    for line in result or []:
        hs = line.hidden_share
        if hs is not None and not (0.0 <= hs <= 1.0):
            share_ok = False
        if hs is not None and hs >= 0.8 and not line.hidden:
            share_ok = False
    areas = [l for l in (result or []) if getattr(l, "geom", "line") == "area"]
    emit("WATER.MERGE", req=["REQ-0007"],
         detail={"no_mergeable_pair_left": bool(no_mergeable),
                 "hidden_share_ok": bool(share_ok),
                 "area_not_stitched_ok": all(l.ways == 1 for l in areas),
                 "n_lines": len(result or []), "n_split_keys": len(gaps)})


def prove_find_confluences(args, result):
    radius = float(args.get("radius_m", 8000.0))
    all_ok = True
    has_canal = False
    for items in (result or {}).values():
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists) or len(dists) > 5:
            all_ok = False
        for it in items:
            if it["dist_m"] > radius:
                all_ok = False
            if it["kind"] not in {"confluence", "canal_junction", "culvert_outfall"}:
                all_ok = False
            if it["kind"] == "canal_junction":
                has_canal = True
    emit("WATER.CONFLUENCE", req=["REQ-0008"],
         detail={"all_ok": bool(all_ok), "has_canal_junction": has_canal,
                 "n_lines": len(result or {}),
                 "n_entries": sum(len(v) for v in (result or {}).values())})


def prove_one_entry_per_name(args, result):
    keys = [f"{getattr(m, 'name', None)}|{getattr(m, 'geom', 'line')}" for m in result or []]
    emit("WATER.ONE_PER_NAME", req=["REQ-0009"],
         detail={"no_duplicate_key": len(keys) == len(set(keys)),
                 "pieces_ok": all(int(getattr(m, "pieces", 1) or 1) >= 1 for m in result or []),
                 "n_entries": len(keys)})


def prove_clip_near(args, result):
    raw = args.get("pts")
    if raw is None:
        return
    limit = float(args.get("limit_m", 0.0))
    ok = True
    for piece in result or []:
        arr = np.asarray(piece, dtype=float)
        if len(arr) < 2 or float(np.hypot(arr[:, 0], arr[:, 1]).max()) > limit + 1e-6:
            ok = False
            continue
        d = np.hypot(arr[:, 0], arr[:, 1])
        if float(d.max()) > limit and (abs(d[0] - limit) > 1.0 or abs(d[-1] - limit) > 1.0):
            ok = False
    emit("WATER.CLIP", req=["REQ-0010"],
         detail={"clip_ok": bool(ok), "limit_m": limit, "n_pieces": len(result or [])})


def prove_site_between_branches(args, result):
    raw = args.get("pts")
    if raw is None:
        return
    pts = np.asarray(raw, dtype=float)
    if len(pts) < 3:
        return
    near_m = float(args.get("near_m", 1500.0))
    dist = np.hypot(pts[:, 0], pts[:, 1])
    bearing = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    best = {}
    for d, b in zip(dist, bearing):
        idx = int(((b + 7.5) % 360) // 15)
        if d < best.get(idx, 1e18):
            best[idx] = float(d)
    expected = False
    for i in best:
        for delta in (10, 11, 12, 13, 14):
            j = (i + delta) % 24
            if j in best and best[i] <= near_m and best[j] <= near_m:
                expected = True
    emit("WATER.BETWEEN", req=["REQ-0014"],
         detail={"verdict_ok": bool(result.get("between_branches")) == expected,
                 "between_branches": bool(result.get("between_branches"))})


def prove_measure_feature(args, result):
    feature = args.get("feature")
    meso = float(args.get("meso_radius_m", 8000.0))
    if result is None:
        if feature is None or not getattr(feature, "coords", None):
            return
        pts = _to_xy(feature.coords, args.get("crs"), args.get("site_xy"))
        d = _seg_dist(pts, np.zeros(2))
        emit("WATER.MEASURE.NONE", req=["REQ-0012"],
             detail={"beyond": bool(d > meso), "recomputed_m": round(d, 1), "meso": meso})
        return

    hs = result.hidden_share
    hidden_attr = bool(getattr(feature, "hidden", False))
    culvert_expected = hidden_attr or (hs is not None and hs >= 0.8)
    tidal_source_ok = (result.tidal is not True) or (result.tidal_source in TIDAL_SOURCES)

    # Правило 0 — только у линии русла; у контура водоёма rule None и проверка неприменима.
    if result.geom == "area":
        rule0_ok = result.flow_rule is None
    else:
        rule0_ok = (result.flow_rule == 0) == (result.kind in NO_FLOW_KINDS)
    if result.flow_chosen is None:
        chosen_ok = result.flow_rule == 0 or result.same_mountain_reason == "вне круга выборки"
    else:
        chosen_ok = result.flow_rule != 0
    conf_exp = FLOW_CONF.get(result.flow_rule)
    conf_ok = result.flow_confidence is None or result.flow_confidence == conf_exp

    sm = result.same_mountain_reason
    reason_ok = sm is None or sm in SAME_REASONS
    fields_ok = True
    outside_ok = True
    if sm == "петля":
        fields_ok = result.loop is not None
    elif sm == "короткий кусок":
        fields_ok = 0.0 < (result.length_2km_m or 0.0) < 500.0
    elif sm == "касательная":
        fields_ok = (result.length_2km_m or 0.0) >= 500.0 and (result.crossing_angle_deg or 0.0) < 30.0
    elif sm == "вне круга выборки":
        fields_ok = (result.length_2km_m or -1.0) == 0.0
        outside_ok = (result.in_mountain is None and result.out_mountain is None
                      and result.flow_chosen is None and result.flow_confidence is None)

    if result.geom == "area":
        area_ok = (result.in_mountain is None and result.out_mountain is None
                   and result.flow_rule is None and result.flow_chosen is None
                   and result.water_mouth is None and result.bend is None
                   and result.loop is None and result.tidal is None)
        bend_kind_ok = True
    else:
        area_ok = False
        bend_kind_ok = (result.bend_kind == "loop") == (result.loop is not None) and (
            result.bend_kind != "bend" or result.loop is None)

    emit("WATER.MEASURE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0011"],
         detail={
             "geom": result.geom, "kind": result.kind,
             "nearest_le_meso": bool(result.nearest_m <= meso + 1e-6),
             "visible_ok": bool(result.visible == ((hs or 0.0) < 0.8)),
             "culvert_ok": bool((result.kind == "culvert") == culvert_expected),
             "tidal": result.tidal, "tidal_source": result.tidal_source,
             "tidal_source_ok": bool(tidal_source_ok),
             "flow_rule": result.flow_rule, "flow_chosen": result.flow_chosen,
             "flow_confidence": result.flow_confidence,
             "rule0_ok": bool(rule0_ok),
             "flow_chosen_none_ok": bool(chosen_ok),
             "flow_conf_ok": bool(conf_ok),
             "same_mountain_reason": sm,
             "same_reason_ok": bool(reason_ok),
             "same_reason_fields_ok": bool(fields_ok),
             "outside_circle_ok": bool(outside_ok),
             "area_fields_ok": bool(area_ok),
             "bend_kind_ok": bool(bend_kind_ok),
             "loop_present": result.loop is not None,
             "bend_kind": result.bend_kind,
         })


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:measure_feature": prove_measure_feature,
}
