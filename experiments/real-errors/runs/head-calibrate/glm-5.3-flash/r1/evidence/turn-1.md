<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 15531, "completion_tokens": 11056, "total_tokens": 26587, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00785765, "allowance": 0.00785765, "tokens": {"input": 15531, "output": 11056, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Калибровка (calibrate.reason_for): если расхождение OSM и WorldCover в клине не превышает допуск сектора (3 п.п.), причина не пишется — «расхождение в допуске, объяснять нечего», даже когда в кольце море (E-028).",
    "source": "docs/calc/invariants-подобная документация модуля calibrate.py (docstring reason_for: «None — расхождение в допуске») и тест test_sea_reason_wins_over_stale_osm",
    "claims": [
      {"id": "C1", "text": "при osm=0.30, wc=0.29 (расхождение 1 п.п. < допуска) reason_for возвращает None при sea=True", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": {"exists": false}}, "min": 1}]},
      {"id": "C2", "text": "при osm=0.001, wc=0.417 и sea=True причина — код sea_in_ring, а не stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "sea_in_ring"}, "min": 1}, {"none": {"event": "CALIB.REASON", "detail.reason": "stale_osm", "detail.sea": true}}]}
    ]
  },
  "REQ-0002": {
    "text": "Калибровка (calibrate.choose): основа — OSM; WorldCover подменяет выбранное значение только когда OSM воды «не видит вовсе» (osm < 0.5 % при wc ≥ 1 %) и причина это axis_line или stale_osm. Причины shadow, tidal_flat, sea_in_ring, bridge, dock_lock подмену не допускают.",
    "source": "README.md, раздел «Вода» → docs/calc/water_share.md; docstring calibrate.choose и calibrate.RULE",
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
      {"id": "C1", "text": "клин в допуске, кольцо в допуске — high", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "high"}, "min": 1}]},
      {"id": "C2", "text": "клин в допуске, кольцо вне допуска (ring_diff=0.02) — medium", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "medium", "detail.ring_diff": 0.02}, "min": 1}]},
      {"id": "C3", "text": "клин вне нормы (причина axis_line) — low независимо от кольца", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "low", "detail.reason": "axis_line"}, "min": 1}]},
      {"id": "C4", "text": "sea_in_ring с кольцом в допуске — high (море не понижает уверенность)", "expect": [{"match": {"event": "CALIB.CONF", "detail.confidence": "high", "detail.reason": "sea_in_ring"}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "Коды причин — закрытый список W3 (+E-028): axis_line, bridge, dock_lock, tidal_flat, stale_osm, shadow, sea_in_ring; никакая другая строка не возвращается как причина. bridge и dock_lock зарезервированы и не выдаются по косвенным признакам.",
    "source": "calibrate.REASONS, docstring reason_for, тест test_reasons_cover_tz_list",
    "claims": [
      {"id": "C1", "text": "все причины, выданные в прогонах, входят в закрытый список", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": {"in": ["axis_line", "bridge", "dock_lock", "tidal_flat", "stale_osm", "shadow", "sea_in_ring"]}}, "min": 1}]},
      {"id": "C2", "text": "расхождение вниз (снимок видит больше) вне города и не у моря даёт stale_osm, а не выдуманный код", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "stale_osm"}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Тень как причина расхождения работает только в плотной застройке (built_share ≥ 0.6) и только для разрывов до 10 п.п.: большой разрыв в городе — это вода, которой в OSM нет вовсе (stale_osm), а не тень.",
    "source": "calibrate.URBAN_SHADOW_BUILT / URBAN_SHADOW_MAX_GAP и комментарий в коде; тест test_shadow_in_built_up_area",
    "claims": [
      {"id": "C1", "text": "osm=0.02, wc=0.09, built=0.8 — причина shadow", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "shadow", "detail.built_share": 0.8}, "min": 1}]},
      {"id": "C2", "text": "тот же разрыв при built=0.1 — stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "stale_osm", "detail.built_share": 0.1}, "min": 1}]},
      {"id": "C3", "text": "разрыв 15.2 п.п. (osm=0.042, wc=0.194) в городе (built=0.8) — stale_osm, не shadow", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "stale_osm", "detail.built_share": 0.8}, "min": 1}, {"none": {"event": "CALIB.REASON", "detail.reason": "shadow", "detail.diff": {"lt": -0.10}}}]
      }
    ]
  },
  "REQ-0006": {
    "text": "Причина axis_line ставится только когда OSM площади не видит (osm < 0.5 %), снимок видит воду (wc ≥ 1 %) и в клине есть линейная вода длиной ≥ 0.3 км; без линии — stale_osm.",
    "source": "calibrate.BLIND_OSM/BLIND_WC/AXIS_LINEAR_KM, тесты test_axis_line_when_osm_has_no_area, test_axis_without_line_is_stale_osm",
    "claims": [
      {"id": "C1", "text": "osm=0.0, wc=0.35, linear_km=1.2 — axis_line", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "axis_line", "detail.linear_km": 1.2}, "min": 1}]},
      {"id": "C2", "text": "osm=0.001, wc=0.2, linear_km=0.0 — stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "stale_osm", "detail.linear_km": 0.0}, "min": 1}]}
    ]
  },
  "REQ-0007": {
    "text": "Приливная река, где OSM видит больше снимка (осушка в полигоне), объясняется кодом tidal_flat только при tidal=True; без приливности тот же разрыв — stale_osm.",
    "source": "calibrate.reason_for, тест test_tidal_flat_when_osm_wider",
    "claims": [
      {"id": "C1", "text": "osm=0.49, wc=0.39, tidal=True — tidal_flat", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "tidal_flat", "detail.tidal": true}, "min": 1}]},
      {"id": "C2", "text": "osm=0.49, wc=0.39, tidal=False — stale_osm", "expect": [{"match": {"event": "CALIB.REASON", "detail.reason": "stale_osm", "detail.tidal": false}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Инвариант I-14: если расхождение water_share_osm и water_share_wc в клине превышает допуск сектора, в пакете обязаны быть и water_share_reason, и water_share_confidence ниже high; отсутствие причины и/или high при расхождении — нарушение I-14.",
    "source": "docs/calc/invariants.md (I-10, I-14), тесты test_i14_requires_reason_above_tolerance, test_i14_rejects_high_confidence_with_reason",
    "claims": [
      {"id": "C1", "text": "клин 0.49 против 0.39 без причины и с high — два нарушения I-14", "expect": [{"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-14"}, "min": 2}]},
      {"id": "C2", "text": "тот же клин с причиной tidal_flat и low — нарушений I-14 нет", "expect": [{"none": {"event": "VALIDATE.VIOLATION", "detail.code": "I-14", "detail.sector": "子"}}]}
    ]
  },
  "REQ-0009": {
    "text": "Инвариант I-15: water_share и water_share_wc лежат в [0, 1]; сумма land_cover (water, built, tree, open) не превышает 1 — иначе нарушение I-15 с сообщением о сумме.",
    "source": "тест test_i15_shares_and_sum, docs/calc/water_share.md (доля воды — доля площади)",
    "claims": [
      {"id": "C1", "text": "water_share=1.4 — нарушение I-15", "expect": [{"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-15"}, "min": 1}]},
      {"id": "C2", "text": "land_cover с суммой 1.35 — нарушение I-15 со словом «сумма» в сообщении", "expect": [{"match": {"event": "VALIDATE.VIOLATION", "detail.code": "I-15", "detail.message": {"in": ["сумма"]}}, "min": 1}]},
      {"id": "C3", "text": "корректный land_cover (сумма 1.0) — нарушений I-15 нет", "expect": [{"none": {"event": "VALIDATE.VIOLATION", "detail.code": "I-15"}}]}
    ]
  },
  "REQ-0010": {
    "text": "Ось по модели (cli._model_facing): спина — к самой высокой возвышенности мезо-охвата; кольца с null игнорируются; если все кольца пусты (точка в воде), ось не назначается (None) с объяснением, а не «на север» по умолчанию.",
    "source": "README «Если фасад не задан…»; E-029; тесты test_facing_survives_empty_rings, test_facing_picks_the_tallest",
    "claims": [
      {"id": "C1", "text": "все кольца null (вода) — facing None и объяснение про воду", "expect": [{"match": {"event": "FACING.MODEL", "detail.facing": {"exists": false}}, "min": 1}, {"match": {"event": "FACING.MODEL", "detail.why": {"in": ["не определена"]}}, "min": 1}]},
      {"id": "C2", "text": "самая высокая гора 辰 (120°) — спина к 辰, фасад 300°", "expect": [{"match": {"event": "FACING.MODEL", "detail.facing": 300.0}, "min": 1}, {"match": {"event": "FACING.MODEL", "detail.why": {"in": ["спина к 辰"]}}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи лога с готовых ответов функций калибровки и оси по модели.

Каждый профер сверяет ответ с входом независимым от кода путём (свои пороги и
сравнения), а не пересказывает ветки модуля.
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


def _within(a, b, tol):
    return abs(a - b) <= tol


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
    emit("CALIB.REASON", req=["REQ-0001", "REQ-0004", "REQ-0005", "REQ-0006", "REQ-0007"],
         detail={
             "osm": osm, "wc": wc, "diff": diff, "linear_km": linear,
             "tidal": tidal, "built_share": built, "sea": sea,
             "reason": result,
             "expected": expected,
             "in_closed_list": result is None or result in REASONS,
             "matches_rule": result == expected,
         })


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
    if best_name is None:
        expected = None
        why_ok = why is not None and ("не определена" in why)
    else:
        centers = {}
        names = ["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
                 "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"]
        for i, n in enumerate(names):
            centers[n] = i * 15.0
        expected = (centers[best_name] + 180.0) % 360.0
        why_ok = why is not None and best_name in why
    emit("FACING.MODEL", req=["REQ-0010"],
         detail={
             "facing": facing, "why": why, "expected": expected,
             "back_mountain": best_name,
             "matches_rule": (facing is None and expected is None)
             or (facing is not None and expected is not None
                 and abs((facing - expected + 180.0) % 360.0 - 180.0) < 0.01),
             "why_mentions_mountain": why_ok,
         })


def prove_validate(args, result):
    violations = result if isinstance(result, list) else []
    codes = [v.get("code") for v in violations if isinstance(v, dict)]
    messages = [v.get("message", "") for v in violations if isinstance(v, dict)]
    pack = args.get("pack") or {}
    sector = (pack.get("sectors") or [{}])[0]
    cover = pack.get("land_cover") or {}
    emit("VALIDATE.VIOLATION", req=["REQ-0008", "REQ-0009"],
         detail={
             "codes": codes,
             "i14_count": codes.count("I-14"),
             "i15_count": codes.count("I-15"),
             "i15_about_sum": any("сумма" in m for m in messages),
             "sector": sector.get("mountain"),
             "water_share": sector.get("water_share"),
             "cover_sum": sum(float(cover.get(k, 0.0)) for k in ("water", "built", "tree", "open")),
         })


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
    (0.30, 0.29, None, False, None, True),    # в допуске, даже у моря
    (0.001, 0.417, None, False, None, True),  # море в кольце
    (0.001, 0.417, None, False, None, False),  # то же без моря
    (0.0, 0.35, 1.2, False, None, False),     # осевая линия
    (0.001, 0.2, 0.0, False, None, False),    # слепой OSM без линии
    (0.02, 0.09, None, False, 0.8, False),    # тень в городе
    (0.02, 0.09, None, False, 0.1, False),    # тот же разрыв вне города
    (0.042, 0.194, None, False, 0.8, False),  # большой разрыв в городе
    (0.49, 0.39, None, True, None, False),    # приливная осушка
    (0.49, 0.39, None, False, None, False),   # то же без прилива
    (0.04, 0.06, None, False, None, False),   # сопоставимые значения
])
def test_calibrate_reasons(osm, wc, linear, tidal, built, sea):
    calibrate.reason_for(osm, wc, linear_km=linear, tidal=tidal,
                         built_share=built, sea=sea)


@pytest.mark.parametrize("osm,wc,ring_diff,reason", [
    (0.20, 0.215, 0.002, None),
    (0.05, 0.06, 0.02, None),
    (0.0, 0.35, 0.1, "axis_line"),
    (0.001, 0.417, 0.01, "sea_in_ring"),
    (0.001, 0.417, 0.20, "sea_in_ring"),
    (0.49, 0.39, 0.10, "tidal_flat"),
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

Замечание по REQ-0002/C5 (не вошло в bugs.json, т.к. правило задокументировано и в `calibrate.RULE`, и тестом): docstring модуля `calibrate.py` обещает, что «WorldCover заменяет её только в одном случае — когда OSM воды не видит вовсе (osm < 0.5 %, а по снимкам ≥ 1 %)», но `choose` подменяет OSM и во втором случае — при `osm < 0.25·wc` (например, 0.042 против 0.194). Лог `CALIB.CHOOSE` с `detail.replaced: true` при `osm=0.042 ≥ 0.005` покажет это расхождение между docstring и кодом; правило в `RULE` и тест на «водохранилища Кингстона» говорят, что расширение намеренное, а устарела формулировка docstring.
