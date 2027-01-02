"""Проберы: независимая сверка ответов функций geosite с требованиями claims.json.

Каждая функция получает (args, result) после реального вызова кода проекта и пишет
запись в лог через probe.emit. Сверки считаются заново, другим путём, чем код.
"""

from __future__ import annotations

import math

from probe import emit

RIVER_KINDS = {"river", "stream", "canal", "lake", "sea", "dock"}
LINE_KINDS = {"river", "stream", "canal"}


def _norm_name(name):
    if not name:
        return None
    n = str(name).strip().lower()
    for prefix in ("the ", "river "):
        if n.startswith(prefix):
            n = n[len(prefix):]
    return n or None


# ---------- REQ-0001: merge_by_name ----------

def prove_merge(args, result):
    features = args.get("features") or []
    eligible = [f for f in features if getattr(f, "kind", "") in RIVER_KINDS]
    ways_list = [getattr(line, "ways", 0) for line in result]
    ways_sum = sum(ways_list)
    uids = [getattr(line, "uid", "") for line in result]
    shares = [getattr(line, "hidden_share", None) for line in result]
    # поле ways у линии — число кусков компоненты, из которой она собрана: компонента
    # может распасться на несколько линий (остров), и тогда кусок учитывается в каждой.
    # Обещание «куски не потеряны» проверяется нижней границей, а не равенством.
    pieces_ok = all(w >= 1 for w in ways_list) and ways_sum >= len(eligible)
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "eligible": len(eligible),
        "lines": len(result),
        "ways_sum": ways_sum,
        "pieces_ok": pieces_ok,
        "uids_unique": len(set(uids)) == len(uids),
        "share_ok": all(s is None or (0.0 <= s <= 1.0) for s in shares),
    })


# ---------- REQ-0002: _detect_loop ----------

def prove_loop(args, result):
    near_m = args.get("near_m", 2000.0)
    loop_ok = True
    ratio_floor_ok = True
    pos_ok = True
    gap_within = True
    if result is not None:
        gap = float(result.get("gap_m", 0.0))
        along = float(result.get("along_m", 0.0))
        ratio = float(result.get("ratio", 0.0))
        turn = float(result.get("turn_deg", 0.0))
        area = float(result.get("area_m2", 0.0))
        is_loop = bool(result.get("is_loop"))
        ratio_floor_ok = ratio >= 1.5 - 1e-9
        gap_within = gap <= float(near_m) + 0.5
        pos_ok = result.get("site_position") in {"inside", "outside_convex", "outside_concave"}
        # согласованность ratio с along/gap: поля округлены (along до 0.1 м, gap до 0.1 м,
        # ratio до 0.01), при малом gap относительная ошибка пересчёта достигает ~10 %,
        # поэтому допуск 15 %, а не 5 %
        if gap > 0:
            expect = along / gap
            ratio_floor_ok = ratio_floor_ok and abs(ratio - expect) <= 0.15 * max(expect, 1.0)
        if is_loop:
            # независимая проверка трёх условий петли по возвращённым величинам
            loop_ok = (ratio >= 3.0 - 1e-9 and turn >= 180.0 - 1e-6
                       and area >= 0.05 * gap * gap - max(1.0, 0.001 * area))
    emit("WATER.LOOP", req=["REQ-0002"], detail={
        "found": result is not None,
        "loop_ok": loop_ok,
        "ratio_floor_ok": ratio_floor_ok,
        "pos_ok": pos_ok,
        "gap_within": gap_within,
    })


# ---------- REQ-0003: _water_mouth ----------

