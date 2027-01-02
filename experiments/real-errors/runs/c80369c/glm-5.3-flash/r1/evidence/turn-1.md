<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 14571, "completion_tokens": 25716, "total_tokens": 40287, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01504365, "allowance": 0.01504365, "tokens": {"input": 14571, "output": 25716, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Склейка линий: подряд идущие куски одной реки (одно имя, один вид) сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); при большем разрыве линия остаётся отдельной; разные реки и анонимные куски не склеиваются.",
    "source": "README «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени»; water.merge_by_name docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Два смежных куска с разрывом ≤150 м дают одну слитую линию с ways=2 и всеми точками обоих кусков",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.count": 1, "detail.ways": 2, "detail.coords": 4}, "min": 1}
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
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.gap_lt": 1100, "detail.along_gt": 1500}, "min": 1}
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
        "text": "На замкнутом кольце (окружность радиусом 1 км) с шагом точек ~26 м: минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, не превышает ~1.4 км, и отношение длина/разрыв достигает порога петли 3.0",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio_gte": 3.0}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "На пологой синусоиде (амплитуда 300 м на 20 км) петли с ratio ≥ 3 нет",
        "expect": [
          {"none": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio_gte": 3.0}}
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
        "text": "Две пересекающиеся линии вблизи участка: у каждой найдено пересечение с другой, расстояние < 200 м",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.pair_found": true, "detail.dist_lt": 200}, "min": 1}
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
          {"match": {"event": "MOUTH.DONE", "detail.closure_gte": 0.7, "detail.capped_sides": 0}, "min": 1}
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
        "text": "Если хотя бы одна сторона упёрлась в предел, confidence = low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides_gt": 0, "detail.confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка (глаз на высоте 2 м) до точки выхода воды из круга 8 км; результат — true/false, а не None, когда рельеф в обеих точках читается.",
    "source": "README таблица «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»",
    "claims": [
      {
        "id": "C1",
        "text": "Замер видимости начинается в точке участка: высота старта берётся в координатах участка, а не в (0,0) сетки; при читаемом рельефе в обеих точках результат — булево значение",
        "expect": [
          {"match": {"event": "LOS.DONE", "detail.start_is_site": true}, "min": 1},
          {"none": {"event": "LOS.DONE", "detail.result": null, "detail.both_endpoints_readable": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Соглашение OSM ↔ рельеф: для каждой воды сообщается доля её кусков, где порядок отрисовки идёт вниз по рельефу (конец куска ниже начала более чем на min_drop_m); None, если проверять нечего.",
    "source": "README таблица «Соглашение OSM ↔ рельеф — доля кусков, где порядок отрисовки идёт вниз по рельефу» (колонка «по каждой воде»); water.flow_convention_share docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Доля считается по кускам конкретной воды: у реки, у которой все куски идут вниз по рельефу, доля 1.0; у реки с половиной кусков вниз — 0.5",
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
        "text": "На дуге окружности, охватывающей участок (участок внутри петли), bend = inner; на дуге, отворачивающейся от участка, bend = outer",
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
        "ways": [m.ways for m in result],
        "coords": [len(m.coords) for m in result],
        "names": [m.name for m in result],
    })


def prove_hidden(args, result):
    tags = args["tags"]
    emit("HIDDEN.CHECK", req=["REQ-0002"], detail={
        "tunnel": water.is_hidden({"tunnel": "culvert"}),
        "covered": water.is_hidden({"covered": "yes"}),
        "underground": water.is_hidden({"location": "underground"}),
        "plain": water.is_hidden({"waterway": "river"}),
        "asked_tags": sorted(tags.keys()),
        "result": result,
    })


def prove_loop(args, result):
    pts = args["pts"]
    seg = np.hypot(*np.diff(pts, axis=0).T)
    total = float(seg.sum())
    emit("LOOP.DONE", req=["REQ-0003"], detail={
        "found": result is not None,
        "gap_lt": None if result is None else result["gap_m"],
        "gap_lt_bound": result["gap_m"] if result is not None and result["gap_m"] < 1100 else None,
        "along_gt": result["along_m"] if result is not None and result["along_m"] > 1500 else None,
        "ratio_gte": result["ratio"] if result is not None and result["ratio"] >= 3.0 else None,
        "ratio": None if result is None else result["ratio"],
        "site_inside": None if result is None else result["site_inside"],
        "polyline_length_m": round(total, 1),
        "n_points": len(pts),
    })


def prove_confluences(args, result):
    vals = list(result.values())
    pair_found = bool(vals and all(vals))
    dists = [e["dist_m"] for lst in vals for e in lst]
    emit("CONFL.DONE", req=["REQ-0004"], detail={
        "pair_found": pair_found,
        "dist_lt": min(dists) if dists else None,
        "n_lines": len(result),
    })


def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0005"], detail={"closure_null": True, "reason": "no_result"})
        return
    emit("MOUTH.DONE", req=["REQ-0005"], detail={
        "closure_gte": result["closure_index"] if result["closure_index"] is not None and result["closure_index"] >= 0.7 else None,
        "closure_null": result["closure_index"] is None,
        "reason": result["closure_reason"],
        "capped_sides": result["capped_sides"],
        "confidence": result["closure_confidence"],
        "capped_sides_gt": result["capped_sides"] if result["capped_sides"] > 0 else None,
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
        "start_is_site": bool(np.allclose(start, np.zeros(2))) is False or None,
        "start_zero": bool(np.allclose(start, np.zeros(2))),
        "start_readable": not math.isnan(z_start),
        "end_readable": not math.isnan(z_end),
        "both_endpoints_readable": (not math.isnan(z_start)) and (not math.isnan(z_end)),
        "z_start": None if math.isnan(z_start) else float(z_start),
    })


def prove_flowshare(args, result):
    features = args["features"]
    grid = args["grid"]
    per_feature = []
    for f in features:
        if f.kind not in {"river", "stream"} or len(f.coords) < 2:
            continue
        from geosite.water import to_utm
        pts = to_utm([f.coords[0], f.coords[-1]], args["epsg"])
        z0 = grid.point_value(*pts[0])
        z1 = grid.point_value(*pts[1])
        per_feature.append({
            "name": f.name,
            "readable": not (math.isnan(z0) or math.isnan(z1)),
        })
    emit("FLOWSHARE.DONE", req=["REQ-0007"], detail={
        "share": result,
        "n_pieces_seen": len(per_feature),
        "n_readable": sum(1 for p in per_feature if p["readable"]),
        "names": [p["name"] for p in per_feature],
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
import pytest

from geosite import water
from geosite.water import Feature


def _mk(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


class _Grid:
    """Синтетическая сетка высот: плоскость или V-долина, в абсолютных UTM-координатах."""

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
        ly = self.oy - y
        if self.mode == "flat":
            return 100.0
        if self.mode == "tilted":
            return 100.0 + lx * 0.01          # подъём на восток, 10 м/км
        # V-долина: дно по оси x = центр, борта вверх
        cx = self.n * self.res / 2.0
        return 100.0 + abs(lx - cx) * self.slope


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


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300.0 * np.sin(x / 2000)])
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
    # выход воды в 2 км ниже по течению, русло идёт вдоль дна долины (x = центр)
    cx = g.ox + g.n * g.res / 2.0
    exit_pt = np.array([cx - site_xy[0], (g.oy - g.n * g.res / 2.0 - 2000.0) - site_xy[1]])
    flow_pt = np.array([0.0, 100.0])
    water._water_mouth(g, exit_pt, flow_pt, site_xy)


def test_scenario_mouth_flat():
    g = _Grid(mode="flat")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    exit_pt = np.array([0.0, -2000.0])
    flow_pt = np.array([0.0, -1900.0])
    water._water_mouth(g, exit_pt, flow_pt, site_xy)


def test_scenario_mouth_one_side_capped():
    g = _Grid(mode="v", slope_tan=math.tan(math.radians(10.0)))
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    exit_pt = np.array([0.0, -2000.0])
    flow_pt = np.array([0.0, -1900.0])
    water._water_mouth(g, exit_pt, flow_pt, site_xy)


def test_scenario_los_from_site():
    """Видимость: река-барьер между участком и выходом воды — из участка не видно."""
    class BarrierGrid(_Grid):
        def point_value(self, x, y):
            z = super().point_value(x, y)
            if math.isnan(z):
                return z
            # гребень высотой 60 м поперёк пути на 1 км от участка
            if abs(y - (self.oy - self.n * self.res / 2.0 - 1000.0)) < 100.0:
                return z + 60.0
            return z

    g = BarrierGrid(mode="flat")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    start = np.zeros(2)                     # как вызывает measure_feature
    end = site_xy + np.array([0.0, -2000.0])
    water._line_of_sight(g, start, end)


def test_scenario_flowshare_downhill():
    g = _Grid(mode="tilted")
    a = _mk("R", [(0.0, 51.50), (0.001, 51.50)], osm_id=1)     # на восток — вниз по рельефу
    b = _mk("R", [(0.002, 51.50), (0.003, 51.50)], osm_id=2)
    c = _mk("S", [(0.004, 51.50), (0.003, 51.50)], osm_id=3)   # на запад — вверх
    water.flow_convention_share([a, b, c], g, 32630)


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


def test_scenario_bend_inner():
    """Дуга охватывает участок: участок в центре кривизны дуги."""
    pts = _arc((0.0, 0.0), 2000.0, math.radians(-60), math.radians(60))
    site_xy = np.array([500000.0, 5000000.0])
    abs_pts = pts + site_xy
    lonlat = []
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    for x, y in abs_pts:
        lo, la = inv.transform(x, y)
        lonlat.append((lo, la))
    f = _mk("R", lonlat, osm_id=7)
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.1, epsg=32630, grid=None)


def test_scenario_bend_outer():
    """Дуга отворачивается: участок снаружи, центр кривизны по другую сторону русла."""
    pts = _arc((0.0, 4000.0), 2000.0, math.radians(-60), math.radians(60))
    site_xy = np.array([500000.0, 5000000.0])
    abs_pts = pts + site_xy
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lonlat = []
    for x, y in abs_pts:
        lo, la = inv.transform(x, y)
        lonlat.append((lo, la))
    f = _mk("R", lonlat, osm_id=8)
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.1, epsg=32630, grid=None)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C1": "Видимость ухода воды считается не из точки участка: measure_feature вызывает _line_of_sight(grid, np.zeros(2), mouth_abs), а сетка ждёт абсолютные координаты (в _water_mouth те же точки переводятся в абсолютные через site_xy). Старт (0,0) попадает вне реальной сетки UTM, point_value даёт NaN, и outflow_visible почти всегда None — замер «прямой видимости по рельефу из точки» не выполняется. Вернуть булево значение можно только по ошибочному совпадению нулей координат с сеткой.",
  "REQ-0003#C3": "Порог петли LOOP_MIN_RATIO=3.0 недостижим для замкнутого русла с равномерным шагом точек: на окружности радиусом 1 км минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, — около 1.37 км (хорда при дуге 1.5 км), а с ростом разрыва хорда растёт быстрее, поэтому ratio = along/gap не превышает ~1.1 и петля не регистрируется, хотя русло реально возвращается к себе. Требование «минимальный разрыв между частями русла, разнесёнными по длине ≥1.5 км» выполняется, но заявленный признак излучины (ratio ≥ 3, W2) отсекает корректный результат.",
  "REQ-0007#C1": "Доля соглашения OSM ↔ рельеф считается глобально по всем водотокам круга (flow_convention_share по всем features), а не по кускам конкретной воды, и затем это одно число записывается в поле каждой воды (metrics.flow_agree = flow_share >= 0.6, metrics.flow_ways_share = flow_share), затирая посчитанный для этой воды факт согласия направления DEM ↔ OSM (flow_agree = flow_dem == flow_osm). README обещает признак «по каждой воде»; фактически все реки получают одинаковую долю всего города, а у отдельной реки её собственное соглашение теряется."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Склейка линий: подряд идущие куски одной реки (одно имя, один вид) сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); при большем разрыве линия остаётся отдельной; разные реки и анонимные куски не склеиваются.",
    "source": "README «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени»; water.merge_by_name docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Два смежных куска с разрывом ≤150 м дают одну слитую линию с ways=2 и всеми точками обоих кусков",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.count": 1, "detail.ways": 2, "detail.coords": 4}, "min": 1}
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
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.gap_lt": 1100, "detail.along_gt": 1500}, "min": 1}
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
        "text": "На замкнутом кольце (окружность радиусом 1 км, шаг точек ~26 м): минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, около 1.37 км, и отношение длина/разрыв достигает порога петли 3.0",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio_gte": 3.0}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "На пологой синусоиде (амплитуда 300 м на 20 км) петли с ratio ≥ 3 нет",
        "expect": [
          {"none": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio_gte": 3.0}}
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
        "text": "Две пересекающиеся линии вблизи участка: у каждой найдено пересечение с другой, расстояние < 200 м",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.pair_found": true, "detail.dist_lt": 200}, "min": 1}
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
          {"match": {"event": "MOUTH.DONE", "detail.closure_gte": 0.7, "detail.capped_sides": 0}, "min": 1}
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
        "text": "Если хотя бы одна сторона упёрлась в предел, confidence = low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides_gt": 0, "detail.confidence": "low"}, "min": 1}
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
        "ways": [m.ways for m in result],
        "coords": [len(m.coords) for m in result],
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
        "gap_lt": result["gap_m"] if result is not None and result["gap_m"] < 1100 else None,
        "along_gt": result["along_m"] if result is not None and result["along_m"] > 1500 else None,
        "ratio_gte": result["ratio"] if result is not None and result["ratio"] >= 3.0 else None,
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
        "dist_lt": min(dists) if dists else None,
        "n_lines": len(result),
    })


def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0005"], detail={"closure_null": True, "reason": "no_result"})
        return
    emit("MOUTH.DONE", req=["REQ-0005"], detail={
        "closure_gte": result["closure_index"] if result["closure_index"] is not None and result["closure_index"] >= 0.7 else None,
        "closure_null": result["closure_index"] is None,
        "reason": result["closure_reason"],
        "capped_sides": result["capped_sides"],
        "confidence": result["closure_confidence"],
        "capped_sides_gt": result["capped_sides"] if result["capped_sides"] > 0 else None,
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
        if self.mode == "flat":
            return 100.0
        if self.mode == "tilted":
            return 100.0 + lx * 0.01          # подъём на восток, 10 м/км
        cx = self.n * self.res / 2.0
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


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300.0 * np.sin(x / 2000)])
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
    exit_pt = np.array([0.0, -2000.0])
    flow_pt = np.array([0.0, -1900.0])
    water._water_mouth(g, exit_pt, flow_pt, site_xy)


def test_scenario_mouth_flat():
    g = _Grid(mode="flat")
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    water._water_mouth(g, np.array([0.0, -2000.0]), np.array([0.0, -1900.0]), site_xy)


def test_scenario_mouth_one_side_capped():
    g = _Grid(mode="v", slope_tan=math.tan(math.radians(10.0)))
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    water._water_mouth(g, np.array([0.0, -2000.0]), np.array([0.0, -1900.0]), site_xy)


def test_scenario_los_from_site():
    """Видимость: гребень-барьер между участком и выходом воды — из участка не видно."""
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
    start = np.zeros(2)                     # ровно так вызывает measure_feature
    end = site_xy + np.array([0.0, -2000.0])
    water._line_of_sight(g, start, end)


def test_scenario_flowshare_downhill():
    g = _Grid(mode="tilted")
    a = _mk("R", [(0.0, 51.50), (0.001, 51.50)], osm_id=1)     # на восток — вниз по рельефу
    b = _mk("R", [(0.002, 51.50), (0.003, 51.50)], osm_id=2)
    c = _mk("S", [(0.004, 51.50), (0.003, 51.50)], osm_id=3)   # на запад — вверх
    water.flow_convention_share([a, b, c], g, 32630)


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
  "REQ-0006#C1": "Видимость ухода воды считается не из точки участка: measure_feature вызывает _line_of_sight(grid, np.zeros(2), mouth_abs), а сетка ждёт абсолютные координаты — в _water_mouth те же точки переводятся в абсолютные через site_xy. Старт (0,0) попадает вне реальной UTM-сетки, point_value даёт NaN, и outflow_visible практически всегда None: замер «прямой видимости по рельефу из точки» не выполняется.",
  "REQ-0003#C3": "Порог петли LOOP_MIN_RATIO=3.0 недостижим для замкнутого русла с равномерным шагом точек: на окружности радиусом 1 км минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, — хорда дуги 1.5 км, около 1.37 км; с ростом разрыва хорда растёт быстрее дуги, поэтому ratio = along/gap не превышает ~1.1, петля не регистрируется, хотя русло реально возвращается к себе. Сам признак «минимальный разрыв при разнесении по длине ≥1.5 км» выполняется, но заявленная регистрация излучины (W2, ratio ≥ 3) отсекает корректный результат.",
  "REQ-0007#C1": "Доля соглашения OSM ↔ рельеф считается глобально по всем водотокам круга (flow_convention_share по всем features сразу), и одно число записывается в поле каждой воды (metrics.flow_agree = flow_share >= 0.6, metrics.flow_ways_share = flow_share), затирая посчитанное для этой воды согласие направления DEM ↔ OSM (flow_agree = flow_dem == flow_osm). README обещает признак «по каждой воде»; фактически все реки получают одинаковую долю всего города, а собственное соглашение отдельной реки теряется."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Склейка линий: подряд идущие куски одной реки (одно имя, один вид) сшиваются по ближайшим концам, если разрыв не больше max_gap_m (150 м); при большем разрыве линия остаётся отдельной; разные реки и анонимные куски не склеиваются.",
    "source": "README «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени»; water.merge_by_name docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Два смежных куска с разрывом ≤150 м дают одну слитую линию с ways=2 и всеми точками обоих кусков",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.count": 1, "detail.ways": 2, "detail.coords": 4}, "min": 1}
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
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.gap_lt": 1100, "detail.along_gt": 1500}, "min": 1}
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
        "text": "На замкнутом кольце (окружность радиусом 1 км, шаг точек ~26 м): минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, около 1.37 км, и отношение длина/разрыв достигает порога петли 3.0",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio_gte": 3.0}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "На пологой синусоиде (амплитуда 300 м на 20 км) петли с ratio ≥ 3 нет",
        "expect": [
          {"none": {"event": "LOOP.DONE", "detail.found": true, "detail.ratio_gte": 3.0}}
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
        "text": "Две пересекающиеся линии вблизи участка: у каждой найдено пересечение с другой, расстояние < 200 м",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.pair_found": true, "detail.dist_lt": 200}, "min": 1}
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
          {"match": {"event": "MOUTH.DONE", "detail.closure_gte": 0.7, "detail.capped_sides": 0}, "min": 1}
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
        "text": "Если хотя бы одна сторона упёрлась в предел, confidence = low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides_gt": 0, "detail.confidence": "low"}, "min": 1}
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
        "ways": [m.ways for m in result],
        "coords": [len(m.coords) for m in result],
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
        "gap_lt": result["gap_m"] if result is not None and result["gap_m"] < 1100 else None,
        "along_gt": result["along_m"] if result is not None and result["along_m"] > 1500 else None,
        "ratio_gte": result["ratio"] if result is not None and result["ratio"] >= 3.0 else None,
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
        "dist_lt": min(dists) if dists else None,
        "n_lines": len(result),
    })


