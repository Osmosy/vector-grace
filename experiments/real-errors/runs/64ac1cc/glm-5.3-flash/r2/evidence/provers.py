"""Проферы: снимают записи в лог после вызовов функций geosite.water / geosite.validate."""

from __future__ import annotations

import math

from probe import emit


def _norm_name(name):
    """Нормализация имени водотока своим путём: без модулей проекта."""
    if not name:
        return None
    n = str(name).strip().lower()
    for prefix in ("river ", "река ", "the "):
        if n.startswith(prefix):
            n = n[len(prefix):]
    return n.split(";")[0].strip() or None


def _hav_m(a, b):
    """Расстояние между точками (lon, lat) в метрах, своя реализация."""
    lon1, lat1 = a
    lon2, lat2 = b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000.0 * math.asin(math.sqrt(h))


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    names = [_norm_name(f.name) for f in features]
    raw_names = [f.name for f in features]
    if len(features) == 2 and names[0] == names[1] and raw_names[0] != raw_names[1]:
        one = len(result) == 1
        ways = result[0].ways if result else 0
        emit("MERGE.ALIAS", req=["REQ-0003"],
             detail={"one_line": bool(one), "ways_gte2": bool(ways >= 2),
                     "names": sorted(raw_names)})
    if len(features) == 2 and names[0] != names[1]:
        emit("MERGE.DIFF", req=["REQ-0003"],
             detail={"two_lines": bool(len(result) == 2), "names": sorted(raw_names)})
    if names and len(set(n for n in names if n)) == 1 and len(features) >= 2:
        pieces = [f.coords for f in features]
        gaps = []
        for i in range(len(pieces)):
            for j in range(i + 1, len(pieces)):
                d = min(_hav_m(a, b) for a in (pieces[i][0], pieces[i][-1])
                        for b in (pieces[j][0], pieces[j][-1]))
                gaps.append(d)
        if gaps and max(gaps) > 150.0:
            uids = [m.uid for m in result]
            emit("MERGE.UIDS", req=["REQ-0003"],
                 detail={"at_least_two": bool(len(result) >= 2),
                         "uids_unique": bool(len(set(uids)) == len(uids) and uids),
                         "max_gap_m": round(max(gaps), 1)})
    near = args.get("near")
    if near is not None and len(features) == 2:
        lat0, lon0 = near
        dists = []
        for f in features:
            dists.append(min(_hav_m((c[0], c[1]), (lon0, lat0)) for c in f.coords))
        nearest = features[dists.index(min(dists))]
        want = (nearest.tags or {}).get("tidal")
        got = result[0].tags.get("tidal") if result else None
        emit("MERGE.TAGS_NEAR", req=["REQ-0004"],
             detail={"tidal_of_nearest": bool(got == want and want is not None),
                     "want": want})
    if near is None and len(features) == 2:
        only = features[0].tags.get("tunnel") is not None and features[1].tags.get("tunnel") is None
        got = result[0].tags.get("tunnel") if result else "x"
        emit("MERGE.TAGS_COMMON", req=["REQ-0004"],
             detail={"tunnel_dropped": bool(only and got is None)})


def prove_loop_confidence(args, result):
    margins, confidence = result
    if not isinstance(margins, dict) or set(margins) != {"ratio", "turn", "area"}:
        emit("LOOPCONF.RULE", req=["REQ-0002"], detail={"ok": False, "src": "shape"})
        return
    # правило сверяется с аргументами, если они дошли; иначе — с собственными margins,
    # которые сами определены как превышения над порогами 3 / 180 / 0.05
    ratio = args.get("ratio")
    turn = args.get("turn_deg")
    area_k = args.get("area_k")
    if ratio is not None and turn is not None and area_k is not None:
        want_margins = {"ratio": ratio / 3.0 - 1.0, "turn": turn / 180.0 - 1.0,
                        "area": area_k / 0.05 - 1.0}
        worst = min(want_margins.values())
        ok = all(abs(margins[k] - round(v, 3)) < 2e-3 for k, v in want_margins.items())
    else:
        worst = min(margins.values())
        ok = True
    want = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    ok = bool(ok and confidence == want)
    emit("LOOPCONF.RULE", req=["REQ-0002"],
         detail={"ok": ok, "confidence": confidence, "worst": round(worst, 4)})


