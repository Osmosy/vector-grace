"""Свои входы для снятия лога: только вызовы кода, без assert."""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

LON, LAT = -0.0984, 51.5138
CRS = 32630


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
    return np.array(tr.transform(LON, LAT))


class _Grid:
    """Синтетический рельеф: высота функцией от UTM-координат."""

    def __init__(self, fn):
        self._fn = fn

    def point_value(self, x, y):
        return self._fn(float(x), float(y))


def _line(points_deg):
    return [{"lon": lo, "lat": la} for lo, la in points_deg]


def _m_per_deg():
    return 111132.0, 111132.0 * math.cos(math.radians(LAT))


def test_mouth_flat_valley_and_narrow(monkeypatch, tmp_path):
    """Врата: обе стороны упёрлись (плоская долина) → null/flat_valley; узкий проём → близко к 1."""
    x0, y0 = _site_xy()
    # плоская долина: вода на 0, берег поднимается на 5 м за 3 км
    flat = _Grid(lambda x, y: 0.0)
    exit_pt = np.array([2000.0, 0.0])
    mouth = water._water_mouth(flat, exit_pt, np.array([0.0, 0.0]), np.array([x0, y0]))
    assert mouth is not None

    # узкая щель: борта +30 м в 50 м по обе стороны
    def walls(x, y):
        return 30.0
    mouth2 = water._water_mouth(_Grid(walls), exit_pt, np.array([0.0, 0.0]), np.array([x0, y0]))
    assert mouth2 is not None


def test_mouth_one_side_capped(monkeypatch, tmp_path):
    """Одна сторона нашла борт в 1850 м, вторая упёрлась: width_capped, уверенность low."""
    x0, y0 = _site_xy()

    def relief(x, y):
        # борт только на +x от устья
        return 25.0 if x > 0 else 0.0
    mouth = water._water_mouth(_Grid(relief), np.array([0.0, 0.0]),
                               np.array([-1000.0, 0.0]), np.array([x0, y0]))
    assert mouth is not None


def test_loop_hairpin_vs_gentle_bend():
    """Петля: шпилька с разворотом >180° и площадью кольца; изгиб: ratio велик, поворот мал."""
    mlat, mlon = _m_per_deg()

    def pts_from_m(offsets):
        return np.array([(dy / mlat, dx / mlon) for dx, dy in offsets])

    # шпилька: вперёд 2000 м, разворот, назад параллельно на расстоянии 100 м
    hair = [(0, 0), (0, 2000), (100, 2000), (100, 0), (110, 0)]
    pts = pts_from_m(hair)
    res_loop = water._detect_loop(pts)
    assert res_loop is not None

    # пологая дуга: уходит и возвращается, но поворот ~90°
    arc = [(0, 0), (300, 1200), (600, 1600), (900, 1200), (1200, 0)]
    pts_arc = pts_from_m(arc)
    res_bend = water._detect_loop(pts_arc)
    assert res_bend is not None

    # прямая линия: петли и изгиба нет
    straight = pts_from_m([(0, 0), (0, 1000), (0, 2000), (0, 3000)])
    assert water._detect_loop(straight) is None


