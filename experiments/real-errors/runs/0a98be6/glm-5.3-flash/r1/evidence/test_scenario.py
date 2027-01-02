"""Свои входы: только вызовы кода, без assert. Все вызовы дешёвые — без measure_water
и без сети, чтобы не удлинять общий прогон."""
from __future__ import annotations

import math

import numpy as np
import pytest

from pyproj import Transformer

LAT, LON = 51.5138, -0.0984
EPSG = 32630
_X0, _Y0 = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True).transform(LON, LAT)
SITE_XY = np.array([_X0, _Y0])

M_PER_DEG_LAT = 111320.0
M_PER_DEG_LON = M_PER_DEG_LAT * math.cos(math.radians(LAT))


def _xy(dx_m: float, dy_m: float) -> tuple[float, float]:
    """Точка в метрах от участка -> (lon, lat)."""
    return (LON + dx_m / M_PER_DEG_LON, LAT + dy_m / M_PER_DEG_LAT)


def _grid(z_at):
    class G:
        def point_value(self, x, y):
            return z_at(x, y)
    return G()


def _feature(coords, name="T", kind="river", geom="line", tags=None, osm_id=1):
    from geosite.water import Feature
    return Feature(osm_id=osm_id, osm_type="way", name=name, kind=kind,
                   tags=tags or {}, coords=coords, closed=False, geom=geom)


