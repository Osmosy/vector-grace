from __future__ import annotations

from affine import Affine
import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid


def test_water_measurement_scenarios():
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat), dtype=float)

    linear_payload = {
        "elements": [
            {
                "type": "relation",
                "id": 111,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "REL_LINE_TEST",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 112,
                        "role": "",
                        "geometry": [
                            {"lat": lat + 0.005, "lon": lon - 0.01},
                            {"lat": lat + 0.005, "lon": lon},
                        ],
                    },
                    {
                        "type": "way",
                        "ref": 113,
                        "role": "",
                        "geometry": [
                            {"lat": lat + 0.005, "lon": lon},
                            {"lat": lat + 0.005, "lon": lon + 0.01},
                        ],
                    },
                ],
            }
        ]
    }
    water.parse_features(linear_payload, lat=lat, lon=lon, radius_m=8000)

    outer = [
        {"lat": lat - 0.01, "lon": lon - 0.01},
        {"lat": lat - 0.01, "lon": lon + 0.01},
        {"lat": lat + 0.01, "lon": lon + 0.01},
        {"lat": lat + 0.01, "lon": lon - 0.01},
        {"lat": lat - 0.01, "lon": lon - 0.01},
    ]
    inner = [
        {"lat": lat - 0.002, "lon": lon - 0.002},
        {"lat": lat - 0.002, "lon": lon + 0.002},
        {"lat": lat + 0.002, "lon": lon + 0.002},
        {"lat": lat + 0.002, "lon": lon - 0.002},
        {"lat": lat - 0.002, "lon": lon - 0.002},
    ]
    area_payload = {
        "elements": [
            {
                "type": "relation",
                "id": 211,
                "tags": {
                    "type": "multipolygon",
                    "natural": "water",
                    "name": "REL_AREA_TEST",
                },
                "members": [
                    {"type": "way", "ref": 212, "role": "outer", "geometry": outer},
                    {"type": "way", "ref": 213, "role": "inner", "geometry": inner},
                ],
            }
        ]
    }
    water.parse_features(area_payload, lat=lat, lon=lon, radius_m=8000)

    water._query(lat, lon, 8000)
    water._query_bbox(lat - 0.05, lon - 0.05, lat + 0.05, lon + 0.05)

    near_coords = [
        (lon - 0.05, lat + 0.005),
        (lon + 0.05, lat + 0.005),
    ]
    near = water.Feature(
        9001, "way", "NEAR_AZ_TEST", "river",
        {"waterway": "river", "name": "NEAR_AZ_TEST"},
        near_coords, False,
    )
    water.measure_feature(
        near, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    no_circle_coords = [
        (lon - 0.08, lat + 0.035),
        (lon + 0.08, lat + 0.035),
    ]
    no_circle = water.Feature(
        9002, "way", "NO_CIRCLE_TEST", "river",
        {"waterway": "river", "name": "NO_CIRCLE_TEST"},
        no_circle_coords, False,
    )
    water.measure_feature(
        no_circle, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    n = 801
    res = 50.0
    half_extent = n * res / 2.0
    data = np.full((n, n), 100.0, dtype="float32")
    transform = Affine(
        res, 0.0, float(site_xy[0]) - half_extent,
        0.0, -res, float(site_xy[1]) + half_extent,
    )
    grid = DemGrid(data, transform, f"EPSG:{epsg}", res)

    visibility_coords = [
        (lon - 0.25, lat),
        (lon + 0.25, lat),
    ]
    visibility = water.Feature(
        9003, "way", "VISIBILITY_TEST", "river",
        {"waterway": "river", "name": "VISIBILITY_TEST"},
        visibility_coords, False,
    )
    water.measure_feature(
        visibility, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=grid
    )

    hidden_low = water.Feature(
        9004, "way", "HIDDEN_LOW_TEST", "river",
        {"waterway": "river", "name": "HIDDEN_LOW_TEST"},
        [(lon - 0.01, lat + 0.005), (lon + 0.01, lat + 0.005)],
        False,
    )
    hidden_low.hidden_share = 0.1
    water.measure_feature(
        hidden_low, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    hidden_high = water.Feature(
        9005, "way", "HIDDEN_HIGH_TEST", "river",
        {"waterway": "river", "name": "HIDDEN_HIGH_TEST"},
        [(lon - 0.01, lat + 0.005), (lon + 0.01, lat + 0.005)],
        False,
    )
    hidden_high.hidden_share = 0.9
    water.measure_feature(
        hidden_high, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )

    water._coverage_m(
        [(lon - 0.1, lat), (lon + 0.1, lat)],
        site_xy,
        epsg,
        2000.0,
    )

    coast_payload = {
        "elements": [
            {
                "type": "way",
                "id": 987654,
                "tags": {"natural": "coastline"},
                "geometry": [
                    {"lat": lat + 0.001, "lon": lon - 0.1},
                    {"lat": lat + 0.001, "lon": lon + 0.1},
                ],
            }
        ]
    }
    water.nearest_coast_m(coast_payload, lat, lon)
