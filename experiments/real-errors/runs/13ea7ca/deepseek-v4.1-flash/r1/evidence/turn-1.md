<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 44848, "completion_tokens": 76116, "total_tokens": 120964, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 64899, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.1047936, "allowance": 0.06287616, "tokens": {"input": 44848, "output": 76116, "reasoning": 64899, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Если пользователь передал сохранённый ответ Overpass (JSON), измерение воды выполняется по этому ответу; переданный payload не игнорируется и не подменяется другим источником.",
    "source": "README.md — офлайн-пересборка из сохранённого ответа Overpass; cli._measure_water docstring; tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "Переданный в cli._measure_water payload доходит до water.measure_water.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MEASURE_PAYLOAD"},
              "detail.payload_supplied": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Обрезка ломаной окном круга и поиск пересечений с окружностью учитывают отрезок, обе вершины которого лежат вне круга, но сам отрезок проходит через круг.",
    "source": "src/geosite/water.py — docstrings clip_near и _crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "clip_near возвращает непустой кусок для отрезка с внешними концами, пересекающего круг.",
        "expect": [
          {
            "match": {
              "event": {"eq": "CLIP.NEAR_CROSSING"},
              "detail.pieces": {"gt": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "_crossings_with_circle находит две точки пересечения такого отрезка с окружностью.",
        "expect": [
          {
            "match": {
              "event": {"eq": "CIRCLE.CROSSING_SEGMENT"},
              "detail.count": {"gte": 2}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Видимость ухода воды считается прямой видимостью по рельефу из точки участка с глазом 2 м к точке выхода воды; на ровном рельефе вокруг участка и выхода вода видна.",
    "source": "README.md — таблица «Вода», строка «Видимость ухода воды»; src/geosite/water.py — _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На ровной DEM-сетке, покрывающей участок и точку выхода, outflow_visible равен true.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.scenario_visibility": {"eq": true},
              "detail.outflow_visible_true": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата считаются по зафиксированной формуле: при упоре обоих бортов closure_index null и причина flat_valley, уверенность low; в V-долине closure_index высокий и ширина не упирается в предел; любой упор даёт confidence low.",
    "source": "docs/calc/water_mouth.md; README.md — раздел «Вода», строка «Водные врата»",
    "claims": [
      {
        "id": "C1",
        "text": "Плоская котловина даёт closure_index null, flat_valley, capped_sides=2, width_capped=true и confidence low.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.flat_contract_ok": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "V-долина со склонами 30° даёт closure_index не меньше 0.7 и width_capped=false.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.closure_index": {"gte": 0.7},
              "detail.width_capped": {"eq": false}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Ни при одном упоре борта уверенность не должна быть выше low.",
        "expect": [
          {
            "none": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.capped_but_confidence_not_low": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Подземная вода определяется по culvert/covered/underground; труба является свойством всей линии: при hidden_share ≥ 0.8 запись получает kind culvert и visible false, а частично засыпанная река остаётся видимой рекой.",
    "source": "README.md — раздел «Вода», строки «Скрытая вода»; src/geosite/water.py — is_hidden, merge_by_name, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Река с hidden_share 0.1 остаётся kind river и visible true.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.name": {"eq": "Mixed"},
              "detail.kind": {"eq": "river"},
              "detail.visible": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share 0.93 получает kind culvert, visible false, правило течения 0 и confidence high без выбранного направления.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.name": {"eq": "Buried"},
              "detail.kind": {"eq": "culvert"},
              "detail.visible": {"eq": false},
              "detail.hidden_share": {"gte": 0.8},
              "detail.flow_rule": {"eq": 0},
              "detail.flow_confidence": {"eq": "high"},
              "detail.flow_chosen_none": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливная река с тегом OSM tidal=yes выбирает течение по правилу 2 с уверенностью medium и направлением по порядку OSM.",
    "source": "README.md — строка «Направление течения»; src/geosite/water.py — measure_feature, правила W4",
    "claims": [
      {
        "id": "C1",
        "text": "Для приливного куска tidal=true, flow_rule=2, flow_confidence=medium, flow_chosen=downstream_toward_end.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.name": {"eq": "Т"},
              "detail.tidal": {"eq": true},
              "detail.flow_rule": {"eq": 2},
              "detail.flow_confidence": {"eq": "medium"},
              "detail.flow_chosen": {"eq": "downstream_toward_end"}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния водотоков включают пересечения и общие узлы OSM, различают канальные слияния, сортируются по расстоянию и ограничиваются пятью ближайшими на линию.",
    "source": "README.md — строка «Слияния»; src/geosite/water.py — find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Общий узел двух водотоков даёт запись о слиянии.",
        "expect": [
          {
            "match": {
              "event": {"eq": "CONFLUENCES.SUMMARY"},
              "detail.input_shared_endpoint": {"eq": true},
              "detail.entries_total": {"gte": 1}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Пересечение реки и канала классифицируется как canal_junction.",
        "expect": [
          {
            "match": {
              "event": {"eq": "CONFLUENCES.SUMMARY"},
              "detail.has_canal_junction": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "На одну линию не записывается больше пяти слияний.",
        "expect": [
          {
            "none": {
              "event": {"eq": "CONFLUENCES.SUMMARY"},
              "detail.max_per_line": {"gt": 5}
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Слияния каждой линии отсортированы по возрастанию dist_m.",
        "expect": [
          {
            "none": {
              "event": {"eq": "CONFLUENCES.SUMMARY"},
              "detail.sorted_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Петлёй считается только возврат русла с ratio ≥ 3, поворотом ≥ 180° и площадью кольца ≥ 0.05·gap²; прямой участок петлёй не считается; положение участка внутри/снаружи петли хранится отдельно.",
    "source": "README.md — строка «Петля или изгиб»; src/geosite/water.py — _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Настоящая петля имеет is_loop=true, ratio ≥ 3, turn_deg ≥ 180 и area_k ≥ 0.05.",
        "expect": [
          {
            "match": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.is_loop": {"eq": true},
              "detail.ratio": {"gte": 3.0},
              "detail.turn_deg": {"gte": 180.0},
              "detail.area_k": {"gte": 0.05}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Прямая ломаная не помечается как петля.",
        "expect": [
          {
            "none": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.input_straight": {"eq": true},
              "detail.is_loop": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При одной и той же петле положение участка различает inside и outside_*.",
        "expect": [
          {
            "match": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.is_loop": {"eq": true},
              "detail.site_position": {"eq": "inside"}
            },
            "min": 1
          },
          {
            "match": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.is_loop": {"eq": true},
              "detail.site_position": {"in": ["outside_convex", "outside_concave"]}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Куски одной реки склеиваются по нормализованному имени с приоритетом kind; у разных кусков уникальные uid; теги склеенной линии берутся у куска, геометрически ближайшего к участку.",
    "source": "README.md — раздел «Вода» о склейке рек; src/geosite/water.py — merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "«River Loddon» и «The Loddon» склеиваются в одну реку kind=river из двух кусков.",
        "expect": [
          {
            "match": {
              "event": {"eq": "MERGE.BY_NAME"},
              "detail.has_loddon": {"eq": true},
              "detail.loddon_count": {"eq": 1},
              "detail.loddon_kind": {"eq": "river"},
              "detail.loddon_ways": {"eq": 2}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Все куски в результате одной склейки имеют разные uid.",
        "expect": [
          {
            "none": {
              "event": {"eq": "MERGE.BY_NAME"},
              "detail.all_uids_unique": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При выборе тегов учитывается расстояние до ломаной куска, а не только до её вершин.",
        "expect": [
          {
            "match": {
              "event": {"eq": "MERGE.BY_NAME"},
              "detail.near_zero": {"eq": true},
              "detail.tags_match": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Доля воды считается по замкнутым полигонам OSM, включая water=*, natural=water, landuse=reservoir и landuse=basin; запрос к Overpass и разбор ответа должны принимать такие полигоны.",
    "source": "docs/calc/water_share.md — раздел «Как считается теперь», шаг 1",
    "claims": [
      {
        "id": "C1",
        "text": "Запрос _query содержит условия для landuse=reservoir и landuse=basin.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.QUERY"},
              "detail.query_has_landuse_reservoir": {"eq": true},
              "detail.query_has_landuse_basin": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "parse_features принимает оба полигона с landuse=reservoir и landuse=basin, а не отбрасывает их.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.POLYGON_PARSE"},
              "detail.landuse_input": {"eq": 2},
              "detail.landuse_output": {"eq": 2}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "HydroRIVERS: site.hydro выбирает главный участок по порядку, а не просто ближайший; порядок и расход назначаются реке только при совпадении геометрии; при расхождении или отсутствии источника пишется предупреждение.",
    "source": "README.md — раздел «Вода», строка «Порядок и расход»; tests/test_hydro.py; src/geosite/water.py/measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "Главный участок с порядком 5 выбирается вместо более близкого порядка 1; расстояние 380 м, два канала в пределах км.",
        "expect": [
          {
            "match": {
              "event": {"eq": "HYDRO.SITE"},
              "detail.order": {"eq": 5},
              "detail.discharge_m3s": {"gte": 89.0},
              "detail.distance_m": {"eq": 380.0},
              "detail.channels_within_km": {"eq": 2},
              "detail.source_has_hydro": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Порядок 5 получает Thames вдоль участка; Fleet и Dock порядка не получают.",
        "expect": [
          {
            "match": {
              "event": {"eq": "HYDRO.ASSIGN.METRIC"},
              "detail.case_follow": {"eq": true},
              "detail.name": {"eq": "Thames"},
              "detail.order": {"eq": 5},
              "detail.discharge_m3s": {"gte": 89.0}
            },
            "min": 1
          },
          {
            "none": {
              "event": {"eq": "HYDRO.ASSIGN.METRIC"},
              "detail.case_follow": {"eq": true},
              "detail.name": {"eq": "Fleet"},
              "detail.order_exists": {"eq": true}
            }
          },
          {
            "none": {
              "event": {"eq": "HYDRO.ASSIGN.METRIC"},
              "detail.case_follow": {"eq": true},
              "detail.name": {"eq": "Dock"},
              "detail.order_exists": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При несовпадении геометрии выдаётся предупреждение site.hydro.",
        "expect": [
          {
            "match": {
              "event": {"eq": "HYDRO.ASSIGN.DONE"},
              "detail.site_hydro_warning": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "При отсутствии источника HydroRIVERS выдаётся предупреждение с именем источника.",
        "expect": [
          {
            "match": {
              "event": {"eq": "HYDRO.ASSIGN.DONE"},
              "detail.source_warning": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Члены отношений waterway=river|stream|canal добавляются к выборке; кусок без собственного имени получает имя отношения; слишком далёкие члены в выборку не тянутся.",
    "source": "README.md — раздел «Вода», абзац про отношения OSM; src/geosite/water.py — relation_ways",
    "claims": [
      {
        "id": "C1",
        "text": "Кусок way 555 без имени получает имя «Тест», привязку к отношению 99 и остаётся в результате.",
        "expect": [
          {
            "match": {
              "event": {"eq": "RELATION.WAYS"},
              "detail.has_way_555": {"eq": true},
              "detail.named_test": {"eq": true},
              "detail.rel_99": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Далеко лежащий way 2 не попадает в результат.",
        "expect": [
          {
            "none": {
              "event": {"eq": "RELATION.WAYS"},
              "detail.has_way_2": {"eq": true}
            }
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

import numpy as np

from probe import emit


def _arg(args, name, default=None):
    try:
        return args.get(name, default)
    except AttributeError:
        return default


def _seg_dist_origin(a, b) -> float:
    a = np.asarray(a, dtype=float)[:2]
    b = np.asarray(b, dtype=float)[:2]
    ab = b - a
    den = float(np.dot(ab, ab))
    if den <= 1e-18:
        t = 0.0
    else:
        t = float(np.clip(-float(np.dot(a, ab)) / den, 0.0, 1.0))
    p = a + ab * t
    return float(np.hypot(p[0], p[1]))


def _polyline_dist_local(lon0: float, lat0: float, coords) -> float:
    if not coords:
        return float("inf")
    r_earth = 6371008.8
    coslat = math.cos(math.radians(lat0))
    pts = []
    for c in coords:
        lon, lat = float(c[0]), float(c[1])
        x = math.radians(lon - lon0) * r_earth * coslat
        y = math.radians(lat - lat0) * r_earth
        pts.append((x, y))
    if len(pts) == 1:
        return math.hypot(pts[0][0], pts[0][1])
    best = float("inf")
    origin = np.array([0.0, 0.0], dtype=float)
    for pa, pb in zip(pts[:-1], pts[1:]):
        a = np.array(pa, dtype=float)
        b = np.array(pb, dtype=float)
        ab = b - a
        den = float(np.dot(ab, ab))
        if den <= 1e-18:
            t = 0.0
        else:
            t = float(np.clip(float(np.dot(origin - a, ab)) / den, 0.0, 1.0))
        p = a + ab * t
        d = float(np.hypot(p[0], p[1]))
        if d < best:
            best = d
    return best


def prove_measure_water(args, result):
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    if lat is None or lon is None:
        return
    try:
        is_scenario = (
            abs(float(lat) - 47.1234) < 1e-7
            and abs(float(lon) - 19.5678) < 1e-7
        )
    except (TypeError, ValueError):
        return
    if not is_scenario:
        return
    emit(
        "WATER.MEASURE_PAYLOAD",
        req=["REQ-0001"],
        detail={
            "lat": float(lat),
            "lon": float(lon),
            "payload_supplied": _arg(args, "payload") is not None,
            "result_count": len(result) if isinstance(result, list) else None,
        },
    )


def prove_clip_near(args, result):
    pts = _arg(args, "pts")
    limit = _arg(args, "limit_m")
    if pts is None or limit is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        lim = float(limit)
    except (TypeError, ValueError):
        return
    if arr.ndim != 2 or arr.shape[0] != 2 or arr.shape[1] < 2:
        return
    a, b = arr[0, :2], arr[1, :2]
    r0 = float(np.hypot(a[0], a[1]))
    r1 = float(np.hypot(b[0], b[1]))
    sd = _seg_dist_origin(a, b)
    if r0 > lim and r1 > lim and sd < lim - 1e-9:
        pieces = len(result) if isinstance(result, list) else 0
        emit(
            "CLIP.NEAR_CROSSING",
            req=["REQ-0002"],
            detail={
                "pieces": pieces,
                "limit_m": lim,
                "segment_distance": sd,
            },
        )


def prove_crossings(args, result):
    pts = _arg(args, "pts")
    radius = _arg(args, "radius")
    if pts is None or radius is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        rad = float(radius)
    except (TypeError, ValueError):
        return
    if arr.ndim != 2 or arr.shape[0] != 2 or arr.shape[1] < 2:
        return
    a, b = arr[0, :2], arr[1, :2]
    r0 = float(np.hypot(a[0], a[1]))
    r1 = float(np.hypot(b[0], b[1]))
    sd = _seg_dist_origin(a, b)
    if r0 > rad and r1 > rad and sd < rad - 1e-9:
        emit(
            "CIRCLE.CROSSING_SEGMENT",
            req=["REQ-0002"],
            detail={
                "count": len(result) if isinstance(result, list) else 0,
                "radius": rad,
                "segment_distance": sd,
            },
        )


def prove_measure_feature(args, result):
    if result is None:
        return
    name = getattr(result, "name", None)
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    scenario_visibility = False
    if lat is not None and lon is not None:
        try:
            scenario_visibility = (
                abs(float(lat) - 51.4321) < 1e-7
                and abs(float(lon) + 0.1234) < 1e-7
            )
        except (TypeError, ValueError):
            scenario_visibility = False
    if not (scenario_visibility or name in {"Mixed", "Buried", "Т"}):
        return

    outflow = getattr(result, "outflow_visible", None)
    chosen = getattr(result, "flow_chosen", None)
    emit(
        "WATER.FEATURE",
        req=["REQ-0003", "REQ-0005", "REQ-0006"],
        detail={
            "name": name,
            "kind": getattr(result, "kind", None),
            "visible": getattr(result, "visible", None),
            "hidden_share": getattr(result, "hidden_share", None),
            "flow_rule": getattr(result, "flow_rule", None),
            "flow_confidence": getattr(result, "flow_confidence", None),
            "flow_chosen": chosen,
            "flow_chosen_none": chosen is None,
            "tidal": getattr(result, "tidal", None),
            "outflow_visible": outflow,
            "outflow_visible_true": outflow is True,
            "scenario_visibility": scenario_visibility,
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    ci = result.get("closure_index")
    reason = result.get("closure_reason")
    capped = result.get("capped_sides")
    width_capped = bool(result.get("width_capped"))
    conf = result.get("closure_confidence")

    flat_contract_ok = (
        ci is None
        and reason == "flat_valley"
        and capped == 2
        and width_capped
        and conf == "low"
    )
    capped_but_conf_not_low = (
        (width_capped or (isinstance(capped, int) and capped > 0))
        and conf != "low"
    )
    emit(
        "WATER.MOUTH",
        req=["REQ-0004"],
        detail={
            "closure_index": ci,
            "closure_reason": reason,
            "capped_sides": capped,
            "width_capped": width_capped,
            "closure_confidence": conf,
            "enclosure": result.get("enclosure"),
            "flat_contract_ok": flat_contract_ok,
            "capped_but_confidence_not_low": capped_but_conf_not_low,
        },
    )


def prove_merge_by_name(args, result):
    merged = result if isinstance(result, list) else []
    near = _arg(args, "near")
    near_zero = False
    lat0 = lon0 = 0.0
    if near is not None:
        try:
            lat0, lon0 = float(near[0]), float(near[1])
            near_zero = abs(lat0) < 1e-12 and abs(lon0) < 1e-12
        except (TypeError, ValueError, IndexError):
            near_zero = False

    loddon = [
        m for m in merged
        if "loddon" in (getattr(m, "name", None) or "").lower()
    ]
    has_loddon = bool(loddon)
    loddon_count = len(loddon)
    loddon_kind = getattr(loddon[0], "kind", None) if loddon else None
    loddon_ways = getattr(loddon[0], "ways", None) if loddon else None

    uids = [getattr(m, "uid", None) for m in merged]
    all_uids_unique = len(set(uids)) == len(uids)

    tags_match = False
    expected_tidal = None
    actual_tidal = None
    if near_zero:
        features = _arg(args, "features") or []
        best_d = float("inf")
        best_tags = None
        for f in features:
            coords = getattr(f, "coords", []) or []
            d = _polyline_dist_local(lon0, lat0, coords)
            if d < best_d:
                best_d = d
                best_tags = getattr(f, "tags", {}) or {}
        if best_tags is not None:
            expected_tidal = best_tags.get("tidal")
        if merged:
            actual_tags = getattr(merged[0], "tags", {}) or {}
            actual_tidal = actual_tags.get("tidal")
        tags_match = expected_tidal == actual_tidal

    emit(
        "MERGE.BY_NAME",
        req=["REQ-0009"],
        detail={
            "has_loddon": has_loddon,
            "loddon_count": loddon_count,
            "loddon_kind": loddon_kind,
            "loddon_ways": loddon_ways,
            "all_uids_unique": all_uids_unique,
            "near_zero": near_zero,
            "tags_match": tags_match,
            "expected_tidal": expected_tidal,
            "actual_tidal": actual_tidal,
        },
    )


def prove_detect_loop(args, result):
    pts = _arg(args, "pts")
    input_straight = False
    if pts is not None:
        try:
            arr = np.asarray(pts, dtype=float)
            if arr.ndim == 2 and len(arr) >= 2 and arr.shape[1] >= 2:
                same_y = bool(np.all(np.abs(arr[:, 1] - arr[0, 1]) < 1e-7))
                same_x = bool(np.all(np.abs(arr[:, 0] - arr[0, 0]) < 1e-7))
                input_straight = same_y or same_x
        except (TypeError, ValueError):
            input_straight = False

    if result is None and not input_straight:
        return

    is_dict = isinstance(result, dict)
    is_loop = bool(result.get("is_loop")) if is_dict else False
    emit(
        "LOOP.DETECT",
        req=["REQ-0008"],
        detail={
            "is_loop": is_loop,
            "ratio": result.get("ratio") if is_dict else None,
            "turn_deg": result.get("turn_deg") if is_dict else None,
            "area_k": result.get("area_k") if is_dict else None,
            "site_position": result.get("site_position") if is_dict else None,
            "input_straight": input_straight,
        },
    )


def _features_share_endpoint(features) -> bool:
    per_feature = []
    for f in features:
        coords = getattr(f, "coords", []) or []
        if coords:
            per_feature.append((coords[0], coords[-1]))
    for i in range(len(per_feature)):
        for j in range(i + 1, len(per_feature)):
            for pa in per_feature[i]:
                for pb in per_feature[j]:
                    latm = math.radians((float(pa[1]) + float(pb[1])) / 2.0)
                    dx = (float(pa[0]) - float(pb[0])) * 111320.0 * math.cos(latm)
                    dy = (float(pa[1]) - float(pb[1])) * 110540.0
                    if math.hypot(dx, dy) <= 0.5:
                        return True
    return False


def prove_find_confluences(args, result):
    features = _arg(args, "features") or []
    shared = _features_share_endpoint(features)

    all_entries = []
    max_per_line = 0
    sorted_ok = True
    if isinstance(result, dict):
        for items in result.values():
            if not isinstance(items, list):
                continue
            max_per_line = max(max_per_line, len(items))
            all_entries.extend(items)
            dists = [item.get("dist_m") for item in items if isinstance(item, dict)]
            if any(
                dists[k] is not None
                and dists[k + 1] is not None
                and dists[k] > dists[k + 1]
                for k in range(len(dists) - 1)
            ):
                sorted_ok = False

    has_canal_junction = any(
        isinstance(item, dict) and item.get("kind") == "canal_junction"
        for item in all_entries
    )
    emit(
        "CONFLUENCES.SUMMARY",
        req=["REQ-0007"],
        detail={
            "input_shared_endpoint": shared,
            "entries_total": len(all_entries),
            "max_per_line": max_per_line,
            "sorted_ok": sorted_ok,
            "has_canal_junction": has_canal_junction,
        },
    )


def prove_query(args, result):
    q = result if isinstance(result, str) else ""
    ql = q.lower()
    emit(
        "WATER.QUERY",
        req=["REQ-0010"],
        detail={
            "query_has_landuse_reservoir": ("landuse" in ql and "reservoir" in ql),
            "query_has_landuse_basin": ("landuse" in ql and "basin" in ql),
            "query_has_natural_water": ("natural" in ql and "water" in ql),
        },
    )


def prove_parse_features(args, result):
    payload = _arg(args, "payload")
    if not isinstance(payload, dict):
        return
    elements = payload.get("elements") or []
    allowed = {"reservoir", "basin"}
    input_count = 0
    for el in elements:
        if not isinstance(el, dict):
            continue
        tags = el.get("tags") or {}
        val = str(tags.get("landuse") or "").lower()
        if val in allowed:
            input_count += 1
    if input_count == 0:
        return

    out_count = 0
    if isinstance(result, list):
        for f in result:
            tags = getattr(f, "tags", {}) or {}
            val = str(tags.get("landuse") or "").lower()
            if val in allowed:
                out_count += 1
    emit(
        "WATER.POLYGON_PARSE",
        req=["REQ-0010"],
        detail={
            "landuse_input": input_count,
            "landuse_output": out_count,
        },
    )


def prove_relation_ways(args, result):
    if not isinstance(result, list):
        return
    has_way_555 = any(isinstance(el, dict) and el.get("id") == 555 for el in result)
    has_way_2 = any(isinstance(el, dict) and el.get("id") == 2 for el in result)

    named_test = bool(result) and all(
        isinstance(el, dict)
        and (el.get("tags") or {}).get("name") == "Тест"
        for el in result
    )
    rel_99 = bool(result) and all(
        isinstance(el, dict)
        and (el.get("tags") or {}).get("_rel") == "99"
        for el in result
    )
    emit(
        "RELATION.WAYS",
        req=["REQ-0012"],
        detail={
            "has_way_555": has_way_555,
            "has_way_2": has_way_2,
            "named_test": named_test,
            "rel_99": rel_99,
            "count": len(result),
        },
    )


def prove_hydro_site_reach(args, result):
    if not isinstance(result, dict):
        return
    src = str(result.get("source") or "")
    emit(
        "HYDRO.SITE",
        req=["REQ-0011"],
        detail={
            "order": result.get("order"),
            "discharge_m3s": result.get("discharge_m3s"),
            "distance_m": result.get("distance_m"),
            "channels_within_km": result.get("channels_within_km"),
            "source_has_hydro": "HydroRIVERS" in src,
        },
    )


def prove_hydro_assign(args, result):
    metrics = _arg(args, "metrics")
    reach = _arg(args, "reach")
    if metrics is None:
        try:
            for value in args.values():
                if isinstance(value, list) and value and hasattr(value[0], "name"):
                    metrics = value
                    break
        except AttributeError:
            pass
    if reach is None:
        try:
            for value in args.values():
                if isinstance(value, dict) and ("order" in value or "_points" in value):
                    reach = value
                    break
        except AttributeError:
            pass

    warnings = result if isinstance(result, list) else []
    warn_site = any("site.hydro" in str(w) for w in warnings)
    warn_source = any("HydroRIVERS" in str(w) for w in warnings)
    if warn_site or warn_source:
        emit(
            "HYDRO.ASSIGN.DONE",
            req=["REQ-0011"],
            detail={
                "site_hydro_warning": warn_site,
                "source_warning": warn_source,
            },
        )

    case_follow = False
    if isinstance(reach, dict):
        pts = reach.get("_points") or []
        try:
            is_case_points = (
                len(pts) == 3
                and abs(float(pts[0][0]) + 0.100) < 1e-4
                and abs(float(pts[0][1]) - 51.500) < 1e-4
            )
            case_follow = (
                float(reach.get("distance_m", -1.0)) == 300.0
                and is_case_points
            )
        except (TypeError, ValueError, IndexError):
            case_follow = False

    if case_follow and isinstance(metrics, list):
        for metric in metrics:
            order = getattr(metric, "order", None)
            emit(
                "HYDRO.ASSIGN.METRIC",
                req=["REQ-0011"],
                detail={
                    "case_follow": True,
                    "name": getattr(metric, "name", None),
                    "order": order,
                    "order_exists": order is not None,
                    "discharge_m3s": getattr(metric, "discharge_m3s", None),
                },
            )


PROVE = {
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_query": prove_query,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid


def test_scenario_payload_is_not_ignored(monkeypatch):
    from types import SimpleNamespace

    lat, lon = 47.1234, 19.5678
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(lon, lat)

    payload = {
        "version": 0.6,
        "elements": [
            {
                "type": "way",
                "id": 9001,
                "tags": {"waterway": "river", "name": "ProbeRiver"},
                "geometry": [
                    {"lon": lon - 0.002, "lat": lat},
                    {"lon": lon + 0.002, "lat": lat},
                ],
            }
        ],
    }

    monkeypatch.setattr(water, "fetch_raw", lambda *a, **k: payload)

    resolved = SimpleNamespace(lat=lat, lon=lon, precision="point")
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(resolved, measured, epsg, payload=payload)


def test_scenario_clip_and_circle_crossing_segment():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    water.clip_near(pts, 12000.0)
    water._crossings_with_circle(pts, 12000.0)


def test_scenario_visibility_from_site_on_flat_relief():
    lat, lon = 51.4321, -0.1234
    epsg = geo.utm_epsg(lat, lon)
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(lon, lat)

    n, res = 401, 50.0
    x_min = x0 - 10000.0
    y_max = y0 + 10000.0
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(data, Affine(res, 0.0, x_min, 0.0, -res, y_max),
                   f"EPSG:{epsg}", res)

    coords = []
    for dx in np.arange(-9000.0, 9000.1, 750.0):
        lon_i, lat_i = inv.transform(x0 + float(dx), y0)
        coords.append((float(lon_i), float(lat_i)))

    feature = water.MergedLine(
        "osm-visibility-probe-river",
        "VisibilityProbe",
        "river",
        coords,
        1,
        False,
        hidden_share=0.0,
        tags={"waterway": "river"},
    )
    site_xy = np.array([x0, y0], dtype=float)
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_scenario_shared_osm_node_confluence():
    lat_site, lon_site = 50.001, 10.004
    epsg = geo.utm_epsg(lat_site, lon_site)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(lon_site, lat_site), dtype=float)

    coords_a = [(10.000, 50.000), (10.005, 50.000)]
    coords_b = [(10.005, 50.000), (10.005, 50.010)]
    a = water.Feature(101, "way", "SharedA", "river", {"waterway": "river"},
                      coords_a, False)
    b = water.Feature(102, "way", "SharedB", "river", {"waterway": "river"},
                      coords_b, False)

    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg, radius_m=8000)


def test_scenario_landuse_water_polygons():
    water._query(50.0, 10.0, 8000)

    def ring(lon: float, lat: float):
        return [
            {"lon": lon, "lat": lat},
            {"lon": lon + 0.001, "lat": lat},
            {"lon": lon + 0.001, "lat": lat + 0.001},
            {"lon": lon, "lat": lat + 0.001},
            {"lon": lon, "lat": lat},
        ]

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 701,
                "tags": {"landuse": "reservoir", "name": "ResProbe"},
                "geometry": ring(10.0, 50.0),
            },
            {
                "type": "way",
                "id": 702,
                "tags": {"landuse": "basin", "name": "BasProbe"},
                "geometry": ring(10.01, 50.0),
            },
        ]
    }
    water.parse_features(payload)
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "cli._measure_water принимает payload, но вызывает water.measure_water без аргумента payload. Поэтому сохранённый ответ Overpass (--osm-file) не используется для измерения воды: measure_water уходит в fetch_raw/кеш и может взять другой ответ.",
  "REQ-0002#C1": "clip_near пропускает отрезок, у которого обе вершины вне круга, даже если сам отрезок проходит внутри круга. Проверка выполняется только по знакам расстояний вершин на концах сегмента.",
  "REQ-0002#C2": "_crossings_with_circle также сразу отбрасывает отрезок с (da-radius)*(db-radius)>0; при двух внешних вершинах и прохождении отрезка через окружность две точки пересечения не находятся.",
  "REQ-0003#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), [абсолютные координаты выхода]). Стартовая точка должна быть site_xy, а не (0,0); вне зависимости от рельефа видимость считается из посторонней точки и на ровной сетке вне начала координат получается None вместо true.",
  "REQ-0009#C3": "merge_by_name выбирает кусок, чьи теги брать, по минимальному расстоянию до вершин кусков, а не до их ломаных. Длинный кусок, проходящий рядом с участком, проигрывает другому куску, у которого просто ближе отдельная вершина.",
  "REQ-0010#C1": "water._query не запрашивает полигоны landuse=reservoir и landuse=basin, хотя docs/calc/water_share.md включает их в исходные замкнутые полигоны для доли воды.",
  "REQ-0010#C2": "parse_features/_kind_of отбрасывает way с landuse=reservoir или landuse=basin (возвращается kind 'other'), поэтому такие полигоны не доходят до расчёта доли воды."
}
>>>
