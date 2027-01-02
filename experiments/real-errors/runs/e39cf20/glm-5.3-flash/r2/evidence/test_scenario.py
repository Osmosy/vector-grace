"""Свои входы: только вызывают код, без assert. Лог снимается профером."""

from __future__ import annotations

import numpy as np

from geosite import water


def _valley_grid(slope_deg: float = 30.0, n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _flat_grid(n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    return DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat():
    g = _flat_grid()
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_gentle_valley():
    g = _valley_grid(10.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_loop_u_shape():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def _feature(name, coords, kind="river", tags=None, osm_id=1, hidden_share=None):
    f = water.Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    f.hidden_share = hidden_share
    return f


def test_scenario_measure_mostly_hidden_line():
    """Река, у которой 90% метров в трубе: kind=culvert, visible=false."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon + 0.001 * k, lat) for k in range(10)]
    f = _feature("Fleet", coords, tags={"tunnel": "culvert", "waterway": "river"},
                 osm_id=101, hidden_share=0.9)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_mostly_surface_line():
    """Река с коротким засыпанным участком (10%): остаётся рекой, visible=true."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon + 0.001 * k, lat) for k in range(10)]
    f = _feature("Moselle", coords, tags={"waterway": "river"}, osm_id=102, hidden_share=0.1)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_tidal_river():
    """Приливная река с тегом tidal=yes: правило 2, medium."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.02 + 0.002 * k, lat + 0.0005 * k) for k in range(15)]
    f = _feature("Thames", coords, tags={"waterway": "river", "tidal": "yes"}, osm_id=103)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_canal():
    """Канал: течения нет, правило 0."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.01 + 0.002 * k, lat) for k in range(10)]
    f = _feature("Canal", coords, kind="canal", tags={"waterway": "canal"}, osm_id=104)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_short_creek_same_mountain():
    """Короткий ручей (длина в круге 2 км < 500 м): вход и выход в одной горе —
    причина «короткий кусок», уверенность low."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.002 + 0.0005 * k, lat) for k in range(4)]
    f = _feature("Creek", coords, kind="stream", tags={"waterway": "stream"}, osm_id=105)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_creek_outside_2km_circle():
    """Русло не входит в круг 2 км: причина «вне круга выборки», гор нет."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.05 + 0.002 * k, lat) for k in range(6)]
    f = _feature("FarCreek", coords, kind="stream", tags={"waterway": "stream"}, osm_id=106)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_measure_long_river_different_mountains():
    """Длинное русло через участок: вход и выход в разных горах, нарушения нет."""
    from pyproj import Transformer

    lat, lon = 51.50, -0.10
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    coords = [(lon - 0.03 + 0.004 * k, lat) for k in range(16)]
    f = _feature("LongRiver", coords, tags={"waterway": "river"}, osm_id=107)
    water.measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)


def test_scenario_coast_distance():
    """Расстояние до берега по линии из многих вершин: ближайшая вершина в середине линии."""
    payload = {"elements": [{"type": "way", "id": 1, "tags": {"natural": "coastline"},
                             "geometry": [{"lat": 51.5 + 0.001 * k, "lon": -0.10}
                                          for k in range(100)]}]}
    water.nearest_coast_m(payload, 51.55, -0.10)


def test_scenario_merge_contiguous():
    a = _feature("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=11)
    b = _feature("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=12)
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = _feature("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=21)
    b = _feature("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=22)
    water.merge_by_name([a, b])


def test_scenario_merge_different_rivers():
    a = _feature("A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=31)
    b = _feature("B", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=32)
    water.merge_by_name([a, b])


def test_scenario_confluence_y():
    a = _feature("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=41)
    b = _feature("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=42)
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site_xy = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site_xy, crs=32630, radius_m=5000)
