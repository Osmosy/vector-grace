"""Сценарные входы: только вызывают код проекта, без assert.

Снимают записи для условий, которых нет в нынешних тестах:
высокая уверенность врат, приливность без данных (null), правило 2 по тегу,
слабый изгиб, обрезка по границе круга.
"""

from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _grid(vals, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    data = np.asarray(vals, dtype="float32")
    n = data.shape[0]
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_high_confidence():
    """V-долина со склонами 30°: closure high, без упора (REQ-0004)."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = _grid(z, res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_one_side_capped():
    """Пологая долина 5°: одна сторона упирается в предел 3 км (REQ-0004)."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(5.0))
    g = _grid(z, res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_tidal_null_no_guess():
    """Река без тега tidal и без записи в таблице: tidal остаётся null (REQ-0005)."""
    f = _make("Неизвестная Река Х", [(-0.100, 51.500), (-0.097, 51.500)],
              tags={"waterway": "river"})
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                          epsg=32630, grid=None)


def test_scenario_tidal_tag_rule2():
    """Приливный тег у участка: правило 2 (REQ-0003/0005)."""
    f = _make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
              tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                          epsg=32630, grid=None)


def test_scenario_weak_bend_not_loop():
    """Пологая синусоида: изгиб с ratio < 3 не становится петлёй (REQ-0002)."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_scenario_strong_loop():
    """Кольцо с перешейком: ratio ≥ 3, поворот ≥ 180°, площадь кольца (REQ-0002)."""
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    water._detect_loop(pts)


def test_scenario_no_bend_at_all():
    """Ровная линия без изгиба: ответ None (REQ-0002#C3, ветка None)."""
    pts = np.array([[x, 0.0] for x in range(0, 10001, 100)])
    water._detect_loop(pts)


def test_scenario_clip_boundary():
    """Линия через круг: края куска на радиусе (REQ-0008)."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_inside():
    """Линия целиком внутри круга: не режется (REQ-0008)."""
    pts = np.array([[x, 0.0] for x in range(0, 301, 100)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_multi_run():
    """Линия дважды заходит в круг: два куска, края каждого на радиусе (REQ-0008)."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    pts = np.vstack([pts, np.array([[30000.0, 0.0], [35000.0, 0.0]])])
    water.clip_near(pts, 12000.0)


def test_scenario_merge_alias_and_share():
    """«River X»/«The X» склеиваются; доля трубы пересчитывается (REQ-0001)."""
    covered = _make("River Loddon", [(-0.10, 51.50), (-0.0982, 51.50)],
                    tags={"tunnel": "culvert"}, osm_id=11)
    open_part = _make("The Loddon", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=12)
    water.merge_by_name([covered, open_part])


def test_scenario_merge_anonymous_piece():
    """Безымянный кусок: линия без выдуманного имени (REQ-0001#C1)."""
    anon = Feature(77, "way", None, "river", {"waterway": "river"},
                   [(-0.10, 51.50), (-0.099, 51.50)], False)
    anon.key = "osm-#77-river"
    water.merge_by_name([anon])


def test_scenario_one_entry_prefers_main_channel():
    """Обрывок у шлюза ближе, но главное русло покрывает больше (REQ-0007)."""
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)],
                            5, False, 0.0, uid="a", tags={})
    stub = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.00020, 51.0002), (-0.00020, 51.0010)],
                            1, False, 0.0, uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630, radius_m=8000.0)


def test_scenario_confluences_island_not_self():
    """Два русла одной реки у острова — не слияние (REQ-0006)."""
    def seg(lon0, lon1, lat, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]
    north = _make("R", seg(0.0000, 0.0100, 51.002), osm_id=1)
    south = _make("R", seg(0.0000, 0.0100, 50.998), osm_id=2)
    north.uid, south.uid = "r-n", "r-s"
    north.key = south.key = "osm-r-river"
    water.find_confluences([north, south], site_xy=np.array([0.0, 0.0]),
                           epsg=32630, radius_m=8000)


def test_scenario_culvert_share_boundary():
    """Река с hidden_share около порога 0.8: правило трубы по доле (REQ-0003)."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    for line in (mixed, buried):
        water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                              epsg=32630, grid=None)
