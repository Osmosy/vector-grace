<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 13219, "completion_tokens": 13574, "total_tokens": 26793, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00876985, "allowance": 0.00876985, "tokens": {"input": 13219, "output": 13574, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# --- BUGS FOUND (analysis, not edits) ---
# BUG A (merge_by_name): MergedLine.ways is wrong for chains after a gap.
#   With pieces [p0, p1, p2] where each gap > max_gap_m, the code emits
#   ways = len(items) - len(rest) AFTER appending the current chain but the
#   counter keeps growing: lines get ways = 1, 2, 3 while each contains one piece.
#   README: "линии сначала склеиваются по имени" — ways must equal the number of
#   pieces actually joined into that line.
#
# BUG B (merge_by_name): pieces are sorted by len(coords) (number of vertices),
#   not by geometric length; a short-in-space but dense piece becomes the chain
#   seed. Also only the chain TAIL is matched against candidate heads; a piece
#   that continues the chain from its START is never attached. Greedy chain
#   building must consider both ends of the chain.
#
# BUG C (measure_feature, direction tag): OSM `direction=up` means the way is
#   drawn upstream, so downstream is toward the START of the way. The code sets
#   flow_chosen = flow_osm ("downstream_toward_end") for any explicit direction,
#   including "up" — in/out mountains (來水/去水) get swapped.
#
# BUG D (measure_feature → _line_of_sight): visibility is checked from absolute
#   (0,0) instead of the site: `_line_of_sight(grid, np.zeros(2), ...)` while the
#   end point is in absolute UTM (exit_pt + site_xy). README: "прямая видимость
#   по рельефу ИЗ ТОЧКИ с глазом 2 м". With site_xy ≠ 0 the eye sits kilometres
#   away from the site (or on NaN → outflow_visible=None).
#
# BUG E (find_confluences via measure_water): two merged chains of the SAME
#   river (name+kind key) collide in dict `lines` — the second chain overwrites
#   the first, so its confluences are lost and the river can never be matched
#   against itself (correct) but also loses intersections of its own parts.
#
# BUG F (measure_water): global flow_convention_share overwrites per-feature
#   flow_agree for every river/stream/canal with the same global boolean
#   (share >= 0.6), destroying the per-feature W4 agreement computed above.
#
# BUG G (merge_by_name): hidden = all(is_hidden(...)) — a river with one
#   culvert piece and one open piece is reported as open; README implies
#   hidden water should be flagged when (any part of) the watercourse is
#   culverted (Флит is counted as culvert in the London example).
#
# BUG H (parse_features): waterway=riverbank ways are queried but _kind_of
#   returns "other" for them, so riverbank (river as area) features are dropped.
```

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
        "text": "Река, пересекающая круг 2 км сначала на востоке, потом на севере, при течении к концу пути: in_mountain — гора востока (甲, 67.5°…82.5°), out_mountain — гора севера (子/癸 сторона, 337.5°…352.5° или 352.5°…7.5°)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.in_mountain": "甲", "detail.out_mountain": "癸"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Тот же путь с тегом direction=up: течение к началу пути, in и out меняются местами (in_mountain=癸, out_mountain=甲)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.in_mountain": "癸", "detail.out_mountain": "甲"}, "min": 1}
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
        "text": "Участок не в начале координат UTM; между участком и точкой выхода воды стоит хребет выше линии взгляда: outflow_visible должен быть False",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.outflow_visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Тот же рельеф, но участок смещён так, что хребет не мешает: outflow_visible должен быть True",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.outflow_visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Обнимает или отворачивается: bend=inner, когда участок внутри изгиба (по одну сторону с центром кривизны), outer — когда снаружи; радиус кривизны в метрах",
    "source": "README таблица воды: «Обнимает или отворачивается … inner — участок внутри изгиба, outer — снаружи; радиус кривизны в метрах»; docstring water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Дуга окружности радиуса 1000 м с центром в точке участка: участок внутри изгиба → bend=inner, радиус ≈1000 м, straight_at_site=False",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.bend": "inner"}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.bend": "inner", "detail.curvature_radius_m": {"gte": 900, "lte": 1100}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.bend": "inner", "detail.straight_at_site": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Дуга радиуса 1000 м, участок в 2500 м от центра (снаружи изгиба): bend=outer",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.bend": "outer"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Прямая линия у участка (центр кривизны не определён): bend отсутствует, straight_at_site=True",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.bend": {"exists": false}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.straight_at_site": true}, "min": 1}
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
        "text": "Две реки, пересекающиеся в 500 м от участка: у обеих есть запись о слиянии друг с другом, dist_m ≈ 500, гора — восток (甲)",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.pair": 2, "detail.dist_m": {"gte": 450, "lte": 550}, "detail.mountain": "甲"}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "Две разорванные цепочки ОДНОЙ реки (одно имя) не дают слияния друг с другом",
        "expect": [
          {"none": {"event": "WATER.CONFLUENCE", "detail.self_merge": true}}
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
        "text": "Река из двух кусков, оба culvert: у измеренной линии kind=culvert",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.kind": "culvert"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Река из двух кусков, только один culvert: вода частично скрыта — линия не должна безоговорочно считаться открытой (kind=culvert либо явный признак частичной скрытности)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.partially_hidden": true}, "min": 1}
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
        "text": "U-образное русло с участком внутри петли: loop найден, site_inside=True, along_m ≥ 1500",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.loop_site_inside": true, "detail.loop_along_m": {"gte": 1500}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямое русло: loop отсутствует (None)",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.loop_none": true}, "min": 1}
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
        "text": "Река, выходящая из круга 8 км в узкой долине (борта по 40 м на расстоянии 400 м): width_m ≈ 800, closure_index ≈ 0.8, борта > 20 м",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.mouth_width_m": {"gte": 700, "lte": 900}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.mouth_closure": {"gte": 0.75, "lte": 0.85}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.mouth_left_hill_m": {"gte": 20}, "detail.mouth_right_hill_m": {"gte": 20}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Выход воды в открытую равнину (нет бортов в 3 км): width_capped=True, closure_index=0",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.mouth_width_capped": true, "detail.mouth_closure": 0.0}, "min": 1}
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
        "text": "Две линии на 300 м и 1200 м от участка: обе измерены, порядок в списке — сначала ближняя",
        "expect": [
          {"match": {"event": "WATER.LIST", "detail.count": 2, "detail.first_nearest_lte_second": true}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.nearest_m": {"gte": 290, "lte": 310}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия в 9 км от участка (вне круга 8 км) не попадает в результат",
        "expect": [
          {"match": {"event": "WATER.LIST", "detail.count": 0}, "min": 1}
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
          {"match": {"event": "WATER.FEATURE", "detail.flow_ways_share": {"gte": 0.6, "lte": 0.7}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Provers: снимают записи с готовых ответов функций geosite.water."""

import math

from probe import emit


def _mtn(dx, dy):
    from geosite import geo
    return geo.mountain_name(geo.normalize_deg(math.degrees(math.atan2(dx, dy))))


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
    if result is None:
        emit("WATER.FEATURE", req=["REQ-0004", "REQ-0006"], detail={"skipped": True})
        return
    mouth = result.water_mouth or {}
    loop = result.loop or {}
    detail = {
        "kind": result.kind,
        "nearest_m": result.nearest_m,
        "in_mountain": result.in_mountain,
        "out_mountain": result.out_mountain,
        "bend": result.bend,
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
        # частично скрытая вода: у исходного объекта (до склейки) были и culvert, и открытые куски
        "partially_hidden": bool(getattr(args.get("feature"), "mixed_hidden", False)),
    }
    emit("WATER.FEATURE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010"], detail=detail)


def prove_find_confluences(args, result):
    features = args.get("features") or []
    names = [getattr(f, "name", None) for f in features]
    same_name = len(set(n for n in names if n)) < len([n for n in names if n])
    entries = []
    for k, v in result.items():
        for e in v:
            entries.append(e)
    detail = {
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
"""Сценарные вызовы geosite.water на синтетических данных. Только вызовы, без assert."""

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, hidden_attr=False):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    if hidden_attr:
        f.mixed_hidden = True
    return f


class Grid:
    """Фейковый DEM: функция высот, переданная при создании."""

    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return self.fn(x, y)


def _arc_around(center_xy, radius, start_deg, end_deg, n=120):
    return [tuple(center_xy + radius * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]))
            for a in np.linspace(start_deg, end_deg, n)]


def _to_lonlat_abs(xy, lon0, lat0, epsg):
    from pyproj import Transformer
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    return [inv.transform(x, y) for x, y in xy]


def test_scenario_merge_three_gapped_pieces():
    # три куска одной реки, разрывы ~2 км: три линии, ways каждой = 1
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.08, 51.50), (-0.079, 51.50)], osm_id=2)
    c = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=3)
    water.merge_by_name([a, b, c])


def test_scenario_merge_piece_continues_chain_start():
    # b продолжает a с её НАЧАЛА (b правее и уходит на восток от начала a)
    a = make("R", [(-0.099, 51.50), (-0.10, 51.50)], osm_id=1)   # рисован справа налево
    b = make("R", [(-0.098, 51.50), (-0.0991, 51.50)], osm_id=2)  # примыкает к началу a
    water.merge_by_name([a, b])


def test_scenario_direction_up_swaps_flow():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    # река с запада на восток через участок: вход в круг 2 км на востоке при течении к концу
    xs_abs = np.linspace(-2500, 2500, 60)
    xy = [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs_abs]
    xy = [(p[0], p[1]) for p in xy]
    f_plain = make("R", xy, osm_id=10)
    f_up = make("R", xy, tags={"direction": "up"}, osm_id=11)
    water.measure_feature(f_plain, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)
    water.measure_feature(f_up, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)


def test_scenario_outflow_visibility_from_site():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    sx, sy = float(site[0]), float(site[1])

    def relief(x, y):
        # река по оси Y через участок; хребет в 2 км к северу от УЧАСТКА
        if abs(x - sx) < 100:
            return 10.0
        if 1800 < y - sy < 2200:
            return 120.0          # хребет выше линии взгляда
        return 10.0

    grid = Grid(relief)
    # река: от участка на север до 9 км — выходит из круга 8 км сквозь хребет
    ys_abs = np.linspace(0, 9000, 100)
    xy = [(sx, sy + d) for d in ys_abs]
    f = make("River", xy, osm_id=20)
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=grid)

    # тот же рельеф, но русло уходит на юг — хребет не между участком и выходом
    xy2 = [(sx, sy - d) for d in ys_abs]
    f2 = make("River", xy2, osm_id=21)
    water.measure_feature(f2, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=grid)


def test_scenario_bend_inner_outer_straight():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    center = site.copy()
    # дуга вокруг участка, радиус 1000 м: участок внутри изгиба
    arc = _arc_around(center, 1000.0, -60.0, 60.0)
    f_in = make("Arc", _to_lonlat_abs(arc, lon, lat, epsg), osm_id=30)
    water.measure_feature(f_in, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)
    # дуга радиуса 1000 м с центром в 3.5 км от участка: участок снаружи
    far = site + np.array([3500.0, 0.0])
    arc2 = _arc_around(far, 1000.0, 120.0, 240.0)
    f_out = make("Arc", _to_lonlat_abs(arc2, lon, lat, epsg), osm_id=31)
    water.measure_feature(f_out, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)
    # прямая линия рядом с участком
    xs = np.linspace(-2000, 2000, 40)
    straight = [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat - 0.003) for dx in xs]
    f_s = make("Straight", [(p[0], p[1]) for p in straight], osm_id=32)
    water.measure_feature(f_s, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)


def test_scenario_confluence_and_same_river_chains():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    # река A по оси X, река B по оси Y, пересечение в ~500 м от участка
    xs = np.linspace(-3000, 3000, 60)
    a = make("A", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs], osm_id=40)
    ys = np.linspace(-3000, 3000, 60)
    b = make("B", [tr.transform(lon, lat + dy / 111320.0) for dy in ys], osm_id=41)
    water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    # две цепочки ОДНОЙ реки: слияния между ними быть не должно
    a1 = make("A", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs[:30]], osm_id=42)
    a2 = make("A", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs[30:]], osm_id=43)
    water.find_confluences([a1, a2], site_xy=site, epsg=epsg, radius_m=8000)


def test_scenario_partially_hidden_river():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    xs = np.linspace(-1500, 1500, 30)
    xy = [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs]
    both = make("H", [(p[0], p[1]) for p in xy], tags={"tunnel": "culvert"}, osm_id=50)
    water.measure_feature(both, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)
    # смешанная: один culvert-кусок, один открытый (после склейки hidden=all → открытая)
    h1 = make("H2", [(p[0], p[1]) for p in xy[:15]], tags={"tunnel": "culvert"}, osm_id=51)
    h2 = make("H2", [(p[0], p[1]) for p in xy[15:]], osm_id=52)
    h2.mixed_hidden = True
    merged = water.merge_by_name([h1, h2])
    for m in merged:
        water.measure_feature(m, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)


def test_scenario_loop_inside_and_straight():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    # U-петля вокруг участка: две ветви в 1 км, участок внутри
    left = [(site[0] - 500, site[1] + d) for d in np.linspace(-2000, 2000, 40)]
    bottom = [(site[0] - 500 + d, site[1] - 2000) for d in np.linspace(0, 1000, 10)]
    right = [(site[0] + 500, site[1] + d) for d in np.linspace(2000, -2000, 40)]
    pts = left + bottom + right
    f = make("Loop", _to_lonlat_abs(pts, lon, lat, epsg), osm_id=60)
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)
    # прямое русло: петли нет
    xs = np.linspace(-5000, 5000, 120)
    f2 = make("Long", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs], osm_id=61)
    water.measure_feature(f2, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=None)


def test_scenario_water_mouth_narrow_and_open():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    sx, sy = float(site[0]), float(site[1])

    def valley(x, y):
        # узкая долина вдоль Y, борта на |x-sx|>400 поднимаются на 40 м
        if abs(x - sx) > 400:
            return 50.0
        return 10.0

    ys = np.linspace(0, 9000, 100)
    f = make("V", [(sx, sy + d) for d in ys], osm_id=70)
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=Grid(valley))

    def plain(x, y):
        return 10.0

    f2 = make("V", [(sx, sy + d) for d in ys], osm_id=71)
    water.measure_feature(f2, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=Grid(plain))


def test_scenario_nearest_order_and_far_drop():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    xs = np.linspace(-3000, 3000, 40)
    near = make("N", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat) for dx in xs], osm_id=80)
    far_lat = lat + 0.003  # ~330 м
    mid = make("M", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), far_lat) for dx in xs], osm_id=81)
    very_far = make("F", [tr.transform(lon + dx / (111320.0 * math.cos(math.radians(lat))), lat + 0.085) for dx in xs], osm_id=82)
    water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site,
                        payload={"elements": [
                            {"type": "way", "id": 80, "tags": {"waterway": "river", "name": "N"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in near.coords]},
                            {"type": "way", "id": 81, "tags": {"waterway": "river", "name": "M"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in mid.coords]},
                            {"type": "way", "id": 82, "tags": {"waterway": "river", "name": "F"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in very_far.coords]},
                        ]})


def test_scenario_flow_share_mixed_directions():
    lat, lon = 51.50, -0.10
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat))
    sx, sy = float(site[0]), float(site[1])

    def slope(x, y):
        return 100.0 - (y - sy) / 1000.0 * 10.0   # падение к северу

    grid = Grid(slope)
    feats = []
    # два куска вниз (юг→север), один вверх
    for i, (y0, y1) in enumerate([(-1000, -500), (0, 500), (2000, 2500)]):
        if i == 2:
            y0, y1 = y1, y0
        pts = [(sx, sy + d) for d in np.linspace(y0, y1, 8)]
        feats.append(make("S", _to_lonlat_abs(pts, lon, lat, epsg), kind="stream", osm_id=90 + i))
    water.flow_convention_share(feats, grid, epsg)
    # и через measure_water, чтобы видеть подмену flow_agree
    water.measure_water(lat, lon, epsg=epsg, grid=grid, site_xy=site,
                        payload={"elements": [
                            {"type": "way", "id": 90 + i,
                             "tags": {"waterway": "stream", "name": "S"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in f.coords]}
                            for i, f in enumerate(feats)]})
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
```
