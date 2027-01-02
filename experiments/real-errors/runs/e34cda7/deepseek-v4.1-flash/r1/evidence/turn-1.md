<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 55814, "completion_tokens": 88689, "total_tokens": 144503, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 75572}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0615855, "allowance": 0.0369513, "tokens": {"input": 55814, "output": 88689, "reasoning": 75572, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Запись о слиянии в пользовательском объекте воды содержит тип слияния (confluence / canal_junction / culvert_outfall) вместе с расстоянием и горой.",
    "source": "README.md, раздел «Вода», таблица «Что считается по каждой воде»: «Слияния — ... расстояние, гора, тип»",
    "claims": [
      {
        "id": "C1",
        "text": "После to_objects у непустого списка confluences сохраняется поле kind.",
        "expect": [
          {
            "match": {
              "event": "WATER.OBJECTS",
              "detail.confluence_kind_kept": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Пользовательский объект воды различает петлю, изгиб и прямой участок через поле bend_kind.",
    "source": "README.md, пример Лондона: «bend_kind: loop»; таблица воды: петля или изгиб",
    "claims": [
      {
        "id": "C1",
        "text": "После to_objects значение bend_kind сохраняется таким же, как измеренное.",
        "expect": [
          {
            "match": {
              "event": "WATER.OBJECTS",
              "detail.bend_kind_kept": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Измерение уклона рельефа для выбора направления течения видно пользователю: сохраняются dem_slope_m_per_km, dem_slope_snr и при отсутствии данных dem_reason.",
    "source": "README.md, таблица «Направление течения»: «уклон рельефа регрессией ... с dem_slope_snr»; примечание про dem_reason: no_dem_values",
    "claims": [
      {
        "id": "C1",
        "text": "После to_objects непустые поля уклона, SNR и причины отсутствия DEM не теряются.",
        "expect": [
          {
            "match": {
              "event": "WATER.OBJECTS",
              "detail.dem_fields_kept": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода — свойство всей линии: hidden_share >= 0.8 даёт kind culvert и visible=false, а hidden_share < 0.8 оставляет поверхностный водоток видимым.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Для измеренных линий с известной долей скрытого участка результат kind/visible согласован с порогом 0.8.",
        "expect": [
          {
            "match": {"event": "WATER.FEATURE.HIDDEN"},
            "min": 1
          },
          {
            "none": {"event": "WATER.FEATURE.HIDDEN.BAD"}
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водные врата считают ширину до подъёма на 20 м, enclosure, closure_index в [0,1), обнуляют closure_index при обоих упорах в предел с причиной flat_valley и всегда дают согласованную closure_confidence.",
    "source": "docs/calc/water_mouth.md; docs/calc/invariants.md, I-10",
    "claims": [
      {
        "id": "C1",
        "text": "Когда оба борта не найдены за предел замера, closure_index равен null, а closure_reason равен flat_valley.",
        "expect": [
          {
            "match": {"event": "WATER.MOUTH.FLAT_OK"},
            "min": 1
          },
          {
            "none": {"event": "WATER.MOUTH.FLAT_BAD"}
          }
        ]
      },
      {
        "id": "C2",
        "text": "closure_confidence присутствует и соответствует правилу low при упоре/малом enclosure, high при enclosure >= 0.2, иначе medium.",
        "expect": [
          {
            "match": {"event": "WATER.MOUTH.CONF_OK"},
            "min": 1
          },
          {
            "none": {"event": "WATER.MOUTH.CONF_BAD"}
          }
        ]
      },
      {
        "id": "C3",
        "text": "Непустой closure_index лежит в полуинтервале [0,1).",
        "expect": [
          {
            "match": {"event": "WATER.MOUTH.INDEX"},
            "min": 1
          },
          {
            "none": {"event": "WATER.MOUTH.RANGE_BAD"}
          }
        ]
      },
      {
        "id": "C4",
        "text": "Для V-образной долины с крутыми бортами closure_index достигает не менее 0.7.",
        "expect": [
          {
            "match": {"event": "WATER.MOUTH.HIGH"},
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Видимость ухода воды считается прямой видимостью по рельефу из точки с глазом 2 м и даёт логический ответ, когда водные врата и DEM доступны.",
    "source": "README.md, таблица воды: «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии водных врат и DEM outflow_visible является булевым значением, а не null.",
        "expect": [
          {
            "match": {
              "event": "WATER.SIGHT",
              "detail.visible_is_bool": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Ломаная, проходящая сквозь круг радиуса 2 км, должна давать точки пересечения с окружностью, даже если оба конца одного отрезка лежат вне круга.",
    "source": "README.md, строка «來水 / 去水 — азимуты входа и выхода из круга 2 км»; описание _crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок с концами вне круга, пересекающий круг по хорде, даёт две точки пересечения.",
        "expect": [
          {
            "match": {
              "event": "CIRCLE.CROSS",
              "detail.found_two": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Доля воды считается только по замкнутым площадным полигонам; замкнутая линия русла с geom=line не должна приниматься за полигон воды.",
    "source": "docs/calc/water_share.md; описание polygon_features: «Только замкнутые полигоны воды: линии русла площади не имеют»",
    "claims": [
      {
        "id": "C1",
        "text": "polygon_features исключает замкнутую линию с geom=line.",
        "expect": [
          {
            "match": {
              "event": "POLY.FEATURES",
              "detail.closed_line_excluded": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "OSM-выборка и разбор воды поддерживают площадные water-объекты: landuse=reservoir/basin и замкнутый waterway=riverbank распознаются как площадные полигоны.",
    "source": "docs/calc/water_share.md, список полигонов; описание _geom_of: «waterway=riverbank, landuse=reservoir|basin»",
    "claims": [
      {
        "id": "C1",
        "text": "Запрос Overpass выбирает площадные landuse=reservoir/basin.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.requests_landuse_areas": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "parse_features сохраняет замкнутые landuse=reservoir и landuse=basin как площадные Feature.",
        "expect": [
          {
            "match": {
              "event": "PARSE.POLYGONS",
              "detail.landuse_areas_kept": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "parse_features сохраняет замкнутый waterway=riverbank как площадной Feature.",
        "expect": [
          {
            "match": {
              "event": "PARSE.POLYGONS",
              "detail.riverbank_area_kept": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Длина линейной воды по сектору кольца измеряется как длина тех частей ломаной, которые действительно лежат в этом кольце, а не по положению середины целого длинного отрезка.",
    "source": "docs/calc/water_share.md, поле sectors[].water_km; описание linear_water_by_sector",
    "claims": [
      {
        "id": "C1",
        "text": "Для отрезка, пересекающего границу кольца 0.5–2 км, суммарная измеренная длина в кольце совпадает с геометрической длиной его части внутри кольца.",
        "expect": [
          {
            "match": {
              "event": "LINEAR.SCENARIO",
              "detail.ring_total_ok": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Слияния водотоков в пределах восьмикилометрового радиуса участка попадают в результат измерения воды, а не отбрасываются из-за удалённости от точки.",
    "source": "README.md, таблица слияний; описание find_confluences с radius_m и measure_water с radius_m=8000",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух рек примерно в 5 км от участка отражается в confluences измеренных объектов.",
        "expect": [
          {
            "match": {
              "event": "WATER.SCENARIO.CONFLUENCE",
              "detail.found": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Контуры водоёмов не участвуют в слияниях как водотоки; вход русла в водоём пишется отдельно в waterbody_links.",
    "source": "README.md, E-017; описания find_confluences и find_waterbody_links",
    "claims": [
      {
        "id": "C1",
        "text": "Когда среди входных объектов есть только контуры водоёмов и не более одного линейного русла, слияний не возникает.",
        "expect": [
          {
            "match": {"event": "CONFLUENCE.AREAS.OK"},
            "min": 1
          },
          {
            "none": {"event": "CONFLUENCE.AREAS.BAD"}
          }
        ]
      },
      {
        "id": "C2",
        "text": "Вход русла в водоём находится и публикуется как запись enters_waterbody.",
        "expect": [
          {
            "match": {
              "event": "WATER.LINKS",
              "detail.has_enters": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Куски одной реки склеиваются с учётом нормализованного имени, а два русла вокруг острова остаются отдельными линиями.",
    "source": "README.md, раздел про склейку рек; описание merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "«River Loddon» и «The Loddon» с разрывом меньше 150 м склеиваются в одну линию из двух кусков.",
        "expect": [
          {
            "match": {
              "event": "MERGE.ALIAS",
              "detail.merged_one": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Четыре куска разветвлённой реки вокруг острова дают две линии, а не одну перемешанную.",
        "expect": [
          {
            "match": {
              "event": "MERGE.ISLAND",
              "detail.two_lines": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Петля признаётся только при отношении длины к разрыву не меньше 3, повороте не меньше 180° и площади кольца не меньше 0.05·gap²; положение участка относительно петли задаётся допустимым site_position.",
    "source": "README.md, строка про петлю/излучину; описание _detect_loop и _site_position",
    "claims": [
      {
        "id": "C1",
        "text": "Обнаруженная петля удовлетворяет всем трём порогам.",
        "expect": [
          {
            "match": {"event": "LOOP.DETECTED"},
            "min": 1
          },
          {
            "none": {"event": "LOOP.BAD"}
          }
        ]
      },
      {
        "id": "C2",
        "text": "У обнаруженной петли site_position принадлежит множеству inside / outside_convex / outside_concave.",
        "expect": [
          {
            "match": {"event": "LOOP.POS.OK"},
            "min": 1
          },
          {
            "none": {"event": "LOOP.POS.BAD"}
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Пустой ответ Overpass принимается только тогда, когда его подтвердили все зеркала; ошибка одних зеркал при пустом ответе другого не должна выглядеть как подтверждённое отсутствие воды.",
    "source": "описание _ask: «Пустой ответ принимается только после того, как его дали все зеркала»",
    "claims": [
      {
        "id": "C1",
        "text": "Если два зеркала недоступны, а третье вернуло пустой список, пустой результат не принимается как ответ.",
        "expect": [
          {
            "none": {"event": "ASK.PARTIAL_EMPTY"}
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Приливность без тега и без широкой выгрузки остаётся null с записанной причиной, а широкая выгрузка позволяет определить её по таблице известных границ.",
    "source": "README.md, строка «Приливность»; описание _resolve_tidal_by_reach",
    "claims": [
      {
        "id": "C1",
        "text": "Без широкой выгрузки для реки из таблицы приливности записывается причина no_wide_payload.",
        "expect": [
          {
            "match": {
              "event": "TIDAL.NO_WIDE",
              "detail.no_wide_reason": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "С широкой выгрузкой участок ниже границы получает tidal=true с источником known_limit.",
        "expect": [
          {
            "match": {
              "event": "TIDAL.WIDE",
              "detail.known_limit_resolved": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Сборка пакета создаёт каталог участка с site_pack.json, схемой, розой 24 гор, профилем горизонта и отмывкой рельефа.",
    "source": "README.md, раздел «Что делает»; описание build_pack",
    "claims": [
      {
        "id": "C1",
        "text": "После build_pack существуют site_pack.json, schema/site_pack-1.json, figures/rose24.svg, figures/horizon.svg и figures/hillshade_macro.png.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.catalog_complete": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0018": {
    "text": "Аналитическая доля воды по полигонам даёт положительную долю именно в том секторе кольца, где расположен водоём.",
    "source": "docs/calc/water_share.md, раздел «Как считается теперь»; описание sector_water_share",
    "claims": [
      {
        "id": "C1",
        "text": "Для одного квадратного пруда внутри одного сектора кольца ненулевой оказывается ровно одна доля сектора.",
        "expect": [
          {
            "match": {
              "event": "WATER.SHARE",
              "detail.shape_ok": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0019": {
    "text": "Поля с эвристикой сохраняют парную уверенность в пользовательском объекте: flow_chosen вместе с flow_confidence и поля water_mouth вместе с closure_confidence.",
    "source": "docs/calc/invariants.md, I-10; README.md, раздел про водные врата и течение",
    "claims": [
      {
        "id": "C1",
        "text": "to_objects сохраняет confidence для водных врат и для выбранного направления течения.",
        "expect": [
          {
            "match": {"event": "WATER.CONFIDENCE"},
            "min": 1
          },
          {
            "none": {"event": "WATER.CONFIDENCE.BAD"}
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
from pathlib import Path

from probe import emit


def _as_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    model_dump = getattr(obj, "model_dump", None)
    if callable(model_dump):
        try:
            return model_dump()
        except Exception:
            pass
    dict_method = getattr(obj, "dict", None)
    if callable(dict_method):
        try:
            return dict_method()
        except Exception:
            pass
    return getattr(obj, "__dict__", {}) or {}


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objects = result if isinstance(result, list) else []

    conf_relevant = False
    conf_ok = True
    bend_relevant = False
    bend_ok = True
    dem_relevant = False
    dem_ok = True
    mouth_relevant = False
    mouth_ok = True
    flow_relevant = False
    flow_ok = True

    for metric, obj in zip(metrics, objects):
        od = _as_dict(obj)

        confluences = getattr(metric, "confluences", None) or []
        if confluences:
            input_kinds = [
                c.get("kind") for c in confluences
                if isinstance(c, dict) and c.get("kind") is not None
            ]
            if input_kinds:
                conf_relevant = True
                out_confluences = od.get("confluences") or []
                out_kinds = {
                    c.get("kind") for c in out_confluences
                    if isinstance(c, dict) and c.get("kind") is not None
                }
                for kind in input_kinds:
                    if kind not in out_kinds:
                        conf_ok = False

        bend_kind = getattr(metric, "bend_kind", None)
        if bend_kind is not None:
            bend_relevant = True
            if od.get("bend_kind") != bend_kind:
                bend_ok = False

        dem_values = (
            getattr(metric, "dem_slope_m_per_km", None),
            getattr(metric, "dem_slope_snr", None),
            getattr(metric, "dem_reason", None),
        )
        if any(value is not None for value in dem_values):
            dem_relevant = True
            if od.get("dem_slope_m_per_km") != dem_values[0]:
                dem_ok = False
            if od.get("dem_slope_snr") != dem_values[1]:
                dem_ok = False
            if od.get("dem_reason") != dem_values[2]:
                dem_ok = False

        water_mouth = getattr(metric, "water_mouth", None)
        if isinstance(water_mouth, dict):
            has_pair_fields = ("closure_index" in water_mouth or "enclosure" in water_mouth)
            expected_conf = water_mouth.get("closure_confidence")
            if has_pair_fields or expected_conf is not None:
                mouth_relevant = True
                out_mouth = od.get("water_mouth") or {}
                if expected_conf is not None and out_mouth.get("closure_confidence") != expected_conf:
                    mouth_ok = False
                if has_pair_fields and not out_mouth.get("closure_confidence"):
                    mouth_ok = False

        flow_chosen = getattr(metric, "flow_chosen", None)
        flow_conf = getattr(metric, "flow_confidence", None)
        if flow_chosen is not None or flow_conf is not None:
            flow_relevant = True
            if od.get("flow_chosen") != flow_chosen:
                flow_ok = False
            if od.get("flow_confidence") != flow_conf:
                flow_ok = False

    emit(
        "WATER.OBJECTS",
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "confluence_kind_kept": bool(conf_ok) if conf_relevant else None,
            "bend_kind_kept": bool(bend_ok) if bend_relevant else None,
            "dem_fields_kept": bool(dem_ok) if dem_relevant else None,
            "mouth_conf_ok": bool(mouth_ok) if mouth_relevant else None,
            "flow_conf_ok": bool(flow_ok) if flow_relevant else None,
        },
    )

    if mouth_relevant and flow_relevant:
        if mouth_ok and flow_ok:
            emit("WATER.CONFIDENCE", req=["REQ-0019"], detail={"ok": True})
        else:
            emit("WATER.CONFIDENCE.BAD", req=["REQ-0019"], detail={"ok": False})


def prove_measure_feature(args, result):
    if result is None:
        return

    feature = args.get("feature")
    share = getattr(feature, "hidden_share", None)
    input_kind = getattr(feature, "kind", None)

    if share is not None and input_kind in {"river", "stream", "canal"}:
        expected_hidden = float(share) >= 0.8
        result_kind = getattr(result, "kind", None)
        result_visible = getattr(result, "visible", None)
        kind_ok = (
            result_kind == "culvert" if expected_hidden
            else result_kind == input_kind
        )
        consistent = kind_ok and (result_visible is (not expected_hidden))
        if consistent:
            emit("WATER.FEATURE.HIDDEN", req=["REQ-0004"], detail={"share": float(share)})
        else:
            emit("WATER.FEATURE.HIDDEN.BAD", req=["REQ-0004"], detail={"share": float(share)})

    mouth = getattr(result, "water_mouth", None)
    grid = args.get("grid")
    if mouth and grid is not None:
        visible = getattr(result, "outflow_visible", None)
        emit(
            "WATER.SIGHT",
            req=["REQ-0006"],
            detail={"visible_is_bool": isinstance(visible, bool)},
        )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped = int(result.get("capped_sides") or 0)
    closure_index = result.get("closure_index")
    closure_reason = result.get("closure_reason")
    closure_conf = result.get("closure_confidence")
    enclosure = result.get("enclosure")

    if capped == 2:
        if closure_index is None and closure_reason == "flat_valley":
            emit("WATER.MOUTH.FLAT_OK", req=["REQ-0005"], detail={})
        else:
            emit("WATER.MOUTH.FLAT_BAD", req=["REQ-0005"], detail={})

    if capped > 0 or (enclosure is not None and enclosure < 0.05):
        expected_conf = "low"
    elif (enclosure or 0.0) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"

    if closure_conf in {"low", "medium", "high"} and closure_conf == expected_conf:
        emit("WATER.MOUTH.CONF_OK", req=["REQ-0005"], detail={})
    else:
        emit("WATER.MOUTH.CONF_BAD", req=["REQ-0005"], detail={})

    if closure_index is not None:
        try:
            value = float(closure_index)
        except (TypeError, ValueError):
            value = None
        if value is not None and 0.0 <= value < 1.0:
            emit("WATER.MOUTH.INDEX", req=["REQ-0005"], detail={"value": value})
            if value >= 0.7:
                emit("WATER.MOUTH.HIGH", req=["REQ-0005"], detail={"value": value})
        else:
            emit("WATER.MOUTH.RANGE_BAD", req=["REQ-0005"], detail={})


def prove_crossings(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    if pts is None or radius is None:
        return
    try:
        radius = float(radius)
        if len(pts) != 2:
            return
        a = [float(pts[0][0]), float(pts[0][1])]
        b = [float(pts[1][0]), float(pts[1][1])]
    except Exception:
        return

    dx = b[0] - a[0]
    dy = b[1] - a[1]
    denom = dx * dx + dy * dy
    da = math.hypot(a[0], a[1])
    db = math.hypot(b[0], b[1])
    if denom <= 0.0:
        return
    t = -(a[0] * dx + a[1] * dy) / denom
    t = max(0.0, min(1.0, t))
    dmin = math.hypot(a[0] + t * dx, a[1] + t * dy)

    secant_case = da > radius and db > radius and dmin < radius - 1e-9
    if not secant_case:
        return

    count = len(result) if isinstance(result, list) else 0
    emit(
        "CIRCLE.CROSS",
        req=["REQ-0007"],
        detail={"found_two": count == 2, "count": count},
    )


def prove_polygon_features(args, result):
    features = args.get("features") or []
    output = result if isinstance(result, list) else []

    closed_lines = []
    for feature in features:
        coords = getattr(feature, "coords", None) or []
        if getattr(feature, "geom", None) != "line":
            continue
        if len(coords) >= 4 and coords[0] == coords[-1]:
            closed_lines.append(feature)

    if not closed_lines:
        return

    kept = False
    for feature in closed_lines:
        fid = getattr(feature, "osm_id", None)
        fgeom = getattr(feature, "geom", None)
        for item in output:
            if getattr(item, "osm_id", None) == fid and getattr(item, "geom", None) == fgeom:
                kept = True
                break

    emit(
        "POLY.FEATURES",
        req=["REQ-0008"],
        detail={"closed_line_excluded": not kept},
    )


def prove_parse_features(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict):
        return
    output = result if isinstance(result, list) else []

    landuse_ids = []
    riverbank_ids = []
    for element in payload.get("elements") or []:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if element.get("type") != "way":
            continue
        try:
            eid = int(element.get("id"))
        except (TypeError, ValueError):
            continue
        if tags.get("landuse") in {"reservoir", "basin"}:
            landuse_ids.append(eid)
        if tags.get("waterway") == "riverbank":
            riverbank_ids.append(eid)

    if not landuse_ids and not riverbank_ids:
        return

    def kept_as_area(eid):
        for feature in output:
            if (getattr(feature, "osm_id", None) == eid
                    and getattr(feature, "geom", None) == "area"):
                return True
        return False

    detail = {}
    if landuse_ids:
        detail["landuse_areas_kept"] = all(kept_as_area(eid) for eid in landuse_ids)
    if riverbank_ids:
        detail["riverbank_area_kept"] = all(kept_as_area(eid) for eid in riverbank_ids)

    emit("PARSE.POLYGONS", req=["REQ-0009"], detail=detail)


def prove_query(args, result):
    if not isinstance(result, str):
        return
    has_landuse = ("landuse" in result and ("reservoir" in result or "basin" in result))
    emit(
        "WATER.QUERY",
        req=["REQ-0009"],
        detail={"requests_landuse_areas": has_landuse},
    )


def prove_linear_sector(args, result):
    features = args.get("features") or []
    scenario_features = [
        feature for feature in features
        if getattr(feature, "name", None) == "Scenario Linear Cross"
    ]
    if not scenario_features:
        return

    epsg = args.get("epsg")
    site_xy = args.get("site_xy")
    ring_m = args.get("ring_m")
    if epsg is None or site_xy is None or not ring_m:
        return

    try:
        from pyproj import Transformer
        transformer = Transformer.from_crs(
            "EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True
        )
        sx, sy = float(site_xy[0]), float(site_xy[1])
        r0, r1 = float(ring_m[0]), float(ring_m[1])
    except Exception:
        return

    expected_m = 0.0
    for feature in scenario_features:
        coords = getattr(feature, "coords", None) or []
        if len(coords) < 2:
            continue
        pts = []
        for lon, lat in coords:
            x, y = transformer.transform(float(lon), float(lat))
            pts.append((float(x) - sx, float(y) - sy))
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            seg_len = math.hypot(dx, dy)
            if seg_len <= 0.0:
                continue
            steps = max(1, int(seg_len / 5.0))
            inside = 0
            for k in range(steps):
                t = (k + 0.5) / steps
                x = a[0] + dx * t
                y = a[1] + dy * t
                dist = math.hypot(x, y)
                if r0 <= dist < r1:
                    inside += 1
            expected_m += seg_len * inside / steps

    measured_km = 0.0
    if isinstance(result, dict):
        for value in result.values():
            try:
                measured_km += float(value)
            except (TypeError, ValueError):
                pass
    expected_km = expected_m / 1000.0
    ring_total_ok = abs(measured_km - expected_km) <= 0.05

    emit(
        "LINEAR.SCENARIO",
        req=["REQ-0010"],
        detail={
            "ring_total_ok": bool(ring_total_ok),
            "measured_km": round(measured_km, 4),
            "expected_km": round(expected_km, 4),
        },
    )


def prove_measure_water(args, result):
    metrics = result if isinstance(result, list) else []
    names = {str(getattr(metric, "name", "")) for metric in metrics}
    if not ({"Scenario Main", "Scenario Trib"} & names):
        return

    found = any(bool(getattr(metric, "confluences", None)) for metric in metrics)
    emit(
        "WATER.SCENARIO.CONFLUENCE",
        req=["REQ-0011"],
        detail={"found": bool(found)},
    )


def prove_ask(args, result):
    query = str(args.get("query", ""))
    if "SCENARIO_PARTIAL_EMPTY" not in query:
        return
    if isinstance(result, dict) and not result.get("elements"):
        emit(
            "ASK.PARTIAL_EMPTY",
            req=["REQ-0015"],
            detail={"accepted_empty": True},
        )


def prove_find_confluences(args, result):
    features = args.get("features") or []
    area_count = sum(
        1 for feature in features if getattr(feature, "geom", None) == "area"
    )
    line_count = sum(
        1 for feature in features
        if getattr(feature, "geom", None) == "line"
        and getattr(feature, "kind", None) in {"river", "stream", "canal"}
    )
    if area_count == 0 or line_count > 1:
        return

    total = 0
    if isinstance(result, dict):
        for items in result.values():
            if isinstance(items, list):
                total += len(items)

    if total == 0:
        emit("CONFLUENCE.AREAS.OK", req=["REQ-0012"], detail={})
    else:
        emit("CONFLUENCE.AREAS.BAD", req=["REQ-0012"], detail={"count": total})


def prove_waterbody_links(args, result):
    if not isinstance(result, dict):
        return
    has_enters = False
    for items in result.values():
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and item.get("kind") == "enters_waterbody":
                has_enters = True
                break
        if has_enters:
            break
    if has_enters:
        emit("WATER.LINKS", req=["REQ-0012"], detail={"has_enters": True})


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    merged = result if isinstance(result, list) else []
    names = [getattr(feature, "name", None) for feature in features]

    if "River Loddon" in names and "The Loddon" in names:
        merged_one = (
            len(merged) == 1
            and getattr(merged[0], "ways", 0) == 2
        )
        emit(
            "MERGE.ALIAS",
            req=["REQ-0013"],
            detail={"merged_one": bool(merged_one)},
        )

    if len(features) == 4 and all(name == "R" for name in names):
        emit(
            "MERGE.ISLAND",
            req=["REQ-0013"],
            detail={"two_lines": len(merged) == 2},
        )


def prove_detect_loop(args, result):
    if not isinstance(result, dict) or not result.get("is_loop"):
        return

    try:
        ratio = float(result.get("ratio", 0.0))
        turn = float(result.get("turn_deg", 0.0))
        area_k = float(result.get("area_k", 0.0))
    except (TypeError, ValueError):
        ratio = turn = area_k = 0.0

    ok = ratio >= 3.0 - 1e-9 and turn >= 180.0 - 1e-9 and area_k >= 0.05 - 1e-9
    if ok:
        emit("LOOP.DETECTED", req=["REQ-0014"], detail={"ok": True})
    else:
        emit("LOOP.BAD", req=["REQ-0014"], detail={"ok": False})

    position = result.get("site_position")
    if position in {"inside", "outside_convex", "outside_concave"}:
        emit("LOOP.POS.OK", req=["REQ-0014"], detail={"position": position})
    else:
        emit("LOOP.POS.BAD", req=["REQ-0014"], detail={"position": position})


def prove_resolve_tidal(args, result):
    metrics = args.get("metrics") or []
    wide_payload = args.get("wide_payload")

    if wide_payload is None:
        if any(getattr(metric, "tidal_reason", None) == "no_wide_payload" for metric in metrics):
            emit(
                "TIDAL.NO_WIDE",
                req=["REQ-0016"],
                detail={"no_wide_reason": True},
            )
    else:
        if any(
            getattr(metric, "tidal", None) is True
            and getattr(metric, "tidal_source", None) == "known_limit"
            for metric in metrics
        ):
            emit(
                "TIDAL.WIDE",
                req=["REQ-0016"],
                detail={"known_limit_resolved": True},
            )


def prove_build_pack(args, result):
    out_dir = args.get("out_dir")
    if out_dir is None:
        return
    out_dir = Path(out_dir)
    required = [
        out_dir / "site_pack.json",
        out_dir / "schema" / "site_pack-1.json",
        out_dir / "figures" / "rose24.svg",
        out_dir / "figures" / "horizon.svg",
        out_dir / "figures" / "hillshade_macro.png",
    ]
    complete = all(path.exists() for path in required)
    emit(
        "PACK.BUILT",
        req=["REQ-0017"],
        detail={"catalog_complete": bool(complete)},
    )


def prove_sector_water_share(args, result):
    features = args.get("features") or []
    if not any(getattr(feature, "name", None) == "Scenario Pond" for feature in features):
        return
    if not isinstance(result, dict):
        return
    values = []
    for value in (result.get("by_mountain") or {}).values():
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            values.append(0.0)
    nonzero = sum(1 for value in values if value > 0.0)
    total = sum(values)
    shape_ok = total > 0.0 and nonzero == 1
    emit(
        "WATER.SHARE",
        req=["REQ-0018"],
        detail={"shape_ok": bool(shape_ok), "nonzero": nonzero, "total": total},
    )


PROVE = {
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water_pack:polygon_features": prove_polygon_features,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_query": prove_query,
    "geosite.water_pack:linear_water_by_sector": prove_linear_sector,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_ask": prove_ask,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_waterbody_links,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import json
import urllib.error

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import geo, water, water_pack
from geosite.dem import DemGrid
from geosite.water import Feature, MergedLine, WaterMetrics


def _metric(**overrides):
    data = {
        "id": "osm-scenario",
        "name": "Scenario Water",
        "kind": "river",
        "order": None,
        "nearest_m": 100.0,
        "in_mountain": "子",
        "out_mountain": "午",
        "bend": None,
        "bend_kind": None,
        "curvature_radius_m": None,
        "straight_at_site": False,
        "confluences": [],
        "water_mouth": None,
        "outflow_visible": None,
        "flow_dem_dir": None,
        "flow_osm_dir": None,
        "flow_agree": None,
        "flow_chosen": None,
        "flow_rule": None,
        "flow_confidence": None,
        "dem_slope_m_per_km": None,
        "dem_slope_snr": None,
        "dem_reason": None,
        "tidal": None,
        "tidal_source": None,
        "source": "openstreetmap",
    }
    data.update(overrides)
    return WaterMetrics(**data)


def _site(lat, lon):
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return epsg, np.array([x, y], dtype=float)


def _to_lonlat(epsg, site_xy, rel_points):
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out = []
    for x, y in rel_points:
        lon, lat = tr.transform(site_xy[0] + x, site_xy[1] + y)
        out.append((lon, lat))
    return out


def _closed_square_geometry():
    return [
        {"lon": 0.0, "lat": 0.0},
        {"lon": 0.01, "lat": 0.0},
        {"lon": 0.01, "lat": 0.01},
        {"lon": 0.0, "lat": 0.01},
        {"lon": 0.0, "lat": 0.0},
    ]


def test_scenario_to_objects_fields():
    metric = _metric(
        name="Scenario Outgoing",
        bend="inner",
        bend_kind="loop",
        confluences=[
            {
                "with": "Scenario Partner",
                "dist_m": 123.0,
                "mountain": "子",
                "kind": "canal_junction",
            }
        ],
        water_mouth={
            "mountain": "乙",
            "width_m": 1200.0,
            "left_hill_m": 80.0,
            "right_hill_m": 90.0,
            "width_capped": False,
            "capped_sides": 0,
            "enclosure": 0.14,
            "closure_index": 0.123,
            "closure_reason": None,
            "closure_confidence": "medium",
        },
        flow_chosen="downstream_toward_end",
        flow_rule=3,
        flow_confidence="high",
        dem_slope_m_per_km=-1.25,
        dem_slope_snr=4.5,
        dem_reason="no_dem_values",
    )
    water_pack.to_objects([metric])


def test_scenario_outflow_visibility_with_grid():
    lat, lon = 51.5, -0.1
    epsg, site_xy = _site(lat, lon)
    rel_points = [(float(x), 300.0) for x in np.linspace(-9000.0, 9000.0, 41)]
    coords = _to_lonlat(epsg, site_xy, rel_points)

    feature = MergedLine(
        key="osm-scenario-sight-river",
        name="Scenario Sight River",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="scenario-sight",
        tags={"waterway": "river"},
        geom="line",
    )

    n, resolution = 301, 100.0
    side = n * resolution
    left = float(site_xy[0]) - side / 2.0
    top = float(site_xy[1]) + side / 2.0
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(
        data,
        Affine(resolution, 0.0, left, 0.0, -resolution, top),
        f"EPSG:{epsg}",
        resolution,
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_scenario_circle_secant():
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_closed_line_not_polygon():
    coords = [
        (0.0, 0.0),
        (0.01, 0.0),
        (0.01, 0.01),
        (0.0, 0.01),
        (0.0, 0.0),
    ]
    feature = Feature(
        osm_id=9001,
        osm_type="way",
        name="Scenario Closed Line",
        kind="river",
        tags={"waterway": "river", "area": "no"},
        coords=coords,
        closed=True,
        geom="line",
    )
    water_pack.polygon_features([feature])


def test_scenario_osm_polygon_parsing_and_query():
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 9101,
                "tags": {"landuse": "reservoir"},
                "geometry": _closed_square_geometry(),
            },
            {
                "type": "way",
                "id": 9102,
                "tags": {"landuse": "basin"},
                "geometry": _closed_square_geometry(),
            },
            {
                "type": "way",
                "id": 9103,
                "tags": {"waterway": "riverbank"},
                "geometry": _closed_square_geometry(),
            },
            {
                "type": "way",
                "id": 9104,
                "tags": {"natural": "water", "water": "pond"},
                "geometry": _closed_square_geometry(),
            },
        ]
    }
    water.parse_features(payload)
    water._query(0.0, 0.0, 8000)


def test_scenario_linear_water_boundary():
    lat, lon = 0.0, 0.0
    epsg, site_xy = _site(lat, lon)
    coords = _to_lonlat(epsg, site_xy, [(1500.0, 0.0), (3500.0, 0.0)])
    feature = Feature(
        osm_id=9201,
        osm_type="way",
        name="Scenario Linear Cross",
        kind="river",
        tags={"waterway": "river"},
        coords=coords,
        closed=False,
        geom="line",
    )
    water_pack.linear_water_by_sector(
        [feature],
        epsg=epsg,
        site_xy=site_xy,
        ring_m=(500.0, 2000.0),
    )


def test_scenario_confluence_far_from_site():
    lat, lon = 0.0, 0.0
    epsg, site_xy = _site(lat, lon)
    main_coords = _to_lonlat(epsg, site_xy, [(4000.0, 0.0), (6000.0, 0.0)])
    trib_coords = _to_lonlat(epsg, site_xy, [(5000.0, -2000.0), (5000.0, 2000.0)])

    def way(osm_id, name, coords):
        return {
            "type": "way",
            "id": osm_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": [
                {"lon": lo, "lat": la} for la, lo in [(lat0, lon0) for lon0, lat0 in coords]
            ],
        }

    payload = {
        "elements": [
            way(9301, "Scenario Main", main_coords),
            way(9302, "Scenario Trib", trib_coords),
        ]
    }
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )


def test_scenario_ask_partial_empty(monkeypatch):
    class Response:
        def __init__(self, payload):
            self._body = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(request, timeout=None):
        url = getattr(request, "full_url", str(request))
        if "mail.ru" in url or "overpass-api.de" in url:
            raise urllib.error.URLError("scenario mirror failure")
        return Response({"elements": []})

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *args: None)

    try:
        water._ask("SCENARIO_PARTIAL_EMPTY", retries=1)
    except RuntimeError:
        pass


def test_scenario_sector_water_share_one_pond():
    lat, lon = 0.0, 0.0
    epsg, site_xy = _site(lat, lon)
    ring = [
        (900.0, -100.0),
        (1100.0, -100.0),
        (1100.0, 100.0),
        (900.0, 100.0),
        (900.0, -100.0),
    ]
    coords = _to_lonlat(epsg, site_xy, ring)
    feature = Feature(
        osm_id=9401,
        osm_type="way",
        name="Scenario Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=coords,
        closed=True,
        geom="area",
    )
    water_pack.sector_water_share(
        [feature],
        epsg=epsg,
        site_xy=site_xy,
        ring_m=(500.0, 2000.0),
    )
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "to_objects собирает записи confluences как {with, dist_m, mountain} и выбрасывает измеренный kind слияния, хотя пользовательское поле должно содержать тип слияния.",
  "REQ-0002#C1": "to_objects не передаёт bend_kind в WaterObject, поэтому различие loop/bend/straight не попадает в пользовательский объект.",
  "REQ-0003#C1": "to_objects не передаёт dem_slope_m_per_km, dem_slope_snr и dem_reason, поэтому доказательство выбора течения по рельефу теряется.",
  "REQ-0006#C1": "measure_feature передаёт в _line_of_sight начало в координатах (0,0), хотя DEM и точка выхода заданы в абсолютных координатах UTM; точка (0,0) вне сетки, и outflow_visible становится null.",
  "REQ-0007#C1": "_crossings_with_circle пропускает отрезок, если оба его конца вне круга, даже когда отрезок проходит сквозь круг по хорде; получается 0 пересечений вместо 2.",
  "REQ-0008#C1": "polygon_features проверяет только замкнутость координат и не проверяет geom == \"area\", поэтому замкнутая линия русла с geom=line ошибочно считается полигоном воды.",
  "REQ-0009#C1": "_query не содержит фильтров по landuse=reservoir или landuse=basin, поэтому обещанные площадные водоёмы этого вида вообще не запрашиваются у Overpass.",
  "REQ-0009#C2": "_kind_of возвращает other для замкнутого landuse=reservoir/basin без natural=water, и parse_features отбрасывает такие площадные объекты.",
  "REQ-0009#C3": "_kind_of возвращает other для замкнутого waterway=riverbank без natural=water, и parse_features отбрасывает такой площадной объект, хотя _geom_of считает riverbank площадью.",
  "REQ-0010#C1": "linear_water_by_sector относит весь отрезок к кольцу и сектору по его середине; отрезок, пересекающий границу кольца, либо целиком теряется, либо целиком учитывается не в том кольце.",
  "REQ-0011#C1": "measure_water ищет слияния только среди линий, подошедших ближе 3000 м к участку, хотя find_confluences вызывается с радиусом 8000 м; слияния на расстоянии 3–8 км теряются.",
  "REQ-0015#C1": "_ask возвращает пустой ответ, полученный хотя бы от одного зеркала, даже если остальные зеркала завершились ошибкой; пустой ответ не подтверждён всеми зеркалами."
}
>>>