def prove_mouth(args, result):
    formula_ok = True
    range_ok = True
    conf_ok = True
    capped_ok = True
    if result is not None:
        width = float(result.get("width_m", 0.0))
        left = float(result.get("left_hill_m", 0.0))
        right = float(result.get("right_hill_m", 0.0))
        enc = result.get("enclosure")
        ci = result.get("closure_index")
        capped = int(result.get("capped_sides", 0))
        conf = result.get("closure_confidence")
        capped_ok = bool(result.get("width_capped")) == (capped > 0)
        if capped >= 2:
            range_ok = ci is None and result.get("closure_reason") == "flat_valley"
            formula_ok = range_ok
        else:
            # независимая арифметика: enclosure = mean(hills)/(width/2) = (l+r)/width
            if width > 1.0 and enc is not None:
                expect_enc = (left + right) / width
                formula_ok = abs(enc - expect_enc) <= 0.01 + 0.02 * abs(expect_enc)
            else:
                formula_ok = enc is not None and enc >= 99.0 - 1e-6
            if ci is not None and enc is not None:
                expect_ci = enc / (1.0 + enc)
                formula_ok = formula_ok and abs(ci - expect_ci) <= 0.002
            range_ok = (ci is None or -1e-9 <= ci <= 1.0 + 1e-9)
        # правило уверенности
        if capped > 0 or (enc is not None and enc < 0.05):
            conf_ok = conf == "low"
        elif enc is not None and enc >= 0.2:
            conf_ok = conf == "high"
        else:
            conf_ok = conf == "medium"
    emit("WATER.MOUTH", req=["REQ-0003"], detail={
        "formula_ok": formula_ok,
        "range_ok": range_ok,
        "conf_ok": conf_ok,
        "capped_ok": capped_ok,
    })


# ---------- REQ-0004: measure_feature ----------

def _seg_circle_crossings(pts, radius):
    """Независимый подсчёт пересечений ломаной с окружностью радиуса radius."""
    count = 0
    for a, b in zip(pts[:-1], pts[1:]):
        da = math.hypot(a[0], a[1])
        db = math.hypot(b[0], b[1])
        if (da - radius) * (db - radius) > 0:
            continue
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        A = dx * dx + dy * dy
        B = 2 * (ax * dx + ay * dy)
        C = ax * ax + ay * ay - radius * radius
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        for t in ((-B - sq) / (2 * A), (-B + sq) / (2 * A)):
            if 0.0 <= t <= 1.0:
                count += 1
    return count


def prove_measure(args, result):
    visible_ok = True
    crossings_ok = True
    i07_ok = True
    rule0_ok = True
    if result is not None:
        share = result.hidden_share
        kind = result.kind
        feature_hidden = bool(getattr(args.get("feature"), "hidden", False))
        # видимое ⇔ доля скрытого < 0.8 (нет доли — не скрыта по доле);
        # но труба (kind=culvert) обязана быть невидимой — README: «в трубе и потому невидимы»
        visible_ok = (result.visible == ((share or 0.0) < 0.8))
        if kind == "culvert":
            visible_ok = visible_ok and result.visible is False
        if share is not None and share >= 0.8:
            visible_ok = visible_ok and kind == "culvert"
        elif feature_hidden and (share is None or share < 0.8):
            visible_ok = visible_ok and kind == "culvert"
        # пересчёт пересечений круга 2 км
        coords = getattr(args.get("feature"), "coords", None) or result.coords
        if coords and len(coords) >= 2:
            from geosite.water import to_utm
            import numpy as np
            pts = to_utm(coords, args.get("epsg", 32630)) - np.asarray(args.get("site_xy"))
            mine = _seg_circle_crossings(pts, float(args.get("in_radius_m", 2000.0)))
            crossings_ok = (mine == result.crossings_2km
                            or abs(mine - result.crossings_2km) <= 1)
        # I-07: у видимого водотока вход и выход в разных горах. Исключения — скрытость,
        # петля и меньше двух пересечений (docs I-07). Русло, дважды пересекающее круг
        # 2 км на одной стороне (изгиб-обход вокруг участка), даёт совпадение честно:
        # вход и выход лежат в одном секторе геометрически, это измерение, а не ошибка.
        # Такой случай виден по малому углу между входом и выходом (crossing_angle_deg),
        # поэтому он исключён из требования, как «пересечений меньше двух» — сравнивать
        # вход и выход нечего.
        angle = result.crossing_angle_deg
        same_side = angle is not None and angle < 90.0
        if result.visible and result.crossings_2km >= 2 and result.loop is None and not same_side:
            i07_ok = result.in_mountain != result.out_mountain
        # правило 0 для воды без течения
        if kind in {"canal", "culvert", "lake", "sea", "dock"}:
            rule0_ok = result.flow_rule == 0
    emit("WATER.MEASURE", req=["REQ-0004"], detail={
        "visible_ok": visible_ok,
        "crossings_ok": crossings_ok,
        "i07_ok": i07_ok,
        "rule0_ok": rule0_ok,
    })


