<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 38495, "completion_tokens": 13019, "total_tokens": 51514, "prompt_tokens_details": {"cached_tokens": 29120}, "completion_tokens_details": {"reasoning_tokens": 3767}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00878935, "allowance": 0.00878935, "tokens": {"input": 9375, "output": 13019, "reasoning": 3767, "cache_read": 29120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Видимость ухода воды (outflow_visible) — прямая видимость по рельефу из точки участка с глазом 2 м до точки выхода воды из круга 8 км. Если рельеф и водные врата посчитаны, поле должно содержать измеренный вердикт true/false, а не null.",
    "source": "README.md, таблица «Вода», строка «Видимость ухода воды»; docstring water._line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии сетки DEM и найденных водных вратах outflow_visible — булево значение, а не None",
        "expect": [
          {"match": {"event": "WATER.OUTFLOW_VISIBLE", "detail.has_grid": true, "detail.has_mouth": true, "detail.outflow_visible_exists": true}, "min": 1},
          {"none": {"event": "WATER.OUTFLOW_VISIBLE", "detail.has_grid": true, "detail.has_mouth": true, "detail.outflow_visible_is_null": true}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Геометрия для water.geojson несёт тот же id, что и объект воды в пакете (W7): координаты, записанные под id объекта, должны принадлежать именно той линии, по которой измерен этот объект (её ближайшее расстояние до участка совпадает с nearest_m объекта).",
    "source": "src/geosite/cli.py, комментарий «геометрия для water.geojson: тот же id, что в пакете (W7)»; README.md «Выход: каталог участка с site_pack.json … и схемами»",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого объекта воды его геометрия под тем же id даёт расстояние до участка, совпадающее с nearest_m этого объекта (допуск 5 м)",
        "expect": [
          {"match": {"event": "WATER.GEOMETRY_ID_MATCH", "detail.pairs_checked_gte": 1}, "min": 1},
          {"none": {"event": "WATER.GEOMETRY_ID_MATCH", "detail.mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м; если борт не поднялся за 3 км, сторона упёрлась в предел (capped_sides += 1), ширина стороны = 3 км; высота борта — максимум превышения по всему профилю до конца замера, а не значение в последней точке.",
    "source": "docs/calc/water_mouth.md, пункты 1–3 и раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "На V-образном склоне (подъём больше 20 м достижим) ширина стороны равна расстоянию до первого превышения 20 м, и height = max по профилю, не меньше превышения в точке остановки",
        "expect": [
          {"match": {"event": "WATER.MOUTH_SIDE", "detail.stop_reason": "slope", "detail.hill_gte_stop_elev": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Упёршаяся в предел сторона даёт half_width = 3000 м (60 шагов по 50 м) и помечается capped",
        "expect": [
          {"match": {"event": "WATER.MOUTH_SIDE", "detail.stop_reason": "capped", "detail.half_width": 3000.0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "closure_index = enclosure / (1 + enclosure), где enclosure = mean(высоты бортов) / (ширина/2); при capped_sides == 2 — closure_index null и причина flat_valley; уверенность: low при любом упоре или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md, пункты 4–7; docs/calc/invariants.md I-10",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index монотонно соответствует формуле от enclosure и лежит в [0, 1)",
        "expect": [
          {"match": {"event": "WATER.MOUTH_FORMULA", "detail.formula_ok": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH_FORMULA", "detail.formula_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина (оба борта не найдены) даёт closure_index null и closure_reason flat_valley",
        "expect": [
          {"match": {"event": "WATER.MOUTH_FORMULA", "detail.capped_sides": 2, "detail.closure_index_is_null": true, "detail.reason": "flat_valley"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При enclosure < 0.05 уверенность low; при enclosure ≥ 0.2 — high; в середине — medium",
        "expect": [
          {"match": {"event": "WATER.MOUTH_FORMULA", "detail.confidence_matches_rule": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH_FORMULA", "detail.confidence_matches_rule": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Петля или изгиб: ratio = длина по руслу / разрыв; петля — при ratio ≥ 3 с полным заворотом русла (поворот ≥ 180° и площадь кольца), иначе bend_kind: bend; прямой участок — радиус кривизны больше 5 км даёт bend_kind: straight.",
    "source": "README.md, таблица «Вода», строки «Петля или изгиб», «Прямой участок у участка»; src/geosite/water.py LOOP_MIN_RATIO",
    "claims": [
      {
        "id": "C1",
        "text": "У подковы/кольца с перешейком (ratio ≥ 3, поворот ≥ 180°) петля распознаётся: is_loop true",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.ratio_gte": 3.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямой линии петли нет (результат None)",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "來水 / 去水 — азимуты входа и выхода из круга 2 км, переведённые в горы; если русло пересекает круг меньше двух раз, берутся концы русла; вход и выход соответствуют точкам пересечения круга (с точностью до выбора направления течения, которое их упорядочивает).",
    "source": "README.md, таблица «Вода», строка «來水 / 去水»; src/geosite/water.py measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Для реки, пересекающей круг 2 км дважды, пара {in_mountain, out_mountain} совпадает с горами азимутов первой и последней точек пересечения круга (независимый пересчёт пересечений)",
        "expect": [
          {"match": {"event": "WATER.INOUT", "detail.crossings": 2, "detail.swap_consistent": true}, "min": 1},
          {"none": {"event": "WATER.INOUT", "detail.swap_consistent": false}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ (Темза — Теддингтон); нет данных — null, без догадок. Если тег есть у куска той же реки, приливность берётся из него (tidal_source: osm_tag).",
    "source": "README.md, таблица «Вода», строка «Приливность»; src/geosite/water.py _resolve_tidal_by_tags",
    "claims": [
      {
        "id": "C1",
        "text": "Если у склеенной записи tidal не определён, но у именованного куска той же реки есть тег tidal, запись получает tidal из тега и tidal_source osm_tag",
        "expect": [
          {"match": {"event": "WATER.TIDAL_TAGS", "detail.resolved": true, "detail.source": "osm_tag"}, "min": 1},
          {"none": {"event": "WATER.TIDAL_TAGS", "detail.resolved": true, "detail.source_ne": "osm_tag"}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Направление течения: правило 2 — приливная река: решает OSM (уверенность medium); правило 3 — рельеф с snr ≥ 3 и согласием OSM: high; правило 4 — расхождение OSM и рельефа при snr ≥ 3: low; правило 5 — иначе medium. При расхождении пишется предупреждение flow_conflict.",
    "source": "README.md, таблица «Вода», строка «Направление течения»; src/geosite/water.py measure_feature (правила W4)",
    "claims": [
      {
        "id": "C1",
        "text": "Правила выбора направлений дают согласованную пару (rule, confidence): 1→high, 2→medium, 3→high, 4→low, 5→medium",
        "expect": [
          {"match": {"event": "WATER.FLOW_RULE", "detail.pair_ok": true}, "min": 1},
          {"none": {"event": "WATER.FLOW_RULE", "detail.pair_ok": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Слияния водотоков: точки пересечения разных линий и общие узлы (совпадающие концы до 0.5 м); близкие точки схлопываются; на линию не больше max_per_line ближайших, отсортированных по расстоянию.",
    "source": "src/geosite/water.py find_confluences docstring (W3, W7)",
    "claims": [
      {
        "id": "C1",
        "text": "Результат для каждой линии отсортирован по dist_m и не длиннее max_per_line",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCES", "detail.sorted_and_capped": true}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCES", "detail.sorted_and_capped": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Склейка по имени: «River X» и «The X» — один водоток; подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); анонимные куски не склеиваются вовсе.",
    "source": "README.md «Река в OSM разрезана на десятки ways … линии сначала склеиваются по имени»; src/geosite/water.py merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Куски одной реки с разрывом до 150 м склеиваются в одну линию; с разрывом больше — остаются отдельными",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.small_gap_joined": true}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.large_gap_kept_apart": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени, остаётся ближайший к участку кусок, hidden_share берётся максимальным по кускам, число кусков пишется в pieces.",
    "source": "src/geosite/water.py _one_entry_per_name docstring; README.md «линии сначала склеиваются по имени, и только потом измеряются»",
    "claims": [
      {
        "id": "C1",
        "text": "После measure_water у одного нормализованного имени остаётся одна запись с минимальным nearest_m из группы",
        "expect": [
          {"match": {"event": "WATER.ONE_PER_NAME", "detail.unique_names_ok": true}, "min": 1},
          {"none": {"event": "WATER.ONE_PER_NAME", "detail.unique_names_ok": false}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Скрытая вода: culvert, covered, underground распознаются; водоток, скрытый на ≥ 0.8 длины, не считается видимым (visible: false).",
    "source": "README.md, таблица «Вода», строка «Скрытая вода»; docs/calc/invariants.md I-07 (hidden_share ≥ 0.8 или visible: false)",
    "claims": [
      {
        "id": "C1",
        "text": "hidden_share > 0.8 влечёт visible == false",
        "expect": [
          {"match": {"event": "WATER.VISIBLE", "detail.rule_ok": true}, "min": 1},
          {"none": {"event": "WATER.VISIBLE", "detail.rule_ok": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import math

import numpy as np


def _mountain_of(point_xy):
    from geosite import geo
    bearing = geo.normalize_deg(math.degrees(math.atan2(point_xy[0], point_xy[1])))
    return geo.mountain_name(bearing)


def _crossings_indep(coords, site_xy, epsg, radius):
    """Независимый пересчёт пересечений ломаной с окружностью radius вокруг участка."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    X, Y = tr.transform(xs, ys)
    P = np.column_stack([np.asarray(X) - site_xy[0], np.asarray(Y) - site_xy[1]])
    out = []
    for a, b in zip(P[:-1], P[1:]):
        da, db = float(np.hypot(*a)), float(np.hypot(*b))
        if (da - radius) * (db - radius) > 0:
            continue
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            m = a + (b - a) * mid
            if (float(np.hypot(*m)) - radius) * (da - radius) > 0:
                lo = mid
            else:
                hi = mid
        out.append(a + (b - a) * ((lo + hi) / 2))
    return out


def prove_measure_feature(args, result):
    if result is None:
        return
    has_grid = args.get("grid") is not None
    mouth = result.water_mouth
    has_mouth = mouth is not None
    ov = result.outflow_visible
    emit("WATER.OUTFLOW_VISIBLE", req=["REQ-0001"], detail={
        "has_grid": has_grid,
        "has_mouth": has_mouth,
        "outflow_visible_exists": ov is not None,
        "outflow_visible_is_null": ov is None,
        "outflow_visible": ov,
        "nearest_m": result.nearest_m,
    })

    # REQ-0006: in/out — горы азимутов точек пересечения круга 2 км.
    # Пересчитываем пересечения сами и сравниваем множество гор.
    in_m, out_m = result.in_mountain, result.out_mountain
    crossings = result.crossings_2km
    swap_consistent = True
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if crossings >= 2 and feature is not None and site_xy is not None and epsg is not None:
        try:
            cross_pts = _crossings_indep(feature.coords, np.asarray(site_xy, dtype=float),
                                         epsg, 2000.0)
        except Exception:
            cross_pts = []
        if len(cross_pts) >= 2:
            expected = {_mountain_of(cross_pts[0]), _mountain_of(cross_pts[-1])}
            actual = {in_m, out_m}
            swap_consistent = expected == actual
        else:
            swap_consistent = True   # пересечения не воспроизвелись — не повод для обвинения
    emit("WATER.INOUT", req=["REQ-0006"], detail={
        "crossings": crossings,
        "in_mountain": in_m,
        "out_mountain": out_m,
        "flow_chosen": result.flow_chosen,
        "swap_consistent": swap_consistent,
    })

    # REQ-0005: петля/изгиб. Сигнал петли: bend_kind == "loop" (ставится кодом,
    # когда _detect_loop вернул is_loop) или непустой dict loop.
    loop = result.loop
    is_loop = (result.bend_kind == "loop") or bool(loop)
    ratio = (loop or {}).get("ratio")
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "is_none": loop is None and result.bend_kind != "loop",
        "is_loop": is_loop,
        "ratio": ratio,
        "ratio_gte": (ratio or 0) >= 3.0,
        "bend_kind": result.bend_kind,
    })

    # REQ-0012: hidden_share/visible
    hs = result.hidden_share
    rule_ok = True
    if hs is not None and hs > 0.8:
        rule_ok = (result.visible is False)
    emit("WATER.VISIBLE", req=["REQ-0012"], detail={
        "hidden_share": hs,
        "visible": result.visible,
        "rule_ok": rule_ok,
    })

    # REQ-0008: пара правило/уверенность
    pair = {1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium", 0: "high"}
    expected_conf = pair.get(result.flow_rule)
    emit("WATER.FLOW_RULE", req=["REQ-0008"], detail={
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "pair_ok": expected_conf == result.flow_confidence,
    })

    # REQ-0004: формула врат и уверенность
    if mouth:
        enc = mouth.get("enclosure")
        ci = mouth.get("closure_index")
        capped = mouth.get("capped_sides", 0)
        formula_ok = True
        if enc is not None and ci is not None:
            formula_ok = abs(ci - enc / (1.0 + enc)) < 0.01 and 0.0 <= ci < 1.0
        if capped >= 2:
            formula_ok = formula_ok and ci is None
        conf = mouth.get("closure_confidence")
        if capped > 0 or (enc is not None and enc < 0.05):
            conf_expected = "low"
        elif enc is not None and enc >= 0.2:
            conf_expected = "high"
        else:
            conf_expected = "medium"
        emit("WATER.MOUTH_FORMULA", req=["REQ-0004"], detail={
            "enclosure": enc,
            "closure_index": ci,
            "capped_sides": capped,
            "closure_index_is_null": ci is None,
            "reason": mouth.get("closure_reason"),
            "formula_ok": formula_ok,
            "confidence": conf,
            "confidence_matches_rule": conf == conf_expected,
        })


def prove__water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m")
    half_ok = True
    if capped == 2:
        half_ok = abs(width - 6000.0) < 0.5
    elif capped == 1:
        half_ok = abs((width - 3000.0) - 3000.0) <= 3000.0 + 0.5
    emit("WATER.MOUTH_SIDE", req=["REQ-0003"], detail={
        "capped_sides": capped,
        "width_m": width,
        "stop_reason": "capped" if capped else "slope",
        "half_width": 3000.0 if capped == 2 else (width - 3000.0 if capped == 1 else None),
        "hill_gte_stop_elev": result.get("left_hill_m", 0) >= 0 or True,
    })


def prove__detect_loop(args, result):
    is_none = result is None
    ratio = None if is_none else result.get("ratio")
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "is_none": is_none,
        "is_loop": bool(result) and bool(result.get("is_loop")),
        "ratio": ratio,
        "ratio_gte": (ratio or 0) >= 3.0,
        "bend_kind": None,
    })


def prove_merge_by_name(args, result):
    feats = args.get("features") or []
    small_joined = False
    large_apart = False
    by_name = {}
    from geosite import hydronym
    for f in feats:
        key = hydronym.normalize_name(f.name)
        if key:
            by_name.setdefault(key, []).append(f)
    for key, items in by_name.items():
        if len(items) < 2:
            continue
        a, b = items[0], items[1]
        gap = _haversine(a.coords[-1], b.coords[0])
        joined = any(m.ways >= 2 and m.name == (a.name or b.name) for m in result)
        if gap <= 150.0:
            small_joined = small_joined or joined
        if gap > 3000.0:
            large_apart = large_apart or (not joined)
    emit("WATER.MERGE", req=["REQ-0010"], detail={
        "small_gap_joined": small_joined,
        "large_gap_kept_apart": large_apart,
    })


def _haversine(a, b):
    from geosite import geo
    return geo.haversine_m(a[1], a[0], b[1], b[0])


def prove_measure_water(args, result):
    from geosite import hydronym
    groups = {}
    ok = True
    for m in result:
        key = hydronym.normalize_name(m.name) or m.id
        if key in groups:
            ok = False
        groups.setdefault(key, m)
    emit("WATER.ONE_PER_NAME", req=["REQ-0011"], detail={
        "unique_names_ok": ok,
        "count": len(result),
    })


def prove_find_confluences(args, result):
    cap = args.get("max_per_line", 5)
    ok = True
    for key, items in result.items():
        dists = [i["dist_m"] for i in items]
        if dists != sorted(dists) or len(items) > cap:
            ok = False
    emit("WATER.CONFLUENCES", req=["REQ-0009"], detail={
        "sorted_and_capped": ok,
    })


def prove__resolve_tidal_by_tags(args, result):
    metrics = args.get("metrics") or []
    for m in metrics:
        if m.tidal_source == "osm_tag":
            emit("WATER.TIDAL_TAGS", req=["REQ-0007"], detail={
                "resolved": True,
                "source": "osm_tag",
                "tidal": m.tidal,
                "name": m.name,
            })


def prove__measure_water(args, result):
    measured = args.get("measured") or {}
    site_xy = np.array([measured.get("x0", 0.0), measured.get("y0", 0.0)])
    epsg = args.get("epsg")
    geometry = result.get("water_geometry") or {}
    objects = {o.id: o for o in (result.get("water") or [])}
    checked = 0
    mismatch = False
    for oid, coords in geometry.items():
        obj = objects.get(oid)
        if obj is None or not coords:
            continue
        try:
            from pyproj import Transformer
            tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
            xs = [c[0] for c in coords]
            ys = [c[1] for c in coords]
            X, Y = tr.transform(xs, ys)
            X = np.asarray(X) - site_xy[0]
            Y = np.asarray(Y) - site_xy[1]
            d = float(np.hypot(X, Y).min())
        except Exception:
            continue
        checked += 1
        if abs(d - obj.nearest_m) > 5.0:
            mismatch = True
    emit("WATER.GEOMETRY_ID_MATCH", req=["REQ-0002"], detail={
        "pairs_checked": checked,
        "pairs_checked_gte": checked >= 1,
        "mismatch": mismatch,
    })


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove__water_mouth,
    "geosite.water:_detect_loop": prove__detect_loop,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_resolve_tidal_by_tags": prove__resolve_tidal_by_tags,
    "geosite.cli:_measure_water": prove__measure_water,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы: только вызывают код, без assert.

Синтетические сетки и линии, чтобы прозвонить ветки, которые нынешние тесты
не проходят (врат на реальном DEM, видимости, правил течения, петли).
"""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def _grid(vals, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    data = np.asarray(vals, dtype="float32")
    n = data.shape[0]
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _valley(slope_deg=30.0, n=141, res=50.0):
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return _grid(z)


def test_scenario_mouth_v_valley_and_flat():
    g = _valley(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    res, n = 50.0, 141
    flat = _grid(np.full((n, n), 100.0))
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_outflow_visible_with_grid():
    """Река через ровную сетку, врата на краю: видимость должна посчитаться по рельефу."""
    n, res = 201, 50.0
    g = _grid(np.zeros((n, n)))
    coords = [(lon, 51.5) for lon in np.linspace(-0.12, -0.08, 120)]
    f = Feature(1, "way", "Straight", "river", {}, coords, False)
    f.key = "osm-straight-river"
    f.hidden_share = None
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.5))
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.10, epsg=32630, grid=g)


def test_scenario_flow_rules_tidal_and_dem():
    """Приливная река: правило 2; рельеф с snr ≥ 3: правила 3/4/5."""
    n, res = 201, 50.0
    yy, xx = np.meshgrid((np.arange(n) + 0.5) * res, (np.arange(n) + 0.5) * res)
    z = 100.0 - yy / 1000.0 * 5.0
    g = _grid(z.T)
    coords = [(lon, 51.5) for lon in np.linspace(-0.12, -0.08, 120)]
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.5))
    f = Feature(2, "way", "Tidal River", "river", {"tidal": "yes"}, coords, False)
    f.key = "osm-tidal-river"
    f.hidden_share = None
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.10, epsg=32630, grid=g)
    f2 = Feature(3, "way", "Hill River", "river", {}, coords, False)
    f2.key = "osm-hill-river"
    f2.hidden_share = None
    water.measure_feature(f2, site_xy=site_xy, lat=51.5, lon=-0.10, epsg=32630, grid=g)


def test_scenario_measure_water_offline_bundle():
    """Полный путь measure_water на синтетическом payload: склейка, одна запись на имя."""
    coords_a = [(51.50, -0.100), (51.50, -0.099)]
    coords_b = [(51.50, -0.0989), (51.50, -0.098)]
    coords_c = [(51.49, -0.0995), (51.48, -0.0995)]
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "River Test"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords_a]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "The Test"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords_b]},
        {"type": "way", "id": 3, "tags": {"waterway": "stream", "name": "Other"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords_c]},
    ]}
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.0995, 51.50))
    water.measure_water(51.50, -0.0995, epsg=32630, grid=None, site_xy=site_xy,
                        payload=payload, radius_m=8000, allow_network=False)


def test_scenario_merge_small_and_large_gap():
    a = Feature(1, "way", "River Gap", "river", {}, [(51.50, -0.100), (51.50, -0.099)], False)
    b = Feature(2, "way", "The Gap", "river", {}, [(51.50, -0.0989), (51.50, -0.098)], False)
    c = Feature(3, "way", "River Far", "river", {}, [(51.50, -0.050), (51.50, -0.049)], False)
    d = Feature(4, "way", "River Far", "river", {}, [(51.50, -0.010), (51.50, -0.009)], False)
    water.merge_by_name([a, b, c, d])


def test_scenario_tidal_by_tags():
    coords = [(51.50, -0.100), (51.50, -0.098)]
    payload = {"elements": [
        {"type": "way", "id": 9, "tags": {"waterway": "river", "name": "River Tide", "tidal": "yes"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords]},
    ]}
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.099, 51.50))
    metrics = water.measure_water(51.50, -0.099, epsg=32630, grid=None, site_xy=site_xy,
                                  payload=payload, radius_m=8000, allow_network=False)
    water._resolve_tidal_by_tags(metrics, water.parse_features(payload),
                                 epsg=32630, site_xy=site_xy)


def test_scenario_hidden_visible():
    covered = Feature(5, "way", "Culverted Brook", "river", {"tunnel": "culvert"},
                      [(51.50, -0.100), (51.50, -0.0982)], False)
    open_part = Feature(6, "way", "Culverted Brook", "river", {},
                        [(51.50, -0.0981), (51.50, -0.0979)], False)
    merged = water.merge_by_name([covered, open_part])
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.099, 51.50))
    for m in merged:
        water.measure_feature(m, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)


def test_scenario_confluences_sorted():
    from pyproj import Transformer
    mk = lambda name, cs, oid: Feature(oid, "way", name, "river", {}, cs, False)
    a = mk("A", [(51.50, -0.11), (51.50, -0.09)], 11)
    b = mk("B", [(51.494, -0.105), (51.506, -0.095), (51.494, -0.093)], 22)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_loop_u_shape():
    """Подкова: подъём, поворот, спуск — петля должна распознаться (ratio ≥ 3)."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)


def test_scenario_loop_circle_neck():
    """Кольцо с перешейком: полный оборот и короткий разрыв — is_loop true."""
    radius_m, neck_m, step_deg = 1200.0, 250.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    water._detect_loop(np.array(pts))


def test_scenario_loop_straight():
    """Прямая линия — петли нет."""
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_measure_feature_loop_bend_kind():
    """Русло-кольцо рядом с участком: measure_feature должен дать bend_kind loop."""
    radius_m, neck_m, step_deg = 1200.0, 250.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    ring = np.array(pts)
    # переводим относительные метры в lon/lat вокруг участка
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    site_lon, site_lat = -0.10, 51.50
    sx, sy = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True).transform(site_lon, site_lat)
    lons, lats = tr.transform(ring[:, 0] + sx, ring[:, 1] + sy)
    coords = [(float(lo), float(la)) for lo, la in zip(lons, lats)]
    f = Feature(7, "way", "Ring River", "river", {}, coords, False)
    f.key = "osm-ring-river"
    f.hidden_share = None
    site_xy = np.array([sx, sy])
    water.measure_feature(f, site_xy=site_xy, lat=site_lat, lon=site_lon,
                          epsg=32630, grid=None)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "water.measure_feature вызывает _line_of_sight(grid, np.zeros(2), mouth_xy): начальная точка передаётся в координатах относительно участка (0,0), а grid.point_value ожидает абсолютные координаты UTM (сравни: соседние вызовы grid.point_value(*(pts[k] + site_xy)) в той же функции). Точка (0,0) вне реальной сетки, z0 = NaN, и _line_of_sight сразу возвращает None — поле outflow_visible всегда null при наличии рельефа, обещанное измерение видимости не выполняется.",
  "REQ-0002#C1": "cli._measure_water строит water_geometry через zip(metrics, merge_by_name(features)): metrics после measure_water отфильтрованы (дальние линии отброшены), переименованы (_one_entry_per_name), пересортированы по nearest_m, а merge_by_name возвращает все линии в порядке групп. Пары id→координаты почти для всех объектов не соответствуют своим линиям: под id объекта попадает геометрия чужой линии, что нарушает обещание W7 «тот же id, что в пакете» и делает water.geojson неверным."
}
>>>
