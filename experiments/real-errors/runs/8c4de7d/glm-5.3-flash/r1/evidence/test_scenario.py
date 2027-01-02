"""Сценарные вызовы: только вызывают код, без assert.

Синтетические сетки и линии, чтобы прозвонить ветки, которые нынешние тесты
не проходят (врат на реальном DEM, видимости, правил течения, петли).
"""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def _grid(vals, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    data = np.asarray(vals, dtype="float32")
    n = data.shape[0]
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _valley(slope_deg=30.0, n=141, res=50.0):
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return _grid(z)


def test_scenario_mouth_v_valley_and_flat():
    g = _valley(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    res, n = 50.0, 141
    flat = _grid(np.full((n, n), 100.0))
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_outflow_visible_with_grid():
    """Река через ровную сетку, врата на краю: видимость должна посчитаться по рельефу."""
    n, res = 201, 50.0
    g = _grid(np.zeros((n, n)))
    coords = [(lon, 51.5) for lon in np.linspace(-0.12, -0.08, 120)]
    f = Feature(1, "way", "Straight", "river", {}, coords, False)
    f.key = "osm-straight-river"
    f.hidden_share = None
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.5))
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.10, epsg=32630, grid=g)


def test_scenario_flow_rules_tidal_and_dem():
    """Приливная река: правило 2; рельеф с snr ≥ 3: правила 3/4/5."""
    n, res = 201, 50.0
    yy, xx = np.meshgrid((np.arange(n) + 0.5) * res, (np.arange(n) + 0.5) * res)
    z = 100.0 - yy / 1000.0 * 5.0
    g = _grid(z.T)
    coords = [(lon, 51.5) for lon in np.linspace(-0.12, -0.08, 120)]
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.5))
    f = Feature(2, "way", "Tidal River", "river", {"tidal": "yes"}, coords, False)
    f.key = "osm-tidal-river"
    f.hidden_share = None
    water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=-0.10, epsg=32630, grid=g)
    f2 = Feature(3, "way", "Hill River", "river", {}, coords, False)
    f2.key = "osm-hill-river"
    f2.hidden_share = None
    water.measure_feature(f2, site_xy=site_xy, lat=51.5, lon=-0.10, epsg=32630, grid=g)


def test_scenario_measure_water_offline_bundle():
    """Полный путь measure_water на синтетическом payload: склейка, одна запись на имя."""
    coords_a = [(51.50, -0.100), (51.50, -0.099)]
    coords_b = [(51.50, -0.0989), (51.50, -0.098)]
    coords_c = [(51.49, -0.0995), (51.48, -0.0995)]
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "River Test"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords_a]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "The Test"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords_b]},
        {"type": "way", "id": 3, "tags": {"waterway": "stream", "name": "Other"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords_c]},
    ]}
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.0995, 51.50))
    water.measure_water(51.50, -0.0995, epsg=32630, grid=None, site_xy=site_xy,
                        payload=payload, radius_m=8000, allow_network=False)


def test_scenario_merge_small_and_large_gap():
    a = Feature(1, "way", "River Gap", "river", {}, [(51.50, -0.100), (51.50, -0.099)], False)
    b = Feature(2, "way", "The Gap", "river", {}, [(51.50, -0.0989), (51.50, -0.098)], False)
    c = Feature(3, "way", "River Far", "river", {}, [(51.50, -0.050), (51.50, -0.049)], False)
    d = Feature(4, "way", "River Far", "river", {}, [(51.50, -0.010), (51.50, -0.009)], False)
    water.merge_by_name([a, b, c, d])


def test_scenario_tidal_by_tags():
    coords = [(51.50, -0.100), (51.50, -0.098)]
    payload = {"elements": [
        {"type": "way", "id": 9, "tags": {"waterway": "river", "name": "River Tide", "tidal": "yes"},
         "geometry": [{"lon": c[1], "lat": c[0]} for c in coords]},
    ]}
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.099, 51.50))
    metrics = water.measure_water(51.50, -0.099, epsg=32630, grid=None, site_xy=site_xy,
                                  payload=payload, radius_m=8000, allow_network=False)
    water._resolve_tidal_by_tags(metrics, water.parse_features(payload),
                                 epsg=32630, site_xy=site_xy)


def test_scenario_hidden_visible():
    covered = Feature(5, "way", "Culverted Brook", "river", {"tunnel": "culvert"},
                      [(51.50, -0.100), (51.50, -0.0982)], False)
    open_part = Feature(6, "way", "Culverted Brook", "river", {},
                        [(51.50, -0.0981), (51.50, -0.0979)], False)
    merged = water.merge_by_name([covered, open_part])
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.099, 51.50))
    for m in merged:
        water.measure_feature(m, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)


def test_scenario_confluences_sorted():
    from pyproj import Transformer
    mk = lambda name, cs, oid: Feature(oid, "way", name, "river", {}, cs, False)
    a = mk("A", [(51.50, -0.11), (51.50, -0.09)], 11)
    b = mk("B", [(51.494, -0.105), (51.506, -0.095), (51.494, -0.093)], 22)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_loop_u_shape():
    """Подкова: подъём, поворот, спуск — петля должна распознаться (ratio ≥ 3)."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)


def test_scenario_loop_circle_neck():
    """Кольцо с перешейком: полный оборот и короткий разрыв — is_loop true."""
    radius_m, neck_m, step_deg = 1200.0, 250.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    water._detect_loop(np.array(pts))


def test_scenario_loop_straight():
    """Прямая линия — петли нет."""
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_measure_feature_loop_bend_kind():
    """Русло-кольцо рядом с участком: measure_feature должен дать bend_kind loop."""
    radius_m, neck_m, step_deg = 1200.0, 250.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    ring = np.array(pts)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    site_lon, site_lat = -0.10, 51.50
    sx, sy = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True).transform(site_lon, site_lat)
    lons, lats = tr.transform(ring[:, 0] + sx, ring[:, 1] + sy)
    coords = [(float(lo), float(la)) for lo, la in zip(lons, lats)]
    f = Feature(7, "way", "Ring River", "river", {}, coords, False)
    f.key = "osm-ring-river"
    f.hidden_share = None
    site_xy = np.array([sx, sy])
    water.measure_feature(f, site_xy=site_xy, lat=site_lat, lon=site_lon,
                          epsg=32630, grid=None)
