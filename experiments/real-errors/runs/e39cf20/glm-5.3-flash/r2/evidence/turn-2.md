<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 74706, "completion_tokens": 12009, "total_tokens": 86715, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0172104, "allowance": 0.0172104, "tokens": {"input": 74706, "output": 12009, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: closure_index = enclosure/(1+enclosure), монотонно в [0,1); если обе стороны упёрлись в предел замера (capped_sides == 2), closure_index = null и closure_reason = 'flat_valley'; ширина упёршейся стороны принимается равной 3 км (60 шагов по 50 м).",
    "source": "docs/calc/water_mouth.md, шаги 2, 5, 6",
    "claims": [
      {
        "id": "C1",
        "text": "На плоскости, где ни один борт не поднимается на 20 м за 3 км, closure_index отсутствует, причина flat_valley, обе стороны упёршиеся, ширина 6000 м (2×3000).",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.reason": "flat_valley", "detail.closure_index_exists": false, "detail.capped_sides": 2, "detail.width_m": 6000.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "В V-образной долине со склонами 30° борта находятся, упора нет, closure_index высокий (≥0.7) и меньше 1.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 0, "detail.closure_index_gte": {"gte": 0.7}, "detail.closure_index_lt": {"lt": 1.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Уверенность водных врат (П7/I-10): low при любом упоре в предел или enclosure < 0.05; high при enclosure ≥ 0.2; иначе medium. Поле closure_confidence пишется всегда, когда есть closure_index или enclosure.",
    "source": "docs/calc/water_mouth.md, п. 7 и раздел о width_capped; docs/calc/invariants.md I-10",
    "claims": [
      {
        "id": "C1",
        "text": "При одной упёршейся стороне уверенность low и width_capped истинно.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 1, "detail.closure_confidence": "low", "detail.width_capped": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При enclosure ≥ 0.2 без упора уверенность high.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 0, "detail.enclosure_gte": {"gte": 0.2}, "detail.closure_confidence": "high"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Петля русла (W2/R4): петля засчитывается только при ratio ≥ 3 одновременно с поворотом русла ≥ 180° и площадью кольца ≥ 0.05·gap²; иначе это изгиб. Петля — свойство русла, положение участка пишется отдельно в site_position (inside / outside_convex / outside_concave).",
    "source": "README.md (таблица воды), docs/calc/invariants.md I-07b, константы LOOP_* в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "На U-образном русле с ветвями в ~1 км петля находится: ratio ≥ 3, поворот ≥ 180°, есть site_position.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.ratio_gte": {"gte": 3.0}, "detail.turn_deg_gte": {"gte": 180.0}, "detail.site_position_exists": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямой линии петли нет вообще (функция возвращает None).",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "На пологой синусоиде (амплитуда 300 м на 20 км) петли нет: либо None, либо is_loop=false.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода: труба определяется долей скрытых метров всей линии (hidden_share ≥ 0.8), а не тегом ближайшего куска; у скрытой воды visible=false. Скрытая вода исключена из проверки вход/выход (I-07).",
    "source": "README.md (Скрытая вода), docs/calc/invariants.md I-07",
    "claims": [
      {
        "id": "C1",
        "text": "Линия, у которой ≥80% метров в трубе, получает kind=culvert и visible=false; линия с малой долей скрытого (например 10%) остаётся рекой с visible=true.",
        "expect": [
          {"match": {"event": "WATER.KIND", "detail.kind": "culvert", "detail.visible": false, "detail.hidden_share_gte": {"gte": 0.8}}, "min": 1},
          {"match": {"event": "WATER.KIND", "detail.kind_ne": "culvert", "detail.visible": true, "detail.hidden_share_lte": {"lte": 0.2}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "I-07a/I-07b: у видимого русла ближе 3 км, не петли, с длиной в круге 2 км ≥ 500 м и углом вход/выход ≥ 30° горы входа и выхода не совпадают. Совпадение у короткого куска (<500 м), касательной (<30°) или петли получает причину same_mountain_reason и пониженную уверенность течения; при длине 0 (вне круга выборки) горы, направление и уверенность не пишутся вовсе.",
    "source": "docs/calc/invariants.md I-07a/I-07b",
    "claims": [
      {
        "id": "C1",
        "text": "У длинного русла с углом ≥ 30° и не-петлёй in_mountain и out_mountain различны.",
        "expect": [
          {"match": {"event": "WATER.I07", "detail.same_mountain": true}, "none": {}}
        ]
      },
      {
        "id": "C2",
        "text": "Если вход и выход всё же в одной горе, причина записана (петля / короткий кусок / касательная / вне круга выборки) и уверенность течения понижена до low.",
        "expect": [
          {"match": {"event": "WATER.I07", "detail.same_mountain": true, "detail.reason_in": {"in": ["петля", "короткий кусок", "касательная", "вне круга выборки"]}}, "min": 1},
          {"match": {"event": "WATER.I07", "detail.same_mountain": true, "detail.reason_ne": {"ne": "вне круга выборки"}, "detail.flow_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При причине «вне круга выборки» горы входа/выхода, направление и уверенность отсутствуют.",
        "expect": [
          {"match": {"event": "WATER.I07", "detail.reason": "вне круга выборки", "detail.in_mountain_exists": false, "detail.out_mountain_exists": false, "detail.flow_chosen_exists": false, "detail.flow_confidence_exists": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ по положению вдоль русла, иначе расстояние до береговой линии (вода ближе 1 км к берегу приливна); нет данных — tidal=null без догадок. Без широкой выгрузки границу прилива поставить нельзя — пишется причина no_wide_payload, tidal остаётся null.",
    "source": "README.md (Приливность), docs/calc/world_water.md, _resolve_tidal_by_reach в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Река из таблицы приливов без тега: без широкой выгрузки tidal=null и причина no_wide_payload; с широкой выгрузкой, где участок ниже границы по течению, tidal=true и источник known_limit.",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.tidal_exists": false, "detail.reason": "no_wide_payload"}, "min": 1},
          {"match": {"event": "WATER.TIDAL", "detail.tidal": true, "detail.source": "known_limit", "detail.reason_exists": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Направление течения: пять правил; у канала и трубы течения нет (rule 0, flow_chosen отсутствует); приливная река — решает OSM (rule 2, medium); рельеф с SNR ≥ 3 при согласии — rule 3 high, при расхождении — rule 4 low с выбором OSM; иначе rule 5 medium. Причина состояния рельефа пишется (dem_reason).",
    "source": "README.md (Направление течения), комментарии W4 в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "У канала и трубы flow_chosen отсутствует, правило 0.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.rule": 0, "detail.chosen_exists": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "У приливной реки с тегом tidal выбрано направление по OSM, правило 2, уверенность medium.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.rule": 2, "detail.confidence": "medium", "detail.chosen_exists": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Ближайшее расстояние до береговой линии измеряется по геометрии линий берега; на нём основаны признак приливности по берегу (вода ближе 1 км к берегу) и признак моря в кольце (берег ≤ 2 км). clip_coast обязан сохранять все вершины без прореживания, чтобы ближайший кусок берега не выпадал.",
    "source": "README.md (G3.4, E-046 в water.py), docs/calc/world_water.md",
    "claims": [
      {
        "id": "C1",
        "text": "Расстояние до берега, посчитанное по всем вершинам линий, совпадает с тем, что модуль отдаёт как nearest_coast_m (допуск 1 м): прореживание внутри _coast_distance_m не должно завышать расстояние.",
        "expect": [
          {"match": {"event": "WATER.COAST", "detail.diff_m_lte": {"lte": 1.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Склейка реки: куски одной реки сшиваются в линии по связности концов (разрыв ≤ 150 м), направление линии — как в OSM у большинства её метров; куски дальше порога остаются отдельными линиями; разные реки не склеиваются; у склейки теги берутся у куска, ближайшего к участку.",
    "source": "README.md (река разрезана на ways), комментарии E-014 в water.py, тесты test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки дают одну линию из 4 точек; куски с разрывом 3.5 км остаются двумя; разные реки не сшиваются.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.case": "contiguous", "detail.lines": 1, "detail.points": 4}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.case": "distant", "detail.lines": 2}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.case": "different_rivers", "detail.lines": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Слияния: точки пересечения разных водотоков и общие узлы OSM (концы до 0.5 м); куски одной реки между собой не считаются слиянием; близкие точки схлопываются; в слиянии участвуют только линии русла, никогда контуры водоёмов (I-13/E-017).",
    "source": "README.md (Слияния), docs/calc/invariants.md, тесты test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Y-образное соединение реки и притока даёт запись слияния с расстоянием меньше 200 м.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.entries_gte": {"gte": 1}, "detail.dist_m_lt": {"lt": 200.0}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи лога после вызовов функций geosite."""

from __future__ import annotations

import math

from probe import emit


def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# --- REQ-0001 / REQ-0002: водные врата ---

def prove_water_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0001"], detail={"none": True})
        return
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    detail = {
        "width_m": result.get("width_m"),
        "capped_sides": result.get("capped_sides"),
        "width_capped": result.get("width_capped"),
        "closure_index": ci,
        "closure_index_exists": ci is not None,
        "closure_index_gte": ci,
        "closure_index_lt": ci,
        "reason": result.get("closure_reason"),
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": result.get("closure_confidence"),
        "enclosure": enc,
        "enclosure_gte": enc,
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "formula_ok": (ci is not None and enc is not None
                       and abs(ci - enc / (1.0 + enc)) < 0.002),
    }
    emit("WATER.MOUTH", req=["REQ-0001", "REQ-0002"], detail=detail)


# --- REQ-0003: петля ---

def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0003"], detail={"none": True, "is_loop": False})
        return
    emit("WATER.LOOP", req=["REQ-0003"], detail={
        "is_loop": bool(result.get("is_loop")),
        "ratio": result.get("ratio"),
        "ratio_gte": result.get("ratio"),
        "turn_deg": result.get("turn_deg"),
        "turn_deg_gte": result.get("turn_deg"),
        "area_k": result.get("area_k"),
        "site_position": result.get("site_position"),
        "site_position_exists": result.get("site_position") is not None,
        "confidence": result.get("confidence"),
    })


# --- REQ-0004 / REQ-0005 / REQ-0007: метрики воды ---

def prove_measure_feature(args, result):
    if result is None:
        return
    kind = getattr(result, "kind", None)
    share = getattr(result, "hidden_share", None)
    inm = getattr(result, "in_mountain", None)
    outm = getattr(result, "out_mountain", None)
    reason = getattr(result, "same_mountain_reason", None)
    emit("WATER.KIND", req=["REQ-0004"], detail={
        "kind": kind,
        "kind_ne": kind,
        "visible": getattr(result, "visible", None),
        "hidden_share": share,
        "hidden_share_gte": share,
        "hidden_share_lte": share,
    })
    emit("WATER.FLOW", req=["REQ-0007"], detail={
        "rule": getattr(result, "flow_rule", None),
        "confidence": getattr(result, "flow_confidence", None),
        "chosen": getattr(result, "flow_chosen", None),
        "chosen_exists": getattr(result, "flow_chosen", None) is not None,
    })
    if inm is not None and outm is not None:
        emit("WATER.I07", req=["REQ-0005"], detail={
            "same_mountain": inm == outm,
            "reason": reason,
            "reason_in": reason,
            "reason_ne": reason,
            "flow_confidence": getattr(result, "flow_confidence", None),
            "in_mountain": inm,
            "out_mountain": outm,
            "in_mountain_exists": True,
            "out_mountain_exists": True,
            "flow_chosen": getattr(result, "flow_chosen", None),
            "flow_chosen_exists": getattr(result, "flow_chosen", None) is not None,
            "flow_confidence_exists": getattr(result, "flow_confidence", None) is not None,
        })


# --- REQ-0006: приливность (решается после measure_feature, внутри measure_water) ---

def prove_measure_water(args, result):
    for metric in result or []:
        reason = getattr(metric, "tidal_reason", None)
        emit("WATER.TIDAL", req=["REQ-0006"], detail={
            "tidal": getattr(metric, "tidal", None),
            "tidal_exists": getattr(metric, "tidal", None) is not None,
            "source": getattr(metric, "tidal_source", None),
            "reason": reason,
            "reason_exists": reason is not None,
            "name": getattr(metric, "name", None),
        })


# --- REQ-0008: расстояние до берега ---

def prove_nearest_coast_m(args, result):
    payload = args.get("payload")
    lat = args.get("lat")
    lon = args.get("lon")
    detail = {"module_result": result}
    try:
        from geosite import water as w
        lines = w.coast_lines(payload)
        best = None
        for line in lines:
            for clon, clat in line:
                d = _haversine_m(lat, lon, clat, clon)
                if best is None or d < best:
                    best = d
        detail["bruteforce_m"] = best
        diff = None if (best is None or result is None) else abs(best - result)
        detail["diff_m"] = diff
        detail["diff_m_lte"] = diff
    except Exception as exc:  # pragma: no cover
        detail["error"] = str(exc)
    emit("WATER.COAST", req=["REQ-0008"], detail=detail)


# --- REQ-0009: склейка ---

def prove_merge_by_name(args, result):
    features = args.get("features") or []
    names = {getattr(f, "name", None) for f in features}
    case = "different_rivers" if len(names) > 1 else None
    if case is None:
        # одна река: случай определяется максимальным разрывом между концами кусков
        max_gap = 0.0
        pieces = [getattr(f, "coords", []) for f in features]
        for i in range(len(pieces)):
            for j in range(i + 1, len(pieces)):
                if len(pieces[i]) < 2 or len(pieces[j]) < 2:
                    continue
                for a in (pieces[i][0], pieces[i][-1]):
                    for b in (pieces[j][0], pieces[j][-1]):
                        d = _haversine_m(a[1], a[0], b[1], b[0])
                        if d > max_gap:
                            max_gap = d
        case = "distant" if max_gap > 1000.0 else "contiguous"
    emit("WATER.MERGE", req=["REQ-0009"], detail={
        "case": case,
        "lines": len(result),
        "points": len(result[0].coords) if result else 0,
        "input_features": len(features),
    })


# --- REQ-0010: слияния ---

def prove_find_confluences(args, result):
    for key, items in (result or {}).items():
        for item in items:
            emit("WATER.CONFLUENCE", req=["REQ-0010"], detail={
                "line": key,
                "with": item.get("with"),
                "dist_m": item.get("dist_m"),
                "dist_m_lt": item.get("dist_m"),
                "entries_gte": len(items),
                "kind": item.get("kind"),
            })


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:nearest_coast_m": prove_nearest_coast_m,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert. Лог снимается проферами."""

from __future__ import annotations

import numpy as np

from geosite import water


def _valley_grid(slope_deg: float = 30.0, n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _flat_grid(n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    return DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat():
    g = _flat_grid()
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_gentle_valley():
    g = _valley_grid(10.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_loop_u_shape():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def _feature(name, coords, kind="river", tags=None, osm_id=1, hidden_share=None):
    f = water.Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    f.hidden_share = hidden_share
    return f


def test_scenario_measure_mostly_hidden_line():
    """Река, у которой 90% метров в трубе: kind=culvert, visible=false."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon + 0.001 * k, lat) for k in range(10)]
    f = _feature("Fleet", coords, tags={"tunnel": "culvert", "waterway": "river"},
                 osm_id=101, hidden_share=0.9)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_mostly_surface_line():
    """Река с коротким засыпанным участком (10%): остаётся рекой, visible=true."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon + 0.001 * k, lat) for k in range(10)]
    f = _feature("Moselle", coords, tags={"waterway": "river"}, osm_id=102, hidden_share=0.1)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_tidal_river():
    """Приливная река с тегом tidal=yes: правило 2, medium."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.02 + 0.002 * k, lat + 0.0005 * k) for k in range(15)]
    f = _feature("Thames", coords, tags={"waterway": "river", "tidal": "yes"}, osm_id=103)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_canal():
    """Канал: течения нет, правило 0."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.01 + 0.002 * k, lat) for k in range(10)]
    f = _feature("Canal", coords, kind="canal", tags={"waterway": "canal"}, osm_id=104)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_short_creek_same_mountain():
    """Короткий ручей (длина в круге 2 км < 500 м): вход и выход в одной горе —
    причина «короткий кусок», уверенность low."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.002 + 0.0005 * k, lat) for k in range(4)]
    f = _feature("Creek", coords, kind="stream", tags={"waterway": "stream"}, osm_id=105)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_creek_outside_2km_circle():
    """Русло не входит в круг 2 км: причина «вне круга выборки», гор нет."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.05 + 0.002 * k, lat) for k in range(6)]
    f = _feature("FarCreek", coords, kind="stream", tags={"waterway": "stream"}, osm_id=106)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_long_river_different_mountains():
    """Длинное русло через участок: вход и выход в разных горах, нарушения нет."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.03 + 0.004 * k, lat) for k in range(16)]
    f = _feature("LongRiver", coords, tags={"waterway": "river"}, osm_id=107)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_coast_distance():
    """Расстояние до берега по линии из многих вершин: ближайшая вершина в середине линии."""
    payload = {"elements": [{"type": "way", "id": 1, "tags": {"natural": "coastline"},
                             "geometry": [{"lat": 51.5 + 0.001 * k, "lon": -0.10}
                                          for k in range(100)]}]}
    water.nearest_coast_m(payload, 51.55, -0.10)


def test_scenario_merge_contiguous():
    a = _feature("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=11)
    b = _feature("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=12)
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = _feature("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=21)
    b = _feature("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=22)
    water.merge_by_name([a, b])


def test_scenario_merge_different_rivers():
    a = _feature("A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=31)
    b = _feature("B", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=32)
    water.merge_by_name([a, b])


def test_scenario_confluence_y():
    a = _feature("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=41)
    b = _feature("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=42)
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site_xy, crs=32630, radius_m=5000)
>>>

<<<FILE bugs.json
{}
>>>

