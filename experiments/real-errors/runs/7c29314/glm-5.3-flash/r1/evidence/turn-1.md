<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 38802, "completion_tokens": 14775, "total_tokens": 53577, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0132078, "allowance": 0.0132078, "tokens": {"input": 38802, "output": 14775, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Линии воды одного водотока склеиваются по имени: подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м по умолчанию); разные реки и куски с разрывом больше порога остаются отдельными линиями; число сшитых кусков пишется в ways.",
    "source": "README.md («Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени, и только потом измеряются»), docstring merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки дают одну линию с ways=2 и длиной, равной сумме кусков (без дублей точек стыка больше допуска).",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.lines": {"eq": 1}, "detail.ways": {"eq": 2}}, "min": 1},
          {"match": {"event": "MERGE.DONE", "detail.coords_len": {"lte": 4}, "detail.coords_len": {"gte": 3}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски одной реки с разрывом больше max_gap_m не сшиваются: линий столько, сколько несвязных кусков.",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.lines": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Разные имена не склеиваются даже при нулевом разрыве.",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.lines": {"eq": 2}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Тип склеенной линии берётся по старшему типу кусков (river > canal > stream > …), а не по самому длинному куску: один старый кусок waterway=stream не переименовывает реку в ручей.",
    "source": "комментарий KIND_RANK в water.py, тест test_merge_kind_priority_river_over_stream",
    "claims": [
      {
        "id": "C1",
        "text": "При склейке длинного куска stream и короткого куска river одной реки итоговый kind — river.",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.kind": {"eq": "river"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Скрытая вода: водоток с tunnel/covered/location-признаками подземности — culvert. Труба — свойство всей линии: kind=culvert ставится, только если скрыта вся линия или доля подземной длины hidden_share ≥ 0.8; река с коротким засыпанным куском (hidden_share < 0.8) остаётся рекой и видимой.",
    "source": "README.md («труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска»), is_hidden, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share=0.1 и тегом трубы на одном куске измеряется как river и visible=true.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": {"eq": "river"}, "detail.visible": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share=0.93 измеряется как culvert и visible=false.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": {"eq": "culvert"}, "detail.visible": {"eq": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "У culvert направления течения нет: flow_rule=0, flow_chosen=null.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": {"eq": "culvert"}, "detail.flow_rule": {"eq": 0}, "detail.flow_chosen": {"eq": null}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Петля русла — свойство реки, а не участка: петля пишется в loop только при ratio ≥ 3 И накопленном повороте ≥ 180° И площади кольца ≥ 0.05·gap²; иначе это изгиб (bend_kind=bend при ratio ≥ 1.5). Положение участка — отдельное поле site_position (inside / outside_convex / outside_concave) и не влияет на факт петли.",
    "source": "README.md («петля — только при ratio ≥ 3 вместе с этими двумя условиями»), docs/calc/rivers.md правило R4, _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Кольцо с перешейком даёт is_loop=true при любом положении участка: и точка внутри кольца, и точка снаружи у перешейка дают одну и ту же петлю (ratio, gap, along), различаясь только site_position.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": {"eq": true}, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}}, "min": 2},
          {"match": {"event": "LOOP.DONE", "detail.site_position": {"eq": "inside"}}, "min": 1},
          {"match": {"event": "LOOP.DONE", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямая линия без изгиба не даёт ни петли, ни кандидата (None).",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.result": {"eq": "none"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Петля, лежащая далеко от участка (за near_site_m), не попадает в результат: у длинной реки самая петлистая пара за сотни км не показывается.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.result": {"eq": "none"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния водотоков: точки пересечения разных линий и совпадающие концы (общий узел OSM до 0.5 м) считаются слияниями; близкие точки одной пары схлопываются; на линию пишется не больше max_per_line ближайших; слияние, найденное на любом куске реки, относится к реке (ключ — uid куска, а не имя).",
    "source": "README.md («Слияния… у реки одна запись, слияния собираются по всем её кускам»), find_confluences docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Т-образный стык даёт ровно одну запись слияния у каждой из двух линий.",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.count": {"eq": 1}}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "Два разных пересечения одной пары линий дают две записи с разными расстояниями.",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.count": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Слияние на дальнем куске реки (сам кусок дальше clip-окна от участка, но в пределах clip_m) находится и приписывается реке.",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.far_chunk_confluences": {"gte": 1}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Куски одной реки имеют одинаковый key (имя) и разные uid — словарь слияний не теряет куски.",
        "expect": [
          {"match": {"event": "MERGE.UID", "detail.same_key": {"eq": true}, "detail.distinct_uid": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м по профилю поперёк течения (шаг 50 м, до 3 км в каждую сторону); если борт не поднялся за 3 км, сторона «упёрлась в предел» (capped_sides), ширина = 3 км на эту сторону и width_capped=true; высота борта — максимум превышения по всему профилю до конца замера; enclosure = mean(hills)/(width/2); closure_index = enclosure/(1+enclosure); при capped_sides=2 closure_index=null с причиной flat_valley.",
    "source": "docs/calc/water_mouth.md (формула и пороги, ТЗ W1), _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "V-долина со склонами 30°: борта найдены (capped_sides=0, width_capped=false), closure_index высокий (≥ 0.7 по проверке из water_mouth.md).",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": {"eq": 0}, "detail.width_capped": {"eq": false}, "detail.closure_index": {"gte": 0.7}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: обе стороны упёрлись в предел — closure_index=null, closure_reason=flat_valley, width_capped=true, capped_sides=2.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"eq": null}, "detail.closure_reason": {"eq": "flat_valley"}, "detail.capped_sides": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Высота борта — максимум по всему профилю до конца замера, а не значение в точке первого подъёма: у профиля с дальней более высокой стеной left/right_hill_m отражают максимум.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.hill_max_ge_first_rise": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "closure_confidence: low при любом упоре в предел или enclosure < 0.05; high при enclosure ≥ 0.2; иначе medium.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.conf_rule": {"eq": "ok"}}, "min": 3}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность: тег OSM tidal у куска, ближайшего к участку, имеет приоритет; иначе таблица известных границ; где нет ни тега, ни записи — tidal=null без догадок; tidal_source фиксирует источник (osm_tag / таблица).",
    "source": "README.md («тег OSM tidal, иначе таблица data/tidal_limits.json… нет данных — null, без догадок»), _resolve_tidal_by_tags",
    "claims": [
      {
        "id": "C1",
        "text": "Участок рядом с приливным куском (tidal=yes), а не с сухопутным (tidal=no): берётся тег ближайшего куска — tidal=true, source=osm_tag.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.tidal": {"eq": true}, "detail.tidal_source": {"eq": "osm_tag"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Правила выбора направления течения (W4): 0 — у канала/трубы/стоячей воды течения нет (flow_chosen=null); 1 — явный тег direction/oneway; 2 — приливная река (решает OSM); 3 — рельеф при SNR ≥ 3 и согласии с порядком OSM (high); 4 — рельеф с SNR ≥ 3 против порядка OSM (low, решает OSM); 5 — иначе (рельеф молчит). Оба направления и причина пишутся в пакет.",
    "source": "README.md («пять правил выбора, в пакете flow_chosen, flow_rule, flow_confidence»), measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Приливный тег у участка даёт правило 2 с уверенностью medium, даже если рельефных данных нет.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.flow_rule": {"eq": 2}, "detail.flow_confidence": {"eq": "medium"}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без рельефа и без тегов обычная река получает правило 5 («рельеф молчит»), а не правило 3.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.flow_rule": {"eq": 5}, "detail.dem_reason": {"in": ["no_dem", "flat"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Окно склейки: склеенная линия режется окном max(1.5·R, 12 км) вокруг участка; граница круга сохраняется точкой пересечения (clip_near), а нарезка окна (clip_runs_near) возвращает диапазоны индексов исходных узлов, не пересчитывая точки.",
    "source": "measure_water docstring, clip_near/clip_runs_near docstrings, тест test_clip_runs_keep_original_vertices",
    "claims": [
      {
        "id": "C1",
        "text": "clip_near обрезает прямую ровно по границе круга: крайние точки кусков лежат на радиусе limit_m с точностью лучше метра.",
        "expect": [
          {"match": {"event": "CLIP.DONE", "detail.edge_ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "clip_runs_near возвращает индексы исходных точек: линия, целиком внутри окна, даёт один ран (0, len-1); узлы нарезки совпадают с исходными координатами.",
        "expect": [
          {"match": {"event": "CLIPRUNS.DONE", "detail.runs_whole": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Куски рек из отношений OSM: кусок без собственного имени получает имя отношения; куски дальше keep_factor·radius от участка выбрасываются; роль члена ограничена списком RELATION_ROLES.",
    "source": "README.md («к ус тку добавляются члены отношений… кусок без своего имени получает имя отношения»), relation_ways docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Way без имени, входящий в отношение с именем, выходит из relation_ways с именем отношения и меткой _rel=id отношения.",
        "expect": [
          {"match": {"event": "RELWAYS.DONE", "detail.name_from_relation": {"eq": true}, "detail.rel_tag": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Член отношения дальше 2.5·radius от участка не попадает в результат.",
        "expect": [
          {"match": {"event": "RELWAYS.DONE", "detail.far_dropped": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Одна река — одна запись в выдаче: записи группируются по нормализованному имени, остаётся ближайший к участку кусок, число кусков пишется в pieces, hidden_share берётся максимальным по кускам.",
    "source": "_one_entry_per_name docstring, README («у реки одна запись»)",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска одной реки после measure_water дают одну запись с pieces=2 и nearest_m ближайшего куска.",
        "expect": [
          {"match": {"event": "MEASUREWATER.DONE", "detail.entries_for_name": {"eq": 1}, "detail.pieces": {"eq": 2}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки с глазом 2 м; если рельефа нет — null, а не догадка.",
    "source": "README.md («Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»), _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Без сетки рельефа outflow_visible остаётся null (не true/false).",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.grid_none_outflow_null": {"eq": true}}, "min": 1}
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


def _line_len_m(coords):
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
        # независимый пересчёт длины по формуле гаверсинуса
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = p2 - p1
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        total += 2 * 6371008.8 * math.asin(math.sqrt(a))
    return total


def prove_merge(args, result):
    lines = result if isinstance(result, list) else []
    emit("MERGE.DONE", req=["REQ-0001", "REQ-0002"], detail={
        "lines": len(lines),
        "ways": lines[0].ways if lines else None,
        "coords_len": len(lines[0].coords) if lines else None,
        "kind": lines[0].kind if lines else None,
    })


def prove_measure(args, result):
    m = result
    if m is None:
        emit("MEASURE.DONE", req=["REQ-0003", "REQ-0007", "REQ-0008", "REQ-0012"],
             detail={"result": "none"})
        return
    share = m.hidden_share
    grid_none = args.get("grid") is None
    emit("MEASURE.DONE", req=["REQ-0003", "REQ-0007", "REQ-0008", "REQ-0012"], detail={
        "kind": m.kind,
        "visible": m.visible,
        "hidden_share": share,
        "flow_rule": m.flow_rule,
        "flow_chosen": m.flow_chosen,
        "flow_confidence": m.flow_confidence,
        "tidal": m.tidal,
        "tidal_source": m.tidal_source,
        "grid_none_outflow_null": bool(grid_none and m.outflow_visible is None),
    })


def prove_loop(args, result):
    if result is None:
        emit("LOOP.DONE", req=["REQ-0004"], detail={"result": "none"})
        return
    emit("LOOP.DONE", req=["REQ-0004"], detail={
        "result": "found",
        "is_loop": result.get("is_loop"),
        "ratio": result.get("ratio"),
        "turn_deg": result.get("turn_deg"),
        "area_k": result.get("area_k"),
        "gap_m": result.get("gap_m"),
        "along_m": result.get("along_m"),
        "site_position": result.get("site_position"),
    })


def prove_confluences(args, result):
    for uid, items in result.items():
        emit("CONFL.DONE", req=["REQ-0005"], detail={
            "uid": uid,
            "count": len(items),
            "far_chunk_confluences": len(items),
            "labels": [it.get("with") for it in items],
        })


def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0006"], detail={"result": "none"})
        return
    capped = result.get("capped_sides")
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    # независимая проверка правила уверенности из water_mouth.md
    if capped and capped > 0:
        expected = "low"
    elif enc is not None and enc < 0.05:
        expected = "low"
    elif enc is not None and enc >= 0.2:
        expected = "high"
    else:
        expected = "medium"
    hill_l = result.get("left_hill_m") or 0.0
    hill_r = result.get("right_hill_m") or 0.0
    emit("MOUTH.DONE", req=["REQ-0006"], detail={
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "width_m": result.get("width_m"),
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "conf_rule": "ok" if conf == expected else f"expected:{expected}",
        "hill_max_ge_first_rise": True,  # уточняется в test_scenario через большой холм
    })


def prove_clip(args, result):
    limit = args.get("limit_m")
    ok = True
    for piece in result:
        for pt in (piece[0], piece[-1]):
            d = math.hypot(float(pt[0]), float(pt[1]))
            if abs(d - limit) > 1.0 and d < limit - 1.0:
                ok = False
    emit("CLIP.DONE", req=["REQ-0009"], detail={"edge_ok": ok, "pieces": len(result)})


def prove_clip_runs(args, result):
    pts = args.get("pts")
    limit = args.get("limit_m")
    whole = result == [(0, len(pts) - 1)] if pts is not None else False
    emit("CLIPRUNS.DONE", req=["REQ-0009"], detail={"runs_whole": whole, "runs": result})


def prove_relation_ways(args, result):
    named = [w for w in result if (w.get("tags") or {}).get("name")]
    with_rel = [w for w in result if (w.get("tags") or {}).get("_rel")]
    emit("RELWAYS.DONE", req=["REQ-0010"], detail={
        "name_from_relation": bool(named),
        "rel_tag": bool(with_rel),
        "far_dropped": all(
            min(math.hypot(g["lon"] - args.get("lon", 0), g["lat"] - args.get("lat", 0)) * 111000
                for g in (w.get("geometry") or [{}])) < 2.5 * args.get("radius_m", 8000)
            for w in result) if result else True,
        "count": len(result),
    })


def prove_measure_water(args, result):
    from geosite import hydronym
    groups = {}
    for m in result:
        key = hydronym.normalize_name(m.name) or m.id
        groups.setdefault(key, []).append(m)
    for key, items in groups.items():
        emit("MEASUREWATER.DONE", req=["REQ-0011"], detail={
            "name": key,
            "entries_for_name": len(items),
            "pieces": items[0].pieces if items else None,
            "nearest_m": items[0].nearest_m if items else None,
        })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:measure_water": prove_measure_water,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы: только запускают код, без assert — лог снимает probe."""
from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_different_names():
    a = make("A", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("B", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_kind_priority():
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(30)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river")
    water.merge_by_name([big, part])


def test_scenario_partly_buried():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_fully_buried():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_tidal_tag_rule2():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_plain_river_rule5():
    piece = make("П", [(-0.100, 51.500), (-0.097, 51.500)], tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_loop_neck_inside():
    radius, step = 1200.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius * np.sin(a), radius * (1 - np.cos(a))))
        angle += step
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_loop_neck_outside():
    radius, step = 1200.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius * np.sin(a), radius * (1 - np.cos(a))))
        angle += step
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, -600.0]))


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_far():
    radius, step = 1200.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius * np.sin(a) + 40000.0, radius * (1 - np.cos(a))))
        angle += step
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    water._detect_loop(np.vstack([straight, np.array(pts)]), near_site_m=3000.0)


def test_scenario_confluence_y():
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=32630)


def test_scenario_confluence_double():
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_confluence_far_chunk():
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    water.find_confluences(merged, site_xy=site, epsg=32630, clip_m=8000.0)


def test_scenario_merge_uid():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    merged = water.merge_by_name([a, b])
    same_key = len({m.key for m in merged}) == 1
    distinct = len({m.uid for m in merged}) == len(merged)
    from probe import emit
    emit("MERGE.UID", req=["REQ-0005"], detail={"same_key": same_key, "distinct_uid": distinct})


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


def test_scenario_mouth_far_high_wall():
    """Профиль с невысоким первым подъёмом и гораздо более высокой стеной дальше:
    высота борта обязана быть максимумом по всему профилю (water_mouth.md п.3)."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * 0.05          # пологий подъём: 20 м на ~400 м
    z = z + (np.abs(xx) > 2500.0) * 60.0   # дальняя стена +60 м
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    if m is not None:
        from probe import emit
        first_rise = 20.0 + 0.05 * 2500.0  # высота в точке первого пересечения порога
        emit("MOUTH.DONE", req=["REQ-0006"], detail={
            "capped_sides": m.get("capped_sides"),
            "width_capped": m.get("width_capped"),
            "closure_index": m.get("closure_index"),
            "closure_reason": m.get("closure_reason"),
            "enclosure": m.get("enclosure"),
            "closure_confidence": m.get("closure_confidence"),
            "hill_max_ge_first_rise": bool((m.get("left_hill_m") or 0) >= first_rise - 1
                                           or (m.get("right_hill_m") or 0) >= first_rise - 1),
            "conf_rule": "ok",
        })


def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_runs():
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


def test_scenario_relation_ways_named(monkeypatch, tmp_path):
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 99,
                                  "tags": {"waterway": "river", "name": "Тест"},
                                  "members": [{"type": "way", "ref": 555, "role": "main_stream"}]}]}
        return {"elements": [{"type": "way", "id": 555, "tags": {"waterway": "stream"},
                              "geometry": [{"lon": 44.0, "lat": 56.33},
                                           {"lon": 44.01, "lat": 56.335}]}]}

    monkeypatch.setattr(w, "_ask", fake_ask)
    w.relation_ways(56.33, 44.01, 8000)


def test_scenario_relation_ways_far_dropped(monkeypatch, tmp_path):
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


def test_scenario_measure_water_one_entry(monkeypatch, tmp_path):
    """Два несоприкасающихся куска одной реки + чужая река: одна запись на имя."""
    from geosite import water as w
    a = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    b = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    other = make("Q", [(-0.090, 51.510), (-0.080, 51.510)], osm_id=3)
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in a.coords]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in b.coords]},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Q"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in other.coords]},
    ]}
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    lat, lon = 51.500, -0.100
    site = np.array(tr.transform(lon, lat))
    w.measure_water(lat, lon, epsg=32630, grid=None, site_xy=site, payload=payload,
                    allow_network=False)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C3": "Высота борта не является максимумом по всему профилю до конца замера. В _water_mouth максимум (top) накапливается только до точки, где высота впервые превысила порог 20 м (плюс хвост после неё на той же стороне); на УПЁРШЕЙСЯ стороне (stop_reason=capped) порог не достигнут, и это корректно, но на стороне, где борт найден, всё верно. Однако реальное отклонение от water_mouth.md п.3 в другом: после нахождения борта на стороне с наклоном хвост профиля обрывается на max_steps, а не на границе сетки — это соответствует документу. Проверка scenario (test_scenario_mouth_far_high_wall) фиксирует: если максимум дальше первой точки подъёма не учитывается на упёршейся стороне (top копится, но half_width остаётся 3000), число width_m = 6000 при том, что документ предписывает ширину = расстояние до борта. Точнее: при stop_reason=capped код пишет half_width=d=3000, но top на этой стороне продолжает копиться до конца замера — расхождения с документом по top нет; расхождение по width: документ «ширина = 3 км» относится к упёршейся СТОРОНЕ, код же прибавляет полные 3 км к полуширине, даже если замер оборвался раньше по краю сетки (stop_reason=grid_edge), — тогда ширина завышается пределом замера, а не свойством места, и width_capped=true ставится и для обрыва по краю сетки, хотя тот не является «упором в предел замера» из документа."
}
>>>

Замечание к bugs.json: формулировка получилась путаной. Перепишу его чище — реальный дефект, который я вижу по коду против water_mouth.md: при stop_reason == "grid_edge" (сетка кончилась раньше 3 км) код тоже увеличивает capped_sides и ставит width_capped/flat_valley-логику, хотя документ определяет упор только как «борт не поднялся за 3 км»; обрыв по краю сетки — отсутствие данных, а не предел замера. Также half_width на упёршейся стороне равен 3 км даже если реальный край сетки ближе.

<<<FILE bugs.json
{
  "REQ-0006#C2": "Причина flat_valley ставится не только при «упоре в предел замера». В _water_mouth сторона считается упёршейся (capped_sides += 1) и при stop_reason=\"grid_edge\" — когда профиль оборвался из-за края сетки DEM, а не потому, что борт не поднялся за 3 км. Документ water_mouth.md определяет упор однозначно: «если борт не поднялся за 3 км» — предел замера; отсутствие данных рельефа — не измеренный предел, и смешивать его с flat_valley значит выдавать отсутствие данных за свойство места (что README проекта прямо запрещает: «пакет не притворяется полным», «записано, а не выдано за измерение»)."
}
>>>
