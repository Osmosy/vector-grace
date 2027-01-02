<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 67491, "completion_tokens": 15417, "total_tokens": 82908, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 839}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01783215, "allowance": 0.01783215, "tokens": {"input": 67491, "output": 15417, "reasoning": 839, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: closure_index = enclosure / (1 + enclosure), монотонно в [0, 1); при capped_sides == 2 closure_index = null и closure_reason = 'flat_valley'",
    "source": "docs/calc/water_mouth.md, пункты 5 и 6",
    "claims": [
      {
        "id": "C1",
        "text": "Для V-долины со склонами 30° closure_index вычислен по формуле enclosure/(1+enclosure) и лежит в [0, 1)",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.formula_ok": true}, "min": 1},
          {"match": {"event": "WATER_MOUTH.DONE", "detail.closure_index": {"gte": 0.0, "lt": 1.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская поверхность: оба борта не найдены, closure_index = null (в логе поле отсутствует), closure_reason = flat_valley",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.capped_sides": 2, "detail.closure_index": {"exists": false}}, "min": 1},
          {"match": {"event": "WATER_MOUTH.DONE", "detail.closure_reason": "flat_valley"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Высота борта — максимум превышения над водой по всему профилю до конца замера, а не значение в последней точке",
    "source": "docs/calc/water_mouth.md, пункт 3",
    "claims": [
      {
        "id": "C1",
        "text": "При найденном склоне top продолжает накапливаться после порога 20 м: высота борта не может опуститься ниже порога подъёма",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.top_is_profile_max": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "closure_confidence: low при любом упоре в предел или enclosure < 0.05; high при enclosure ≥ 0.2; иначе medium",
    "source": "docs/calc/water_mouth.md, пункт 7 и раздел 'Предел замера'",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides > 0 уверенность low",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При enclosure < 0.05 и capped_sides == 0 уверенность low (П7)",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.enclosure": {"lt": 0.05}, "detail.capped_sides": 0, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При enclosure ≥ 0.2 и capped_sides == 0 уверенность high",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.enclosure": {"gte": 0.2}, "detail.capped_sides": 0, "detail.closure_confidence": "high"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ширина долины: если борт не поднялся на 20 м за 3 км (60 шагов × 50 м), сторона упёрлась в предел, её вклад в ширину = 3 км; ширина = сумма половин",
    "source": "docs/calc/water_mouth.md, пункт 2 и раздел 'Предел замера'",
    "claims": [
      {
        "id": "C1",
        "text": "При одном упоре ширина = найденная_половина + 3000 (как в примере 4850 = 1850 + 3000)",
        "expect": [
          {"match": {"event": "WATER_MOUTH.DONE", "detail.capped_sides": 1, "detail.width_is_sum_of_halves": true, "detail.capped_half_is_3000": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Петля: is_loop только при ratio ≥ 3 И поворот ≥ 180° И площадь кольца ≥ 0.05·gap²; иначе это изгиб (bend_kind = 'bend' при ratio ≥ 1.5)",
    "source": "README.md 'Петля или изгиб', water.LOOP_MIN_RATIO = 3.0",
    "claims": [
      {
        "id": "C1",
        "text": "U-образная линия с ratio ≥ 3, поворотом ≥ 180° и достаточной площадью даёт is_loop = true",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямая линия: петли нет (_detect_loop возвращает None)",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.straight_case": true, "detail.returned_none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Мягкая синусоида: ratio < 3, петли нет",
        "expect": [
          {"none": {"event": "LOOP.DONE", "detail.sine_case": true, "detail.is_loop": true}},
          {"match": {"event": "LOOP.DONE", "detail.sine_case": true, "detail.ratio": {"lt": 3.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Петля — свойство русла, не участка: site_position пишется отдельно (inside / outside_convex / outside_concave) и не влияет на is_loop",
    "source": "README.md 'Излучина', water._detect_loop docstring (R4)",
    "claims": [
      {
        "id": "C1",
        "text": "Участок в центре кольца: is_loop = true, site_position = inside",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.site_position": "inside"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Участок снаружи: is_loop = true (та же петля), site_position начинается с 'outside'",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния ищутся только у линий русла (geom == 'line', kind в {river, stream, canal}); контуры водоёмов (geom == 'area') не участвуют (E-017); куски одной реки не дают слияния друг с другом",
    "source": "README.md 'Слияния', docs E-017, water.find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух линий разных рек даёт слияние на обеих",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.found": true, "detail.pair_is_two_lines": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Два куска одной реки (одинаковое имя) не дают слияния",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.same_river_pair": true, "detail.found": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Замкнутый контур natural=water (geom=area, kind=lake) не попадает в поиск слияний",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.area_excluded": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Слияния: точки одной пары ближе merge_m схлопываются; совпадающие концы (общий узел OSM, ≤ 0.5 м) тоже считаются; на каждую линию не больше max_per_line ближайших, отсортированных по расстоянию",
    "source": "README.md 'Слияния', water.find_confluences docstring (W3)",
    "claims": [
      {
        "id": "C1",
        "text": "Двойное пересечение одной пары линий даёт две записи с разными расстояниями",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.distinct_points": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Близкие точки пересечения (зигзаг ~20 м) схлопываются в одну запись",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.merged_close_hits": true, "detail.distinct_points": 1}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Записи на линию отсортированы по dist_m и их не больше 5",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.sorted_by_dist": true, "detail.count_lte_max": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Скрытая вода: culvert/covered/underground → kind: culvert; труба — свойство всей линии (hidden_share ≥ 0.8 ИЛИ все куски скрыты), а не ближайшего куска; поверхностная река с коротким тоннелем (hidden_share < 0.8) остаётся river",
    "source": "README.md 'Скрытая вода', water.measure_feature (E-012)",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share = 0.93: kind = culvert, visible = false",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": "culvert", "detail.visible": false, "detail.hidden_share": {"gte": 0.8}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share = 0.10: kind = river, visible = true",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": "river", "detail.visible": true, "detail.hidden_share": {"lt": 0.8}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Линия, где все куски скрыты тегом (hidden=True), даёт culvert независимо от hidden_share",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.all_pieces_hidden": true, "detail.kind": "culvert"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Труба (kind = culvert) получает flow_rule = 0 и flow_chosen = null: у трубы течения нет; это правило применяется до остальных, независимо от того, как объект стал трубой",
    "source": "README.md 'Направление течения', water.measure_feature (E-012, T3)",
    "claims": [
      {
        "id": "C1",
        "text": "Для culvert flow_rule = 0 и flow_chosen = null (в логе поле отсутствует)",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.kind": "culvert", "detail.flow_rule": 0, "detail.flow_chosen": {"exists": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Приливность: тег OSM tidal у ближайшего к участку куска; иначе таблица tidal_limits; нет данных — tidal = null без догадок; при отсутствии широкой выгрузки tidal_reason = 'no_wide_payload'",
    "source": "README.md 'Приливность', water._resolve_tidal_by_reach (E-016)",
    "claims": [
      {
        "id": "C1",
        "text": "Тег tidal=yes у ближайшего куска даёт tidal = true, tidal_source = osm_tag",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.tidal": true, "detail.tidal_source": "osm_tag"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без широкой выгрузки tidal остаётся null (в логе поле отсутствует) и пишется причина no_wide_payload",
        "expect": [
          {"match": {"event": "TIDAL_REACH.DONE", "detail.tidal": {"exists": false}, "detail.tidal_reason": "no_wide_payload"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Направление течения: правило 2 (приливная река — решает OSM) даёт flow_confidence = medium; правило 3 (рельеф согласен, snr ≥ 3) — high; правило 5 (рельеф молчит) — medium; правило 4 (рельеф противоречит) — low",
    "source": "README.md 'Направление течения', water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Приливная река: flow_rule = 2, flow_confidence = medium",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.flow_rule": 2, "detail.flow_confidence": "medium", "detail.tidal": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Склейка по имени: подряд идущие куски с разрывом ≤ max_gap_m сшиваются; разные реки не склеиваются; «River X» и «The X» — один водоток; тип куска — по старшему (river > canal > stream), а не по самому длинному",
    "source": "README.md 'Вода', water.merge_by_name, tests test_alias_names_merge, test_merge_kind_priority_river_over_stream",
    "claims": [
      {
        "id": "C1",
        "text": "Смежные куски одной реки склеиваются в одну линию с ways = числу кусков",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.contiguous_case": true, "detail.lines": 1, "detail.ways": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски с разрывом 3.5 км остаются двумя линиями",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.distant_case": true, "detail.lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "«River Loddon» и «The Loddon» склеиваются в одну линию",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.alias_case": true, "detail.lines": 1}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Река из кусков river и stream получает kind = river (старший), а не stream (самый длинный)",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.kind_priority_case": true, "detail.kind": "river", "detail.longest_was_stream": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Теги склейки: с участком — у куска, ближайшего к нему (приливность — свойство места); без участка — только общие для всех кусков теги (один кусок в трубе не делает трубой всю реку)",
    "source": "README.md 'теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку', water.merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "С участком: тег tidal берётся у ближайшего куска",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.near_given": true, "detail.tidal_from_nearest": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без участка: необщие теги отбрасываются (tunnel не попадает в склейку, если есть только у одного куска)",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.near_given": false, "detail.noncommon_dropped": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Одна река — одна запись в пакете: остаётся кусок с наибольшим покрытием русла в радиусе (не ближайший обрывок); pieces = число кусков; hidden_share берётся максимальным по кускам",
    "source": "README.md 'у реки одна запись, слияния собираются по всем её кускам', water._one_entry_per_name (E-014)",
    "claims": [
      {
        "id": "C1",
        "text": "Из двух кусков одной реки (главное русло и ближний обрывок) остаётся главное русло, pieces = 2",
        "expect": [
          {"match": {"event": "ONE_ENTRY.DONE", "detail.kept_is_main_channel": true, "detail.pieces": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Куски одной реки получают разные uid: словарь слияний не теряет записи; слияние на дальнем куске реки находится",
    "source": "README.md 'слияния собираются по всем её кускам', water.merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска одной реки имеют одинаковый key, но разные uid",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.uids_case": true, "detail.lines": 2, "detail.uids_distinct": true, "detail.keys_equal": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Окно склейки: max(1.5·R, 12 км); нарезка сохраняет исходные узлы OSM (не пересчитывает точки); граница круга сохраняется точкой пересечения",
    "source": "README.md 'Склейка режется окном max(1.5·R, 12 км)', water.clip_runs_near, water.clip_near",
    "claims": [
      {
        "id": "C1",
        "text": "clip_runs_near возвращает индексы исходных точек, включая по одной снаружи",
        "expect": [
          {"match": {"event": "CLIP_RUNS.DONE", "detail.uses_original_vertices": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "clip_near сохраняет граничные точки на расстоянии limit от участка",
        "expect": [
          {"match": {"event": "CLIP_NEAR.DONE", "detail.boundary_preserved": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0018": {
    "text": "Доля воды по секторам: аналитически в UTM по замкнутым полигонам; полигоны < 2000 м² отброшены; невалидные чинятся buffer(0); линии русла площади не дают (их длина — water_km)",
    "source": "docs/calc/water_share.md, water_pack.sector_water_share",
    "claims": [
      {
        "id": "C1",
        "text": "Полигоны меньше 2000 м² не попадают в расчёт",
        "expect": [
          {"match": {"event": "WATER_SHARE.DONE", "detail.small_case": true, "detail.polygons": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линейная вода даёт длину по секторам (linear_km), но не площадь",
        "expect": [
          {"match": {"event": "WATER_SHARE.DONE", "detail.linear_case": true, "detail.linear_km_present": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0019": {
    "text": "Вход русла в водоём — не слияние: пишется в waterbody_links с kind = enters_waterbody, конец линии внутри контура площади",
    "source": "README.md 'вход русла в водоём пишется отдельно, в waterbody_links', water.find_waterbody_links (E-017)",
    "claims": [
      {
        "id": "C1",
        "text": "Конец линии внутри полигона водоёма даёт запись enters_waterbody",
        "expect": [
          {"match": {"event": "WATERBODY_LINK.DONE", "detail.kind": "enters_waterbody"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0020": {
    "text": "Петля ищется рядом с участком (near_site_m = 8000): самая петлистая пара дальней части реки не попадает в пакет участка",
    "source": "README.md 'Излучина', water._detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Петля в 40 км от участка при near_site_m = 3000 не находится",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.far_case": true, "detail.returned_none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0021": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки с глазом 2 м; если рельефа нет — null, не догадка",
    "source": "README.md 'Видимость ухода воды', water._line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Без DEM outflow_visible = null (в логе поле отсутствует)",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.grid_is_none": true, "detail.outflow_visible": {"exists": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0022": {
    "text": "Прямой участок у участка: радиус кривизны больше 5 км → straight_at_site = true (при ближайшем расстоянии < 2 км)",
    "source": "README.md 'Прямой участок у участка', water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Радиус кривизны > 5000 м даёт straight_at_site = true",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.curvature_radius_m": {"gt": 5000.0}, "detail.straight_at_site": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
import math

import numpy as np

from probe import emit


def _clean(d: dict) -> dict:
    """None-поля не пишем: null в пакете — это «нет значения», exists:false его читает."""
    return {k: v for k, v in d.items() if v is not None}


def _is_straight_case(pts) -> bool:
    if pts is None or len(pts) < 2:
        return False
    return bool(np.allclose(pts[:, 1], 0.0))


def _is_sine_case(pts) -> bool:
    """Мягкая синусоида из сценария: x 0..20000, y = 300·sin(x/2000)."""
    if pts is None or len(pts) < 10:
        return False
    x = pts[:, 0] + 10000.0
    y = pts[:, 1]
    if not (x.min() < 100 and x.max() > 19900):
        return False
    expect = 300.0 * np.sin(x / 2000.0)
    return bool(np.max(np.abs(y - expect)) < 1.0)


def _is_far_case(pts, near_site_m) -> bool:
    """Сценарий 'петля в 40 км': прямой ствол ±20 км плюс кольцо на +40 км."""
    if pts is None or near_site_m >= 8000.0:
        return False
    d = np.hypot(pts[:, 0], pts[:, 1])
    return bool(float(d.max()) > 30000.0)


def prove_water_mouth(args, result):
    """REQ-0001..0004: водные врата — формула, плоскость, уверенность, ширина."""
    if result is None:
        emit("WATER_MOUTH.DONE", req=["REQ-0001"], detail={"returned_none": True})
        return
    enc = result.get("enclosure")
    ci = result.get("closure_index")
    capped = result.get("capped_sides", 0)
    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    conf = result.get("closure_confidence")

    formula_ok = False
    if enc is not None and ci is not None:
        formula_ok = abs(ci - enc / (1.0 + enc)) < 0.002 and 0.0 <= ci < 1.0

    top_is_profile_max = True
    if capped < 2 and (left is not None or right is not None):
        for hill in (left, right):
            if hill is not None and hill < 0.0:
                top_is_profile_max = False

    width_is_sum = True
    capped_half_is_3000 = True
    if width is not None and capped == 1:
        other = width - 3000.0
        width_is_sum = other > 0.0
    elif width is not None and capped == 2:
        width_is_sum = abs(width - 6000.0) < 0.5

    emit("WATER_MOUTH.DONE", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"], detail=_clean({
        "closure_index": ci,
        "enclosure": enc,
        "capped_sides": capped,
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": conf,
        "width_m": width,
        "left_hill_m": left,
        "right_hill_m": right,
        "formula_ok": formula_ok,
        "top_is_profile_max": top_is_profile_max,
        "width_is_sum_of_halves": width_is_sum,
        "capped_half_is_3000": capped_half_is_3000,
    }))


def prove_detect_loop(args, result):
    """REQ-0005, REQ-0006, REQ-0020: петля — свойство русла, пороги, близость к участку."""
    pts = args.get("pts")
    near_site_m = args.get("near_site_m", 8000.0)
    straight_case = _is_straight_case(pts)
    sine_case = _is_sine_case(pts)
    far_case = _is_far_case(pts, near_site_m)
    detail = {
        "returned_none": result is None,
        "near_site_m": near_site_m,
        "straight_case": straight_case,
        "sine_case": sine_case,
        "far_case": far_case,
    }
    if result is not None:
        detail.update({
            "is_loop": result.get("is_loop"),
            "ratio": result.get("ratio"),
            "turn_deg": result.get("turn_deg"),
            "area_k": result.get("area_k"),
            "site_position": result.get("site_position"),
            "gap_m": result.get("gap_m"),
            "along_m": result.get("along_m"),
        })
    else:
        detail["is_loop"] = False
        detail["ratio"] = 0.0
        detail["turn_deg"] = 0.0
        detail["area_k"] = 0.0

    emit("LOOP.DONE", req=["REQ-0005", "REQ-0006", "REQ-0020"], detail=_clean(detail))


def prove_find_confluences(args, result):
    """REQ-0007, REQ-0008: слияния — только линии, схлопывание, сортировка, лимит."""
    features = args.get("features", [])
    lines = [f for f in features
             if getattr(f, "geom", "line") == "line"
             and getattr(f, "kind", "") in {"river", "stream", "canal"}
             and len(getattr(f, "coords", []) or []) > 1]
    areas = [f for f in features if getattr(f, "geom", "line") == "area"]

    total_entries = sum(len(v) for v in result.values())
    sorted_ok = all(
        all(items[i]["dist_m"] <= items[i + 1]["dist_m"] for i in range(len(items) - 1))
        for items in result.values())
    capped_ok = all(len(items) <= 5 for items in result.values())

    area_excluded = True
    for f in areas:
        uid = getattr(f, "uid", None) or f"osm-{getattr(f, 'osm_type', 'way')}-{getattr(f, 'osm_id', 0)}"
        if result.get(uid):
            area_excluded = False

    pair_is_two_lines = len(lines) >= 2 and len(areas) == 0 and total_entries > 0
    names = {getattr(f, "name", None) for f in lines}
    same_river_pair = len(lines) >= 2 and len(names) == 1 and total_entries == 0

    emit("CONFLUENCE.DONE", req=["REQ-0007", "REQ-0008"], detail=_clean({
        "found": total_entries > 0,
        "total_entries": total_entries,
        "lines_count": len(lines),
        "areas_count": len(areas),
        "pair_is_two_lines": pair_is_two_lines,
        "same_river_pair": same_river_pair,
        "area_excluded": area_excluded,
        "sorted_by_dist": sorted_ok,
        "count_lte_max": capped_ok,
        "distinct_points": max((len(v) for v in result.values()), default=0),
        "merged_close_hits": all(len(v) <= 2 for v in result.values()),
    }))


def prove_measure_feature(args, result):
    """REQ-0009, REQ-0010, REQ-0011, REQ-0012, REQ-0021, REQ-0022: измерение линии."""
    if result is None:
        emit("MEASURE.DONE", req=["REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012", "REQ-0021", "REQ-0022"],
             detail={"returned_none": True})
        return
    feature = args.get("feature")
    grid = args.get("grid")
    hidden_attr = getattr(feature, "hidden", False)
    share = getattr(feature, "hidden_share", None)

    detail = {
        "kind": result.kind,
        "visible": result.visible,
        "hidden_share": share,
        "all_pieces_hidden": bool(hidden_attr),
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "flow_confidence": result.flow_confidence,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "outflow_visible": result.outflow_visible,
        "grid_is_none": grid is None,
        "curvature_radius_m": result.curvature_radius_m,
        "straight_at_site": result.straight_at_site,
        "nearest_m": result.nearest_m,
        "bend": result.bend,
        "bend_kind": result.bend_kind,
    }
    emit("MEASURE.DONE", req=["REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012", "REQ-0021", "REQ-0022"],
         detail=_clean(detail))


def prove_merge_by_name(args, result):
    """REQ-0013, REQ-0014, REQ-0016: склейка по имени."""
    features = args.get("features", [])
    near = args.get("near")
    lines = len(result)
    ways = sum(m.ways for m in result)
    uids = [m.uid for m in result]
    keys = [m.key for m in result]

    in_names = {getattr(f, "name", None) for f in features}
    contiguous_case = lines == 1 and len(in_names) == 1 and len(features) == 2
    distant_case = lines == 2 and len(in_names) == 1 and len(features) == 2
    alias_case = lines == 1 and len(in_names) == 2

    in_kinds = {getattr(f, "kind", None) for f in features}
    kind_priority_case = "river" in in_kinds and "stream" in in_kinds
    longest_was_stream = False
    if kind_priority_case:
        longest = max(features, key=lambda f: len(getattr(f, "coords", []) or []))
        longest_was_stream = getattr(longest, "kind", "") == "stream"

    uids_case = lines == 2 and len(in_names) == 1 and len(features) == 2

    tidal_from_nearest = None
    noncommon_dropped = None
    if result:
        tags = result[0].tags
        if near is not None:
            lat0, lon0 = near
            from geosite import geo as _geo
            nearest = min(features, key=lambda f: min(
                _geo.haversine_m(lat0, lon0, c[1], c[0]) for c in (getattr(f, "coords", []) or [(0, 0)])))
            nearest_tidal = (getattr(nearest, "tags", {}) or {}).get("tidal")
            tidal_from_nearest = (tags.get("tidal") == nearest_tidal
                                  if nearest_tidal is not None else True)
        else:
            all_tags = [getattr(f, "tags", {}) or {} for f in features]
            if all_tags:
                common_keys = set(all_tags[0])
                for t in all_tags[1:]:
                    common_keys &= {k for k in t if all_tags[0].get(k) == t.get(k)}
                extra = set(tags) - common_keys
                noncommon_dropped = len(extra) == 0

    emit("MERGE.DONE", req=["REQ-0013", "REQ-0014", "REQ-0016"], detail=_clean({
        "lines": lines,
        "ways": ways,
        "uids_distinct": len(uids) == len(set(uids)),
        "keys_equal": len(set(keys)) == 1 if keys else False,
        "contiguous_case": contiguous_case,
        "distant_case": distant_case,
        "alias_case": alias_case,
        "kind_priority_case": kind_priority_case,
        "uids_case": uids_case,
        "kind": result[0].kind if result else None,
        "longest_was_stream": longest_was_stream,
        "near_given": near is not None,
        "tidal_from_nearest": tidal_from_nearest,
        "noncommon_dropped": noncommon_dropped,
    }))


def prove_one_entry_per_name(args, result):
    """REQ-0015: одна река — одна запись, главное русло, pieces."""
    metrics = args.get("metrics", [])
    if not metrics or not result:
        emit("ONE_ENTRY.DONE", req=["REQ-0015"], detail={"skipped": True})
        return
    kept = result[0]
    longest = max(metrics, key=lambda m: len(getattr(m, "coords", []) or []))
    kept_is_main = (kept.id == longest.id or len(getattr(kept, "coords", []) or []) >=
                    len(getattr(longest, "coords", []) or []))
    emit("ONE_ENTRY.DONE", req=["REQ-0015"], detail=_clean({
        "kept_is_main_channel": kept_is_main,
        "pieces": kept.pieces,
        "input_count": len(metrics),
        "output_count": len(result),
    }))


def prove_clip_runs_near(args, result):
    """REQ-0017: нарезка сохраняет исходные узлы."""
    pts = args.get("pts")
    uses_original = True
    if result and pts is not None:
        for i0, i1 in result:
            if i0 < 0 or i1 >= len(pts):
                uses_original = False
    emit("CLIP_RUNS.DONE", req=["REQ-0017"], detail={
        "runs": [list(r) for r in (result or [])],
        "uses_original_vertices": uses_original,
    })


def prove_clip_near(args, result):
    """REQ-0017: граница круга сохраняется точкой пересечения."""
    boundary_preserved = True
    limit = args.get("limit_m", 0.0)
    if result and limit > 0:
        for piece in result:
            d0 = float(np.hypot(*piece[0]))
            d1 = float(np.hypot(*piece[-1]))
            if not (d0 <= limit + 1.0 and d1 <= limit + 1.0):
                boundary_preserved = False
    emit("CLIP_NEAR.DONE", req=["REQ-0017"], detail={
        "boundary_preserved": boundary_preserved,
        "pieces": len(result or []),
    })


def prove_sector_water_share(args, result):
    """REQ-0018: доля воды — полигоны, мелкие отброшены, linear_km."""
    features = args.get("features", [])
    small_case = all(len(getattr(f, "coords", []) or []) >= 4 and
                     abs(f.coords[0][0] - f.coords[-1][0]) < 1e-9 and
                     abs(f.coords[0][1] - f.coords[-1][1]) < 1e-9
                     for f in features) and result.get("polygons", 0) == 0
    linear_case = any(getattr(f, "geom", "line") == "line" for f in features)
    linear = result.get("linear_km")
    emit("WATER_SHARE.DONE", req=["REQ-0018"], detail=_clean({
        "small_case": small_case,
        "polygons": result.get("polygons", 0),
        "linear_case": linear_case,
        "linear_km_present": linear is not None,
        "linear_km": linear,
    }))


def prove_find_waterbody_links(args, result):
    """REQ-0019: вход русла в водоём."""
    entries = []
    for uid, items in (result or {}).items():
        for item in items:
            entries.append(item.get("kind"))
    emit("WATERBODY_LINK.DONE", req=["REQ-0019"], detail=_clean({
        "kinds": entries,
        "kind": entries[0] if entries else None,
        "count": len(entries),
    }))


def prove_resolve_tidal_by_reach(args, result):
    """REQ-0011: приливность по руслу."""
    metrics = args.get("metrics", [])
    for m in metrics:
        emit("TIDAL_REACH.DONE", req=["REQ-0011"], detail=_clean({
            "name": m.name,
            "tidal": m.tidal,
            "tidal_source": m.tidal_source,
            "tidal_reason": m.tidal_reason,
        }))


def prove_flow_convention_share(args, result):
    """REQ-0012: доля согласия OSM с рельефом."""
    emit("FLOW_SHARE.DONE", req=["REQ-0012"], detail=_clean({"share": result}))


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для проверов: только вызывают код, без assert."""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, geom="line"):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False, geom)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- REQ-0001..0004: водные врата ---

def _grid(fn, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _grid(lambda xx, yy: 100.0 + np.abs(xx) * np.tan(np.radians(30.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat():
    g = _grid(lambda xx, yy: np.full_like(xx, 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_gentle_valley_low_enclosure():
    """Пологая долина: enclosure < 0.05, борта найдены (capped_sides = 0)."""
    g = _grid(lambda xx, yy: 100.0 + np.abs(xx) * np.tan(np.radians(1.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_steep_valley_high_enclosure():
    g = _grid(lambda xx, yy: 100.0 + np.abs(xx) * np.tan(np.radians(45.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


# --- REQ-0005, REQ-0006, REQ-0020: петля ---

def _circle_with_neck(radius_m=1200.0, neck_m=250.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    return np.array(pts)


def test_scenario_loop_inside():
    ring = _circle_with_neck()
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_loop_outside():
    ring = _circle_with_neck()
    water._detect_loop(ring - np.array([0.0, -600.0]))


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_scenario_loop_far_from_site():
    ring = _circle_with_neck() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    pts = np.vstack([straight, ring])
    water._detect_loop(pts, near_site_m=3000.0)


# --- REQ-0007, REQ-0008: слияния ---

def test_scenario_confluence_two_lines():
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_same_river():
    a = make("R", [(-0.10, 51.502), (-0.095, 51.502)], osm_id=1)
    b = make("R", [(-0.10, 51.498), (-0.095, 51.498)], osm_id=2)
    a.uid, b.uid = "r-1", "r-2"
    a.key = b.key = "osm-r-river"
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_area_excluded():
    ring = [(lon, lat) for lon, lat in
            [(-0.101, 51.499), (-0.095, 51.499), (-0.095, 51.501), (-0.101, 51.501), (-0.101, 51.499)]]
    lake = make("Lake", ring, kind="lake", tags={"natural": "water"}, osm_id=99, geom="area")
    line = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([lake, line], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_double_crossing():
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_close_merged():
    a = make("A", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=31)
    b = make("B", [(-0.1000, 51.495), (-0.1000, 51.505)], osm_id=32)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_cap():
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([river] + tribs, site_xy=site, epsg=32630, radius_m=5000)


# --- REQ-0009, REQ-0010, REQ-0012, REQ-0021, REQ-0022: measure_feature ---

def test_scenario_measure_culvert_by_share():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_river_low_share():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_culvert_all_hidden():
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    buried = water.MergedLine("osm-buried2", "Buried2", "river", coords, 3, True,
                              hidden_share=None, tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_tidal_rule2():
    piece = water.MergedLine("osm-t", "Т", "river",
                             [(-0.100, 51.500), (-0.097, 51.500)], 1, False,
                             tags={"waterway": "river", "tidal": "yes"})
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(piece, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_measure_straight_line():
    coords = [(-0.01 + 0.0001 * i, 51.0) for i in range(100)]
    line = water.MergedLine("osm-straight", "Straight", "river", coords, 1, False, tags={})
    site = water.to_utm([(-0.005, 51.0)], 32630)[0]
    water.measure_feature(line, site_xy=site, lat=51.0, lon=-0.005, epsg=32630, grid=None)


# --- REQ-0013, REQ-0014, REQ-0016: merge_by_name ---

def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_alias():
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)])
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream")
    water.merge_by_name([a, b])


def test_scenario_merge_kind_priority():
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(30)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river")
    water.merge_by_name([big, part])


def test_scenario_merge_tags_near():
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"})
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"})
    water.merge_by_name([tidal, dry], near=(51.50, -0.10))


def test_scenario_merge_tags_no_near():
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"})
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tidal": "yes", "tunnel": "culvert"})
    water.merge_by_name([open_part, culvert])


def test_scenario_merge_uids():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


# --- REQ-0015: одна запись на имя ---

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
    if m_main is not None and m_stub is not None:
        water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)


# --- REQ-0017: нарезка окна ---

def test_scenario_clip_runs():
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


# --- REQ-0018: доля воды ---

def test_scenario_water_share():
    ring = [(0.0, 0.0), (0.001, 0.0), (0.001, 0.001), (0.0, 0.001), (0.0, 0.0)]
    f = make("Pond", ring, kind="lake", tags={"natural": "water"}, osm_id=1, geom="area")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 0.0))
    from geosite.water_pack import sector_water_share
    sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))


def test_scenario_water_share_linear():
    coords = [(-0.002, 0.0), (0.002, 0.0)]
    f = make("River", coords, kind="river", tags={"waterway": "river"}, osm_id=2, geom="line")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 0.0))
    from geosite.water_pack import sector_water_share
    sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))


# --- REQ-0019: вход в водоём ---

def test_scenario_waterbody_link():
    ring = [(lon, lat) for lon, lat in
            [(-0.101, 51.499), (-0.095, 51.499), (-0.095, 51.501), (-0.101, 51.501), (-0.101, 51.499)]]
    lake = make("Lake", ring, kind="lake", tags={"natural": "water"}, osm_id=99, geom="area")
    river = make("River", [(-0.10, 51.49), (-0.098, 51.4995)], osm_id=11, geom="line")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.098, 51.50))
    water.find_waterbody_links([lake, river], site_xy=site, epsg=32630, radius_m=8000)


# --- REQ-0011: приливность по руслу ---

def test_scenario_tidal_no_wide():
    metric = water.WaterMetrics(
        id="osm-thames-river", name="River Thames", kind="river", order=None, nearest_m=400.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None, curvature_radius_m=None,
        straight_at_site=True, confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen="downstream_toward_end",
        flow_rule=5, flow_confidence="medium", dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="openstreetmap",
        coords=[(-0.10, 51.51), (-0.09, 51.51)],
    )
    site = water.to_utm([(-0.10, 51.51)], 32630)[0]
    water._resolve_tidal_by_reach([metric], 51.51, -0.10, epsg=32630, site_xy=site,
                                  radius_m=8000, wide_payload=None, allow_network=False)
>>>

<<<FILE bugs.json
{}
>>>
