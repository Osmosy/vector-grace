<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 41172, "completion_tokens": 78577, "total_tokens": 119749, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 40960, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 68494, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04730088, "allowance": 0.02838053, "tokens": {"input": 212, "output": 78577, "reasoning": 68494, "cache_read": 40960, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Скрытая вода: теги culvert/covered/underground распознаются; измеренный водоток в трубе получает kind=culvert, не виден (visible=false) и не получает правила течения.",
    "source": "README.md → Вода, таблица «Скрытая вода»; src/geosite/water.py → is_hidden/measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Скрытые теги распознаются, а обычный waterway=river без скрытых тегов — нет.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.tunnel": "culvert", "detail.hidden": true}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.covered": "yes", "detail.hidden": true}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.location": "underground", "detail.hidden": true}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.probe": "HiddenNormal", "detail.hidden": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Водоток, скрытый на ≥80% длины, получает kind=culvert, visible=false и rule 0.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.kind": "culvert", "detail.visible": false, "detail.flow_rule": 0}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Водоток с kind=culvert не может одновременно иметь visible=true.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.kind": "culvert"}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.kind": "culvert", "detail.visible": true}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Куски одной реки в OSM склеиваются по ближайшим концам, если разрыв не больше max_gap_m; далёкие куски остаются отдельными линиями; тип берётся по старшему куску.",
    "source": "README.md → Вода (склейка ways); src/geosite/water.py → merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два соприкасающихся куска, второй продолжает хвост первого, дают одну линию из двух ways.",
        "expect": [
          {"match": {"event": "WATER.MERGE_GROUP", "detail.name": "ProbeJoin", "detail.lines_out": 1, "detail.out_ways": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Два соприкасающихся куска, второй примыкает к началу первого, тоже дают одну линию.",
        "expect": [
          {"match": {"event": "WATER.MERGE_GROUP", "detail.name": "ProbePrepend", "detail.lines_out": 1}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Куски с разрывом больше max_gap_m остаются отдельными линиями.",
        "expect": [
          {"match": {"event": "WATER.MERGE_GROUP", "detail.name": "ProbeSplit", "detail.lines_out": 2}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Если среди кусков есть river и stream, склеенная линия получает старший тип river.",
        "expect": [
          {"match": {"event": "WATER.MERGE_GROUP", "detail.name": "ProbeKind", "detail.lines_out": 1, "detail.out_kind": "river"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Пересечение ломаной с окружностью радиуса 2/8 км и попадание ломаной в окно радиуса сохраняются даже тогда, когда оба конца отрезка лежат вне окружности, а сам отрезок проходит через неё.",
    "source": "README.md → Вода (вход/выход из круга 2 км, выход из круга 8 км); src/geosite/water.py → _crossings_with_circle, clip_near",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок от (-10 км,0) до (10 км,0) пересекает круг радиуса 2 км в двух точках.",
        "expect": [
          {"match": {"event": "WATER.CIRCLE", "detail.probe": "ChordProbe", "detail.n_crossings": {"gte": 2}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отрезок от (-20 км,0) до (20 км,0) после обрезки окном 12 км даёт непустой кусок.",
        "expect": [
          {"match": {"event": "WATER.CLIP", "detail.probe": "ClipChordProbe", "detail.n_pieces": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата: ширина до подъёма на 20 м, максимум высоты борта по всему профилю, enclosure=mean(hills)/(width/2), closure_index=enclosure/(1+enclosure) в [0,1), оба упёршихся борта дают null/flat_valley, уверенность следует заданным правилам.",
    "source": "docs/calc/water_mouth.md; README.md → Вода, таблица «Водные врата»",
    "claims": [
      {
        "id": "C1",
        "text": "V-долина со склонами 30° даёт высокий closure_index и не помечена как упёршаяся в предел.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская поверхность даёт оба борта capped, ширину 6000 м, closure_index=null и причину flat_valley.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": null, "detail.closure_reason": "flat_valley", "detail.capped_sides": 2, "detail.width_capped": true, "detail.width_m": 6000}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Непустой closure_index всегда лежит в полуинтервале [0,1).",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"gte": 0.7}}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.out_of_range": true}}
        ]
      },
      {
        "id": "C4",
        "text": "closure_confidence равен low при упоре или enclosure<0.05, high при enclosure≥0.2, иначе medium.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.bad_confidence": false}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.bad_confidence": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Петля русла определяется только при ratio длины к разрыву ≥3, повороте ≥180° и площади кольца ≥0.05·gap²; прямая не считается петлёй; положение участка относительно петли пишется отдельно.",
    "source": "README.md → Вода, таблица «Петля или изгиб», «Излучина»; src/geosite/water.py → _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Найденная петля удовлетворяет всем трём порогам.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Флаг is_loop не выставляется, если хотя бы один из трёх порогов нарушен.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_none": false}, "min": 1},
          {"none": {"event": "WATER.LOOP", "detail.invalid_loop": true}}
        ]
      },
      {
        "id": "C3",
        "text": "Прямой участок не даёт петли.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_none": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Положение участка внутри петли и снаружи различается полем site_position.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.site_position": "inside"}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния разных водотоков находятся по пересечениям и общим узлам в пределах радиуса; на линию пишется не больше max_per_line ближайших слияний, список отсортирован по расстоянию.",
    "source": "README.md → Вода, таблица «Слияния»; src/geosite/water.py → find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Два пересекающихся у участка водотока дают запись слияния с расстоянием до 500 м.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE_EDGE", "detail.with_name": "ProbeConfB", "detail.dist_m": {"lte": 500}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если ломаная заходит в окно поиска двумя отдельными участками, слияние на любом из них сохраняется.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE_EDGE", "detail.with_name": "ProbeDropTrib", "detail.dist_m": {"lte": 8000}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Число слияний на одну линию не превышает max_per_line=5.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE_SUMMARY", "detail.max_per_key": {"gte": 1}}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCE_SUMMARY", "detail.max_per_key": {"gt": 5}}}
        ]
      },
      {
        "id": "C4",
        "text": "Слияния каждой линии отсортированы по неубыванию расстояния.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE_SUMMARY", "detail.unsorted": false}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCE_SUMMARY", "detail.unsorted": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния считаются для воды, попавшей в пакет в радиусе 8 км, а не только для воды ближе 3 км к участку.",
    "source": "README.md → Вода, таблица «Слияния»; src/geosite/water.py → measure_water(radius_m=8000)",
    "claims": [
      {
        "id": "C1",
        "text": "Водоток на расстоянии около 4–6 км, пересекающийся с другим в пределах 8 км, получает непустой список слияний.",
        "expect": [
          {"match": {"event": "WATER.MEASURE_METRIC", "detail.name": "ProbeFarConfA", "detail.confluences_len": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Направление течения выбирается с учётом явного направления OSM: oneway=-1 разворачивает течение относительно порядка точек; выбранное направление сопровождается уверенностью.",
    "source": "README.md → Вода, таблица «Направление течения»; src/geosite/water.py → measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "При oneway=-1 выбранное течение направлено к началу ломаной (downstream_toward_start).",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": "ProbeReverseOneway", "detail.flow_chosen": "downstream_toward_start"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если flow_chosen задан, рядом присутствует flow_confidence; правило 1 имеет уверенность.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.flow_rule": 1}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.confidence_missing": true}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Видимость ухода воды считается прямой видимостью по рельефу из точки участка с глазом 2 м; на ровной местности видимая точка выхода видна.",
    "source": "README.md → Вода, таблица «Видимость ухода воды»; src/geosite/water.py → _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На ровной местности при наличии водных врат outflow_visible=true, даже если мимо участка проходит искусственная помеха у начала координат.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": "ProbeVisibility", "detail.has_mouth": true, "detail.outflow_visible": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямой вызов _line_of_sight из корректной абсолютной точки участка к точке выхода на ровной сетке возвращает true.",
        "expect": [
          {"match": {"event": "WATER.LINE_OF_SIGHT", "detail.start_x": {"gt": 10000}, "detail.visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Пустой ответ Overpass принимается как факт только после того, как его дали все зеркала; ошибка остальных зеркал не позволяет вернуть пустоту.",
    "source": "src/geosite/water.py → _ask docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Если одно зеркало вернуло пустой ответ, а остальные недоступны, _ask не возвращает пустой результат.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.probe": "AskTestSeen"}, "min": 1},
          {"none": {"event": "WATER.ASK", "detail.probe": "AskEmptyProbe"}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Члены водных отношений OSM добавляются как ways; кусок без собственного имени получает имя отношения и ссылку на отношение; слишком далёкие члены не тянутся.",
    "source": "README.md → Вода (члены отношений); src/geosite/water.py → relation_ways",
    "claims": [
      {
        "id": "C1",
        "text": "Way без имени получает имя отношения «Тест» и _rel=99.",
        "expect": [
          {"match": {"event": "WATER.RELATION_WAY", "detail.id": 555, "detail.name": "Тест", "detail.rel": "99"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Ближний член остаётся, далёкий член id=2 отбрасывается.",
        "expect": [
          {"match": {"event": "WATER.RELATION_WAY", "detail.id": 1, "detail.name": "Тест"}, "min": 1},
          {"none": {"event": "WATER.RELATION_WAY", "detail.id": 2, "detail.name": "Тест"}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "site_between_branches сообщает true, когда рядом с участком есть две противоположные ветви русла, и false, когда ветвь только одна.",
    "source": "src/geosite/water.py → site_between_branches docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Две ветви по обе стороны от участка дают between_branches=true.",
        "expect": [
          {"match": {"event": "WATER.BETWEEN", "detail.between": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Одна ветвь с одной стороны даёт between_branches=false.",
        "expect": [
          {"match": {"event": "WATER.BETWEEN", "detail.between": false}, "min": 1}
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


def _get(args, name, pos=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            inner = args.get("args")
            if isinstance(inner, (list, tuple)) and len(inner) > pos:
                return inner[pos]
    elif isinstance(args, (list, tuple)) and pos is not None and len(args) > pos:
        return args[pos]
    return None


def prove_is_hidden(args, result):
    tags = _get(args, "tags", 0)
    if not isinstance(tags, dict):
        return
    probe = tags.get("_probe")
    interesting = bool(probe) or any(k in tags for k in ("tunnel", "covered", "location"))
    if not interesting:
        return
    detail = {"hidden": bool(result), "probe": probe}
    for key in ("tunnel", "covered", "location", "waterway"):
        if key in tags:
            detail[key] = tags[key]
    emit("WATER.HIDDEN", req=["REQ-0001", "REQ-0010"], detail=detail)


def prove_merge_by_name(args, result):
    features = _get(args, "features", 0) or []
    result = result or []
    names = sorted({
        str(getattr(f, "name", ""))
        for f in features
        if getattr(f, "name", None) and str(getattr(f, "name", "")).startswith("Probe")
    })
    for name in names:
        pieces_in = sum(1 for f in features if getattr(f, "name", None) == name)
        outs = [m for m in result if getattr(m, "name", None) == name]
        out_ways = sum(int(getattr(m, "ways", 0) or 0) for m in outs)
        out_kind = getattr(outs[0], "kind", None) if len(outs) == 1 else None
        emit("WATER.MERGE_GROUP", req=["REQ-0002"], detail={
            "name": name,
            "pieces_in": int(pieces_in),
            "lines_out": int(len(outs)),
            "out_ways": int(out_ways),
            "out_kind": out_kind,
        })


def prove_crossings_with_circle(args, result):
    pts = _get(args, "pts", 0)
    radius = _get(args, "radius", 1)
    if pts is None or radius is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        r = float(radius)
    except Exception:
        return
    if arr.ndim == 2 and len(arr) == 2 and abs(r - 2000.0) < 1e-6:
        if float(arr[0, 0]) < -9000.0 and float(arr[-1, 0]) > 9000.0:
            n = len(result) if result is not None else 0
            emit("WATER.CIRCLE", req=["REQ-0003"], detail={
                "probe": "ChordProbe",
                "n_crossings": int(n),
            })


def prove_clip_near(args, result):
    pts = _get(args, "pts", 0)
    limit = _get(args, "limit_m", 1)
    if pts is None or limit is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        lim = float(limit)
    except Exception:
        return
    if arr.ndim == 2 and len(arr) == 2 and abs(lim - 12000.0) < 1e-6:
        if float(arr[0, 0]) < -19000.0 and float(arr[-1, 0]) > 19000.0:
            emit("WATER.CLIP", req=["REQ-0003"], detail={
                "probe": "ClipChordProbe",
                "n_pieces": int(len(result or [])),
            })


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    ci = result.get("closure_index")
    enclosure = result.get("enclosure")
    capped = int(result.get("capped_sides") or 0)
    confidence = result.get("closure_confidence")

    out_of_range = bool(ci is not None and not (0.0 <= float(ci) < 1.0))
    if capped > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None and float(enclosure) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    bad_confidence = confidence != expected_conf

    emit("WATER.MOUTH", req=["REQ-0004"], detail={
        "closure_index": ci,
        "enclosure": enclosure,
        "width_m": result.get("width_m"),
        "width_capped": result.get("width_capped"),
        "capped_sides": capped,
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": confidence,
        "out_of_range": out_of_range,
        "bad_confidence": bad_confidence,
    })


def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0005"], detail={
            "is_none": True,
            "invalid_loop": False,
        })
        return
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area_k = result.get("area_k")
    invalid = bool(
        is_loop and (
            ratio is None or float(ratio) < 3.0
            or turn is None or float(turn) < 180.0
            or area_k is None or float(area_k) < 0.05
        )
    )
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "is_none": False,
        "is_loop": is_loop,
        "ratio": ratio,
        "turn_deg": turn,
        "area_k": area_k,
        "site_position": result.get("site_position"),
        "invalid_loop": invalid,
    })


def prove_site_between_branches(args, result):
    pts = _get(args, "pts", 0)
    if pts is None or not isinstance(result, dict):
        return
    try:
        n = len(np.asarray(pts))
    except Exception:
        return
    if n not in (41, 82):
        return
    emit("WATER.BETWEEN", req=["REQ-0012"], detail={
        "between": bool(result.get("between_branches")),
        "has_pair": result.get("pair_deg") is not None,
    })


def prove_find_confluences(args, result):
    if not isinstance(result, dict):
        return

    for key, items in result.items():
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            with_name = item.get("with")
            if "Probe" in str(key) or "Probe" in str(with_name):
                emit("WATER.CONFLUENCE_EDGE", req=["REQ-0006"], detail={
                    "line_key": str(key),
                    "with_name": str(with_name),
                    "dist_m": item.get("dist_m"),
                    "kind": item.get("kind"),
                })

    counts = []
    unsorted = False
    for items in result.values():
        if not isinstance(items, list):
            continue
        counts.append(len(items))
        ds = [item.get("dist_m") for item in items if isinstance(item, dict)]
        for a, b in zip(ds, ds[1:]):
            try:
                if float(a) > float(b):
                    unsorted = True
                    break
            except Exception:
                pass

    emit("WATER.CONFLUENCE_SUMMARY", req=["REQ-0006"], detail={
        "max_per_key": int(max(counts) if counts else 0),
        "total_edges": int(sum(counts)),
        "unsorted": bool(unsorted),
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    name = getattr(result, "name", None)
    kind = getattr(result, "kind", None)
    interesting = (kind == "culvert") or (name is not None and str(name).startswith("Probe"))
    if not interesting:
        return

    flow_chosen = getattr(result, "flow_chosen", None)
    flow_confidence = getattr(result, "flow_confidence", None)
    mouth = getattr(result, "water_mouth", None)
    emit("WATER.FEATURE", req=["REQ-0001", "REQ-0008", "REQ-0009"], detail={
        "name": name,
        "kind": kind,
        "visible": getattr(result, "visible", None),
        "hidden_share": getattr(result, "hidden_share", None),
        "flow_rule": getattr(result, "flow_rule", None),
        "flow_chosen": flow_chosen,
        "flow_confidence": flow_confidence,
        "confidence_missing": bool(flow_chosen is not None and not flow_confidence),
        "has_mouth": mouth is not None,
        "outflow_visible": getattr(result, "outflow_visible", None),
    })


def prove_measure_water(args, result):
    for metric in result or []:
        name = getattr(metric, "name", None)
        if not name or not str(name).startswith("Probe"):
            continue
        confs = getattr(metric, "confluences", None) or []
        emit("WATER.MEASURE_METRIC", req=["REQ-0007"], detail={
            "name": name,
            "nearest_m": getattr(metric, "nearest_m", None),
            "confluences_len": int(len(confs)),
            "kind": getattr(metric, "kind", None),
        })


def prove_ask(args, result):
    query = _get(args, "query", 0)
    if query is None or "ASK_EMPTY_PROBE" not in str(query):
        return
    elements = None
    if isinstance(result, dict) and isinstance(result.get("elements"), list):
        elements = len(result.get("elements"))
    emit("WATER.ASK", req=["REQ-0010"], detail={
        "probe": "AskEmptyProbe",
        "elements": elements,
    })


def prove_line_of_sight(args, result):
    start = _get(args, "start", 1)
    end = _get(args, "end", 2)
    try:
        sx = float(np.asarray(start, dtype=float)[0])
    except Exception:
        return
    if sx <= 10000.0:
        return
    try:
        ex = float(np.asarray(end, dtype=float)[0])
    except Exception:
        ex = None
    emit("WATER.LINE_OF_SIGHT", req=["REQ-0009"], detail={
        "start_x": sx,
        "end_x": ex,
        "visible": result,
    })


def prove_relation_ways(args, result):
    for el in result or []:
        if not isinstance(el, dict):
            continue
        tags = el.get("tags") or {}
        name = tags.get("name")
        if name != "Тест":
            continue
        emit("WATER.RELATION_WAY", req=["REQ-0011"], detail={
            "id": el.get("id"),
            "name": name,
            "rel": tags.get("_rel"),
        })


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:relation_ways": prove_relation_ways,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer
from urllib.error import URLError

from geosite import water
from geosite.dem import DemGrid


def _feature(name, coords, kind="river", osm_id=1, tags=None):
    return water.Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_merge_probe_cases():
    items = [
        _feature("ProbeJoin", [(-0.100, 51.5), (-0.098, 51.5), (-0.096, 51.5)], osm_id=1),
        _feature("ProbeJoin", [(-0.096, 51.5), (-0.094, 51.5)], osm_id=2),

        _feature("ProbePrepend", [(-0.095, 51.5), (-0.092, 51.5), (-0.089, 51.5)], osm_id=3),
        _feature("ProbePrepend", [(-0.096, 51.5), (-0.095, 51.5)], osm_id=4),

        _feature("ProbeSplit", [(-0.100, 51.5), (-0.099, 51.5)], osm_id=5),
        _feature("ProbeSplit", [(-0.090, 51.5), (-0.089, 51.5)], osm_id=6),

        _feature("ProbeKind", [(-0.120, 51.5), (-0.118, 51.5), (-0.116, 51.5)],
                 kind="stream", osm_id=7),
        _feature("ProbeKind", [(-0.116, 51.5), (-0.114, 51.5)],
                 kind="river", osm_id=8),
    ]
    water.merge_by_name(items)


def test_circle_and_clip_chord_probes():
    water._crossings_with_circle(np.array([[-10000.0, 0.0], [10000.0, 0.0]]), 2000.0)
    water.clip_near(np.array([[-20000.0, 0.0], [20000.0, 0.0]]), 12000.0)


def _site_and_helpers():
    lat, lon, epsg = 0.0, 3.0, 32630
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(fwd.transform(lon, lat))
    return lat, lon, epsg, inv, site_xy


def _line(inv, site_xy, name, offsets, kind="river", tags=None):
    coords = []
    for dx, dy in offsets:
        lo, la = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        coords.append((lo, la))
    return water.MergedLine(
        name, name, kind, coords, 1, False, uid=name + "#0", tags=tags or {}
    )


def test_confluence_probes():
    _lat, _lon, epsg, inv, site_xy = _site_and_helpers()

    a = _line(inv, site_xy, "ProbeConfA", [(-1000.0, 0.0), (1000.0, 0.0)])
    b = _line(inv, site_xy, "ProbeConfB", [(0.0, -1000.0), (0.0, 1000.0)])
    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg,
                           radius_m=8000.0, clip_m=8000.0)

    drop_a = _line(inv, site_xy, "ProbeDropA", [
        (-4000.0, 1000.0),
        (0.0, 1000.0),
        (4000.0, 1000.0),
        (9000.0, 1000.0),
        (9000.0, -3000.0),
        (3000.0, -3000.0),
        (3500.0, -3000.0),
    ])
    drop_b = _line(inv, site_xy, "ProbeDropTrib", [
        (3250.0, -3500.0),
        (3250.0, -2500.0),
    ])
    water.find_confluences([drop_a, drop_b], site_xy=site_xy, epsg=epsg,
                           radius_m=8000.0, clip_m=5000.0)


def test_far_confluence_in_measure_water():
    lat, lon, epsg, inv, site_xy = _site_and_helpers()

    def way(el_id, name, offsets):
        geom = []
        for dx, dy in offsets:
            lo, la = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
            geom.append({"lon": lo, "lat": la})
        return {
            "type": "way",
            "id": el_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": geom,
        }

    payload = {"elements": [
        way(101, "ProbeFarConfA", [(4000.0, 1000.0), (6000.0, 1000.0)]),
        way(102, "ProbeFarConfB", [(5000.0, -1500.0), (5000.0, 1500.0)]),
    ]}

    water.measure_water(
        lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
        radius_m=8000, allow_network=False, payload=payload
    )


def test_flow_reverse_probe():
    lat, lon, epsg, inv, site_xy = _site_and_helpers()
    rev = _line(
        inv, site_xy, "ProbeReverseOneway",
        [(-1000.0, 0.0), (1000.0, 0.0)],
        tags={"waterway": "river", "oneway": "-1"},
    )
    water.measure_feature(rev, site_xy=site_xy, lat=lat, lon=lon,
                          epsg=epsg, grid=None)


def test_visibility_probe():
    epsg = 32630
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    # Сетка покрывает и (0,0), и участок, и точку выхода.
    n, res = 400, 100.0
    data = np.full((n, n), 100.0, dtype="float32")
    # Искусственная высота на пути луча из ошибочно взятых координат (0,0).
    data[300:330, 85:115] = 50000.0
    grid = DemGrid(
        data,
        Affine(res, 0, -5000.0, 0, -res, 35000.0),
        f"EPSG:{epsg}",
        res,
    )

    site_abs = np.array([20000.0, 20000.0])
    lon0, lat0 = inv.transform(site_abs[0], site_abs[1])

    coords = []
    for dx in (-1000.0, 4000.0, 9000.0):
        lo, la = inv.transform(site_abs[0] + dx, site_abs[1])
        coords.append((lo, la))

    feature = water.MergedLine(
        "ProbeVisibility", "ProbeVisibility", "river",
        coords, 1, False, uid="ProbeVisibility#0",
        tags={"waterway": "river"},
    )

    water.measure_feature(
        feature, site_xy=site_abs, lat=lat0, lon=lon0,
        epsg=epsg, grid=grid
    )

    water._line_of_sight(
        grid,
        np.array([20000.0, 20000.0]),
        np.array([28000.0, 20000.0]),
    )


def test_hidden_normal_probe():
    water.is_hidden({"waterway": "river", "_probe": "HiddenNormal"})


def test_ask_empty_mirror_probe(monkeypatch):
    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b'{"elements":[]}'

    def fake_urlopen(req, *args, **kwargs):
        url = getattr(req, "full_url", "")
        if "maps.mail.ru" in url:
            return _Resp()
        raise URLError("mirror unavailable")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_a, **_k: None)

    try:
        water._ask("ASK_EMPTY_PROBE", retries=1)
    except Exception:
        pass

    water.is_hidden({"_probe": "AskTestSeen"})
>>>
<<<FILE bugs.json
{
  "REQ-0001#C3": "measure_feature вычисляет visible только по hidden_share: при hidden=True и hidden_share=None (тег трубы уже распознан) получается kind=culvert и visible=true, что противоречит обещанию невидимости скрытой воды.",
  "REQ-0002#C2": "merge_by_name пришивает очередной кусок только к хвосту текущей цепочки; кусок, примыкающий к её началу, не присоединяется, и одна непрерывная река остаётся двумя линиями.",
  "REQ-0003#C1": "_crossings_with_circle пропускает отрезок, если оба его конца вне окружности, даже когда сам отрезок проходит через круг; пересечения теряются.",
  "REQ-0003#C2": "clip_near аналогично проверяет только знаки расстояний концов отрезка и возвращает пустой список для отрезка, который пересекает окно при обоих внешних концах.",
  "REQ-0006#C2": "find_confluences после clip_near при нескольких кусках одной линии оставляет только самый длинный кусок (max(pieces, key=len)), поэтому слияния на остальных участках внутри окна теряются.",
  "REQ-0007#C1": "measure_water ищет слияния только среди линий, подходящих ближе 3000 м, хотя сами водотоки и слияния пакета измеряются в радиусе 8000 м; у рек на 3–8 км список слияний остаётся пустым.",
  "REQ-0008#C1": "measure_feature не различает oneway=-1/direction=backward и всегда считает OSM-направление downstream_toward_end; явное обратное направление игнорируется.",
  "REQ-0009#C1": "measure_feature вызывает _line_of_sight из np.zeros(2) вместо абсолютных координат участка site_xy, хотя конец луча и сетка заданы в абсолютных координатах; видимость ухода воды считается по чужой точке.",
  "REQ-0010#C1": "_ask возвращает пустой ответ, если его вернуло хотя бы одно зеркало, а остальные завершились ошибкой, хотя по контракту пустоту должны подтвердить все зеркала."
}
>>>
