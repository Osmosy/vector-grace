from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature


def test_scenario_water_loop_hidden_and_flow():
    epsg = 32630
    site_xy = np.array([500000.0, 5700000.0])
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_lon, site_lat = inv.transform(float(site_xy[0]), float(site_xy[1]))

    left = [(0.0, float(y)) for y in range(0, 3001, 100)]
    top = [(float(x), 3000.0) for x in range(100, 1001, 100)]
    right = [(1000.0, float(y)) for y in range(2900, -1, -100)]
    rel_u = left + top + right
    abs_u = [(site_xy[0] + x, site_xy[1] + y) for x, y in rel_u]
    lons, lats = inv.transform([p[0] for p in abs_u], [p[1] for p in abs_u])
    coords_u = [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]
    loop_feature = Feature(1, "way", "Loop", "river", {}, coords_u, False)
    loop_feature.key = "osm-Loop-river-1"
    water.measure_feature(
        loop_feature,
        site_xy=site_xy,
        lat=site_lat,
        lon=site_lon,
        epsg=epsg,
        grid=None,
    )

    rel_hidden = [(-500.0, 0.0), (500.0, 0.0)]
    abs_hidden = [(site_xy[0] + x, site_xy[1] + y) for x, y in rel_hidden]
    lons_h, lats_h = inv.transform([p[0] for p in abs_hidden], [p[1] for p in abs_hidden])
    coords_hidden = [(float(lon), float(lat)) for lon, lat in zip(lons_h, lats_h)]
    hidden_feature = Feature(
        2, "way", "Culvert", "river",
        {"tunnel": "culvert", "waterway": "stream"},
        coords_hidden, False,
    )
    hidden_feature.key = "osm-Culvert-river-2"
    water.measure_feature(
        hidden_feature,
        site_xy=site_xy,
        lat=site_lat,
        lon=site_lon,
        epsg=epsg,
        grid=None,
    )
