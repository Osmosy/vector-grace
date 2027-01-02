"""Проферы: снимают записи в лог после вызовов функций geosite и сверяют
ответ с входом независимым путём (без чтения внутреннего кода)."""

import math

from probe import emit


def _shoelace_m2(pts_xy):
    n = len(pts_xy)
    s = 0.0
    for i in range(n):
        x0, y0 = pts_xy[i]
        x1, y1 = pts_xy[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def _utm(coords, crs):
    from geosite.water import to_utm
    return to_utm([(lon, lat) for lon, lat in coords], crs)


def _find_arg(args, pred):
    for v in args.values():
        try:
            if pred(v):
                return v
        except Exception:
            continue
    return None


# --- REQ-0001: доля воды по секторам ---

def prove_share(args, result):
    shares = result.get("by_mountain", {})
    vals = list(shares.values())
    in_range = all(0.0 <= v <= 1.0 for v in vals)
    area = result.get("area_km2", 0.0)
    ring = result.get("ring_km2", 0.0)
    emit("SHARE.DONE", req=["REQ-0001"], detail={
        "shares_in_range": bool(in_range),
        "polygons": result.get("polygons"),
        "max_share": max(vals) if vals else 0.0,
        "zero_count": sum(1 for v in vals if v == 0.0),
        "has_linear": "linear_km" in result,
        "area_le_ring": bool(area <= ring + 1e-6),
        "area_km2": area,
        "ring_km2": ring,
    })


# --- REQ-0002 и REQ-0005: измерение линии/площади ---

def prove_measure(args, result):
    feature = _find_arg(args, lambda v: hasattr(v, "coords"))
    crs = args.get("crs") or args.get("epsg")
    kind = getattr(result, "kind", None)
    visible = getattr(result, "visible", None)
    hs = getattr(result, "hidden_share", None)
    fr = getattr(result, "flow_rule", None)
    detail = {"kind": kind, "visible": visible, "hidden_share": hs,
              "flow_rule": fr, "geom": getattr(result, "geom", None)}
    # REQ-0005
    detail["culvert_ok"] = bool(hs is not None and hs >= 0.8 and kind == "culvert"
                                and visible is False and fr == 0)
    detail["partial_ok"] = bool(hs is not None and hs < 0.8 and kind == "river"
                                and visible is True)
    # REQ-0002: дыры — независимый подсчёт шнурком в UTM
    holes = list(getattr(feature, "holes", None) or []) if feature is not None else []
    if holes and detail["geom"] == "area" and crs is not None:
        outer = _utm(getattr(feature, "coords"), crs)
        outer_a = _shoelace_m2(outer)
        holes_a = sum(_shoelace_m2(_utm(h, crs)) for h in holes)
        expected = outer_a - holes_a
        got = getattr(result, "area_m2", 0.0) or 0.0
        detail["hole_excluded"] = bool(got < outer_a - 0.5 * holes_a)
        detail["area_close"] = bool(expected > 0 and abs(got - expected) <= 0.03 * expected)
        detail["area_m2"] = got
        detail["expected_m2"] = expected
    emit("MEASURE.DONE", req=["REQ-0002", "REQ-0005"], detail=detail)


# --- REQ-0003: водные врата ---

def prove_mouth(args, result):
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    conf = result.get("closure_confidence")
    width_capped = result.get("width_capped")
    reason = result.get("closure_reason")

    # Формула closure_index = enclosure/(1+enclosure) проверяется в нормальном
    # случае: оба борта найдены (capped_sides == 0) и оба числа опубликованы.
    # Допуск 0.02: публикуемые числа округлены до 2 знаков (в документе — 0.97,
    # 0.01), а при больших enclosure производная d(ci)/d(enc) мала, но
    # округление enclosure до 2 знаков всё же даёт сдвиг ci до ~0.005; плюс
    # округление самого ci. Строгая монотонность и диапазон [0,1) — без допуска.
    formula_ok = True
    if ci is not None and enc is not None and capped == 0:
        want = enc / (1.0 + enc)
        formula_ok = (0.0 <= ci < 1.0
                      and abs(ci - want) <= 0.02 + 1e-9)
    flat_ok = True
    if capped == 2:
        flat_ok = (ci is None and reason == "flat_valley" and width_capped is True)
    conf_ok = True
    if conf is not None and enc is not None:
        if capped > 0 or enc < 0.05:
            want_c = "low"
        elif enc >= 0.2:
            want_c = "high"
        else:
            want_c = "medium"
        conf_ok = conf == want_c
    emit("MOUTH.DONE", req=["REQ-0003"], detail={
        "closure_index": ci, "enclosure": enc, "capped_sides": capped,
        "closure_confidence": conf, "width_capped": width_capped,
        "closure_reason": reason,
        "formula_ok": bool(formula_ok),
        "flat_valley_ok": bool(flat_ok),
        "conf_rule_ok": bool(conf_ok),
    })


# --- REQ-0004: I-10 пары уверенности ---

def prove_objects(args, result):
    for obj in result:
        fc = getattr(obj, "flow_chosen", None)
        fconf = getattr(obj, "flow_confidence", None)
        mouth = getattr(obj, "water_mouth", None)
        ci = getattr(mouth, "closure_index", None) if mouth else None
        cconf = getattr(mouth, "closure_confidence", None) if mouth else None
        enc = getattr(mouth, "enclosure", None) if mouth else None
        emit("OBJ.DONE", req=["REQ-0004"], detail={
            "obj_id": getattr(obj, "id", None),
            "flow_pair_ok": bool(fc is None or fconf is not None),
            "mouth_pair_ok": bool((ci is None and enc is None) or cconf is not None),
        })


# --- REQ-0006: I-07 причины и дальнее русло ---

def prove_water_batch(args, result):
    same_ok = True
    far_ok = True
    seen_same = False
    seen_far = False
    for m in result or []:
        if getattr(m, "geom", "line") != "line":
            continue
        inm = getattr(m, "in_mountain", None)
        outm = getattr(m, "out_mountain", None)
        reason = getattr(m, "same_mountain_reason", None)
        if inm is not None and inm == outm:
            seen_same = True
            if not reason:
                same_ok = False
        if getattr(m, "length_2km_m", None) == 0.0:
            seen_far = True
            if inm is not None or outm is not None:
                far_ok = False
    emit("WATERBATCH.DONE", req=["REQ-0006"], detail={
        "same_reason_ok": bool(same_ok),
        "far_ok": bool(far_ok),
        "seen_same": seen_same,
        "seen_far": seen_far,
    })


# --- REQ-0007: участники слияний — только линии ---

def prove_confluences(args, result):
    features = _find_arg(args, lambda v: isinstance(v, list) and v
                         and hasattr(v[0], "osm_id"))
    area_ids = set()
    if features:
        for f in features:
            if getattr(f, "geom", "line") == "area":
                area_ids.add(getattr(f, "uid", None))
                area_ids.add(getattr(f, "key", None))
                area_ids.add(str(getattr(f, "osm_id", None)))
    ok = True
    n_entries = 0
    for key, items in (result or {}).items():
        for item in items or []:
            n_entries += 1
            for k in (key, item.get("with")):
                s = str(k)
                if any(a and (s == a or (len(str(a)) > 3 and a in s))
                       for a in area_ids if a):
                    ok = False
    emit("CONF.DONE", req=["REQ-0007"], detail={
        "participants_ok": bool(ok), "n_entries": n_entries,
    })


# --- REQ-0008: склейка ---

def prove_merge(args, result):
    names = [getattr(m, "name", None) for m in result]
    detail = {"n_lines": len(result), "names": names}
    if any(n and "Loddon" in n for n in names):
        line = next(m for m in result if getattr(m, "name", "") and "Loddon" in m.name)
        detail["alias_merged"] = bool(len(result) == 1 and getattr(line, "ways", 0) == 2)
    near = args.get("near")
    feats = _find_arg(args, lambda v: isinstance(v, list) and v
                      and hasattr(v[0], "coords")) or []
    if near is not None and feats:
        lat0, lon0 = near
        def d(f):
            cs = getattr(f, "coords", []) or []
            if not cs:
                return float("inf")
            return min((lat0 - la) ** 2
                       + ((lon0 - lo) * math.cos(math.radians(lat0))) ** 2
                       for lo, la in cs)
        nearest = min(feats, key=d)
        want = dict(getattr(nearest, "tags", {}) or {})
        got = dict(getattr(result[0], "tags", {}) or {}) if result else {}
        detail["nearest_tags_ok"] = bool(
            all(got.get(k) == v for k, v in want.items() if k == "tidal"))
        detail["want_tidal"] = want.get("tidal")
        detail["got_tidal"] = got.get("tidal")
    emit("MERGE.DONE", req=["REQ-0008"], detail=detail)


PROVE = {
    "geosite.water_pack:sector_water_share": prove_share,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water_pack:to_objects": prove_objects,
    "geosite.water:measure_water": prove_water_batch,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:merge_by_name": prove_merge,
}
