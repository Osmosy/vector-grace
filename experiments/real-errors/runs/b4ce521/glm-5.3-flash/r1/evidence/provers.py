"""Проферы: снимают записи лога после вызовов функций geosite.

Аргументы приходят словарём {имя параметра: значение}; значения читаются через args.get.
"""

from probe import emit

import math


def _vals(args):
    return list(args.values()) if isinstance(args, dict) else list(args)


def _codes(result):
    return [v.get("code") for v in (result or [])]


# --- рельеф / terrain ---

def prove_mountain_sectors(args, result):
    sectors = list(result or [])
    names = []
    rings_of = {}
    for s in sectors:
        name = getattr(s, "name", None) or (s.get("mountain") if isinstance(s, dict) else None)
        names.append(name)
        rings = getattr(s, "rings", None)
        if rings is None and isinstance(s, dict):
            rings = s.get("rings")
        rings_of[name] = [(r.get("max_rel_elev_m") if isinstance(r, dict) else None) for r in (rings or [])]
    zi_from = zi_to = None
    if "子" in names:
        idx = names.index("子")
        center = idx * 15.0
        zi_from = round((center - 7.5) % 360.0, 6)
        zi_to = round((center + 7.5) % 360.0, 6)
    grid = _vals(args)[0] if _vals(args) else None
    key = id(grid)
    prev = _SECTORS_PREV.get(key)
    run = _SECTORS_RUN.get(key, 0) + 1
    _SECTORS_RUN[key] = run
    cur = {n: rings_of[n] for n in names}
    emit("SECTORS", req=["REQ-0001"],
         detail={"count": len(names), "unique": len(set(names)), "has_zi": "子" in names,
                 "zi_from": zi_from, "zi_to": zi_to, "run": run})
    if prev is not None:
        emit("SECTORS.DETERMINISTIC", req=["REQ-0001"], detail={"equal": prev == cur, "run": run})
    _SECTORS_PREV[key] = cur


_SECTORS_PREV = {}
_SECTORS_RUN = {}


def prove_four_spirits(args, result):
    facing = args.get("facing_deg")
    sp = result or {}
    left = sp.get("left") or {}
    right = sp.get("right") or {}
    emit("SPIRITS", req=["REQ-0002"],
         detail={"facing_deg": facing,
                 "left_rel_elev_m": left.get("rel_elev_m"),
                 "right_rel_elev_m": right.get("rel_elev_m"),
                 "left_vs_right": sp.get("left_vs_right")})


def prove_dragon_vein(args, result):
    v = result
    length = getattr(v, "length_km", None)
    drop = getattr(v, "drop_m", None)
    path = getattr(v, "path", None) or []
    vals = _vals(args)
    g = vals[0] if len(vals) > 0 else None
    cx = vals[1] if len(vals) > 1 else None
    cy = vals[2] if len(vals) > 2 else None
    scenario = "flat" if drop == 0 else "cone"
    near_peak = True
    if scenario == "cone" and path and cx is not None:
        px, py = path[-1]
        peak_x, peak_y = cx + 6000.0, cy + 6000.0
        near_peak = math.hypot(px - peak_x, py - peak_y) < 3000.0
    emit("VEIN", req=["REQ-0003"],
         detail={"scenario": scenario, "length_km": length, "drop_m": drop,
                 "near_peak": near_peak, "path_len": len(path)})


def prove_gradient(args, result):
    slope, aspect = result
    g = _vals(args)[0]
    h, w = g.data.shape
    r, c = h // 2, w // 2
    emit("GRADIENT", req=["REQ-0004"],
         detail={"slope_mid": round(float(slope[r, c]), 2),
                 "aspect_mid": round(float(aspect[r, c]), 1)})


# --- dem ---

def prove_load_dem(args, result):
    emit("DEM.LOADED", req=["REQ-0005"],
         detail={"source": result.source, "label_has_srtm": "SRTM" in (result.label or ""),
                 "resolution_m": result.resolution_m})


def prove_read_hgt(args, result):
    import numpy as np
    data, transform = result
    n_nan = int(np.isnan(np.asarray(data, dtype="float64")).sum())
    emit("HGT.READ", req=["REQ-0006"],
         detail={"n_nan": n_nan, "c": float(transform.c), "f": float(transform.f)})


# --- вода ---

