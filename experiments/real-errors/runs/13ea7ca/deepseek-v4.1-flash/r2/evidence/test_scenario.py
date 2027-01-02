from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, water
from geosite.dem import DemGrid


def _utm_site(lat: float, lon: float, epsg: int = 32630):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat), dtype=float)


def _to_lonlat(points_xy, site_xy, epsg: int = 32630):
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    arr = np.asarray(points_xy, dtype=float) + np.asarray(site_xy, dtype=float)
    lons, lats = inv.transform(arr[:, 0], arr[:, 1])
    return [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]


def test_probe_water_query_contains_closed_polygons():
    water._query(51.5, -0.1, 8000)


def test_probe_clip_near_long_crossing_segment():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    water.clip_near(pts, 12000.0)


def test_probe_circle_crossings_long_crossing_segment():
    pts = np.array([[-10000.0, 0.0], [10000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 8000.0)


def test_probe_confluence_on_shorter_clipped_piece():
    lat0, lon0 = 51.5, -0.1
    epsg = 32630
    site_xy = _utm_site(lat0, lon0, epsg)

    a_local = [
        (-10000.0, 0.0),
        (0.0, 0.0),
        (9000.0, 6000.0),
        (9000.0, 4500.0),
        (7000.0, 3500.0),
        (9000.0, 2500.0),
    ]
    b_local = [(6500.0, 3500.0), (7500.0, 3500.0)]

    a_coords = _to_lonlat(a_local, site_xy, epsg)
    b_coords = _to_lonlat(b_local, site_xy, epsg)

    a = water.Feature(1, "way", "A", "river", {"waterway": "river"}, a_coords, False)
    b = water.Feature(2, "way", "B", "river", {"waterway": "river"}, b_coords, False)
    a.key = "A"
    a.uid = "A"
    b.key = "B"
    b.uid = "B"

    water.find_confluences(
        [a, b],
        site_xy=site_xy,
        epsg=epsg,
        radius_m=8000,
        clip_m=8000,
    )


def test_probe_outflow_visibility_from_site():
    lat0, lon0 = 51.5, -0.1
    epsg = 32630
    site_xy = _utm_site(lat0, lon0, epsg)

    n = 401
    res = 50.0
    half = n * res / 2.0
    transform = Affine(res, 0.0, site_xy[0] - half, 0.0, -res, site_xy[1] + half)
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        transform,
        f"EPSG:{epsg}",
        res,
    )

    coords = _to_lonlat(
        [(-9000.0, 0.0), (0.0, 0.0), (9000.0, 0.0)],
        site_xy,
        epsg,
    )
    feature = water.Feature(
        999,
        "way",
        "FlatTest",
        "river",
        {"waterway": "river"},
        coords,
        False,
    )
    feature.key = "probe-flat"
    feature.uid = "probe-flat"
    feature.hidden = False
    feature.hidden_share = 0.0

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat0,
        lon=lon0,
        epsg=epsg,
        grid=grid,
    )


def test_probe_cli_measure_water_uses_payload():
    class _Resolved:
        lat = 51.5138
        lon = -0.0984
        precision = "district"

    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)

    payload = {
        "version": 0.6,
        "elements": [
            {
                "type": "way",
                "id": 999999,
                "tags": {"waterway": "river", "name": "PROBE-RIVER"},
                "geometry": [
                    {"lon": -0.0984, "lat": 51.5138},
                    {"lon": -0.0900, "lat": 51.5138},
                ],
            }
        ],
    }
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(_Resolved(), measured, epsg, payload=payload)
