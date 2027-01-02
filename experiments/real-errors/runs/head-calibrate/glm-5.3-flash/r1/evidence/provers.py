"""Проферы: снимают записи лога с готовых ответов функций калибровки, оси и валидатора.

Каждый профер сверяет ответ с входом независимым от кода путём (свои пороги и
сравнения), а не пересказывает ветки модуля. Записи помечены `case`, чтобы условия
в claims относились к конкретному вызову, а не к всему прогону. Числа с плавающей
точкой сравниваются с допуском (по кругу для азимутов), а не на точное равенство.
"""

from __future__ import annotations

from probe import emit

SECTOR_TOL = 0.03      # допуск клина, 3 п.п.
RING_TOL = 0.01        # допуск кольца, 1 п.п.
BLIND_OSM = 0.005      # «OSM воды не видит вовсе»
BLIND_WC = 0.01
BLIND_RATIO = 0.25
AXIS_LINEAR_KM = 0.3
URBAN_BUILT = 0.6
URBAN_GAP = 0.10
REASONS = {"axis_line", "bridge", "dock_lock", "tidal_flat", "stale_osm", "shadow", "sea_in_ring"}
MOUNTAIN_CENTERS = {
    "子": 0.0, "癸": 15.0, "丑": 30.0, "艮": 45.0, "寅": 60.0, "甲": 75.0,
    "卯": 90.0, "乙": 105.0, "辰": 120.0, "巽": 135.0, "巳": 150.0, "丙": 165.0,
    "午": 180.0, "丁": 195.0, "未": 210.0, "坤": 225.0, "申": 240.0, "庚": 255.0,
    "酉": 270.0, "辛": 285.0, "戌": 300.0, "乾": 315.0, "亥": 330.0, "壬": 345.0,
}


def _within(a, b, tol):
    return abs(a - b) <= tol


def _angle_close(a, b, tol=0.5):
    return abs((a - b + 180.0) % 360.0 - 180.0) <= tol


def _reason_case(osm, wc, linear, tidal, built, sea):
    if _within(osm - wc, 0.0, SECTOR_TOL):
        return "tolerance"
    if sea:
        return "sea"
    if osm < BLIND_OSM and wc >= BLIND_WC:
        return "axis_line" if linear >= AXIS_LINEAR_KM else "axis_no_line"
    if osm - wc < 0:
        if built is not None and built >= URBAN_BUILT:
            return "shadow_ok" if abs(osm - wc) <= URBAN_GAP else "shadow_too_big"
        return "shadow_not_built"
    return "tidal" if tidal else "not_tidal"


def prove_reason(args, result):
    osm = float(args["osm"])
    wc = float(args["wc"])
    linear = args.get("linear_km") or 0.0
    tidal = bool(args.get("tidal", False))
    built = args.get("built_share")
    sea = bool(args.get("sea", False))
    diff = osm - wc
    # независимый пересчёт причины по обещанному правилу
    if _within(diff, 0.0, SECTOR_TOL):
        expected = None
    elif sea:
        expected = "sea_in_ring"
    elif osm < BLIND_OSM and wc >= BLIND_WC:
        expected = "axis_line" if linear >= AXIS_LINEAR_KM else "stale_osm"
    elif diff < 0:
        if built is not None and built >= URBAN_BUILT and abs(diff) <= URBAN_GAP:
            expected = "shadow"
        else:
            expected = "stale_osm"
    else:
        expected = "tidal_flat" if tidal else "stale_osm"
    emit("CALIB.REASON",
         req=["REQ-0001", "REQ-0004", "REQ-0005", "REQ-0006", "REQ-0007"],
         detail={
             "case": _reason_case(osm, wc, linear, tidal, built, sea),
             "osm": osm, "wc": wc, "diff": diff, "linear_km": linear,
             "tidal": tidal, "built_share": built, "sea": sea,
             "reason": result,
             "reason_present": result is not None,
             "in_closed_list": result is None or result in REASONS,
             "matches_rule": result == expected,
         })


def _conf_case(osm, wc, ring_diff, reason):
    if reason == "sea_in_ring":
        return "sea_in_tol" if _within(ring_diff, 0.0, RING_TOL) else "sea_ring_gap"
    if not _within(osm - wc, 0.0, SECTOR_TOL) or reason is not None:
        return "axis" if reason == "axis_line" else "out_of_tol"
    return "in_tol" if _within(ring_diff, 0.0, RING_TOL) else "ring_gap"


