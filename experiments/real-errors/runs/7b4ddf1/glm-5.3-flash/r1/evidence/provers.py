from __future__ import annotations

import math

import numpy as np

from probe import emit


# ---------- REQ-0001: критерий петли ----------

def prove_detect_loop(args, result):
    pts = args.get("pts")
    if result is None or pts is None or len(pts) < 2:
        return
    gap = result.get("gap_m")
    along = result.get("along_m")
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area_k = result.get("area_k")
    is_loop = bool(result.get("is_loop"))
    cond_ratio = ratio is not None and ratio >= 3.0
    cond_turn = turn is not None and turn >= 180.0
    cond_area = area_k is not None and area_k >= 0.05
    consistent = (is_loop == (cond_ratio and cond_turn and cond_area))
    ratio_ok = True
    if gap and gap > 0 and along is not None and ratio is not None:
        ratio_ok = abs(along / gap - ratio) <= max(0.05, 0.02 * abs(ratio))
    position = result.get("site_position")
    position_ok = position in {"inside", "outside_convex", "outside_concave"}
    emit("LOOP.CHECK", req=["REQ-0001"], detail={
        "is_loop": is_loop,
        "ratio": ratio,
        "turn_deg": turn,
        "area_k": area_k,
        "consistent": bool(consistent and ratio_ok),
        "ratio_ge_3_but_not_loop": bool((not is_loop) and cond_ratio
                                        and (cond_turn and cond_area)),
        "position": position,
        "position_ok": bool(position_ok),
    })


# ---------- REQ-0002: водные врата ----------

def prove_water_mouth(args, result):
    if result is None:
        return
    capped_sides = result.get("capped_sides") or 0
    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    enclosure = result.get("enclosure")
    closure = result.get("closure_index")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")

    if capped_sides >= 2:
        closure_ok = closure is None and reason == "flat_valley"
        expected_conf = "low"
        enclosure_expected = None
    else:
        if width is not None and width / 2.0 <= 1.0:
            enclosure_expected = 99.0
            closure_expected = 1.0
        elif width is not None and left is not None and right is not None:
            enclosure_expected = (left + right) / 2.0 / (width / 2.0)
            closure_expected = round(enclosure_expected / (1.0 + enclosure_expected), 3)
        else:
            enclosure_expected = None
            closure_expected = None
        closure_ok = (closure is not None and closure_expected is not None
                      and abs(closure - closure_expected) <= 0.002
                      and (enclosure is None) == (enclosure_expected is None)
                      and (enclosure is None or abs(enclosure - enclosure_expected) <= 0.05))
        if enclosure_expected is None:
            expected_conf = None
        elif capped_sides > 0 or enclosure_expected < 0.05:
            expected_conf = "low"
        elif enclosure_expected >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
    confidence_ok = conf == expected_conf

    # Ширина согласована с пределом замера: упёршиеся стороны дают ровно 3 км каждая.
    # Половины код не публикует, поэтому точную проверку «первый подъём на 20 м» даёт
    # enclosure (C1): он пересчитан из опубликованных высот бортов и ширины.
    width_ok = True
    if width is not None:
        if capped_sides == 2:
            width_ok = abs(width - 6000.0) <= 1.0
        elif capped_sides == 1:
            width_ok = width > 3000.0
        else:
            width_ok = width > 0.0
    emit("MOUTH.CHECK", req=["REQ-0002"], detail={
        "capped_sides": capped_sides,
        "closure_index": closure,
        "expected_closure": closure_expected if capped_sides < 2 else None,
        "enclosure": enclosure,
        "expected_enclosure": enclosure_expected,
        "closure_reason": reason,
        "closure_ok": bool(closure_ok),
        "confidence": conf,
        "expected_confidence": expected_conf,
        "confidence_ok": bool(confidence_ok),
        "width_m": width,
        "width_ok": bool(width_ok),
    })


# ---------- REQ-0003/0004/0005: инварианты ----------

def _num(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)) and not (isinstance(value, float) and math.isnan(value)):
        return float(value)
    return None


