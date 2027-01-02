from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature

SITE_LAT = 51.5
SITE_LON = -0.1


def _frame():
    epsg = geo.utm_epsg(SITE_LAT, SITE_LON)
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(forward.transform(SITE_LON, SITE_LAT), dtype=float)

    def to_lonlat(dx, dy):
        lon, lat = inverse.transform(site_xy[0] + dx, site_xy[1] + dy)
        return float(lon), float(lat)

    return epsg, site_xy, to_lonlat


def _make(name, coords, *, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_scenario_merge_cases():
    contig_a = _make("SC_MERGE_CONTIG", [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8101)
    contig_b = _make("SC_MERGE_CONTIG", [(-0.0991, 51.5), (-0.0980, 51.5)], osm_id=8102)
    water.merge_by_name([contig_a, contig_b])

    far_a = _make("SC_MERGE_FAR", [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8111)
    far_b = _make("SC_MERGE_FAR", [(-0.0500, 51.5), (-0.0490, 51.5)], osm_id=8112)
    water.merge_by_name([far_a, far_b])

    diff_a = _make("SC_MERGE_DIFF_A", [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8121)
    diff_b = _make("SC_MERGE_DIFF_B", [(-0.0991, 51.5), (-0.0980, 51.5)], osm_id=8122)
    water.merge_by_name([diff_a, diff_b])

    anon_a = _make(None, [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8801)
    anon_b = _make(None, [(-0.0991, 51.5), (-0.0980, 51.5)], osm_id=8802)
    water.merge_by_name([anon_a, anon_b])

    long_piece = _make(
        "SC_MERGE_START",
        [
            (-0.100, 51.5),
            (-0.099, 51.5),
            (-0.098, 51.5),
            (-0.097, 51.5),
            (-0.096, 51.5),
        ],
        osm_id=8131,
    )
    left_piece = _make(
        "SC_MERGE_START",
        [(-0.101, 51.5), (-0.100, 51.5)],
        osm_id=8132,
    )
    water.merge_by_name([long_piece, left_piece])


def test_scenario_crossing_chord():
    pts = np.array([[-3000.0, -1500.0], [3000.0, -1500.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_measure_geometry():
    epsg, site_xy, to_lonlat = _frame()

    straight = _make(
        "SC_STRAIGHT",
        [to_lonlat(-1000.0, 500.0), to_lonlat(1000.0, 500.0)],
        osm_id=8201,
    )
    water.measure_feature(
        straight, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    inner_coords = []
    for theta in np.linspace(-0.35, 0.35, 121):
        inner_coords.append(
            to_lonlat(-500.0 + 600.0 * math.cos(theta), 600.0 * math.sin(theta))
        )
    inner = _make("SC_BEND_INNER", inner_coords, osm_id=8202)
    water.measure_feature(
        inner, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    outer_coords = []
    for theta in np.linspace(math.pi - 0.35, math.pi + 0.35, 121):
        outer_coords.append(
            to_lonlat(700.0 + 500.0 * math.cos(theta), 500.0 * math.sin(theta))
        )
    outer = _make("SC_BEND_OUTER", outer_coords, osm_id=8203)
    water.measure_feature(
        outer, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    chord = _make(
        "SC_CHORD",
        [to_lonlat(-3000.0, -1500.0), to_lonlat(3000.0, -1500.0)],
        osm_id=8204,
    )
    water.measure_feature(
        chord, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    culvert = _make(
        "SC_CULVERT",
        [to_lonlat(-500.0, 0.0), to_lonlat(500.0, 0.0)],
        tags={"tunnel": "culvert"},
        osm_id=8205,
    )
    water.measure_feature(
        culvert, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )


class _EastSlopeGrid:
    def point_value(self, x, y):
        return -x / 100.0


def test_scenario_flow_share():
    epsg, _, _ = _frame()
    down = _make(
        "SC_FLOW_DOWN",
        [(-0.110, 51.5), (-0.100, 51.5)],
        osm_id=8301,
    )
    up = _make(
        "SC_FLOW_UP",
        [(-0.100, 51.5), (-0.110, 51.5)],
        osm_id=8302,
    )
    water.flow_convention_share([down, up], _EastSlopeGrid(), epsg)
    water.flow_convention_share([down], None, epsg)


def test_scenario_visibility():
    epsg, site_xy, to_lonlat = _frame()

    class FakeValley:
        def __init__(self, site):
            self.sx = float(site[0])
            self.sy = float(site[1])

        def point_value(self, x, y):
            dx = float(x) - self.sx
            dy = float(y) - self.sy
            if -2000.0 <= dx <= 10000.0 and abs(dy) <= 3500.0:
                return 100.0 + 0.05 * abs(dy)
            return float("nan")

    feature = _make(
        "SC_VIS",
        [to_lonlat(-1000.0, 0.0), to_lonlat(9000.0, 0.0)],
        osm_id=8401,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=epsg,
        grid=FakeValley(site_xy),
    )


def test_scenario_confluences():
    epsg, site_xy, to_lonlat = _frame()

    near_a = _make(
        "SC_CONF_NEAR_A",
        [to_lonlat(-500.0, 0.0), to_lonlat(500.0, 0.0)],
        osm_id=8501,
    )
    near_b = _make(
        "SC_CONF_NEAR_B",
        [to_lonlat(0.0, -500.0), to_lonlat(0.0, 500.0)],
        osm_id=8502,
    )
    water.find_confluences(
        [near_a, near_b], site_xy=site_xy, epsg=epsg, radius_m=5000
    )

    far_a_ll = [to_lonlat(4000.0, -1000.0), to_lonlat(6000.0, 1000.0)]
    far_b_ll = [to_lonlat(4000.0, 1000.0), to_lonlat(6000.0, -1000.0)]

    def way(element_id, name, coords):
        return {
            "type": "way",
            "id": element_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
        }

    payload = {
        "elements": [
            way(8601, "SC_FAR_A", far_a_ll),
            way(8602, "SC_FAR_B", far_b_ll),
        ]
    }
    water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
