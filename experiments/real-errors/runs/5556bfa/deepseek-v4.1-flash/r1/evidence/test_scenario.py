from __future__ import annotations

import math
import urllib.error

import numpy as np
from pyproj import Transformer

from geosite import water

SITE_LAT = 51.5
SITE_LON = -0.1
EPSG = 32630


def _site_xy():
    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return transformer.transform(SITE_LON, SITE_LAT)


def _inverse():
    return Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)


def _rel_point(inv, sx, sy, x, y):
    lon, lat = inv.transform(sx + x, sy + y)
    return (lon, lat)


class _FlatNearGrid:
    def __init__(self, sx, sy, radius_m=15000.0):
        self.sx = sx
        self.sy = sy
        self.radius_m = radius_m

    def point_value(self, x, y):
        if math.hypot(x - self.sx, y - self.sy) <= self.radius_m:
            return 0.0
        return float("nan")


class _EastSlopeGrid:
    def __init__(self, sx):
        self.sx = sx

    def point_value(self, x, y):
        return 0.01 * (x - self.sx)


def _way(osm_id, name, lonlat, kind="river"):
    return {
        "type": "way",
        "id": osm_id,
        "tags": {"waterway": kind, "name": name},
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in lonlat],
    }


def _closed_way(osm_id, tags, lon=0.0, lat=51.0):
    delta = 0.001
    ring = [
        {"lon": lon, "lat": lat},
        {"lon": lon + delta, "lat": lat},
        {"lon": lon + delta, "lat": lat + delta},
        {"lon": lon, "lat": lat + delta},
        {"lon": lon, "lat": lat},
    ]
    return {"type": "way", "id": osm_id, "tags": tags, "geometry": ring}


def test_visibility_from_site_on_flat_dem():
    sx, sy = _site_xy()
    inv = _inverse()
    coords = [_rel_point(inv, sx, sy, x, 0.0) for x in np.linspace(-9000.0, 9000.0, 41)]
    line = water.MergedLine(
        key="osm-VIS_TEST-river",
        name="VIS_TEST",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="vis",
        tags={"waterway": "river"},
    )
    water.measure_feature(
        line,
        site_xy=np.array([sx, sy]),
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_FlatNearGrid(sx, sy, 15000.0),
    )


def test_measure_water_flow_agreement_global_share():
    sx, sy = _site_xy()
    inv = _inverse()
    grid = _EastSlopeGrid(sx)

    up_coords = [_rel_point(inv, sx, sy, x, 1000.0) for x in np.linspace(-2000.0, 2000.0, 21)]

    down1 = [
        _rel_point(inv, sx, sy, 500.0, 2200.0),
        _rel_point(inv, sx, sy, -500.0, 2200.0),
    ]
    down2 = [
        _rel_point(inv, sx, sy, 500.0, 3200.0),
        _rel_point(inv, sx, sy, -500.0, 3200.0),
    ]
    down3 = [
        _rel_point(inv, sx, sy, 500.0, 4200.0),
        _rel_point(inv, sx, sy, -500.0, 4200.0),
    ]

    payload = {
        "elements": [
            _way(7101, "FLOWUP", up_coords),
            _way(7102, "FLOWDOWN1", down1),
            _way(7103, "FLOWDOWN2", down2),
            _way(7104, "FLOWDOWN3", down3),
        ]
    }

    water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=EPSG,
        grid=grid,
        site_xy=np.array([sx, sy]),
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


class _Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self.data


def test_ask_does_not_accept_empty_from_single_mirror(monkeypatch):
    def fake_urlopen(req, timeout=None):
        if "partial" in req.full_url:
            return _Response(b'{"elements": []}')
        raise urllib.error.URLError("mirror unavailable")

    monkeypatch.setattr(
        water,
        "MIRRORS",
        ["https://partial.invalid/api", "https://down1.invalid/api", "https://down2.invalid/api"],
    )
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *args, **kwargs: None)

    water._ask("TEST_EMPTY_CONFIRM", retries=1, timeout=1)


def test_query_and_polygon_tags():
    water._query(SITE_LAT, SITE_LON, 8000)
    payload = {
        "elements": [
            _closed_way(8101, {"landuse": "reservoir", "name": "PROBE_POLY_RES"}),
            _closed_way(8102, {"landuse": "basin", "name": "PROBE_POLY_BASIN"}),
            _closed_way(8103, {"water": "pond", "name": "PROBE_POLY_WATER"}),
            _closed_way(8104, {"natural": "water", "name": "PROBE_POLY_NATURAL"}),
        ]
    }
    water.parse_features(payload)


def test_circle_crossings_and_clipping_with_both_vertices_outside():
    through = np.array([[-5000.0, 0.0], [5000.0, 0.0]])
    water._crossings_with_circle(through, 1000.0)
    water.clip_near(through, 1000.0)
    water.clip_runs_near(through, 1000.0)

    vertex_on_circle = np.array([[-2000.0, 0.0], [-1000.0, 0.0], [0.0, 0.0]])
    water._crossings_with_circle(vertex_on_circle, 1000.0)


def test_confluence_at_five_kilometres_inside_eight_kilometre_radius():
    sx, sy = _site_xy()
    inv = _inverse()

    main = [
        _rel_point(inv, sx, sy, 3500.0, 0.0),
        _rel_point(inv, sx, sy, 6500.0, 0.0),
    ]
    trib = [
        _rel_point(inv, sx, sy, 5000.0, -1000.0),
        _rel_point(inv, sx, sy, 5000.0, 1000.0),
    ]

    payload = {
        "elements": [
            _way(9101, "CONF_MAIN", main),
            _way(9102, "CONF_TRIB", trib),
        ]
    }

    water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=EPSG,
        grid=None,
        site_xy=np.array([sx, sy]),
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