def test_scenario_loop_real_loop():
    """Полная петля: поворот 360°, ratio >> 3 (REQ-0001#C1)."""
    from geosite import water
    coords = []
    for i in range(0, 361, 3):          # 121 точка, шаг 3°
        t = math.radians(i * 1.0)
        r = 300.0
        coords.append(_xy(r * math.sin(t), r - r * math.cos(t)))
    f = _feature(coords, name="Loop River")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_loop_bend_not_loop():
    """Дуга ~120°: ratio >= 3, поворот < 180° — изгиб, не петля (REQ-0001#C2)."""
    from geosite import water
    coords = []
    for i in range(0, 121, 3):
        t = math.radians(i * 1.0)
        r = 300.0
        coords.append(_xy(r * math.sin(t), r - r * math.cos(t)))
    f = _feature(coords, name="Arc River")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_same_mountain_short():
    """Короткий кусок (~300 м) в одной горе: reason «короткий кусок», flow low (REQ-0002#C1, C3)."""
    from geosite import water
    coords = [_xy(0.0, 0.0), _xy(150.0, 20.0), _xy(300.0, 30.0)]
    f = _feature(coords, name="Rill")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_same_mountain_tangent():
    """Касательная: линия север-юг на 1900 м восточнее участка, угол вход-выход мал (REQ-0002#C3)."""
    from geosite import water
    coords = [_xy(1900.0, -400.0), _xy(1900.0, 0.0), _xy(1900.0, 400.0)]
    f = _feature(coords, name="LongCreek")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_same_mountain_outside_circle():
    """Русло целиком за кругом 2 км, оба конца в одной горе: «вне круга выборки» (REQ-0002#C2)."""
    from geosite import water
    coords = [_xy(3000.0, 0.0), _xy(4000.0, 50.0), _xy(5000.0, 100.0)]
    f = _feature(coords, name="Far Brook")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_mouth_valley():
    """Врата: симметричный склон 20 м/км — closure по формуле (REQ-0003#C1, C3)."""
    from geosite import water
    grid = _grid(lambda x, y: 0.02 * abs(x))
    mouth = water._water_mouth(grid, np.array([0.0, 1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth is not None


def test_scenario_mouth_flat():
    """Плоская котловина: обе стороны упёрлись — closure null, flat_valley (REQ-0003#C2)."""
    from geosite import water
    mouth = water._water_mouth(_grid(lambda x, y: 0.0), np.array([0.0, 1000.0]),
                               np.array([0.0, 0.0]), np.zeros(2))
    assert mouth is not None


def test_scenario_mouth_one_side_capped():
    """Стена с одной стороны, предел с другой: width_capped, уверенность low (REQ-0003#C3)."""
    from geosite import water
    mouth = water._water_mouth(_grid(lambda x, y: 100.0 if x > 0 else 0.0),
                               np.array([0.0, 1000.0]), np.array([0.0, 0.0]), np.zeros(2))
    assert mouth is not None


def test_scenario_confluence_river_and_bank():
    """Контур берега не участвует в слияниях (REQ-0004#C1)."""
    from geosite import water
    ring = [_xy(dx, dy) for dx, dy in [(0, 0), (500, 0), (500, 500), (0, 500), (0, 0)]]
    bank = _feature(ring, name="Thames Bank", geom="area",
                    tags={"natural": "water", "water": "river"})
    line = _feature([_xy(0, 0), _xy(300, 0)], name="Thames")
    merged = water.merge_by_name([bank, line], near=(LAT, LON))
    res = water.find_confluences(merged, site_xy=SITE_XY, crs=EPSG)
    assert res is not None


def test_scenario_confluence_shared_node_dedup():
    """Слияние по общему узлу, найденное на двух кусках одной реки — без дублей (REQ-0004#C2)."""
    from geosite import water
    trib = _feature([_xy(1000, 0), _xy(1500, 500)], name="Tributary")
    main1 = _feature([_xy(0, 0), _xy(1000, 0)], name="Main", osm_id=1)
    main2 = _feature([_xy(1000, 0), _xy(2000, 0)], name="Main", osm_id=2)
    merged = water.merge_by_name([trib, main1, main2], near=(LAT, LON))
    res = water.find_confluences(merged, site_xy=SITE_XY, crs=EPSG)
    assert res is not None


def test_scenario_hidden_share_partial_tunnel():
    """Река с коротким тоннелем: hidden_share < 0.8 — не culvert (REQ-0005#C2)."""
    from geosite import water
    a = _feature([_xy(0, 0), _xy(400, 0)], name="Moselle", tags={"tunnel": "culvert"})
    b = _feature([_xy(400, 0), _xy(1200, 0)], name="Moselle", osm_id=2)
    merged = water.merge_by_name([a, b], near=(LAT, LON))
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        assert m is not None


def test_scenario_hidden_share_full_tunnel():
    """Река почти вся в трубе: hidden_share >= 0.8 — culvert, visible false (REQ-0005#C1)."""
    from geosite import water
    a = _feature([_xy(0, 0), _xy(1400, 0)], name="Fleet", tags={"tunnel": "culvert"})
    b = _feature([_xy(1400, 0), _xy(1500, 0)], name="Fleet", osm_id=2)
    merged = water.merge_by_name([a, b], near=(LAT, LON))
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        assert m is not None


def test_scenario_tidal_tagged_and_untagged():
    """Река с тегом tidal=yes и река без всяких признаков (REQ-0006#C1, C2)."""
    from geosite import water
    f_tag = _feature([_xy(0, 0), _xy(800, 100)], name="Tagged River",
                     tags={"tidal": "yes"})
    f_plain = _feature([_xy(0, -2000), _xy(800, -1900)], name="Unknown Brook")
    for f in (f_tag, f_plain):
        m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
        assert m is not None


def test_scenario_one_entry_per_name():
    """Река из двух несоприкасающихся кусков — одна запись (REQ-0007#C1, C2)."""
    from geosite import water
    f1 = _feature([_xy(0, 0), _xy(1400, 0)], name="Split River", osm_id=1)
    f2 = _feature([_xy(14000, 12000), _xy(15500, 12000)], name="Split River", osm_id=2)
    merged = water.merge_by_name([f1, f2], near=(LAT, LON))
    out = []
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        if m:
            out.append(m)
    deduped = water._one_entry_per_name(out, site_xy=SITE_XY, crs=EPSG, radius_m=8000.0)
    assert deduped is not None


def test_scenario_one_entry_window_clipping():
    """Длинная река (18 км) режется окном 12 км: у оставленной записи точки в окне (REQ-0008#C2)."""
    from geosite import water
    coords = [_xy(k * 2000.0, 0) for k in range(10)]     # ~18 км на восток
    f = _feature(coords, name="Long River", osm_id=7)
    merged = water.merge_by_name([f], near=(LAT, LON))
    out = []
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        if m:
            out.append(m)
    deduped = water._one_entry_per_name(out, site_xy=SITE_XY, crs=EPSG, radius_m=8000.0)
    assert deduped is not None


def test_scenario_chain_orientation():
    """Склейка двух кусков: направление по большинству метров OSM (REQ-0008#C1)."""
    from geosite import water
    a = _feature([_xy(0, 0), _xy(1000, 0)], name="Chain River", osm_id=1)
    b = _feature([_xy(2000, 0), _xy(1000, 0)], name="Chain River", osm_id=2)
    merged = water.merge_by_name([a, b], near=(LAT, LON))
    assert merged is not None


def test_scenario_waterbody_link():
    """Ручей, чей конец лежит внутри озера — waterbody_links (REQ-0009#C1)."""
    from geosite import water
    lake = _feature([_xy(dx, dy) for dx, dy in
                     [(0, 0), (600, 0), (600, 600), (0, 600), (0, 0)]],
                    name="Pond", geom="area", tags={"natural": "water"})
    inlet = _feature([_xy(300, 300), _xy(700, 700)], name="Inlet")
    merged = water.merge_by_name([lake, inlet], near=(LAT, LON))
    links = water.find_waterbody_links(merged, site_xy=SITE_XY, crs=EPSG)
    assert links is not None


def test_scenario_ask_first_mirror_nonempty(monkeypatch):
    """REQ-0010#C1: непустой ответ первого зеркала — остальные не опрашиваются."""
    from geosite import water
    from provers import STATE

    calls = {"n": 0}

    class R:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return b'{"elements": [{"type": "way", "id": 1}]}'

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        return R()

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    STATE.clear()
    STATE["scenario"] = "first_nonempty"
    STATE["mirrors_total"] = len(water.MIRRORS)
    out = water._ask("data=1")
    STATE["mirrors_tried"] = calls["n"]
    assert out


def test_scenario_ask_all_empty(monkeypatch):
    """REQ-0010#C2: пустой ответ принимается только после всех зеркал."""
    from geosite import water
    from provers import STATE

    calls = {"n": 0}

    class R:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return b'{"elements": []}'

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        return R()

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    STATE.clear()
    STATE["scenario"] = "all_empty"
    STATE["mirrors_total"] = len(water.MIRRORS)
    out = water._ask("data=1")
    STATE["mirrors_tried"] = calls["n"]
    assert out is not None
