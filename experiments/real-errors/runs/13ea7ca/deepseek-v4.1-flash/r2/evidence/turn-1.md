<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 44848, "completion_tokens": 59149, "total_tokens": 103997, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 49977}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0422166, "allowance": 0.02532996, "tokens": {"input": 44848, "output": 59149, "reasoning": 49977, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Доля воды считается по замкнутым водоёмам OSM, включая water=*, natural=water, landuse=reservoir и landuse=basin; выборка Overpass должна запрашивать такие полигоны.",
    "source": "docs/calc/water_share.md, раздел «Как считается теперь», п. 1",
    "claims": [
      {
        "id": "C1",
        "text": "Запрос Overpass, построенный для точки, содержит фильтры для landuse=reservoir и landuse=basin.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_reservoir": true,
              "detail.has_basin": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "clip_near сохраняет куски ломаной, попадающие в круг, даже если оба конца отрезка лежат вне круга, а сам отрезок проходит через него; граница круга должна сохраняться точкой пересечения.",
    "source": "src/geosite/water.py, docstring clip_near; README.md, раздел «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Для отрезка, проходящего через центр круга с обоими концами снаружи, clip_near возвращает непустой кусок внутри круга.",
        "expect": [
          {
            "match": {
              "event": "CLIP.DONE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLIP.DONE",
              "detail.missing": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "_crossings_with_circle возвращает все точки пересечения ломаной с окружностью, включая два пересечения отрезка, оба конца которого лежат вне окружности, а отрезок проходит через неё.",
    "source": "src/geosite/water.py, docstring _crossings_with_circle; README.md, поля 來水 / 去水 и водные врата",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок с концами снаружи радиуса и проходящий внутри круга даёт два пересечения, а не ноль.",
        "expect": [
          {
            "match": {
              "event": "CIRCLE.CROSS"
            },
            "min": 1
          },
          {
            "none": {
              "event": "CIRCLE.CROSS",
              "detail.missing": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Слияния водотоков ищутся по всем кускам русла внутри радиуса: пересечение на более коротком из нескольких попавших в круг кусков той же линии не должно теряться.",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Слияния»; src/geosite/water.py, docstring find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Если пересечение с другим водотоком лежит внутри круга на коротком куске линии A, результат find_confluences для линии A содержит хотя бы одно слияние.",
        "expect": [
          {
            "match": {
              "event": "CONFLUENCE.LINE",
              "detail.uid": "A",
              "detail.count": {
                "gte": 1
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Видимость ухода воды считается прямой видимостью по рельефу из точки участка с глазом 2 м; на плоском DEM, покрывающем участок и точку выхода, видимость должна быть истинной, а не отсутствующей.",
    "source": "README.md, строка «Видимость ухода воды»; src/geosite/water.py, docstring _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Для водотока FlatTest на плоском DEM с рассчитанными водными вратами outflow_visible равен true.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "FlatTest",
              "detail.has_mouth": true,
              "detail.outflow_state": "true"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Если в cli._measure_water передан готовый ответ Overpass (payload), метрики воды должны считаться по этому ответу, без подмены другой загрузкой; офлайн-пересборка по --osm-file должна использовать именно файл.",
    "source": "src/geosite/cli.py, docstring _measure_water; README.md, раздел «Тесты», пример с --offline --osm-file",
    "claims": [
      {
        "id": "C1",
        "text": "При payload, содержащем водоток PROBE-RIVER, результат _measure_water содержит воду с именем PROBE-RIVER.",
        "expect": [
          {
            "match": {
              "event": "CLI.MEASURE_WATER",
              "detail.probe_payload": true,
              "detail.probe_result": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата считаются по формуле документации: V-долина даёт высокий closure_index, плоская котловина при двух упёршихся сторонах даёт closure_index = null и closure_reason = flat_valley, а closure_confidence следует правилам low/high/medium и всегда присутствует рядом с enclosure/closure_index.",
    "source": "docs/calc/water_mouth.md; docs/calc/invariants.md, I-10",
    "claims": [
      {
        "id": "C1",
        "text": "На V-долине со склонами 30° обе стороны находят борт в пределах 3 км, width_capped=false, closure_index не меньше 0.7.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.present": true,
              "detail.capped_sides": 0,
              "detail.width_capped": false,
              "detail.closure_high": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "На плоской поверхности оба борта упираются в предел: capped_sides=2, width_capped=true, closure_index=null, причина flat_valley, уверенность low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.present": true,
              "detail.capped_sides": 2,
              "detail.width_capped": true,
              "detail.closure_is_null": true,
              "detail.reason": "flat_valley",
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Для любого результата с enclosure или closure_index уверенность присутствует и соответствует правилу low/high/medium.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.present": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.conf_missing": true
            }
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.conf_mismatch": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Скрытая вода распознаётся по tunnel=culvert, covered=yes/culvert и location=underground; труба является свойством всей линии: при hidden_share ≥ 0.8 водоток получает kind=culvert и visible=false, а при малой доле тоннеля остаётся видимой рекой.",
    "source": "README.md, строка «Скрытая вода»; src/geosite/water.py, is_hidden и measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "is_hidden возвращает true для tunnel=culvert, covered=yes и location=underground и false для обычного waterway=river.",
        "expect": [
          {
            "match": {
              "event": "IS_HIDDEN",
              "detail.tunnel": "culvert",
              "detail.result": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "IS_HIDDEN",
              "detail.covered": "yes",
              "detail.result": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "IS_HIDDEN",
              "detail.location": "underground",
              "detail.result": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "IS_HIDDEN",
              "detail.waterway": "river",
              "detail.result": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share ≥ 0.8 получает kind=culvert и visible=false, а линия с hidden_share 0.1 остаётся kind=river и visible=true.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "Buried",
              "detail.kind": "culvert",
              "detail.visible": 0
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "Mixed",
              "detail.kind": "river",
              "detail.visible": 1
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Куски одной реки склеиваются по нормализованному имени (включая варианты River X / The X), тип берётся по старшему рангу, куски получают уникальные uid, теги для приливности берутся у куска, ближайшего к участку, а hidden_share считается по длине скрытых кусков.",
    "source": "README.md, раздел «Вода» и «Скрытая вода»; src/geosite/water.py, merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Куски River Loddon и The Loddon склеиваются в одну линию из двух ways.",
        "expect": [
          {
            "match": {
              "event": "MERGE.LINE",
              "detail.name": "River Loddon",
              "detail.ways": 2
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "У реки Волга тип остаётся river, даже если самый длинный кусок размечен как stream.",
        "expect": [
          {
            "match": {
              "event": "MERGE.LINE",
              "detail.name": "Волга",
              "detail.kind": "river"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "В пределах одного результата merge_by_name все uid различны.",
        "expect": [
          {
            "match": {
              "event": "MERGE.SUMMARY"
            },
            "min": 1
          },
          {
            "none": {
              "event": "MERGE.SUMMARY",
              "detail.duplicate_uid": true
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Для линии T тег tidal=yes берётся у куска, ближайшего к участку.",
        "expect": [
          {
            "match": {
              "event": "MERGE.LINE",
              "detail.name": "T",
              "detail.tidal": "yes"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C5",
        "text": "Для склейки Culverted Brook доля скрытой длины hidden_share не меньше 0.8.",
        "expect": [
          {
            "match": {
              "event": "MERGE.LINE",
              "detail.name": "Culverted Brook",
              "detail.hidden_share": {
                "gte": 0.8
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Петля русла определяется только при выполнении всех условий: отношение длины к разрыву не меньше 3, поворот не меньше 180° и площадь кольца не меньше 0.05·gap²; положение участка относительно петли пишется отдельно как inside / outside_convex / outside_concave; на прямой петли нет.",
    "source": "README.md, строка «Петля или изгиб» и «Излучина»; src/geosite/water.py, _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Ни один результат с is_loop=true не нарушает пороги ratio ≥ 3, turn ≥ 180°, area_k ≥ 0.05.",
        "expect": [
          {
            "match": {
              "event": "LOOP.DONE",
              "detail.found": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "LOOP.DONE",
              "detail.loop_mismatch": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "U-образное русло распознаётся как петля с ratio не меньше 3.",
        "expect": [
          {
            "match": {
              "event": "LOOP.DONE",
              "detail.found": true,
              "detail.is_loop": true,
              "detail.ratio": {
                "gte": 3
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "На прямой линии петля не находится.",
        "expect": [
          {
            "match": {
              "event": "LOOP.DONE",
              "detail.found": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Для одной и той же петли положение участка различает inside и outside.",
        "expect": [
          {
            "match": {
              "event": "LOOP.DONE",
              "detail.is_loop": true,
              "detail.inside": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "LOOP.DONE",
              "detail.is_loop": true,
              "detail.outside": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Для приливного водотока направление течения выбирается по OSM (правило 2), а рядом с flow_chosen всегда присутствует flow_confidence; для приливного тега уверенность medium.",
    "source": "README.md, строка «Направление течения»; docs/calc/invariants.md, I-10",
    "claims": [
      {
        "id": "C1",
        "text": "Приливный водоток с тегом tidal=yes получает flow_rule=2 и flow_confidence=medium.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "Т",
              "detail.tidal": 1,
              "detail.flow_rule": 2,
              "detail.flow_confidence": "medium"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если flow_chosen не пуст, flow_confidence тоже не пуст.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.flow_conf_missing": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Список слияний на водоток ограничен max_per_line (по умолчанию 5) и отсортирован по расстоянию от участка.",
    "source": "src/geosite/water.py, docstring find_confluences; tests/test_water.py, test_confluence_cap_per_line",
    "claims": [
      {
        "id": "C1",
        "text": "Ни один водоток не получает больше max_per_line слияний, и расстояния в списке не убывают.",
        "expect": [
          {
            "match": {
              "event": "CONFLUENCE.LINE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "CONFLUENCE.LINE",
              "detail.exceeds_cap": true
            }
          },
          {
            "none": {
              "event": "CONFLUENCE.LINE",
              "detail.unsorted": true
            }
          }
        ]
      }
    ]
  }
}
<<<FILE provers.py
from __future__ import annotations

import math

import numpy as np

from probe import emit


def _hypot(x, y):
    return float(math.hypot(float(x), float(y)))


def _segment_min_distance_to_origin(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = b - a
    den = float(np.dot(d, d))
    if den < 1e-12:
        return float(np.hypot(a[0], a[1]))
    t = float(np.clip(-np.dot(a, d) / den, 0.0, 1.0))
    p = a + t * d
    return float(np.hypot(p[0], p[1]))


def prove_query(args, result):
    q = result if isinstance(result, str) else str(result)
    emit(
        "WATER.QUERY",
        req=["REQ-0001"],
        detail={
            "has_reservoir": "reservoir" in q,
            "has_basin": "basin" in q,
            "has_natural_water": ("natural" in q and "water" in q),
        },
    )


def prove_clip_near(args, result):
    pts = args.get("pts")
    limit = float(args.get("limit_m") or 0.0)
    expected_inside = False
    if pts is not None:
        arr = np.asarray(pts, dtype=float)
        if arr.ndim == 2 and len(arr) >= 2 and limit > 0.0:
            for a, b in zip(arr[:-1], arr[1:]):
                if _segment_min_distance_to_origin(a, b) < limit - 1e-6:
                    expected_inside = True
                    break
    got = len(result) if result is not None else 0
    emit(
        "CLIP.DONE",
        req=["REQ-0002"],
        detail={
            "expected_inside": bool(expected_inside),
            "got": int(got),
            "missing": bool(expected_inside and got == 0),
        },
    )


def prove_crossings(args, result):
    pts = args.get("pts")
    radius = float(args.get("radius") or 0.0)
    through_count = 0
    if pts is not None and radius > 0.0:
        arr = np.asarray(pts, dtype=float)
        if arr.ndim == 2 and len(arr) >= 2:
            for a, b in zip(arr[:-1], arr[1:]):
                da = float(np.hypot(a[0], a[1]))
                db = float(np.hypot(b[0], b[1]))
                if (
                    da > radius + 1e-6
                    and db > radius + 1e-6
                    and _segment_min_distance_to_origin(a, b) < radius - 1e-6
                ):
                    through_count += 1
    expected = 2 * through_count
    got = len(result) if result is not None else 0
    emit(
        "CIRCLE.CROSS",
        req=["REQ-0003"],
        detail={
            "expected": int(expected),
            "got": int(got),
            "missing": bool(expected > got),
        },
    )


def prove_confluences(args, result):
    if not isinstance(result, dict):
        return
    cap_raw = args.get("max_per_line", 5)
    cap = 5 if cap_raw is None else int(cap_raw)
    for uid, items in result.items():
        entries = list(items or [])
        distances = []
        for item in entries:
            try:
                distances.append(float(item.get("dist_m")))
            except Exception:
                distances.append(float("inf"))
        sorted_ok = all(
            distances[i] <= distances[i + 1] + 1e-9
            for i in range(max(0, len(distances) - 1))
        )
        emit(
            "CONFLUENCE.LINE",
            req=["REQ-0004", "REQ-0012"],
            detail={
                "uid": str(uid),
                "count": int(len(entries)),
                "exceeds_cap": bool(len(entries) > cap),
                "unsorted": bool(not sorted_ok),
            },
        )


def prove_measure_feature(args, result):
    feature = args.get("feature")
    if result is not None:
        name = getattr(result, "name", None) or getattr(feature, "name", None) or ""
        kind = getattr(result, "kind", None) or ""
        visible = getattr(result, "visible", None)
        outflow = getattr(result, "outflow_visible", None)
        hidden_share = getattr(result, "hidden_share", None)
        tidal = getattr(result, "tidal", None)
        flow_rule = getattr(result, "flow_rule", None)
        flow_confidence = getattr(result, "flow_confidence", None)
        flow_chosen = getattr(result, "flow_chosen", None)
        has_mouth = getattr(result, "water_mouth", None) is not None
    else:
        name = getattr(feature, "name", None) or ""
        kind = ""
        visible = None
        outflow = None
        hidden_share = None
        tidal = None
        flow_rule = None
        flow_confidence = None
        flow_chosen = None
        has_mouth = False

    if outflow is None:
        outflow_state = "none"
    elif outflow:
        outflow_state = "true"
    else:
        outflow_state = "false"

    if visible is None:
        visible_code = -1
    elif visible:
        visible_code = 1
    else:
        visible_code = 0

    if tidal is True:
        tidal_code = 1
    elif tidal is False:
        tidal_code = 0
    else:
        tidal_code = -1

    try:
        hidden_share_value = -1.0 if hidden_share is None else float(hidden_share)
    except Exception:
        hidden_share_value = -1.0

    emit(
        "WATER.FEATURE",
        req=["REQ-0005", "REQ-0008", "REQ-0011"],
        detail={
            "name": str(name),
            "kind": str(kind),
            "visible": int(visible_code),
            "hidden_share": hidden_share_value,
            "outflow_state": outflow_state,
            "has_mouth": bool(has_mouth),
            "grid_present": bool(args.get("grid") is not None),
            "tidal": int(tidal_code),
            "flow_rule": -1 if flow_rule is None else int(flow_rule),
            "flow_confidence": "" if flow_confidence is None else str(flow_confidence),
            "flow_conf_missing": bool(
                flow_chosen is not None and flow_confidence is None
            ),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit(
            "WATER.MOUTH",
            req=["REQ-0007"],
            detail={
                "present": False,
                "capped_sides": -1,
                "width_capped": False,
                "closure_is_null": False,
                "reason": "",
                "closure_high": False,
                "confidence": "",
                "conf_missing": False,
                "conf_mismatch": False,
            },
        )
        return

    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    confidence = result.get("closure_confidence")
    capped_sides = int(result.get("capped_sides") or 0)
    width_capped = bool(result.get("width_capped"))
    reason = result.get("closure_reason") or ""

    expected_conf = None
    if capped_sides > 0:
        expected_conf = "low"
    elif enclosure is not None:
        try:
            e = float(enclosure)
        except Exception:
            e = None
        if e is not None:
            if e < 0.05:
                expected_conf = "low"
            elif e >= 0.2:
                expected_conf = "high"
            else:
                expected_conf = "medium"

    conf_missing = bool(
        (closure is not None or enclosure is not None) and confidence is None
    )
    conf_mismatch = bool(
        expected_conf is not None and confidence != expected_conf
    )
    closure_high = False
    if closure is not None:
        try:
            closure_high = float(closure) >= 0.7
        except Exception:
            closure_high = False

    emit(
        "WATER.MOUTH",
        req=["REQ-0007"],
        detail={
            "present": True,
            "capped_sides": int(capped_sides),
            "width_capped": bool(width_capped),
            "closure_is_null": bool(closure is None),
            "reason": str(reason),
            "closure_high": bool(closure_high),
            "confidence": "" if confidence is None else str(confidence),
            "conf_missing": bool(conf_missing),
            "conf_mismatch": bool(conf_mismatch),
        },
    )


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        emit(
            "LOOP.DONE",
            req=["REQ-0010"],
            detail={
                "found": False,
                "is_loop": False,
                "ratio": 0.0,
                "turn": 0.0,
                "area_k": 0.0,
                "loop_mismatch": False,
                "inside": False,
                "outside": False,
            },
        )
        return

    ratio = float(result.get("ratio") or 0.0)
    turn = float(result.get("turn_deg") or 0.0)
    area_k = float(result.get("area_k") or 0.0)
    is_loop = bool(result.get("is_loop"))
    position = str(result.get("site_position") or "")

    threshold_ok = bool(
        ratio >= 3.0 - 1e-9
        and turn >= 180.0 - 1e-6
        and area_k >= 0.05 - 1e-9
    )
    loop_mismatch = bool(is_loop and not threshold_ok)

    emit(
        "LOOP.DONE",
        req=["REQ-0010"],
        detail={
            "found": True,
            "is_loop": bool(is_loop),
            "ratio": float(ratio),
            "turn": float(turn),
            "area_k": float(area_k),
            "loop_mismatch": bool(loop_mismatch),
            "inside": bool(position == "inside"),
            "outside": bool(position.startswith("outside")),
        },
    )


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    emit(
        "IS_HIDDEN",
        req=["REQ-0008"],
        detail={
            "tunnel": str(tags.get("tunnel", "")),
            "covered": str(tags.get("covered", "")),
            "location": str(tags.get("location", "")),
            "waterway": str(tags.get("waterway", "")),
            "result": bool(result),
        },
    )


def prove_merge(args, result):
    lines = list(result or [])
    uids = []
    for line in lines:
        name = getattr(line, "name", None) or ""
        ways = int(getattr(line, "ways", 0) or 0)
        kind = getattr(line, "kind", None) or ""
        hidden_share = getattr(line, "hidden_share", None)
        try:
            hidden_share_value = (
                -1.0 if hidden_share is None else float(hidden_share)
            )
        except Exception:
            hidden_share_value = -1.0
        tags = getattr(line, "tags", None) or {}
        tidal = str(tags.get("tidal", ""))
        uid = getattr(line, "uid", None) or ""
        uids.append(str(uid))
        emit(
            "MERGE.LINE",
            req=["REQ-0009", "REQ-0008"],
            detail={
                "name": str(name),
                "ways": int(ways),
                "kind": str(kind),
                "hidden_share": hidden_share_value,
                "tidal": tidal,
                "uid": str(uid),
            },
        )
    emit(
        "MERGE.SUMMARY",
        req=["REQ-0009"],
        detail={
            "lines": int(len(lines)),
            "duplicate_uid": bool(len(set(uids)) < len(uids)),
        },
    )


def prove_cli_measure_water(args, result):
    payload = args.get("payload")
    has_probe_payload = False
    if isinstance(payload, dict):
        for element in payload.get("elements", []) or []:
            if not isinstance(element, dict):
                continue
            tags = element.get("tags") or {}
            if tags.get("name") == "PROBE-RIVER":
                has_probe_payload = True
                break

    result_names = []
    if isinstance(result, dict):
        for obj in result.get("water", []) or []:
            name = getattr(obj, "name", None)
            if name is None and isinstance(obj, dict):
                name = obj.get("name")
            if name is not None:
                result_names.append(str(name))

    emit(
        "CLI.MEASURE_WATER",
        req=["REQ-0006"],
        detail={
            "probe_payload": bool(has_probe_payload),
            "probe_result": bool("PROBE-RIVER" in result_names),
        },
    )


PROVE = {
    "geosite.water:_query": prove_query,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.cli:_measure_water": prove_cli_measure_water,
}
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, water
from geosite.dem import DemGrid


def _utm_site(lat: float, lon: float, epsg: int = 32630):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat), dtype=float)


def _to_lonlat(points_xy, site_xy, epsg: int = 32630):
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    arr = np.asarray(points_xy, dtype=float) + np.asarray(site_xy, dtype=float)
    lons, lats = inv.transform(arr[:, 0], arr[:, 1])
    return [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]


def test_probe_water_query_contains_closed_polygons():
    water._query(51.5, -0.1, 8000)


def test_probe_clip_near_long_crossing_segment():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    water.clip_near(pts, 12000.0)


def test_probe_circle_crossings_long_crossing_segment():
    pts = np.array([[-10000.0, 0.0], [10000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 8000.0)


def test_probe_confluence_on_shorter_clipped_piece():
    lat0, lon0 = 51.5, -0.1
    epsg = 32630
    site_xy = _utm_site(lat0, lon0, epsg)

    a_local = [
        (-10000.0, 0.0),
        (0.0, 0.0),
        (9000.0, 6000.0),
        (9000.0, 4500.0),
        (7000.0, 3500.0),
        (9000.0, 2500.0),
    ]
    b_local = [(6500.0, 3500.0), (7500.0, 3500.0)]

    a_coords = _to_lonlat(a_local, site_xy, epsg)
    b_coords = _to_lonlat(b_local, site_xy, epsg)

    a = water.Feature(1, "way", "A", "river", {"waterway": "river"}, a_coords, False)
    b = water.Feature(2, "way", "B", "river", {"waterway": "river"}, b_coords, False)
    a.key = "A"
    a.uid = "A"
    b.key = "B"
    b.uid = "B"

    water.find_confluences(
        [a, b],
        site_xy=site_xy,
        epsg=epsg,
        radius_m=8000,
        clip_m=8000,
    )


def test_probe_outflow_visibility_from_site():
    lat0, lon0 = 51.5, -0.1
    epsg = 32630
    site_xy = _utm_site(lat0, lon0, epsg)

    n = 401
    res = 50.0
    half = n * res / 2.0
    transform = Affine(res, 0.0, site_xy[0] - half, 0.0, -res, site_xy[1] + half)
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        transform,
        f"EPSG:{epsg}",
        res,
    )

    coords = _to_lonlat(
        [(-9000.0, 0.0), (0.0, 0.0), (9000.0, 0.0)],
        site_xy,
        epsg,
    )
    feature = water.Feature(
        999,
        "way",
        "FlatTest",
        "river",
        {"waterway": "river"},
        coords,
        False,
    )
    feature.key = "probe-flat"
    feature.uid = "probe-flat"
    feature.hidden = False
    feature.hidden_share = 0.0

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat0,
        lon=lon0,
        epsg=epsg,
        grid=grid,
    )


def test_probe_cli_measure_water_uses_payload():
    class _Resolved:
        lat = 51.5138
        lon = -0.0984
        precision = "district"

    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)

    payload = {
        "version": 0.6,
        "elements": [
            {
                "type": "way",
                "id": 999999,
                "tags": {"waterway": "river", "name": "PROBE-RIVER"},
                "geometry": [
                    {"lon": -0.0984, "lat": 51.5138},
                    {"lon": -0.0900, "lat": 51.5138},
                ],
            }
        ],
    }
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(_Resolved(), measured, epsg, payload=payload)
<<<FILE bugs.json
{
  "REQ-0001#C1": "geosite.water._query не запрашивает landuse=reservoir и landuse=basin (а также отдельные water=*), поэтому такие замкнутые водоёмы не попадают в расчёт доли воды, хотя обещаны в docs/calc/water_share.md.",
  "REQ-0002#C1": "clip_near не проверяет пересечение с кругом у отрезка, оба конца которого снаружи: отрезок, проходящий через круг, молча отбрасывается и возвращает пустой список.",
  "REQ-0003#C1": "_crossings_with_circle пропускает отрезок, у которого оба конца вне радиуса, даже если он проходит через круг: вместо двух точек пересечения возвращается ноль.",
  "REQ-0004#C1": "find_confluences при разрезании линии на несколько кусков внутри окна оставляет только самый длинный кусок (max(pieces, key=len)), поэтому слияние на другом куске той же линии внутри радиуса теряется.",
  "REQ-0005#C1": "measure_feature вызывает _line_of_sight с началом в (0,0) вместо координат участка site_xy, тогда как точка выхода задана в абсолютных UTM-координатах; на валидном DEM это даёт None вместо видимости из точки участка.",
  "REQ-0006#C1": "cli._measure_water при переданном payload вызывает water.measure_water без payload=payload, поэтому метрики воды берутся не из --osm-file, а из обычной загрузки/кеша; переданный payload используется только для water_share."
}
>>>
