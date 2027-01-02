from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid


def test_scenario_payload_is_not_ignored(monkeypatch):
    from types import SimpleNamespace

    lat, lon = 47.1234, 19.5678
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(lon, lat)

    payload = {
        "version": 0.6,
        "elements": [
            {
                "type": "way",
                "id": 9001,
                "tags": {"waterway": "river", "name": "ProbeRiver"},
                "geometry": [
                    {"lon": lon - 0.002, "lat": lat},
                    {"lon": lon + 0.002, "lat": lat},
                ],
            }
        ],
    }

    monkeypatch.setattr(water, "fetch_raw", lambda *a, **k: payload)

    resolved = SimpleNamespace(lat=lat, lon=lon, precision="point")
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(resolved, measured, epsg, payload=payload)


def test_scenario_clip_and_circle_crossing_segment():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    water.clip_near(pts, 12000.0)
    water._crossings_with_circle(pts, 12000.0)


def test_scenario_visibility_from_site_on_flat_relief():
    lat, lon = 51.4321, -0.1234
    epsg = geo.utm_epsg(lat, lon)
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(lon, lat)

    n, res = 401, 50.0
    x_min = x0 - 10000.0
    y_max = y0 + 10000.0
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(data, Affine(res, 0.0, x_min, 0.0, -res, y_max),
                   f"EPSG:{epsg}", res)

    coords = []
    for dx in np.arange(-9000.0, 9000.1, 750.0):
        lon_i, lat_i = inv.transform(x0 + float(dx), y0)
        coords.append((float(lon_i), float(lat_i)))

    feature = water.MergedLine(
        "osm-visibility-probe-river",
        "VisibilityProbe",
        "river",
        coords,
        1,
        False,
        hidden_share=0.0,
        tags={"waterway": "river"},
    )
    site_xy = np.array([x0, y0], dtype=float)
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_scenario_shared_osm_node_confluence():
    lat_site, lon_site = 50.001, 10.004
    epsg = geo.utm_epsg(lat_site, lon_site)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(lon_site, lat_site), dtype=float)

    coords_a = [(10.000, 50.000), (10.005, 50.000)]
    coords_b = [(10.005, 50.000), (10.005, 50.010)]
    a = water.Feature(101, "way", "SharedA", "river", {"waterway": "river"},
                      coords_a, False)
    b = water.Feature(102, "way", "SharedB", "river", {"waterway": "river"},
                      coords_b, False)

    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg, radius_m=8000)


def test_scenario_landuse_water_polygons():
    water._query(50.0, 10.0, 8000)

    def ring(lon: float, lat: float):
        return [
            {"lon": lon, "lat": lat},
            {"lon": lon + 0.001, "lat": lat},
            {"lon": lon + 0.001, "lat": lat + 0.001},
            {"lon": lon, "lat": lat + 0.001},
            {"lon": lon, "lat": lat},
        ]

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 701,
                "tags": {"landuse": "reservoir", "name": "ResProbe"},
                "geometry": ring(10.0, 50.0),
            },
            {
                "type": "way",
                "id": 702,
                "tags": {"landuse": "basin", "name": "BasProbe"},
                "geometry": ring(10.01, 50.0),
            },
        ]
    }
    water.parse_features(payload)
