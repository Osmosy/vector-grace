<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 39937, "completion_tokens": 14345, "total_tokens": 54282, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 31744, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 6424, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00993118, "allowance": 0.00595871, "tokens": {"input": 8193, "output": 14345, "reasoning": 6424, "cache_read": 31744, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: ширина долины и борта измеряются на профиле 50 м до 3 км в каждую сторону; enclosure = mean(бортов)/(width/2), closure_index = enclosure/(1+enclosure); при обоих упорах closure_index = null и closure_reason = flat_valley; уверенность понижается при упоре или enclosure < 0.05.",
    "source": "docs/calc/water_mouth.md; README.md, раздел «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого вычисленного water_mouth enclosure, closure_index, closure_confidence и width_capped согласуются с зафиксированными формулами и порогами.",
        "expect": [
          {"none": {"event": "WATER.MOUTH", "detail.index_matches": {"eq": false}}},
          {"none": {"event": "WATER.MOUTH", "detail.enclosure_matches": {"eq": false}}},
          {"none": {"event": "WATER.MOUTH", "detail.confidence_matches": {"eq": false}}},
          {"none": {"event": "WATER.MOUTH", "detail.width_flag_matches": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "В плоской котловине оба борта упираются в предел, closure_index отсутствует, причина flat_valley.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": {"eq": 2}, "detail.both_capped_flat": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.flat_case_bad": {"eq": true}}}
        ]
      },
      {
        "id": "C3",
        "text": "Для V-долины со склонами 30° closure_index высокий (не ниже 0.7), упоров нет.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": {"eq": 0}, "detail.closure_index": {"gte": 0.7}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Если борт найден только с одной стороны, width_capped = true и уверенность low.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": {"eq": 1}, "detail.width_capped": {"eq": true}, "detail.closure_confidence": {"eq": "low"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Скрытая вода: culvert, covered или underground опознаётся как подземная; скрытый водоток получает kind = culvert и не считается видимым при hidden_share ≥ 0.8.",
    "source": "README.md, таблица «Вода»; src/geosite/water.py: is_hidden, measure_feature, _one_entry_per_name; docs/calc/invariants.md I-07",
    "claims": [
      {
        "id": "C1",
        "text": "Полностью скрытый водоток имеет kind = culvert.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "Proof Hidden Pure"}, "detail.kind": {"eq": "culvert"}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Склеенный водоток, у которого доля невидимой части не меньше 0.8, тоже имеет kind = culvert.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "Proof Hidden Mix"}, "detail.kind": {"eq": "culvert"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Склеенный водоток с hidden_share не меньше 0.8 помечается visible = false.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "Proof Hidden Mix"}, "detail.visible": {"eq": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Петля русла задаётся отношением длины по руслу к разрыву не меньше 3, поворотом и контуром; для пользователя петля засчитывается только при нахождении участка внутри контура (site_inside), иначе bend_kind = bend. Поле site_inside присутствует у петли.",
    "source": "README.md, таблица «Вода», строка «Петля или изгиб»; tests/test_golden.py, проверка site_inside; tests/test_water.py, test_loop_circle_neck_positions",
    "claims": [
      {
        "id": "C1",
        "text": "Когда участок внутри контура, петля присутствует, site_position = inside и в объекте петли есть site_inside = true.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.name": {"eq": "Proof Loop Inside"}, "detail.loop_present": {"eq": true}, "detail.site_position": {"eq": "inside"}, "detail.site_inside_present": {"eq": true}, "detail.site_inside_value": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Когда участок снаружи контура, пользовательский bend_kind должен быть bend, а не loop.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.name": {"eq": "Proof Loop Outside"}, "detail.bend_kind": {"eq": "bend"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Направление течения выбирается по пяти правилам: явное направление в OSM имеет высокий приоритет, приливная река решается OSM, совпадение/расхождение с уклоном DEM даёт правила 3/4, спорный случай — правило 5; в результате всегда есть flow_chosen, flow_rule, flow_confidence.",
    "source": "README.md, таблица «Вода», строка «Направление течения»; src/geosite/water.py, комментарий «выбор направления по правилам W4»",
    "claims": [
      {
        "id": "C1",
        "text": "Водоток с тегом tidal=yes, для которого приливность определяется по OSM, получает flow_rule = 2.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.name": {"eq": "Proof Tidal"}, "detail.tidal": {"eq": true}, "detail.flow_rule": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Наличие явного direction-тега в OSM включает правило 1 с высокой уверенностью.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.name": {"eq": "Proof Direction"}, "detail.flow_rule": {"eq": 1}, "detail.flow_confidence": {"eq": "high"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Если уклон DEM значимо противоречит порядку OSM, выбирается правило 4 с низкой уверенностью.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.name": {"eq": "Proof Flow Target"}, "detail.flow_rule": {"eq": 4}, "detail.flow_confidence": {"eq": "low"}, "detail.flow_dem_dir": {"eq": "downstream_toward_start"}, "detail.flow_osm_dir": {"eq": "downstream_toward_end"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Приливность берётся из тега OSM, иначе из таблицы; при отсутствии данных остаётся null без догадок. Тег на любом куске склеенного водотока относится к водотоку в целом.",
    "source": "README.md, таблица «Вода», строка «Приливность»; src/geosite/water.py: _resolve_tidal_by_tags, его описание",
    "claims": [
      {
        "id": "C1",
        "text": "Тег tidal=yes на куске с алиасным именем применяется к склеенной реке с основным именем.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.name": {"eq": "River ProofTideAlias"}, "detail.tidal": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если ни тега, ни записи в таблице нет, tidal остаётся null.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.name": {"eq": "Proof Unknown"}, "detail.tidal_null": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Поле flow_agree означает согласие направления по рельефу с направлением OSM для данного водотока, а не глобальную долю согласных кусков.",
    "source": "README.md, раздел «Вода», описание полей направления; src/geosite/water.py, WaterMetrics.flow_agree; cli.py, вывод water.flow_agree",
    "claims": [
      {
        "id": "C1",
        "text": "У водотока, где DEM и OSM расходятся, наблюдаемый flow_agree совпадает с локальным сравнением и равен false.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.name": {"eq": "Proof Flow Target"}, "detail.local_agree_matches": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Река в OSM склеивается по нормализованному имени до измерения: «River X» и «The X» — один водоток; доля скрытой части считается по длине кусков.",
    "source": "README.md, раздел «Вода», первый абзац; src/geosite/water.py: merge_by_name; tests/test_water.py: test_alias_names_merge, test_hidden_share_hides_from_visible",
    "claims": [
      {
        "id": "C1",
        "text": "Куски «River Loddon» и «The Loddon» с разрывом 20 м дают одну склеенную линию из двух ways.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.kind": {"eq": "loddon"}, "detail.count": {"eq": 1}, "detail.ways_total": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Для склеенного водотока доля скрытой части вычисляется по длине и превышает 0.8 в соответствующем примере.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.kind": {"eq": "culverted"}, "detail.hidden_share": {"gte": 0.8}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Для водотока измеряются ближайшее расстояние до ломаной, кривизна участка и признак прямого участка при радиусе больше 5 км; вход и выход воды определяются пересечениями круга 2 км и дают азимуты/горы.",
    "source": "README.md, таблица «Вода»: ближайшее расстояние, обнимает/отворачивается, прямой участок, 來水/去水",
    "claims": [
      {
        "id": "C1",
        "text": "Прямой водоток на расстоянии 500 м имеет nearest_m = 500, straight_at_site = true, радиус кривизны отсутствует или больше 5 км, и участок не считается изгибом (bend_kind = straight).",
        "expect": [
          {"match": {"event": "WATER.GEOM", "detail.name": {"eq": "Proof Straight"}, "detail.nearest_m": {"eq": 500.0}, "detail.straight_at_site": {"eq": true}, "detail.curvature_ok": {"eq": true}, "detail.bend_kind": {"eq": "straight"}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Водоток, пересекающий круг 2 км дважды, имеет два пересечения, а вход и выход попадают в разные горы.",
        "expect": [
          {"match": {"event": "WATER.GEOM", "detail.name": {"eq": "Proof Straight"}, "detail.crossings_2km": {"eq": 2}, "detail.in_out_distinct": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Слияния разных водотоков фиксируются по пересечениям или общим узлам без дублей; каждая запись содержит расстояние и гору.",
    "source": "README.md, таблица «Вода», строка «Слияния»; src/geosite/water.py: find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Y-образное слияние Main и Trib даёт ровно одну запись с расстоянием и горой.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.count": {"eq": 1}, "detail.has_dist": {"eq": true}, "detail.has_mountain": {"eq": true}}, "min": 1}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

from probe import emit


def _val(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped = int(result.get("capped_sides") or 0)
    width = float(result.get("width_m") or 0.0)
    left = float(result.get("left_hill_m") or 0.0)
    right = float(result.get("right_hill_m") or 0.0)
    enc = result.get("enclosure")
    idx = result.get("closure_index")

    if capped >= 2:
        expected_enc = None
        expected_idx = None
    else:
        half = width / 2.0
        if half <= 1.0:
            expected_enc = 99.0
            expected_idx = 1.0
        else:
            expected_enc = ((left + right) / 2.0) / half
            expected_idx = expected_enc / (1.0 + expected_enc)

    if expected_enc is None:
        enc_matches = enc is None
    else:
        enc_matches = enc is not None and abs(float(enc) - expected_enc) <= 0.002

    if expected_idx is None:
        idx_matches = idx is None
    else:
        idx_matches = idx is not None and abs(float(idx) - expected_idx) <= 0.002

    conf = result.get("closure_confidence")
    if capped > 0 or (enc is not None and float(enc) < 0.05):
        expected_conf = "low"
    elif enc is not None and float(enc) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    conf_matches = conf == expected_conf

    width_flag = bool(result.get("width_capped"))
    width_flag_matches = width_flag == (capped > 0)

    both_capped = capped >= 2
    both_capped_flat = bool(
        both_capped
        and idx is None
        and result.get("closure_reason") == "flat_valley"
    )
    flat_case_bad = bool(both_capped and not both_capped_flat)

    emit(
        "WATER.MOUTH",
        req=["REQ-0001"],
        detail={
            "capped_sides": capped,
            "width_m": width,
            "enclosure": enc,
            "closure_index": idx,
            "closure_confidence": conf,
            "width_capped": width_flag,
            "index_matches": bool(idx_matches),
            "enclosure_matches": bool(enc_matches),
            "confidence_matches": bool(conf_matches),
            "width_flag_matches": bool(width_flag_matches),
            "both_capped_flat": both_capped_flat,
            "flat_case_bad": flat_case_bad,
        },
    )


def prove_merge_by_name(args, result):
    if not result:
        return

    names = [str(_val(item, "name") or "") for item in result]

    if any("Loddon" in name for name in names):
        emit(
            "WATER.MERGE",
            req=["REQ-0007"],
            detail={
                "kind": "loddon",
                "count": len(result),
                "ways_total": sum(int(_val(item, "ways", 0) or 0) for item in result),
                "names": names,
            },
        )

    if any("Culverted Brook" in name for name in names):
        shares = [
            float(_val(item, "hidden_share"))
            for item in result
            if _val(item, "hidden_share") is not None
        ]
        emit(
            "WATER.MERGE",
            req=["REQ-0007"],
            detail={
                "kind": "culverted",
                "count": len(result),
                "hidden_share": max(shares) if shares else None,
                "names": names,
            },
        )


def prove_measure_feature(args, result):
    if result is None:
        return

    name = str(_val(result, "name") or "")

    if "Proof Loop" in name:
        loop = _val(result, "loop")
        is_dict = isinstance(loop, dict)
        present = is_dict and ("site_inside" in loop)
        value = bool(loop.get("site_inside")) if present else False
        emit(
            "WATER.LOOP",
            req=["REQ-0003"],
            detail={
                "name": name,
                "loop_present": loop is not None,
                "bend_kind": _val(result, "bend_kind"),
                "site_position": _val(result, "site_position"),
                "site_inside_present": bool(present),
                "site_inside_value": value,
            },
        )

    if "Proof Hidden" in name:
        emit(
            "WATER.FEATURE",
            req=["REQ-0002"],
            detail={
                "name": name,
                "kind": _val(result, "kind"),
                "visible": _val(result, "visible"),
                "hidden_share": _val(result, "hidden_share"),
            },
        )

    if name == "Proof Straight":
        in_m = _val(result, "in_mountain")
        out_m = _val(result, "out_mountain")
        curv = _val(result, "curvature_radius_m")
        bend_kind = _val(result, "bend_kind")
        curvature_ok = (curv is None) or (float(curv) > 5000.0)
        emit(
            "WATER.GEOM",
            req=["REQ-0008"],
            detail={
                "name": name,
                "nearest_m": _val(result, "nearest_m"),
                "straight_at_site": _val(result, "straight_at_site"),
                "curvature_radius_m": curv,
                "curvature_ok": bool(curvature_ok),
                "bend": _val(result, "bend"),
                "bend_kind": bend_kind,
                "crossings_2km": _val(result, "crossings_2km"),
                "in_mountain": in_m,
                "out_mountain": out_m,
                "in_out_distinct": bool(in_m is not None and out_m is not None and in_m != out_m),
            },
        )


def prove_measure_water(args, result):
    if not result:
        return

    for metric in result:
        name = str(_val(metric, "name") or "")
        if "Proof" not in name:
            continue

        dem_dir = _val(metric, "flow_dem_dir")
        osm_dir = _val(metric, "flow_osm_dir")
        obs_agree = _val(metric, "flow_agree")
        local_agree = None
        if dem_dir is not None and osm_dir is not None:
            local_agree = (dem_dir == osm_dir)

        local_matches = None
        if local_agree is not None:
            local_matches = (obs_agree == local_agree)

        emit(
            "WATER.FLOW",
            req=["REQ-0004", "REQ-0005", "REQ-0006"],
            detail={
                "name": name,
                "tidal": _val(metric, "tidal"),
                "tidal_null": _val(metric, "tidal") is None,
                "flow_rule": _val(metric, "flow_rule"),
                "flow_confidence": _val(metric, "flow_confidence"),
                "flow_chosen": _val(metric, "flow_chosen"),
                "flow_dem_dir": dem_dir,
                "flow_osm_dir": osm_dir,
                "flow_agree": obs_agree,
                "local_agree": local_agree,
                "local_agree_matches": local_matches,
                "flow_ways_share": _val(metric, "flow_ways_share"),
            },
        )


def prove_find_confluences(args, result):
    if not isinstance(result, dict) or not result:
        return

    main_key = None
    for key in result:
        if "Main" in str(key):
            main_key = key
            break
    if main_key is None:
        return

    entries = result.get(main_key) or []
    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0009"],
        detail={
            "count": len(entries),
            "has_dist": bool(entries) and all("dist_m" in item for item in entries),
            "has_mountain": bool(entries) and all("mountain" in item for item in entries),
            "keys": [str(k) for k in result],
        },
    )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:find_confluences": prove_find_confluences,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import math

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid
from geosite.water import Feature

EPSG = 32631
SITE_XY = np.array([5000.0, 5000.0])
_TO_WGS = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
_SITE_LON, _SITE_LAT = _TO_WGS.transform(float(SITE_XY[0]), float(SITE_XY[1]))


def _lonlat(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _TO_WGS.transform(float(SITE_XY[0] + dx), float(SITE_XY[1] + dy))
    return lon, lat


def _feature(name: str, local_points, tags=None, *, kind: str = "river", osm_id: int = 1):
    coords = [_lonlat(float(x), float(y)) for x, y in local_points]
    return Feature(osm_id, "way", name, kind, dict(tags or {}), coords, False)


def _measure_one(feature):
    merged = water.merge_by_name([feature])
    if not merged:
        return None
    return water.measure_feature(
        merged[0],
        site_xy=SITE_XY,
        lat=float(_SITE_LAT),
        lon=float(_SITE_LON),
        epsg=EPSG,
        grid=None,
        meso_radius_m=8000.0,
    )


def _way_element(osm_id: int, name: str, local_points, tags=None):
    geometry = []
    for x, y in local_points:
        lon, lat = _lonlat(float(x), float(y))
        geometry.append({"lon": lon, "lat": lat})
    merged_tags = {"waterway": "river", "name": name}
    merged_tags.update(tags or {})
    return {
        "type": "way",
        "id": int(osm_id),
        "tags": merged_tags,
        "geometry": geometry,
    }


def _circle_with_neck(radius_m: float = 1200.0, neck_m: float = 250.0, step_deg: float = 6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0 + 1e-9:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1.0 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2.0, -neck_m / 2.0))
    return np.array(pts, dtype=float)


def test_proof_hidden_and_geometry():
    covered = _feature(
        "Proof Hidden Mix",
        [(-200.0, 0.0), (-20.0, 0.0)],
        {"waterway": "river", "tunnel": "culvert"},
        osm_id=701,
    )
    open_part = _feature(
        "Proof Hidden Mix",
        [(-19.0, 0.0), (0.0, 0.0)],
        {"waterway": "river"},
        osm_id=702,
    )
    merged = water.merge_by_name([covered, open_part])
    if merged:
        water.measure_feature(
            merged[0],
            site_xy=SITE_XY,
            lat=float(_SITE_LAT),
            lon=float(_SITE_LON),
            epsg=EPSG,
            grid=None,
        )

    pure = _feature(
        "Proof Hidden Pure",
        [(100.0, 300.0), (200.0, 300.0)],
        {"waterway": "river", "tunnel": "culvert"},
        osm_id=703,
    )
    _measure_one(pure)

    straight_pts = [(float(x), 500.0) for x in range(-3000, 3001, 200)]
    straight = _feature(
        "Proof Straight",
        straight_pts,
        {"waterway": "river"},
        osm_id=704,
    )
    _measure_one(straight)


def test_proof_loops():
    ring = _circle_with_neck()

    inside_local = ring - np.array([0.0, 1200.0])
    outside_local = ring - np.array([0.0, -600.0])

    inside = _feature(
        "Proof Loop Inside",
        [(float(x), float(y)) for x, y in inside_local],
        {"waterway": "river"},
        osm_id=711,
    )
    outside = _feature(
        "Proof Loop Outside",
        [(float(x), float(y)) for x, y in outside_local],
        {"waterway": "river"},
        osm_id=712,
    )

    _measure_one(inside)
    _measure_one(outside)


def _flow_grid():
    n, res = 200, 50.0
    xs = (np.arange(n, dtype="float32") + 0.5) * res
    col = xs / 100.0
    data = np.tile(col, (n, 1)).astype("float32")
    affine = Affine(res, 0.0, 0.0, 0.0, -res, n * res)
    return DemGrid(data, affine, f"EPSG:{EPSG}", res)


def test_proof_flow_conflict_and_agreement_share():
    grid = _flow_grid()

    target_pts = [(float(x), 0.0) for x in range(-1000, 1001, 100)]
    a_pts = [(2500.0, 1500.0), (500.0, 1500.0)]
    b_pts = [(2500.0, -1500.0), (500.0, -1500.0)]

    payload = {
        "elements": [
            _way_element(801, "Proof Flow Target", target_pts),
            _way_element(802, "Proof Flow Agree A", a_pts),
            _way_element(803, "Proof Flow Agree B", b_pts),
        ]
    }

    water.measure_water(
        float(_SITE_LAT),
        float(_SITE_LON),
        epsg=EPSG,
        grid=grid,
        site_xy=SITE_XY,
        payload=payload,
        radius_m=8000,
        allow_network=False,
    )


def test_proof_tidal_direction_and_alias():
    payload = {
        "elements": [
            _way_element(
                901,
                "Proof Tidal",
                [(-500.0, 0.0), (0.0, 0.0), (500.0, 0.0)],
                {"tidal": "yes"},
            ),
            _way_element(
                902,
                "Proof Direction",
                [(-500.0, 300.0), (0.0, 300.0), (500.0, 300.0)],
                {"direction": "backward"},
            ),
            _way_element(
                903,
                "Proof Unknown",
                [(-500.0, -300.0), (0.0, -300.0), (500.0, -300.0)],
            ),
            _way_element(
                904,
                "River ProofTideAlias",
                [(-1200.0, 900.0), (-600.0, 900.0), (0.0, 900.0)],
            ),
            _way_element(
                905,
                "The ProofTideAlias",
                [(10.0, 900.0), (210.0, 900.0)],
                {"tidal": "yes"},
            ),
        ]
    }

    water.measure_water(
        float(_SITE_LAT),
        float(_SITE_LON),
        epsg=EPSG,
        grid=None,
        site_xy=SITE_XY,
        payload=payload,
        radius_m=8000,
        allow_network=False,
    )


def test_proof_mouth_one_side_capped():
    n, res = 201, 50.0
    xs = (np.arange(n, dtype="float32") + 0.5) * res
    col = 100.0 + np.maximum(0.0, 5000.0 - xs) * 0.5
    data = np.tile(col, (n, 1)).astype("float32")
    affine = Affine(res, 0.0, 0.0, 0.0, -res, n * res)
    grid = DemGrid(data, affine, f"EPSG:{EPSG}", res)

    water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        SITE_XY,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0002#C2": "Склеенный водоток с hidden_share >= 0.8 сохраняет kind='river' вместо 'culvert': MergedLine не хранит теги и признак hidden берётся только как «все куски скрыты», а не по доле скрытой длины.",
  "REQ-0003#C1": "У пользовательского объекта петли отсутствует обещанное поле site_inside: _detect_loop возвращает только site_position, а measure_feature переносит словарь без site_inside.",
  "REQ-0003#C2": "Участок снаружи контура получает bend_kind='loop': measure_feature ставит loop по физическому is_loop русла, не проверяя нахождение участка внутри контура (site_inside/site_position).",
  "REQ-0004#C1": "Для водотока с OSM-тегом tidal=yes правило 2 не срабатывает: MergedLine теряет теги, приливность уточняется уже после выбора flow_rule, и остаётся правило 5.",
  "REQ-0004#C2": "Явный OSM-тег direction теряется при склейке в MergedLine, поэтому правило 1 не выбирается и flow_rule остаётся 5.",
  "REQ-0005#C1": "Тег tidal=yes на куске с алиасным именем не переносится на склеенный водоток: _resolve_tidal_by_tags сравнивает feature.name с metric.name точно, без нормализации имён.",
  "REQ-0006#C1": "measure_water перезаписывает локальный flow_agree глобальной долей flow_convention_share, поэтому водоток с расхождением DEM и OSM получает flow_agree=true, хотя локальное сравнение даёт false."
}
>>>
