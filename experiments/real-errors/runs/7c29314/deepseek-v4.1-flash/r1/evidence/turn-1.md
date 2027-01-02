<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 41172, "completion_tokens": 65989, "total_tokens": 107161, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 56831}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0457692, "allowance": 0.02746152, "tokens": {"input": 41172, "output": 65989, "reasoning": 56831, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Куски одного водотока из OSM, подряд идущие по имени и разделённые разрывом не больше 150 м, склеиваются в одну линию независимо от того, к какому концу уже собранной линии примыкает следующий кусок.",
    "source": "README.md, раздел «Вода»; geosite.water.merge_by_name (docstring)",
    "claims": [
      {
        "id": "C1",
        "text": "Кусок, примыкающий к началу самого длинного куска с нулевым разрывом, должен дать одну линию, а не две.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.has_prepend": true,
              "detail.output_count": 1
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Два близких куска одной реки при склейке дают одну линию, в которой учтены оба куска (ways ≥ 2).",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.input_count": 2,
              "detail.output_count": 1,
              "detail.max_output_ways": {"gte": 2}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Одна река сворачивается в одну запись по нормализованному имени и типу водотока; куски одного типа объединяются с подсчётом pieces, а разные типы не смешиваются.",
    "source": "geosite.water._one_entry_per_name (описание функции)",
    "claims": [
      {
        "id": "C1",
        "text": "Записи с одинаковым именем, но разными типами river и canal должны остаться двумя записями.",
        "expect": [
          {
            "match": {
              "event": "WATER.ONE_ENTRY",
              "detail.single_mixed_pair": true,
              "detail.output_count": 2
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Две записи одного имени и одного типа объединяются в одну с pieces = 2.",
        "expect": [
          {
            "match": {
              "event": "WATER.ONE_ENTRY",
              "detail.input_count": 2,
              "detail.all_same_name_same_kind": true,
              "detail.output_count": 1,
              "detail.max_pieces": 2
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Слияния измеряются для разных водотоков в пределах рабочего радиуса воды (8 км), а не только рядом с участком; пересечение водотока с самим собой слиянием не является.",
    "source": "README.md, таблица воды, строка «Слияния»; geosite.water.find_confluences и measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух кусков одного именованного водотока не должно давать записей слияния.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCES",
              "detail.selfriver_pair": true,
              "detail.total_entries": 0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Слияние на расстоянии 4 км от участка, внутри радиуса 8 км, должно попасть в confluences ближайшей реки.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE_WATER",
              "detail.has_fara": true,
              "detail.fara_confluences": {"gte": 1}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Пересечение двух разных водотоков даёт записи слияния для обеих линий.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCES",
              "detail.is_cross_ab": true,
              "detail.total_entries": {"gte": 2}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата измеряются профилем поперёк течения до 3 км в каждую сторону: при отсутствии подъёма на 20 м сторона упирается в предел 3 км; на плоскости обе стороны упёрлись, closure_index отсутствует с причиной flat_valley; в V-долине замкнутость высокая.",
    "source": "docs/calc/water_mouth.md; README.md, строка «Водные врата»",
    "claims": [
      {
        "id": "C1",
        "text": "На плоской сетке ширина равна 6000 м, обе стороны capped, closure_index null, причина flat_valley, уверенность low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.capped_sides": 2,
              "detail.width_m": 6000.0,
              "detail.width_capped": true,
              "detail.closure_index": {"eq": null},
              "detail.closure_reason": "flat_valley",
              "detail.closure_confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "V-образная долина с крутыми склонами даёт enclosure > 0.2, closure_index ≥ 0.7, high-уверенность и не упирается в предел.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.capped_sides": 0,
              "detail.width_m": {"lt": 200.0},
              "detail.width_capped": false,
              "detail.enclosure": {"gt": 0.2},
              "detail.closure_index": {"gte": 0.7},
              "detail.closure_confidence": "high"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Труба — свойство всей линии: при hidden_share ≥ 0.8 водоток имеет kind culvert и visible false; при коротком скрытом участке остаётся river и visible true; признак скрытости несовместим с visible true. Труба не получает правила течения.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода» и пример Лондона; geosite.water.measure_feature (комментарии)",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share ≥ 0.8 становится culvert, невидима и получает flow_rule 0.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.kind": "culvert",
              "detail.hidden_share_gte_08": true,
              "detail.visible": false,
              "detail.flow_rule": 0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с малой долей скрытого участка остаётся river и видима.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.kind": "river",
              "detail.hidden_share_below_08": true,
              "detail.visible": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Полностью скрытая линия с hidden=True и незаданной hidden_share всё равно не должна быть видимой.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "FlagBuried",
              "detail.kind": "culvert",
              "detail.visible": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Видимость ухода воды (outflow_visible) считается прямой видимостью по рельефу из точки участка с высотой глаза 2 м.",
    "source": "README.md, таблица воды, строка «Видимость ухода воды»; docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "На плоской сетке при наличии точки выхода из круга 8 км уход воды виден, то есть outflow_visible = true.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "SightRiver",
              "detail.has_mouth": true,
              "detail.outflow_visible": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Петля русла фиксируется только при отношении длины к разрыву ≥ 3, повороте ≥ 180° и площади кольца ≥ 0.05·gap²; положение участка пишется отдельно как inside/outside_convex/outside_concave; петля далеко от участка не берётся.",
    "source": "README.md, строка «Излучина»; geosite.water._detect_loop (docstring)",
    "claims": [
      {
        "id": "C1",
        "text": "Все обнаруженные петли удовлетворяют порогам отношения, поворота и площади, а site_position входит в допустимый набор.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.is_loop": true,
              "detail.ratio": {"gte": 3.0},
              "detail.turn_deg": {"gte": 180.0},
              "detail.area_k": {"gte": 0.05},
              "detail.site_position": {"in": ["inside", "outside_convex", "outside_concave"]}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.is_loop": true,
              "detail.ratio": {"lt": 3.0}
            }
          },
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.is_loop": true,
              "detail.turn_deg": {"lt": 180.0}
            }
          },
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.is_loop": true,
              "detail.area_k": {"lt": 0.05}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "При ограничении near_site_m = 3000 м петля в 40 км от участка не находится.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.near_site_m": 3000.0,
              "detail.found": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.near_site_m": 3000.0,
              "detail.found": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Нарезка склеенной линии окном вокруг участка сохраняет участки ломаной, попадающие в круг, используя исходные вершины и по одной наружной вершине с каждой стороны.",
    "source": "geosite.water.clip_runs_near (docstring); README.md, описание окна max(1.5·R, 12 км)",
    "claims": [
      {
        "id": "C1",
        "text": "Ломаная с единственной вершиной внутри окна, но с пересекающими круг соседними сегментами, должна дать хотя бы один диапазон.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP_RUNS",
              "detail.inside_vertex_count": 1,
              "detail.run_count": {"gte": 1}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если все вершины внутри окна, возвращается весь диапазон (0 … последняя вершина).",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP_RUNS",
              "detail.all_inside": true,
              "detail.whole_preserved": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Куски рек, полученные из отношений OSM, без собственного имени получают имя отношения и метку отношения.",
    "source": "README.md, раздел «Вода», абзац про отношения; geosite.water.relation_ways (docstring)",
    "claims": [
      {
        "id": "C1",
        "text": "Среди кусков из отношений не должно быть кусков с меткой _rel, но пустым именем.",
        "expect": [
          {
            "match": {
              "event": "WATER.RELATION_WAYS",
              "detail.with_rel_count": {"gte": 1},
              "detail.empty_name_count": 0
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.RELATION_WAYS",
              "detail.with_rel_count": {"gte": 1},
              "detail.empty_name_count": {"gt": 0}
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Для приливной реки, определённой по тегу OSM tidal, направление течения выбирается правилом 2 по OSM с уверенностью medium.",
    "source": "README.md, строка «Направление течения»; geosite.water.measure_feature (правила W4)",
    "claims": [
      {
        "id": "C1",
        "text": "Приливный кусок без явного тега направления получает flow_rule = 2, flow_confidence = medium и направление к концу линии.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "Т",
              "detail.tidal": true,
              "detail.flow_rule": 2,
              "detail.flow_confidence": "medium",
              "detail.flow_chosen": "downstream_toward_end"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Инвариант I-10: рядом с эвристиками flow_chosen и closure_index/enclosure всегда присутствует парная уверенность.",
    "source": "docs/calc/invariants.md, I-10",
    "claims": [
      {
        "id": "C1",
        "text": "Не должно быть измерения с заданным flow_chosen и отсутствующей flow_confidence.",
        "expect": [
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.flow_confidence_missing": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Не должно быть водных врат с enclosure или closure_index без closure_confidence.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.confidence_missing": true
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

from probe import emit


def _get(args, name, pos=0, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
        return default
    if isinstance(args, (list, tuple)) and pos is not None and 0 <= pos < len(args):
        return args[pos]
    return default


def _len(value):
    try:
        return len(value)
    except Exception:
        return 0


def prove_merge_by_name(args, result):
    features = _get(args, "features", 0, []) or []
    lines = result or []
    names = [getattr(f, "name", None) for f in features]
    has_prepend = any(n == "Prepend" for n in names)
    max_ways = 0
    for line in lines:
        try:
            max_ways = max(max_ways, int(getattr(line, "ways", 0) or 0))
        except Exception:
            pass
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "input_count": _len(features),
        "output_count": _len(lines),
        "has_prepend": bool(has_prepend),
        "max_output_ways": max_ways,
    })


def prove_one_entry_per_name(args, result):
    metrics = _get(args, "metrics", 0, []) or []
    out = result or []
    pairs = [(getattr(m, "name", None), getattr(m, "kind", None)) for m in metrics]
    names = [p[0] for p in pairs]
    kinds = [p[1] for p in pairs]

    all_same_name = bool(metrics) and len(set(names)) == 1
    all_same_kind = bool(metrics) and len(set(kinds)) == 1
    all_same_name_same_kind = all_same_name and all_same_kind

    same_name_diff_kind = False
    for name in set(names):
        if name is None:
            continue
        ks = {k for n, k in pairs if n == name}
        if len(ks) > 1:
            same_name_diff_kind = True
            break

    single_mixed_pair = (
        len(metrics) == 2
        and names[0] == names[1]
        and names[0] is not None
        and kinds[0] != kinds[1]
    )

    max_pieces = 0
    for m in out:
        try:
            max_pieces = max(max_pieces, int(getattr(m, "pieces", 1) or 1))
        except Exception:
            pass

    emit("WATER.ONE_ENTRY", req=["REQ-0002"], detail={
        "input_count": _len(metrics),
        "output_count": _len(out),
        "all_same_name_same_kind": bool(all_same_name_same_kind),
        "same_name_diff_kind": bool(same_name_diff_kind),
        "single_mixed_pair": bool(single_mixed_pair),
        "max_pieces": max_pieces,
    })


def prove_find_confluences(args, result):
    features = _get(args, "features", 0, []) or []
    names = [getattr(f, "name", None) for f in features]
    all_same_name = (
        len(names) >= 2
        and names[0] is not None
        and len(set(names)) == 1
    )
    total_entries = 0
    if isinstance(result, dict):
        for value in result.values():
            try:
                total_entries += len(value or [])
            except Exception:
                pass
    selfriver_pair = (
        len(names) == 2 and names[0] == "SelfRiver" and names[1] == "SelfRiver"
    )
    is_cross_ab = set(names) == {"CrossA", "CrossB"}
    emit("WATER.CONFLUENCES", req=["REQ-0003"], detail={
        "input_count": _len(features),
        "all_same_name": bool(all_same_name),
        "total_entries": int(total_entries),
        "selfriver_pair": bool(selfriver_pair),
        "is_cross_ab": bool(is_cross_ab),
    })


def prove_measure_water(args, result):
    metrics = result or []
    fara = None
    for m in metrics:
        if getattr(m, "name", None) == "FarA":
            fara = m
            break
    emit("WATER.MEASURE_WATER", req=["REQ-0003"], detail={
        "count": _len(metrics),
        "has_fara": bool(fara is not None),
        "fara_confluences": len(getattr(fara, "confluences", []) or []) if fara is not None else -1,
    })


def prove_water_mouth(args, result):
    r = result if isinstance(result, dict) else {}
    closure_index = r.get("closure_index")
    enclosure = r.get("enclosure")
    conf = r.get("closure_confidence")
    confidence_missing = (
        result is not None
        and (closure_index is not None or enclosure is not None)
        and not conf
    )
    emit("WATER.MOUTH", req=["REQ-0004", "REQ-0011"], detail={
        "present": bool(result is not None),
        "width_m": r.get("width_m"),
        "capped_sides": r.get("capped_sides"),
        "width_capped": r.get("width_capped"),
        "closure_index": closure_index,
        "closure_reason": r.get("closure_reason"),
        "closure_confidence": conf,
        "enclosure": enclosure,
        "left_hill_m": r.get("left_hill_m"),
        "right_hill_m": r.get("right_hill_m"),
        "confidence_missing": bool(confidence_missing),
    })


def prove_measure_feature(args, result):
    feature = _get(args, "feature", 0, None)
    r = result
    if r is not None:
        share = getattr(r, "hidden_share", None)
        kind = getattr(r, "kind", None)
        visible = getattr(r, "visible", None)
        flow_rule = getattr(r, "flow_rule", None)
        flow_conf = getattr(r, "flow_confidence", None)
        flow_chosen = getattr(r, "flow_chosen", None)
        tidal = getattr(r, "tidal", None)
        crossings = getattr(r, "crossings_2km", None)
        mouth = getattr(r, "water_mouth", None)
        outflow_visible = getattr(r, "outflow_visible", None)
        nearest_m = getattr(r, "nearest_m", None)
        name = getattr(r, "name", None) or getattr(feature, "name", None)
    else:
        share = getattr(feature, "hidden_share", None)
        kind = None
        visible = None
        flow_rule = None
        flow_conf = None
        flow_chosen = None
        tidal = None
        crossings = None
        mouth = None
        outflow_visible = None
        nearest_m = None
        name = getattr(feature, "name", None)

    hidden_flag = bool(getattr(feature, "hidden", False))
    share_missing = share is None
    share_gte = False
    share_below = False
    if share is not None:
        try:
            s = float(share)
            share_gte = s >= 0.8
            share_below = 0.0 < s < 0.8
        except Exception:
            pass

    flow_confidence_missing = flow_chosen is not None and not flow_conf

    emit("WATER.FEATURE", req=["REQ-0005", "REQ-0006", "REQ-0010", "REQ-0011"], detail={
        "present": bool(r is not None),
        "name": name,
        "kind": kind,
        "visible": visible,
        "hidden_share": None if share is None else float(share),
        "hidden_share_missing": bool(share_missing),
        "hidden_share_gte_08": bool(share_gte),
        "hidden_share_below_08": bool(share_below),
        "hidden_flag": hidden_flag,
        "flow_rule": flow_rule,
        "flow_confidence": flow_conf,
        "flow_chosen": flow_chosen,
        "flow_confidence_missing": bool(flow_confidence_missing),
        "tidal": tidal,
        "crossings_2km": crossings,
        "has_mouth": bool(mouth is not None),
        "outflow_visible": outflow_visible,
        "nearest_m": nearest_m,
    })


def prove_detect_loop(args, result):
    pts = _get(args, "pts", 0, None)
    near_site_m = _get(args, "near_site_m", None, 8000.0)
    try:
        near_site_m = float(near_site_m)
    except Exception:
        near_site_m = 8000.0

    if isinstance(result, dict):
        found = True
        is_loop = bool(result.get("is_loop"))
        ratio = result.get("ratio")
        turn_deg = result.get("turn_deg")
        area_k = result.get("area_k")
        site_position = result.get("site_position")
    else:
        found = False
        is_loop = False
        ratio = None
        turn_deg = None
        area_k = None
        site_position = None

    emit("WATER.LOOP", req=["REQ-0007"], detail={
        "found": bool(found),
        "is_loop": bool(is_loop),
        "ratio": ratio,
        "turn_deg": turn_deg,
        "area_k": area_k,
        "site_position": site_position,
        "point_count": _len(pts),
        "near_site_m": near_site_m,
    })


def prove_clip_runs_near(args, result):
    pts = _get(args, "pts", 0, None)
    limit_m = _get(args, "limit_m", 1, 0.0)
    try:
        limit = float(limit_m)
    except Exception:
        limit = 0.0

    n = _len(pts)
    inside_count = 0
    if pts is not None:
        try:
            for point in pts:
                x = float(point[0])
                y = float(point[1])
                if math.hypot(x, y) <= limit:
                    inside_count += 1
        except Exception:
            inside_count = 0

    runs = result or []
    run_count = _len(runs)
    whole = False
    if run_count == 1 and n > 0:
        try:
            whole = int(runs[0][0]) == 0 and int(runs[0][1]) == n - 1
        except Exception:
            whole = False

    emit("WATER.CLIP_RUNS", req=["REQ-0008"], detail={
        "point_count": n,
        "limit_m": limit,
        "inside_vertex_count": inside_count,
        "all_inside": bool(n > 0 and inside_count == n),
        "run_count": run_count,
        "whole_preserved": bool(whole),
    })


def prove_relation_ways(args, result):
    elements = result or []
    with_rel = 0
    empty_name = 0
    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if tags.get("_rel"):
            with_rel += 1
        if not str(tags.get("name") or "").strip():
            empty_name += 1
    emit("WATER.RELATION_WAYS", req=["REQ-0009"], detail={
        "result_count": _len(elements),
        "with_rel_count": with_rel,
        "empty_name_count": empty_name,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:relation_ways": prove_relation_ways,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid
from geosite.water import Feature, MergedLine, WaterMetrics


LAT = 51.5138
LON = -0.0984
EPSG = 32630

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_FROM_UTM = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
SITE_XY = np.array(_TO_UTM.transform(LON, LAT))


def _ll(dx: float, dy: float):
    lon, lat = _FROM_UTM.transform(SITE_XY[0] + dx, SITE_XY[1] + dy)
    return (lon, lat)


def _feature(name: str, coords_utm, kind: str = "river", osm_id: int = 1):
    coords = [_ll(float(x), float(y)) for x, y in coords_utm]
    feature = Feature(osm_id, "way", name, kind, {}, coords, False)
    feature.key = f"osm-{name}-{kind}-{osm_id}"
    return feature


def _metric(name: str, kind: str, nearest: float = 100.0):
    return WaterMetrics(
        id=f"osm-{name}-{kind}-{nearest}",
        name=name,
        kind=kind,
        order=None,
        nearest_m=float(nearest),
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen=None,
        flow_rule=None,
        flow_confidence=None,
        dem_slope_m_per_km=None,
        dem_slope_snr=None,
        dem_reason=None,
        tidal=None,
        tidal_source=None,
        source="osm",
        coords=[],
    )


def _geometry(points):
    out = []
    for dx, dy in points:
        lon, lat = _ll(float(dx), float(dy))
        out.append({"lon": lon, "lat": lat})
    return out


def test_merge_prepend_piece():
    long_coords = [(float(x), 0.0) for x in range(0, 501, 50)]
    short_coords = [(-50.0, 0.0), (0.0, 0.0)]
    long_piece = _feature("Prepend", long_coords, osm_id=1)
    short_piece = _feature("Prepend", short_coords, osm_id=2)
    water.merge_by_name([long_piece, short_piece])


def test_one_entry_per_name_keeps_kinds_apart():
    water._one_entry_per_name([
        _metric("Mixed", "river", 100.0),
        _metric("Mixed", "canal", 300.0),
    ])


def test_one_entry_per_name_merges_same_kind():
    water._one_entry_per_name([
        _metric("SameKind", "river", 100.0),
        _metric("SameKind", "river", 300.0),
    ])


def test_confluence_same_watercourse_ignored():
    first = _feature("SelfRiver", [(-500.0, 0.0), (500.0, 0.0)], osm_id=11)
    second = _feature("SelfRiver", [(0.0, -500.0), (0.0, 500.0)], osm_id=12)
    water.find_confluences([first, second], site_xy=SITE_XY, epsg=EPSG, radius_m=8000)


def test_confluence_different_watercourses_found():
    first = _feature("CrossA", [(-500.0, 0.0), (500.0, 0.0)], osm_id=21)
    second = _feature("CrossB", [(0.0, -500.0), (0.0, 500.0)], osm_id=22)
    water.find_confluences([first, second], site_xy=SITE_XY, epsg=EPSG, radius_m=8000)


def test_far_confluence_inside_water_radius():
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 2001,
                "tags": {"waterway": "river", "name": "FarA"},
                "geometry": _geometry([(-6000.0, 4000.0), (6000.0, 4000.0)]),
            },
            {
                "type": "way",
                "id": 2002,
                "tags": {"waterway": "river", "name": "FarB"},
                "geometry": _geometry([(0.0, 2000.0), (0.0, 6000.0)]),
            },
        ]
    }
    water.measure_water(
        LAT,
        LON,
        epsg=EPSG,
        grid=None,
        site_xy=SITE_XY,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


def test_line_of_sight_from_site_on_flat_grid():
    res = 100.0
    half = 12000.0
    n = int(2 * half / res) + 1
    data = np.full((n, n), 100.0, dtype="float32")
    transform = Affine(
        res, 0.0, float(SITE_XY[0] - half),
        0.0, -res, float(SITE_XY[1] + half),
    )
    grid = DemGrid(data, transform, f"EPSG:{EPSG}", res)

    coords = [
        _ll(-10000.0, 0.0),
        _ll(-5000.0, 0.0),
        _ll(0.0, 0.0),
        _ll(5000.0, 0.0),
        _ll(10000.0, 0.0),
    ]
    feature = Feature(3001, "way", "SightRiver", "river", {}, coords, False)
    feature.key = "osm-sightriver-river"
    water.measure_feature(
        feature,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
    )


def test_hidden_flag_without_share():
    coords = [_ll(float(dx), 0.0) for dx in range(0, 401, 50)]
    feature = MergedLine(
        key="osm-flagburied-river",
        name="FlagBuried",
        kind="river",
        coords=coords,
        ways=3,
        hidden=True,
        hidden_share=None,
        tags={"waterway": "river"},
    )
    water.measure_feature(
        feature,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=None,
    )


def test_clip_runs_single_inside_vertex():
    pts = np.array([[-20000.0, 0.0], [0.0, 0.0], [20000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


def test_mouth_bank_height_is_profile_maximum():
    n = 141
    res = 50.0
    xs = (np.arange(n, dtype=float) + 0.5) * res
    dist = np.abs(xs - 3525.0)
    row = np.where((dist >= 100.0) & (dist <= 200.0), 30.0, 0.0)
    data = np.tile(row, (n, 1)).astype("float32")
    grid = DemGrid(
        data,
        Affine(res, 0.0, 0.0, 0.0, -res, n * res),
        "EPSG:32630",
        res,
    )
    water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        np.array([3525.0, 3525.0]),
    )
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "merge_by_name пришивает следующий кусок только к хвосту текущей цепи и никогда не проверяет её начало; кусок, примыкающий к началу, остаётся отдельной линией.",
  "REQ-0002#C1": "_one_entry_per_name группирует только по нормализованному имени и игнорирует kind, хотя по описанию должен группировать по имени и типу; river и canal с одним именем сливаются в одну запись.",
  "REQ-0003#C1": "find_confluences не исключает пары кусков одного и того же именованного водотока, поэтому самопересечение или пересечение его кусков записывается как слияние, хотя слияние определено для разных водотоков.",
  "REQ-0003#C2": "measure_water перед вызовом find_confluences отбирает только линии с ближайшей точкой ближе 3000 м, хотя слияния ищутся в радиусе 8000 м; слияния между 3 и 8 км теряются.",
  "REQ-0005#C3": "measure_feature вычисляет visible только по hidden_share; при hidden=True и hidden_share=None линия получает kind=culvert, но остаётся visible=True.",
  "REQ-0006#C1": "measure_feature передаёт в _line_of_sight начальную точку np.zeros(2) вместо абсолютных координат участка site_xy, поэтому видимость считается из точки (0, 0) UTM; вне сетки результат становится None вместо измерения из участка.",
  "REQ-0008#C1": "clip_runs_near требует как минимум две вершины внутри круга (i - start >= 2) и отбрасывает участок с единственной внутренней вершиной, хотя соседние сегменты пересекают круг и линия должна быть сохранена."
}
>>>