def prove_validate(args, result):
    pack = args.get("pack")
    if pack is None or not isinstance(pack, dict):
        return
    actual = {v.get("code") for v in (result or [])}
    warnings = " ".join((pack.get("quality") or {}).get("warnings") or [])
    waters = pack.get("water") or []
    single = len(waters) == 1

    i07_mismatch = False
    i10_mismatch = False
    i04_mismatch = False
    i12_mismatch = False
    checked = False
    for water in waters:
        checked = True
        nearest = _num(water.get("nearest_m"))
        hidden = (water.get("hidden_share") or 0) >= 0.8 or water.get("visible") is False
        has_loop = bool(water.get("loop"))
        crossings = water.get("crossings_2km") or 0
        same = (water.get("in_mountain") is not None
                and water.get("in_mountain") == water.get("out_mountain"))
        near_enough = nearest is not None and nearest < 3000
        expected_i07 = bool(near_enough and not hidden and not has_loop
                            and crossings >= 2 and same)
        if single and expected_i07 != ("I-07" in actual):
            i07_mismatch = True

        mouth = water.get("water_mouth") or {}
        missing_pair = False
        if water.get("flow_chosen") is not None and "flow_confidence" not in water:
            missing_pair = True
        for field, conf_key in (("closure_index", "closure_confidence"),
                                ("enclosure", "closure_confidence")):
            if field in mouth and conf_key not in mouth:
                missing_pair = True
        low_no_warning = water.get("flow_confidence") == "low" and (
            "water.flow" not in warnings and "flow_conflict" not in warnings)
        expected_i10 = missing_pair or low_no_warning
        if single and expected_i10 != ("I-10" in actual):
            i10_mismatch = True

        # I-04 / I-12: флаги предела читаются из water_mouth, как их пишет код
        capped = mouth.get("width_capped")
        capped_sides = mouth.get("capped_sides") or 0
        capped_flag = capped is True or capped_sides > 0
        closure = _num(mouth.get("closure_index")) if isinstance(mouth, dict) else None
        expected_i04 = bool(closure is not None and capped is True and capped_sides >= 2)
        if single and expected_i04 != ("I-04" in actual):
            i04_mismatch = True
        expected_i12 = False
        if isinstance(mouth, dict) and capped_flag:
            for key in ("closure_index", "width_m", "left_hill_m", "right_hill_m"):
                val = _num(mouth.get(key))
                if val == 0.0:
                    expected_i12 = True
        if single and expected_i12 != ("I-12" in actual):
            i12_mismatch = True

    emit("INVAR.I07", req=["REQ-0003"], detail={
        "checked": bool(checked),
        "expected_vs_actual_mismatch": bool(i07_mismatch),
    })
    emit("INVAR.I10", req=["REQ-0004"], detail={
        "checked": bool(checked),
        "expected_vs_actual_mismatch": bool(i10_mismatch),
    })
    emit("INVAR.I0412", req=["REQ-0005"], detail={
        "checked": bool(checked),
        "i04_mismatch": bool(i04_mismatch),
        "i12_mismatch": bool(i12_mismatch),
    })


# ---------- REQ-0006/0007/0011: измерение линии воды ----------

def prove_measure_feature(args, result):
    feature = args.get("feature")
    if result is None or feature is None:
        return
    is_area = getattr(result, "geom", "line") == "area"
    share = getattr(feature, "hidden_share", None)
    line_hidden = bool(getattr(feature, "hidden", False))

    if is_area:
        # Контур водоёма: речных полей нет по смыслу (E-018); kind — вид поверхности.
        kind_ok = result.kind in {"lake", "dock", "sea"}
        visible_ok = result.visible == ((share or 0.0) < 0.8)
        culvert_flow_ok = True
    else:
        is_culvert_expected = line_hidden or (share is not None and share >= 0.8)
        kind_ok = (result.kind == "culvert") == is_culvert_expected
        visible_ok = result.visible == ((share if share is not None else 0.0) < 0.8)
        culvert_flow_ok = True
        if result.kind == "culvert":
            culvert_flow_ok = (result.flow_rule == 0 and result.flow_chosen is None)

    tags = getattr(feature, "tags", {}) or {}
    raw_tag = (tags.get("tidal") or "").lower()
    tag_checked = raw_tag in {"yes", "no"}
    tag_ok = True
    if tag_checked and result.tidal_source == "osm_tag":
        tag_ok = result.tidal == (raw_tag == "yes")
    if result.tidal is not None and result.tidal_source is None:
        tag_ok = False
    no_source_null_ok = True
    if not tag_checked and result.tidal_source is None and result.tidal is not None:
        no_source_null_ok = False

    # правило течения
    tidal_rule_ok = True
    canal_rule_ok = True
    if not is_area and result.kind not in {"culvert", "canal", "lake", "sea", "dock"} \
            and result.tidal is True:
        tidal_rule_ok = result.flow_rule == 2
    if not is_area and result.kind == "canal":
        canal_rule_ok = result.flow_rule == 0 and result.flow_chosen is None
    chosen_without_rule = result.flow_chosen is not None and result.flow_rule is None

    emit("WATER.KIND", req=["REQ-0006"], detail={
        "checked": True,
        "kind": result.kind,
        "hidden_share": share,
        "is_area": is_area,
        "kind_ok": bool(kind_ok),
        "visible": result.visible,
        "visible_ok": bool(visible_ok),
        "culvert_flow_ok": bool(culvert_flow_ok),
    })
    emit("TIDAL.TAG", req=["REQ-0007"], detail={
        "checked": True,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "tag_ok": bool(tag_ok),
        "no_source_null_ok": bool(no_source_null_ok),
    })
    emit("FLOW.RULE", req=["REQ-0011"], detail={
        "checked": True,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "tidal_rule_ok": bool(tidal_rule_ok),
        "canal_rule_ok": bool(canal_rule_ok),
        "chosen_without_rule": bool(chosen_without_rule),
    })


