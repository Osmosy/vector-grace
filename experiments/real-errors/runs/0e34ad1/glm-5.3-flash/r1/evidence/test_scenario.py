"""Свои входы: только вызывают код, без assert."""
import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_sc_hidden_variants():
    for tags in ({"tunnel": "culvert"}, {"covered": "yes"}, {"covered": "culvert"},
                 {"location": "underground"}, {"waterway": "river"}, {}, {"tunnel": "no"}):
        water.is_hidden(tags)


def test_sc_merge_gapped_and_named():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])     # разрыв ~3.5 км
    c = make("S", [(-0.10, 51.51), (-0.099, 51.51)])
    water.merge_by_name([a, b, c])


def test_sc_merge_tail_to_head():
    # конец куска b совпадает с началом куска a: склейка по ближайшим концам
    a = make("R", [(0.000, 51.50), (0.001, 51.50)])
    b = make("R", [(-0.001, 51.50), (0.000, 51.50)])
    water.merge_by_name([a, b])


def test_sc_merge_three_pieces_nearest_not_first():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    far = make("R", [(-0.20, 51.50), (-0.199, 51.50)])   # далеко от всего
    near = make("R", [(-0.0989, 51.50), (-0.098, 51.50)])  # ближе всего к a
    water.merge_by_name([a, far, near])


class FlatGrid:
    def point_value(self, x, y):
        return 10.0


class HillGrid:
    """Плоскость 10 м с холмом 60 м на полпути между стартом и целью."""
    def __init__(self, sx, sy, ex, ey):
        self.s = (sx, sy)
        self.e = (ex, ey)

    def point_value(self, x, y):
        t = ((x - self.s[0]) * (self.e[0] - self.s[0]) + (y - self.s[1]) * (self.e[1] - self.s[1]))
        L2 = (self.e[0] - self.s[0]) ** 2 + (self.e[1] - self.s[1]) ** 2
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, t / L2))
        px, py = self.s[0] + (self.e[0] - self.s[0]) * t, self.s[1] + (self.e[1] - self.s[1]) * t
        d = math_hypot(x - px, y - py)
        return 10.0 + 60.0 * max(0.0, 1.0 - d / 300.0)


def math_hypot(x, y):
    return (x * x + y * y) ** 0.5


def test_sc_line_of_sight_flat_and_blocked():
    g = FlatGrid()
    water._line_of_sight(g, np.zeros(2), np.array([2000.0, 0.0]))
    h = HillGrid(0.0, 0.0, 4000.0, 0.0)
    water._line_of_sight(h, np.zeros(2), np.array([4000.0, 0.0]))


def test_sc_detect_loop_u_and_straight():
    left = np.array([[0.0, y] for y in range(0, 3000, 50)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 50)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -50)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)
    straight = np.array([[x, 0.0] for x in range(0, 10000, 50)])
    water._detect_loop(straight)


def test_sc_between_branches_variants():
    north = np.array([[x, 600.0] for x in range(-1000, 1001, 50)], dtype=float)
    south = np.array([[x, -600.0] for x in range(-1000, 1001, 50)], dtype=float)
    water.site_between_branches(np.vstack([north, south]))
    water.site_between_branches(south)


def test_sc_flow_share_none_and_some():
    water.flow_convention_share([], None, 32630)
    water.flow_convention_share([make("R", [(0.0, 51.5), (0.001, 51.5)])], None, 32630)


def test_sc_confluences_cross_and_apart():
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    c = make("C", [(-0.11, 51.52), (-0.105, 51.525)], osm_id=33)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg, radius_m=5000)
    water.find_confluences([a, c], site_xy=site_xy, epsg=epsg, radius_m=5000)


def test_sc_measure_feature_synthetic():
    # прямая река юг->север восточнее участка на 500 м
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.50))
    coords = [(-0.0995 + 0.0, 51.49 + k * 0.001) for k in range(30)]
    f = make("Line", coords, osm_id=7)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None

    # изгиб: дуга окружности вокруг участка радиусом ~1200 м -> inner
    import math as _m
    arc = []
    for ang in range(-60, 61, 5):
        r = 1200.0
        dnorth = r * _m.cos(_m.radians(ang))
        deast = r * _m.sin(_m.radians(ang))
        lon0, lat0 = tr.transform(site_xy[0] + deast, site_xy[1] + dnorth, inverse=True)
        arc.append((lon0, lat0))
    f2 = make("Arc", arc, osm_id=8)
    water.measure_feature(f2, site_xy=site_xy, lat=51.50, lon=-0.10, epsg=epsg, grid=None)

    # прямая дальше мезо-радиуса -> skip
    far = make("Far", [(-0.05, 51.50), (-0.05, 51.51)], osm_id=9)
    water.measure_feature(far, site_xy=site_xy, lat=51.50, lon=-0.10, epsg=epsg, grid=None,
                          meso_radius_m=3000.0)


def test_sc_measure_water_sorted():
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "Close"},
         "geometry": [{"lon": -0.1005, "lat": 51.50}, {"lon": -0.1005, "lat": 51.501}]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "Far"},
         "geometry": [{"lon": -0.09, "lat": 51.50}, {"lon": -0.09, "lat": 51.501}]},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Mid"},
         "geometry": [{"lon": -0.096, "lat": 51.50}, {"lon": -0.096, "lat": 51.501}]},
    ]}
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.50))
    water.measure_water(51.50, -0.10, epsg=epsg, site_xy=site_xy, grid=None,
                        allow_network=False, payload=payload)
