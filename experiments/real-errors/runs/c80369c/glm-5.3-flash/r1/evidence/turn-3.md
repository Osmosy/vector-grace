<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 44200, "completion_tokens": 10498, "total_tokens": 54698, "prompt_tokens_details": {"cached_tokens": 35840}, "completion_tokens_details": {"reasoning_tokens": 2975}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0075782, "allowance": 0.0075782, "tokens": {"input": 8360, "output": 10498, "reasoning": 2975, "cache_read": 35840, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Склейка линий: подряд идущие куски одной реки (одно имя, один вид) сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); при большем разрыве линия остаётся отдельной; разные реки и анонимные куски не склеиваются.",
    "source": "README «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени»; water.merge_by_name docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Два смежных куска с разрывом ≤150 м дают одну слитую линию: итог 1 линия, в неё вошли 2 куска и все 4 точки обоих кусков",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.count": 1, "detail.ways_total": 2, "detail.coords_total": 4}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски одной реки с разрывом больше 150 м остаются двумя отдельными линиями",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.count": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Куски разных рек с одинаковым разрывом не склеиваются",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.count": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Скрытая вода: теги culvert, covered=yes, location=underground дают скрытую воду; обычная река без этих тегов — не скрытая.",
    "source": "README «Скрытая вода — culvert, covered, underground → kind: culvert»; water.is_hidden docstring",
    "claims": [
      {
        "id": "C1",
        "text": "is_hidden возвращает True для tunnel=culvert, covered=yes, location=underground и False для обычной реки",
        "expect": [
          {"match": {"event": "HIDDEN.CHECK", "detail.tunnel": true, "detail.covered": true, "detail.underground": true, "detail.plain": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Излучина: разыскивается минимальный разрыв между двумя частями русла, разнесёнными по длине русла не менее чем на 1.5 км; сообщаются разрыв, длина по руслу, отношение (ratio), лежит ли участок внутри петли и гора.",
    "source": "README таблица «Излучина»; water._detect_loop docstring",
    "claims": [
      {
        "id": "C1",
        "text": "На U-образном русле с ветвями в 1 км излучина найдена: разрыв < 1100 м, длина по руслу > 1500 м",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.gap_m": {"lt": 1100}, "detail.along_m": {"gt": 1500}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямом русле излучины нет",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.found": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "На замкнутом кольце (окружность радиусом 1 км, шаг точек ~26 м): минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, — расстояние между соседними точками, и отношение длина/разрыв достигает порога петли 3.0",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio": {"gte": 3.0}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "На пологой синусоиде, не замыкающейся на себя (амплитуда 300 м, длина 10 км — меньше одного периода ~12.6 км), петли нет: любые две части русла, разнесённые по длине ≥1.5 км, лежат дальше 1.4 км друг от друга",
        "expect": [
          {"none": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio": {"gte": 3.0}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Слияния: пересечения линий разных водотоков в радиусе поиска дают записи с расстоянием до участка и горой; пересечение симметрично попадает в списки обоих водотоков.",
    "source": "README таблица «Слияния»; water.find_confluences docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Две пересекающиеся линии вблизи участка: у каждой найдено пересечение с другой, минимальное расстояние пересечения от участка < 200 м",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.pair_found": true, "detail.dist_min": {"lt": 200}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водные врата: где вода уходит из круга 8 км, измеряется ширина долины поперёк течения (до подъёма борта на 20 м, предел 3 км на сторону), высоты бортов и closure_index = enclosure/(1+enclosure), где enclosure = средняя высота бортов / полуширина; обе стороны, упёршиеся в предел, дают closure_index = null с причиной flat_valley; одна упёршаяся сторона даёт confidence=low.",
    "source": "README «водные врата, closure_index»; water._water_mouth docstring (W1, П1, П2)",
    "claims": [
      {
        "id": "C1",
        "text": "V-образная долина (склон бортов 30°) у точки замера: closure_index не ниже 0.7, ни одна сторона не упёрлась",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 0.7}, "detail.capped_sides": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: closure_index = null, причина flat_valley, обе стороны упёрлись",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_null": true, "detail.reason": "flat_valley", "detail.capped_sides": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Если хотя бы одна сторона упёрлась в предел (а другая нашла борт), confidence = low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": {"gt": 0}, "detail.closure_index": {"exists": true}, "detail.confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка (глаз на высоте 2 м) до точки выхода воды из круга 8 км; когда рельеф в обеих точках читается, результат — булево значение, а не None.",
    "source": "README таблица «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»",
    "claims": [
      {
        "id": "C1",
        "text": "Замер видимости начинается в точке участка: старт задан в абсолютных координатах участка (не в нуле сетки); при читаемом рельефе в обеих точках результат — true/false",
        "expect": [
          {"match": {"event": "LOS.DONE", "detail.start_zero": false}, "min": 1},
          {"none": {"event": "LOS.DONE", "detail.result": null, "detail.both_endpoints_readable": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Соглашение OSM ↔ рельеф: для каждой воды сообщается доля её кусков, где порядок отрисовки идёт вниз по рельефу (конец куска ниже начала более чем на min_drop_m); None, если проверять нечего.",
    "source": "README таблица «Соглашение OSM ↔ рельеф — доля кусков, где порядок отрисовки идёт вниз по рельефу» (колонка признаков «по каждой воде»); water.flow_convention_share docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Доля считается по кускам конкретной воды: у воды, у которой все читаемые куски идут вниз по рельефу, доля 1.0; у воды с половиной кусков вниз — 0.5",
        "expect": [
          {"match": {"event": "FLOWSHARE.DONE", "detail.share": 1.0}, "min": 1},
          {"match": {"event": "FLOWSHARE.DONE", "detail.share": 0.5}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если ни у одного куска высоты не читаются, доля None",
        "expect": [
          {"match": {"event": "FLOWSHARE.DONE", "detail.share": null}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Участок между ветвями: участок считается между двумя ветвями русла, если в двух соседних (в пределах 30°) секторах 24 гор есть точки русла ближе 1500 м; иначе false.",
    "source": "water.site_between_branches docstring «Стоит ли участок между двумя ветвями русла (внутри излучины)»",
    "claims": [
      {
        "id": "C1",
        "text": "Две параллельные ветви на ±600 м по обе стороны — between_branches = true",
        "expect": [
          {"match": {"event": "BETWEEN.DONE", "detail.between": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Одна ветвь с юга — between_branches = false",
        "expect": [
          {"match": {"event": "BETWEEN.DONE", "detail.between": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Изгиб у участка: сторона участка относительно центра кривизны — inner (участок внутри изгиба), если участок и центр кривизны по одну сторону от русла, иначе outer; радиус кривизны в метрах; ровный участок (радиус > 5 км) — прямой у участка.",
    "source": "README «Обнимает или отворачивается… inner — участок внутри изгиба, outer — снаружи; радиус кривизны в метрах», «Прямой участок у участка — радиус кривизны больше 5 км»; water.measure_feature docstring",
    "claims": [
      {
        "id": "C1",
        "text": "На дуге окружности, охватывающей участок (участок в центре кривизны), bend = inner; на дуге, отворачивающейся от участка, bend = outer",
        "expect": [
          {"match": {"event": "BEND.DONE", "detail.bend": "inner"}, "min": 1},
          {"match": {"event": "BEND.DONE", "detail.bend": "outer"}, "min": 1}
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

from geosite import water
from geosite.water import Feature


def _mk(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def prove_merge(args, result):
    emit("MERGE.DONE", req=["REQ-0001"], detail={
        "count": len(result),
        "ways_total": sum(m.ways for m in result),
        "coords_total": sum(len(m.coords) for m in result),
        "names": [m.name for m in result],
    })


def prove_hidden(args, result):
    emit("HIDDEN.CHECK", req=["REQ-0002"], detail={
        "tunnel": water.is_hidden({"tunnel": "culvert"}),
        "covered": water.is_hidden({"covered": "yes"}),
        "underground": water.is_hidden({"location": "underground"}),
        "plain": water.is_hidden({"waterway": "river"}),
        "asked_tags": sorted(args["tags"].keys()),
        "result": result,
    })


def prove_loop(args, result):
    pts = args["pts"]
    emit("LOOP.DONE", req=["REQ-0003"], detail={
        "found": result is not None,
        "gap_m": None if result is None else result["gap_m"],
        "along_m": None if result is None else result["along_m"],
        "ratio": None if result is None else result["ratio"],
        "site_inside": None if result is None else result["site_inside"],
        "n_points": len(pts),
    })


def prove_confluences(args, result):
    vals = list(result.values())
    pair_found = bool(vals and all(vals))
    dists = [e["dist_m"] for lst in vals for e in lst]
    emit("CONFL.DONE", req=["REQ-0004"], detail={
        "pair_found": pair_found,
        "dist_min": min(dists) if dists else None,
        "n_lines": len(result),
    })


def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0005"], detail={"closure_null": True, "reason": "no_result"})
        return
    emit("MOUTH.DONE", req=["REQ-0005"], detail={
        "closure_index": result["closure_index"],
        "closure_null": result["closure_index"] is None,
        "reason": result["closure_reason"],
        "capped_sides": result["capped_sides"],
        "confidence": result["closure_confidence"],
        "width_m": result["width_m"],
        "left_hill_m": result["left_hill_m"],
        "right_hill_m": result["right_hill_m"],
    })


def prove_los(args, result):
    grid = args["grid"]
    start = args["start"]
    end = args["end"]
    z_start = grid.point_value(start[0], start[1])
    z_end = grid.point_value(end[0], end[1])
    emit("LOS.DONE", req=["REQ-0006"], detail={
        "start": [float(start[0]), float(start[1])],
        "end": [float(end[0]), float(end[1])],
        "result": result,
        "start_zero": bool(np.allclose(start, np.zeros(2))),
        "start_readable": not math.isnan(z_start),
        "end_readable": not math.isnan(z_end),
        "both_endpoints_readable": (not math.isnan(z_start)) and (not math.isnan(z_end)),
        "z_start": None if math.isnan(z_start) else float(z_start),
    })


def prove_flowshare(args, result):
    features = args["features"]
    grid = args["grid"]
    from geosite.water import to_utm
    readable = 0
    seen = 0
    for f in features:
        if f.kind not in {"river", "stream"} or len(f.coords) < 2:
            continue
        pts = to_utm([f.coords[0], f.coords[-1]], args["epsg"])
        z0 = grid.point_value(*pts[0])
        z1 = grid.point_value(*pts[1])
        seen += 1
        if not (math.isnan(z0) or math.isnan(z1)):
            readable += 1
    emit("FLOWSHARE.DONE", req=["REQ-0007"], detail={
        "share": result,
        "n_pieces_seen": seen,
        "n_readable": readable,
    })


def prove_between(args, result):
    emit("BETWEEN.DONE", req=["REQ-0008"], detail={
        "between": result.get("between_branches"),
        "pair_deg": result.get("pair_deg"),
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    emit("BEND.DONE", req=["REQ-0009"], detail={
        "bend": result.bend,
        "bend_kind": result.bend_kind,
        "curvature_radius_m": result.curvature_radius_m,
        "straight_at_site": result.straight_at_site,
        "nearest_m": result.nearest_m,
        "outflow_visible": result.outflow_visible,
        "flow_agree": result.flow_agree,
        "flow_ways_share": result.flow_ways_share,
        "kind": result.kind,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:is_hidden": prove_hidden,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:_line_of_sight": prove_los,
    "geosite.water:flow_convention_share": prove_flowshare,
    "geosite.water:site_between_branches": prove_between,
    "geosite.water:measure_feature": prove_measure_feature,
}
>>>

<<<FILE test_scenario.py
"""Сценарии: только вызывают код, без assert. Лог снимает provers.py."""

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def _mk(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


class _Grid:
    """Синтетическая сетка высот в абсолютных UTM-координатах."""

    def __init__(self, mode="v", slope_tan=math.tan(math.radians(30.0)),
                 origin=(500000.0, 5000000.0), res=50.0, n=200):
        self.mode = mode
        self.slope = slope_tan
        self.ox, self.oy = origin
        self.res = res
        self.n = n

    def point_value(self, x, y):
        x = float(x); y = float(y)
        if not (self.ox <= x < self.ox + self.n * self.res):
            return float("nan")
        if not (self.oy - self.n * self.res < y <= self.oy):
            return float("nan")
        lx = x - self.ox
        cx = self.n * self.res / 2.0
        if self.mode == "flat":
            return 100.0
        if self.mode == "tilted":
            return 100.0 + lx * 0.01          # подъём на восток, 10 м/км
        if self.mode == "half_v":
            # борт только на восток от центра; на запад — плоско (упрётся в предел)
            return 100.0 + max(0.0, lx - cx) * self.slope
        return 100.0 + abs(lx - cx) * self.slope   # V-долина: дно по центру


def test_scenario_merge_contiguous():
    a = _mk("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = _mk("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = _mk("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = _mk("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_different_rivers():
    a = _mk("A", [(-0.10, 51.50), (-0.099, 51.50)])
    b = _mk("B", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_hidden():
    for tags in ({"tunnel": "culvert"}, {"covered": "yes"},
                 {"location": "underground"}, {"waterway": "river"}):
        water.is_hidden(tags)


def test_scenario_loop_u_shape():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_circle():
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    water._detect_loop(pts)


def test_scenario_loop_open_sine():
    """Пологая синусоида, не замыкающаяся на себя: 10 км при периоде ~12.6 км.

    Максимальный подъём уклона 300/2000 = 0.15, поэтому хорда между точками,
    разнесёнными по руслу на s, не короче s·cos(arctan 0.15) ≈ 0.989·s:
    при s ≥ 1500 м разрыв ≥ 1483 м — дальше порога near_m = 1400 м, петли нет.
    """
    x = np.linspace(0, 10000, 400)
    pts = np.column_stack([x - 5000, 300.0 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_scenario_confluences():
    from pyproj import Transformer
    a = _mk("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = _mk("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg, radius_m=5000)


def test_scenario_mouth_v_valley():
    g = _Grid(mode="v")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    # русло идёт вдоль дна долины, выход воды в 2 км ниже по течению
    water._water_mouth(g, np.array([0.0, -2000.0]), np.array([0.0, -1900.0]), site_xy)


def test_scenario_mouth_flat():
    g = _Grid(mode="flat")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    water._water_mouth(g, np.array([0.0, -2000.0]), np.array([0.0, -1900.0]), site_xy)


def test_scenario_mouth_one_side_capped():
    # борт есть только с одной стороны: другая упрётся в предел 3 км
    g = _Grid(mode="half_v", slope_tan=math.tan(math.radians(30.0)))
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    water._water_mouth(g, np.array([0.0, -2000.0]), np.array([0.0, -1900.0]), site_xy)


def test_scenario_los_from_site_absolute():
    """Корректный вызов: старт в абсолютных координатах участка, барьер на пути — не видно."""
    class BarrierGrid(_Grid):
        def point_value(self, x, y):
            z = super().point_value(x, y)
            if math.isnan(z):
                return z
            if abs(y - (self.oy - self.n * self.res / 2.0 - 1000.0)) < 100.0:
                return z + 60.0
            return z

    g = BarrierGrid(mode="flat")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    start = site_xy.copy()                  # абсолютные координаты участка
    end = site_xy + np.array([0.0, -2000.0])
    water._line_of_sight(g, start, end)


def test_scenario_los_as_measure_feature_calls_it():
    """Так вызывает measure_feature: старт — нули (относительные), сетка ждёт абсолютные."""
    g = _Grid(mode="flat")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    start = np.zeros(2)
    end = site_xy + np.array([0.0, -2000.0])
    water._line_of_sight(g, start, end)


def test_scenario_flowshare_all_downhill():
    g = _Grid(mode="tilted")
    a = _mk("R", [(0.0, 51.50), (0.001, 51.50)], osm_id=1)     # на восток — вниз по рельефу
    b = _mk("R", [(0.002, 51.50), (0.003, 51.50)], osm_id=2)
    water.flow_convention_share([a, b], g, 32630)


def test_scenario_flowshare_half_downhill():
    g = _Grid(mode="tilted")
    a = _mk("R", [(0.0, 51.50), (0.001, 51.50)], osm_id=1)     # вниз
    b = _mk("R", [(0.002, 51.50), (0.001, 51.50)], osm_id=2)   # вверх
    water.flow_convention_share([a, b], g, 32630)


def test_scenario_flowshare_unreadable():
    g = _Grid(mode="flat", origin=(0.0, 0.0))   # сетка далеко от координат рек
    a = _mk("R", [(0.0, 51.50), (0.001, 51.50)])
    water.flow_convention_share([a], g, 32630)


def test_scenario_between_true():
    north = np.array([[x, 600.0] for x in range(-1000, 1001, 50)], dtype=float)
    south = np.array([[x, -600.0] for x in range(-1000, 1001, 50)], dtype=float)
    water.site_between_branches(np.vstack([north, south]))


def test_scenario_between_false():
    south = np.array([[x, -500.0] for x in range(-1000, 1001, 50)], dtype=float)
    water.site_between_branches(south)


def _arc(center, radius, a0, a1, steps=80):
    ang = np.linspace(a0, a1, steps)
    return np.column_stack([center[0] + radius * np.cos(ang),
                            center[1] + radius * np.sin(ang)])


def _to_lonlat(abs_pts):
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    out = []
    for x, y in abs_pts:
        lo, la = inv.transform(x, y)
        out.append((lo, la))
    return out


def test_scenario_bend_inner():
    """Дуга охватывает участок: участок в центре кривизны дуги."""
    site_xy = np.array([500000.0, 5000000.0])
    pts = _arc((0.0, 0.0), 2000.0, math.radians(-60), math.radians(60))
    f = _mk("R", _to_lonlat(pts + site_xy), osm_id=7)
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.1, epsg=32630, grid=None)


def test_scenario_bend_outer():
    """Дуга отворачивается: центр кривизны по другую сторону русла от участка."""
    site_xy = np.array([500000.0, 5000000.0])
    pts = _arc((0.0, 4000.0), 2000.0, math.radians(-60), math.radians(60))
    f = _mk("R", _to_lonlat(pts + site_xy), osm_id=8)
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.1, epsg=32630, grid=None)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C1": "Видимость ухода воды считается не из точки участка: measure_feature вызывает _line_of_sight(grid, np.zeros(2), mouth_abs), а сетка ждёт абсолютные координаты — в _water_mouth те же точки переводятся в абсолютные через site_xy. Старт (0,0) попадает вне реальной UTM-сетки, point_value даёт NaN, и outflow_visible практически всегда None: замер «прямой видимости по рельефу из точки» не выполняется. В логе это видно по записи LOS.DONE от вызова test_scenario_los_as_measure_feature_calls_it: start_zero=true, start_readable=false, result=null.",
  "REQ-0003#C3": "Порог петли LOOP_MIN_RATIO=3.0 недостижим для замкнутого русла с равномерным шагом точек: на окружности радиусом 1 км минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, — хорда дуги 1.5 км, около 1.37 км; с ростом разрыва хорда растёт быстрее дуги, поэтому ratio = along/gap не превышает ~1.6, петля не регистрируется, хотя русло реально возвращается к себе. Сам признак «минимальный разрыв при разнесении по длине ≥1.5 км» выполняется, но заявленная регистрация излучины (W2, ratio ≥ 3) отсекает корректный результат.",
  "REQ-0007#C1": "Доля соглашения OSM ↔ рельеф считается глобально по всем водотокам круга (flow_convention_share по всем features сразу), и одно число записывается в поле каждой воды (metrics.flow_agree = flow_share >= 0.6, metrics.flow_ways_share = flow_share), затирая посчитанное для этой воды согласие направления DEM ↔ OSM (flow_agree = flow_dem == flow_osm). README обещает признак «по каждой воде»; фактически все реки получают одинаковую долю всего города, а собственное соглашение отдельной реки теряется."
}
>>>