def prove_measure_feature(args, result):
    m = result
    if m is None:
        return
    emit("WATER.MEASURE", req=["REQ-0007"],
         detail={"name": getattr(m, "name", None), "kind": getattr(m, "kind", None),
                 "visible": getattr(m, "visible", None),
                 "hidden_share": getattr(m, "hidden_share", None),
                 "flow_rule": getattr(m, "flow_rule", None)})


def prove_detect_loop(args, result):
    import numpy as np
    vals = _vals(args)
    pts = vals[0] if vals else None
    near_site = args.get("near_site_m")
    loop = result
    if loop is None:
        arr = np.asarray(pts, dtype="float64")
        if arr.size and float(np.ptp(arr[:, 1])) == 0.0:
            scenario = "straight"
        elif arr.size and float(np.abs(arr[:, 0]).max()) > 30000.0:
            scenario = "far"
        else:
            scenario = "other_none"
        emit("LOOP", req=["REQ-0008"], detail={"scenario": scenario, "found": False,
                                               "near_site_m": near_site})
        return
    d = {"found": True, "gap_m": loop.get("gap_m"), "along_m": loop.get("along_m"),
         "ratio": loop.get("ratio"), "turn_deg": loop.get("turn_deg"),
         "area_k": loop.get("area_k"), "site_position": loop.get("site_position"),
         "near_site_m": near_site}
    # сценарий — по геометрии точек, не по site_position: у U-образного русла все x ≥ 0,
    # у кольца с перешейком x в [-1100, 1100]
    arr = np.asarray(pts, dtype="float64")
    if arr.size and float(arr[:, 0].min()) >= -0.01:
        d["scenario"] = "u_shape"
    elif arr.size and float(np.abs(arr[:, 0]).max()) <= 1100.0:
        d["scenario"] = "neck_inside" if d["site_position"] == "inside" else "neck_outside"
    else:
        d["scenario"] = "other"
    emit("LOOP", req=["REQ-0008"], detail=d)


def prove_water_mouth(args, result):
    import numpy as np
    m = result or {}
    g = _vals(args)[0]
    flat = bool(np.all(g.data == g.data.flat[0]))
    slope = None
    if not flat:
        # борта: разница между краем и центром сетки на половине ширины
        edge = (float(g.data[:, 0].mean()) + float(g.data[:, -1].mean())) / 2.0
        center_col = g.data.shape[1] // 2
        center = float(g.data[:, center_col].mean())
        half_w = g.data.shape[1] * g.resolution_m / 2.0
        slope = math.degrees(math.atan(max(edge - center, 0.0) / half_w))
    scenario = "flat" if flat else ("v30" if slope and slope > 20 else "v10")
    emit("MOUTH", req=["REQ-0009"],
         detail={"scenario": scenario,
                 "closure_index": m.get("closure_index"),
                 "closure_index_none": m.get("closure_index") is None,
                 "closure_reason": m.get("closure_reason"),
                 "width_capped": m.get("width_capped"),
                 "capped_sides": m.get("capped_sides"),
                 "closure_confidence": m.get("closure_confidence")})


def prove_merge_by_name(args, result):
    near = args.get("near")
    lines = list(result or [])
    same_key = len({getattr(l, "key", None) for l in lines}) == 1
    distinct_uid = len({getattr(l, "uid", None) for l in lines}) == len(lines)
    scenario = "uid" if (len(lines) == 2 and same_key and distinct_uid) else None
    for line in lines:
        tags = getattr(line, "tags", {}) or {}
        emit("MERGE", req=["REQ-0010"],
             detail={"name": getattr(line, "name", None), "ways": getattr(line, "ways", None),
                     "site_given": near is not None,
                     "tag_tidal": tags.get("tidal"),
                     "tag_tunnel_exists": "tunnel" in tags,
                     "scenario": scenario, "lines": len(lines),
                     "same_key": same_key, "distinct_uid": distinct_uid})


def prove_relation_ways(args, result):
    ways = list(result or [])
    names = [((w.get("tags") or {}).get("name")) for w in ways]
    ids = [w.get("id") for w in ways]
    has_rel = any("_rel" in (w.get("tags") or {}) for w in ways)
    emit("REL.WAYS", req=["REQ-0011"], detail={"names": names, "ids": ids, "has_rel_tag": has_rel})


def prove_parse_features(args, result):
    feats = list(result or [])
    flags = [getattr(f, "closed", None) for f in feats]
    if len(feats) == 2 and all(f is not None for f in flags):
        emit("REL.CLOSED", req=["REQ-0011"],
             detail={"closed_flags": [bool(f) for f in flags]})


