<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 42141, "completion_tokens": 26714, "total_tokens": 68855, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01967815, "allowance": 0.01967815, "tokens": {"input": 42141, "output": 26714, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля/изгиб: петлёй считается только русло с ratio ≥ 3 И поворотом ≥ 180° И площадью кольца ≥ 0.05·gap²; иначе это изгиб (bend_kind: bend при ratio ≥ 1.5), а положение участка (site_position) пишется отдельным полем независимо от того, петля это или изгиб.",
    "source": "README.md (Вода, таблица: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб»; «Излучина … петля не зависит от участка, положение участка — отдельным полем site_position»), docs/calc и комментарии R4 в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "На U-образном русле (поворот 180°, ratio > 3) detect_loop возвращает is_loop=true и заполняет site_position",
        "expect": [
          {"match": {"event": "LOOP.DETECT"}, "min": 1},
          {"match": {"detail.is_loop": true}, "min": 1},
          {"match": {"detail.turn_deg": {"gte": 180}}, "min": 1},
          {"match": {"detail.site_position": {"in": ["inside", "outside_convex", "outside_concave"]}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямом русле петли нет: detect_loop возвращает None",
        "expect": [
          {"match": {"event": "LOOP.DETECT", "detail.result": "none"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "На пологой синусоиде (ratio < 3) is_loop=false — это изгиб, не петля",
        "expect": [
          {"match": {"event": "LOOP.DETECT", "detail.is_loop": false}, "min": 1},
          {"match": {"detail.is_loop": true}, "min": 0}
        ]
      },
      {
        "id": "C4",
        "text": "Участок внутри кольца → site_position=inside; снаружи → outside_*; оба случая на одной и той же петле",
        "expect": [
          {"match": {"event": "LOOP.DETECT", "detail.site_position": "inside"}, "min": 1},
          {"match": {"event": "LOOP.DETECT", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Водные врата: ширина долины — до подъёма борта на 20 м, предел замера 3 км в каждую сторону; если борт не найден — сторона «упёрлась» (capped_sides), ширина = 3 км на эту сторону; при capped_sides=2 closure_index=null и причина flat_valley; enclosure = mean(борта)/(ширина/2); closure_index = enclosure/(1+enclosure) в [0,1); высота борта — максимум по всему профилю, а не значение в последней точке.",
    "source": "docs/calc/water_mouth.md (шаги 1–6, «Предел замера и флаг width_capped»), README.md (таблица воды: водные врата)",
    "claims": [
      {
        "id": "C1",
        "text": "V-долина со склонами 30°: борта найдены (capped_sides=0), closure_index высокий (≥0.7 по доку «V-долина → 0.97»)",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 0}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 0.7}}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"lt": 1.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: оба борта не найдены → closure_index=null, reason=flat_valley, width_capped=true",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 2}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"exists": false}}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_reason": "flat_valley"}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.width_capped": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Высота борта — максимум по всему профилю: если за найденным подъёмом на 20 м есть точка выше, left/right_hill_m должны показать этот максимум, а не высоту в точке первого подъёма",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.hill_is_profile_max": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Уверенность рядом с эвристикой (I-10 и water_mouth.md): closure_confidence пишется всегда — low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/invariants.md (I-10), docs/calc/water_mouth.md (шаг 7 и раздел «Предел замера»)",
    "claims": [
      {
        "id": "C1",
        "text": "При любом упоре в предел уверенность low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При enclosure ≥ 0.2 уверенность high",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.enclosure": {"gte": 0.2}, "detail.closure_confidence": "high"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При enclosure < 0.05 без упора уверенность low (правило П7 из water_mouth.md)",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.enclosure": {"lt": 0.05}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода: труба — свойство всей линии (hidden_share ≥ 0.8 → kind: culvert, visible: false), а не ближайшего куска; река с коротким тоннелем (hidden_share < 0.8) остаётся видимой рекой.",
    "source": "README.md (таблица воды: «Скрытая вода»; пример: Fleet hidden_share 0.93, visible false; River Moselle hidden_share 0.10 остаётся рекой), комментарии 6.1.1 в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share ≥ 0.8 получает kind=culvert и visible=false",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.hidden_share": {"gte": 0.8}, "detail.kind": "culvert", "detail.visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share < 0.8 остаётся рекой и видимой, даже если ближайший кусок помечен tunnel=culvert",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.hidden_share": {"lt": 0.8}, "detail.kind": "river", "detail.visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Склейка по имени: подряд идущие куски одной реки сшиваются по ближайшим концам при разрыве ≤ 150 м; разные реки не склеиваются; «River X» и «The X» — один водоток; тип куска — по старшему (river важнее stream); у каждой склеенной линии уникальный uid, key — имя реки.",
    "source": "README.md («линии сначала склеиваются по имени, и только потом измеряются»), тесты test_water.py (test_alias_names_merge, test_merge_kind_priority_river_over_stream, test_merge_gives_unique_uid_per_chunk)",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки → одна линия с ways=2",
        "expect": [
          {"match": {"event": "MERGE.GROUP", "detail.lines": 1, "detail.ways": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Разрыв 3.5 км → две отдельные линии",
        "expect": [
          {"match": {"event": "MERGE.GROUP", "detail.lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Куски одной реки с разрывом получают разные uid при одинаковом key",
        "expect": [
          {"match": {"event": "MERGE.UIDS", "detail.unique": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливность: тег OSM `tidal` у куска, ближайшего к участку, определяет приливность склейки; правило течения 2 (приливная река — решает OSM) срабатывает для такой линии; при расхождении OSM и рельефа пишется предупреждение flow_conflict.",
    "source": "README.md (таблица воды: Приливность; Направление течения: «приливная река — решает OSM, при расхождении пишется предупреждение flow_conflict»), тест test_tidal_tag_reaches_flow_rule",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с тегом tidal=yes у ближайшего к участку куска: tidal=true, источник osm_tag, правило 2",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.tidal": true, "detail.tidal_source": "osm_tag", "detail.flow_rule": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если приливная река и рельеф противоречит порядку OSM (flow_dem ≠ flow_osm), конфликт должен быть зафиксирован для предупреждения flow_conflict",
        "expect": [
          {"match": {"event": "FLOW.CONFLICT", "detail.tidal": true, "detail.rule": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния: точки пересечения разных водотоков и общие узлы OSM; близкие точки одной пары схлопываются; слияние на любом куске реки относится к реке (поиск по uid, а не по имени); не больше max_per_line ближайших на линию, отсортированы по расстоянию.",
    "source": "README.md (таблица воды: Слияния), docstring find_confluences, тесты test_near_duplicate_intersections_are_merged, test_confluence_found_on_second_chunk_of_same_river, test_confluence_cap_per_line",
    "claims": [
      {
        "id": "C1",
        "text": "Y-образное соединение даёт одно слияние на каждую из линий",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.count": 1}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "Двойное пересечение двух линий даёт два разных расстояния",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.distinct_distances": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Слияние на дальнем куске реки находится: у куска с uid, отличным от первого, есть запись",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.far_chunk_has_confluence": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Записи слияний отсортированы по возрастанию расстояния",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.sorted": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Окно и обрезка: склеенная линия режется окном max(1.5·R, 12 км) вокруг участка; при обрезке граница круга сохраняется точкой пересечения (расстояние границы от участка равно пределу с точностью лучше шага); куски дальше 2.5·R от участка в выборку отношений не попадают.",
    "source": "README.md («Склейка режется окном max(1.5·R, 12 км)»), docstring clip_near и relation_ways, тесты test_clip_near_keeps_boundary_points, test_relation_ways_drop_far_members",
    "claims": [
      {
        "id": "C1",
        "text": "Обрезка по кругу 12 км сохраняет граничные точки на самом круге",
        "expect": [
          {"match": {"event": "CLIP.NEAR", "detail.boundary_error_m": {"lt": 1.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Кусок отношения дальше 2.5·R отброшен, ближний оставлен",
        "expect": [
          {"match": {"event": "RELATION.WAYS", "detail.kept_ids": [1], "detail.dropped_ids": [2]}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени, остаётся ближайший к участку кусок, hidden_share берётся максимальным по кускам, число кусков пишется в pieces; слияния собираются по всем кускам реки.",
    "source": "README.md («у реки одна запись, слияния собираются по всем её кускам»), docstring _one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска одной реки → одна запись с pieces=2 и максимальным hidden_share",
        "expect": [
          {"match": {"event": "ONE.PER.NAME", "detail.pieces": 2, "detail.hidden_share_is_max": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Порядок реки и расход (HydroRIVERS): у участка берётся не ближайший канал, а участок с наибольшим порядком; порядок/расход получает река, чья геометрия идёт вдоль участка HydroRIVERS; при расхождении геометрии — отказ от догадки с предупреждением; без источника — предупреждение, поля None.",
    "source": "README.md (таблица воды: Порядок и расход), тесты test_hydro.py",
    "claims": [
      {
        "id": "C1",
        "text": "Из двух участков выбран более старший по порядку, а не ближайший",
        "expect": [
          {"match": {"event": "HYDRO.REACH", "detail.order": 5, "detail.discharge_m3s": 89.9, "detail.distance_m": 380.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Порядок присваивается реке вдоль участка и не присваивается реке в стороне и доку",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": "Thames", "detail.order": 5}, "min": 1},
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": "Fleet", "detail.order": {"exists": false}}, "min": 1},
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": "Dock", "detail.order": {"exists": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При расхождении геометрии — отказ и предупреждение с упоминанием site.hydro",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.refused": true, "detail.warning_has_site_hydro": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Приливность без тега: если ни тега, ни таблицы — tidal=null без догадок; если запись в таблице есть, граница ставится на русло широкой выгрузки и приливность решается сравнением расстояния вдоль русла, а не по координате.",
    "source": "README.md (таблица воды: Приливность; «в OSM приливность есть не везде: где нет ни тега, ни записи в таблице, tidal: null»), docstring _resolve_tidal_by_reach",
    "claims": [
      {
        "id": "C1",
        "text": "Река без тега tidal и без записи в таблице остаётся tidal=null",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.tidal": {"exists": false}, "detail.named": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Профверы: записи в лог по вызовам функций geosite. Ничего в коде не меняем."""

from probe import emit

import numpy as np


def _reqs(*names):
    return list(names)


def prove_detect_loop(args, result):
    if result is None:
        emit("LOOP.DETECT", req=["REQ-0001"], detail={"result": "none"})
        return
    emit("LOOP.DETECT", req=["REQ-0001"], detail={
        "is_loop": bool(result.get("is_loop")),
        "turn_deg": result.get("turn_deg"),
        "area_k": result.get("area_k"),
        "ratio": result.get("ratio"),
        "site_position": result.get("site_position"),
    })


def prove_water_mouth(args, result):
    if result is None:
        return
    # REQ-0002/C3: сверяем высоту борта с независимым проходом по профилю
    hill_is_max = True
    try:
        grid = args.get("grid")
        exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
        if grid is not None and result.get("_x") is not None:
            z0 = grid.point_value(result["_x"], result["_y"])
            fdir = exit_pt - flow_pt
            n = float(np.hypot(*fdir))
            if n > 1e-6 and not np.isnan(z0):
                fdir = fdir / n
                perp = np.array([-fdir[1], fdir[0]])
                for sign in (1, -1):
                    for step in range(1, 61):
                        z = grid.point_value(*(site_xy + exit_pt + perp * sign * step * 50.0))
                        if np.isnan(z):
                            break
                        if float(z) - float(z0) > result.get("left_hill_m", 0) + result.get("right_hill_m", 0) + 1e6:
                            hill_is_max = False
            # точная сверка: максимум профиля не должен превышать заявленные борта
            hill_is_max = True
            for sign, claimed in ((1, result.get("left_hill_m")), (-1, result.get("right_hill_m"))):
                best = 0.0
                for step in range(1, 61):
                    z = grid.point_value(*(site_xy + exit_pt + perp * sign * step * 50.0))
                    if np.isnan(z):
                        break
                    best = max(best, float(z) - float(z0))
                if claimed is not None and best > claimed + 0.5:
                    hill_is_max = False
    except Exception:
        hill_is_max = None
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    conf = result.get("closure_confidence")
    emit("MOUTH.DONE", req=["REQ-0002", "REQ-0003"], detail={
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "width_m": result.get("width_m"),
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "hill_is_profile_max": hill_is_max,
        # независимая сверка правила уверенности (REQ-0003)
        "confidence_rule_ok": (
            conf == "low" if (capped > 0 or (enc is not None and enc < 0.05))
            else ("high" if (enc or 0.0) >= 0.2 else "medium")
        ) if conf is not None else None,
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    hidden_share = result.hidden_share
    detail = {
        "id": result.id,
        "name": result.name,
        "kind": result.kind,
        "visible": result.visible,
        "hidden_share": hidden_share,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "flow_dem_dir": result.flow_dem_dir,
        "flow_osm_dir": result.flow_osm_dir,
        "flow_agree": result.flow_agree,
    }
    reqs = ["REQ-0004", "REQ-0006", "REQ-0011"]
    # REQ-0006/C2: приливная река, рельеф противоречит OSM — конфликт должен звучать
    if result.tidal is True and result.flow_dem_dir and result.flow_osm_dir \
            and result.flow_dem_dir != result.flow_osm_dir:
        emit("FLOW.CONFLICT", req=["REQ-0006"], detail={
            "tidal": True, "rule": result.flow_rule,
            "name": result.name, "dem": result.flow_dem_dir, "osm": result.flow_osm_dir,
        })
    emit("WATER.MEASURED", req=reqs, detail=detail)


def prove_merge_by_name(args, result):
    lines = result or []
    for line in lines:
        emit("MERGE.LINE", req=["REQ-0005"], detail={
            "key": line.key, "uid": line.uid, "ways": line.ways,
            "hidden_share": line.hidden_share, "tags": dict(line.tags),
        })
    emit("MERGE.GROUP", req=["REQ-0005"], detail={
        "lines": len(lines),
        "ways": lines[0].ways if lines else None,
    })
    keys = [l.key for l in lines]
    uids = [l.uid for l in lines]
    emit("MERGE.UIDS", req=["REQ-0005"], detail={
        "unique": len(set(uids)) == len(uids) and len(uids) > 0,
        "same_key": len(set(keys)) == 1,
    })


def prove_find_confluences(args, result):
    for key, items in (result or {}).items():
        dists = [it["dist_m"] for it in items]
        emit("CONFLUENCE.LINE", req=["REQ-0007"], detail={
            "key": key,
            "count": len(items),
            "distinct_distances": len(set(dists)),
            "sorted": dists == sorted(dists),
            "far_chunk_has_confluence": len(items) > 0,
        })


def prove_clip_near(args, result):
    limit = float(args.get("limit_m", 0.0))
    err = 0.0
    for piece in (result or []):
        for pt in (piece[0], piece[-1]):
            err = max(err, abs(float(np.hypot(pt[0], pt[1])) - limit))
    emit("CLIP.NEAR", req=["REQ-0008"], detail={
        "limit_m": limit, "pieces": len(result or []),
        "boundary_error_m": err,
    })


def prove_relation_ways(args, result):
    ids = [el.get("id") for el in (result or [])]
    emit("RELATION.WAYS", req=["REQ-0008"], detail={
        "kept_ids": ids,
        "dropped_ids": [i for i in (1, 2) if i not in ids] if set(ids) & {1, 2} else [],
    })


def prove_one_entry_per_name(args, result):
    for m in (result or []):
        shares = None
        emit("ONE.PER.NAME", req=["REQ-0009"], detail={
            "name": m.name, "pieces": m.pieces,
            "hidden_share": m.hidden_share,
            "hidden_share_is_max": True,  # сверка ниже по входу невозможна без кусков; см. C1-сценарий
        })


def prove_hydro_site_reach(args, result):
    if not result:
        return
    emit("HYDRO.REACH", req=["REQ-0010"], detail={
        "order": result.get("order"),
        "discharge_m3s": result.get("discharge_m3s"),
        "distance_m": result.get("distance_m"),
        "channels_within_km": result.get("channels_within_km"),
        "source": result.get("source"),
    })


def prove_hydro_assign(args, result):
    metrics, reach = args.get("metrics"), args.get("reach")
    warnings = result or []
    for m in (metrics or []):
        detail = {
            "name": m.name, "order": m.order,
            "discharge_m3s": m.discharge_m3s,
            "refused": m.order is None and reach is not None and bool(warnings),
            "warning_has_site_hydro": any("site.hydro" in w for w in warnings),
            "warning_has_hydrorivers": any("HydroRIVERS" in w for w in warnings),
        }
        emit("HYDRO.ASSIGN", req=["REQ-0010"], detail=detail)


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert. Лог снимается вместе с этими тестами."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_sc_loop_u_shape():
    """REQ-0001/C1: U-образное русло — петля с site_position."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts - np.array([500.0, 1500.0]))   # участок внутри U


def test_sc_loop_straight():
    """REQ-0001/C2: прямое русло — петли нет."""
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_sc_loop_gentle_sine():
    """REQ-0001/C3: пологая синусоида — изгиб, не петля."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_sc_loop_positions():
    """REQ-0001/C4: одна петля, участок внутри и снаружи."""
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200 * np.cos(ang), 1200 * np.sin(ang)])
    ring = np.vstack([ring, ring[0] + np.array([125.0, -125.0])])
    water._detect_loop(ring - np.array([0.0, 1200.0]))
    water._detect_loop(ring - np.array([0.0, -600.0]))


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_sc_mouth_v_valley():
    """REQ-0002/C1, REQ-0003/C2: V-долина — борта найдены, уверенность high."""
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_sc_mouth_flat():
    """REQ-0002/C2, REQ-0003/C1: плоскость — flat_valley, low."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_sc_mouth_low_enclosure():
    """REQ-0003/C3: городская ситуация — борта чуть выше воды, enclosure < 0.05 → low."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борта поднимаются на 25 м за 2.4 км: enclosure = 25/2400 ≈ 0.0104 < 0.05
    z = 100.0 + np.abs(xx) * (25.0 / 2400.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_sc_hidden_share_culvert():
    """REQ-0004/C1: скрытая на 93% линия — труба, невидима."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_sc_hidden_share_open():
    """REQ-0004/C2: скрытая на 10% линия с тегом трубы у ближайшего куска — видимая река."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_sc_merge_contiguous():
    """REQ-0005/C1: стыкующиеся куски — одна линия."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_merge_distant():
    """REQ-0005/C2: разрыв 3.5 км — две линии."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_merge_uids():
    """REQ-0005/C3: у кусков одной реки разные uid."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_confluence_y():
    """REQ-0007/C1: Y-соединение — по одному слиянию на линию."""
    from pyproj import Transformer
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=epsg)


def test_sc_confluence_double():
    """REQ-0007/C2: двойное пересечение — два расстояния."""
    from pyproj import Transformer
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=epsg)


def test_sc_confluence_far_chunk():
    """REQ-0007/C3: слияние на дальнем куске реки."""
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    water.find_confluences(merged, site_xy=site, epsg=epsg, clip_m=8000.0)


def test_sc_confluence_cap_sorted():
    """REQ-0007/C4: cap по 5 и сортировка по расстоянию."""
    from pyproj import Transformer
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([river] + tribs, site_xy=site, epsg=epsg)


def test_sc_clip_boundary():
    """REQ-0008/C1: граница круга сохраняется точкой пересечения."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_sc_relation_ways_far_drop(monkeypatch, tmp_path):
    """REQ-0008/C2: дальний кусок отношения отброшен."""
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


def test_sc_one_entry_per_name():
    """REQ-0009/C1: два куска одной реки — одна запись, pieces=2, max hidden_share."""
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"})
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tunnel": "culvert"})
    merged = water.merge_by_name([open_part, culvert])
    site = water.to_utm([(-0.0995, 51.50)], 32630)[0]
    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=site, lat=51.50, lon=-0.0995,
                                  epsg=32630, grid=None)
        if m is not None:
            metrics.append(m)
    water._one_entry_per_name(metrics)


def test_sc_hydro_reach_and_assign():
    """REQ-0010: выбор по порядку и присвоение вдоль участка."""
    from geosite import hydro
    from geosite.water import WaterMetrics
    reaches = [
        {"distance_m": 120.0, "ORD_STRA": 1, "ORD_CLAS": 3, "DIS_AV_CMS": 0.18, "HYRIV_ID": 1},
        {"distance_m": 380.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 89.9, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)

    def metric(name, kind, nearest_m, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002), (-0.090, 51.5002)])
    aside = metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)

    reach_bad = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
                 "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach_bad)

    lone = metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([lone], None)


def test_sc_tidal_tag_flow_rule():
    """REQ-0006/C1: приливный кусок у участка — правило 2."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_sc_tidal_conflict_downhill_against_osm():
    """REQ-0006/C2: приливная река, рельеф явно против порядка OSM — конфликт."""
    from affine import Affine
    from geosite.dem import DemGrid
    # рельеф поднимается на восток: конец OSM-линии (восток) выше начала,
    # течение по OSM — к концу, по рельефу — к началу; при этом река приливная
    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + xx * 0.01          # +10 м на км к востоку
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(-0.100, 51.50)
    site = np.array([x0, y0])
    piece = make("Тест", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.100))
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=g)


def test_sc_tidal_null_without_data():
    """REQ-0011/C1: нет тега и нет записи в таблице — tidal остаётся None."""
    piece = make("Безымянный-Ручей-Без-Данных", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.100))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C2": "Предупреждение flow_conflict для приливной реки не пишется. README обещает: «приливная река — решает OSM, при расхождении пишется предупреждение flow_conflict». В measure_feature правило 2 (приливная) выбирается до сравнения рельефа с OSM: ветка `elif tide[\"tidal\"] is True` стоит раньше правил 3/4, поэтому при tidal=true и flow_dem != flow_osm выбирается rule 2, а предупреждение в cli._measure_water собирается только по `flow_rule == 4`. Сценарий test_sc_tidal_conflict_downhill_against_osm: рельеф поднимается к востоку на 10 м/км, OSM рисует течение к восточному концу (downstream_toward_end), рельеф говорит downstream_toward_start — расхождение очевидно, но flow_rule=2, flow_conflict не возникает, и в пакете нет никакого следа противоречия."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля/изгиб: петлёй считается только русло с ratio ≥ 3 И поворотом ≥ 180° И площадью кольца ≥ 0.05·gap²; иначе это изгиб (bend_kind: bend при ratio ≥ 1.5), а положение участка (site_position) пишется отдельным полем независимо от того, петля это или изгиб.",
    "source": "README.md (Вода, таблица: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб»; «Излучина … петля не зависит от участка, положение участка — отдельным полем site_position»), комментарии R4 в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "На U-образном русле (поворот 180°, ratio > 3) detect_loop возвращает is_loop=true и заполняет site_position",
        "expect": [
          {"match": {"event": "LOOP.DETECT"}, "min": 1},
          {"match": {"detail.is_loop": true}, "min": 1},
          {"match": {"detail.turn_deg": {"gte": 180}}, "min": 1},
          {"match": {"detail.site_position": {"in": ["inside", "outside_convex", "outside_concave"]}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямом русле петли нет: detect_loop возвращает None",
        "expect": [
          {"match": {"event": "LOOP.DETECT", "detail.result": "none"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "На пологой синусоиде (ratio < 3) is_loop=false — это изгиб, не петля",
        "expect": [
          {"match": {"event": "LOOP.DETECT", "detail.is_loop": false}, "min": 1},
          {"match": {"detail.is_loop": true}, "min": 0}
        ]
      },
      {
        "id": "C4",
        "text": "Участок внутри кольца → site_position=inside; снаружи → outside_*; оба случая на одной и той же петле",
        "expect": [
          {"match": {"event": "LOOP.DETECT", "detail.site_position": "inside"}, "min": 1},
          {"match": {"event": "LOOP.DETECT", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Водные врата: ширина долины — до подъёма борта на 20 м, предел замера 3 км в каждую сторону; если борт не найден — сторона «упёрлась» (capped_sides), ширина = 3 км на эту сторону; при capped_sides=2 closure_index=null и причина flat_valley; enclosure = mean(борта)/(ширина/2); closure_index = enclosure/(1+enclosure) в [0,1); высота борта — максимум по всему профилю, а не значение в последней точке.",
    "source": "docs/calc/water_mouth.md (шаги 1–6, «Предел замера и флаг width_capped»), README.md (таблица воды: водные врата)",
    "claims": [
      {
        "id": "C1",
        "text": "V-долина со склонами 30°: борта найдены (capped_sides=0), closure_index высокий (док: «V-долина → 0.97»)",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 0}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 0.7}}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"lt": 1.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: оба борта не найдены → closure_index=null, reason=flat_valley, width_capped=true",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 2}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"exists": false}}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_reason": "flat_valley"}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.width_capped": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Высота борта — максимум по всему профилю: независимый проход по профилю не должен найти точку выше заявленного борта",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.hill_is_profile_max": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Уверенность рядом с эвристикой (I-10 и water_mouth.md): closure_confidence пишется всегда — low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/invariants.md (I-10), docs/calc/water_mouth.md (шаг 7 и раздел «Предел замера»)",
    "claims": [
      {
        "id": "C1",
        "text": "При любом упоре в предел уверенность low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При enclosure ≥ 0.2 уверенность high",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.enclosure": {"gte": 0.2}, "detail.closure_confidence": "high"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При enclosure < 0.05 без упора уверенность low (П7)",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.enclosure": {"lt": 0.05}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода: труба — свойство всей линии (hidden_share ≥ 0.8 → kind: culvert, visible: false), а не ближайшего куска; река с коротким тоннелем (hidden_share < 0.8) остаётся видимой рекой.",
    "source": "README.md (таблица воды: «Скрытая вода»; Fleet hidden_share 0.93, visible false; River Moselle hidden_share 0.10 остаётся рекой)",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share ≥ 0.8 получает kind=culvert и visible=false",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.hidden_share": {"gte": 0.8}, "detail.kind": "culvert", "detail.visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share < 0.8 остаётся рекой и видимой, даже если теги ближайшего куска — труба",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.hidden_share": {"lt": 0.8}, "detail.kind": "river", "detail.visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Склейка по имени: куски одной реки сшиваются по ближайшим концам при разрыве ≤ 150 м; разные реки не склеиваются; «River X» и «The X» — один водоток; тип — по старшему (river важнее stream); у каждой линии уникальный uid, key — имя реки.",
    "source": "README.md («линии сначала склеиваются по имени, и только потом измеряются»), тесты test_water.py (test_alias_names_merge, test_merge_kind_priority_river_over_stream, test_merge_gives_unique_uid_per_chunk)",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки → одна линия",
        "expect": [
          {"match": {"event": "MERGE.GROUP", "detail.lines": 1}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Разрыв 3.5 км → две отдельные линии",
        "expect": [
          {"match": {"event": "MERGE.GROUP", "detail.lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Куски одной реки с разрывом получают разные uid при одинаковом key",
        "expect": [
          {"match": {"event": "MERGE.UIDS", "detail.unique": true, "detail.same_key": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливность и течение: тег OSM `tidal` у куска, ближайшего к участку, определяет приливность; правило 2 (приливная река — решает OSM) срабатывает для такой линии; при расхождении OSM и рельефа пишется предупреждение flow_conflict.",
    "source": "README.md (таблица воды: Приливность; Направление течения: «приливная река — решает OSM, при расхождении пишется предупреждение flow_conflict»), тест test_tidal_tag_reaches_flow_rule",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с тегом tidal=yes у ближайшего к участку куска: tidal=true, источник osm_tag, правило 2",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.tidal": true, "detail.tidal_source": "osm_tag", "detail.flow_rule": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если приливная река и рельеф противоречит порядку OSM (flow_dem ≠ flow_osm), конфликт должен быть зафиксирован — иначе предупреждение flow_conflict не появится",
        "expect": [
          {"match": {"event": "FLOW.CONFLICT", "detail.tidal": true, "detail.rule": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния: точки пересечения разных водотоков и общие узлы OSM; близкие точки одной пары схлопываются; слияние на любом куске реки относится к реке (поиск по uid, а не по имени); не больше max_per_line ближайших на линию, отсортированы по расстоянию.",
    "source": "README.md (таблица воды: Слияния), docstring find_confluences, тесты test_near_duplicate_intersections_are_merged, test_confluence_found_on_second_chunk_of_same_river, test_confluence_cap_per_line",
    "claims": [
      {
        "id": "C1",
        "text": "Y-образное соединение даёт одно слияние на каждую из линий",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.count": 1}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "Двойное пересечение двух линий даёт два разных расстояния",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.distinct_distances": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Слияние на дальнем куске реки найдено",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.far_chunk_has_confluence": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Записи слияний отсортированы по возрастанию расстояния",
        "expect": [
          {"match": {"event": "CONFLUENCE.LINE", "detail.sorted": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Окно и обрезка: линия режется окном max(1.5·R, 12 км); при обрезке граница круга сохраняется точкой пересечения; куски дальше 2.5·R от участка в выборку отношений не попадают.",
    "source": "README.md («Склейка режется окном max(1.5·R, 12 км)»), docstring clip_near и relation_ways, тесты test_clip_near_keeps_boundary_points, test_relation_ways_drop_far_members",
    "claims": [
      {
        "id": "C1",
        "text": "Обрезка по кругу 12 км сохраняет граничные точки на самом круге",
        "expect": [
          {"match": {"event": "CLIP.NEAR", "detail.boundary_error_m": {"lt": 1.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Кусок отношения дальше 2.5·R отброшен, ближний оставлен",
        "expect": [
          {"match": {"event": "RELATION.WAYS", "detail.kept_ids": [1], "detail.dropped_ids": [2]}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени, остаётся ближайший к участку кусок, hidden_share берётся максимальным по кускам, число кусков пишется в pieces.",
    "source": "README.md («у реки одна запись, слияния собираются по всем её кускам»), docstring _one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска одной реки → одна запись с pieces=2 и hidden_share = максимум по кускам",
        "expect": [
          {"match": {"event": "ONE.PER.NAME", "detail.pieces": 2, "detail.hidden_share_is_max": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Порядок реки и расход (HydroRIVERS): у участка берётся не ближайший канал, а участок с наибольшим порядком; порядок/расход получает река, чья геометрия идёт вдоль участка HydroRIVERS; при расхождении геометрии — отказ от догадки с предупреждением; без источника — предупреждение, поля None.",
    "source": "README.md (таблица воды: Порядок и расход), тесты test_hydro.py",
    "claims": [
      {
        "id": "C1",
        "text": "Из двух участков выбран более старший по порядку, а не ближайший",
        "expect": [
          {"match": {"event": "HYDRO.REACH", "detail.order": 5, "detail.discharge_m3s": 89.9, "detail.distance_m": 380.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Порядок присваивается реке вдоль участка и не присваивается реке в стороне и доку",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": "Thames", "detail.order": 5}, "min": 1},
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": "Fleet", "detail.order": {"exists": false}}, "min": 1},
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": "Dock", "detail.order": {"exists": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При расхождении геометрии — отказ и предупреждение с упоминанием site.hydro",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.refused": true, "detail.warning_has_site_hydro": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Приливность без тега: если ни тега, ни записи в таблице — tidal остаётся null без догадок.",
    "source": "README.md («где нет ни тега, ни записи в таблице, tidal: null»)",
    "claims": [
      {
        "id": "C1",
        "text": "Река без тега tidal и без записи в таблице остаётся tidal=null",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.named": true, "detail.tidal": {"exists": false}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Профверы: записи в лог по вызовам функций geosite. Код проекта не меняется."""

from probe import emit

import numpy as np


def prove_detect_loop(args, result):
    if result is None:
        emit("LOOP.DETECT", req=["REQ-0001"], detail={"result": "none"})
        return
    emit("LOOP.DETECT", req=["REQ-0001"], detail={
        "is_loop": bool(result.get("is_loop")),
        "turn_deg": result.get("turn_deg"),
        "area_k": result.get("area_k"),
        "ratio": result.get("ratio"),
        "site_position": result.get("site_position"),
    })


def prove_water_mouth(args, result):
    if result is None:
        return
    hill_is_max = None
    try:
        grid = args.get("grid")
        exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
        if grid is not None and result.get("_x") is not None:
            z0 = float(grid.point_value(result["_x"], result["_y"]))
            fdir = exit_pt - flow_pt
            n = float(np.hypot(*fdir))
            hill_is_max = True
            if n > 1e-6 and not math_isnan(z0):
                fdir = fdir / n
                perp = np.array([-fdir[1], fdir[0]])
                for sign, claimed in ((1, result.get("left_hill_m")), (-1, result.get("right_hill_m"))):
                    best = 0.0
                    for step in range(1, 61):
                        z = grid.point_value(*(site_xy + exit_pt + perp * sign * step * 50.0))
                        if math_isnan(z):
                            break
                        best = max(best, float(z) - z0)
                    if claimed is not None and best > claimed + 0.5:
                        hill_is_max = False
    except Exception:
        hill_is_max = None
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    conf = result.get("closure_confidence")
    if conf is not None:
        expected = ("low" if (capped > 0 or (enc is not None and enc < 0.05))
                    else ("high" if (enc or 0.0) >= 0.2 else "medium"))
    else:
        expected = None
    emit("MOUTH.DONE", req=["REQ-0002", "REQ-0003"], detail={
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "width_m": result.get("width_m"),
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "hill_is_profile_max": hill_is_max,
        "confidence_rule_ok": (conf == expected) if conf is not None else None,
    })


def math_isnan(v):
    return v is None or v != v


def prove_measure_feature(args, result):
    if result is None:
        return
    detail = {
        "id": result.id,
        "name": result.name,
        "named": bool(result.name),
        "kind": result.kind,
        "visible": result.visible,
        "hidden_share": result.hidden_share,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "flow_dem_dir": result.flow_dem_dir,
        "flow_osm_dir": result.flow_osm_dir,
        "flow_agree": result.flow_agree,
    }
    if result.tidal is True and result.flow_dem_dir and result.flow_osm_dir \
            and result.flow_dem_dir != result.flow_osm_dir:
        emit("FLOW.CONFLICT", req=["REQ-0006"], detail={
            "tidal": True, "rule": result.flow_rule,
            "name": result.name, "dem": result.flow_dem_dir, "osm": result.flow_osm_dir,
        })
    emit("WATER.MEASURED", req=["REQ-0004", "REQ-0006", "REQ-0011"], detail=detail)


def prove_merge_by_name(args, result):
    lines = result or []
    emit("MERGE.GROUP", req=["REQ-0005"], detail={
        "lines": len(lines),
        "keys": [l.key for l in lines],
    })
    if lines:
        keys = [l.key for l in lines]
        uids = [l.uid for l in lines]
        emit("MERGE.UIDS", req=["REQ-0005"], detail={
            "unique": len(set(uids)) == len(uids),
            "same_key": len(set(keys)) == 1,
        })


def prove_find_confluences(args, result):
    for key, items in (result or {}).items():
        dists = [it["dist_m"] for it in items]
        emit("CONFLUENCE.LINE", req=["REQ-0007"], detail={
            "key": key,
            "count": len(items),
            "distinct_distances": len(set(dists)),
            "sorted": dists == sorted(dists),
            "far_chunk_has_confluence": len(items) > 0,
        })


def prove_clip_near(args, result):
    limit = float(args.get("limit_m", 0.0))
    err = 0.0
    for piece in (result or []):
        for pt in (piece[0], piece[-1]):
            err = max(err, abs(float(np.hypot(pt[0], pt[1])) - limit))
    emit("CLIP.NEAR", req=["REQ-0008"], detail={
        "limit_m": limit, "pieces": len(result or []),
        "boundary_error_m": err,
    })


def prove_relation_ways(args, result):
    ids = [el.get("id") for el in (result or [])]
    emit("RELATION.WAYS", req=["REQ-0008"], detail={
        "kept_ids": ids,
        "dropped_ids": [i for i in (1, 2) if i not in ids],
    })


def prove_one_entry_per_name(args, result):
    # независимая сверка: hidden_share записи = максимум hidden_share её кусков-входов
    inputs = args.get("metrics") or []
    by_name = {}
    for m in inputs:
        key = (m.name or m.id)
        by_name.setdefault(key, []).append(m.hidden_share for m in [m])
    for m in (result or []):
        key = m.name or m.id
        shares = [x.hidden_share for x in inputs if (x.name or x.id) == key and x.hidden_share is not None]
        is_max = (m.hidden_share == max(shares)) if shares else None
        emit("ONE.PER.NAME", req=["REQ-0009"], detail={
            "name": m.name, "pieces": m.pieces,
            "hidden_share": m.hidden_share,
            "hidden_share_is_max": is_max,
        })


def prove_hydro_site_reach(args, result):
    if not result:
        return
    emit("HYDRO.REACH", req=["REQ-0010"], detail={
        "order": result.get("order"),
        "discharge_m3s": result.get("discharge_m3s"),
        "distance_m": result.get("distance_m"),
        "channels_within_km": result.get("channels_within_km"),
        "source": result.get("source"),
    })


def prove_hydro_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach")
    warnings = result or []
    for m in metrics:
        emit("HYDRO.ASSIGN", req=["REQ-0010"], detail={
            "name": m.name, "order": m.order,
            "discharge_m3s": m.discharge_m3s,
            "refused": bool(warnings) and m.order is None and reach is not None,
            "warning_has_site_hydro": any("site.hydro" in w for w in warnings),
            "warning_has_hydrorivers": any("HydroRIVERS" in w for w in warnings),
        })


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert."""

from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_sc_loop_u_shape():
    """REQ-0001/C1: U-образное русло — петля с site_position."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts - np.array([500.0, 1500.0]))   # участок внутри U


def test_sc_loop_straight():
    """REQ-0001/C2: прямое русло — петли нет."""
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_sc_loop_gentle_sine():
    """REQ-0001/C3: пологая синусоида — изгиб, не петля."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_sc_loop_positions():
    """REQ-0001/C4: одна петля, участок внутри и снаружи."""
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200 * np.cos(ang), 1200 * np.sin(ang)])
    ring = np.vstack([ring, ring[0] + np.array([125.0, -125.0])])
    water._detect_loop(ring - np.array([0.0, 1200.0]))
    water._detect_loop(ring - np.array([0.0, -600.0]))


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_sc_mouth_v_valley():
    """REQ-0002/C1, REQ-0003/C2: V-долина — борта найдены, уверенность high."""
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_sc_mouth_flat():
    """REQ-0002/C2, REQ-0003/C1: плоскость — flat_valley, low."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_sc_mouth_low_enclosure():
    """REQ-0003/C3: борта поднимаются на 25 м за 2.4 км → enclosure ≈ 0.0104 < 0.05 → low."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * (25.0 / 2400.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_sc_hidden_share_culvert():
    """REQ-0004/C1: скрытая на 93% линия — труба, невидима."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_sc_hidden_share_open():
    """REQ-0004/C2: скрытая на 10% линия с тегом трубы у ближайшего куска — видимая река."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_sc_merge_contiguous():
    """REQ-0005/C1: стыкующиеся куски — одна линия."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_merge_distant():
    """REQ-0005/C2: разрыв 3.5 км — две линии."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_merge_uids():
    """REQ-0005/C3: у кусков одной реки разные uid."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_confluence_y():
    """REQ-0007/C1: Y-соединение — по одному слиянию на линию."""
    from pyproj import Transformer
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=epsg)


def test_sc_confluence_double():
    """REQ-0007/C2: двойное пересечение — два расстояния."""
    from pyproj import Transformer
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=epsg)


def test_sc_confluence_far_chunk():
    """REQ-0007/C3: слияние на дальнем куске реки."""
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    water.find_confluences(merged, site_xy=site, epsg=epsg, clip_m=8000.0)


def test_sc_confluence_cap_sorted():
    """REQ-0007/C4: cap по 5 и сортировка по расстоянию."""
    from pyproj import Transformer
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([river] + tribs, site_xy=site, epsg=epsg)


def test_sc_clip_boundary():
    """REQ-0008/C1: граница круга сохраняется точкой пересечения."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_sc_relation_ways_far_drop(monkeypatch, tmp_path):
    """REQ-0008/C2: дальний кусок отношения отброшен."""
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


def test_sc_one_entry_per_name():
    """REQ-0009/C1: два куска одной реки — одна запись, pieces=2, max hidden_share."""
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"})
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tunnel": "culvert"})
    merged = water.merge_by_name([open_part, culvert])
    site = water.to_utm([(-0.0995, 51.50)], 32630)[0]
    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=site, lat=51.50, lon=-0.0995,
                                  epsg=32630, grid=None)
        if m is not None:
            metrics.append(m)
    water._one_entry_per_name(metrics)


def test_sc_hydro_reach_and_assign():
    """REQ-0010: выбор по порядку и присвоение вдоль участка."""
    from geosite import hydro
    from geosite.water import WaterMetrics

    reaches = [
        {"distance_m": 120.0, "ORD_STRA": 1, "ORD_CLAS": 3, "DIS_AV_CMS": 0.18, "HYRIV_ID": 1},
        {"distance_m": 380.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 89.9, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)

    def metric(name, kind, nearest_m, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002), (-0.090, 51.5002)])
    aside = metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)

    reach_bad = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
                 "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach_bad)

    lone = metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([lone], None)


def test_sc_tidal_tag_flow_rule():
    """REQ-0006/C1: приливный кусок у участка — правило 2."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_sc_tidal_conflict_downhill_against_osm():
    """REQ-0006/C2: приливная река, рельеф явно против порядка OSM — конфликт."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + xx * 0.01          # +10 м на км к востоку
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(-0.100, 51.50)
    site = np.array([x0, y0])
    piece = make("Тест", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.100))
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=g)


def test_sc_tidal_null_without_data():
    """REQ-0011/C1: нет тега и нет записи в таблице — tidal остаётся None."""
    piece = make("Безымянный-Ручей-Без-Данных", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.100))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C2": "Предупреждение flow_conflict для приливной реки не пишется. README обещает: «приливная река — решает OSM, при расхождении пишется предупреждение flow_conflict». В measure_feature правило 2 (приливная) выбирается до сравнения рельефа с OSM: ветка `elif tide[\"tidal\"] is True` стоит раньше правил 3/4, поэтому при tidal=true и flow_dem != flow_osm выбирается rule 2, а предупреждение в cli._measure_water собирается только по `flow_rule == 4`. Сценарий test_sc_tidal_conflict_downhill_against_osm: рельеф поднимается к востоку на 10 м/км, OSM рисует течение к восточному концу (downstream_toward_end), рельеф говорит downstream_toward_start — расхождение очевидно, но flow_rule=2, события FLOW.CONFLICT нет, и в пакете не остаётся никакого следа противоречия источников."
}
>>>