def prove_confidence(args, result):
    osm = float(args["osm"])
    wc = float(args["wc"])
    ring_diff = float(args["ring_diff"])
    reason = args.get("reason")
    diff = osm - wc
    if reason == "sea_in_ring":
        expected = "high" if _within(ring_diff, 0.0, RING_TOL) else "medium"
    elif not _within(diff, 0.0, SECTOR_TOL) or reason is not None:
        expected = "low"
    elif not _within(ring_diff, 0.0, RING_TOL):
        expected = "medium"
    else:
        expected = "high"
    emit("CALIB.CONF", req=["REQ-0003"],
         detail={
             "case": _conf_case(osm, wc, ring_diff, reason),
             "osm": osm, "wc": wc, "ring_diff": ring_diff, "reason": reason,
             "confidence": result, "expected": expected,
             "matches_rule": result == expected,
         })


def prove_choose(args, result):
    osm = float(args["osm"])
    wc = float(args["wc"])
    reason = args.get("reason")
    blind = osm < BLIND_OSM or osm < BLIND_RATIO * wc
    replaceable = reason in {"axis_line", "stale_osm"} and blind and wc >= BLIND_WC
    expected = round(wc, 4) if replaceable else round(osm, 4)
    emit("CALIB.CHOOSE", req=["REQ-0002"],
         detail={
             "case": reason or "none",
             "osm": osm, "wc": wc, "reason": reason,
             "chosen": result, "expected": expected,
             "matches_rule": abs(result - expected) < 1e-9,
             "replaced": abs(result - wc) < 1e-9 and abs(osm - wc) >= 1e-9,
         })


def prove_model_facing(args, result):
    facing, why = result if isinstance(result, tuple) else (result, None)
    sectors = args["measured"]["sectors"]
    # независимый пересчёт: максимум по кольцу 2–8 км (индекс 2), null игнорируются
    best_name, best_val = None, None
    for s in sectors:
        rings = s.get("rings") or []
        far = rings[2].get("max_rel_elev_m") if len(rings) > 2 else None
        if far is None:
            continue
        if best_val is None or far > best_val:
            best_val, best_name = far, s["mountain"]
    all_void = best_name is None
    case = "void" if all_void else ("tallest" if best_name == "辰" else "other")
    if all_void:
        expected = None
        why_ok = why is not None and ("не определена" in why and "воде" in why)
    else:
        expected = (MOUNTAIN_CENTERS[best_name] + 180.0) % 360.0
        why_ok = why is not None and best_name in why
    facing_deg = None if facing is None else float(facing)
    matches = (facing_deg is None and expected is None) or (
        facing_deg is not None and expected is not None
        and _angle_close(facing_deg, expected))
    emit("FACING.MODEL", req=["REQ-0010"],
         detail={
             "case": case,
             "facing": facing_deg,
             "facing_present": facing is not None,
             "why": why,
             "back_mountain": best_name,
             "expected": expected,
             "explains_void": bool(all_void and why_ok),
             "why_mentions_mountain": bool(why_ok),
             "matches_rule": matches,
         })


def prove_validate(args, result):
    violations = result if isinstance(result, list) else []
    pack = args.get("pack") or {}
    sector = (pack.get("sectors") or [{}])[0]
    cover = pack.get("land_cover") or {}
    ws = sector.get("water_share")
    ws_osm = sector.get("water_share_osm")
    ws_wc = sector.get("water_share_wc")
    reason = sector.get("water_share_reason")
    # независимая разметка клина: какой случай I-14 здесь проверяется
    if ws_osm is not None and ws_wc is not None and abs(ws_osm - ws_wc) > SECTOR_TOL:
        case14 = "no_reason" if reason is None else "with_reason"
    else:
        case14 = "in_tol"
    # независимая разметка I-15
    cover_sum = sum(float(cover.get(k, 0.0)) for k in ("water", "built", "tree", "open"))
    if ws is not None and (ws < 0.0 or ws > 1.0):
        case15 = "share_range"
    elif cover and cover_sum > 1.0 + 1e-9:
        case15 = "cover_sum"
    elif cover:
        case15 = "cover_fine"
    else:
        case15 = "no_cover"
    for v in violations:
        if not isinstance(v, dict):
            continue
        code = v.get("code")
        message = v.get("message", "") or ""
        if code == "I-14":
            emit("VALIDATE.VIOLATION", req=["REQ-0008"],
                 detail={"code": "I-14", "case": case14,
                         "sector": sector.get("mountain"),
                         "message": message,
                         "mentions_reason": "причин" in message,
                         "mentions_conf": ("уверенн" in message or "high" in message)})
        elif code == "I-15":
            emit("VALIDATE.VIOLATION", req=["REQ-0009"],
                 detail={"code": "I-15", "case": case15,
                         "message": message,
                         "message_mentions_sum": "сумма" in message,
                         "cover_sum": round(cover_sum, 4),
                         "water_share": ws})


PROVE = {
    "geosite.calibrate:reason_for": prove_reason,
    "geosite.calibrate:confidence_for": prove_confidence,
    "geosite.calibrate:choose": prove_choose,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.validate:validate": prove_validate,
}