def prove__detect_loop(args, result):
    # пороги петли — константы модуля; снимаем их значения рядом с каждым замером
    from geosite import water as _w
    emit("LOOP.THRESHOLD", req=["REQ-0001"],
         detail={"min_ratio": float(_w.LOOP_MIN_RATIO),
                 "min_turn": float(_w.LOOP_MIN_TURN_DEG),
                 "min_area_k": float(_w.LOOP_MIN_AREA_K)})
    pts = args.get("pts")
    if pts is None or len(pts) < 3:
        return
    pts = [[float(x), float(y)] for x, y in pts]
    ax, ay = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
    collinear = all(abs((p[0] - pts[0][0]) * ay - (p[1] - pts[0][1]) * ax) < 1e-6 for p in pts)
    if collinear:
        emit("LOOP.STRAIGHT", req=["REQ-0001"], detail={"is_none": bool(result is None)})
        return
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    ds = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
    mean_d = sum(ds) / len(ds)
    # кольцо: не меньше 90% точек лежат на одной окружности (перешеек выпадает)
    on_circle = sum(1 for d in ds if abs(d - mean_d) <= 0.05 * mean_d) / len(ds) >= 0.9
    if on_circle:
        is_loop = bool(result and result.get("is_loop") is True)
        emit("LOOP.CIRCLE", req=["REQ-0001"],
             detail={"is_loop": is_loop,
                     "ratio_gte3": bool(result and result.get("ratio", 0) >= 3.0),
                     "turn_gte180": bool(result and result.get("turn_deg", 0) >= 180.0),
                     "area_gte005": bool(result and result.get("area_k", 0) >= 0.05),
                     "ratio": (result or {}).get("ratio")})
        return
    span_x = max(p[0] for p in pts) - min(p[0] for p in pts)
    span_y = max(p[1] for p in pts) - min(p[1] for p in pts)
    if span_x > 5 * span_y:
        no_loop = bool(result is None or result.get("is_loop") is not True)
        emit("LOOP.GENTLE", req=["REQ-0001"],
             detail={"no_loop": no_loop, "ratio": (result or {}).get("ratio")})


def prove__water_mouth(args, result):
    if not result:
        return
    grid = args.get("grid")
    data = getattr(grid, "data", None)
    flat = data is not None and float(data.max()) == float(data.min())
    if flat:
        emit("MOUTH.FLAT", req=["REQ-0006"],
             detail={"null_closure": bool(result.get("closure_index") is None),
                     "reason_flat": bool(result.get("closure_reason") == "flat_valley"),
                     "capped2": bool(result.get("capped_sides") == 2)})
    elif result.get("capped_sides") == 0 and result.get("closure_index") is not None:
        emit("MOUTH.V", req=["REQ-0006"],
             detail={"closure_gte07": bool(result["closure_index"] >= 0.7),
                     "not_capped": bool(result.get("width_capped") is False),
                     "closure": result["closure_index"]})
    enc, ci = result.get("enclosure"), result.get("closure_index")
    if enc is not None and ci is not None:
        emit("MOUTH.FORMULA", req=["REQ-0006"],
             detail={"ok": bool(abs(ci - round(enc / (1.0 + enc), 3)) < 1e-9),
                     "enclosure": enc})
    capped = result.get("capped_sides") or 0
    if enc is not None or capped > 0:
        want = "low" if (capped > 0 or (enc is not None and enc < 0.05)) else \
               ("high" if (enc or 0.0) >= 0.2 else "medium")
        emit("MOUTH.CONF", req=["REQ-0006"],
             detail={"ok": bool(result.get("closure_confidence") == want),
                     "want": want})


def prove_clip_near(args, result):
    pts = args.get("pts")
    limit = args.get("limit_m")
    if pts is None or not result:
        return
    dmax = max(math.hypot(float(p[0]), float(p[1])) for p in pts)
    if dmax <= limit:
        return
    ok = all(abs(math.hypot(float(p[0][0]), float(p[0][1])) - limit) < 1.0
             and abs(math.hypot(float(p[-1][0]), float(p[-1][1])) - limit) < 1.0
             for p in result)
    emit("CLIP.BOUNDARY", req=["REQ-0007"],
         detail={"ok": bool(ok), "limit_m": float(limit)})


def prove_find_confluences(args, result):
    features = args.get("features") or []
    area_labels = set()
    for f in features:
        if getattr(f, "geom", "line") == "area":
            area_labels.add(f.name or f"osm-{f.osm_type}-{f.osm_id}")
    if area_labels:
        bad = any(item.get("with") in area_labels
                  for items in result.values() for item in items)
        emit("CONF.AREA", req=["REQ-0008"], detail={"no_area_partner": bool(not bad)})
    cap = args.get("max_per_line", 5)
    ok = True
    counts = []
    for items in result.values():
        counts.append(len(items))
        if items != sorted(items, key=lambda it: it["dist_m"]) or len(items) > cap:
            ok = False
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                if a["with"] == b["with"] and abs(a["dist_m"] - b["dist_m"]) <= 50.0:
                    ok = False
    if result:
        emit("CONF.DEDUPE", req=["REQ-0008"],
             detail={"single": bool(min(counts) == 1), "sorted": bool(ok),
                     "within_cap": bool(ok), "counts": sorted(counts)})