# --- валидатор ---

def prove_validate(args, result):
    pack = args.get("pack")
    if pack is None and _vals(args):
        pack = _vals(args)[0]
    pack = pack or {}
    codes = _codes(result)
    ws = (pack or {}).get("water") or []
    w = ws[0] if ws else {}
    mouth = w.get("water_mouth") or {}
    loop = w.get("loop") or {}
    confs = w.get("confluences") or []
    gaps = []
    seen = {}
    for c in confs:
        other = str(c.get("with"))
        dist = c.get("dist_m") or 0.0
        if other in seen:
            gaps.append(abs(dist - seen[other]))
        seen[other] = dist
    mingap = min(gaps) if gaps else None
    warnings_join = " ".join((pack.get("quality") or {}).get("warnings") or [])
    i11 = [v for v in (result or []) if v.get("code") == "I-11" and str(v.get("path", "")).startswith("algo.")]
    i11_msg = next((v["message"] for v in i11 if "water" in str(v.get("path"))), None)
    i15 = [v for v in (result or []) if v.get("code") == "I-15"]
    detail = {
        "scenario": pack.get("_scenario"),
        "total": len(codes),
        "has_i02": "I-02" in codes, "has_i04": "I-04" in codes, "has_i05": "I-05" in codes,
        "has_i06": "I-06" in codes, "has_i07": "I-07" in codes, "has_i10": "I-10" in codes,
        "has_i12": "I-12" in codes, "has_i14": "I-14" in codes, "has_i15": "I-15" in codes,
        "has_i09": "I-09" in codes,
        "w0_len2km": w.get("length_2km_m"),
        "w0_angle": w.get("crossing_angle_deg"),
        "w0_geom": w.get("geom", "line"),
        "w0_nearest": w.get("nearest_m"),
        "w0_capped_sides": mouth.get("capped_sides"),
        "w0_loop_ratio": loop.get("ratio"),
        "w0_loop_ratio_none": loop.get("ratio") is None,
        "w0_conf_mingap": mingap,
        "w0_mouth_conf": ("closure_confidence" in mouth) if mouth else None,
        "w0_flow_low": w.get("flow_confidence") == "low",
        "w0_warned": ("water.flow" in warnings_join) or ("flow_conflict" in warnings_join),
        "i11_module": (i11[0].get("path", "").split(".")[-1] if i11 else None),
        "i11_got": (pack.get("algo") or {}).get("water") if i11 else None,
        "i11_code_in_msg": bool(i11_msg and "6.0.0" in i11_msg),
        "i15_sum_msg": any("сумма" in str(v.get("message")) for v in i15),
    }
    emit("VALIDATE", req=["REQ-0012", "REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016",
                          "REQ-0022"], detail=detail)


def prove_warnings(args, result):
    text = list(result or [])
    emit("I07.WARN", req=["REQ-0012"],
         detail={"has_short": any("короткий кусок" in t for t in text),
                 "has_tangent": any("касательная" in t for t in text)})


def prove_apply_to_pack(args, result):
    pack = args.get("pack")
    if pack is None and _vals(args):
        pack = _vals(args)[0]
    pack = pack or {}
    q = (result or {}).get("quality") or {}
    emit("APPLY", req=["REQ-0022"],
         detail={"scenario": pack.get("_scenario"), "valid": q.get("valid"),
                 "violations_n": len(q.get("violations") or [])})


# --- калибровка ---

def prove_choose(args, result):
    emit("CALIB.CHOOSE", req=["REQ-0017"],
         detail={"osm": args.get("osm"), "wc": args.get("wc"),
                 "reason": args.get("reason"), "chosen": result})


def prove_reason_for(args, result):
    linear = args.get("linear_km")
    built = args.get("built_share")
    tidal = args.get("tidal")
    osm, wc = args.get("osm"), args.get("wc")
    if linear is not None:
        scenario = "axis"
    elif tidal is not None:
        scenario = "tidal_yes" if tidal else "tidal_no"
    elif built is not None:
        gap = (wc or 0) - (osm or 0)
        if built >= 0.5 and gap <= 0.1:
            scenario = "shadow_small_gap_dense"
        elif built < 0.5:
            scenario = "shadow_small_gap_sparse"
        else:
            scenario = "shadow_big_gap_dense"
    else:
        scenario = "plain"
    emit("CALIB.REASON", req=["REQ-0018"],
         detail={"scenario": scenario, "reason": result, "osm": osm, "wc": wc})


