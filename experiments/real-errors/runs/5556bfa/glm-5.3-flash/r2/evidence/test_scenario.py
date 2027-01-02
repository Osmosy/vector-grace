"""Свои входы для профов: только вызывают код, без assert.

Данные синтетические, сеть не нужна. Каждая функция покрывает один пункт claims.json.
"""
from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine

TR = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_alias_merge():
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)])
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream")
    water.merge_by_name([a, b])


def test_scenario_distant_pieces_stay_apart():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_uid_unique_on_same_key():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_partly_buried_river():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    mixed = MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                       hidden_share=0.1, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_almost_fully_buried_river():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                        hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_tidal_tag_rule_2():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                          epsg=32630, grid=None)


def test_scenario_loop_u_shape():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))


def test_scenario_loop_none_on_straight():
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))


def _valley_grid(slope_deg, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat_plane():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_confluence_y_junction():
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    site = np.array(TR.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_same_river_pieces_not_confluence():
    def seg(lon0, lon1, lat, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]
    north = make("R", seg(0.0000, 0.0100, 51.002))
    south = make("R", seg(0.0000, 0.0100, 50.998))
    north.uid, south.uid = "r-n", "r-s"
    north.key = south.key = "osm-r-river"
    water.find_confluences([north, south], site_xy=np.array([0.0, 0.0]),
                           epsg=32630, radius_m=8000)


def test_scenario_one_entry_prefers_main_channel():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = MergedLine("osm-r-river", "R", "river",
                      [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)],
                      5, False, 0.0, uid="a", tags={})
    stub = MergedLine("osm-r-river", "R", "river",
                      [(-0.00020, 51.0002), (-0.00020, 51.0010)],
                      1, False, 0.0, uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)


def test_scenario_clip_near_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