def prove_measure_feature(args, result):
    if result is None:
        return
    share = result.hidden_share
    if result.geom == "area":
        no_river = all(getattr(result, k) is None for k in
                       ("in_mountain", "out_mountain", "bend", "bend_kind", "loop",
                        "water_mouth", "flow_chosen", "flow_rule", "tidal"))
        emit("WATER.AREA", req=["REQ-0010"],
             detail={"no_river_fields": bool(no_river),
                     "has_area": bool(result.area_m2 is not None),
                     "has_side": bool(result.nearest_azimuth_deg is not None
                                      and result.nearest_mountain is not None)})
        return
    if share is not None and share >= 0.8:
        emit("WATER.CULVERT", req=["REQ-0005"],
             detail={"kind_culvert": bool(result.kind == "culvert"),
                     "visible_false": bool(result.visible is False),
                     "share": share})
    if share is not None and share < 0.8:
        emit("WATER.VISIBLE", req=["REQ-0005"],
             detail={"ok": bool(result.kind != "culvert" and result.visible is True),
                     "share": share})
    if result.tidal is None and result.tidal_source is None:
        emit("WATER.TIDAL_NONE", req=["REQ-0011"],
             detail={"tidal_null": True, "no_source": True, "name": result.name})
    if result.tidal is True and result.tidal_source == "osm_tag":
        emit("WATER.TIDAL_TAG", req=["REQ-0011"],
             detail={"tidal_true": True, "source_osm": True, "name": result.name})
    # I-07b: причина пишется в самом объекте; после «вне круга выборки» горы и flow
    # обнулены, поэтому различаем случаи по same_mountain_reason, а не по горам
    reason = result.same_mountain_reason
    if reason == "вне круга выборки":
        emit("WATER.I07B", req=["REQ-0009"],
             detail={"reason": reason,
                     "mountains_null": bool(result.in_mountain is None
                                            and result.out_mountain is None),
                     "flow_null": bool(result.flow_chosen is None
                                       and result.flow_confidence is None),
                     "conf_low": False, "name": result.name})
    elif reason:
        emit("WATER.I07B", req=["REQ-0009"],
             detail={"reason": reason,
                     "mountains_null": bool(result.in_mountain is None),
                     "flow_null": False,
                     "conf_low": bool(result.flow_confidence == "low"),
                     "name": result.name})
    elif result.in_mountain and result.in_mountain == result.out_mountain:
        # совпадение без причины: по I-07a это нарушение, а не объяснённое совпадение
        emit("WATER.I07B", req=["REQ-0009"],
             detail={"reason": None, "same_mountains": True,
                     "length_2km_m": result.length_2km_m,
                     "crossing_angle_deg": result.crossing_angle_deg,
                     "name": result.name})


def prove__one_entry_per_name(args, result):
    metrics = args.get("metrics") or []
    groups = {}
    for m in metrics:
        key = f"{_norm_name(m.name) or m.id}|{m.geom}"
        groups.setdefault(key, []).append(m)
    got = {}
    for m in result:
        key = f"{_norm_name(m.name) or m.id}|{m.geom}"
        got.setdefault(key, []).append(m)
    ok = set(got) == set(groups) and all(len(v) == 1 for v in got.values())
    if ok:
        for key, items in got.items():
            m = items[0]
            src = groups[key]
            if m.pieces != len(src):
                ok = False
            shares = [x.hidden_share for x in src if x.hidden_share is not None]
            if shares and m.hidden_share != max(shares):
                ok = False
    emit("ONEENTRY.RULE", req=["REQ-0012"],
         detail={"ok": bool(ok), "groups": len(groups)})


def prove_validate(args, result):
    pack = args.get("pack") or {}
    water = (pack.get("water") or [None])[0]
    if not water:
        return
    codes = {v["code"] for v in result}
    visible = water.get("visible")
    same = bool(water.get("in_mountain") and water.get("in_mountain") == water.get("out_mountain"))
    length = water.get("length_2km_m")
    angle = water.get("crossing_angle_deg")
    long_course = (isinstance(length, (int, float)) and length >= 500
                   and isinstance(angle, (int, float)) and angle >= 30
                   and water.get("geom", "line") == "line")
    if same and long_course and visible is True:
        # оба факта в одной записи: тот же пакет с visible=false не должен давать нарушение
        pack2 = {**pack, "water": [{**water, "visible": False}]}
        codes2 = {v["code"] for v in V_validate(pack2)}
        emit("VALID.I07A", req=["REQ-0013"],
             detail={"violation_when_visible": bool("I-07" in codes),
                     "no_violation_hidden": bool("I-07" not in codes2),
                     "length_2km_m": length})
    elif same and long_course and visible is False:
        emit("VALID.I07A", req=["REQ-0013"],
             detail={"violation_when_visible": None,
                     "no_violation_hidden": bool("I-07" not in codes),
                     "length_2km_m": length})


def V_validate(pack):
    """Повторный вызов валидатора своим путём — через публичную функцию модуля."""
    from geosite.validate import validate as _v
    return _v(pack)


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove__detect_loop,
    "geosite.water:_water_mouth": prove__water_mouth,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_one_entry_per_name": prove__one_entry_per_name,
    "geosite.validate:validate": prove_validate,
}
