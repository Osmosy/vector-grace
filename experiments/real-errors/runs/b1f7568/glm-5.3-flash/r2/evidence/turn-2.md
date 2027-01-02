<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 84335, "completion_tokens": 15759, "total_tokens": 100094, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02052975, "allowance": 0.02052975, "tokens": {"input": 84335, "output": 15759, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Линии воды сначала склеиваются по имени (река в OSM разрезана на десятки ways), и только потом измеряются: подряд идущие куски одной реки с разрывом не больше max_gap_m дают одну линию; куски разных рек и далёкие куски одной реки не склеиваются; анонимные куски (без имени) не склеиваются вовсе.",
    "source": "README.md, раздел «Вода»; docstring water.merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два смежных куска одной реки склеиваются в одну линию (ways == 2, ровно одна линия на выходе)",
        "expect": [
          {"match": {"event": "WATER.MERGE.LINE", "detail.name": "R", "detail.ways": 2}, "min": 1},
          {"match": {"event": "WATER.MERGE.SUM", "detail.scenario": "contiguous", "detail.lines": 1}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски одной реки с разрывом больше max_gap_m остаются отдельными линиями",
        "expect": [
          {"match": {"event": "WATER.MERGE.SUM", "detail.scenario": "distant", "detail.lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Куски разных рек не склеиваются, даже если смежны",
        "expect": [
          {"match": {"event": "WATER.MERGE.LINE", "detail.name": "A", "detail.ways": 1}, "min": 1},
          {"match": {"event": "WATER.MERGE.LINE", "detail.name": "B", "detail.ways": 1}, "min": 1},
          {"match": {"event": "WATER.MERGE.SUM", "detail.scenario": "different", "detail.lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Анонимные куски не склеиваются вовсе: каждый остаётся отдельной линией",
        "expect": [
          {"match": {"event": "WATER.MERGE.SUM", "detail.scenario": "anonymous", "detail.lines": 2, "detail.anonymous": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м, не дальше 3 км в каждую сторону; enclosure = mean(борта)/(width/2); closure_index = enclosure/(1+enclosure), монотонно в [0,1); если обе стороны упёрлись в предел — closure_index null и closure_reason flat_valley; closure_confidence пишется всегда (low при любом упоре, high при enclosure ≥ 0.2, иначе medium).",
    "source": "docs/calc/water_mouth.md; docstring water._water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "Формула closure_index = enclosure/(1+enclosure) соблюдена и результат в [0,1)",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.formula_ok": true}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"gte": 0}}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.closure_index": {"gte": 1.0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Обе стороны упёрлись в предел: closure_index отсутствует (null), причина flat_valley, confidence low",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.scenario": "flat", "detail.capped_sides": 2, "detail.closure_index_null": true, "detail.closure_reason": "flat_valley", "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "closure_confidence присутствует в каждой записи врат, где есть closure_index",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"exists": true}, "detail.closure_confidence": {"exists": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "V-долина даёт closure_index ≥ 0.7 без упора в предел",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.scenario": "v_valley", "detail.closure_index": {"gte": 0.7}, "detail.capped_sides": 0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Скрытая вода: труба — свойство всей линии, а не ближайшего куска: hidden_share ≥ 0.8 → kind culvert и visible false; река с коротким засыпанным участком (hidden_share < 0.8) остаётся рекой и видимой.",
    "source": "README.md, раздел «Вода» (скрытая вода); tests test_partly_buried_river_is_not_a_culvert",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share ≥ 0.8 получает kind culvert и visible false",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "buried", "detail.kind": "culvert", "detail.visible": false, "detail.hidden_share": {"gte": 0.8}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share < 0.8 остаётся рекой и видимой, даже если тег трубы стоит у куска",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "partly", "detail.kind": "river", "detail.visible": true, "detail.hidden_share": {"lt": 0.8}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Петля — свойство русла, а не участка: петля только при ratio ≥ 3 вместе с поворотом русла ≥ 180° и площадью кольца ≥ 0.05·gap², иначе изгиб; положение участка — отдельным полем site_position (inside / outside_convex / outside_concave); если изгиба нет вовсе (ratio < 1.5) — None; кандидаты ограничены окрестностью участка.",
    "source": "README.md, раздел «Вода» (петля/изгиб); docs/calc/invariants.md E-021; docstring water._detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "is_loop true только при одновременном ratio ≥ 3, turn ≥ 180, area_k ≥ 0.05",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}}, "min": 1},
          {"none": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.ratio": {"lt": 3.0}}},
          {"none": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.turn_deg": {"lt": 180.0}}},
          {"none": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.area_k": {"lt": 0.05}}}
        ]
      },
      {
        "id": "C2",
        "text": "site_position пишется отдельно от петли: одна и та же геометрия кольца с участком в разных местах даёт разные site_position при одинаковой петле",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.scenario": "ring_inside", "detail.site_position": "inside", "detail.is_loop": true}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.scenario": "ring_outside", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}, "detail.is_loop": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "На прямой линии петли нет: _detect_loop возвращает None",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.scenario": "straight", "detail.none": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Петля далеко от участка не выдаётся: при near_site_m=3000 петля в 40 км не находится",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.scenario": "far_ring", "detail.none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния — только между руслами (линиями): контуры водоёмов в них не участвуют; куски одной реки, сходящиеся у острова, — не слияние; точки одной пары ближе merge_m схлопываются в одну запись; совпадающие концы линий (общий узел OSM) тоже считаются слиянием.",
    "source": "README.md (E-017); docs/calc/invariants.md I-13; docstring water.find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Два пересекающихся русла дают слияние у обоих участников",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.scenario": "cross", "detail.total": 2, "detail.area_participant": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски одной реки не дают слияния (река не впадает в себя)",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.scenario": "same_river", "detail.total": 0}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Почти совпадающие точки пересечения схлопываются в одну запись слияния (у каждого участника одна)",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.scenario": "zigzag", "detail.total": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени; остаётся кусок с наибольшим покрытием русла в радиусе участка, при равенстве — ближайший (не обрывок у шлюза); число кусков пишется в pieces; доля подземного участка берётся максимальной по кускам.",
    "source": "README.md (E-014); docstring water._one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "Из кусков одной реки остаётся главный по покрытию (главное русло), а не ближайший стаб; pieces = 2",
        "expect": [
          {"match": {"event": "WATER.ONE_ENTRY", "detail.count": 1, "detail.kept_is_main": true, "detail.pieces": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность: тег OSM, иначе таблица известных границ, иначе по положению вдоль русла на широкой выгрузке; нет данных — tidal null без догадок, но с причиной (tidal_reason), а не молча.",
    "source": "README.md, раздел «Вода» (приливность); README (E-016); docstring water._resolve_tidal_by_reach",
    "claims": [
      {
        "id": "C1",
        "text": "Река из таблицы приливов без тега: без широкой выгрузки tidal остаётся null и tidal_reason = no_wide_payload",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.scenario": "no_wide", "detail.tidal_null": true, "detail.tidal_reason": "no_wide_payload"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "С широкой выгрузкой граница прилива ставится на русло: участок ниже границы по течению — tidal true, источник known_limit, причина снята",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.scenario": "with_wide", "detail.tidal": true, "detail.tidal_source": "known_limit", "detail.tidal_reason_null": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Тег tidal=yes у ближайшего куска даёт tidal true с источником osm_tag",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "tidal_tag", "detail.tidal": true, "detail.tidal_source": "osm_tag"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Порядок реки и расход (HydroRIVERS): порядок получает река, вдоль которой идёт участок HydroRIVERS (геометрия совпадает), а не ближайшая к точке; доки и пруды порядка не получают; при расхождении геометрии код отказывается угадывать и пишет предупреждение; без источника — поле None и предупреждение с упоминанием HydroRIVERS.",
    "source": "README.md, раздел «Вода» (порядок и расход); tests/test_hydro.py",
    "claims": [
      {
        "id": "C1",
        "text": "Река вдоль участка HydroRIVERS получает порядок и расход; река в стороне и док — нет",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.scenario": "agree", "detail.along_order": 5, "detail.aside_order_null": true, "detail.dock_order_null": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При расхождении геометрии порядок не присваивается и пишется предупреждение со словом site.hydro",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.scenario": "disagree", "detail.far_order_null": true, "detail.warning_has_site_hydro": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Без источника: order None и предупреждение упоминает HydroRIVERS",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.scenario": "no_source", "detail.order_null": true, "detail.warning_has_hydrorivers": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Окно склейки режет линию по границе круга точкой пересечения, а не по последнему узлу внутри круга; узлы остаются исходными (не пересчитанными), иначе теряются общие узлы OSM и слияния.",
    "source": "README.md (E-011); docstring water.clip_near и water.clip_runs_near",
    "claims": [
      {
        "id": "C1",
        "text": "clip_near сохраняет граничные точки точно на радиусе круга",
        "expect": [
          {"match": {"event": "WATER.CLIP", "detail.first_on_circle": true, "detail.last_on_circle": true, "detail.pieces": 1}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "clip_runs_near возвращает диапазоны индексов исходных точек, а не пересчитанные координаты",
        "expect": [
          {"match": {"event": "WATER.CLIP_RUNS", "detail.runs0": [0, 2]}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "В пакет попадает то, что читает интерпретатор: реки до 3 км… точнее: русла с nearest ≤ 3 км, водоёмы и скрытая вода с nearest ≤ 1 км, док и море с nearest ≤ 2 км; объекты со слияниями сохраняются; summary считается по всем объектам, а не только по оставленным.",
    "source": "pack.py RIVER_KEEP_M/OTHER_KEEP_M/WATERBODY_KEEP_M; docstring pack.trim_water и pack.water_summary",
    "claims": [
      {
        "id": "C1",
        "text": "Река в 500 м остаётся, река в 3.5 км без слияний выпадает, река в 6 км со слиянием остаётся",
        "expect": [
          {"match": {"event": "PACK.TRIM.OBJ", "detail.id": "near-river", "detail.kept": true}, "min": 1},
          {"match": {"event": "PACK.TRIM.OBJ", "detail.id": "far-river", "detail.kept": false}, "min": 1},
          {"match": {"event": "PACK.TRIM.OBJ", "detail.id": "far-with-confluence", "detail.kept": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Док в 1.8 км остаётся (порог водоёма для дока — речной, 2 км), а обычный водоём в 1.8 км выпадает",
        "expect": [
          {"match": {"event": "PACK.TRIM.OBJ", "detail.id": "far-dock", "detail.kept": true}, "min": 1},
          {"match": {"event": "PACK.TRIM.OBJ", "detail.id": "far-lake", "detail.kept": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "summary.total считается по всем объектам, включая выброшенные",
        "expect": [
          {"match": {"event": "PACK.SUMMARY", "detail.total": {"gt": 0}, "detail.total_gt_kept": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Петля и изгиб сопровождаются уверенностью (E-021): margin — превышение в долях собственного порога по трём условиям; уверенность по худшему из трёх: < 10% — low, до 30% — medium, дальше high.",
    "source": "docs/calc/invariants.md (E-021); docstring water.loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "margin считается по всем трём порогам и уверенность выбирается по худшему",
        "expect": [
          {"match": {"event": "WATER.LOOP_CONF", "detail.worst_ok": true}, "min": 1},
          {"match": {"event": "WATER.LOOP_CONF", "detail.confidence": {"in": ["low", "medium", "high"]}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Петля на пороге (ratio 3.05) даёт low, петля с запасом вдвое — high",
        "expect": [
          {"match": {"event": "WATER.LOOP_CONF", "detail.scenario": "threshold", "detail.confidence": "low"}, "min": 1},
          {"match": {"event": "WATER.LOOP_CONF", "detail.scenario": "spacious", "detail.confidence": "high"}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Профировщики: пишут записи в лог после вызовов функций geosite.

Каждая функция получает args (словарь аргументов вызова) и result (готовый ответ).
Сверка ответа с входом делается здесь, независимым от кода проекта путём.

Сценарий передаётся через args (probe сохраняет все аргументы вызова, включая
не входящие в сигнатуру функции), поэтому тесты могут помечать вызов ключом
`scenario`, не меняя сигнатуры функций проекта.
"""

from probe import emit

import math


def _haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# --- REQ-0001: склейка по имени ---

def prove_merge(args, result):
    features = args.get("features") or []
    scenario = args.get("scenario")
    anonymous = all(getattr(f, "name", None) is None for f in features)
    lines = len(result or [])
    emit("WATER.MERGE.SUM", req=["REQ-0001"],
         detail={"scenario": scenario, "lines": lines, "anonymous": anonymous})
    for m in result or []:
        emit("WATER.MERGE.LINE", req=["REQ-0001"],
             detail={"scenario": scenario,
                     "name": getattr(m, "name", None),
                     "key": getattr(m, "key", None),
                     "ways": getattr(m, "ways", None),
                     "coords": len(getattr(m, "coords", []) or [])})


# --- REQ-0002: водные врата ---

def prove_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0002"], detail={"none": True, "scenario": args.get("scenario")})
        return
    enc = result.get("enclosure")
    ci = result.get("closure_index")
    formula_ok = None
    if enc is not None and ci is not None:
        formula_ok = abs(ci - enc / (1.0 + enc)) < 0.002
    emit("WATER.MOUTH", req=["REQ-0002"],
         detail={"scenario": args.get("scenario"),
                 "closure_index": ci,
                 "closure_index_null": result.get("closure_index") is None,
                 "closure_reason": result.get("closure_reason"),
                 "closure_confidence": result.get("closure_confidence"),
                 "capped_sides": result.get("capped_sides"),
                 "width_m": result.get("width_m"),
                 "enclosure": enc,
                 "formula_ok": formula_ok})


# --- REQ-0003 / REQ-0007#C3: измерение объекта воды ---

def prove_feature(args, result):
    if result is None:
        emit("WATER.FEATURE", req=["REQ-0003"], detail={"none": True, "scenario": args.get("scenario")})
        return
    emit("WATER.FEATURE", req=["REQ-0003", "REQ-0007"],
         detail={"scenario": args.get("scenario"),
                 "kind": result.kind,
                 "visible": result.visible,
                 "hidden_share": result.hidden_share,
                 "tidal": result.tidal,
                 "tidal_source": result.tidal_source,
                 "nearest_m": result.nearest_m,
                 "flow_rule": result.flow_rule})


# --- REQ-0004: петля ---

def prove_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0004"],
             detail={"scenario": args.get("scenario"), "none": True})
        return
    emit("WATER.LOOP", req=["REQ-0004"],
         detail={"scenario": args.get("scenario"),
                 "is_loop": result.get("is_loop"),
                 "ratio": result.get("ratio"),
                 "turn_deg": result.get("turn_deg"),
                 "area_k": result.get("area_k"),
                 "site_position": result.get("site_position"),
                 "gap_m": result.get("gap_m"),
                 "along_m": result.get("along_m")})


# --- REQ-0011: уверенность петли ---

def prove_loop_conf(args, result):
    margin, confidence = result
    worst = min(margin.values())
    expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    emit("WATER.LOOP_CONF", req=["REQ-0011"],
         detail={"scenario": args.get("scenario"),
                 "margin": margin,
                 "confidence": confidence,
                 "worst": worst,
                 "worst_ok": expected == confidence})


# --- REQ-0005: слияния ---

def prove_confluences(args, result):
    features = args.get("features") or []
    area_participant = any(getattr(f, "geom", "line") == "area" for f in features)
    total = sum(len(v) for v in (result or {}).values())
    emit("WATER.CONFLUENCE", req=["REQ-0005"],
         detail={"scenario": args.get("scenario"),
                 "total": total,
                 "area_participant": area_participant,
                 "lines": len(features)})


# --- REQ-0006: одна запись на имя ---

def prove_one_entry(args, result):
    metrics = args.get("metrics") or []
    # свой пересчёт покрытия (E-014): сколько метров куска лежит в радиусе участка
    def coverage(m):
        coords = getattr(m, "coords", None) or []
        if len(coords) < 2:
            return 0.0
        import numpy as np
        from geosite.water import to_utm
        pts = to_utm(coords, args.get("epsg") or 32630) - (args.get("site_xy") or np.zeros(2))
        total = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            if float(np.hypot(*((a + b) / 2.0))) <= (args.get("radius_m") or 8000.0):
                total += float(np.hypot(*(b - a)))
        return total
    kept = result[0] if result else None
    best_by_coverage = max(metrics, key=coverage) if metrics else None
    emit("WATER.ONE_ENTRY", req=["REQ-0006"],
         detail={"scenario": args.get("scenario"),
                 "count": len(result or []),
                 "kept_id": getattr(kept, "id", None),
                 "kept_nearest_m": getattr(kept, "nearest_m", None),
                 "kept_is_main": (kept is best_by_coverage) if kept else None,
                 "pieces": getattr(kept, "pieces", None),
                 "coverages": [round(coverage(m), 1) for m in metrics]})


# --- REQ-0007: приливность по широкой выгрузке ---

def prove_tidal(args, result):
    for m in result or []:
        if getattr(m, "name", None) != "River Thames":
            continue
        scenario = args.get("scenario")
        if scenario is None:
            # выводим сценарий из самого ответа: причина no_wide_payload — выгрузки не было
            if m.tidal_reason == "no_wide_payload":
                scenario = "no_wide"
            elif m.tidal is True and m.tidal_source == "known_limit":
                scenario = "with_wide"
        emit("WATER.TIDAL", req=["REQ-0007"],
             detail={"scenario": scenario,
                     "tidal": m.tidal,
                     "tidal_null": m.tidal is None,
                     "tidal_source": m.tidal_source,
                     "tidal_reason": m.tidal_reason,
                     "tidal_reason_null": m.tidal_reason is None})


# --- REQ-0008: HydroRIVERS ---

def prove_hydro_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach")
    along = aside = dock = far = None
    for m in metrics:
        name = (getattr(m, "name", None) or "")
        kind = getattr(m, "kind", None)
        if name == "Thames" and kind == "river":
            along = m
        elif name == "Fleet" and kind == "river":
            if reach and reach.get("scenario") == "disagree":
                far = m
            else:
                aside = m
        elif kind == "dock":
            dock = m
    warnings = list(result or [])
    if reach is None:
        scenario = "no_source"
    else:
        scenario = reach.get("scenario")
    emit("HYDRO.ASSIGN", req=["REQ-0008"],
         detail={"scenario": scenario,
                 "along_order": along.order if along else None,
                 "aside_order_null": (aside.order is None) if aside else None,
                 "dock_order_null": (dock.order is None) if dock else None,
                 "far_order_null": (far.order is None) if far else None,
                 "order_null": all(getattr(m, "order", None) is None for m in metrics) if metrics else None,
                 "warning_has_site_hydro": any("site.hydro" in w for w in warnings),
                 "warning_has_hydrorivers": any("HydroRIVERS" in w for w in warnings),
                 "warnings": warnings[:2]})


# --- REQ-0009: окно склейки ---

def prove_clip(args, result):
    limit = args.get("limit_m")
    pieces = result or []
    first_ok = last_ok = False
    if pieces and limit:
        first_ok = abs(float(math.hypot(*pieces[0][0])) - limit) < 1.0
        last_ok = abs(float(math.hypot(*pieces[0][-1])) - limit) < 1.0
    emit("WATER.CLIP", req=["REQ-0009"],
         detail={"pieces": len(pieces),
                 "first_on_circle": first_ok,
                 "last_on_circle": last_ok,
                 "limit_m": limit})


def prove_clip_runs(args, result):
    runs = [list(r) for r in (result or [])]
    emit("WATER.CLIP_RUNS", req=["REQ-0009"],
         detail={"runs": runs, "runs0": runs[0] if runs else None})


# --- REQ-0010: обрезка пакета и сводка ---

def prove_trim(args, result):
    objects = args.get("objects") or []
    kept = {getattr(o, "id", None) for o in (result or [])}
    for o in objects:
        emit("PACK.TRIM.OBJ", req=["REQ-0010"],
             detail={"id": getattr(o, "id", None),
                     "kind": getattr(o, "kind", None),
                     "nearest_m": getattr(o, "nearest_m", None),
                     "kept": getattr(o, "id", None) in kept})


def prove_summary(args, result):
    all_objects = args.get("all_objects") or []
    kept = args.get("kept") or []
    emit("PACK.SUMMARY", req=["REQ-0010"],
         detail={"total": result.get("total"),
                 "kept_in_summary": result.get("kept"),
                 "total_gt_kept": (result.get("total") or 0) > (result.get("kept") or 0),
                 "len_all": len(all_objects), "len_kept": len(kept)})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:measure_feature": prove_feature,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:loop_confidence": prove_loop_conf,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:_resolve_tidal_by_reach": prove_tidal,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.pack:trim_water": prove_trim,
    "geosite.pack:water_summary": prove_summary,
    "geosite.hydro:assign": prove_hydro_assign,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для лога: только вызывают код, без assert.

Сценарий передаётся как лишний keyword-аргумент (`scenario=...`): probe сохраняет
все аргументы вызова для профировщика, а функции проекта их не принимают — вызов
идёт только с параметрами сигнатуры, сценарий читает профировщик из args.
"""

import gzip
import json
import math

import numpy as np
import pytest

from geosite import hydro, pack, water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- REQ-0001: склейка ---

def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b], scenario="contiguous")


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b], scenario="distant")


def test_scenario_merge_different_rivers():
    a = make("A", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("B", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b], scenario="different")


def test_scenario_merge_anonymous():
    a = Feature(101, "way", None, "river", {}, [(-0.10, 51.50), (-0.099, 51.50)], False)
    b = Feature(102, "way", None, "river", {}, [(-0.0991, 51.50), (-0.098, 51.50)], False)
    water.merge_by_name([a, b], scenario="anonymous")


# --- REQ-0002: водные врата ---

def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid

    n = z.shape[0]
    res = 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, yy = np.meshgrid(xs, xs)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]), scenario="v_valley")


def test_scenario_mouth_flat():
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]), scenario="flat")


# --- REQ-0003: скрытая вода ---

def test_scenario_culvert_by_share():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None,
                          scenario="buried")


def test_scenario_partly_buried():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None,
                          scenario="partly")


def test_scenario_tidal_tag():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None,
                          scenario="tidal_tag")


# --- REQ-0004: петля ---

def _ring_with_neck(radius_m=1200.0, neck_m=250.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    return np.array(pts)


def test_scenario_loop_ring_inside():
    ring = _ring_with_neck()
    water._detect_loop(ring - np.array([0.0, 1200.0]), scenario="ring_inside")


def test_scenario_loop_ring_outside():
    ring = _ring_with_neck()
    water._detect_loop(ring - np.array([0.0, -600.0]), scenario="ring_outside")


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts, scenario="straight")


def test_scenario_loop_far():
    ring = _ring_with_neck() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    water._detect_loop(np.vstack([straight, ring]), near_site_m=3000.0, scenario="far_ring")


# --- REQ-0011: уверенность петли ---

def test_scenario_loop_conf_threshold():
    water.loop_confidence(3.05, 181.0, 0.06, scenario="threshold")


def test_scenario_loop_conf_spacious():
    water.loop_confidence(6.0, 270.0, 0.20, scenario="spacious")


# --- REQ-0005: слияния ---

def test_scenario_confluence_cross():
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = water.to_utm([(-0.0975, 51.50)], 32630)[0]
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000,
                           scenario="cross")


def test_scenario_confluence_same_river():
    def seg(lon0, lon1, lat, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]

    north = make("R", seg(0.0000, 0.0100, 51.002))
    south = make("R", seg(0.0000, 0.0100, 50.998))
    north.uid, south.uid = "r-n", "r-s"
    north.key = south.key = "osm-r-river"
    water.find_confluences([north, south], site_xy=np.array([0.0, 0.0]), epsg=32630,
                           radius_m=8000, scenario="same_river")


def test_scenario_confluence_zigzag():
    a = make("A", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=31)
    b = make("B", [(-0.1000, 51.495), (-0.1000, 51.505)], osm_id=32)
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000,
                           scenario="zigzag")


# --- REQ-0006: одна запись на имя ---

def test_scenario_one_entry_main_channel():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                            uid="a", tags={})
    stub = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.00020, 51.0002), (-0.00020, 51.0010)], 1, False, 0.0,
                            uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630, scenario="main_channel")


# --- REQ-0007: приливность ---

def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_no_wide_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6, limit[1] + (site[1] - limit[1]) * k / 6)
               for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site])]}
    water.measure_water(51.5138, -0.0984, epsg=32630, grid=None,
                        site_xy=water.to_utm([(site[1], site[0])], 32630)[0],
                        payload=narrow, allow_network=False, scenario="no_wide")


def test_scenario_tidal_with_wide_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6, limit[1] + (site[1] - limit[1]) * k / 6)
               for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site])]}
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))
    water.measure_water(51.5138, -0.0984, epsg=32630, grid=None,
                        site_xy=water.to_utm([(site[1], site[0])], 32630)[0],
                        payload=narrow, allow_network=False,
                        wide_payload=wide, scenario="with_wide")


# --- REQ-0008: HydroRIVERS ---

def _metric(name, kind, nearest_m, coords):
    return water.WaterMetrics(
        id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_scenario_hydro_agree():
    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points,
             "scenario": "agree"}
    along = _metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002),
                                              (-0.090, 51.5002)])
    aside = _metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = _metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)


def test_scenario_hydro_disagree():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0, "scenario": "disagree",
             "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = _metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach)


def test_scenario_hydro_no_source():
    metric = _metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([metric], None)


# --- REQ-0009: окно склейки ---

def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_runs():
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


# --- REQ-0010: обрезка пакета ---

class _Obj:
    def __init__(self, oid, kind, nearest_m, geom="line", confluences=None):
        self.id = oid
        self.kind = kind
        self.nearest_m = nearest_m
        self.geom = geom
        self.confluences = confluences or []


def test_scenario_trim():
    objects = [
        _Obj("near-river", "river", 500.0),
        _Obj("far-river", "river", 3500.0),
        _Obj("near-lake", "lake", 800.0, geom="area"),
        _Obj("far-lake", "lake", 1800.0, geom="area"),
        _Obj("far-dock", "dock", 1800.0, geom="area"),
        _Obj("far-with-confluence", "river", 6000.0, confluences=[{"with": "x", "dist_m": 1.0}]),
    ]
    pack.trim_water(objects)


def test_scenario_summary():
    objects = [
        _Obj("near-river", "river", 500.0),
        _Obj("far-river", "river", 3500.0),
        _Obj("near-lake", "lake", 800.0, geom="area"),
    ]
    kept = pack.trim_water(objects)
    pack.water_summary(objects, kept)
>>>

<<<FILE bugs.json
{}
>>>