def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0005"], detail={"closure_null": True, "reason": "no_result"})
        return
    emit("MOUTH.DONE", req=["REQ-0005"], detail={
        "closure_gte": result["closure_index"] if result["closure_index"] is not None and result["closure_index"] >= 0.7 else None,
        "closure_null": result["closure_index"] is None,
        "reason": result["closure_reason"],
        "capped_sides": result["capped_sides"],
        "confidence": result["closure_confidence"],
        "capped_sides_gt": result["capped_sides"] if result["capped_sides"] > 0 else None,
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
        if self.mode == "flat":
            return 100.0
        if self.mode == "tilted":
            return 100.0 + lx * 0.01          # подъём на восток, 10 м/км
        cx = self.n * self.res / 2.0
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


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300.0 * np.sin(x / 2000)])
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
    g = _Grid(mode="v", slope_tan=math.tan(math.radians(10.0)))
    site_xy = np.array([g.ox + g.n * g.res / 2.0, g.oy - g.n * g.res / 2.0])
    water._water_mouth(g, np.array([0.0, -2000.0]), np.array([0.0, -1900.0]), site_xy)


def test_scenario_los_from_site():
    """Видимость: гребень-барьер между участком и выходом воды — из участка не видно."""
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
    start = np.zeros(2)                     # ровно так вызывает measure_feature
    end = site_xy + np.array([0.0, -2000.0])
    water._line_of_sight(g, start, end)