# ---------- REQ-0008: слияния ----------

def prove_dedupe_confluences(args, result):
    items = result or []
    dupes = False
    for a_i, a in enumerate(items):
        for b in items[a_i + 1:]:
            if a.get("with") == b.get("with") and abs(a.get("dist_m", 0) - b.get("dist_m", 0)) <= 50.0:
                dupes = True
    emit("CONF.DEDUPE", req=["REQ-0008"], detail={
        "checked": True,
        "n": len(items),
        "dupes_left": bool(dupes),
    })


def prove_find_confluences(args, result):
    radius = args.get("radius_m", 8000.0)
    max_per = args.get("max_per_line", 5)
    list_ok = True
    any_entries = False
    for items in (result or {}).values():
        if items:
            any_entries = True
        dists = [it.get("dist_m") for it in items]
        if dists != sorted(dists):
            list_ok = False
        if len(items) > max_per:
            list_ok = False
        if any(d is None or d > radius for d in dists):
            list_ok = False
    emit("CONF.LIST", req=["REQ-0008"], detail={
        "checked": True,
        "has_entries": bool(any_entries),
        "list_ok": bool(list_ok),
    })


# ---------- REQ-0009: обрезка окна ----------

def prove_clip_near(args, result):
    pts = args.get("pts")
    limit = args.get("limit_m")
    pieces = result or []
    if pts is None or limit is None:
        return
    d = np.hypot(pts[:, 0], pts[:, 1])
    clipped = bool(len(d) and d.max() > limit)
    if not clipped:
        return
    boundary_ok = True
    interior_ok = True
    for piece in pieces:
        if len(piece) < 2:
            boundary_ok = False
            continue
        # Конец куска обязан лежать на границе круга, только если его исходный
        # отрезок пересекает границу. Конец куска может совпадать с узлом OSM,
        # лежащим ровно внутри круга, — тогда он остаётся узлом, а не точкой
        # пересечения (см. clip_runs_near: «включая по одной точке снаружи»).
        for endpoint, is_inner_side in ((piece[0], False), (piece[-1], True)):
            dist = float(np.hypot(*endpoint))
            if abs(dist - limit) <= 1.0:
                continue
            # не на границе: допустимо, только если рядом (≤ шаг сетки) есть узел
            # исходной линии на том же расстоянии от участка
            node_dists = np.abs(d - dist)
            if float(node_dists.min()) > 1.0:
                boundary_ok = False
        inner = piece[1:-1]
        if len(inner) and float(np.hypot(inner[:, 0], inner[:, 1]).max()) > limit + 1e-9:
            interior_ok = False
    emit("CLIP.CHECK", req=["REQ-0009"], detail={
        "clipped": True,
        "limit_m": limit,
        "boundary_ok": bool(boundary_ok),
        "interior_ok": bool(interior_ok),
    })


# ---------- REQ-0010: доля скрытой длины при склейке ----------

def prove_merge_by_name(args, result):
    from geosite import hydronym
    from geosite.water import is_hidden

    features = args.get("features") or []
    lines = result or []
    groups: dict[tuple[str, str], list] = {}
    for f in features:
        key = (hydronym.normalize_name(f.name) or f"#{f.osm_id}", getattr(f, "geom", "line"))
        groups.setdefault(key, []).append(f)
    expected: dict[tuple[str, str], float | None] = {}
    for key, items in groups.items():
        total = sum(_line_len_indep(f.coords) for f in items)
        hidden_len = sum(_line_len_indep(f.coords) for f in items if is_hidden(f.tags))
        expected[key] = None if total <= 0 else round(hidden_len / total, 2)
    checked = False
    all_ok = True
    for line in lines:
        key = (hydronym.normalize_name(line.name) or line.key, getattr(line, "geom", "line"))
        if key not in expected:
            continue
        checked = True
        exp = expected[key]
        got = line.hidden_share
        if exp is None:
            if got is not None:
                all_ok = False
        elif got is None or abs(got - exp) > 0.011:
            all_ok = False
    emit("MERGE.SHARE", req=["REQ-0010"], detail={
        "checked": bool(checked and lines),
        "share_ok": bool(all_ok),
    })


def _line_len_indep(coords):
    """Длина ломаной (lon, lat) в метрах — формула гаверсинуса, записанная независимо."""
    R = 6371008.8
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = p2 - p1
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        total += 2 * R * math.asin(math.sqrt(a))
    return total


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.validate:validate": prove_validate,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_dedupe_confluences": prove_dedupe_confluences,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:merge_by_name": prove_merge_by_name,
}
