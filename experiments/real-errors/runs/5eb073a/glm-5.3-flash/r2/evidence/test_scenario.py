"""Сценарные входы для provers: только вызовы кода, без assert.

Все входы маленькие и офлайн: прошлый прогон вышел за лимит времени, поэтому здесь
никаких больших сеток, длинных линий и переборов — только минимальные случаи,
закрывающие условия claims.
"""

import numpy as np

from geosite import calibrate, water


def test_calibrate_choose_matrix():
    # C1: слепой OSM + axis_line → wc
    calibrate.choose(0.0, 0.35, reason="axis_line")
    # C2/C4: слепой OSM, но причина tidal_flat → osm
    calibrate.choose(0.004, 0.12, reason="tidal_flat")
    # C3: не слепой, причина stale_osm → osm
    calibrate.choose(0.10, 0.20, reason="stale_osm")
    # слепой по отношению 1/4, причина stale_osm → wc (допустимая подмена)
    calibrate.choose(0.042, 0.194, reason="stale_osm")


def test_calibrate_reason_matrix():
    calibrate.reason_for(0.20, 0.215)                       # в допуске
    calibrate.reason_for(0.0, 0.35, linear_km=1.2)          # axis_line
    calibrate.reason_for(0.001, 0.2, linear_km=0.0)         # stale_osm
    calibrate.reason_for(0.02, 0.09, built_share=0.8)       # shadow
    calibrate.reason_for(0.02, 0.09, built_share=0.1)       # stale_osm
    calibrate.reason_for(0.49, 0.39, tidal=True)            # tidal_flat
    calibrate.reason_for(0.49, 0.39, tidal=False)           # stale_osm


def test_calibrate_confidence_matrix():
    calibrate.confidence_for(0.20, 0.215, ring_diff=0.002, reason=None)   # high
    calibrate.confidence_for(0.05, 0.06, ring_diff=0.02, reason=None)     # medium
    calibrate.confidence_for(0.49, 0.39, ring_diff=0.1, reason="tidal_flat")  # low


def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    res = 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_water_mouth_flat_and_valley():
    # плоскость: обе стороны упёрлись в предел → flat_valley, null-борта (n=141: ±3.5 км)
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]))
    # V-долина: борта найдены, closure высокий
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, yy = np.meshgrid(xs, (np.arange(n) + 0.5) * 50.0)
    valley = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    gv = _grid(valley)
    water._water_mouth(gv, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]))


def test_loop_matrix():
    # C1: петля — все три порога выполнены (U-форма, 60 точек)
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))
    # C1/C4: та же петля, но участок в центре кольца → site_position inside
    water._detect_loop(np.vstack([left, top[1:], right[1:]]) - np.array([500.0, 1500.0]))
    # C1/C4: участок снаружи кольца → site_position outside_*
    water._detect_loop(np.vstack([left, top[1:], right[1:]]) - np.array([500.0, 4500.0]))
    # C3: ratio < 3 — прямая линия
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 5000, 100)]))
    # C2: ratio ≥ 3, но поворот < 180° — зигзаг: накопленный поворот со знаком гасится,
    # площадь между хордой и волнистым путём мала относительно gap²
    x = np.arange(0.0, 6000.0, 100.0)
    zig = np.column_stack([x, 60.0 * np.sin(x / 100.0)])
    water._detect_loop(zig)


def test_merge_kind_rank_and_uids():
    def make(name, coords, kind="river", osm_id=1):
        f = water.Feature(osm_id, "way", name, kind, {}, coords, False)
        f.key = f"osm-{name}-{kind}-{osm_id}"
        return f

    # C1: stream-кусок не переименовывает реку в ручей
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(10)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river", osm_id=2)
    water.merge_by_name([big, part])
    # C2: два куска одной реки с совпадающим key получают разные uid
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=4)
    water.merge_by_name([a, b])


def test_measure_hidden_share_cases():
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)


def test_confluences_self_and_cross():
    def make(name, coords, osm_id):
        f = water.Feature(osm_id, "way", name, "river", {}, coords, False)
        f.key = f"osm-{name}-river-{osm_id}"
        return f

    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], 1)
    trib = make("Trib", [(-0.0975, 51.495), (-0.0975, 51.505)], 2)
    same = make("Same", [(-0.11, 51.51), (-0.10, 51.51)], 3)
    same2 = make("Same", [(-0.105, 51.515), (-0.095, 51.515)], 4)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    feats = water.merge_by_name([main, trib, same, same2])
    water.find_confluences(feats, site_xy=site, crs=32630, radius_m=5000)


def test_clip_near_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
    inside = np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0]])
    water.clip_near(inside, 12000.0)
