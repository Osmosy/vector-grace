from __future__ import annotations

import math

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import geo, water
from geosite.dem import DemGrid
from geosite.water import Feature


def _make_site(lat: float, lon: float):
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return epsg, np.array([float(x), float(y)], dtype=float)


def _rel_to_lonlat(site_xy: np.ndarray, rel_points, epsg: int):
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    xs = [float(site_xy[0] + p[0]) for p in rel_points]
    ys = [float(site_xy[1] + p[1]) for p in rel_points]
    lons, lats = inv.transform(xs, ys)
    return [(float(lo), float(la)) for lo, la in zip(lons, lats)]


def _make_grid(site_xy: np.ndarray, epsg: int, n: int, res: float, zfunc):
    half = n * res / 2.0
    origin_x = float(site_xy[0]) - half
    origin_y_top = float(site_xy[1]) + half
    transform = Affine(res, 0.0, origin_x, 0.0, -res, origin_y_top)
    xs = origin_x + (np.arange(n, dtype=float) + 0.5) * res
    ys = origin_y_top - (np.arange(n, dtype=float) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = np.asarray(zfunc(xx, yy), dtype="float32")
    return DemGrid(z, transform, f"EPSG:{epsg}", res)


def _geometry_from_lonlat(coords):
    return [{"lon": float(lon), "lat": float(lat)} for lon, lat in coords]


def test_scenario_los_and_local_mouth():
    lat, lon = 51.5, -0.12
    epsg, site_xy = _make_site(lat, lon)
    rel_line = [(float(x), 0.0) for x in range(-9000, 9001, 500)]
    coords = _rel_to_lonlat(site_xy, rel_line, epsg)
    feature = Feature(9001, "way", "LOSFlat", "river", {"oneway": "yes"}, coords, False)
    grid = _make_grid(site_xy, epsg, 241, 100.0, lambda xx, yy: np.full_like(xx, 150.0))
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

    lat2, lon2 = 51.52, -0.10
    epsg2, site_xy2 = _make_site(lat2, lon2)
    rel_curve = [
        (500.0, -2000.0),
        (500.0, -1000.0),
        (500.0, 0.0),
        (800.0, 400.0),
        (1200.0, 800.0),
        (2000.0, 1600.0),
        (3000.0, 2600.0),
        (4000.0, 3600.0),
        (5200.0, 4500.0),
        (5657.0, 5000.0),
        (5657.0, 9000.0),
    ]
    coords2 = _rel_to_lonlat(site_xy2, rel_curve, epsg2)
    feature2 = Feature(9002, "way", "CurvedExit", "river", {}, coords2, False)
    exit_abs_x = float(site_xy2[0] + 5657.0)
    grid2 = _make_grid(
        site_xy2,
        epsg2,
        401,
        50.0,
        lambda xx, yy: 100.0 + 0.12 * np.abs(xx - exit_abs_x),
    )
    water.measure_feature(
        feature2,
        site_xy=site_xy2,
        lat=lat2,
        lon=lon2,
        epsg=epsg2,
        grid=grid2,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_scenario_merge_chain_and_hidden():
    lat = 51.5
    lon0 = -0.10
    d = 0.001

    a = Feature(1, "way", "Chain", "river", {}, [(lon0 - 2 * d, lat), (lon0, lat)], False)
    b = Feature(
        2,
        "way",
        "Chain",
        "river",
        {},
        [(lon0, lat), (lon0 + d, lat), (lon0 + 2 * d, lat)],
        False,
    )
    c = Feature(
        3,
        "way",
        "Chain",
        "river",
        {},
        [(lon0 + 2 * d, lat), (lon0 + 3 * d, lat)],
        False,
    )
    water.merge_by_name([a, b, c])

    open_piece = Feature(
        21,
        "way",
        "HiddenMix",
        "river",
        {},
        [(-0.200, lat), (-0.199, lat)],
        False,
    )
    hidden_piece = Feature(
        22,
        "way",
        "HiddenMix",
        "river",
        {"tunnel": "culvert"},
        [(-0.100, lat), (-0.099, lat)],
        False,
    )
    water.merge_by_name([open_piece, hidden_piece])


def test_scenario_far_confluences():
    lat, lon = 51.5, -0.20
    epsg, site_xy = _make_site(lat, lon)

    a_rel = [(4000.0, -800.0), (4000.0, 800.0)]
    b_rel = [(3200.0, -800.0), (4800.0, 800.0)]
    a_coords = _rel_to_lonlat(site_xy, a_rel, epsg)
    b_coords = _rel_to_lonlat(site_xy, b_rel, epsg)

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 101,
                "geometry": _geometry_from_lonlat(a_coords),
                "tags": {"waterway": "river", "name": "CrossA"},
            },
            {
                "type": "way",
                "id": 102,
                "geometry": _geometry_from_lonlat(b_coords),
                "tags": {"waterway": "river", "name": "CrossB"},
            },
        ]
    }
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )


def test_scenario_flow_agreement_and_grid_share():
    lat, lon = 51.5, -0.30
    epsg, site_xy = _make_site(lat, lon)

    down_rel = [(-3000.0 + 750.0 * i, 500.0) for i in range(9)]
    up_rel = [(3000.0 - 750.0 * i, -500.0) for i in range(9)]
    down_coords = _rel_to_lonlat(site_xy, down_rel, epsg)
    up_coords = _rel_to_lonlat(site_xy, up_rel, epsg)

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 201,
                "geometry": _geometry_from_lonlat(down_coords),
                "tags": {"waterway": "river", "name": "FlowDown"},
            },
            {
                "type": "way",
                "id": 202,
                "geometry": _geometry_from_lonlat(up_coords),
                "tags": {"waterway": "river", "name": "FlowUp"},
            },
        ]
    }
    site_x = float(site_xy[0])
    grid = _make_grid(
        site_xy,
        epsg,
        201,
        100.0,
        lambda xx, yy: 100.0 - 0.01 * (xx - site_x),
    )
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=grid,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )


def test_scenario_bend_circle():
    lat, lon = 51.5, -0.40
    epsg, site_xy = _make_site(lat, lon)
    rel = [
        (
            1000.0 * math.cos(2.0 * math.pi * i / 48.0),
            1000.0 * math.sin(2.0 * math.pi * i / 48.0),
        )
        for i in range(49)
    ]
    coords = _rel_to_lonlat(site_xy, rel, epsg)
    feature = Feature(3001, "way", "BendCircle", "river", {}, coords, True)
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )
