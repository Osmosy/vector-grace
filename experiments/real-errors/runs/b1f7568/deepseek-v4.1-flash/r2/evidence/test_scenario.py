from __future__ import annotations

import gzip
import json
import math


def test_scenario_loop_confidence_and_detection():
    import numpy as np
    from geosite import water

    water.loop_confidence(3.0, 180.0, 0.05)
    water.loop_confidence(3.6, 230.0, 0.08)
    water.loop_confidence(4.5, 300.0, 0.12)

    radius_m = 1200.0
    neck_m = 250.0
    step_deg = 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1.0 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2.0, -neck_m / 2.0))
    ring = np.array(pts, dtype=float)
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_water_mouth_formula():
    import numpy as np
    from affine import Affine
    from geosite import water
    from geosite.dem import DemGrid

    res = 50.0
    n = 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2.0
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    grid = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)
    site_xy = np.array([n * res / 2.0, n * res / 2.0])
    water._water_mouth(grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site_xy)

    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site_xy)


def test_scenario_coverage_crossings_clip():
    import numpy as np
    from pyproj import Transformer
    from geosite import water

    epsg = 32638
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(44.1, 56.0))
    water._coverage_m([(44.0, 56.0), (44.2, 56.0)], site_xy, epsg, 3000.0)

    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]])
    water._crossings_with_circle(pts, 8000.0)
    water.clip_near(pts, 12000.0)


def test_scenario_outflow_visibility():
    import numpy as np
    from affine import Affine
    from pyproj import Transformer
    from geosite import water
    from geosite.dem import DemGrid

    lat, lon = 51.5, -0.1
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_x, site_y = tr.transform(lon, lat)
    site_xy = np.array([site_x, site_y], dtype=float)

    n = 401
    res = 50.0
    x_min = site_x - n * res / 2.0
    y_max = site_y + n * res / 2.0
    data = np.zeros((n, n), dtype="float32")
    grid = DemGrid(data, Affine(res, 0, x_min, 0, -res, y_max),
                   f"EPSG:{epsg}", res)

    metres = [(-10000.0, 0.0), (-5000.0, 0.0), (0.0, 0.0),
              (5000.0, 0.0), (10000.0, 0.0)]
    coords = [inv.transform(site_x + dx, site_y + dy) for dx, dy in metres]
    feature = water.MergedLine(
        "osm-vis-cl-river", "VisibilityClaim", "river", coords, 1, False, 0.0,
        tags={"waterway": "river"},
    )
    water.measure_feature(feature, site_xy=site_xy, lat=lat, lon=lon,
                          epsg=epsg, grid=grid, meso_radius_m=8000.0)


def test_scenario_hidden_share_and_watercourse():
    from geosite.water import Feature, is_watercourse, measure_feature, merge_by_name, to_utm

    hidden = Feature(
        101, "way", "HiddenShareClaim", "river",
        {"waterway": "river", "tunnel": "culvert"},
        [(-0.010, 51.0), (-0.001, 51.0)], False,
    )
    open_part = Feature(
        102, "way", "HiddenShareClaim", "river",
        {"waterway": "river"},
        [(-0.0009, 51.0), (0.0, 51.0)], False,
    )
    merged = merge_by_name([hidden, open_part])
    site_xy = to_utm([(0.0, 51.0)], 32630)[0]
    measure_feature(merged[0], site_xy=site_xy, lat=51.0, lon=0.0,
                    epsg=32630, grid=None)

    area = Feature(
        103, "way", "Lake", "lake", {"natural": "water"},
        [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.0)],
        True, geom="area",
    )
    line = Feature(
        104, "way", "R", "river", {"waterway": "river"},
        [(0.0, 0.0), (0.01, 0.0)], False,
    )
    is_watercourse(area)
    is_watercourse(line)


def test_scenario_prune_and_dump():
    from geosite import pack

    pack._prune({
        "closure_index": None,
        "other": None,
        "empty_list": [],
        "empty_dict": {},
        "nested": {"a": None, "b": 1},
        "keep": 2,
    })
    pack._dump_pack({
        "schema": "site_pack/2",
        "water": [{"id": "w1"}, {"id": "w2"}],
        "sectors": [],
    })


def test_scenario_osm_gzip_magic(tmp_path):
    from geosite import cli

    path = tmp_path / "magic_gzip.json"
    payload = {"version": 0.6, "elements": [{"type": "way", "id": 1}]}
    path.write_bytes(gzip.compress(json.dumps(payload).encode("utf-8")))
    cli._load_osm_file(str(path))
