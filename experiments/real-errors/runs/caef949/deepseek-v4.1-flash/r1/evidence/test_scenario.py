from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water

LAT = 51.5138
LON = -0.0984
CRS = 32630

_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
_FROM_UTM = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
_SITE_X, _SITE_Y = _TO_UTM.transform(LON, LAT)
_SITE_XY = np.array([_SITE_X, _SITE_Y], dtype=float)


def _lonlat(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _FROM_UTM.transform(_SITE_X + dx, _SITE_Y + dy)
    return float(lon), float(lat)


class _FlatGrid:
    def point_value(self, x, y):
        return 0.0


class _EdgeFlatGrid:
    def __init__(self, site_y: float):
        self.site_y = float(site_y)

    def point_value(self, x, y):
        if y < self.site_y - 500.0:
            return float("nan")
        return 0.0


def test_probe_crossings_chord():
    pts = np.array([[-3000.0, 1500.0], [3000.0, 1500.0]])
    water._crossings_with_circle(pts, 2000.0)


def test_probe_coverage_inside_radius():
    coords = [_lonlat(-3000.0, 0.0), _lonlat(3000.0, 0.0)]
    water._coverage_m(coords, _SITE_XY, CRS, 2000.0)


def test_probe_coast_segment():
    water._coast_distance_m(
        [[(0.0, 0.0), (1.0, 0.0)]],
        [(0.5, 0.0)],
    )


def _area_and_line():
    outer_offsets = [
        (-500.0, -500.0), (500.0, -500.0), (500.0, 500.0),
        (-500.0, 500.0), (-500.0, -500.0),
    ]
    hole_offsets = [
        (-200.0, -200.0), (200.0, -200.0), (200.0, 200.0),
        (-200.0, 200.0), (-200.0, -200.0),
    ]
    outer = [_lonlat(x, y) for x, y in outer_offsets]
    hole = [_lonlat(x, y) for x, y in hole_offsets]
    line = [_lonlat(-1000.0, 0.0), _lonlat(0.0, 0.0)]

    area = water.Feature(
        osm_id=9101,
        osm_type="relation",
        name="Probe Lake",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
        source="osm_relation",
    )
    stream = water.Feature(
        osm_id=9102,
        osm_type="way",
        name="Probe Stream",
        kind="stream",
        tags={"waterway": "stream"},
        coords=line,
        closed=False,
        geom="line",
    )
    return area, stream


def test_probe_waterbody_hole():
    area, stream = _area_and_line()
    water.find_waterbody_links(
        [area, stream],
        site_xy=_SITE_XY,
        crs=CRS,
        radius_m=8000.0,
    )


def test_probe_area_fields_and_site_inside_hole():
    area, _ = _area_and_line()
    water.measure_feature(
        area,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=_FlatGrid(),
    )


def test_probe_visibility_start():
    offsets = [
        (-9000.0, 0.0), (-5000.0, 0.0), (-1000.0, 0.0),
        (1000.0, 0.0), (5000.0, 0.0), (9000.0, 0.0),
    ]
    coords = [_lonlat(x, y) for x, y in offsets]
    feature = water.Feature(
        osm_id=9201,
        osm_type="way",
        name="Probe River",
        kind="river",
        tags={"waterway": "river"},
        coords=coords,
        closed=False,
        geom="line",
    )
    water.measure_feature(
        feature,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=_FlatGrid(),
    )


def test_probe_mouth_grid_edge():
    grid = _EdgeFlatGrid(_SITE_Y)
    water._water_mouth(
        grid,
        exit_pt=np.array([0.0, 0.0]),
        flow_pt=np.array([-1000.0, 0.0]),
        site_xy=_SITE_XY,
        offset_deg=0.0,
        max_steps=60,
        step_m=50.0,
    )
