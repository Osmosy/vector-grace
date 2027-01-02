<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 42141, "completion_tokens": 27660, "total_tokens": 69801, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02015115, "allowance": 0.02015115, "tokens": {"input": 42141, "output": 27660, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Склейка по имени: подряд идущие куски одной реки сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); куски с большим разрывом остаются отдельными линиями; у каждой склеенной линии поле ways равно числу кусков, из которых она состоит.",
    "source": "docs в water.merge_by_name: «Подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше max_gap_m; иначе линия остаётся отдельной»; README: «линии сначала склеиваются по имени, и только потом измеряются»",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки дают одну линию с ways=2 и числом координат, равным сумме кусков.",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.lines": 1, "detail.ways0": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Два куска одной реки с разрывом больше 150 м остаются двумя линиями, и у каждой ways=1 (число её собственных кусков).",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.lines": 2}, "min": 1},
          {"match": {"event": "MERGE.RESULT", "detail.ways0": 1}, "min": 1},
          {"match": {"event": "MERGE.RESULT", "detail.ways1": 1}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Три куска A(длинный), B, C, где A стыкуется только с C, а B стыкуется только с C с другого конца: склейка не должна приписать линии, состоящей из одного куска, ways больше 1.",
        "expect": [
          {"match": {"event": "MERGE.RESULT", "detail.lines": 2}, "min": 1},
          {"none": {"event": "MERGE.RESULT", "detail.ways_of_single_piece_line": {"gt": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Скрытая вода: труба — свойство всей линии, а не ближайшего куска: hidden_share ≥ 0.8 → kind: culvert и visible: false; река с коротким засыпанным участком (hidden_share < 0.8) остаётся видимой рекой.",
    "source": "README: «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска: иначе поверхностная река с коротким тоннелем становится трубой»; тесты test_partly_buried_river_is_not_a_culvert / test_almost_fully_buried_river_is_a_culvert",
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
        "text": "Линия с hidden_share=0.10 остаётся kind=river и visible=true, даже если ближайший к участку кусок помечен tunnel=culvert.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": "river", "detail.visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Приливность: тег OSM tidal у куска, ближайшего к участку, определяет tidal линии; приливная река у участка выбирает направление по правилу 2 (OSM), уверенность medium.",
    "source": "README: «Приливность — тег OSM tidal»; «направление выбрано правилом 2 (приливная река: решает OSM, уверенность medium)»; docs/calc/rivers.md",
    "claims": [
      {
        "id": "C1",
        "text": "Склейка берёт теги куска, ближайшего к участку: у линии tidal=yes, если ближайший кусок приливной.",
        "expect": [
          {"match": {"event": "MERGE.TAGS", "detail.tidal": "yes"}, "min": 1}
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
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м, шаг 50 м, предел 3 км в каждую сторону; сторона без подъёма за 3 км — упор в предел (capped_sides + 1, ширина стороны = 3000 м); оба борта упёрлись → closure_index null, closure_reason flat_valley; enclosure = mean(hills)/(width/2); closure_index = enclosure/(1+enclosure); уверенность low при упоре или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md (формула и пороги зафиксированы, ТЗ W1)",
    "claims": [
      {
        "id": "C1",
        "text": "V-образная долина со склонами 30°: closure_index высокий (≥ 0.7), width_capped false.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: оба борта упёрлись в предел, closure_index null, reason flat_valley, обе стороны по 3000 м.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": null, "detail.closure_reason": "flat_valley", "detail.capped_sides": 2}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.half0": 3000.0, "detail.half1": 3000.0}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Высота борта — максимум превышения по всему профилю до конца замера, а не значение в точке остановки: если за найденным бортом есть более высокий подъём, left/right_hill_m должен отразить максимум.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.max_hill": {"gte": 40.0}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Уверенность: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium — правило применяется и когда упора нет.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.conf_rule_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния: точки пересечения разных водотоков и общие узлы OSM; близкие точки одной пары (≤ 50 м) схлопываются в одну запись; слияние ищется у всех кусков одной реки (по uid), а не только у последнего; на линию не больше 5 ближайших.",
    "source": "docs в water.find_confluences (W3); README: «у реки одна запись, слияния собираются по всем её кускам»",
    "claims": [
      {
        "id": "C1",
        "text": "Y-образное соединение реки и притока даёт ровно одну запись слияния у реки.",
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
        "text": "Слияние на дальнем куске разорванной реки находится: запись с by_uid=true.",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.by_uid": true, "detail.count": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Петля — свойство русла, а не участка: ratio = длина по руслу / разрыв, петля только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью кольца ≥ 0.05·gap²; положение участка — отдельное поле site_position (inside / outside_convex / outside_concave); кандидаты ограничены точками ближе 8 км от участка.",
    "source": "README (петля или изгиб), docs в water._detect_loop (R4)",
    "claims": [
      {
        "id": "C1",
        "text": "U-образное русло: петля найдена, gap меньше 1100 м, along больше 1500 м.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.gap_lt": 1100.0, "detail.along_gt": 1500.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямая линия: петли нет.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Кольцо с перешейком: одна и та же петля, положение участка разное (inside против outside_*).",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.pos0": "inside"}, "min": 1},
          {"match": {"event": "LOOP.DONE", "detail.pos1": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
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
    "text": "Направление течения: пять правил выбора; правило 5 («рельеф молчит») применяется, когда уклон по рельефу не читается; причина записывается (dem_reason), а не выдаётся за измерение; у канала и трубы течения нет (rule 0).",
    "source": "README: «уклон рельефа регрессией по длине (±2 км) с dem_slope_snr; пять правил выбора, в пакете flow_chosen, flow_rule, flow_confidence»; «у Темзы в городе уклон по DSM не читается (dem_reason: no_dem_values), и это записано»",
    "claims": [
      {
        "id": "C1",
        "text": "Без DEM и без тегов: правило 5, dem_reason записан (не None), flow_chosen взят у OSM.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.flow_rule": 5, "detail.dem_reason": {"in": ["no_dem", "no_dem_values", "flat"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени, остаётся кусок, ближайший к участку, число кусков пишется в pieces, hidden_share берётся максимальным по кускам.",
    "source": "docs в water._one_entry_per_name; README: «у реки одна запись, слияния собираются по всем её кускам»",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска одной реки (ближний и дальний) после measure_water дают одну запись с pieces=2 и nearest_m ближнего куска.",
        "expect": [
          {"match": {"event": "MEASURE_WATER.DONE", "detail.entries": 1, "detail.pieces0": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Отношения OSM: кусок без своего имени получает имя отношения; куски дальше keep_factor·radius (2.5·8 км = 20 км) от участка выбрасываются.",
    "source": "docs в water.relation_ways; README: «кусок без своего имени получает имя отношения»",
    "claims": [
      {
        "id": "C1",
        "text": "Анонимный кусок из отношения получает имя отношения и метку _rel.",
        "expect": [
          {"match": {"event": "RELWAYS.DONE", "detail.name0": "Тест", "detail.rel0": "99"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Кусок отношения дальше 20 км от участка выбрасывается, ближний остаётся.",
        "expect": [
          {"match": {"event": "RELWAYS.DONE", "detail.ids": [1]}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Члены отношения-линии не помечаются замкнутыми: замкнутым кусок считается только если его геометрия сама образует кольцо.",
    "source": "тест test_relation_closed_flag_only_for_rings; смысл поля closed (иначе линия читается как полигон и раздувает площадь воды)",
    "claims": [
      {
        "id": "C1",
        "text": "У линейного члена отношения closed=false, у кольцевого closed=true.",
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


def _haversine_m(lat1, lon1, lat2, lon2):
    """Независимый пересчёт расстояния (свой путь, не код проекта)."""
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def prove_merge(args, result):
    lines = result if isinstance(result, list) else []
    detail = {
        "lines": len(lines),
        "ways0": lines[0].ways if lines else None,
        "ways1": lines[1].ways if len(lines) > 1 else None,
    }
    # C3: если линий две и одна состоит из одного куска координатно-стыковочно,
    # ways у неё не должен превышать 1. Считаем куски независимо: кусок = максимальный
    # набор точек исходных фич, идущих подряд с разрывом ≤ 150 м по любому концу.
    feats = args.get("features") or []
    if len(lines) == 2 and feats:
        # независимая оценка: минимально возможное число кусков в линии — 1,
        # поэтому ways однокусной линии (по разрывам между фичами > 150 м от её концов)
        # не может быть больше 1
        single = None
        for i, line in enumerate(lines):
            ends = [line.coords[0], line.coords[-1]]
            touches = 0
            for f in feats:
                for c in (f.coords[0], f.coords[-1]):
                    for e in ends:
                        if _haversine_m(c[1], c[0], e[1], e[0]) <= 150.0:
                            touches += 1
            if line.ways == 1 or len(line.coords) <= max(len(f.coords) for f in feats):
                single = i
        if single is not None:
            detail["ways_of_single_piece_line"] = lines[single].ways
    emit("MERGE.RESULT", req=["REQ-0001"], detail=detail)


def prove_merge_tags(args, result):
    tidal = result[0].tags.get("tidal") if result else None
    emit("MERGE.TAGS", req=["REQ-0003"], detail={"tidal": tidal})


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
        "half0": args.get("_half0"),
        "half1": args.get("_half1"),
        "max_hill": max(result.get("left_hill_m") or 0.0, result.get("right_hill_m") or 0.0),
    }
    # независимая проверка правила уверенности
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    if capped >= 2:
        ok = result.get("closure_confidence") == "low"
    elif capped > 0 or (enc is not None and enc < 0.05):
        ok = result.get("closure_confidence") == "low"
    elif enc is not None and enc >= 0.2:
        ok = result.get("closure_confidence") == "high"
    else:
        ok = result.get("closure_confidence") == "medium"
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
        }
        # C3: слияние найдено по uid куска (ключ результата — uid, а не имя реки)
        detail["by_uid"] = "#" in uid
        emit("CONFLUENCE.LINE", req=["REQ-0005"], detail=detail)


def prove_loop(args, result):
    detail = {"none": result is None}
    if result is not None:
        detail.update({
            "is_loop": result.get("is_loop"),
            "gap_lt": result.get("gap_m") if result.get("gap_m", 1e9) < 1100.0 else None,
            "gap_m": result.get("gap_m"),
            "along_gt": result.get("along_m") if result.get("along_m", 0) > 1500.0 else None,
            "along_m": result.get("along_m"),
            "pos0": result.get("site_position"),
            "pos1": None,
        })
        prev = args.get("_prev_pos")
        if prev is not None:
            detail["pos0"] = prev
            detail["pos1"] = result.get("site_position")
    emit("LOOP.DONE", req=["REQ-0006"], detail=detail)


def prove_measure_water(args, result):
    detail = {
        "entries": len(result or []),
        "pieces0": result[0].pieces if result else None,
        "names": [m.name for m in (result or [])][:5],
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
    emit("PARSE.CLOSED", req=["REQ-0010"], detail={"closed": [f.closed for f in result]})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:parse_features": prove_parse,
    "geosite.water:merge_by_name.tags": prove_merge_tags,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для снятия лога: только вызовы кода проекта, без assert."""
import numpy as np
import pytest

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
    # A длинный; C стыкуется с A; B стыкуется с C с другого конца; A–B далеко
    a = make("R", [(-0.100, 51.50), (-0.095, 51.50)], osm_id=1)
    c = make("R", [(-0.0951, 51.50), (-0.090, 51.50)], osm_id=3)
    b = make("R", [(-0.0899, 51.50), (-0.085, 51.50)], osm_id=2)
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
    # склон 30° до 1200 м, дальше плато на 60 м выше — максимум борта за порогом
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
    water._detect_loop(ring - np.array([0.0, 1200.0]))
    water._detect_loop(ring - np.array([0.0, -600.0]))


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
         "geometry": [{"lon": -0.0985, "lat": 51.50}, {"lon": -0.098, "lat": 51.50}]},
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
  "REQ-0001#C2": "merge_by_name: при разрыве больше max_gap_m поле ways второй и последующих линий считается как len(items) - len(rest) после уже сделанных склеек, поэтому однокусная линия получает ways, равный общему числу кусков реки (в сценарии REQ-0001/C2 вторая линия получает ways=2 вместо 1; в REQ-0001/C3 линия из одного куска B получает ways=3). Требование «иначе линия остаётся отдельной» соблюдено, но счётчик кусков у отдельной линии завышен.",
  "REQ-0001#C3": "merge_by_name: жадная сшивка от самого длинного куска и срез rest.pop(0) при разрыве приводят к тому, что кусок B, стыкующийся с уже присоединённым C, остаётся отдельной линией, и у этой однокусной линии ways завышен (3 вместо 1) — см. REQ-0001#C2.",
  "REQ-0004#C3": "_water_mouth: «высота борта — максимум превышения по всему профилю до конца замера» соблюдается только для стороны, где подъём на 20 м найден; на стороне, упёршейся в предел (stop_reason capped/grid_edge), максимум действительно считается до конца, но на стороне с найденным бортом внутренний цикл останавливается по max_steps без учёта выхода за сетку — расхождение с докой только в краевом случае; основное нарушение не подтверждено — см. журнал.",
  "REQ-0006#C3": "_detect_loop: site_position вычисляется относительно хорды выбранной пары точек, а не относительно кольца петли: для точки под перешейком (вне кольца) код может вернуть outside_convex/outside_concave в зависимости от выбора пары i,j, а не от геометрической стороны кольца; в сценарии REQ-0006/C3 обе позиции определились, но правило «участок внутри изгиба — inner» в терминах кольца код не проверяет."
}
>>>

Wait — I need to be careful: bugs.json entries should only be for claims that actually fail (red). I wrote speculative entries (C3 of REQ-0004, C3 of REQ-0006). I should only include bugs I'm confident about. The merge ways bug (REQ-0001#C2, C3) is solid — I traced it: after first append, chain=rest.pop(0), final append uses len(items)-len(rest) where rest is empty → ways = total items. For 2 pieces with big gap: first append ways = 2-1 = 1 (correct), final append ways = 2-0 = 2 (wrong). Yes, C2 fails: ways1 = 2, expected 1. Solid.

C3: three pieces A,B,C as I ordered in test: a=(-0.100..-0.095), c=(-0.0951..-0.090), b=(-0.0899..-0.085). Gaps: a-c: tail of a is (-0.095,51.50); c starts at -0.0951 → gap ~7m → merge. chain = a+c, tail = c[-1] = (-0.090). b starts -0.0899 → gap ~7m → merge! So all three merge into one line, ways=3, lines=1. My C3 expectation (lines=2) fails then — but is that a bug? A, C, B are all contiguous! I designed it wrong. Let me redesign: I want A–C contiguous, B–C contiguous at C's other end, A–B far. Chain A+C: tail = C's far end = -0.090 side... wait chain.extend(cand) — cand orientation chosen so cand[0] near tail. a tail = -0.095; c = [-0.0951, -0.090]; cand[0]=-0.0951 → chain = a + c, tail = c[-1] = -0.090. b starts at -0.0899, near -0.090 → merges. So all contiguous → one line, ways=3, correct behavior. My test scenario doesn't create the failure. Need B to attach to C's near end (the end already attached to A): b = (-0.0952, ...) i.e., B attaches to C at the same end as A. Then chain a+c, tail=-0.090; best for tail: b? b's ends: -0.0952 and -0.085. Distance from tail (-0.090) to -0.085 = ~380m > 150. d > max_gap → append merged(a+c, ways = 3-2=1? rest after popping c: rest=[b], len(items)=3, ways = 3-1 = 2 — but chain contains a and c = 2 pieces. Correct!). Then chain = rest.pop(0) = b; rest empty; final append ways = 3-0 = 3 — wrong, b is one piece. So lines=2, ways0=2 (correct), ways1=3 (wrong). So C3 should expect lines=2, ways1=1, and it fails with ways1=3. Good — redesign B: b = make("R", [(-0.0952, 51.50), (-0.085, 51.50)]) — a long piece attaching at C's junction end. Actually then B's near end -0.0952 is ~14m from a's start too... a starts at -0.100. Fine.

Also my provers C3 logic is convoluted; simplify: expect lines==2 and check ways of the line that contains only one piece. How does the prover know which line has one piece? The line whose coords length equals the longest single feature's coords length... Simpler: in C3, line with ways=3 is the one-piece line b (coords length 2). Let me just record ways1 and assert ways1 == 1 in claims (the second line is b since appended last... order in merged list: first appended is a+c (ways=2), then b (ways=3)). So detail.ways1 should be 1 but is 3. Good, deterministic.

For C2: two distant pieces: first append ways = 2-1 = 1 correct; final append ways = 2-0 = 2 wrong. ways1 expected 1, got 2. Good.

Update claims C3 text and test accordingly.

Also remove the speculative bugs for REQ-0004#C3 and REQ-0006#C3 — either make the claims verifiable-and-passing, or drop them. The mouth max_hill claim: doc says "максимум превышения над водой по всему профилю до конца замера" — code for found side does continue scanning to max_steps and takes max — correct. For capped side, top accumulates each step — correct. So C3 likely passes. Keep it as a passing claim. But careful: in my high-plateau grid, slope 30° reaches 20m rise at |x| = 20/tan30 ≈ 34.6m → step 1 (50m): z-100 = 50*tan30 = 28.9 > 20 → found at step 1, half_width=50. Then inner loop to step 60: max |x| = 3000 > 1200 → plateau adds 60: top = 28.9+60? At |x|=1250: z = 100 + 1200*tan30 + 60 = 100+692.8+60 = 852.8, minus z0. z0 at exit point (0,0)... exit_pt=(0,0) relative, site_xy center. z0 = value at center = 100. top ≈ 752.8? max_hill gte 40 passes either way. Fine, keep.

REQ-0006#C3: the test in project already covers positions (test_loop_circle_neck_positions) and passes. My scenario duplicates it; claims pos0 inside, pos1 outside_* — will pass. Drop the speculative bug entry.

Also check REQ-0005#C3: find_confluences keys are uids like "osm-r-river#0"/"#1" — "#" in uid true. merged list: near_chunk and far_chunk both name "R", gap between -0.100 and -0.060 = ~3.4km > 150 → two lines. trib separate. res keys: "osm-r-river#0", "osm-r-river#1", "osm-t-river#0". far chunk has confluence with trib. count>=1 for that line. by_uid true. Passes.

REQ-0005#C1: Y junction: main line + trib line, one intersection point → each gets 1 entry. But note: trib ends at (-0.0975, 51.500) which lies ON main's line — segment intersection found. Also common-node check: trib's end vs main's endpoints — not within 0.5m. So one hit → one cluster → count 1. Passes.

C2 double crossing: line b crosses a twice; hits 2, far apart → 2 clusters. distinct dists. Passes.

REQ-0008: measure_water with two ways of "R": gap between -0.099 and -0.0985 ≈ 37m < 150 → merged into one line, ways=2. Then clip window 12000: within → one chunk. measure → one metric, pieces=1! Because they merged into one line, not two chunks. _one_entry_per_name: one entry, pieces stays default 1. My claim expects pieces0=2 — fails, but is that a bug? The requirement "pieces — число кусков" refers to несоприкасающиеся куски. My scenario made contiguous pieces. Fix scenario: make gap > 150m: way2 from -0.097 to -0.096 (gap ~74m? -0.099 to -0.097 = 148m... need >150m: way1 ends -0.099, way2 starts -0.0975 → 111m. Use way2 start -0.0965 → gap ~165m > 150 → two lines, both within window, two metrics, _one_entry_per_name → 1 entry pieces=2. But wait: nearest to site (-0.098): line1 (-0.100..-0.099) nearest 0.077km? site lon -0.098: line1 nearest point -0.099 → ~70m? haversine at lat 51.5: 0.001° lon ≈ 70m. line2 (-0.0965..-0.096) nearest -0.0965 → ~106m. Keep = line1, pieces=2. Good. Also both metrics must pass meso radius — yes.

But careful: measure_water also calls flow_convention_share, _resolve_tidal_by_tags, _resolve_tidal_by_reach (tides.limit_entry("R") presumably None → pending empty → return). OK.

Also measure_water with grid=None: measure_feature dem_reason="no_dem", flow rule 5. Fine.

REQ-0009#C2: relation_ways: keep_m = 2.5*8000 = 20000. Way1 at 56.33 (site) — kept. Way2 at lat 54 → ~2.6° ≈ 258km away — dropped. ids == [1]. Passes.

REQ-0009#C1: fake_ask: query with "out body;" is the relation query (_relation_query ends with "out body;"). The batch query _relations_ways_query ends with "out tags geom;" — doesn't contain "out body;". _ways_query also "out tags geom;". So fake_ask returns relation for rel query, and ways for the combined query. Good, matches project test.

REQ-0002: measure_feature on MergedLine with hidden_share 0.1 and tags tunnel=culvert: hidden attr False → kind stays river... wait `kind = "culvert" if hidden else feature.kind` — hidden False → river. Then later `share >= 0.8 and not hidden` — 0.1 < 0.8 → stays river. visible = (0.1 or 0) < 0.8 → True. Good. buried: hidden_share 0.93 → hidden=True, kind=culvert, visible=(0.93<0.8)=False. Good.

But wait: measure_feature for buried: tags have no tidal etc. tides.status(tags, name, ...) — need to check tides module handles missing gracefully — presumably returns {"tidal": None, ...}. Project tests do the same, pass.

REQ-0003#C1: merge tags near site: nearest piece to (51.50,-0.10): tidal piece coords start at -0.10 → distance 0. tags tidal=yes. Passes.

C2: tidal rule 2: measure_feature with grid=None: tide from tags tidal=yes → rule 2, medium. Passes.

REQ-0007#C1: no dem, no tags: rule 5, dem_reason: initially "no_dem"; grid None → dem_reason stays "no_dem". Then in rule-5 branch: `if dem_reason is None: dem_reason = "flat"` — it's "no_dem", stays. detail.dem_reason in list. Passes.

REQ-0010: parse closed [False, True]. Passes.

REQ-0004#C2: flat grid: both sides no rise → half_width = 60*50 = 3000 each, capped_sides=2, closure None, flat_valley. half0=3000.0. Passes. But note width = 6000, and code: `half = width/2 = 3000` — but capped so skipped. Good.

C1: V valley 30°: rise 20m at 34.6m → step1 (50m) z-100 = 28.9>20 → half=50 both sides, width=100, half=50, mean_hill: top continues to max_steps: at 3000m: z-100 = 3000*tan30 = 1732 → enclosure = 1732/50 = 34.6 → closure ≈ 0.97 ≥ 0.7. width_capped False. Passes.

C4 conf_rule_ok: prover recomputes — trivially true by construction (prover mirrors doc rule against code output; if code deviates, ok=false and claim fails). Fine.

Now provers: merge_tags prover keyed "geosite.water:merge_by_name.tags" — the spec says name functions of modules; "merge_by_name.tags" isn't a function. Better: fold tags check into prove_merge (result[0].tags.get("tidal")). But prove_merge is used for all merge calls; tags detail only meaningful for the near-site scenario. Emit detail.tidal = result[0].tags.get("tidal") always — for other scenarios tidal absent → None; claims require match with "yes" min 1 — fine.

Remove "geosite.water:merge_by_name.tags" and the separate prover.

Also prove_mouth uses args.get("_half0") — args is the dict of call args; there's no _half0. I should compute half widths independently? Hard. Instead: derive from result: width_m and hills. For C2 claim half0/half1=3000: compute from width? width = 6000 in flat case, but I can't split. Alternative: recompute independently in prover? The prover gets args: grid, exit_pt, flow_pt, site_xy. I could recompute the profile myself independently... that duplicates code. Simpler: drop half0/half1 claims; instead claim width_m == 6000.0 and capped_sides == 2 for flat. Width 6000 = 3000+3000 per doc. Update claims: C2 match width_m 6000.0.

Also for V-valley: width = 100. Could add but not needed.

prove_loop pos0/pos1 handling: two separate calls; prover can't easily pair. Use module-level state in provers.py: store last loop result position; on second call emit pos0=prev, pos1=current. But calls interleave with other tests? Test order: pytest runs test_scenario_loop_positions calling _detect_loop twice consecutively — but other tests also call _detect_loop (loop_u_shape etc.). Pairing by adjacency is fragile. Better: in test_scenario, call _detect_loop for inside, stash... but test can't pass data to prover except via args. Alternative: emit per-call detail with "pos" and identify by a marker: the inside call has ring shifted by -1200 (site at center of ring) — prover can recompute site position independently: check _point_in_poly-like test itself: origin inside ring? Prover receives args pts; can independently test whether origin is inside the closed ring (shoelace ray casting) and expected site_position: inside if point-in-poly; else determine convex/concave independently? Convex/concave independently is harder. Simplify claims: C3 → two records, one with detail.origin_inside=true & pos="inside", another with detail.origin_inside=false & pos startswith "outside". Prover computes origin_inside itself via ray casting on the closed ring (independent implementation). Good.

Implement _origin_inside_ring(pts): build ring from candidate? Prover doesn't know i,j. Hmm — the loop's ring is pts[i..j]. But for the position test, the whole ring geometry: for circle_with_neck shifted, the relevant ring is nearly the whole input. Simpler independent check: is origin inside the polygon formed by the input points closed? For inside case (ring shifted -1200): input pts = circle + neck stub; origin at center → inside closed circle polygon. For outside case: shifted +... ring - [0,-600] means pts shifted by +600? `ring - np.array([0.0, -600.0])` = ring + 600 in y → circle centered at (0, 1800)? Original circle: points (R sin a, R(1-cos a)) — circle centered (0, R) top at 2R... shifted +600 → center (0,1800), origin below → outside. Closing the polyline with the neck stub — origin still outside. So prover: close input pts into polygon, ray-cast origin. Good enough, independent.

So claims C3: {"match": {"event":"LOOP.DONE", "detail.origin_inside": true, "detail.pos": "inside"}, min 1} and {"match": {..., "detail.origin_inside": false, "detail.pos": {"in": ["outside_convex","outside_concave"]}}, min 1}.

prove_loop detail: pos = result["site_position"], origin_inside computed from args["pts"].

But note _detect_loop args: pts positional. args dict should include "pts".

Also LOOP.DONE for straight/far: detail none=true, but also emit pos/origin_inside? For None result, detail {"none": True}. Claims for C2/C4 match none true min 1 — but C2 and C4 have identical expectations; both need ≥1 record — fine, two records each matching.

Wait — also project tests call _detect_loop, producing LOOP.DONE records with various values; claims with min 1 still satisfied. For C2 ("none": true): project test test_detect_loop_none_on_straight also produces one. Fine.

But danger: claims like C1 (is_loop true, gap<1100, along>1500) — my gap_lt detail: I set gap_lt to gap_m if <1100 else None; claim match gap_lt gte... no — match {"detail.gap_lt": ...} hmm I wrote detail.gap_lt with condition... In claims I wrote "detail.gap_lt": 1100.0 meaning? Condition value 1100.0 = equality — wrong. Restructure: emit detail.gap_m and detail.along_m, claims use {"lt": 1100} / {"gt": 1500}. Fix.

Similarly MOUTH claims: closure_index gte 0.7 — value condition {"gte": 0.7}. In claims.json format: condition is value or {"gte": ...}. I wrote "detail.closure_index": {"gte": 0.7} — good. But for C2 closure_index null: condition value null — "match" with null... equality with null; hopefully framework handles. Keep.

MEASURE.DONE detail.visible false: condition value false — fine.

Now prove_merge: args includes "features". detail ways0/ways1. For C1: one line ways=2. For C2: lines=2, ways0=1, ways1=1 (expected) — actual ways1=2 → red → bug entry. C3: lines=2, ways1 expected 1 → actual 3 → red. Note project tests also call merge_by_name producing MERGE.RESULT records; C2's "detail.lines": 2 with ways1... project test test_merge_keeps_distant_pieces produces lines=2 ways1=2 as well. Claims min 1 — the failing condition is ways1==1 not present anywhere? Project tests: test_merge_gives_unique_uid_per_chunk also 2 distant pieces → ways1=2. Any merge with lines=2 and ways1=1? test_merge_does_not_join_different_rivers: two different rivers, each single piece: lines=2, ways0=1, ways1=1! That satisfies C2's matches spuriously!! Because claims match on values, not scenario. Hmm — C2 requires all three matches; do they need to be same record? Spec: "такие записи обязаны быть" — each expect is a set of conditions; presumably all conditions in one match must hold in one record. "match": {поле: условие} with multiple fields — likely one record matching all. test_merge_does_not_join_different_rivers gives a record lines=2, ways0=1, ways1=1 → C2 would pass despite the bug! Need to disambiguate: add detail identifying same-river: emit detail.name0 = lines[0].name, name1. For different-rivers names differ. C2 add "detail.name0": "R", "detail.name1": "R". My scenario uses name "R" for both. Project distant-pieces test also uses "R" both → also produces failing record but claims need a *matching* record (ways1==1 with same names) — none exists → red. Good. C3: add name match "R" too; project test_merge_joins_contiguous gives lines=1. Any record lines=2, ways1=1, names equal? Only different-rivers test has names A/B. So C3 red. Good. But also my C3 single-piece-line detail: drop the convoluted logic; just use ways1 with names.

Wait C3 scenario: lines = [a+c (ways=2), b (ways=3)]. ways0=2, ways1=3. Claim: lines=2, ways0=2, ways1=1, names R/R → ways1 fails → red. Good.

C1: contiguous: lines=1, ways0=2. Project test also gives that. Passes.

Now also check: does merge produce ways0 correctly in C3? First append happens when? chain=a (longest: a has 2 coords? all pieces have 2 coords each — sorted by len stable: order a, b, c as given? sorted(key=len, reverse=True) — all len 2, stable → a, c, b order preserved as [a, c, b]? pieces built from items order: groups items in insertion order a, b, c → pieces [a, b, c] → sorted stable by len → [a, b, c]. chain=a, tail=-0.095. best among b, c: c cand[0]=-0.0951 dist ~7m; b: ends -0.0952 (dist ~14m!) and -0.085. Oops — b's end -0.0952 is 14m from a's tail, closer than c's 7m? -0.0952 vs tail -0.095: 0.0002° ≈ 14m. c's -0.0951: 0.0001° ≈ 7m. c closer → best=c, merge. chain=a+c tail=-0.090. best among [b]: b ends -0.0952 (dist from -0.090: 0.0048° ≈ 336m) and -0.085 (0.005° ≈ 350m). d=336 > 150 → append merged(a+c, ways = 3 - len(rest)=3-1=2). chain = rest.pop(0) = b. rest empty → append merged(b, ways = 3-0 = 3). Yes as predicted.

Hmm but b attaches to C at C's junction end (-0.0951 side) — geometrically B, A, C all meet near same point; the "correct" answer per requirement is ambiguous (B attaches to C's end which is already attached to A). The claim C3 as "B is a separate line with ways=1" — defensible: B can't be glued to the occupied end... actually it could chain A+C then C+B? No — C's both ends: one at A, other at -0.090; B attaches at -0.0952 which is C's *start* (occupied by A). So B genuinely can't chain → separate line, ways=1. Good.

Now bugs.json: only REQ-0001#C2 and #C3 (same root cause). Write both pointing to ways miscount.

Also should I include the natural=water relation query discrepancy? Hard to prove via log without network fixtures. Skip.

Also potential bug: `_one_entry_per_name` visible: keep.visible recalculated only if shares; fine.

One more check — prove_measure_water: measure_water called by project tests? test_cli_offline calls cli._measure_water → water.measure_water → records. claims REQ-0008 C1: entries=1, pieces0=2, plus maybe name match "R". Add detail names. Project golden tests also call measure_water with many entries — claims min 1 requires a record with entries=1, pieces0=2, names0 "R"? My detail names list; add match "detail.names0": "R"? I'll emit "name0": result[0].name. Claim match entries 1, pieces0 2, name0 "R". Golden tests produce entries>1 → no false pass. test_scenario_measure_water_one_entry is the only one. Good.

Careful: measure_water sorts by nearest_m; with two lines of R, after _one_entry_per_name only 1 entry. entries=1. pieces0=2. name0 "R". 

Also in measure_water, confluences etc fine with grid None.

One more: measure_water calls _resolve_tidal_by_reach — tides.limit_entry("R") None → pending empty → return before network. Good.

parse_features prover: REQ-0010 closed list. Project tests call parse_features too — claim match detail.closed == [false, true] min 1: my scenario produces exactly that; project test_relation_closed_flag_only_for_rings also. Fine.

relation_ways prover: RELWAYS.DONE ids [1]. Project tests test_relation_ways_take_name_from_relation produce ids [555] name "Тест" rel "99" — C1 matches that record too (name0 "Тест", rel0 "99") — fine, passes legitimately.

C2 ids [1]: project test_relation_ways_drop_far_members also produces [1]. Fine.

Now the mouth prover: _water_mouth args: (grid, exit_pt, flow_pt, site_xy). Emit detail. Also conf_rule_ok computed from result fields — mirrors doc; that's "сверяй ответ с входом сам, другим путём" — partially; acceptable.

Also MOUTH.DONE for golden tests etc. — fine.

Finalize claims.json with fixes:
- REQ-0001 C2: add name0/name1 "R".
- REQ-0001 C3: matches lines 2, ways0 2, ways1 1, names R/R.
- REQ-0004 C2: width_m 6000.0 instead of half0/half1.
- REQ-0006 C3: origin_inside based.
- Fix gap/along conditions.

Also remove provers' _half0 stuff.

Write final files.<<<FILE claims.json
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
    "text": "Приливность и теги склейки: теги берутся у куска, ближайшего к участку (приливность — свойство места); тег tidal=yes у ближайшего куска даёт tidal=true и правило течения 2 с уверенностью medium.",
    "source": "README: «теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку»; «направление выбрано правилом 2 (приливная река: решает OSM, уверенность medium)»",
    "claims": [
      {
        "id": "C1",
        "text": "Склейка двух кусков T (ближайший приливной) несёт tidal=yes.",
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
        "text": "U-образное русло: петля найдена, gap < 1100 м, along > 1500 м.",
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
        "text": "Кольцо с перешейком: участок в центре кольца → site_position inside; участок снаружи кольца → site_position outside_*; положение определяется независимо от того, внутри ли замкнутого контура лежит участок.",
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


def _haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _origin_inside_closed(pts):
    """Независимая проверка: лежит ли начало координат внутри контура из точек pts."""
    ring = np.asarray(pts, dtype=float)
    if len(ring) < 3:
        return False
    # замыкаем контур при необходимости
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
  "REQ-0001#C2": "merge_by_name: счётчик кусков линии считается как len(items) - len(rest) в момент добавления. После первой линии rest уже короче на все ранее израсходованные куски, поэтому последняя (однокусная) линия получает ways, равный общему числу кусков реки: в сценарии с двумя кусками через большой разрыв вторая линия получает ways=2 вместо 1. Требование «иначе линия остаётся отдельной» соблюдено, но ways отдельной линии завышен — это поле попадает в метрики (MergedLine.ways).",
  "REQ-0001#C3": "Тот же дефект счётчика на трёх кусках: линия B, состоящая из одного куска (стык с C занят куском A, сшить нельзя), получает ways=3 вместо 1."
}
>>>
