<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 66051, "completion_tokens": 12581, "total_tokens": 78632, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01619815, "allowance": 0.01619815, "tokens": {"input": 66051, "output": 12581, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Склейка по имени: подряд идущие куски одной реки сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); куски с большим разрывом остаются отдельными линиями; у каждой линии поле ways равно числу кусков, из которых она состоит.",
    "source": "docs water.merge_by_name: «Подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше max_gap_m; иначе линия остаётся отдельной»; README: «линии сначала склеиваются по имени, и только потом измеряются»",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки дают одну линию с ways=2.",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.lines": 1, "detail.ways0": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Два куска одной реки (оба с именем R) с разрывом больше 150 м остаются двумя линиями, и у каждой ways=1 — число её собственных кусков.",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.lines": 2, "detail.name0": "R", "detail.name1": "R", "detail.ways0": 1, "detail.ways1": 1}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Куски A, B, C одной реки: C стыкуется с A, B стыкуется с C только со стороны, уже занятой A. Итог: линия A+C (ways=2) и отдельная однокусная линия B с ways=1.",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.lines": 2, "detail.name0": "R", "detail.name1": "R", "detail.ways0": 2, "detail.ways1": 1}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Скрытая вода: труба — свойство всей линии, а не ближайшего куска: hidden_share ≥ 0.8 → kind: culvert и visible: false; река с коротким засыпанным участком (hidden_share < 0.8) остаётся видимой рекой, даже если ближайший кусок помечен tunnel=culvert.",
    "source": "README: «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска: иначе поверхностная река с коротким тоннелем становится трубой»",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share=0.93 получает kind=culvert и visible=false.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": "culvert", "detail.visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share=0.10 и тегом tunnel=culvert у ближайшего куска остаётся kind=river и visible=true.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": "river", "detail.visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Приливность и теги склейки: теги берутся у куска, ближайшего к участку (приливность — свойство места); тег tidal=yes у ближайшего куска попадает в теги склеенной линии.",
    "source": "README: «теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку»",
    "claims": [
      {
        "id": "C1",
        "text": "Склейка двух кусков T (ближайший к участку — приливной) несёт tidal=yes в тегах линии.",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.tidal": "yes"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Приливная река у участка: flow_rule=2, flow_confidence=medium, tidal=true.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.flow_rule": 2, "detail.flow_confidence": "medium", "detail.tidal": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м (шаг 50 м, предел 3 км в каждую сторону); сторона без подъёма за 3 км — упор в предел (capped_sides + 1, сторона = 3000 м); оба борта упёрлись → closure_index null, closure_reason flat_valley; enclosure = mean(hills)/(width/2); closure_index = enclosure/(1+enclosure); высота борта — максимум превышения по всему профилю до конца замера; уверенность low при упоре или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md (формула и пороги зафиксированы, ТЗ W1)",
    "claims": [
      {
        "id": "C1",
        "text": "V-образная долина со склонами 30°: closure_index ≥ 0.7, width_capped false.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: оба борта упёрлись в предел (по 3000 м, ширина 6000 м), closure_index null, reason flat_valley.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": null, "detail.closure_reason": "flat_valley", "detail.capped_sides": 2, "detail.width_m": 6000.0}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Высота борта — максимум по всему профилю до конца замера: если за найденным порогом 20 м есть плато ещё на 60 м выше, максимум борта должен отразить плато (≥ 40 м над водой), а не значение в точке первого подъёма.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.max_hill": {"gte": 40.0}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Правило уверенности соблюдено на всех замерах врат: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.conf_rule_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.DONE", "detail.conf_rule_ok": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния: точки пересечения разных водотоков и общие узлы; близкие точки одной пары схлопываются; слияние ищется у всех кусков одной реки (ключ — uid куска); на линию не больше 5 ближайших.",
    "source": "docs water.find_confluences (W3); README: «у реки одна запись, слияния собираются по всем её кускам»",
    "claims": [
      {
        "id": "C1",
        "text": "Y-образное соединение реки и притока даёт ровно одну запись слияния.",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.count": 1}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Двойное пересечение двух линий даёт две записи с разными расстояниями.",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.count": 2, "detail.distinct_dists": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Слияние на дальнем куске разорванной реки находится: запись у куска, ключом которого является uid (содержит #), не меньше одной.",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.by_uid": true, "detail.count": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Петля — свойство русла, а не участка: ratio = длина по руслу / разрыв, петля только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью кольца ≥ 0.05·gap²; положение участка — отдельное поле site_position (inside / outside_convex / outside_concave); кандидаты ограничены точками ближе 8 км от участка.",
    "source": "README (петля или изгиб), docs water._detect_loop (R4)",
    "claims": [
      {
        "id": "C1",
        "text": "U-образное русло: петля найдена (is_loop=true), gap < 1100 м, along > 1500 м.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.gap_m": {"lt": 1100.0}, "detail.along_m": {"gt": 1500.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямая линия: петли нет (результат None).",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Кольцо с перешейком: участок в центре кольца → site_position inside; участок снаружи кольца → site_position outside_*; положение участка соответствует тому, лежит ли он внутри замкнутого контура (проверяется в провeре независимо, лучом по контуру из точек входа).",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.origin_inside": true, "detail.pos": "inside"}, "min": 1},
          {"match": {"event": "LOOP.DONE", "detail.origin_inside": false, "detail.pos": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Петля в 40 км от участка не попадает в результат: кандидаты ограничены окрестностью участка.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Направление течения: пять правил выбора; правило 5 («рельеф молчит») применяется, когда уклон по рельефу не читается; причина записывается в dem_reason, а не выдаётся за измерение.",
    "source": "README: «уклон рельефа регрессией по длине (±2 км) с dem_slope_snr; пять правил выбора»; «у Темзы в городе уклон по DSM не читается (dem_reason: no_dem_values), и это записано, а не выдано за измерение»",
    "claims": [
      {
        "id": "C1",
        "text": "Без DEM и без тегов направления: правило 5, flow_chosen взят у OSM, dem_reason записан (не отсутствует).",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.flow_rule": 5, "detail.dem_reason": {"in": ["no_dem", "no_dem_values", "flat"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени, остаётся кусок, ближайший к участку, число кусков пишется в pieces.",
    "source": "docs water._one_entry_per_name: «одна река — одна запись… число кусков пишется в pieces»",
    "claims": [
      {
        "id": "C1",
        "text": "Два разорванных куска реки R в радиусе участка после measure_water дают одну запись с pieces=2 и именем R.",
        "expect": [
          {"match": {"event": "MEASURE_WATER.DONE", "detail.entries": 1, "detail.pieces0": 2, "detail.name0": "R"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Отношения OSM: кусок без своего имени получает имя отношения (и метку _rel); куски дальше keep_factor·radius от участка выбрасываются.",
    "source": "README: «кусок без своего имени получает имя отношения»; docs water.relation_ways: «Куски дальше keep_factor * radius от участка выбрасываются»",
    "claims": [
      {
        "id": "C1",
        "text": "Анонимный кусок из отношения получает имя отношения «Тест» и метку _rel=99.",
        "expect": [
          {"match": {"event": "RELWAYS.DONE", "detail.name0": "Тест", "detail.rel0": "99"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Из двух кусков отношения (ближний id=1, дальний id=2 за сотни км) остаётся только id=1.",
        "expect": [
          {"match": {"event": "RELWAYS.DONE", "detail.ids": [1]}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Члены отношения-линии не помечаются замкнутыми: closed=true только если геометрия самого куска образует кольцо.",
    "source": "тест test_relation_closed_flag_only_for_rings; смысл поля closed: иначе линейный член читается как полигон и раздувает площадь воды",
    "claims": [
      {
        "id": "C1",
        "text": "У линейного члена отношения closed=false, у кольцевого closed=true — в одном вызове parse_features.",
        "expect": [
          {"match": {"event": "PARSE.CLOSED", "detail.closed": [false, true]}, "min": 1}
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


def _origin_inside_closed(pts):
    """Независимая проверка: лежит ли начало координат внутри контура из точек pts."""
    ring = np.asarray(pts, dtype=float)
    if len(ring) < 3:
        return False
    if not np.allclose(ring[0], ring[-1]):
        ring = np.vstack([ring, ring[0]])
    inside = False
    x, y = 0.0, 0.0
    n = len(ring)
    for i in range(n - 1):
        x1, y1 = ring[i]
        x2, y2 = ring[i + 1]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


def prove_merge(args, result):
    lines = result if isinstance(result, list) else []
    detail = {
        "lines": len(lines),
        "ways0": lines[0].ways if lines else None,
        "ways1": lines[1].ways if len(lines) > 1 else None,
        "name0": lines[0].name if lines else None,
        "name1": lines[1].name if len(lines) > 1 else None,
        "tidal": lines[0].tags.get("tidal") if lines else None,
    }
    emit("MERGE.RESULT", req=["REQ-0001", "REQ-0003"], detail=detail)


def prove_measure(args, result):
    if result is None:
        return
    detail = {
        "kind": result.kind,
        "visible": result.visible,
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "tidal": result.tidal,
        "dem_reason": result.dem_reason,
        "hidden_share": result.hidden_share,
    }
    emit("MEASURE.DONE", req=["REQ-0002", "REQ-0003", "REQ-0007"], detail=detail)


def prove_mouth(args, result):
    if result is None:
        return
    detail = {
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "width_capped": result.get("width_capped"),
        "capped_sides": result.get("capped_sides"),
        "width_m": result.get("width_m"),
        "max_hill": max(result.get("left_hill_m") or 0.0, result.get("right_hill_m") or 0.0),
    }
    # независимая проверка правила уверенности из docs/calc/water_mouth.md
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0) or 0
    conf = result.get("closure_confidence")
    if capped >= 2:
        ok = conf == "low"
    elif capped > 0 or (enc is not None and enc < 0.05):
        ok = conf == "low"
    elif enc is not None and enc >= 0.2:
        ok = conf == "high"
    else:
        ok = conf == "medium"
    detail["conf_rule_ok"] = bool(ok)
    emit("MOUTH.DONE", req=["REQ-0004"], detail=detail)


def prove_confluences(args, result):
    for uid, items in (result or {}).items():
        dists = sorted(it["dist_m"] for it in items)
        detail = {
            "uid": uid,
            "count": len(items),
            "distinct_dists": len(dists) >= 2 and len(set(dists)) == len(dists),
            "sorted": dists == sorted(dists),
            "by_uid": "#" in str(uid),
        }
        emit("CONFLUENCE.LINE", req=["REQ-0005"], detail=detail)


def prove_loop(args, result):
    detail = {"none": result is None}
    if result is not None:
        pts = args.get("pts")
        detail.update({
            "is_loop": result.get("is_loop"),
            "gap_m": result.get("gap_m"),
            "along_m": result.get("along_m"),
            "pos": result.get("site_position"),
            "origin_inside": _origin_inside_closed(pts) if pts is not None else None,
        })
    emit("LOOP.DONE", req=["REQ-0006"], detail=detail)


def prove_measure_water(args, result):
    detail = {
        "entries": len(result or []),
        "pieces0": result[0].pieces if result else None,
        "name0": result[0].name if result else None,
    }
    emit("MEASURE_WATER.DONE", req=["REQ-0008"], detail=detail)


def prove_relation_ways(args, result):
    detail = {
        "ids": [el.get("id") for el in (result or [])],
        "name0": (result[0]["tags"].get("name") if result else None),
        "rel0": (result[0]["tags"].get("_rel") if result else None),
    }
    emit("RELWAYS.DONE", req=["REQ-0009"], detail=detail)


def prove_parse(args, result):
    emit("PARSE.CLOSED", req=["REQ-0010"], detail={"closed": [bool(f.closed) for f in result]})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:parse_features": prove_parse,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для снятия лога: только вызовы кода проекта, без assert."""
import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_merge_two_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_distant_pieces():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_three_pieces_greedy():
    # C стыкуется с A; B стыкуется с C только со стороны, уже занятой A
    a = make("R", [(-0.100, 51.50), (-0.095, 51.50)], osm_id=1)
    c = make("R", [(-0.0951, 51.50), (-0.090, 51.50)], osm_id=3)
    b = make("R", [(-0.0952, 51.50), (-0.085, 51.50)], osm_id=2)
    water.merge_by_name([a, b, c])


def test_scenario_merge_tags_near_site():
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"}, osm_id=2)
    water.merge_by_name([tidal, dry], near=(51.50, -0.10))


def test_scenario_measure_buried_and_open():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_tidal_rule2():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=5)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_measure_no_dem_rule5():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river"}, osm_id=6)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_mouth_higher_beyond_threshold():
    # склон 30° до 1200 м от оси, дальше плато ещё на 60 м выше
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.minimum(np.abs(xx), 1200.0) * np.tan(np.radians(30.0)) \
        + np.where(np.abs(xx) > 1200.0, 60.0, 0.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_confluence_y():
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_double_crossing():
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_second_chunk():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    water.find_confluences(merged, site_xy=site, epsg=32630, clip_m=8000.0)


def _circle_with_neck(radius_m=1200.0, neck_m=250.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius_m * np.sin(a), radius_m * (1 - np.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    return np.array(pts)


def test_scenario_loop_u_shape():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_positions():
    ring = _circle_with_neck()
    water._detect_loop(ring - np.array([0.0, 1200.0]))     # участок в центре кольца
    water._detect_loop(ring - np.array([0.0, -600.0]))     # участок снаружи кольца


def test_scenario_loop_far():
    ring = _circle_with_neck() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    pts = np.vstack([straight, ring])
    water._detect_loop(pts, near_site_m=3000.0)


def test_scenario_measure_water_one_entry():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.098, 51.50))
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": -0.100, "lat": 51.50}, {"lon": -0.099, "lat": 51.50}]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": -0.0965, "lat": 51.50}, {"lon": -0.096, "lat": 51.50}]},
    ]}
    water.measure_water(51.50, -0.098, epsg=32630, grid=None, site_xy=site,
                        radius_m=8000, payload=payload, allow_network=False)


def test_scenario_relation_ways(monkeypatch, tmp_path):
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 99,
                                  "tags": {"waterway": "river", "name": "Тест"},
                                  "members": [{"type": "way", "ref": 1, "role": "main_stream"},
                                              {"type": "way", "ref": 2, "role": "main_stream"}]}]}
        return {"elements": [
            {"type": "way", "id": 1, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 56.33}, {"lon": 44.01, "lat": 56.335}]},
            {"type": "way", "id": 2, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 54.0}, {"lon": 44.01, "lat": 54.005}]},
        ]}

    monkeypatch.setattr(w, "_ask", fake_ask)
    w.relation_ways(56.33, 44.01, 8000)


def test_scenario_parse_closed():
    payload = {"elements": [
        {"type": "relation", "id": 7, "tags": {"waterway": "river", "name": "R"},
         "members": [
             {"type": "way", "role": "main_stream",
              "geometry": [{"lon": 0.0, "lat": 0.0}, {"lon": 0.01, "lat": 0.0}]},
             {"type": "way", "role": "outer",
              "geometry": [{"lon": 0.0, "lat": 0.0}, {"lon": 0.01, "lat": 0.0},
                           {"lon": 0.01, "lat": 0.01}, {"lon": 0.0, "lat": 0.0}]},
         ]},
    ]}
    water.parse_features(payload)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C2": "merge_by_name: счётчик кусков линии считается как len(items) - len(rest) в момент добавления. После первой линии rest уже короче на все израсходованные куски, поэтому последняя (однокусная) линия получает ways, равный общему числу кусков реки: в сценарии с двумя кусками через большой разрыв вторая линия получает ways=2 вместо 1. Требование «иначе линия остаётся отдельной» соблюдено, но ways отдельной линии завышен — это поле попадает в метрики (MergedLine.ways).",
  "REQ-0001#C3": "Тот же дефект счётчика на трёх кусках: линия B, состоящая из одного куска (стык с C занят куском A, сшить нельзя), получает ways=3 вместо 1."
}
>>>
