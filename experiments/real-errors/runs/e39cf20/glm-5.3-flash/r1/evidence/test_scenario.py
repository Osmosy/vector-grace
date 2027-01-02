"""Свои входы: синтетические случаи, покрывающие ветки требований.

Только вызывают код, без assert — проверку делают provers по логу.
"""

from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site(crs=32630, lon=-0.0975, lat=51.50):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{crs}", always_xy=True)
                    .transform(lon, lat))


def test_scenario_hidden_and_visible_lines():
    """REQ-0002: труба по тегам, труба по доле, обычная река."""
    site = _site()
    tags_hidden = {"waterway": "river", "tunnel": "culvert"}
    tags_plain = {"waterway": "river"}
    a = _make("Fleet", [(-0.11, 51.50), (-0.105, 51.50)], tags=tags_hidden, osm_id=1)
    a.hidden = True
    a.hidden_share = 0.93
    b = _make("Moselle", [(-0.11, 51.51), (-0.105, 51.51)], tags=tags_plain, osm_id=2)
    b.hidden = False
    b.hidden_share = 0.10
    c = _make("Plain", [(-0.11, 51.52), (-0.105, 51.52)], tags=tags_plain, osm_id=3)
    c.hidden = False
    c.hidden_share = None
    for f in (a, b, c):
        water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_far_water_returns_none():
    """REQ-0012: русло в 10 км — за мезо-радиусом."""
    site = _site()
    f = _make("Far", [(-0.25, 51.50), (-0.20, 51.50)], osm_id=9)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_area_waterbody_fields():
    """REQ-0011/REQ-0004: замкнутый контур пруда — только поля водоёма, rule None."""
    site = _site()
    ring = [(-0.105, 51.505), (-0.100, 51.505), (-0.100, 51.500), (-0.105, 51.500),
            (-0.105, 51.505)]
    f = _make("Pond", ring, kind="lake", tags={"natural": "water"}, osm_id=5)
    f.geom = "area"
    f.closed = True
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_canal_flow_rule_zero():
    """REQ-0004: у канала течения нет — правило 0."""
    site = _site()
    f = _make("Canal", [(-0.11, 51.49), (-0.09, 51.49)], kind="canal",
              tags={"waterway": "canal"}, osm_id=7)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_same_mountain_short_creek():
    """REQ-0005: короткий ручей (~80 м) строго на юге участка — вход и выход в горе 午,
    причина «короткий кусок»."""
    site = _site()
    f = _make("Creek", [(-0.0979, 51.4955), (-0.0971, 51.4955)], kind="stream",
              tags={"waterway": "stream"}, osm_id=11)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_same_mountain_outside_circle():
    """REQ-0005: короткое русло (~290 м) в 3 км строго на юге, целиком вне круга 2 км —
    оба конца в горе 午, причина «вне круга выборки»."""
    site = _site()
    f = _make("FarSouth", [(-0.0990, 51.4730), (-0.0960, 51.4730)], kind="river",
              tags={"waterway": "river"}, osm_id=12)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_merge_and_no_merge():
    """REQ-0007: сшивка подряд идущих кусков и раздельность дальних."""
    a = _make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=21)
    b = _make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=22)
    water.merge_by_name([a, b])
    far1 = _make("Q", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=23)
    far2 = _make("Q", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=24)
    water.merge_by_name([far1, far2])


def test_scenario_merge_hidden_share():
    """REQ-0007: доля скрытого участка по длинам кусков."""
    a = _make("H", [(-0.11, 51.53), (-0.105, 51.53)], tags={"tunnel": "culvert"}, osm_id=31)
    b = _make("H", [(-0.1049, 51.53), (-0.10, 51.53)], tags={"waterway": "river"}, osm_id=32)
    water.merge_by_name([a, b])


def test_scenario_confluences_lines_and_cap():
    """REQ-0008: слияние реки и канала, лимит записей на линию."""
    site = _site()
    river = _make("Main", [(-0.12, 51.50), (-0.06, 51.50)], osm_id=41)
    canal = _make("Cut", [(-0.098, 51.495), (-0.098, 51.505)], kind="canal", osm_id=42)
    water.find_confluences([river, canal], site_xy=site, crs=32630, radius_m=8000)
    tribs = [_make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=50 + i)
             for i in range(8)]
    water.find_confluences([river] + tribs, site_xy=site, crs=32630, radius_m=8000)


def test_scenario_one_entry_per_name():
    """REQ-0009: два куска одной реки — одна запись с pieces."""
    site = _site()
    a = _make("Th", [(-0.11, 51.50), (-0.10, 51.50)], osm_id=61)
    b = _make("Th", [(-0.095, 51.50), (-0.09, 51.50)], osm_id=62)
    feats = []
    for f in (a, b):
        m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)
        if m is not None:
            feats.append(m)
    water._one_entry_per_name(feats, site_xy=site, crs=32630, radius_m=8000)


def test_scenario_clip_near_boundary():
    """REQ-0010: линия пересекает границу окна — край на радиусе."""
    pts = np.column_stack([np.linspace(0.0, 20000.0, 401), np.zeros(401)])
    water.clip_near(pts, 12000.0)


def test_scenario_loop_u_shape_and_straight():
    """REQ-0001/REQ-0013: петля на подкове и её отсутствие на прямой."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))
    water.loop_confidence(3.05, 185.0, 0.06)
    water.loop_confidence(5.0, 300.0, 0.5)


def test_scenario_water_mouth_valley_and_flat():
    """REQ-0006: V-долина и плоскость — оба исхода врат."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    valley = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    water._water_mouth(valley, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_between_branches():
    """REQ-0014: участок между двумя ветвями и одна ветвь с юга."""
    north = np.array([[x, 600.0] for x in range(-1000, 1001, 50)], dtype=float)
    south = np.array([[x, -600.0] for x in range(-1000, 1001, 50)], dtype=float)
    water.site_between_branches(np.vstack([north, south]))
    water.site_between_branches(south)