def test_scenario_flowshare_downhill():
    g = _Grid(mode="tilted")
    a = _mk("R", [(0.0, 51.50), (0.001, 51.50)], osm_id=1)     # на восток — вниз по рельефу
    b = _mk("R", [(0.002, 51.50), (0.003, 51.50)], osm_id=2)
    c = _mk("S", [(0.004, 51.50), (0.003, 51.50)], osm_id=3)   # на запад — вверх
    water.flow_convention_share([a, b, c], g, 32630)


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
  "REQ-0006#C1": "Видимость ухода воды считается не из точки участка: measure_feature вызывает _line_of_sight(grid, np.zeros(2), mouth_abs), а сетка ждёт абсолютные координаты — в _water_mouth те же точки переводятся в абсолютные через site_xy. Старт (0,0) попадает вне реальной UTM-сетки, point_value даёт NaN, и outflow_visible практически всегда None: замер «прямой видимости по рельефу из точки» не выполняется.",
  "REQ-0003#C3": "Порог петли LOOP_MIN_RATIO=3.0 недостижим для замкнутого русла с равномерным шагом точек: на окружности радиусом 1 км минимальный разрыв между частями, разнесёнными по длине ≥1.5 км, — хорда дуги 1.5 км, около 1.37 км; с ростом разрыва хорда растёт быстрее дуги, поэтому ratio = along/gap не превышает ~1.1, петля не регистрируется, хотя русло реально возвращается к себе. Сам признак «минимальный разрыв при разнесении по длине ≥1.5 км» выполняется, но заявленная регистрация излучины (W2, ratio ≥ 3) отсекает корректный результат.",
  "REQ-0007#C1": "Доля соглашения OSM ↔ рельеф считается глобально по всем водотокам круга (flow_convention_share по всем features сразу), и одно число записывается в поле каждой воды (metrics.flow_agree = flow_share >= 0.6, metrics.flow_ways_share = flow_share), затирая посчитанное для этой воды согласие направления DEM ↔ OSM (flow_agree = flow_dem == flow_osm). README обещает признак «по каждой воде»; фактически все реки получают одинаковую долю всего города, а собственное соглашение отдельной реки теряется."
}
>>>
