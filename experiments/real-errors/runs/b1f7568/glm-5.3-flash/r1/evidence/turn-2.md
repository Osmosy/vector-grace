<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 82943, "completion_tokens": 14124, "total_tokens": 97067, "prompt_tokens_details": {"cached_tokens": 71680}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01090185, "allowance": 0.01090185, "tokens": {"input": 11263, "output": 14124, "reasoning": 4096, "cache_read": 71680, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Гора 子 (север) центрирована на севере и занимает 352.5°…7.5°; каждая из 24 гор — сектор 15°.",
    "source": "README.md, раздел «Что именно считается»",
    "claims": [
      {"id": "C1", "text": "mountain_bounds('子') возвращает границы 352.5 и 7.5", "expect": [{"match": {"event": "MOUNT.BOUNDS", "detail.mountain": "子", "detail.from_deg": {"gte": 352.4, "lte": 352.6}, "detail.to_deg": {"gte": 7.4, "lte": 7.6}}, "min": 1}]},
      {"id": "C2", "text": "ширина каждого сектора 15°", "expect": [{"match": {"event": "MOUNT.BOUNDS", "detail.span_deg": {"gte": 14.9, "lte": 15.1}}, "min": 1}, {"none": {"event": "MOUNT.BOUNDS", "detail.span_deg": {"lt": 14.9}}}]}
    ]
  },
  "REQ-0002": {
    "text": "Петля признаётся петлёй только при ratio ≥ 3 вместе с поворотом русла ≥ 180° и площадью кольца ≥ 0.05·gap²; иначе это изгиб. Уверенность петли — по худшему из трёх запасов: <10% low, <30% medium, дальше high.",
    "source": "README.md (вода, петля) + docs/calc/water.py LOOP_MIN_* + docstring loop_confidence (E-021)",
    "claims": [
      {"id": "C1", "text": "запас по каждому порогу считается как value/порог − 1", "expect": [{"match": {"event": "LOOP.CONF", "detail.margin_ratio": {"gte": 0.0}}, "min": 1}]},
      {"id": "C2", "text": "уверенность по худшему запасу: <0.10 → low, <0.30 → medium, иначе high", "expect": [{"match": {"event": "LOOP.CONF", "detail.worst": {"lt": 0.10}, "detail.confidence": "low"}, "min": 1}, {"match": {"event": "LOOP.CONF", "detail.worst": {"gte": 0.10, "lt": 0.30}, "detail.confidence": "medium"}, "min": 1}, {"match": {"event": "LOOP.CONF", "detail.worst": {"gte": 0.30}, "detail.confidence": "high"}, "min": 1}, {"none": {"event": "LOOP.CONF", "detail.worst": {"lt": 0.10}, "detail.confidence": {"in": ["medium", "high"]}}}, {"none": {"event": "LOOP.CONF", "detail.worst": {"gte": 0.10, "lt": 0.30}, "detail.confidence": {"in": ["low", "high"]}}}]}
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: ширина долины — до подъёма борта на 20 м, шаг 50 м, предел 3 км на сторону; упор в предел даёт width_capped и (при двух упорах) closure_index null с причиной flat_valley; enclosure = mean(борта)/(width/2); closure_index = enclosure/(1+enclosure); уверенность low при упоре или enclosure<0.05, high при ≥0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md",
    "claims": [
      {"id": "C1", "text": "оба борта не поднялись на 20 м за 3 км → closure_index null, reason flat_valley, width 6000", "expect": [{"match": {"event": "MOUTH.DONE", "detail.capped_sides": 2, "detail.closure_index": null, "detail.closure_reason": "flat_valley", "detail.width_m": 6000.0}, "min": 1}]},
      {"id": "C2", "text": "V-долина со склонами 30°: closure_index ≥ 0.7, без упора", "expect": [{"match": {"event": "MOUTH.DONE", "detail.scenario": "v30", "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}]},
      {"id": "C3", "text": "один упор → width_capped true и уверенность low", "expect": [{"match": {"event": "MOUTH.DONE", "detail.scenario": "one_capped", "detail.capped_sides": 1, "detail.width_capped": true, "detail.closure_confidence": "low"}, "min": 1}]},
      {"id": "C4", "text": "enclosure < 0.05 без упора → уверенность low; enclosure ≥ 0.2 → high", "expect": [{"match": {"event": "MOUTH.DONE", "detail.enclosure": {"lt": 0.05}, "detail.closure_confidence": "low"}, "min": 1}, {"match": {"event": "MOUTH.DONE", "detail.enclosure": {"gte": 0.2}, "detail.closure_confidence": "high"}, "min": 1}, {"none": {"event": "MOUTH.DONE", "detail.enclosure": {"lt": 0.05}, "detail.closure_confidence": {"in": ["medium", "high"]}}}]}
    ]
  },
  "REQ-0004": {
    "text": "I-07b: совпадение входа и выхода у видимого русла объясняется причиной same_mountain_reason (петля / короткий кусок / касательная / вне круга выборки); при «вне круга выборки» горы входа-выхода, направление и уверенность не пишутся вовсе.",
    "source": "docs/calc/invariants.md, раздел I-07",
    "claims": [
      {"id": "C1", "text": "русло с length_2km_m = 0 и одинаковыми горами получает причину «вне круга выборки», а in_mountain/out_mountain/flow_chosen/flow_confidence остаются None", "expect": [{"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "вне круга выборки", "detail.in_mountain": null, "detail.out_mountain": null, "detail.flow_chosen": null, "detail.flow_confidence": null}, "min": 1}]},
      {"id": "C2", "text": "короткий кусок (0 < length_2km < 500) получает причину «короткий кусок» и пониженную до low уверенность", "expect": [{"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "короткий кусок", "detail.flow_confidence": "low"}, "min": 1}]},
      {"id": "C3", "text": "длинный кусок с углом < 30° получает причину «касательная»", "expect": [{"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "касательная", "detail.crossing_angle_deg": {"lt": 30.0}}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Труба — свойство всей линии: hidden_share ≥ 0.8 → kind culvert, visible false, течения нет (правило 0, flow_chosen None); река с коротким засыпанным куском (share < 0.8) остаётся рекой и видимой.",
    "source": "README.md (скрытая вода) + tests test_partly_buried_river_is_not_a_culvert / test_culvert_gets_no_flow_rule",
    "claims": [
      {"id": "C1", "text": "hidden_share 0.95 → kind culvert, visible false, flow_rule 0", "expect": [{"match": {"event": "WATER.FEATURE", "detail.hidden_share": {"gte": 0.8}, "detail.kind": "culvert", "detail.visible": false, "detail.flow_rule": 0, "detail.flow_chosen": null}, "min": 1}]},
      {"id": "C2", "text": "hidden_share 0.10 → kind river, visible true", "expect": [{"match": {"event": "WATER.FEATURE", "detail.hidden_share": {"lt": 0.8}, "detail.kind": "river", "detail.visible": true}, "min": 1}, {"none": {"event": "WATER.FEATURE", "detail.hidden_share": {"lt": 0.8}, "detail.kind": "culvert"}}]}
    ]
  },
  "REQ-0006": {
    "text": "Правила выбора направления течения: канал/труба — правило 0 без течения; явный тег направления — правило 1 high; приливная — правило 2 medium; рельеф согласен и snr ≥ 3 — правило 3 high; рельеф противоречит — правило 4 low и решает OSM; иначе правило 5 medium.",
    "source": "README.md (направление течения, «пять правил выбора»)",
    "claims": [
      {"id": "C1", "text": "приливный тег у участка даёт правило 2", "expect": [{"match": {"event": "WATER.FEATURE", "detail.tidal": true, "detail.flow_rule": 2, "detail.flow_confidence": "medium"}, "min": 1}]},
      {"id": "C2", "text": "канал получает правило 0 и flow_chosen null", "expect": [{"match": {"event": "WATER.FEATURE", "detail.kind": "canal", "detail.flow_rule": 0, "detail.flow_chosen": null}, "min": 1}]},
      {"id": "C3", "text": "не бывает правила вне 0…5", "expect": [{"none": {"event": "WATER.FEATURE", "detail.flow_rule": {"lt": 0}}}, {"none": {"event": "WATER.FEATURE", "detail.flow_rule": {"gt": 5}}}]}
    ]
  },
  "REQ-0007": {
    "text": "Склейка по имени: «River X» и «The X» — один водоток; тип куска берётся по старшему виду (river старше stream); куски одной реки получают разные uid при общем key.",
    "source": "README.md (река разрезана на десятки ways) + tests test_alias_names_merge, test_merge_kind_priority_river_over_stream",
    "claims": [
      {"id": "C1", "text": "алиасы склеиваются в одну линию", "expect": [{"match": {"event": "MERGE.DONE", "detail.lines": 1, "detail.ways": 2}, "min": 1}]},
      {"id": "C2", "text": "stream-кусок не переименовывает реку: kind линии — river", "expect": [{"match": {"event": "MERGE.DONE", "detail.kind": "river"}, "min": 1}]},
      {"id": "C3", "text": "разные куски одной реки имеют одинаковый key и разные uid", "expect": [{"match": {"event": "MERGE.UID", "detail.same_key": true, "detail.diff_uid": true}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Одна река — одна запись: остаётся кусок с наибольшим покрытием русла в радиусе участка (при равенстве — ближайший), число кусков пишется в pieces.",
    "source": "README.md (у реки одна запись) + docs/calc комментарии E-014",
    "claims": [
      {"id": "C1", "text": "главное русло вытесняет ближний обрывок: у записи pieces = число кусков", "expect": [{"match": {"event": "WATER.ONE_ENTRY", "detail.kept": 1, "detail.pieces": 2, "detail.kept_nearest_m": 41.6}, "min": 1}]}
    ]
  },
  "REQ-0009": {
    "text": "Приливность: тег OSM, иначе таблица известных границ; нет данных — null без догадок; без широкой выгрузки — null с причиной no_wide_payload; решение по положению вдоль русла даёт tidal_source known_limit.",
    "source": "README.md (приливность) + docs/calc/rivers.md ссылка + test_tidal_resolved_from_wide_payload",
    "claims": [
      {"id": "C1", "text": "нет тега и нет широкой выгрузки → tidal null, reason no_wide_payload", "expect": [{"match": {"event": "TIDAL.RESOLVE", "detail.tidal": null, "detail.tidal_reason": "no_wide_payload"}, "min": 1}]},
      {"id": "C2", "text": "по широкой выгрузке участок ниже границы прилива → tidal true, source known_limit, reason null", "expect": [{"match": {"event": "TIDAL.RESOLVE", "detail.tidal": true, "detail.tidal_source": "known_limit", "detail.tidal_reason": null}, "min": 1}]}
    ]
  },
  "REQ-0010": {
    "text": "Слияния: только между линиями русел (контуры водоёмов не участвуют, I-13/E-017); куски одной реки не дают слияния; близкие точки схлопываются (50 м); на линию не больше 5 ближайших, отсортированных по расстоянию.",
    "source": "README.md (слияния, E-017) + docs/calc/invariants.md I-13",
    "claims": [
      {"id": "C1", "text": "два куска одной реки не дают слияния", "expect": [{"match": {"event": "CONFL.DONE", "detail.total": 0}, "min": 1}]},
      {"id": "C2", "text": "пересечение разных рек даёт слияние на обеих, расстояние < 200 м", "expect": [{"match": {"event": "CONFL.DONE", "detail.total": 2}, "min": 1}, {"match": {"event": "CONFL.DONE", "detail.max_dist": {"lt": 200}}, "min": 1}]},
      {"id": "C3", "text": "зигзаг из двух пересечений даёт четыре записи (по два на реку) с разными расстояниями", "expect": [{"match": {"event": "CONFL.DONE", "detail.total": 4}, "min": 1}]}
    ]
  },
  "REQ-0011": {
    "text": "Ось по модели: спина к главной возвышенности мезо-охвата (кольцо 2–8 км), фасад — в противоположную сторону; ось не зависит от полушария.",
    "source": "README.md («Если фасад не задан…») + test_axis_does_not_depend_on_hemisphere",
    "claims": [
      {"id": "C1", "text": "холм в горе 午 (центр 180°, юг) даёт фасад 0° (север) — спина к югу", "expect": [{"match": {"event": "AXIS.MODEL", "detail.facing_deg": 0.0, "detail.hill_center_deg": 180.0, "detail.source": "model"}, "min": 1}]}
    ]
  },
  "REQ-0012": {
    "text": "I-11: блок algo собирается только из констант модулей, без ручных строк версий; версия pack совпадает с ALGO_VERSION.",
    "source": "docs/calc/invariants.md, I-11",
    "claims": [
      {"id": "C1", "text": "ALGO.pack == pack.ALGO_VERSION и все ключи из констант модулей", "expect": [{"match": {"event": "ALGO.CHECK", "detail.pack_matches": true, "detail.all_from_modules": true}, "min": 1}]}
    ]
  },
  "REQ-0013": {
    "text": "Пороги пакета воды: реки до 3 км, док/море — до 2 км, прочая вода — до 1 км; объекты со слияниями остаются в пакете.",
    "source": "pack.py RIVER_KEEP_M/OTHER_KEEP_M/WATERBODY_KEEP_M + E-018",
    "claims": [
      {"id": "C1", "text": "река в 2.9 км остаётся, река в 3.1 км без слияний отбрасывается", "expect": [{"match": {"event": "TRIM.DONE", "detail.river_near_kept": true, "detail.river_far_kept": false}, "min": 1}]},
      {"id": "C2", "text": "док в 1.8 км остаётся (E-018)", "expect": [{"match": {"event": "TRIM.DONE", "detail.dock_mid_kept": true}, "min": 1}]},
      {"id": "C3", "text": "ручей в 1.5 км без слияний отбрасывается", "expect": [{"match": {"event": "TRIM.DONE", "detail.stream_mid_kept": false}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import importlib
import inspect

import numpy as np


def _named(target, args):
    """Привязать аргументы вызова к именам параметров функции.

    Проба отдаёт словарь аргументов; позиционные и именованные различаем по ключам,
    а имена берём из сигнатуры самой функции — другим путём, чем код.
    """
    if "args" in args or "kwargs" in args:
        module_name, func_name = target.split(":")
        func = getattr(importlib.import_module(module_name), func_name)
        ba = inspect.signature(func).bind(*args.get("args", ()), **args.get("kwargs", {}))
        ba.apply_defaults()
        return dict(ba.arguments)
    return dict(args)


def prove_mountain_bounds(args, result):
    named = _named("geosite.geo:mountain_bounds", args)
    mountain = named.get("mountain") or (named.get("args") or [None])[0]
    frm, to = result
    span = (to - frm) % 360.0
    emit("MOUNT.BOUNDS", req=["REQ-0001"],
         detail={"mountain": mountain, "from_deg": float(frm), "to_deg": float(to),
                 "span_deg": float(span)})


def prove_loop_confidence(args, result):
    named = _named("geosite.water:loop_confidence", args)
    ratio = named["ratio"]
    turn = named["turn_deg"]
    area_k = named["area_k"]
    margins, confidence = result
    worst = min(margins.values())
    emit("LOOP.CONF", req=["REQ-0002"],
         detail={"ratio": float(ratio), "turn_deg": float(turn), "area_k": float(area_k),
                 "margin_ratio": float(margins.get("ratio", 0.0)),
                 "worst": float(worst), "confidence": confidence})


def prove_water_mouth(args, result):
    m = result
    if m is None:
        return
    named = _named("geosite.water:_water_mouth", args)
    emit("MOUTH.DONE", req=["REQ-0003"],
         detail={"scenario": named.get("scenario", ""),
                 "capped_sides": m.get("capped_sides"),
                 "width_capped": m.get("width_capped"),
                 "width_m": m.get("width_m"),
                 "closure_index": m.get("closure_index"),
                 "closure_reason": m.get("closure_reason"),
                 "enclosure": m.get("enclosure"),
                 "closure_confidence": m.get("closure_confidence")})


def prove_measure_feature(args, result):
    m = result
    if m is None:
        return
    detail = {
        "name": m.name, "kind": m.kind, "visible": m.visible,
        "hidden_share": m.hidden_share, "tidal": m.tidal,
        "tidal_source": m.tidal_source, "tidal_reason": m.tidal_reason,
        "flow_rule": m.flow_rule, "flow_chosen": m.flow_chosen,
        "flow_confidence": m.flow_confidence,
        "in_mountain": m.in_mountain, "out_mountain": m.out_mountain,
        "same_mountain_reason": m.same_mountain_reason,
        "length_2km_m": m.length_2km_m,
        "crossing_angle_deg": m.crossing_angle_deg,
    }
    emit("WATER.FEATURE", req=["REQ-0004", "REQ-0005", "REQ-0006", "REQ-0009"], detail=detail)
    if m.same_mountain_reason is not None or (m.in_mountain and m.in_mountain == m.out_mountain):
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0004"], detail=detail)


def prove_merge_by_name(args, result):
    lines = result
    if not lines:
        return
    names = {l.name for l in lines}
    emit("MERGE.DONE", req=["REQ-0007"],
         detail={"lines": len(lines), "ways": lines[0].ways, "kind": lines[0].kind,
                 "names": sorted(n or "" for n in names)})
    if len(lines) > 1:
        same_key = len({l.key for l in lines}) < len(lines)
        diff_uid = len({l.uid for l in lines}) == len(lines)
        emit("MERGE.UID", req=["REQ-0007"],
             detail={"same_key": same_key, "diff_uid": diff_uid})


def prove_one_entry(args, result):
    kept = result
    named = _named("geosite.water:_one_entry_per_name", args)
    inputs = named.get("_inputs") or []
    emit("WATER.ONE_ENTRY", req=["REQ-0008"],
         detail={"kept": len(kept),
                 "pieces": kept[0].pieces if kept else None,
                 "kept_nearest_m": kept[0].nearest_m if kept else None,
                 "inputs_nearest": sorted(m.nearest_m for m in inputs)})


def prove_resolve_tidal_by_reach(args, result):
    named = _named("geosite.water:_resolve_tidal_by_reach", args)
    metrics = named["metrics"]
    for m in metrics:
        if getattr(m, "name", None) and (getattr(m, "tidal_source", None) == "known_limit"
                                         or getattr(m, "tidal_reason", None) == "no_wide_payload"):
            emit("TIDAL.RESOLVE", req=["REQ-0009"],
                 detail={"tidal": m.tidal, "tidal_source": m.tidal_source,
                         "tidal_reason": m.tidal_reason, "name": m.name})


def prove_find_confluences(args, result):
    res = result
    total = sum(len(v) for v in res.values())
    max_dist = max((item["dist_m"] for items in res.values() for item in items), default=None)
    emit("CONFL.DONE", req=["REQ-0010"],
         detail={"total": total, "max_dist": max_dist})


def prove_model_facing(args, result):
    facing, why = result
    named = _named("geosite.cli:_model_facing", args)
    measured = named["measured"]
    best = max(measured["sectors"], key=lambda s: s["rings"][2]["max_rel_elev_m"])
    hill = best["mountain"]
    center = (geo_index(hill) * 15.0) % 360.0
    emit("AXIS.MODEL", req=["REQ-0011"],
         detail={"facing_deg": float(facing), "hill_mountain": hill,
                 "hill_center_deg": center, "source": "model"})


def geo_index(mountain):
    from geosite import geo
    return geo.MOUNTAINS.index(mountain)


def prove_trim_water(args, result):
    named = _named("geosite.pack:trim_water", args)
    inputs, kept = named["objects"], result
    def kept_by(name):
        for m in inputs:
            if m.name == name:
                return any(k is m for k in kept)
        return None
    emit("TRIM.DONE", req=["REQ-0013"],
         detail={"river_near_kept": kept_by("NearRiver"),
                 "river_far_kept": kept_by("FarRiver"),
                 "dock_mid_kept": kept_by("MidDock"),
                 "stream_mid_kept": kept_by("MidStream")})


def prove_algo(args, result):
    from geosite import calibrate, climate, geocode, landcover, pack as pack_mod, sun, terrain, water
    expected = {
        "water": water.ALGO_VERSION, "terrain": terrain.ALGO_VERSION,
        "geocode": geocode.ALGO_VERSION, "climate": climate.ALGO_VERSION,
        "sun": sun.ALGO_VERSION, "landcover": landcover.ALGO_VERSION,
        "calibrate": calibrate.ALGO_VERSION, "pack": pack_mod.ALGO_VERSION,
    }
    emit("ALGO.CHECK", req=["REQ-0012"],
         detail={"pack_matches": pack_mod.ALGO.get("pack") == pack_mod.ALGO_VERSION,
                 "all_from_modules": pack_mod.ALGO == expected})


PROVE = {
    "geosite.geo:mountain_bounds": prove_mountain_bounds,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:build_pack": prove_algo,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызовы кода, без assert. Детали пишет provers.py."""

from __future__ import annotations

import numpy as np
import pytest

from geosite import geo, water


M_PER_DEG_LAT = 111132.0
M_PER_DEG_LON = 69813.0   # на широте 51°


def test_mountain_bounds_all():
    for m in geo.MOUNTAINS:
        geo.mountain_bounds(m)


def test_loop_confidence_bands():
    water.loop_confidence(ratio=3.0, turn_deg=180.0, area_k=0.05)      # worst 0 → low
    water.loop_confidence(ratio=3.3, turn_deg=200.0, area_k=0.06)      # worst ~0.1 → medium
    water.loop_confidence(ratio=6.0, turn_deg=360.0, area_k=0.5)       # worst ≥ 0.3 → high
    water.loop_confidence(ratio=3.05, turn_deg=185.0, area_k=0.052)    # Темза Сити → low


def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    res = 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _center(g):
    return np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])


def test_mouth_v_valley_30():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, _ = np.meshgrid(xs, xs)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g),
                       scenario="v30")


def test_mouth_flat_valley():
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g),
                       scenario="flat")


def test_mouth_one_side_capped():
    # левый борт крутой (подъём найден), правый — плоский до предела 3 км
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, _ = np.meshgrid(xs, xs)
    z = 100.0 + np.where(xx < 0, np.abs(xx) * np.tan(np.radians(30.0)), 0.0)
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g),
                       scenario="one_capped")


def test_mouth_enclosure_bands():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, _ = np.meshgrid(xs, xs)
    # пологие борта: подъём 20 м на ~2 км, enclosure < 0.05 → low
    z = 100.0 + np.abs(xx) * 0.011
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g),
                       scenario="low_enc")
    # крутые борта: enclosure ≥ 0.2 → high
    z = 100.0 + np.abs(xx) * np.tan(np.radians(45.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g),
                       scenario="high_enc")


def _feature(osm_id, name, coords, kind="river", tags=None, hidden_share=0.0):
    f = water.Feature(osm_id, "way", name, kind, tags or {"waterway": "river"}, coords, False)
    f.key = f"osm-{name.lower()}-{kind}"
    f.hidden_share = hidden_share
    return f


def test_same_mountain_outside_circle():
    # русло в 2.1–2.4 км к востоку: в круг 2 км не заходит, вход и выход — гора 卯
    coords = [(0.03, 51.0), (0.035, 51.0)]
    f = _feature(3, "Far", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)


def test_same_mountain_short_piece():
    # хорда у верха круга 2 км: длина внутри ~400 м < 500, вход и выход — гора 子
    lat = 51.0 + 1990.0 / M_PER_DEG_LAT
    coords = [(-0.03, lat), (0.03, lat)]
    f = _feature(2, "Short", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)


def test_same_mountain_tangent():
    # русло входит в круг 2 км у горы 子 (азимут +5°), уходит под землю в центре,
    # выходит у азимута −5°: вход и выход в одной горе, угол ~10° < 30°, длина внутри > 500 м
    dlon = lambda m: m / M_PER_DEG_LON
    dlat = lambda m: m / M_PER_DEG_LAT
    coords = [
        (-dlon(3000), 51.0 + dlat(4000)),        # снаружи, северо-запад
        (dlon(174), 51.0 + dlat(1992)),          # вход в круг, азимут ~+5° (子)
        (0.0, 51.0 + dlat(1000)),
        (0.0, 51.0),                             # под участком
        (0.0, 51.0 + dlat(1000)),
        (-dlon(174), 51.0 + dlat(1992)),         # выход из круга, азимут ~−5° (子)
        (dlon(3000), 51.0 + dlat(4000)),         # снаружи, северо-восток
    ]
    f = _feature(4, "Tan", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)


def test_culvert_rules():
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.95, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river", "tunnel": "culvert"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    canal = water.MergedLine("osm-canal", "Canal", "canal", coords, 1, False, 0.0,
                             tags={"waterway": "canal"})
    water.measure_feature(canal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    tidal = water.MergedLine("osm-tidal", "T", "river", coords, 1, False, 0.0,
                             tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_merge_alias_and_kind():
    a = water.Feature(11, "way", "River Loddon", "river", {"waterway": "river"},
                      [(0.000, 51.0), (0.0005, 51.0)], False)
    a.key = "osm-a-river"
    b = water.Feature(12, "way", "The Loddon", "stream", {"waterway": "stream"},
                      [(0.0006, 51.0), (0.001, 51.0)], False)
    b.key = "osm-b-river"
    water.merge_by_name([a, b])
    big = water.Feature(13, "way", "Волга", "stream", {"waterway": "stream"},
                        [(0.000 + i * 0.001, 51.5) for i in range(30)], False)
    big.key = "osm-big-river"
    part = water.Feature(14, "way", "Волга", "river", {"waterway": "river"},
                         [(0.035, 51.5), (0.040, 51.5)], False)
    part.key = "osm-part-river"
    water.merge_by_name([big, part])
    c1 = water.Feature(15, "way", "R", "river", {"waterway": "river"},
                       [(0.0, 51.0), (0.001, 51.0)], False)
    c2 = water.Feature(16, "way", "R", "river", {"waterway": "river"},
                       [(0.03, 51.0), (0.031, 51.0)], False)
    c1.key = c2.key = "osm-c-river"
    water.merge_by_name([c1, c2])


def test_one_entry_main_channel():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                            uid="a", tags={})
    stub = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.00020, 51.0002), (-0.00020, 51.0010)], 1, False, 0.0,
                            uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630,
                              _inputs=[m_stub, m_main])


def test_tidal_no_wide_payload():
    coords = [(0.030, 51.0), (0.035, 51.0)]
    f = _feature(21, "River Known", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    metric = water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    metric.tidal = None
    metric.tidal_source = None
    water._resolve_tidal_by_reach([metric], 51.0, 0.0, epsg=32630, site_xy=site,
                                  radius_m=8000, wide_payload=None, allow_network=False)


def test_confluence_cases():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)

    def make(name, coords, osm_id, kind="river"):
        f = water.Feature(osm_id, "way", name, kind, {"waterway": "river"}, coords, False)
        f.key = f"osm-{name.lower()}-{kind}"
        return f

    # куски одной реки — слияния нет
    site = np.array(tr.transform(0.0, 51.0))
    n1 = make("R", [(0.000, 51.002), (0.010, 51.002)], 1)
    n2 = make("R", [(0.000, 50.998), (0.010, 50.998)], 2)
    n1.uid, n2.uid = "r-n", "r-s"
    water.find_confluences([n1, n2], site_xy=site, epsg=32630, radius_m=8000)

    # пересечение разных рек
    site = np.array(tr.transform(-0.0975, 51.50))
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], 11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], 22)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)

    # зигзаг: два пересечения
    site = np.array(tr.transform(-0.10, 51.50))
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], 31)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], 32)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)


def test_axis_model():
    from geosite.cli import _model_facing
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 120.0 if name == "午" else 5.0}] * 3
        sectors.append({"mountain": name, "rings": rings})
    _model_facing({"sectors": sectors})


def test_trim_water_thresholds():
    from geosite.pack import trim_water
    from geosite.water import WaterMetrics

    def metric(name, kind, nearest, coords, confs=None):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=confs or [],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm",
            coords=coords)

    objs = [
        metric("NearRiver", "river", 2900.0, [(0.0, 51.0), (0.001, 51.0)]),
        metric("FarRiver", "river", 3100.0, [(0.03, 51.0), (0.031, 51.0)]),
        metric("MidDock", "dock", 1800.0, [(0.0, 51.0), (0.001, 51.0)]),
        metric("MidStream", "stream", 1500.0, [(0.0, 51.0), (0.001, 51.0)]),
    ]
    trim_water(objs)
>>>

<<<FILE bugs.json
{
  "REQ-0011#C1": "cli._model_facing вычисляет азимут горы как idx*15 по позиции в geo.MOUNTAINS, но список начинается с 子 (север, 0°), а гора 午 (центр 180°) стоит на позиции 8 → получается 120°. Фасад для холма на юге выходит 300°, а не 0°: спина оказывается к юго-востоку (巽), а не к 午 — «спина к главной возвышенности» не выполняется."
}
>>>
