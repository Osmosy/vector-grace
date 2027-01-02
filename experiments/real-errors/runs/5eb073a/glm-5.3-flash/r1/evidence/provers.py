"""Проберы: пишут записи в лог после вызовов функций geosite.

Каждая функция получает (args, result) и ничего не меняет. Сверка ответа со входом
делается здесь независимым путём: свои формулы порогов из документации, свои
расстояния, свои группировки. Сложные предикаты и проверка «есть ли значение»
делаются флагами в detail, а не условиями exists по nullable-полям.
"""
from __future__ import annotations

import math

from probe import emit

_NOFLOW_KINDS = {"canal", "culvert", "lake", "sea", "dock"}
_WATERCOURSE_KINDS = {"river", "stream", "canal", "culvert"}
_REASON_LIST = {"петля", "короткий кусок", "касательная", "вне круга выборки"}
_DECISION_SOURCES = {"osm_tag", "known_limit", "coastline"}


def _get(args, name, default=None):
    if isinstance(args, dict):
        return args.get(name, default)
    return getattr(args, name, default)


def _haversine_m(lat1, lon1, lat2, lon2):
    """Своё расстояние по большой окружности, метры."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


# --- REQ-0001 ----------------------------------------------------------------

def prove_mountain_name(args, result):
    bearing = None
    for key in ("azimuth_deg", "deg", "bearing", "bearing_deg", "azimuth"):
        value = _get(args, key)
        if isinstance(value, (int, float)):
            bearing = float(value)
            break
    if bearing is None and isinstance(args, dict) and len(args) == 1:
        only = next(iter(args.values()))
        if isinstance(only, (int, float)):
            bearing = float(only)
    if bearing is None:
        return
    b = float(bearing) % 360.0
    emit("MOUNT.NAME", req=["REQ-0001"],
         detail={"bearing_deg": round(b, 4), "mountain": result})


# --- REQ-0002 ----------------------------------------------------------------

def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area_k = result.get("area_k")
    detail = {
        "is_loop": is_loop, "ratio": ratio, "turn_deg": turn, "area_k": area_k,
        "site_position": result.get("site_position"),
    }
    if is_loop and (ratio is None or turn is None or area_k is None
                    or ratio < 3.0 or turn < 180.0 or area_k < 0.05):
        detail["loop_threshold_violation"] = True
    if (not is_loop and ratio is not None and turn is not None and area_k is not None
            and ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05):
        detail["nonloop_all_thresholds"] = True
    emit("LOOP.DETECT", req=["REQ-0002"], detail=detail)


# --- REQ-0015 ----------------------------------------------------------------

def prove_loop_confidence(args, result):
    margins, confidence = result
    worst = min(margins.values()) if margins else None
    if worst is None:
        expected = None
    elif worst < 0.10:
        expected = "low"
    elif worst < 0.30:
        expected = "medium"
    else:
        expected = "high"
    emit("LOOP.CONF", req=["REQ-0015"],
         detail={"worst_margin": worst, "confidence": confidence,
                 "conf_band_bad": expected is not None and confidence != expected})


# --- REQ-0003 ----------------------------------------------------------------

def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    capped = result.get("capped_sides") or 0
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    if capped > 0 or (enc is not None and enc < 0.05):
        expected = "low"
    elif (enc or 0.0) >= 0.2:
        expected = "high"
    else:
        expected = "medium"
    detail = {
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "width_m": result.get("width_m"),
        "enclosure": enc,
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": conf,
    }
    if capped >= 2 and result.get("closure_index") is not None:
        detail["flat_valley_leak"] = True
    if capped >= 2 and result.get("closure_reason") != "flat_valley":
        detail["flat_reason_missing"] = True
    if capped > 0 and result.get("width_capped") is not True:
        detail["capped_width_flag_bad"] = True
    if conf != expected:
        detail["conf_bad"] = True
    emit("MOUTH.MEASURE", req=["REQ-0003"], detail=detail)


# --- REQ-0004 ----------------------------------------------------------------

def prove_calibrate_choose(args, result):
    osm = float(_get(args, "osm", 0.0))
    wc = float(_get(args, "wc", 0.0))
    reason = _get(args, "reason")
    chosen = float(result)
    # слепота по документу: osm < 0.5 % ИЛИ osm меньше четверти снимка
    blind = osm < 0.005 or osm < 0.25 * wc
    detail = {
        "osm": osm, "wc": wc, "reason": reason, "chosen": chosen,
        "blind": blind, "chosen_ne_osm": abs(chosen - osm) > 1e-9,
    }
    if detail["chosen_ne_osm"] and (not blind or wc < 0.01):
        detail["replace_not_blind"] = True
    emit("CALIBRATE.CHOOSE", req=["REQ-0004"], detail=detail)


# --- REQ-0005/0006/0011/0012/0013 ---------------------------------------------

def prove_measure_feature(args, result):
    if result is None:
        return
    kind = getattr(result, "kind", None)
    geom = getattr(result, "geom", "line")
    is_line = geom == "line"
    share = getattr(result, "hidden_share", None)
    visible = getattr(result, "visible", None)
    tidal = getattr(result, "tidal", None)
    tidal_source = getattr(result, "tidal_source", None)
    flow_rule = getattr(result, "flow_rule", None)
    flow_chosen = getattr(result, "flow_chosen", None)
    flow_conf = getattr(result, "flow_confidence", None)
    reason = getattr(result, "same_mountain_reason", None)
    radius = getattr(result, "curvature_radius_m", None)
    straight = getattr(result, "straight_at_site", None)

    detail = {
        "name": getattr(result, "name", None),
        "kind": kind, "geom": geom, "is_line": is_line,
        "hidden_share": share, "visible": visible,
        "tidal": tidal, "tidal_source": tidal_source,
        "flow_rule": flow_rule, "flow_chosen": flow_chosen,
        "flow_confidence": flow_conf,
        "same_mountain_reason": reason,
        "in_mountain": getattr(result, "in_mountain", None),
        "out_mountain": getattr(result, "out_mountain", None),
        "straight_at_site": straight,
        "curvature_radius_m": radius,
    }

    # REQ-0006: правило трубы — про линию русла; у контуров водоёмов вид не меняется
    if is_line and share is not None:
        if share >= 0.8:
            if kind != "culvert":
                detail["share_gte_08_kind_not_culvert"] = True
            if visible is True:
                detail["share_gte_08_visible"] = True
        else:
            if visible is not True:
                detail["share_lt_08_not_visible"] = True
            if kind == "culvert":
                detail["share_lt_08_culvert"] = True

    # REQ-0005: при null не должен стоять источник, утверждающий решение
    if tidal is None and tidal_source in _DECISION_SOURCES:
        detail["null_tidal_with_decision_source"] = True
    if tidal in (True, False) and not tidal_source:
        detail["tidal_without_source"] = True

    if is_line:
        # REQ-0011: правило 0 и отсутствие направления; уверенность high, кроме
        # причины I-07b (low по E-020 п.2) и «вне круга выборки» (не пишется)
        if kind in _NOFLOW_KINDS:
            bad = flow_rule != 0 or flow_chosen is not None
            if reason is None:
                bad = bad or flow_conf != "high"
            elif reason == "вне круга выборки":
                bad = bad or flow_conf is not None
            else:
                bad = bad or flow_conf != "low"
            if bad:
                detail["noflow_rule_bad"] = True
        # REQ-0012
        if reason is not None and reason not in _REASON_LIST:
            detail["reason_not_in_list"] = True
        if reason == "вне круга выборки":
            detail["reason_is_outside_circle"] = True
            if (getattr(result, "in_mountain", None) is not None
                    or getattr(result, "out_mountain", None) is not None
                    or flow_chosen is not None or flow_conf is not None):
                detail["outside_circle_leak"] = True
        elif reason is not None:
            if reason == "короткий кусок":
                detail["reason_is_short_piece"] = True
            if flow_conf != "low":
                detail["reason_conf_not_low"] = True
        # REQ-0013
        if straight is True and radius is not None and radius <= 5000.0:
            detail["straight_small_radius"] = True

    emit("WATER.MEASURE",
         req=["REQ-0005", "REQ-0006", "REQ-0011", "REQ-0012", "REQ-0013"],
         detail=detail)


# --- REQ-0007 ----------------------------------------------------------------

def _feature_labels(f, idx):
    labels = []
    for value in (getattr(f, "uid", None), getattr(f, "key", None)):
        if value:
            labels.append(value)
    if hasattr(f, "osm_id"):
        labels.append(f"osm-{getattr(f, 'osm_type', 'way')}-{f.osm_id}-{idx}")
    return labels


def prove_find_confluences(args, result):
    features = _get(args, "features", []) or []
    geom_by_label = {}
    area_count = 0
    for idx, f in enumerate(features):
        if getattr(f, "geom", "line") == "area":
            area_count += 1
        for label in _feature_labels(f, idx):
            geom_by_label.setdefault(label, getattr(f, "geom", "line"))
    bad = False
    for uid, items in (result or {}).items():
        if geom_by_label.get(uid) == "area":
            bad = True
        for item in items:
            if geom_by_label.get(item.get("with")) == "area":
                bad = True
    emit("CONFL.SEARCH", req=["REQ-0007"],
         detail={"area_features": area_count, "line_features": len(features) - area_count,
                 "area_in_confluence": bad})


def prove_find_waterbody_links(args, result):
    features = _get(args, "features", []) or []
    area_labels = set()
    areas = lines = 0
    for idx, f in enumerate(features):
        if getattr(f, "geom", "line") == "area":
            areas += 1
            area_labels.update(_feature_labels(f, idx))
            if getattr(f, "name", None):
                area_labels.add(f.name)
        else:
            lines += 1
    bad = False
    for items in (result or {}).values():
        for item in items:
            if item.get("water") not in area_labels:
                bad = True
    emit("WATERBODY.LINKS", req=["REQ-0007"],
         detail={"line_features": lines, "area_features": areas,
                 "links": sum(len(v) for v in (result or {}).values()),
                 "link_water_not_area": bad})


# --- REQ-0008 ----------------------------------------------------------------

def prove_one_entry_per_name(args, result):
    metrics = _get(args, "metrics", []) or []
    radius = float(_get(args, "radius_m", 8000.0))
    site_xy = _get(args, "site_xy")
    crs = _get(args, "crs")
    if not metrics:
        return

    def is_watercourse(m):
        # по документу покрытие считается только для линейной воды: у контура
        # водоёма «покрытие» — это периметр, и правило его не считает (E-018)
        return (getattr(m, "geom", "line") == "line"
                and getattr(m, "kind", None) in _WATERCOURSE_KINDS)

    # своё покрытие русла в круге: середина отрезка внутри радиуса → длина отрезка
    def coverage(m):
        if not is_watercourse(m):
            return 0.0
        coords = getattr(m, "coords", None)
        if not coords or len(coords) < 2 or site_xy is None or crs is None:
            return 0.0
        try:
            from geosite.water import to_utm
            pts = to_utm(coords, crs) - site_xy
        except Exception:
            return 0.0
        total = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            mid = (a + b) / 2.0
            if float(math.hypot(mid[0], mid[1])) <= radius:
                total += float(math.hypot(b[0] - a[0], b[1] - a[1]))
        return total

    kept_ids = {id(m) for m in (result or [])}
    groups = {}
    for m in metrics:
        key = (getattr(m, "name", None) or getattr(m, "id", ""),
               getattr(m, "geom", "line"))
        groups.setdefault(key, []).append(m)
    for (name, geom), items in groups.items():
        if len(items) < 2:
            continue
        keep = next((m for m in (result or []) if id(m) in kept_ids
                     and (getattr(m, "name", None) or getattr(m, "id", "")) == name
                     and getattr(m, "geom", "line") == geom), None)
        if keep is None:
            continue
        shares = [m.hidden_share for m in items
                  if getattr(m, "hidden_share", None) is not None]
        subgroup_max_share = max(shares) if shares else None
        covs = [coverage(m) for m in items]
        subgroup_max_cov = max(covs)
        keep_cov = None
        for m, cov in zip(items, covs):
            if id(m) == id(keep):
                keep_cov = cov
                break
        pieces = getattr(keep, "pieces", None)
        detail = {
            "name": name, "geom": geom, "subgroup_size": len(items),
            "pieces": pieces,
            "kept_hidden_share": getattr(keep, "hidden_share", None),
            "subgroup_max_hidden_share": subgroup_max_share,
            "kept_coverage": keep_cov, "subgroup_max_coverage": subgroup_max_cov,
        }
        # группа кода (по нормализованному имени) ⊇ группы по точному имени, поэтому
        # достаточно односторонних неравенств — они не зависят от нормализации
        if pieces is not None and pieces < len(items):
            detail["pieces_lt_subgroup"] = True
        if subgroup_max_share is not None:
            kept_share = getattr(keep, "hidden_share", None)
            if kept_share is None or kept_share < subgroup_max_share - 1e-9:
                detail["hidden_lt_subgroup_max"] = True
        if keep_cov is not None and keep_cov < subgroup_max_cov - 1e-6:
            detail["coverage_lt_subgroup_max"] = True
        emit("ONE.PER.NAME", req=["REQ-0008"], detail=detail)


# --- REQ-0009 ----------------------------------------------------------------

def prove_clip_near(args, result):
    pts = _get(args, "pts")
    limit = float(_get(args, "limit_m", 0.0))
    if pts is None or not result:
        return
    import numpy as np
    arr = np.asarray(pts, dtype=float)
    d = np.hypot(arr[:, 0], arr[:, 1])
    clipped = bool((d > limit).any())
    detail = {"limit_m": limit, "pieces": len(result)}
    # концы кусков — точки среза только если исходная линия уходит за окно с обеих сторон
    if clipped and d[0] > limit and d[-1] > limit:
        worst = 0.0
        for piece in result:
            for end in (piece[0], piece[-1]):
                worst = max(worst, abs(float(math.hypot(end[0], end[1])) - limit))
        detail["boundary_end_error_m"] = round(worst, 4)
        detail["ambiguous_ends"] = False
        if worst > 1.0:
            detail["boundary_end_error_gt_1m"] = True
    else:
        detail["ambiguous_ends"] = True
    emit("CLIP.NEAR", req=["REQ-0009"], detail=detail)


# --- REQ-0010 ----------------------------------------------------------------

def prove_relation_ways(args, result):
    lat = float(_get(args, "lat", 0.0))
    lon = float(_get(args, "lon", 0.0))
    radius = float(_get(args, "radius_m", 8000.0))
    keep_m = 2.5 * radius
    far_out = near_out = 0
    for el in result or []:
        pts = el.get("geometry") or []
        if not pts:
            continue
        nearest = min(_haversine_m(lat, lon, p["lat"], p["lon"]) for p in pts if p)
        if nearest > keep_m:
            far_out += 1
        else:
            near_out += 1
    emit("REL.WAYS", req=["REQ-0010"],
         detail={"returned": len(result or []),
                 "near_returned": near_out,
                 "far_member_returned": far_out > 0})


def prove_near_site(args, result):
    """Фильтр кусков отношения: решение сравнивается с независимым расчётом."""
    coords = _get(args, "coords") or []
    lat = float(_get(args, "lat", 0.0))
    lon = float(_get(args, "lon", 0.0))
    limit = float(_get(args, "limit_m", 0.0))
    if not coords:
        return
    nearest = min(_haversine_m(lat, lon, p["lat"], p["lon"]) for p in coords if p)
    within = nearest <= limit
    detail = {"within_keep": within, "nearest_m": round(nearest, 1),
              "limit_m": limit, "kept": bool(result)}
    if bool(result) != within:
        detail["decision_mismatch"] = True
    emit("NEAR.SITE", req=["REQ-0010"], detail=detail)


# --- REQ-0014 ----------------------------------------------------------------

def prove_merge_by_name(args, result):
    features = _get(args, "features", []) or []
    names = sorted({getattr(f, "name", None) for f in features} - {None})
    for name in names:
        lines = [m for m in (result or []) if getattr(m, "name", None) == name]
        emit("MERGE.NAME", req=["REQ-0014"],
             detail={"name": name, "lines": len(lines),
                     "ways": sum(getattr(m, "ways", 1) for m in lines),
                     "features_in": sum(1 for f in features
                                        if getattr(f, "name", None) == name)})


PROVE = {
    "geosite.geo:mountain_name": prove_mountain_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.calibrate:choose": prove_calibrate_choose,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:_near_site": prove_near_site,
    "geosite.water:merge_by_name": prove_merge_by_name,
}