def test_feature_culvert_and_same_mountain_short():
    """Труба (hidden_share>=0.8) → culvert/visible=false; короткий видимый ручей с входом
    и выходом в одной горе → причина «короткий кусок» и flow_confidence low."""
    x0, y0 = _site_xy()
    mlat, mlon = _m_per_deg()

    def deg(dx, dy):
        return (LON + dx / mlon, LAT + dy / mlat)

    # ручей: входит и выходит в одной горе, длина в круге 2 км мала
    a = deg(1500, 100)
    b = deg(1600, -100)
    short = water.Feature(101, "way", "Ручей", "stream",
                          {"waterway": "stream", "name": "Ручей"},
                          [a, (LON + 1550 / mlon, LAT), b], False, "line")
    m_short = water.measure_feature(short, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                    crs=CRS, grid=None)
    assert m_short is not None

    # труба: скрытая линия у участка
    c = deg(300, 200)
    d = deg(900, -200)
    culvert = water.Feature(102, "way", "Флит", "river",
                            {"waterway": "river", "tunnel": "yes", "name": "Флит"},
                            [c, (LON + 600 / mlon, LAT), d], False, "line",
                            hidden_share=0.95)
    m_cul = water.measure_feature(culvert, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                  crs=CRS, grid=None)
    assert m_cul is not None

    # обычная видимая река: труба не мимо
    e = deg(-2500, 300)
    f = deg(2500, -300)
    river = water.Feature(103, "way", "Река", "river", {"waterway": "river", "name": "Река"},
                          [e, (LON, LAT + 200 / mlat), f], False, "line")
    m_river = water.measure_feature(river, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                    crs=CRS, grid=None)
    assert m_river is not None


def test_confluences_lines_and_areas():
    """Слияния: пересечение двух линий находится, контур водоёма в пары не попадает."""
    x0, y0 = _site_xy()
    mlat, mlon = _m_per_deg()

    def deg(dx, dy):
        return (LON + dx / mlon, LAT + dy / mlat)

    river = water.MergedLine("osm-Река-river", "Река", "river",
                             [deg(-3000, 0), deg(3000, 0)], 2, False,
                             tags={"waterway": "river"})
    trib = water.MergedLine("osm-Приток-stream", "Приток", "stream",
                            [deg(0, -2000), deg(0, 2000)], 1, False,
                            tags={"waterway": "stream"})
    lake = water.MergedLine("osm-Озеро-lake", "Озеро", "lake",
                            [deg(-500, 1500), deg(500, 1500), deg(500, 2500),
                             deg(-500, 2500), deg(-500, 1500)], 1, False,
                            tags={"natural": "water"}, geom="area")
    res = water.find_confluences([river, trib, lake], site_xy=np.array([x0, y0]), crs=CRS,
                                 offset_deg=0.0, radius_m=8000.0)
    assert isinstance(res, dict)


def test_one_entry_and_merge():
    """Склейка и «одна запись на имя»: два куска одной реки и два разных ручья."""
    x0, y0 = _site_xy()
    mlat, mlon = _m_per_deg()

    def deg(dx, dy):
        return (LON + dx / mlon, LAT + dy / mlat)

    f1 = water.Feature(201, "way", "Река", "river", {"waterway": "river", "name": "Река"},
                       [deg(-3000, 0), deg(-100, 0)], False, "line")
    f2 = water.Feature(202, "way", "Река", "river", {"waterway": "river", "name": "Река"},
                       [deg(100, 0), deg(3000, 0)], False, "line")
    f3 = water.Feature(203, "way", "Ручей", "stream", {"waterway": "stream", "name": "Ручей"},
                       [deg(0, 1000), deg(0, 2000)], False, "line")
    merged = water.merge_by_name([f1, f2, f3], near=(LAT, LON))
    assert merged

    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                  crs=CRS, grid=None)
        if m is not None:
            metrics.append(m)
    one = water._one_entry_per_name(metrics, site_xy=np.array([x0, y0]), crs=CRS,
                                    radius_m=8000.0)
    assert one


def test_measure_water_tidal_unknown_offline(monkeypatch, tmp_path):
    """Полный прогон воды на фикстуре Лондона: у именованных рек без ответа о приливе есть причина."""
    import gzip
    import json
    from pathlib import Path

    fixture = Path(__file__).parent / "golden" / "london-city" / "fixtures" / "osm-water.json.gz"
    if not fixture.exists():
        pytest.skip("нет фикстуры Лондона")
    payload = json.loads(gzip.open(fixture, "rt", encoding="utf-8").read())
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")

    x0, y0 = _site_xy()
    out = water.measure_water(LAT, LON, crs=CRS, grid=None, site_xy=np.array([x0, y0]),
                              payload=payload, radius_m=8000, allow_network=False)
    assert out
