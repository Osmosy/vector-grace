"""Сценарные входы для проферов: только вызовы кода, без assert.

Метка сценария ставится в water.SCENARIO перед вызовом: сигнатуры функций проекта
менять нельзя, а профер читает метку из модуля.
"""
from __future__ import annotations

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site_xy(lat, lon, epsg=32630):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}",
                                         always_xy=True).transform(lon, lat))


def test_scenario_alias_merge():
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=1)
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream", osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_distant_and_uid():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_tags_nearest():
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"}, osm_id=2)
    water.merge_by_name([tidal, dry], near=(51.50, -0.10))


def test_scenario_merge_tags_common():
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tidal": "yes", "tunnel": "culvert"}, osm_id=2)
    water.merge_by_name([open_part, culvert])


def test_scenario_hidden_culvert():
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=1)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=2)
    merged = water.merge_by_name([covered, open_part])
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                          epsg=32630, grid=None)


def test_scenario_open_river_flow_rule2():
    # приливная река с тегом tidal=yes: правило 2, уверенность medium
    f = make("River Test", [(-0.10, 51.50), (-0.095, 51.50)],
             tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    site = _site_xy(51.50, -0.0975)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, epsg=32630, grid=None)


def test_scenario_out_of_circle_same_mountain():
    # прямое русло восточнее участка, целиком вне круга 2 км
    pts = [(51.50 + k * 0.0005, -0.090) for k in range(-4, 5)]
    f = make("Far Brook", pts, osm_id=4)
    site = _site_xy(51.50, -0.0975)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, epsg=32630, grid=None)


def _neck_ring():
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts)


def test_scenario_loop_present():
    water.SCENARIO = "neck"
    try:
        water._detect_loop(_neck_ring() - np.array([0.0, 1200.0]))
    finally:
        water.SCENARIO = None


def test_scenario_loop_straight():
    water.SCENARIO = "straight"
    try:
        pts = np.array([[x, 0.0] for x in range(0, 10000, 100)], dtype=float)
        water._detect_loop(pts)
    finally:
        water.SCENARIO = None


def test_scenario_loop_far():
    water.SCENARIO = "far"
    try:
        ring = _neck_ring() + np.array([40000.0, 0.0])
        straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
        water._detect_loop(np.vstack([straight, ring]), near_site_m=3000.0)
    finally:
        water.SCENARIO = None


def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = z.shape[0], 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    water.SCENARIO = "v_valley"
    try:
        n = 141
        xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
        xx, yy = np.meshgrid(xs, (np.arange(n) + 0.5) * 50.0)
        z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
        g = _grid(z)
        water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * 25.0, n * 25.0]))
    finally:
        water.SCENARIO = None


def test_scenario_mouth_flat():
    water.SCENARIO = "flat"
    try:
        n = 141
        g = _grid(np.full((n, n), 100.0))
        water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * 25.0, n * 25.0]))
    finally:
        water.SCENARIO = None


def test_scenario_confluence_double_crossing():
    a = make("XA", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("XB", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=12)
    site = _site_xy(51.50, -0.10)
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_confluence_near_duplicate():
    a = make("YA", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=21)
    b = make("YB", [(-0.1000, 51.495), (-0.1000, 51.505)], osm_id=22)
    site = _site_xy(51.50, -0.10)
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_confluence_second_chunk():
    site = _site_xy(51.50, -0.100)
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    water.find_confluences(merged, site_xy=site, epsg=32630, clip_m=8000.0)


def test_scenario_waterbody_link():
    # контур водоёма 0.001° × 0.001° (~7700 м²), участок в ~55 м от него
    ring = [(-0.0990, 51.5000), (-0.0980, 51.5000), (-0.0980, 51.5010),
            (-0.0990, 51.5010), (-0.0990, 51.5000)]
    area = Feature(77, "way", "Basin", "lake",
                   {"natural": "water"}, ring, True, "area")
    # конец линии внутри контура — вход в водоём
    inlet = make("Inlet", [(-0.0985, 51.5020), (-0.0985, 51.5005)], osm_id=5)
    # линия в стороне от всех полигонов
    lone = make("Lone", [(-0.110, 51.500), (-0.109, 51.500)], osm_id=6)
    site = _site_xy(51.50, -0.0985)
    water.find_waterbody_links([area, inlet, lone], site_xy=site, epsg=32630)


def test_scenario_clip_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_one_entry_per_name():
    site = _site_xy(51.50, -0.100)
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    merged = water.merge_by_name([near_chunk, far_chunk])
    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=site, lat=51.50, lon=-0.100,
                                  epsg=32630, grid=None)
        if m:
            metrics.append(m)
    # берег с тем же именем — отдельная группа по геометрии
    ring = [(-0.1005, 51.4995), (-0.0995, 51.4995), (-0.0995, 51.5005),
            (-0.1005, 51.5005), (-0.1005, 51.4995)]
    bank = Feature(88, "way", "R", "lake", {"natural": "water", "water": "river"},
                   ring, True, "area")
    bm = water.measure_feature(bank, site_xy=site, lat=51.50, lon=-0.100,
                               epsg=32630, grid=None)
    if bm:
        metrics.append(bm)
    water._one_entry_per_name(metrics, site_xy=site, epsg=32630, radius_m=8000.0)


def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_by_reach():
    # река из таблицы приливов (Темза, граница — Теддингтон), нарисована от границы к участку
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site])]}
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}
    x0y0 = _site_xy(*site)
    water.measure_water(site[0], site[1], epsg=32630, grid=None, site_xy=x0y0,
                        payload=narrow, wide_payload=None, allow_network=False)
    water.measure_water(site[0], site[1], epsg=32630, grid=None, site_xy=x0y0,
                        payload=narrow, wide_payload=wide, allow_network=False)


def test_scenario_relation_ways(monkeypatch, tmp_path):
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
