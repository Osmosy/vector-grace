from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature


LAT = 0.0
LON = 0.0
CRS = 32631

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
_FROM_UTM = Transformer.from_crs(f"EPSG:{CRS}", "EPSG:4326", always_xy=True)
SITE_XY = np.asarray(_TO_UTM.transform(LON, LAT), dtype=float)


def _ll(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _FROM_UTM.transform(float(SITE_XY[0] + dx), float(SITE_XY[1] + dy))
    return float(lon), float(lat)


def _feature(osm_id: int, kind: str, offsets: list[tuple[float, float]], *,
             geom: str = "line", tags: dict | None = None, holes: list | None = None,
             hidden_share: float | None = None) -> Feature:
    coords = [_ll(dx, dy) for dx, dy in offsets]
    closed = bool(coords and coords[0] == coords[-1])
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=f"Probe {osm_id}",
        kind=kind,
        tags=dict(tags or {}),
        coords=coords,
        closed=closed,
        geom=geom,
        holes=list(holes or []),
        source="probe",
        hidden_share=hidden_share,
    )


class _MouthProfileGrid:
    probe_mouth = "profile"

    def __init__(self, exit_y: float):
        self.exit_y = float(exit_y)

    def point_value(self, x: float, y: float) -> float:
        dy = float(y) - self.exit_y
        if dy > 0.0:
            if dy < 300.0:
                return 10.0
            if dy < 400.0:
                return 35.0
            return 50.0
        return 10.0 + min(abs(dy) / 1200.0, 1.0) * 10.0


class _MouthFlatGrid:
    probe_mouth = "flat"

    def point_value(self, x: float, y: float) -> float:
        return 10.0


class _VisibilityGrid:
    def point_value(self, x: float, y: float) -> float:
        if float(x) < 10000.0:
            return float("nan")
        return 0.0


def test_probe_loop_confidence():
    water.loop_confidence(3.05, 185.0, 0.052)
    water.loop_confidence(3.6, 216.0, 0.065)
    water.loop_confidence(6.0, 360.0, 0.2)


def test_probe_loop_detection():
    angles_full = np.linspace(0.0, 2.0 * math.pi - 0.05, 60)
    full = np.column_stack([500.0 * np.cos(angles_full), 500.0 * np.sin(angles_full)])
    water._detect_loop(full)

    angles_half = np.linspace(0.0, math.pi, 30)
    half = np.column_stack([500.0 * np.cos(angles_half), 500.0 * np.sin(angles_half)])
    water._detect_loop(half)


def test_probe_site_position():
    inside_ring = np.array([
        [-100.0, -100.0], [100.0, -100.0], [100.0, 100.0],
        [-100.0, 100.0], [-100.0, -100.0],
    ])
    water._site_position(
        inside_ring,
        np.array([0.0, 0.0]),
        np.array([0.0, 100.0]),
    )

    left_ring = np.array([
        [-200.0, -100.0], [-50.0, -100.0], [-50.0, 100.0],
        [-200.0, 100.0], [-200.0, -100.0],
    ])
    water._site_position(
        left_ring,
        np.array([-100.0, 0.0]),
        np.array([-50.0, 100.0]),
    )
    water._site_position(
        left_ring,
        np.array([-100.0, 0.0]),
        np.array([-150.0, 100.0]),
    )


def test_probe_water_mouth():
    site = np.array([1000.0, 2000.0])
    exit_pt = np.array([0.0, 0.0])
    flow_pt = np.array([-100.0, 0.0])

    water._water_mouth(_MouthProfileGrid(2000.0), exit_pt, flow_pt, site)
    water._water_mouth(_MouthFlatGrid(), exit_pt, flow_pt, site)


def test_probe_hidden_water():
    for share, osm_id in ((0.9, 301), (0.4, 302)):
        feature = _feature(
            osm_id,
            "river",
            [(-500.0, 0.0), (500.0, 0.0)],
            tags={"probe": "hidden"},
            hidden_share=share,
        )
        water.measure_feature(
            feature,
            site_xy=SITE_XY,
            lat=LAT,
            lon=LON,
            crs=CRS,
            grid=None,
        )


def test_probe_area_waterbody():
    outer = [
        (-200.0, -200.0), (200.0, -200.0), (200.0, 200.0),
        (-200.0, 200.0), (-200.0, -200.0),
    ]
    hole_side = [
        (50.0, -50.0), (150.0, -50.0), (150.0, 50.0),
        (50.0, 50.0), (50.0, -50.0),
    ]
    hole_center = [
        (-50.0, -50.0), (50.0, -50.0), (50.0, 50.0),
        (-50.0, 50.0), (-50.0, -50.0),
    ]
    outer_ll = [_ll(x, y) for x, y in outer]
    feature_side = Feature(
        osm_id=401,
        osm_type="way",
        name="Probe Lake Side Hole",
        kind="lake",
        tags={"probe": "area"},
        coords=outer_ll,
        closed=True,
        geom="area",
        holes=[[_ll(x, y) for x, y in hole_side]],
        source="probe",
    )
    water.measure_feature(
        feature_side,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )

    feature_center = Feature(
        osm_id=402,
        osm_type="way",
        name="Probe Lake Center Hole",
        kind="lake",
        tags={"probe": "area_hole"},
        coords=outer_ll,
        closed=True,
        geom="area",
        holes=[[_ll(x, y) for x, y in hole_center]],
        source="probe",
    )
    water.measure_feature(
        feature_center,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )


def test_probe_confluence():
    line_a = _feature(
        501,
        "river",
        [(-500.0, 0.0), (1000.0, 0.0)],
        tags={"probe": "confluence"},
    )
    line_b = _feature(
        502,
        "stream",
        [(500.0, -500.0), (500.0, 500.0)],
        tags={"probe": "confluence"},
    )
    area = _feature(
        503,
        "lake",
        [(450.0, -50.0), (550.0, -50.0), (550.0, 50.0), (450.0, 50.0), (450.0, -50.0)],
        geom="area",
        tags={"probe": "confluence"},
    )
    water.find_confluences(
        [line_a, line_b, area],
        site_xy=SITE_XY,
        crs=CRS,
        radius_m=8000.0,
    )


def test_probe_visibility():
    offsets = [(-9500.0 + 1000.0 * i, 0.0) for i in range(19)]
    feature = _feature(
        601,
        "river",
        offsets,
        tags={"probe": "visibility"},
    )
    water.measure_feature(
        feature,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=_VisibilityGrid(),
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_probe_coverage_and_far_zero():
    line_through = _feature(
        701,
        "river",
        [(-9000.0, 0.0), (8000.0, 0.0)],
        tags={"probe": "coverage"},
    )
    water.measure_feature(
        line_through,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )

    far_line = _feature(
        702,
        "stream",
        [(-3000.0, -3000.0 + 1000.0 * i) for i in range(7)],
        tags={"probe": "far_zero"},
    )
    water.measure_feature(
        far_line,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )
