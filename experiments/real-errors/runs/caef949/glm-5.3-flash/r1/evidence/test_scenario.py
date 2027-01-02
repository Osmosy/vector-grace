"""Свои входы: синтетические русла, петли и врата — только вызовы кода, без assert о требованиях."""

from __future__ import annotations

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

EPSG = 32630
SITE = (51.5138, -0.0984)


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(SITE[1], SITE[0])
    return np.array([x, y])


def _line(points):
    return [(lon, lat) for lat, lon in points]


def _circle_around_site(radius_m, n=240):
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    return [(SITE[1] + radius_m * np.sin(2 * np.pi * i / n) / lon_m,
             SITE[0] + radius_m * np.cos(2 * np.pi * i / n) / lat_m)
            for i in range(n + 1)]


def test_loop_detected_on_closed_circle():
    """Окружность русла вокруг участка: петля, участок внутри."""
    pts = _circle_around_site(1500.0)
    xy = water.to_utm(pts, EPSG) - _site_xy()
    water._detect_loop(xy)
    site = _site_xy()
    f = water.MergedLine("osm-loop", "Loop River", "river", pts, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_loop_on_ring_away_from_site():
    """Излучина рядом, но участок снаружи её кольца: site_position — outside_*."""
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    center_lat = SITE[0] + 4000.0 / lat_m
    ring = [(SITE[1] + 1500.0 * np.sin(2 * np.pi * i / 240) / lon_m,
             center_lat + 1500.0 * np.cos(2 * np.pi * i / 240) / lat_m)
            for i in range(241)]
    xy = water.to_utm(ring, EPSG) - _site_xy()
    water._detect_loop(xy)
    site = _site_xy()
    f = water.MergedLine("osm-ring", "Ring River", "river", ring, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_open_arc_is_not_a_loop():
    """Открытая дуга без замыкания — не петля."""
    pts = _circle_around_site(1500.0)[:61]      # четверть окружности
    xy = water.to_utm(pts, EPSG) - _site_xy()
    water._detect_loop(xy)


class _Grid:
    def __init__(self, z, res=50.0):
        self.z = z
        self.res = res

    def point_value(self, x, y):
        i = int(round(x / self.res))
        j = int(round(y / self.res))
        if 0 <= i < self.z.shape[1] and 0 <= j < self.z.shape[0]:
            return float(self.z[j, i])
        return float("nan")


def test_mouth_flat_valley_and_one_capped_side():
    """Плоская сетка: оба борта упёрлись (flat_valley); ступенька на 1.5 км по одну
    сторону: один борт найден, второй упёрся (width_capped, low)."""
    n, res = 400, 50.0
    site = np.array([n * res / 2, n * res / 2])
    exit_pt = np.array([2000.0, 0.0])
    flow_pt = np.array([0.0, 0.0])
    water._water_mouth(_Grid(np.zeros((n, n), dtype="float32")), exit_pt, flow_pt, site)

    step = np.zeros((n, n), dtype="float32")
    y_edge = int((site[1] + 1500.0) / res)
    step[y_edge:, :] = 40.0
    water._water_mouth(_Grid(step), exit_pt, flow_pt, site)


def test_metric_hidden_visible_and_canal():
    """Поверхностная река с коротким тоннелем (0.10), скрытая линия (1.0), канал."""
    site = _site_xy()
    pts = _line([(SITE[1] + k * 0.002, SITE[0]) for k in range(10)])
    for line in (water.MergedLine("osm-a-river", "A", "river", pts, 1, False, 0.10),
                 water.MergedLine("osm-b-river", "B", "river", pts, 1, True, 1.0),
                 water.MergedLine("osm-c-canal", "C", "canal", pts, 1, False, 0.0)):
        water.measure_feature(line, site_xy=site, lat=SITE[0], lon=SITE[1],
                              crs=EPSG, grid=None)


def test_same_mountain_short_arc():
    """Короткая дуга внутри 2 км, оба конца в горе 未: причина «короткий кусок»,
    уверенность low."""
    site = _site_xy()
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    # дуга радиусом 300 м к югу от участка, азимуты концов 187.5°…202.5° (гора 未)
    arc = [(SITE[1] + 300.0 * np.sin(a) / lon_m,
            SITE[0] - 800.0 / lat_m + 300.0 * np.cos(a) / lat_m)
           for a in np.linspace(np.radians(187.5), np.radians(202.5), 12)]
    f = water.MergedLine("osm-arc", "Arc Brook", "stream", arc, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_same_mountain_outside_circle():
    """Русло целиком дальше 2 км, концы в одной горе 午: причина «вне круга выборки»,
    горы и направление не пишутся."""
    site = _site_xy()
    lat_m = 111320.0
    far = [(SITE[1] + (-0.001 + 0.0001 * k),
            SITE[0] - 3336.0 / lat_m) for k in range(21)]
    f = water.MergedLine("osm-far", "Far River", "river", far, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_measure_water_synthetic_rivers():
    """Две реки — петля вокруг участка и прямая: слияний между ними нет, по одной записи."""
    site = _site_xy()
    loop = _circle_around_site(1200.0)
    straight = _line([(SITE[1] - 0.01, SITE[0] - 0.005), (SITE[1] + 0.01, SITE[0] + 0.005)])
    payload = {
        "elements": [
            {"type": "way", "id": 1, "tags": {"name": "Loop River", "waterway": "river"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in loop]},
            {"type": "way", "id": 2, "tags": {"name": "Straight River", "waterway": "river"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in straight]},
        ]
    }
    water.measure_water(SITE[0], SITE[1], crs=EPSG, grid=None, site_xy=site,
                        payload=payload, radius_m=8000, allow_network=False)


def test_measure_water_tidal_by_tag_and_unmarked():
    """Река с тегом tidal=yes и река без тега и вне таблицы: tidal true / null."""
    site = _site_xy()
    tagged = _line([(SITE[1] - 0.003, SITE[0]), (SITE[1] + 0.003, SITE[0])])
    quiet = _line([(SITE[1] - 0.004, SITE[0] + 0.01), (SITE[1] + 0.004, SITE[0] + 0.01)])
    payload = {
        "elements": [
            {"type": "way", "id": 1,
             "tags": {"name": "Tidal River", "waterway": "river", "tidal": "yes"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in tagged]},
            {"type": "way", "id": 2,
             "tags": {"name": "Quiet Brook", "waterway": "river"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in quiet]},
        ]
    }
    water.measure_water(SITE[0], SITE[1], crs=EPSG, grid=None, site_xy=site,
                        payload=payload, radius_m=8000, allow_network=False)


def test_measure_water_with_waterbody_link():
    """Ручей, чей конец лежит внутри контура озера: вход в водоём — в waterbody_links,
    не в confluences."""
    site = _site_xy()
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    lake = [(SITE[1] + 0.01 + 800.0 * np.sin(2 * np.pi * i / 120) / lon_m,
             SITE[0] + 0.01 + 800.0 * np.cos(2 * np.pi * i / 120) / lat_m)
            for i in range(121)]
    end = lake[0]
    creek = _line([(SITE[1], SITE[0] - 0.005),
                   (SITE[1] + (end[0] - SITE[1]) * 0.5, SITE[0] + (end[1] - SITE[0]) * 0.5),
                   end])
    payload = {
        "elements": [
            {"type": "way", "id": 1,
             "tags": {"name": "Creek", "waterway": "stream"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in creek]},
            {"type": "way", "id": 2,
             "tags": {"natural": "water", "water": "lake", "name": "Blue Lake"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in lake]},
        ]
    }
    water.measure_water(SITE[0], SITE[1], crs=EPSG, grid=None, site_xy=site,
                        payload=payload, radius_m=8000, allow_network=False)
