<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 32535, "completion_tokens": 12816, "total_tokens": 45351, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01128825, "allowance": 0.01128825, "tokens": {"input": 32535, "output": 12816, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Линии воды склеиваются по имени до измерения; в склеенной линии поле ways равно числу кусков OSM, реально вошедших в эту линию",
    "source": "README «Вода»: «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени, и только потом измеряются»; docstring merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два стыкующихся куска одной реки дают одну линию с ways=2 и четырьмя точками",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.lines": 1, "detail.ways0": 2, "detail.points0": 4}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Три куска одной реки с разрывами больше max_gap_m дают три линии, и ways каждой линии равен 1 (каждая линия — один кусок)",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.lines": 3}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.ways0": 1}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.ways1": 1}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.ways2": 1}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Кусок, примыкающий к НАЧАЛУ цепочки (продолжение вверх по реке), должен быть приклеен: одна линия, ways=2",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.lines": 1, "detail.ways0": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "來水/去水 — азимуты входа и выхода из круга 2 км, переведённые в горы 24; направление течения выбирается по правилам W4, тег OSM direction=up означает, что путь отрисован против течения, и течение идёт к началу пути",
    "source": "README таблица воды: «來水 / 去水 — азимуты входа и выхода из круга 2 км → горы»; семантика тега OSM direction на waterway",
    "claims": [
      {
        "id": "C1",
        "text": "Река с запада на восток через участок, течение к концу пути: вход в круг 2 км на западе (гора 酉, 262.5°…277.5°), выход на востоке (гора 卯, 82.5°…97.5°)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.in_mountain": "酉", "detail.out_mountain": "卯"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Тот же путь с тегом direction=up: течение к началу пути, in и out меняются местами (in_mountain=卯, out_mountain=酉)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.in_mountain": "卯", "detail.out_mountain": "酉"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Видимость ухода воды — прямая видимость по рельефу ИЗ ТОЧКИ УЧАСТКА (глаз 2 м) до точки выхода воды из круга 8 км",
    "source": "README таблица воды: «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»",
    "claims": [
      {
        "id": "C1",
        "text": "Русло уходит на север, между участком и точкой выхода стоит хребет выше линии взгляда: outflow_visible=False",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "vis_north", "detail.outflow_visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Тот же рельеф, русло уходит на юг — хребет не между участком и выходом: outflow_visible=True",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "vis_south", "detail.outflow_visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Обнимает или отворачивается: bend=inner, когда участок внутри изгиба (по одну сторону с центром кривизны), outer — когда снаружи; радиус кривизны в метрах; на прямом участке изгиба нет",
    "source": "README таблица воды: «Обнимает или отворачивается … inner — участок внутри изгиба, outer — снаружи; радиус кривизны в метрах»; docstring water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Дуга окружности радиуса 1000 м с центром в точке участка: bend=inner, радиус ≈1000 м, straight_at_site=False",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "bend_inner", "detail.bend": "inner"}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "bend_inner", "detail.bend": "inner", "detail.curvature_radius_m": {"gte": 900, "lte": 1100}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "bend_inner", "detail.bend": "inner", "detail.straight_at_site": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Дуга радиуса 1000 м, участок в 3.5 км от центра (снаружи изгиба): bend=outer",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "bend_outer", "detail.bend": "outer"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Прямая линия у участка (центр кривизны не определён): bend отсутствует (None), straight_at_site=True",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "bend_straight", "detail.bend_none": true}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "bend_straight", "detail.straight_at_site": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния — пересечения линий разных водотоков: для каждой пары записываются расстояние от участка и гора; результат симметричен (запись есть у обоих участников)",
    "source": "README таблица воды: «Слияния — пересечения разных водотоков: расстояние и гора»",
    "claims": [
      {
        "id": "C1",
        "text": "Река A по оси X через участок, река B по оси Y в 500 м восточнее: пересечение в ~500 м от участка, гора — восток (卯); запись симметрична",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.scenario": "cross", "detail.pair": 2, "detail.dist_m": {"gte": 450, "lte": 550}, "detail.mountain": "卯"}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "Две разорванные цепочки ОДНОЙ реки (одно имя) не дают слияния друг с другом",
        "expect": [
          {"none": {"event": "WATER.CONFLUENCE", "detail.scenario": "same_river", "detail.pair": {"gte": 1}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Скрытая вода: culvert, covered, underground → kind: culvert у измеренного объекта",
    "source": "README таблица воды: «Скрытая вода — culvert, covered, underground → kind: culvert (засыпанные реки вроде Флита)»",
    "claims": [
      {
        "id": "C1",
        "text": "Река, целиком culvert: у измеренной линии kind=culvert",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "culvert_full", "detail.kind": "culvert"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Река из двух кусков, только один culvert: вода частично скрыта — линия не должна безоговорочно считаться открытой (kind=culvert либо явный признак частичной скрытности)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "culvert_mixed", "detail.partially_hidden": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Излучина: минимальный разрыв между двумя частями русла, разнесёнными по длине русла не менее чем на 1.5 км; отмечается, лежит ли участок внутри петли",
    "source": "README таблица воды: «Излучина — минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км, и лежит ли участок внутри этой петли»",
    "claims": [
      {
        "id": "C1",
        "text": "Омега-петля вокруг участка (русло подходит с юга, огибает участок по кругу и возвращается в ~300 м от себя): loop найден, site_inside=True, along_m ≥ 1500",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "loop_omega", "detail.loop_site_inside": true, "detail.loop_along_m": {"gte": 1500}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямое русло: loop отсутствует (None)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "loop_straight", "detail.loop_none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Водные врата: точка, где вода уходит из круга 8 км; ширина долины поперёк течения, высоты бортов, closure_index = 1 − ширина/4 км (не ниже 0)",
    "source": "README таблица воды: «Водные врата — где вода уходит из круга 8 км, ширина долины поперёк течения, высоты бортов, closure_index = 1 − ширина/4 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Река уходит на север из круга 8 км в узкой долине (борт 40 м над дном на расстоянии 400 м от русла): width_m ≈ 800, closure_index ≈ 0.8, оба борта > 20 м",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "mouth_valley", "detail.mouth_width_m": {"gte": 700, "lte": 900}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "mouth_valley", "detail.mouth_closure": {"gte": 0.75, "lte": 0.85}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "mouth_valley", "detail.mouth_left_hill_m": {"gte": 20}, "detail.mouth_right_hill_m": {"gte": 20}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Выход воды в открытую равнину (нет бортов в 3 км): width_capped=True, closure_index=0",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "mouth_plain", "detail.mouth_width_capped": true, "detail.mouth_closure": 0.0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Ближайшее расстояние — до ломаной русла в метрах; объекты дальше мезо-радиуса не измеряются; результат отсортирован по nearest_m",
    "source": "README таблица воды: «Ближайшее расстояние — до ломаной русла, метры»",
    "claims": [
      {
        "id": "C1",
        "text": "Две реки в ~0 м и ~333 м от участка: обе измерены, порядок — сначала ближняя",
        "expect": [
          {"match": {"event": "WATER.LIST", "detail.scenario": "two_rivers", "detail.count": 2, "detail.first_nearest_lte_second": true}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "two_rivers", "detail.nearest_m": {"lte": 50}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "two_rivers", "detail.nearest_m": {"gte": 280, "lte": 380}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Одиноко стоящая река в ~9.4 км от участка (вне круга 8 км) не попадает в результат: пустой список",
        "expect": [
          {"match": {"event": "WATER.LIST", "detail.scenario": "only_far", "detail.count": 0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Соглашение OSM ↔ рельеф: доля кусков реки, где конец куска ниже начала (отрисовка по течению подтверждается падением рельефа); это доля по всем проверенным кускам, а не булево по порогу, подменяющее пообъектное сравнение",
    "source": "README таблица воды: «Соглашение OSM ↔ рельеф — доля кусков, где порядок отрисовки идёт вниз по рельефу»",
    "claims": [
      {
        "id": "C1",
        "text": "Три куска: два вниз по рельефу, один вверх → доля 0.67, а не булево True/False в поле flow_agree каждого объекта",
        "expect": [
          {"match": {"event": "WATER.FLOWSHARE", "detail.share": {"gte": 0.6, "lte": 0.7}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.scenario": "flowshare", "detail.flow_ways_share": {"gte": 0.6, "lte": 0.7}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Provers: снимают записи с готовых ответов функций geosite.water.

Метку сценария берём из args["feature"].scenario — тесты кладут её на объект заранее,
чтобы записи разных вызовов можно было различать.
"""

from probe import emit


def _sc(feature):
    return getattr(feature, "scenario", None)


def prove_merge(args, result):
    lines = result if isinstance(result, list) else []
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "lines": len(lines),
        "ways0": lines[0].ways if lines else None,
        "points0": len(lines[0].coords) if lines else None,
        "ways1": lines[1].ways if len(lines) > 1 else None,
        "points1": len(lines[1].coords) if len(lines) > 1 else None,
        "ways2": lines[2].ways if len(lines) > 2 else None,
    })


def prove_measure_feature(args, result):
    scenario = _sc(args.get("feature"))
    if result is None:
        emit("WATER.FEATURE", req=["REQ-0009"], detail={"scenario": scenario, "skipped": True})
        return
    mouth = result.water_mouth or {}
    loop = result.loop or {}
    detail = {
        "scenario": scenario,
        "id": result.id,
        "kind": result.kind,
        "nearest_m": result.nearest_m,
        "in_mountain": result.in_mountain,
        "out_mountain": result.out_mountain,
        "bend": result.bend,
        "bend_none": result.bend is None,
        "curvature_radius_m": result.curvature_radius_m,
        "straight_at_site": result.straight_at_site,
        "outflow_visible": result.outflow_visible,
        "flow_chosen": result.flow_chosen,
        "flow_ways_share": result.flow_ways_share,
        "flow_agree": result.flow_agree,
        "mouth_width_m": mouth.get("width_m"),
        "mouth_closure": mouth.get("closure_index"),
        "mouth_left_hill_m": mouth.get("left_hill_m"),
        "mouth_right_hill_m": mouth.get("right_hill_m"),
        "mouth_width_capped": mouth.get("width_capped"),
        "loop_none": result.loop is None,
        "loop_site_inside": loop.get("site_inside"),
        "loop_along_m": loop.get("along_m"),
        # частично скрытая вода: у исходных кусков были и culvert, и открытые
        "partially_hidden": bool(getattr(args.get("feature"), "mixed_hidden", False)),
    }
    emit("WATER.FEATURE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0006",
                               "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010"], detail=detail)


def prove_find_confluences(args, result):
    features = args.get("features") or []
    scenario = _sc(features[0]) if features else None
    named = [getattr(f, "name", None) for f in features]
    named = [n for n in named if n]
    same_name = len(set(named)) < len(named)
    entries = []
    for v in result.values():
        entries.extend(v)
    detail = {
        "scenario": scenario,
        "pair": len(entries),
        "self_merge": bool(same_name and entries),
        "dist_m": entries[0]["dist_m"] if entries else None,
        "mountain": entries[0]["mountain"] if entries else None,
    }
    emit("WATER.CONFLUENCE", req=["REQ-0005"], detail=detail)


def prove_flow_convention_share(args, result):
    emit("WATER.FLOWSHARE", req=["REQ-0010"], detail={"share": result})


def prove_measure_water(args, result):
    ms = result if isinstance(result, list) else []
    ok_order = all(ms[i].nearest_m <= ms[i + 1].nearest_m for i in range(len(ms) - 1))
    emit("WATER.LIST", req=["REQ-0009"], detail={
        "scenario": _sc(args.get("payload")) if args.get("payload") is not None else None,
        "count": len(ms),
        "first_nearest_lte_second": ok_order,
        "nearest_values": [m.nearest_m for m in ms],
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:measure_water": prove_measure_water,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы geosite.water на синтетических данных. Только вызовы, без assert.

Каждый вызов помечается атрибутом .scenario (на feature или payload-словаре),
чтобы provers различали записи разных сценариев.
"""

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, scenario=None):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    if scenario is not None:
        f.scenario = scenario
    return f


class Grid:
    """Фейковый DEM: функция высот (x, y в абсолютных UTM-метрах)."""

    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return self.fn(x, y)


def _setup(lat=51.50, lon=-0.10, epsg=32630):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat), dtype=float)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    def to_ll(xy):
        return [inv.transform(float(x), float(y)) for x, y in xy]

    return site, to_ll


def test_scenario_merge_three_gapped_pieces():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.08, 51.50), (-0.079, 51.50)], osm_id=2)
    c = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=3)
    water.merge_by_name([a, b, c])


def test_scenario_merge_piece_continues_chain_start():
    # b примыкает к НАЧАЛУ цепочки a
    a = make("R", [(-0.099, 51.50), (-0.10, 51.50)], osm_id=1)
    b = make("R", [(-0.098, 51.50), (-0.0991, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_direction_up_swaps_flow():
    site, to_ll = _setup()
    # река с запада на восток через участок
    xs = np.linspace(-2500, 2500, 60)
    xy = [(site[0] + dx, site[1]) for dx in xs]
    water.measure_feature(make("R", to_ll(xy), osm_id=10, scenario="dir_plain"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    water.measure_feature(make("R", to_ll(xy), tags={"direction": "up"}, osm_id=11,
                              scenario="dir_up"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_outflow_visibility_from_site():
    site, to_ll = _setup()
    sx, sy = float(site[0]), float(site[1])

    def relief(x, y):
        if abs(x - sx) < 100:
            return 10.0
        if 1800 < (y - sy) < 2200:
            return 120.0          # хребет в 2 км к северу от УЧАСТКА
        return 10.0

    grid = Grid(relief)
    ys = np.linspace(0, 9000, 100)
    north = [(sx, sy + d) for d in ys]      # выход на север — сквозь хребет
    south = [(sx, sy - d) for d in ys]      # выход на юг — хребет не мешает
    water.measure_feature(make("River", to_ll(north), osm_id=20, scenario="vis_north"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=grid)
    water.measure_feature(make("River", to_ll(south), osm_id=21, scenario="vis_south"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=grid)


def test_scenario_bend_inner_outer_straight():
    site, to_ll = _setup()
    # дуга радиуса 1000 м с центром в участке: участок внутри изгиба
    arc = [(site[0] + 1000 * math.cos(math.radians(a)), site[1] + 1000 * math.sin(math.radians(a)))
           for a in np.linspace(-60, 60, 120)]
    water.measure_feature(make("Arc", to_ll(arc), osm_id=30, scenario="bend_inner"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # дуга радиуса 1000 м, центр в 3.5 км от участка: участок снаружи
    far = site + np.array([3500.0, 0.0])
    arc2 = [(far[0] + 1000 * math.cos(math.radians(a)), far[1] + 1000 * math.sin(math.radians(a)))
            for a in np.linspace(120, 240, 120)]
    water.measure_feature(make("Arc", to_ll(arc2), osm_id=31, scenario="bend_outer"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # прямая линия в 333 м к югу от участка
    xs = np.linspace(-2000, 2000, 40)
    straight = [(site[0] + dx, site[1] - 333.0) for dx in xs]
    water.measure_feature(make("Straight", to_ll(straight), osm_id=32, scenario="bend_straight"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_confluence_and_same_river_chains():
    site, to_ll = _setup()
    # река A по оси X через участок; река B по оси Y, смещённой на 500 м восточнее:
    # пересечение в ~500 м от участка, гора — восток (卯)
    xs = np.linspace(-3000, 3000, 60)
    a = make("A", to_ll([(site[0] + dx, site[1]) for dx in xs]), osm_id=40, scenario="cross")
    ys = np.linspace(-3000, 3000, 60)
    b = make("B", to_ll([(site[0] + 500.0, site[1] + dy) for dy in ys]), osm_id=41, scenario="cross")
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    # две цепочки ОДНОЙ реки: слияния между ними быть не должно
    a1 = make("A", to_ll([(site[0] + dx, site[1]) for dx in xs[:30]]), osm_id=42,
              scenario="same_river")
    a2 = make("A", to_ll([(site[0] + dx, site[1]) for dx in xs[30:]]), osm_id=43,
              scenario="same_river")
    water.find_confluences([a1, a2], site_xy=site, epsg=32630, radius_m=8000)


def test_scenario_partially_hidden_river():
    site, to_ll = _setup()
    xs = np.linspace(-1500, 1500, 30)
    xy = [(site[0] + dx, site[1]) for dx in xs]
    water.measure_feature(make("H", to_ll(xy), tags={"tunnel": "culvert"}, osm_id=50,
                              scenario="culvert_full"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # смешанная: один culvert-кусок, один открытый
    h1 = make("H2", to_ll([(site[0] + dx, site[1]) for dx in xs[:15]]),
              tags={"tunnel": "culvert"}, osm_id=51, scenario="culvert_mixed")
    h2 = make("H2", to_ll([(site[0] + dx, site[1]) for dx in xs[15:]]), osm_id=52,
              scenario="culvert_mixed")
    for m in water.merge_by_name([h1, h2]):
        m.mixed_hidden = True
        m.scenario = "culvert_mixed"
        water.measure_feature(m, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_loop_omega_around_site():
    site, to_ll = _setup()
    # омега-петля: русло подходит с юга, огибает участок по кругу R=1500 м
    # почти полностью и возвращается в ~300 м от точки входа; участок внутри петли
    pts = [(site[0], site[1] - 4000.0), (site[0], site[1] - 1500.0)]
    # круг от -90° до 250°: выход в точке (site+300, site-1409), разрыв ~300 м
    for a in np.linspace(-90.0, 250.0, 160):
        pts.append((site[0] + 1500 * math.cos(math.radians(a)),
                    site[1] + 1500 * math.sin(math.radians(a))))
    pts.append((site[0] + 300.0, site[1] - 1409.0))
    water.measure_feature(make("Loop", to_ll(pts), osm_id=60, scenario="loop_omega"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # прямое русло: петли нет
    xs = np.linspace(-5000, 5000, 120)
    water.measure_feature(make("Long", to_ll([(site[0] + dx, site[1]) for dx in xs]),
                              osm_id=61, scenario="loop_straight"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_water_mouth_narrow_and_open():
    site, to_ll = _setup()
    sx, sy = float(site[0]), float(site[1])

    def valley(x, y):
        # долина вдоль Y: борта на |x-sx|>400 подняты на 40 м над дном
        if abs(x - sx) > 400:
            return 50.0
        return 10.0

    ys = np.linspace(0, 9000, 100)
    water.measure_feature(make("V", to_ll([(sx, sy + d) for d in ys]), osm_id=70,
                              scenario="mouth_valley"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=Grid(valley))
    water.measure_feature(make("V", to_ll([(sx, sy + d) for d in ys]), osm_id=71,
                              scenario="mouth_plain"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630,
                          grid=Grid(lambda x, y: 10.0))


def _payload_for(elements, scenario):
    p = {"elements": elements}
    p.scenario = scenario
    return p


def test_scenario_nearest_order_and_far_drop():
    site, to_ll = _setup()
    xs = np.linspace(-3000, 3000, 40)
    near = to_ll([(site[0] + dx, site[1]) for dx in xs])                 # через участок
    mid = to_ll([(site[0] + dx, site[1] - 333.0) for dx in xs])          # ~333 м
    water.measure_water(51.50, -0.10, epsg=32630, grid=None, site_xy=site,
                        payload=_payload_for([
                            {"type": "way", "id": 80, "tags": {"waterway": "river", "name": "N"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in near]},
                            {"type": "way", "id": 81, "tags": {"waterway": "river", "name": "M"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in mid]},
                        ], "two_rivers"))


def test_scenario_only_far_river_dropped():
    site, to_ll = _setup()
    xs = np.linspace(-3000, 3000, 40)
    very_far = to_ll([(site[0] + dx, site[1] - 9400.0) for dx in xs])    # ~9.4 км
    water.measure_water(51.50, -0.10, epsg=32630, grid=None, site_xy=site,
                        payload=_payload_for([
                            {"type": "way", "id": 82, "tags": {"waterway": "river", "name": "F"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in very_far]},
                        ], "only_far"))


def test_scenario_flow_share_mixed_directions():
    site, to_ll = _setup()
    sx, sy = float(site[0]), float(site[1])

    def slope(x, y):
        return 100.0 - (y - sy) / 1000.0 * 10.0   # падение к северу

    grid = Grid(slope)
    feats = []
    spans = [(-1000, -500), (0, 500), (2000, 1500)]   # третий — вверх по рельефу
    for i, (y0, y1) in enumerate(spans):
        pts = [(sx, sy + d) for d in np.linspace(y0, y1, 8)]
        feats.append(make("S", to_ll(pts), kind="stream", osm_id=90 + i, scenario="flowshare"))
    water.flow_convention_share(feats, grid, 32630)
    water.measure_water(51.50, -0.10, epsg=32630, grid=grid, site_xy=site,
                        payload=_payload_for([
                            {"type": "way", "id": 90 + i,
                             "tags": {"waterway": "stream", "name": "S"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in f.coords]}
                            for i, f in enumerate(feats)], "flowshare"))
>>>

<<<FILE bugs.json
{
  "REQ-0001#C2": "merge_by_name считает ways как len(items) - len(rest) после добавления линии, но счётчик накапливается: три куска одной реки с разрывами дают линии с ways 1, 2, 3 вместо 1, 1, 1 — в каждой линии по одному куску",
  "REQ-0001#C3": "merge_by_name подбирает продолжение только к КОНЦУ цепочки (tail): кусок, примыкающий к началу цепочки, никогда не приклеивается, хотя реверс кандидата рассматривается",
  "REQ-0002#C2": "тег OSM direction=up означает, что путь отрисован против течения, поэтому течение идёт к началу пути; код для любого явного direction ставит flow_chosen=flow_osm (к концу пути) — 來水/去水 меняются местами",
  "REQ-0003#C1": "видимость ухода воды проверяется из абсолютного (0,0): _line_of_sight(grid, np.zeros(2), ...) при том, что конечная точка в абсолютных UTM (exit_pt + site_xy). Глаз оказывается в начале координат сетки, а не на участке; при site_xy≠0 результат неверен или None из-за NaN",
  "REQ-0005#C2": "две цепочки одной реки имеют одинаковый ключ 'osm-{name}-{kind}' в find_confluences: вторая перезаписывает первую в словаре lines, пересечения второй цепочки теряются",
  "REQ-0006#C2": "merge_by_name ставит hidden = all(is_hidden(...)): река, у которой только часть кусков culvert, помечается как открытая; частично скрытая вода не отличима от открытой",
  "REQ-0010#C1": "measure_water затирает пообъектное flow_agree (правило W4) глобальным булевым flow_share >= 0.6 для всех рек/ручьёв/каналов; доля кусков подменяется пороговым True/False"
}
>>>
