<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 22912, "completion_tokens": 9318, "total_tokens": 32230, "prompt_tokens_details": {"cached_tokens": 14560}, "completion_tokens_details": {"reasoning_tokens": 1493}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0063486, "allowance": 0.0063486, "tokens": {"input": 8352, "output": 9318, "reasoning": 1493, "cache_read": 14560, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Калибровка (calibrate.reason_for): если расхождение OSM и WorldCover в клине не превышает допуск сектора (3 п.п.), причина не пишется — «расхождение в допуске, объяснять нечего», даже когда в кольце море (E-028).",
    "source": "docstring calibrate.reason_for («None — расхождение в допуске») и тест test_sea_reason_wins_over_stale_osm",
    "claims": [
      {"id": "C1", "text": "при osm=0.30, wc=0.29 (расхождение 1 п.п. < допуска) reason_for возвращает None при sea=True", "expect": [{"none": {"event": "CALIB.REASON", "detail.case": "tolerance", "detail.reason_present": true}}]},
      {"id": "C2", "text": "при osm=0.001, wc=0.417 и sea=True причина — код sea_in_ring, а не stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "sea", "detail.reason": "sea_in_ring"}, "min": 1}, {"none": {"event": "CALIB.REASON", "detail.case": "sea", "detail.reason": "stale_osm"}}]}
    ]
  },
  "REQ-0002": {
    "text": "Калибровка (calibrate.choose): основа — OSM; WorldCover подменяет выбранное значение только когда OSM воды «не видит вовсе» (osm < 0.5 % при wc ≥ 1 %) и причина это axis_line или stale_osm. Причины shadow, tidal_flat, sea_in_ring, bridge, dock_lock подмену не допускают.",
    "source": "README.md, раздел «Вода» → docs/calc/water_share.md; calibrate.RULE и docstring calibrate.choose",
    "claims": [
      {"id": "C1", "text": "приливная река: osm=0.49, wc=0.39, причина tidal_flat — выбранное значение равно OSM (0.49), не снимку", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.chosen": 0.49, "detail.reason": "tidal_flat"}, "min": 1}]},
      {"id": "C2", "text": "тень: osm=0.02, wc=0.09, причина shadow — остаётся OSM (0.02)", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.chosen": 0.02, "detail.reason": "shadow"}, "min": 1}]},
      {"id": "C3", "text": "море в кольце: osm=0.001, wc=0.417, причина sea_in_ring — остаётся OSM (0.001), снимок не подменяет долю воды участка морем", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.chosen": 0.001, "detail.reason": "sea_in_ring"}, "min": 1}]},
      {"id": "C4", "text": "слепой OSM: osm=0.0, wc=0.35, причина axis_line — подменяется снимком (0.35)", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.chosen": 0.35, "detail.reason": "axis_line"}, "min": 1}]},
      {"id": "C5", "text": "OSM видит сопоставимо (osm=0.04, wc=0.06, причина stale_osm) — подмены нет, остаётся 0.04", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.chosen": 0.04, "detail.osm": 0.04, "detail.reason": "stale_osm"}, "min": 1}]}
    ]
  },
  "REQ-0003": {
    "text": "Калибровка (calibrate.confidence_for): уверенность high — кольцо и клин в допуске; клин вне нормы (причина не None) — low; клин в норме, кольцо вне допуска (1 п.п.) — medium. Море в кольце (sea_in_ring) уверенность не понижает ниже medium и даёт high при кольце в допуске.",
    "source": "docstring calibrate.confidence_for; тесты test_ring_gap_downgrades_to_medium, test_sea_never_replaces_osm_with_the_snapshot",
    "claims": [
      {"id": "C1", "text": "клин в допуске, кольцо в допуске — high", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "high", "detail.case": "in_tol"}, "min": 1}]},
      {"id": "C2", "text": "клин в допуске, кольцо вне допуска (ring_diff=0.02) — medium", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "medium", "detail.case": "ring_gap"}, "min": 1}]},
      {"id": "C3", "text": "клин вне нормы (причина axis_line) — low независимо от кольца", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "low", "detail.case": "axis"}, "min": 1}]},
      {"id": "C4", "text": "sea_in_ring с кольцом в допуске — high (море не понижает уверенность)", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "high", "detail.case": "sea_in_tol"}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "Коды причин — закрытый список W3 (+E-028): axis_line, bridge, dock_lock, tidal_flat, stale_osm, shadow, sea_in_ring; никакая другая строка не возвращается как причина. bridge и dock_lock зарезервированы и не выдаются по косвенным признакам.",
    "source": "calibrate.REASONS, docstring reason_for, тест test_reasons_cover_tz_list",
    "claims": [
      {"id": "C1", "text": "все причины, выданные в прогонах, входят в закрытый список", "expect": [{"match": {"event": "CALIB.REASON", "detail.in_closed_list": true}, "min": 1}, {"none": {"event": "CALIB.REASON", "detail.in_closed_list": false}}]},
      {"id": "C2", "text": "расхождение вниз (снимок видит больше) вне города и не у моря даёт stale_osm, а не выдуманный код", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "stale_osm"}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Тень как причина расхождения работает только в плотной застройке (built_share ≥ 0.6) и только для разрывов до 10 п.п.: большой разрыв в городе — это вода, которой в OSM нет вовсе (stale_osm), а не тень.",
    "source": "calibrate.URBAN_SHADOW_BUILT / URBAN_SHADOW_MAX_GAP и комментарий в коде; тест test_shadow_in_built_up_area",
    "claims": [
      {"id": "C1", "text": "osm=0.02, wc=0.09, built=0.8 — причина shadow", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "shadow_ok", "detail.reason": "shadow"}, "min": 1}]},
      {"id": "C2", "text": "тот же разрыв при built=0.1 — stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "shadow_not_built", "detail.reason": "stale_osm"}, "min": 1}]},
      {"id": "C3", "text": "разрыв 15.2 п.п. (osm=0.042, wc=0.194) в городе (built=0.8) — stale_osm, не shadow", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "shadow_too_big", "detail.reason": "stale_osm"}, "min": 1}, {"none": {"event": "CALIB.REASON", "detail.case": "shadow_too_big", "detail.reason": "shadow"}}]}
    ]
  },
  "REQ-0006": {
    "text": "Причина axis_line ставится только когда OSM площади не видит (osm < 0.5 %), снимок видит воду (wc ≥ 1 %) и в клине есть линейная вода длиной ≥ 0.3 км; без линии — stale_osm.",
    "source": "calibrate.BLIND_OSM/BLIND_WC/AXIS_LINEAR_KM, тесты test_axis_line_when_osm_has_no_area, test_axis_without_line_is_stale_osm",
    "claims": [
      {"id": "C1", "text": "osm=0.0, wc=0.35, linear_km=1.2 — axis_line", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "axis_line", "detail.reason": "axis_line"}, "min": 1}]},
      {"id": "C2", "text": "osm=0.001, wc=0.2, linear_km=0.0 — stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "axis_no_line", "detail.reason": "stale_osm"}, "min": 1}]}
    ]
  },
  "REQ-0007": {
    "text": "Приливная река, где OSM видит больше снимка (осушка в полигоне), объясняется кодом tidal_flat только при tidal=True; без приливности тот же разрыв — stale_osm.",
    "source": "calibrate.reason_for, тест test_tidal_flat_when_osm_wider",
    "claims": [
      {"id": "C1", "text": "osm=0.49, wc=0.39, tidal=True — tidal_flat", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "tidal", "detail.reason": "tidal_flat"}, "min": 1}]},
      {"id": "C2", "text": "osm=0.49, wc=0.39, tidal=False — stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.case": "not_tidal", "detail.reason": "stale_osm"}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Инвариант I-14: если расхождение water_share_osm и water_share_wc в клине превышает допуск сектора (3 п.п.), в пакете обязаны быть и water_share_reason, и water_share_confidence ниже high; отсутствие причины и/или high при расхождении — нарушение I-14 (два отдельных нарушения).",
    "source": "docs/calc/invariants.md (I-10, I-14), тесты test_i14_requires_reason_above_tolerance, test_i14_rejects_high_confidence_with_reason",
    "claims": [
      {"id": "C1", "text": "клин 0.49 против 0.39 без причины и с high — два нарушения I-14: одно за отсутствие причины, одно за high", "expect": [{"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-14", "detail.case": "no_reason", "detail.kind": "missing_reason"}, "min": 1}, {"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-14", "detail.case": "no_reason", "detail.kind": "high_conf"}, "min": 1}]},
      {"id": "C2", "text": "тот же клин с причиной tidal_flat и low — нарушений I-14 нет", "expect": [{"none": {"event": "VALIDATE.VIOLATION", "detail.code": "I-14", "detail.case": "with_reason"}}]}
    ]
  },
  "REQ-0009": {
    "text": "Инвариант I-15: water_share и water_share_wc лежат в [0, 1]; сумма land_cover (water, built, tree, open) не превышает 1 — иначе нарушение I-15 с сообщением о сумме.",
    "source": "тест test_i15_shares_and_sum, docs/calc/water_share.md (доля воды — доля площади)",
    "claims": [
      {"id": "C1", "text": "water_share=1.4 — нарушение I-15", "expect": [{"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-15", "detail.case": "share_range", "detail.kind": "share_range"}, "min": 1}]},
      {"id": "C2", "text": "land_cover с суммой 1.35 — нарушение I-15, и сообщение говорит о сумме", "expect": [{"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-15", "detail.case": "cover_sum", "detail.kind": "cover_sum", "detail.message_mentions_sum": true}, "min": 1}]},
      {"id": "C3", "text": "корректный land_cover (сумма 1.0) — нарушений I-15 нет", "expect": [{"none": {"event": "VALIDATE.VIOLATION", "detail.code": "I-15", "detail.case": "cover_fine"}}]}
    ]
  },
  "REQ-0010": {
    "text": "Ось по модели (cli._model_facing): спина — к самой высокой возвышенности мезо-охвата; кольца с null игнорируются; если все кольца пусты (точка в воде), ось не назначается (None) с объяснением про воду, а не «на север» по умолчанию.",
    "source": "README «Если фасад не задан…»; E-029; тесты test_facing_survives_empty_rings, test_facing_picks_the_tallest_and_ignores_nulls",
    "claims": [
      {"id": "C1", "text": "все кольца null (вода) — facing None и объяснение про воду", "expect": [{"none": {"event": "FACING.MODEL", "detail.case": "void", "detail.facing_present": true}}, {"match": {"event": "FACING.MODEL", "detail.case": "void", "detail.explains_void": true}, "min": 1}]},
      {"id": "C2", "text": "самая высокая гора 辰 (120°) — спина к 辰, фасад 300° (противоположная сторона)", "expect": [{"match": {"event": "FACING.MODEL", "detail.case": "tallest", "detail.back_mountain": "辰", "detail.facing_deg": 300.0, "detail.why_mentions_mountain": true}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи лога с готовых ответов функций калибровки, оси и валидатора.

Каждый профер сверяет ответ с входом независимым от кода путём (свои пороги и
сравнения), а не пересказывает ветки модуля. Записи помечены `case`, чтобы условия
в claims относились к конкретному вызову, а не к всему прогону.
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
        and abs((facing_deg - expected + 180.0) % 360.0 - 180.0) < 0.01)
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
    conf = sector.get("water_share_confidence")
    reason = sector.get("water_share_reason")
    # независимая разметка клина: какой случай I-14 здесь проверяется
    if ws_osm is not None and ws_wc is not None and abs(ws_osm - ws_wc) > SECTOR_TOL:
        if reason is None:
            case14, kinds14 = "no_reason", {"missing_reason", "high_conf"}
        else:
            case14, kinds14 = "with_reason", set()
    else:
        case14, kinds14 = "in_tol", set()
    # независимая разметка I-15
    cover_sum = sum(float(cover.get(k, 0.0)) for k in ("water", "built", "tree", "open"))
    if ws is not None and (ws < 0.0 or ws > 1.0):
        case15, kind15 = "share_range", "share_range"
    elif cover and cover_sum > 1.0 + 1e-9:
        case15, kind15 = "cover_sum", "cover_sum"
    elif cover:
        case15, kind15 = "cover_fine", "cover_fine"
    else:
        case15, kind15 = "no_cover", "no_cover"
    for v in violations:
        if not isinstance(v, dict):
            continue
        code = v.get("code")
        message = v.get("message", "") or ""
        if code == "I-14":
            kind = "missing_reason" if reason is None else "high_conf"
            emit("VALIDATE.VIOLATION", req=["REQ-0008"],
                 detail={"code": "I-14", "case": case14, "kind": kind,
                         "sector": sector.get("mountain"),
                         "expected_kind": "missing_reason" if reason is None else "high_conf",
                         "kind_matches_case": kind in kinds14 if kinds14 else kind == "high_conf"})
        elif code == "I-15":
            emit("VALIDATE.VIOLATION", req=["REQ-0009"],
                 detail={"code": "I-15", "case": case15, "kind": kind15,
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
>>>

<<<FILE test_scenario.py
"""Сценарные входы: только вызывают код, без assert — записи в лог пишут проферы."""

from __future__ import annotations

import pytest

from geosite import calibrate, cli, validate


def _sector(mountain, far, void=0.0):
    return {"mountain": mountain,
            "rings": [{"r_km": [0.0, 0.5], "max_rel_elev_m": None, "void_share": void},
                      {"r_km": [0.5, 2.0], "max_rel_elev_m": None, "void_share": void},
                      {"r_km": [2.0, 8.0], "max_rel_elev_m": far, "void_share": void}]}


@pytest.mark.parametrize("osm,wc,linear,tidal,built,sea", [
    (0.30, 0.29, None, False, None, True),     # в допуске, даже у моря
    (0.001, 0.417, None, False, None, True),   # море в кольце
    (0.001, 0.417, None, False, None, False),  # то же без моря
    (0.0, 0.35, 1.2, False, None, False),      # осевая линия
    (0.001, 0.2, 0.0, False, None, False),     # слепой OSM без линии
    (0.02, 0.09, None, False, 0.8, False),     # тень в городе
    (0.02, 0.09, None, False, 0.1, False),     # тот же разрыв вне города
    (0.042, 0.194, None, False, 0.8, False),   # большой разрыв в городе
    (0.49, 0.39, None, True, None, False),     # приливная осушка
    (0.49, 0.39, None, False, None, False),    # то же без прилива
    (0.04, 0.06, None, False, None, False),    # сопоставимые значения
])
def test_calibrate_reasons(osm, wc, linear, tidal, built, sea):
    calibrate.reason_for(osm, wc, linear_km=linear, tidal=tidal,
                         built_share=built, sea=sea)


@pytest.mark.parametrize("osm,wc,ring_diff,reason", [
    (0.20, 0.215, 0.002, None),        # in_tol
    (0.05, 0.06, 0.02, None),          # ring_gap
    (0.0, 0.35, 0.1, "axis_line"),     # axis
    (0.001, 0.417, 0.01, "sea_in_ring"),   # sea_in_tol
    (0.001, 0.417, 0.20, "sea_in_ring"),   # sea_ring_gap
    (0.49, 0.39, 0.10, "tidal_flat"),  # out_of_tol
])
def test_calibrate_confidence(osm, wc, ring_diff, reason):
    calibrate.confidence_for(osm, wc, ring_diff=ring_diff, reason=reason)


@pytest.mark.parametrize("osm,wc,reason", [
    (0.49, 0.39, "tidal_flat"),
    (0.02, 0.09, "shadow"),
    (0.0, 0.35, "axis_line"),
    (0.004, 0.12, "stale_osm"),
    (0.042, 0.194, "stale_osm"),
    (0.10, 0.20, "stale_osm"),
    (0.04, 0.06, "stale_osm"),
    (0.001, 0.417, "sea_in_ring"),
    (0.001, 0.417, "stale_osm"),
])
def test_calibrate_choose(osm, wc, reason):
    calibrate.choose(osm, wc, reason=reason)


def test_facing_all_void():
    cli._model_facing({"sectors": [_sector(m, None, 1.0) for m in ("子", "丑", "寅")]})


def test_facing_tallest_ignores_nulls():
    cli._model_facing({"sectors": [_sector("子", None), _sector("辰", 40.4), _sector("酉", 12.0)]})


def test_facing_south_hill():
    sectors = []
    for name in ["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
                 "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"]:
        val = 120.0 if name == "午" else 5.0
        sectors.append(_sector(name, val))
    cli._model_facing({"sectors": sectors})


def _pack(sector, cover=None):
    base = {"mountain": "子", "from_deg": 352.5, "to_deg": 7.5, "rings": []}
    base.update(sector)
    pack = {"algo": {}, "sectors": [base]}
    if cover is not None:
        pack["land_cover"] = cover
    return pack


def test_validate_i14_missing_reason():
    validate.validate(_pack({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                             "water_share_confidence": "high", "water_share_reason": None}))


def test_validate_i14_ok():
    validate.validate(_pack({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                             "water_share_confidence": "low", "water_share_reason": "tidal_flat"}))


def test_validate_i15_share_out_of_range():
    validate.validate(_pack({"water_share": 1.4, "water_share_osm": 1.4, "water_share_wc": 1.2,
                             "water_share_confidence": "low", "water_share_reason": "tidal_flat"}))


def test_validate_i15_cover_sum_over():
    validate.validate(_pack({}, {"water": 0.30, "water_wc": 0.20, "built": 0.70,
                                 "tree": 0.10, "open": 0.05}))


def test_validate_i15_cover_fine():
    validate.validate(_pack({}, {"water": 0.30, "water_wc": 0.28, "built": 0.60,
                                 "tree": 0.10, "open": 0.02}))
>>>

<<<FILE bugs.json
{}
>>>