def prove_confidence_for(args, result):
    scenario = "axis" if args.get("reason") == "axis_line" else "plain"
    emit("CALIB.CONF", req=["REQ-0018"],
         detail={"scenario": scenario, "confidence": result})


# --- pack ---

def prove_strip_area_fields(args, result):
    props = args.get("props")
    if props is None and _vals(args):
        props = _vals(args)[0]
    props = props or {}
    is_area = props.get("geom") == "area"
    from geosite.pack import AREA_DROP
    leaked = sum(1 for k in AREA_DROP if k in (result or {}))
    unchanged = (not is_area) and result == props
    emit("STRIP.AREA", req=["REQ-0019"],
         detail={"is_area": is_area, "leaked": leaked if is_area else 0,
                 "unchanged": unchanged})


def prove_prune(args, result):
    src = args.get("value")
    if src is None and _vals(args):
        src = _vals(args)[0]
    # _prune рекурсивно вызывается и на скалярах — там нечего проверять
    if not isinstance(src, dict):
        return
    res = result if isinstance(result, dict) else {}
    emit("PRUNE", req=["REQ-0019"],
         detail={"kind": "dict",
                 "kept_keep_null": ("closure_index" in src and src.get("closure_index") is None
                                    and "closure_index" in res),
                 "dropped_plain_null": ("foo" in src and src.get("foo") is None and "foo" not in res),
                 "dropped_empty_list": ("bar" in src and src.get("bar") == [] and "bar" not in res),
                 "dropped_empty_dict": ("baz" in src and src.get("baz") == {} and "baz" not in res)})


def prove_trim_water(args, result):
    from geosite.water import is_watercourse
    kept_ids = {id(o) for o in (result or [])}
    checked = 0
    objects = args.get("objects")
    if objects is None and _vals(args):
        objects = _vals(args)[0]
    for item in (objects or []):
        nearest = item.nearest_m if item.nearest_m is not None else 1e9
        kind = item.kind
        if is_watercourse(item):
            within, violates = nearest <= 3000.0, nearest > 3000.0
        elif kind in {"dock", "sea"}:
            within, violates = nearest <= 2000.0, nearest > 2000.0
        else:
            within, violates = nearest <= 1000.0, nearest > 1000.0
        kept = id(item) in kept_ids
        emit("TRIM", req=["REQ-0021"],
             detail={"kind": kind, "nearest_m": item.nearest_m, "kept": kept,
                     "within_threshold": within, "violates_threshold": violates,
                     "has_confluences": bool(item.confluences)})
        checked += 1
    emit("TRIM.CHECKED", req=["REQ-0021"], detail={"checked": checked})


# --- солнце ---

def _place(lat):
    if lat > 50:
        return "london"
    if lat < -30:
        return "sydney"
    return "singapore"


def prove_noons(args, result):
    place = _place(args.get("lat"))
    for row in (result or []):
        emit("SUN.NOON", req=["REQ-0020"],
             detail={"place": place, "event": row.get("event"),
                     "side8": row.get("side8"), "alt": row.get("altitude_deg")})


def prove_noon_side(args, result):
    place = _place(args.get("lat"))
    emit("SUN.NOONSIDE", req=["REQ-0020"],
         detail={"place": place, "north": result.get("days_noon_north"),
                 "south": result.get("days_noon_south")})


def prove_sun_block(args, result):
    place = _place(args.get("lat"))
    text = str(result)
    forbidden = ("青龍", "白虎", "玄武", "朱雀", "dragon", "tiger", "风水", "фэншуй")
    emit("SUN.BLOCK", req=["REQ-0020"],
         detail={"place": place, "forbidden_found": any(f in text for f in forbidden)})


PROVE = {
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
    "geosite.terrain:four_spirits": prove_four_spirits,
    "geosite.terrain:dragon_vein": prove_dragon_vein,
    "geosite.terrain:gradient": prove_gradient,
    "geosite.dem:load_dem": prove_load_dem,
    "geosite.dem:read_hgt": prove_read_hgt,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply_to_pack,
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.pack:_strip_area_fields": prove_strip_area_fields,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.sun:noons": prove_noons,
    "geosite.sun:noon_side": prove_noon_side,
    "geosite.sun:block": prove_sun_block,
}
