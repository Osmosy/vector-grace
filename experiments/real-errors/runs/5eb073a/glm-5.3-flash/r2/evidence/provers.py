from probe import emit

import math


def _b(v):
    """Лог должен содержать обычные Python-значения, а не numpy-скаляры."""
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    if hasattr(v, "item"):
        return v.item()
    return bool(v)


# --- REQ-0001/0002/0003: калибровка; сверка пересчитанным по документации правилом ---

BLIND_OSM, BLIND_WC, BLIND_RATIO = 0.005, 0.01, 0.25
SECTOR_TOL, RING_TOL = 0.03, 0.01


def _blind(osm, wc):
    return osm < BLIND_OSM or osm < BLIND_RATIO * wc


def prove_choose(args, result):
    osm = float(args.get("osm"))
    wc = float(args.get("wc"))
    reason = args.get("reason")
    blind = _blind(osm, wc)
    wc_ok = wc >= BLIND_WC
    replaceable = reason in {"axis_line", "stale_osm"}
    chosen = float(result)
    emit("CALIB.CHOOSE", req=["REQ-0001"], detail={
        "osm": osm, "wc": wc, "reason": reason,
        "blind": _b(blind), "wc_ok": _b(wc_ok),
        "chosen": chosen,
        "chosen_is_wc": _b(abs(chosen - wc) < 1e-9),
        "chosen_is_osm": _b(abs(chosen - osm) < 1e-9),
        # независимая проверка: подмена допустима только при blind + replaceable + wc_ok
        "swap_allowed": _b(blind and replaceable and wc_ok),
        "swap_legal": _b((abs(chosen - wc) < 1e-9) <= (blind and replaceable and wc_ok)),
    })


def prove_reason(args, result):
    osm = float(args.get("osm"))
    wc = float(args.get("wc"))
    linear = args.get("linear_km")
    tidal = bool(args.get("tidal"))
    built = args.get("built_share")
    diff = osm - wc
    within = abs(diff) <= SECTOR_TOL
    blind = osm < BLIND_OSM and wc >= BLIND_WC
    linear_ok = (linear or 0.0) >= 0.3
    shadow_conditions = (built or 0.0) >= 0.6 and abs(diff) <= 0.10
    expected = None
    if not within:
        if blind:
            expected = "axis_line" if linear_ok else "stale_osm"
        elif diff < 0:
            expected = "shadow" if shadow_conditions else "stale_osm"
        else:
            expected = "tidal_flat" if tidal else "stale_osm"
    emit("CALIB.REASON", req=["REQ-0002"], detail={
        "osm": osm, "wc": wc, "diff": diff,
        "within_tolerance": _b(within),
        "reason_is_none": _b(result is None),
        "blind": _b(blind), "linear_ok": _b(linear_ok),
        "diff_negative": _b(diff < 0), "diff_positive": _b(diff > 0),
        "tidal": _b(tidal), "shadow_conditions": _b(shadow_conditions),
        "reason": result,
        "matches_doc": _b(result == expected),
    })


def prove_confidence(args, result):
    osm = float(args.get("osm"))
    wc = float(args.get("wc"))
    ring_diff = float(args.get("ring_diff") or 0.0)
    reason = args.get("reason")
    sector_out = abs(osm - wc) > SECTOR_TOL or reason is not None
    ring_out = abs(ring_diff) > RING_TOL
    expected = "low" if sector_out else ("medium" if ring_out else "high")
    emit("CALIB.CONF", req=["REQ-0003"], detail={
        "conf": result,
        "sector_out_or_reason": _b(sector_out),
        "ring_out": _b(ring_out),
        "matches_doc": _b(result == expected),
    })


# --- REQ-0004/0005: водные врата ---

def prove_water_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0004"], detail={"result_none": True})
        return
    capped = int(result.get("capped_sides") or 0)
    hills = [result.get("left_hill_m"), result.get("right_hill_m")]
    conf = result.get("closure_confidence")
    enclosure = result.get("enclosure")
    enclosure = None if enclosure is None else float(enclosure)
    emit("MOUTH.DONE", req=["REQ-0004", "REQ-0005"], detail={
        "capped_sides": capped,
        "capped_sides_gte_1": _b(capped >= 1),
        "width_capped": _b(result.get("width_capped")),
        "closure_index_is_none": _b(result.get("closure_index") is None),
        "reason_flat_valley": _b(result.get("closure_reason") == "flat_valley"),
        # null, а не 0: упёршаяся сторона без найденного борта
        "hills_are_none_not_zero": _b(capped >= 2 and all(h is None for h in hills)),
        "enclosure": enclosure,
        "enclosure_lt_005": _b(enclosure is not None and enclosure < 0.05),
        "enclosure_gte_02": _b(enclosure is not None and enclosure >= 0.2),
        "conf": conf,
        # независимая проверка правила уверенности
        "conf_matches_doc": _b(conf == ("low" if (capped >= 1 or (enclosure is not None and enclosure < 0.05))
                                        else ("high" if (enclosure or 0.0) >= 0.2 else "medium"))),
    })


