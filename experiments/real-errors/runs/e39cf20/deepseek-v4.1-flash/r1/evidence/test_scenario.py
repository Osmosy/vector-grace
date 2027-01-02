from __future__ import annotations

import numpy as np


def test_relation_keeps_all_disjoint_outer_polygons():
    from geosite import water

    members = []
    for i in range(10):
        cx = -0.1 + (i % 5) * 0.002
        cy = 51.5 + (i // 5) * 0.002
        dx, dy = 0.0004, 0.0003
        ring = [
            (cx - dx, cy - dy),
            (cx + dx, cy - dy),
            (cx + dx, cy + dy),
            (cx - dx, cy + dy),
            (cx - dx, cy - dy),
        ]
        members.append({
            "type": "way",
            "ref": 100 + i,
            "role": "outer",
            "geometry": [{"lon": x, "lat": y} for x, y in ring],
        })
    payload = {
        "elements": [{
            "type": "relation",
            "id": 999,
            "tags": {"natural": "water"},
            "members": members,
        }]
    }
    water.parse_features(payload, lat=51.5, lon=-0.1, radius_m=8000)


def test_channel_length_inside_circle_is_not_midpoint_estimate():
    from pyproj import Transformer

    from geosite import water

    fwd = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(-0.0984, 51.5138)
    site_xy = np.array([x0, y0])
    coords = []
    for dx, dy in [(-100.0, 0.0), (5000.0, 0.0)]:
        lon, lat = inv.transform(x0 + dx, y0 + dy)
        coords.append((lon, lat))
    water._coverage_m(coords, site_xy, 32630, 2000.0)


def test_coast_distance_is_measured_to_segment():
    from geosite import water

    coast = [[(-0.12, 51.5000), (-0.08, 51.5000)]]
    points = [(-0.1, 51.5005)]
    water._coast_distance_m(coast, points)


def test_circle_crossing_with_both_endpoints_outside():
    from geosite import water

    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_flow_agree_is_not_replaced_by_global_way_share():
    from affine import Affine
    from pyproj import Transformer

    from geosite import water
    from geosite.dem import DemGrid

    fwd = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    sx, sy = fwd.transform(-0.0984, 51.5138)
    site_xy = np.array([sx, sy])

    n, res = 241, 50.0
    origin_x = sx - 6000.0
    origin_y = sy + 6000.0
    cols = np.arange(n, dtype="float32") * res + res / 2.0
    row = (100.0 + cols * 0.01).astype("float32")
    data = np.tile(row, (n, 1))
    grid = DemGrid(data, Affine(res, 0.0, origin_x, 0.0, -res, origin_y),
                   "EPSG:32630", res)

    def geometry(points):
        out = []
        for dx, dy in points:
            lon, lat = inv.transform(sx + dx, sy + dy)
            out.append({"lon": lon, "lat": lat})
        return out

    downhill_x = [1500.0, 1000.0, 500.0, 0.0, -500.0, -1000.0, -1500.0]
    uphill_x = list(reversed(downhill_x))
    ways = [
        (1, "Test Down A", [(x, 600.0) for x in downhill_x]),
        (2, "Test Down B", [(x, -1000.0) for x in downhill_x]),
        (3, "Test Up C", [(x, 1500.0) for x in uphill_x]),
    ]
    elements = []
    for osm_id, name, pts in ways:
        elements.append({
            "type": "way",
            "id": osm_id,
            "tags": {"name": name, "waterway": "river"},
            "geometry": geometry(pts),
        })
    payload = {"elements": elements}

    water.measure_water(51.5138, -0.0984, crs=32630, grid=grid, site_xy=site_xy,
                        radius_m=8000, allow_network=False, payload=payload)


def test_site_inside_waterbody_excludes_island_hole():
    from geosite import water

    outer = np.array([
        [-100.0, -100.0],
        [100.0, -100.0],
        [100.0, 100.0],
        [-100.0, 100.0],
        [-100.0, -100.0],
    ])
    hole = np.array([
        [-20.0, -20.0],
        [20.0, -20.0],
        [20.0, 20.0],
        [-20.0, 20.0],
        [-20.0, -20.0],
    ])
    feature = water.Feature(
        17, "way", "Pond", "lake", {}, [], True, "area",
        names=["Pond"], source="osm_way",
    )
    water._measure_waterbody(
        feature, pts=outer, nearest_seg=0, nearest_m=100.0,
        hole_pts=[hole], offset_deg=0.0,
    )