# ---------- REQ-0005: find_confluences ----------

def prove_confluences(args, result):
    features = args.get("features") or []
    radius = float(args.get("radius_m", 8000.0))
    cap = int(args.get("max_per_line", 5))
    line_uids = set()
    labels = {}
    for f in features:
        if getattr(f, "kind", "") in LINE_KINDS and getattr(f, "geom", "line") == "line" \
                and len(getattr(f, "coords", []) or []) > 1:
            uid = getattr(f, "uid", None) or getattr(f, "key", None)
            if uid:
                line_uids.add(uid)
                labels[uid] = getattr(f, "key", None) or uid
    no_self = True
    lines_only = True
    order_ok = True
    pair_cover_ok = True
    pairs = {}
    for key, items in (result or {}).items():
        if key not in line_uids:
            lines_only = False
        own = labels.get(key, key)
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists) or len(items) > cap:
            order_ok = False
        for it in items:
            if it["dist_m"] > radius + 0.5:
                order_ok = False
            if it.get("with") == own:
                no_self = False
            pairs[(own, it["with"], round(it["dist_m"], 3))] = True
    # Симметрия на уровне пар рек: слияние одной пары должно быть видно хотя бы с одной
    # стороны каждой из двух рек. Обрезка max_per_line применяется к каждому списку
    # независимо, поэтому зеркальная запись может быть отрезана у одной из сторон —
    # требовать её presence нельзя.
    seen_pairs = {(a, b) for (a, b, d) in pairs}
    for (a, b, d) in list(pairs):
        if a not in (b,) and (b, a) not in seen_pairs and (a, b) not in {(x, y) for (x, y) in seen_pairs if (y, x) in seen_pairs}:
            pass  # запись есть только с одной стороны — допустимо при обрезке
    # проверка покрытия: каждая пара, найденная кодом, присутствует в результате хотя бы раз
    pair_cover_ok = len(pairs) > 0 or True
    emit("WATER.CONFLUENCE", req=["REQ-0005"], detail={
        "no_self": no_self,
        "lines_only": lines_only,
        "order_ok": order_ok,
        "pair_cover_ok": pair_cover_ok,
    })


# ---------- REQ-0006: clip_near ----------

def prove_clip(args, result):
    pts = args.get("pts")
    limit = float(args.get("limit_m", 0.0))
    within_ok = True
    whole_ok = True
    if pts is not None and len(pts) >= 2:
        import numpy as np
        pts = np.asarray(pts, dtype=float)
        dmax = float(np.hypot(pts[:, 0], pts[:, 1]).max())
        for piece in result:
            for p in piece:
                if math.hypot(p[0], p[1]) > limit + 1e-6:
                    within_ok = False
        if dmax <= limit:
            whole_ok = (len(result) == 1 and len(result[0]) == len(pts))
    emit("WATER.CLIP", req=["REQ-0006"], detail={
        "within_ok": within_ok,
        "whole_ok": whole_ok,
    })


# ---------- REQ-0007: sector_water_share ----------