# --- REQ-0006: петля ---

def prove_loop(args, result):
    if result is None:
        emit("LOOP.DONE", req=["REQ-0006"], detail={"result_none": True})
        return
    ratio = float(result.get("ratio") or 0.0)
    turn = float(result.get("turn_deg") or 0.0)
    area_k = float(result.get("area_k") or 0.0)
    ratio_met = ratio >= 3.0
    turn_met = turn >= 180.0
    area_met = area_k >= 0.05
    all_met = ratio_met and turn_met and area_met
    is_loop = bool(result.get("is_loop"))
    emit("LOOP.DONE", req=["REQ-0006"], detail={
        "ratio": ratio, "turn_deg": turn, "area_k": area_k,
        "ratio_met": _b(ratio_met), "turn_met": _b(turn_met), "area_met": _b(area_met),
        "all_thresholds_met": _b(all_met),
        "is_loop": _b(is_loop),
        # необходимое условие: is_loop ⟹ все пороги; достаточное: все пороги ⟹ is_loop
        "necessary_ok": _b((not is_loop) or all_met),
        "sufficient_ok": _b((not all_met) or is_loop),
        "site_position": result.get("site_position"),
    })


# --- REQ-0007: склейка ---

KIND_RANK = {"river": 5, "canal": 4, "stream": 3, "lake": 2, "dock": 1, "sea": 0}


def prove_merge(args, result):
    features = args.get("features") or []
    # вид склейки должен быть не ниже ранга любого куска, попавшего в эту склейку:
    # группа узнаётся по ключу «osm-<имя>-<вид>», в который кусок входит своим видом
    kinds_ok = True
    for line in result or []:
        for f in features:
            if getattr(f, "geom", "line") != line.geom:
                continue
            if f.kind not in KIND_RANK:
                continue
            # кусок принадлежит склейке, если его имя совпадает с именем склейки
            # (склейки с уникальным fallback-ключом пропускаем: там вид один)
            if line.key.startswith("osm-") and getattr(f, "name", None) and \
                    line.key.split("-", 2)[-1].rsplit("-", 1)[0] in {f.name, ""}:
                if KIND_RANK[f.kind] > KIND_RANK.get(line.kind, -1):
                    kinds_ok = False
    uids = [line.uid for line in result or []]
    emit("MERGE.DONE", req=["REQ-0007"], detail={
        "lines": len(result or []),
        "kind_rank_ok": _b(kinds_ok),
        "uid_unique": _b(len(uids) == len(set(uids))),
    })


# --- REQ-0008: скрытая вода в measure_feature ---

def prove_measure(args, result):
    if result is None:
        emit("MEASURE.DONE", req=["REQ-0008"], detail={"result_none": True})
        return
    share = result.hidden_share
    share = None if share is None else float(share)
    emit("MEASURE.DONE", req=["REQ-0008"], detail={
        "kind": result.kind,
        "visible": _b(result.visible),
        "hidden_share": share,
        "hidden_share_gte_08": _b(share is not None and share >= 0.8),
        "hidden_share_lt_08": _b(share is not None and share < 0.8),
        # правило: culvert ⟺ share ≥ 0.8; visible = not culvert
        "rule_ok": _b((result.kind == "culvert") == (share is not None and share >= 0.8)),
        "visible_ok": _b(result.visible == (result.kind != "culvert")),
    })


# --- REQ-0009: слияния ---

def prove_confluences(args, result):
    sorted_and_capped = True
    for key, items in (result or {}).items():
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists) or len(items) > 5:
            sorted_and_capped = False
    # одноимённые линии не пересекаются: у записи "with" не совпадает с меткой владельца
    labels = {}
    for f in args.get("features") or []:
        uid = getattr(f, "uid", None) or getattr(f, "key", None)
        if uid:
            labels[uid] = getattr(f, "key", None) or uid
    no_self = True
    for key, items in (result or {}).items():
        for it in items:
            if labels.get(key) and it.get("with") == labels[key]:
                no_self = False
    emit("CONFL.DONE", req=["REQ-0009"], detail={
        "lines": len(result or {}),
        "sorted_and_capped": _b(sorted_and_capped),
        "no_self_pairs": _b(no_self),
    })


# --- REQ-0010: обрезка окном ---

def prove_clip(args, result):
    limit = float(args.get("limit_m"))
    all_inside = True
    edges_on_radius = True
    for piece in result or []:
        d = [math.hypot(float(p[0]), float(p[1])) for p in piece]
        if max(d) > limit + 1e-6:
            all_inside = False
        # крайняя точка либо внутри (кусок целиком в круге), либо ровно на радиусе
        for edge in (d[0], d[-1]):
            if edge > limit + 1.0:
                edges_on_radius = False
    emit("CLIP.DONE", req=["REQ-0010"], detail={
        "limit_m": limit,
        "pieces": len(result or []),
        "all_inside": _b(all_inside),
        "edges_on_radius": _b(edges_on_radius),
    })


PROVE = {
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:reason_for": prove_reason,
    "geosite.calibrate:confidence_for": prove_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:clip_near": prove_clip,
}
