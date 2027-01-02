<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 69188, "completion_tokens": 63662, "total_tokens": 132850, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 68608, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 55451, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03849002, "allowance": 0.02309401, "tokens": {"input": 580, "output": 63662, "reasoning": 55451, "cache_read": 68608, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Члены отношений OSM waterway=river|stream|canal добавляются к выборке как водотоки; кусок без собственного имени получает имя отношения. Площадные отношения собираются в площади, а inner-кольца вычитаются как дыры.",
    "source": "README.md, раздел «Вода»; src/geosite/water.py, relation_ways, _assemble_relation, parse_features",
    "claims": [
      {
        "id": "C1",
        "text": "Линейное отношение реки из двух незамкнутых way после parse_features с координатами участка даёт водоток с именем отношения.",
        "expect": [
          {
            "match": {
              "event": "PARSE.FEATURES",
              "detail.marker": "REL_LINE_TEST",
              "detail.has_line": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Площадное отношение озера с inner-кольцом после parse_features даёт площадь с дырой.",
        "expect": [
          {
            "match": {
              "event": "PARSE.FEATURES",
              "detail.marker": "REL_AREA_TEST",
              "detail.has_area_hole": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Ближайшее расстояние, азимут и гора воды измеряются до ближайшей точки ломаной русла, а не до произвольной вершины.",
    "source": "README.md, таблица «Что считается по каждой воде»; смысл полей nearest_m, nearest_azimuth_deg, nearest_mountain; комментарий measure_feature о ближайшей точке русла",
    "claims": [
      {
        "id": "C1",
        "text": "Для прямой линии примерно в 0,005° севернее участка nearest_m составляет около 0,5 км.",
        "expect": [
          {
            "match": {
              "event": "FEATURE.MEASURE",
              "detail.marker": "NEAR_AZ_TEST",
              "detail.nearest_m_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Для той же линии nearest_azimuth_deg/nearest_mountain указывают на север, поскольку ближайшая точка русла лежит прямо на севере.",
        "expect": [
          {
            "match": {
              "event": "FEATURE.MEASURE",
              "detail.marker": "NEAR_AZ_TEST",
              "detail.nearest_az_north_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "length_2km_m — фактическая длина русла внутри круга 2 км вокруг участка.",
    "source": "docs/calc/invariants.md, I-07b, поле length_2km_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для прямого неделимого отрезка длиной больше 10 км, проходящего через участок, длина внутри круга 2 км должна отличаться от точного пересечения отрезка с кругом не более чем на 10 м.",
        "expect": [
          {
            "match": {
              "event": "COVERAGE.CALC",
              "detail.two_point_long": true,
              "detail.within_10m": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Видимость ухода воды вычисляется прямой видимостью по рельефу из точки участка с глазом 2 м, если есть DEM и найдены водные врата.",
    "source": "README.md, таблица «Видимость ухода воды»; src/geosite/water.py, _line_of_sight, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "При сетке DEM, покрывающей участок и устье, и найденных водных вратах outflow_visible должен быть вычисленным boolean, а не отсутствовать.",
        "expect": [
          {
            "match": {
              "event": "FEATURE.MEASURE",
              "detail.marker": "VISIBILITY_TEST",
              "detail.mouth_present": true,
              "detail.visible_boolean": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Если в круге 2 км от участка нет ни метра русла (length_2km_m = 0), in_mountain и out_mountain не пишутся вовсе.",
    "source": "docs/calc/invariants.md, I-07b, причина «вне круга выборки» (7.4.0)",
    "claims": [
      {
        "id": "C1",
        "text": "Для линии, проходящей примерно в 3,9 км севернее участка и не пересекающей круг 2 км, length_2km_m равен нулю и обе горы входа/выхода отсутствуют.",
        "expect": [
          {
            "match": {
              "event": "FEATURE.MEASURE",
              "detail.marker": "NO_CIRCLE_TEST",
              "detail.length_zero": true,
              "detail.in_out_absent": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "nearest_coast_m возвращает ближайшее расстояние до береговой линии как до ломаной, а не до отдельных выбранных вершин.",
    "source": "src/geosite/water.py, docstring nearest_coast_m; README.md, раздел про берег и море",
    "claims": [
      {
        "id": "C1",
        "text": "Для берега-отрезка с концами примерно в 7 км восточнее и западнее участка и проходящего примерно в 111 м севернее него ближайшее расстояние должно быть в пределах 50–500 м.",
        "expect": [
          {
            "match": {
              "event": "COAST.NEAREST",
              "detail.coast_segment_test": true,
              "detail.within_expected": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Выборка OSM для площадей воды обязана включать замкнутые way с landuse=reservoir или landuse=basin как в основном, так и в плиточном запросе.",
    "source": "docs/calc/water_share.md, раздел «Как считается теперь», п. 1; README.md, раздел «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Основной запрос _query содержит way-фильтр landuse=reservoir|basin.",
        "expect": [
          {
            "match": {
              "event": "QUERY.MAIN",
              "detail.way_landuse": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Плиточный запрос _query_bbox содержит way-фильтр landuse=reservoir|basin.",
        "expect": [
          {
            "match": {
              "event": "QUERY.BBOX",
              "detail.way_landuse": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Водные врата считаются по зафиксированной формуле: ширина до подъёма на 20 м или предел 3 км, enclosure = средняя высота бортов / полширины, closure_index = enclosure / (1 + enclosure), при двух упёршихся сторонах — null/flat_valley; рядом пишется уверенность по правилу.",
    "source": "docs/calc/water_mouth.md; docs/calc/invariants.md, I-10",
    "claims": [
      {
        "id": "C1",
        "text": "V-долина со склонами 30° даёт closure_index не меньше 0,7 и не помечается как упёршаяся в предел.",
        "expect": [
          {
            "match": {
              "event": "MOUTH.CALC",
              "detail.closure_ge_0_7": true,
              "detail.not_capped": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "На плоской сетке оба борта упираются в предел, closure_index отсутствует, причина flat_valley.",
        "expect": [
          {
            "match": {
              "event": "MOUTH.CALC",
              "detail.flat_valley": true,
              "detail.capped_two": true,
              "detail.closure_null": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Для любого измеренного enclosure и closure_index выполняется closure_index = enclosure / (1 + enclosure) с точностью округления.",
        "expect": [
          {
            "none": {
              "event": "MOUTH.CALC",
              "detail.formula_ok": false
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "closure_confidence всегда присутствует рядом с enclosure/closure_index и соответствует правилу low при упоре или enclosure < 0,05, high при enclosure >= 0,2, иначе medium.",
        "expect": [
          {
            "none": {
              "event": "MOUTH.CALC",
              "detail.confidence_pair_ok": false
            }
          },
          {
            "none": {
              "event": "MOUTH.CALC",
              "detail.confidence_rule_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Труба — свойство всей линии по hidden_share >= 0,8: такая линия получает kind culvert и visible false; линия с малой долей подземного участка остаётся видимой рекой.",
    "source": "README.md, строка «Скрытая вода» и описание Лондона; src/geosite/water.py, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share 0,1 остаётся river и visible true.",
        "expect": [
          {
            "match": {
              "event": "FEATURE.MEASURE",
              "detail.marker": "HIDDEN_LOW_TEST",
              "detail.kind": "river",
              "detail.visible": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share 0,9 получает kind culvert и visible false.",
        "expect": [
          {
            "match": {
              "event": "FEATURE.MEASURE",
              "detail.marker": "HIDDEN_HIGH_TEST",
              "detail.kind": "culvert",
              "detail.visible": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Петлёй считается только участок русла с ratio >= 3, поворотом не меньше 180° и площадью кольца не меньше 0,05·gap².",
    "source": "README.md, строка «Петля или изгиб»; src/geosite/water.py, _detect_loop, loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "В прогоне распознаётся хотя бы одна петля, и ни одна запись с is_loop=true не нарушает пороги ratio, turn, area.",
        "expect": [
          {
            "match": {
              "event": "LOOP.DETECT",
              "detail.is_loop": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "LOOP.DETECT",
              "detail.threshold_violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Для реки из таблицы приливных границ без тега tidal: без широкой выгрузки приливность остаётся null с причиной no_wide_payload, а с широкой выгрузкой определяется по положению вдоль русла и получает источник known_limit.",
    "source": "README.md, строка «Приливность»; src/geosite/water.py, _resolve_tidal_by_reach; tests/test_cli_offline.py, test_tidal_resolved_from_wide_payload",
    "claims": [
      {
        "id": "C1",
        "text": "Без широкой выгрузки синтетическая Темза остаётся с tidal null и причиной no_wide_payload.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.thames_tidal_none": true,
              "detail.thames_no_wide_reason": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "С широкой выгрузкой синтетическая Темза получает tidal true и источник known_limit.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.thames_tidal_true": true,
              "detail.thames_known_limit": true
            },
            "min": 1
          }
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from __future__ import annotations

import math
import re

from probe import emit


def _angle_from_north(az: float) -> float:
    return abs((float(az) + 180.0) % 360.0 - 180.0)


def prove_parse_features(args, result):
    payload = args.get("payload") or {}
    markers = set()
    for el in payload.get("elements") or []:
        tags = el.get("tags") or {}
        name = tags.get("name")
        if name in {"REL_LINE_TEST", "REL_AREA_TEST"}:
            markers.add(name)

    features = list(result or [])
    if "REL_LINE_TEST" in markers:
        has_line = any(
            getattr(f, "name", None) == "REL_LINE_TEST"
            and getattr(f, "geom", "line") == "line"
            and getattr(f, "kind", None) in {"river", "stream", "canal"}
            for f in features
        )
        emit(
            "PARSE.FEATURES",
            req=["REQ-0001"],
            detail={"marker": "REL_LINE_TEST", "has_line": bool(has_line)},
        )

    if "REL_AREA_TEST" in markers:
        has_area_hole = any(
            getattr(f, "name", None) == "REL_AREA_TEST"
            and getattr(f, "geom", "line") == "area"
            and len(getattr(f, "holes", None) or []) > 0
            for f in features
        )
        emit(
            "PARSE.FEATURES",
            req=["REQ-0001"],
            detail={"marker": "REL_AREA_TEST", "has_area_hole": bool(has_area_hole)},
        )


def prove_coverage(args, result):
    coords = args.get("coords")
    if not coords or len(coords) != 2 or result is None:
        return
    site_xy = args.get("site_xy")
    crs = args.get("crs")
    radius = float(args.get("radius_m") or 2000.0)
    if site_xy is None or crs is None:
        return

    try:
        import numpy as np
        from pyproj import Transformer

        from geosite import geo

        tr = Transformer.from_crs(
            "EPSG:4326", geo.crs_str(crs), always_xy=True
        )
        xs, ys = tr.transform([coords[0][0], coords[1][0]],
                              [coords[0][1], coords[1][1]])
        pts = np.column_stack([xs, ys]) - np.asarray(site_xy, dtype=float)
        if float(np.hypot(*(pts[1] - pts[0]))) <= 10000.0:
            return

        exact = 0.0
        r2 = radius * radius
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            aa = float(np.dot(d, d))
            if aa <= 0.0:
                continue
            bb = 2.0 * float(np.dot(a, d))
            cc = float(np.dot(a, a)) - r2
            disc = bb * bb - 4.0 * aa * cc
            if disc <= 0.0:
                continue
            root = math.sqrt(disc)
            t1 = (-bb - root) / (2.0 * aa)
            t2 = (-bb + root) / (2.0 * aa)
            lo = max(0.0, min(t1, t2))
            hi = min(1.0, max(t1, t2))
            if hi > lo:
                exact += (hi - lo) * math.sqrt(aa)

        within = abs(float(result) - exact) <= 10.0
        emit(
            "COVERAGE.CALC",
            req=["REQ-0003"],
            detail={
                "two_point_long": True,
                "within_10m": bool(within),
                "reported": round(float(result), 1),
                "exact": round(exact, 1),
            },
        )
    except Exception:
        return


def prove_nearest_coast(args, result):
    payload = args.get("payload") or {}
    marked = any(
        int(el.get("id") or 0) == 987654
        for el in payload.get("elements") or []
    )
    if not marked:
        return
    dist = None if result is None else float(result)
    within = dist is not None and 50.0 <= dist <= 500.0
    emit(
        "COAST.NEAREST",
        req=["REQ-0006"],
        detail={
            "coast_segment_test": True,
            "within_expected": bool(within),
            "distance_m": None if dist is None else round(dist, 1),
        },
    )


def prove_query(args, result):
    query = result or ""
    has_way_landuse = bool(
        re.search(r'way\(around:[^;]*\["landuse"', query)
    )
    emit(
        "QUERY.MAIN",
        req=["REQ-0007"],
        detail={"way_landuse": has_way_landuse},
    )


def prove_query_bbox(args, result):
    query = result or ""
    has_way_landuse = bool(re.search(r'way\["landuse"', query))
    emit(
        "QUERY.BBOX",
        req=["REQ-0007"],
        detail={"way_landuse": has_way_landuse},
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    confidence = result.get("closure_confidence")
    capped_sides = int(result.get("capped_sides") or 0)

    if closure is None or enclosure is None:
        formula_ok = True
    else:
        expected = float(enclosure) / (1.0 + float(enclosure))
        formula_ok = abs(float(closure) - expected) <= 0.002

    pair_needed = closure is not None or enclosure is not None
    pair_ok = (not pair_needed) or confidence in {"low", "medium", "high"}

    if capped_sides > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None and float(enclosure) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    confidence_rule_ok = confidence == expected_conf

    emit(
        "MOUTH.CALC",
        req=["REQ-0008"],
        detail={
            "closure_ge_0_7": closure is not None and float(closure) >= 0.7,
            "not_capped": (
                result.get("width_capped") is False and capped_sides == 0
            ),
            "flat_valley": result.get("closure_reason") == "flat_valley",
            "capped_two": capped_sides == 2,
            "closure_null": closure is None,
            "formula_ok": bool(formula_ok),
            "confidence_pair_ok": bool(pair_ok),
            "confidence_rule_ok": bool(confidence_rule_ok),
        },
    )


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    violation = False
    if is_loop:
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        violation = not (
            ratio >= 2.995 and turn >= 179.9 and area_k >= 0.049
        )
    emit(
        "LOOP.DETECT",
        req=["REQ-0010"],
        detail={
            "is_loop": is_loop,
            "threshold_violation": bool(violation),
        },
    )


def prove_measure_water(args, result):
    if not isinstance(result, (list, tuple)):
        return
    thames = [
        m for m in result if getattr(m, "name", None) == "River Thames"
    ]
    if not thames:
        return
    emit(
        "WATER.MEASURE",
        req=["REQ-0011"],
        detail={
            "thames_present": True,
            "thames_tidal_true": any(
                getattr(m, "tidal", None) is True for m in thames
            ),
            "thames_tidal_none": any(
                getattr(m, "tidal", None) is None for m in thames
            ),
            "thames_known_limit": any(
                getattr(m, "tidal_source", None) == "known_limit"
                for m in thames
            ),
            "thames_no_wide_reason": any(
                getattr(m, "tidal_reason", None) == "no_wide_payload"
                for m in thames
            ),
        },
    )


def prove_measure_feature(args, result):
    feature = args.get("feature")
    marker = getattr(feature, "name", None)
    if marker not in {
        "NEAR_AZ_TEST",
        "NO_CIRCLE_TEST",
        "VISIBILITY_TEST",
        "HIDDEN_LOW_TEST",
        "HIDDEN_HIGH_TEST",
    }:
        return
    if result is None:
        return

    detail = {"marker": marker}

    if marker == "NEAR_AZ_TEST":
        nearest_m = getattr(result, "nearest_m", None)
        detail["nearest_m_ok"] = (
            nearest_m is not None and 400.0 <= float(nearest_m) <= 700.0
        )
        az = getattr(result, "nearest_azimuth_deg", None)
        detail["nearest_az_north_ok"] = (
            az is not None and _angle_from_north(float(az)) <= 7.5
        )

    elif marker == "NO_CIRCLE_TEST":
        length = getattr(result, "length_2km_m", None)
        detail["length_zero"] = (
            length is not None and abs(float(length)) < 0.1
        )
        detail["in_out_absent"] = (
            getattr(result, "in_mountain", None) is None
            and getattr(result, "out_mountain", None) is None
        )

    elif marker == "VISIBILITY_TEST":
        detail["mouth_present"] = (
            getattr(result, "water_mouth", None) is not None
        )
        detail["visible_boolean"] = isinstance(
            getattr(result, "outflow_visible", None), bool
        )

    elif marker in {"HIDDEN_LOW_TEST", "HIDDEN_HIGH_TEST"}:
        detail["kind"] = getattr(result, "kind", None)
        visible = getattr(result, "visible", None)
        detail["visible"] = visible if isinstance(visible, bool) else None

    emit("FEATURE.MEASURE", req=["REQ-0002", "REQ-0004", "REQ-0005", "REQ-0009"], detail=detail)


PROVE = {
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:nearest_coast_m": prove_nearest_coast,
    "geosite.water:_query": prove_query,
    "geosite.water:_query_bbox": prove_query_bbox,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:measure_feature": prove_measure_feature,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

from affine import Affine
import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid


def test_water_measurement_scenarios():
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat), dtype=float)

    linear_payload = {
        "elements": [
            {
                "type": "relation",
                "id": 111,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "REL_LINE_TEST",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 112,
                        "role": "",
                        "geometry": [
                            {"lat": lat + 0.005, "lon": lon - 0.01},
                            {"lat": lat + 0.005, "lon": lon},
                        ],
                    },
                    {
                        "type": "way",
                        "ref": 113,
                        "role": "",
                        "geometry": [
                            {"lat": lat + 0.005, "lon": lon},
                            {"lat": lat + 0.005, "lon": lon + 0.01},
                        ],
                    },
                ],
            }
        ]
    }
    water.parse_features(linear_payload, lat=lat, lon=lon, radius_m=8000)

    outer = [
        {"lat": lat - 0.01, "lon": lon - 0.01},
        {"lat": lat - 0.01, "lon": lon + 0.01},
        {"lat": lat + 0.01, "lon": lon + 0.01},
        {"lat": lat + 0.01, "lon": lon - 0.01},
        {"lat": lat - 0.01, "lon": lon - 0.01},
    ]
    inner = [
        {"lat": lat - 0.002, "lon": lon - 0.002},
        {"lat": lat - 0.002, "lon": lon + 0.002},
        {"lat": lat + 0.002, "lon": lon + 0.002},
        {"lat": lat + 0.002, "lon": lon - 0.002},
        {"lat": lat - 0.002, "lon": lon - 0.002},
    ]
    area_payload = {
        "elements": [
            {
                "type": "relation",
                "id": 211,
                "tags": {
                    "type": "multipolygon",
                    "natural": "water",
                    "name": "REL_AREA_TEST",
                },
                "members": [
                    {"type": "way", "ref": 212, "role": "outer", "geometry": outer},
                    {"type": "way", "ref": 213, "role": "inner", "geometry": inner},
                ],
            }
        ]
    }
    water.parse_features(area_payload, lat=lat, lon=lon, radius_m=8000)

    water._query(lat, lon, 8000)
    water._query_bbox(lat - 0.05, lon - 0.05, lat + 0.05, lon + 0.05)

    near_coords = [
        (lon - 0.05, lat + 0.005),
        (lon + 0.05, lat + 0.005),
    ]
    near = water.Feature(
        9001, "way", "NEAR_AZ_TEST", "river",
        {"waterway": "river", "name": "NEAR_AZ_TEST"},
        near_coords, False,
    )
    water.measure_feature(
        near, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    no_circle_coords = [
        (lon - 0.08, lat + 0.035),
        (lon + 0.08, lat + 0.035),
    ]
    no_circle = water.Feature(
        9002, "way", "NO_CIRCLE_TEST", "river",
        {"waterway": "river", "name": "NO_CIRCLE_TEST"},
        no_circle_coords, False,
    )
    water.measure_feature(
        no_circle, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    n = 801
    res = 50.0
    half_extent = n * res / 2.0
    data = np.full((n, n), 100.0, dtype="float32")
    transform = Affine(
        res, 0.0, float(site_xy[0]) - half_extent,
        0.0, -res, float(site_xy[1]) + half_extent,
    )
    grid = DemGrid(data, transform, f"EPSG:{epsg}", res)

    visibility_coords = [
        (lon - 0.25, lat),
        (lon + 0.25, lat),
    ]
    visibility = water.Feature(
        9003, "way", "VISIBILITY_TEST", "river",
        {"waterway": "river", "name": "VISIBILITY_TEST"},
        visibility_coords, False,
    )
    water.measure_feature(
        visibility, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=grid
    )

    hidden_low = water.Feature(
        9004, "way", "HIDDEN_LOW_TEST", "river",
        {"waterway": "river", "name": "HIDDEN_LOW_TEST"},
        [(lon - 0.01, lat + 0.005), (lon + 0.01, lat + 0.005)],
        False,
    )
    hidden_low.hidden_share = 0.1
    water.measure_feature(
        hidden_low, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    hidden_high = water.Feature(
        9005, "way", "HIDDEN_HIGH_TEST", "river",
        {"waterway": "river", "name": "HIDDEN_HIGH_TEST"},
        [(lon - 0.01, lat + 0.005), (lon + 0.01, lat + 0.005)],
        False,
    )
    hidden_high.hidden_share = 0.9
    water.measure_feature(
        hidden_high, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    water._coverage_m(
        [(lon - 0.1, lat), (lon + 0.1, lat)],
        site_xy,
        epsg,
        2000.0,
    )

    coast_payload = {
        "elements": [
            {
                "type": "way",
                "id": 987654,
                "tags": {"natural": "coastline"},
                "geometry": [
                    {"lat": lat + 0.001, "lon": lon - 0.1},
                    {"lat": lat + 0.001, "lon": lon + 0.1},
                ],
            }
        ]
    }
    water.nearest_coast_m(coast_payload, lat, lon)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "parse_features при заданных lat/lon отправляет любое отношение в _assemble_relation; незамкнутые линейные члены waterway=river не проходят polygonize и выбрасываются, поэтому кусок не получает имя отношения и вообще не становится водотоком.",
  "REQ-0002#C2": "measure_feature и _measure_waterbody используют pts[nearest_seg] — начало ближайшего отрезка — вместо ближайшей точки (проекции) на этом отрезке. nearest_azimuth_deg, nearest_mountain, координата для приливности и точка изгиба могут относиться к далёкой вершине.",
  "REQ-0003#C1": "_coverage_m считает отрезок целиком, если его середина попала в круг, и не считает частично попавшие отрезки; это не длина русла внутри радиуса 2 км.",
  "REQ-0004#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), ...), хотя DEM и точка выхода заданы в абсолютных UTM-координатах. Точка (0,0) лежит вне сетки, z0 получается NaN, и outflow_visible остаётся None.",
  "REQ-0005#C1": "measure_feature обнуляет in_mountain/out_mountain при length_2km_m = 0 только внутри ветки, где in_mountain уже совпал с out_mountain. Если горы различаются, при нулевой длине русла в круге они продолжают писаться.",
  "REQ-0006#C1": "_coast_distance_m перебирает только прореженные вершины coastline (line[...]) и не измеряет расстояние до отрезков линии; длинный отрезок, проходящий рядом с участком, даёт расстояние до его далёких концов.",
  "REQ-0007#C1": "_query не содержит way-фильтра landuse=reservoir|basin: landuse выбирается только для relations.",
  "REQ-0007#C2": "_query_bbox также не содержит way-фильтра landuse=reservoir|basin: landuse выбирается только для relations."
}
>>>
