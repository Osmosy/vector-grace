from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite import cli


LAT = 51.5138
LON = -0.0984
CRS = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{CRS}", "EPSG:4326", always_xy=True)
_SITE_X, _SITE_Y = _FWD.transform(LON, LAT)
_SITE_XY = np.array([_SITE_X, _SITE_Y], dtype=float)


def _ll_from_xy(x: float, y: float) -> tuple[float, float]:
    lon, lat = _INV.transform(x, y)
    return float(lon), float(lat)


def _ll_from_offset(dx: float, dy: float) -> tuple[float, float]:
    return _ll_from_xy(_SITE_X + dx, _SITE_Y + dy)


def _square_ring(half: float):
    offsets = [
        (-half, -half),
        (half, -half),
        (half, half),
        (-half, half),
        (-half, -half),
    ]
    return [_ll_from_offset(dx, dy) for dx, dy in offsets]


def test_scenario_geometry_edges():
    # _coverage_m: отрезок входит в круг 2 км, середина уже снаружи.
    inside_then_out = [_ll_from_offset(100.0, 0.0), _ll_from_offset(5000.0, 0.0)]
    water._coverage_m(inside_then_out, _SITE_XY, CRS, 2000.0)
    # Корректный полностью внутренний отрезок.
    inside = [_ll_from_offset(-500.0, 0.0), _ll_from_offset(500.0, 0.0)]
    water._coverage_m(inside, _SITE_XY, CRS, 2000.0)

    # Пересечения окружности: оба конца снаружи, отрезок проходит через круг.
    pts_outside = np.array([[-5000.0, 0.0], [5000.0, 0.0]])
    water._crossings_with_circle(pts_outside, 2000.0)
    # Один конец внутри, один снаружи.
    pts_mixed = np.array([[-1000.0, 0.0], [3000.0, 0.0]])
    water._crossings_with_circle(pts_mixed, 2000.0)

    # clip_near: тот же случай с двумя внешними концами и корректный внутренний кусок.
    water.clip_near(pts_outside, 2000.0)
    water.clip_near(np.array([[-500.0, 0.0], [500.0, 0.0]]), 2000.0)


def test_scenario_area_hole_and_fields():
    # Водоём без дыры: участок внутри воды.
    outer = _square_ring(400.0)
    plain = water.Feature(
        osm_id=1001,
        osm_type="way",
        name="Test Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        source="test",
    )
    water.measure_feature(
        plain,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )

    # Водоём с островом-дырой: участок на острове, а не на воде.
    hole = _square_ring(80.0)
    island = water.Feature(
        osm_id=1002,
        osm_type="way",
        name="Pond With Island",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
        source="test",
    )
    water.measure_feature(
        island,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )


def test_scenario_coast_segments():
    # Горизонтальный отрезок берега проходит в километре от участка,
    # а его вершины — за десятки километров.
    long_coast = {
        "elements": [
            {
                "type": "way",
                "id": 7001,
                "geometry": [
                    {"lat": 51.52, "lon": -0.5},
                    {"lat": 51.52, "lon": 0.5},
                ],
            }
        ]
    }
    water.nearest_coast_m(long_coast, LAT, LON)
    water.clip_coast(long_coast, LAT, LON, max_m=9000.0)

    # Короткая линия рядом с участком — корректный случай.
    short_coast = {
        "elements": [
            {
                "type": "way",
                "id": 7002,
                "geometry": [
                    {"lat": 51.5143, "lon": -0.0989},
                    {"lat": 51.5143, "lon": -0.0979},
                ],
            }
        ]
    }
    water.nearest_coast_m(short_coast, LAT, LON)
    water.clip_coast(short_coast, LAT, LON, max_m=9000.0)


def test_scenario_relation_and_loop():
    # Линейное отношение водотока без отдельных way в ответе.
    relation_payload = {
        "elements": [
            {
                "type": "relation",
                "id": 9001,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "Relation River",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 90011,
                        "role": "main_stream",
                        "geometry": [
                            {"lat": 51.5100, "lon": -0.1100},
                            {"lat": 51.5100, "lon": -0.0900},
                        ],
                    }
                ],
            }
        ]
    }
    water.parse_features(relation_payload, lat=LAT, lon=LON, radius_m=8000.0)
    # Пустой ответ — корректный случай для проверки отсутствия ложного срабатывания.
    water.parse_features({"elements": []}, lat=LAT, lon=LON, radius_m=8000.0)

    # Петля: почти замкнутая окружность, длина много больше разрыва.
    angles = np.linspace(0.0, 2.0 * math.pi - 0.15, 120)
    radius = 500.0
    loop_pts = np.column_stack([
        2000.0 + radius * np.cos(angles),
        radius * np.sin(angles),
    ])
    water._detect_loop(loop_pts, offset_deg=0.0)


def test_scenario_mouth_and_confluences():
    class FlatGrid:
        def point_value(self, x, y):  # noqa: ARG002
            return 0.0

    water._water_mouth(
        FlatGrid(),
        np.array([1000.0, 0.0]),
        np.array([0.0, 0.0]),
        _SITE_XY,
        offset_deg=0.0,
    )

    a = water.Feature(
        osm_id=201,
        osm_type="way",
        name="A",
        kind="river",
        tags={"waterway": "river"},
        coords=[_ll_from_offset(-1000.0, 0.0), _ll_from_offset(1000.0, 0.0)],
        closed=False,
        geom="line",
        source="test",
    )
    b = water.Feature(
        osm_id=202,
        osm_type="way",
        name="B",
        kind="river",
        tags={"waterway": "river"},
        coords=[_ll_from_offset(0.0, -1000.0), _ll_from_offset(0.0, 1000.0)],
        closed=False,
        geom="line",
        source="test",
    )
    water.find_confluences(
        [a, b],
        site_xy=_SITE_XY,
        crs=CRS,
        offset_deg=0.0,
        radius_m=8000.0,
    )

    # Ось по модели: гора на севере даёт фасад на юг.
    sectors = []
    from geosite import geo

    for name in geo.MOUNTAINS:
        value = 200.0 if name == "子" else 5.0
        sectors.append({
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": value},
            ],
        })
    cli._model_facing({"sectors": sectors})