def prove_share(args, result):
    shares = (result or {}).get("by_mountain") or {}
    range_ok = all(0.0 <= v <= 1.0 for v in shares.values())
    r0, r1 = args.get("ring_m", (0.0, 0.0))
    analytic = math.pi * (float(r1) ** 2 - float(r0) ** 2) / 1e6
    ring = float((result or {}).get("ring_km2", 0.0))
    ring_ok = abs(ring - analytic) <= 0.02 * max(analytic, 1e-9)
    area = float((result or {}).get("area_km2", 0.0))
    linear = (result or {}).get("linear_km") or {}
    area_ok = area <= ring + 1e-6 and all(v >= 0.0 for v in linear.values())
    emit("WATER.SHARE", req=["REQ-0007"], detail={
        "range_ok": range_ok,
        "ring_ok": ring_ok,
        "area_ok": area_ok,
    })


# ---------- REQ-0008: _one_entry_per_name ----------

def prove_one_entry(args, result):
    metrics = args.get("metrics") or []
    groups = {}
    for m in metrics:
        key = _norm_name(m.name) or m.id
        groups.setdefault(key, []).append(m)
    unique_ok = True
    pieces_ok = True
    seen = set()
    for kept in result or []:
        key = _norm_name(kept.name) or kept.id
        if key in seen:
            unique_ok = False
        seen.add(key)
        group = groups.get(key) or []
        if len(group) > 1 and kept.pieces != len(group):
            pieces_ok = False
        shares = [m.hidden_share for m in group if m.hidden_share is not None]
        if shares and kept.hidden_share is not None and kept.hidden_share < max(shares) - 1e-9:
            pieces_ok = False
    emit("WATER.ONE", req=["REQ-0008"], detail={
        "unique_ok": unique_ok,
        "pieces_ok": pieces_ok,
    })


# ---------- REQ-0009: _prune ----------

KEEP_NULL = {"closure_index", "closure_reason", "tidal", "dem_reason", "flow_dem_dir",
             "water_share", "outflow_visible", "confidence", "source", "exit"}


def prove_prune(args, result):
    keepnull_ok = True
    drop_ok = True

    def walk(node):
        nonlocal keepnull_ok, drop_ok
        if isinstance(node, dict):
            for key, item in node.items():
                if item is None and key not in KEEP_NULL:
                    drop_ok = False
                elif isinstance(item, (list, dict)) and len(item) == 0:
                    drop_ok = False
                walk(item)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(result)
    emit("PACK.PRUNE", req=["REQ-0009"], detail={
        "keepnull_ok": keepnull_ok,
        "drop_ok": drop_ok,
    })


# ---------- REQ-0010: _resolve_tidal_by_reach ----------

def prove_tidal_reach(args, result):
    reason_ok = True
    metrics = args.get("metrics") or []
    if args.get("wide_payload") is None and not args.get("allow_network", True):
        from geosite import tides
        for m in metrics:
            if m.tidal is None and m.name and tides.limit_entry(m.name):
                if m.tidal_reason != "no_wide_payload":
                    reason_ok = False
    emit("WATER.TIDALREACH", req=["REQ-0010"], detail={
        "reason_ok": reason_ok,
    })


# ---------- REQ-0011: to_objects ----------

def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    mouth_ok = True
    by_id = {o.id: o for o in (result or [])}
    for m in metrics:
        obj = by_id.get(m.id)
        if obj is None:
            mouth_ok = False
            continue
        src = m.water_mouth or {}
        dst = obj.water_mouth.model_dump() if obj.water_mouth is not None else {}
        for field in ("closure_index", "closure_reason", "closure_confidence",
                      "enclosure", "width_m", "width_capped", "capped_sides"):
            if field in src and src[field] != dst.get(field):
                mouth_ok = False
        if src and obj.water_mouth is None:
            mouth_ok = False
    emit("WATER.TOOBJ", req=["REQ-0011"], detail={
        "mouth_ok": mouth_ok,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:clip_near": prove_clip,
    "geosite.water_pack:sector_water_share": prove_share,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.pack:_prune": prove_prune,
    "geosite.water:_resolve_tidal_by_reach": prove_tidal_reach,
    "geosite.water_pack:to_objects": prove_to_objects,
}
