"""Свои входы для съёма лога: только вызовы кода проекта, без assert."""
from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import calibrate, geo, water
from geosite.water import Feature


def _feat(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_mountains_all_sectors():
    """REQ-0001: центры и границы всех 24 секторов."""
    for i in range(24):
        geo.mountain_name(i * 15.0)            # центры
    for i in range(24):
        geo.mountain_name(7.5 + i * 15.0)      # границы
    for b in (352.5, 359.0, 0.0, 3.0, 7.4, 7.6, 8.0, 90.0, 180.0, 270.0, 352.4):
        geo.mountain_name(b)


def test_scenario_loop_and_confidence():
    """REQ-0002/0015: подкова, прямая, пологая синусоида; три полосы уверенности."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))
    x = np.linspace(0, 20000, 400)
    water._detect_loop(np.column_stack([x - 10000, 300 * np.sin(x / 2000)]))
    water.loop_confidence(3.05, 185.0, 0.06)    # всё у порога → low
    water.loop_confidence(4.5, 220.0, 0.10)     # средний запас → medium
    water.loop_confidence(9.0, 300.0, 0.30)     # большой запас → high


def test_scenario_water_mouth_profiles():
    """REQ-0003: V-долина, плоскость (обе стороны в пределе), пологая долина."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, yy)
    center = np.array([n * res / 2, n * res / 2])

    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    v = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(v, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)

    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)

    z3 = 100.0 + np.abs(xx) * math.tan(math.radians(3.0))
    gentle = DemGrid(z3.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                     "EPSG:32630", res)
    water._water_mouth(gentle, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_calibrate_matrix():
    """REQ-0004: все ветви правила выбора, включая «меньше четверти снимком»."""
    calibrate.choose(0.49, 0.39, reason="tidal_flat")
    calibrate.choose(0.02, 0.09, reason="shadow")
    calibrate.choose(0.0, 0.35, reason="axis_line")
    calibrate.choose(0.004, 0.12, reason="stale_osm")
    calibrate.choose(0.042, 0.194, reason="stale_osm")   # osm ≥ 0.5 %, но < 0.25·wc
    calibrate.choose(0.10, 0.20, reason="stale_osm")
    calibrate.choose(0.04, 0.06, reason="stale_osm")
    calibrate.choose(0.20, 0.215, reason=None)


def test_scenario_measure_feature_variants():
    """REQ-0005/0006/0011/0012/0013: доля трубы, канал, прилив, причины I-07b."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]

    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    canal = water.MergedLine("osm-canal", "Canal", "canal", coords, 1, False,
                             tags={"waterway": "canal"})
    water.measure_feature(canal, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    tidal = water.MergedLine("osm-tide", "T", "river", coords, 1, False,
                             tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    # короткий кусок: 70 м в круге 2 км, вход и выход в одной горе
    short = water.MergedLine("osm-short", "Short", "stream",
                             [(-0.100, 51.500), (-0.099, 51.500)], 1, False,
                             hidden_share=0.0, tags={"waterway": "stream"})
    water.measure_feature(short, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    # вне круга выборки: русло в 3 км от участка, в круге 2 км от него ни метра
    far = water.MergedLine("osm-far", "Far", "stream",
                           [(-0.100, 51.527), (-0.099, 51.527)], 1, False,
                           hidden_share=0.0, tags={"waterway": "stream"})
    water.measure_feature(far, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)


def test_scenario_confluences_and_links():
    """REQ-0007: слияния линий; контур озера рядом — вне слияний, но во входах в водоём."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))

    a = _feat("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = _feat("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    water.find_confluences([a, b], site_xy=site, crs=32630, radius_m=5000)

    ring = [(-0.11 + 0.002 * i, 51.49) for i in range(10)]
    ring += [(ring[-1][0], 51.492), (ring[0][0], 51.492), (ring[0][0], ring[0][1])]
    lake = _feat("Lake", ring, kind="lake", tags={"natural": "water"}, osm_id=33)
    lake.geom = "area"
    water.find_confluences([a, b, lake], site_xy=site, crs=32630, radius_m=5000)
    water.find_waterbody_links([a, b, lake], site_xy=site, crs=32630, radius_m=8000)


def test_scenario_one_entry_per_name():
    """REQ-0008: три куска одной реки — длинный ближний, короткий подземный, дальний."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))

    def metric(osm_id, coords, hidden=None):
        return water.WaterMetrics(
            id=f"osm-{osm_id}", name="R", kind="river", order=None,
            nearest_m=100.0 + osm_id, in_mountain=None, out_mountain=None,
            bend=None, bend_kind=None, curvature_radius_m=None,
            straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
            dem_reason=None, tidal=None, tidal_source=None, source="osm",
            hidden_share=hidden, coords=coords)

    near_long = metric(1, [(-0.105, 51.500), (-0.095, 51.500)], hidden=0.2)
    near_short = metric(2, [(-0.100, 51.502), (-0.098, 51.502)], hidden=0.9)
    far = metric(3, [(0.05, 51.500), (0.06, 51.500)], hidden=None)
    water._one_entry_per_name([near_short, near_long, far],
                              site_xy=site, crs=32630, radius_m=8000.0)


def test_scenario_clip_near_boundary():
    """REQ-0009: линия уходит за окно с обеих сторон; вторая — целиком внутри."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
    water.clip_near(np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0]]), 12000.0)


def test_scenario_relation_ways_far_drop(monkeypatch, tmp_path):
    """REQ-0010: близкий кусок возвращается, дальний (за 2.5 радиуса) отбрасывается."""
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 99,
                                  "tags": {"waterway": "river", "name": "Тест"},
                                  "members": [{"type": "way", "ref": 1, "role": "main_stream"},
                                              {"type": "way", "ref": 2, "role": "main_stream"}]}]}
        return {"elements": [
            {"type": "way", "id": 1, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 56.33}, {"lon": 44.01, "lat": 56.335}]},
            {"type": "way", "id": 2, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 54.0}, {"lon": 44.01, "lat": 54.005}]},
        ]}

    monkeypatch.setattr(water, "_ask", fake_ask)
    water.relation_ways(56.33, 44.01, 8000)


def test_scenario_merge_by_name_matrix():
    """REQ-0014: склейка вплотную, разрыв 3.5 км, разные реки, синонимы имён."""
    a = _feat("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = _feat("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])
    c = _feat("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=3)
    water.merge_by_name([a, c])
    d = _feat("B", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=4)
    water.merge_by_name([a, d])
    e = _feat("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=5)
    g = _feat("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream", osm_id=6)
    water.merge_by_name([e, g])
