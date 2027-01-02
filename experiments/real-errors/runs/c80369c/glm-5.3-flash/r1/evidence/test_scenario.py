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
