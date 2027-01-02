from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import terrain
from geosite.dem import DemGrid

LONDON = (51.5138, -0.0984)


def _grid_values(fn, n=201, res=100.0, crs="EPSG:32630"):
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    data = np.asarray(fn(xx, yy), dtype="float32")
    return DemGrid(data, Affine(res, 0.0, 0.0, 0.0, -res, n * res), crs, res)


def _centred_grid(x0, y0, n, res, fill, crs="EPSG:32630"):
    data = np.full((n, n), fill, dtype="float32")
    tr = Affine(res, 0.0, x0 - n * res / 2.0, 0.0, -res, y0 + n * res / 2.0)
    return DemGrid(data, tr, crs, res)


def test_scenario_polar_and_sector_slice():
    g = _grid_values(lambda x, y: np.zeros_like(x), n=21, res=100.0)
    terrain.polar_frame(g, 1050.0, 1050.0, offset_deg=90.0)

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(LONDON[1], LONDON[0])
    n, res = 21, 100.0
    g2 = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0.0, x0 - n * res / 2.0, 0.0, -res, y0 + n * res / 2.0),
        "EPSG:32630",
        res,
    )
    terrain.polar_frame(g2, x0, y0)

    bearings = np.array([0.0, 5.0, 7.49, 7.5, 180.0, 352.49, 352.5, 359.0])
    terrain.sector_slice(bearings, 352.5, 7.5)


def test_scenario_mountain_sectors():
    n, res = 161, 100.0
    cx = cy = n * res / 2.0
    g = _grid_values(
        lambda x, y: 100.0
        + 60.0
        * np.exp(-((x - cx) ** 2 + (y - (cy + 3000.0)) ** 2) / (2.0 * 800.0 ** 2)),
        n=n,
        res=res,
    )
    frame = terrain.polar_frame(g, cx, cy, offset_deg=0.0)
    terrain.mountain_sectors(g, frame, float(g.point_value(cx, cy)))

    gn = DemGrid(
        np.full((41, 41), np.nan, dtype="float32"),
        Affine(100.0, 0.0, 0.0, 0.0, -100.0, 4100.0),
        "EPSG:32630",
        100.0,
    )
    frame_n = terrain.polar_frame(gn, 2050.0, 2050.0, offset_deg=0.0)
    terrain.mountain_sectors(gn, frame_n, 0.0)


def test_scenario_four_spirits():
    n, res = 201, 200.0
    cx = cy = n * res / 2.0

    g_east = _grid_values(
        lambda x, y: 100.0
        + 80.0
        * np.exp(-((x - (cx + 3000.0)) ** 2 + (y - cy) ** 2) / (2.0 * 1000.0 ** 2)),
        n=n,
        res=res,
    )
    frame_e = terrain.polar_frame(g_east, cx, cy, offset_deg=0.0)
    z_e = float(g_east.point_value(cx, cy))
    terrain.four_spirits(g_east, frame_e, z_e, facing_deg=0.0, meso_km=8.0)
    terrain.four_spirits(g_east, frame_e, z_e, facing_deg=180.0, meso_km=8.0)

    g_south = _grid_values(
        lambda x, y: 100.0
        + 80.0
        * np.exp(-((x - cx) ** 2 + (y - (cy - 3000.0)) ** 2) / (2.0 * 1000.0 ** 2)),
        n=n,
        res=res,
    )
    frame_s = terrain.polar_frame(g_south, cx, cy, offset_deg=0.0)
    z_s = float(g_south.point_value(cx, cy))
    terrain.four_spirits(g_south, frame_s, z_s, facing_deg=0.0, meso_km=8.0)


def test_scenario_dragon_vein():
    # Конус: есть подъём к вершине.
    n, res = 201, 200.0
    cx = cy = n * res / 2.0
    peak_x, peak_y = cx + 6000.0, cy + 6000.0
    g_cone = _grid_values(
        lambda x, y: 100.0
        + 150.0
        * np.exp(-((x - peak_x) ** 2 + (y - peak_y) ** 2) / (2.0 * 3000.0 ** 2)),
        n=n,
        res=res,
    )
    z_cone = float(g_cone.point_value(cx, cy))
    terrain.dragon_vein(g_cone, cx, cy, z_cone, max_km=30.0)

    # Плоская равнина.
    n2, res2 = 201, 100.0
    c2 = n2 * res2 / 2.0
    g_flat = _grid_values(lambda x, y: 50.0 + 0.0 * x, n=n2, res=res2)
    terrain.dragon_vein(g_flat, c2, c2, 50.0, max_km=10.0)

    # Пологий локальный максимум: спуск на 0.5 м на 500 м.
    g_soft = _grid_values(
        lambda x, y: 100.0 - 0.001 * np.hypot(x - c2, y - c2),
        n=n2,
        res=res2,
    )
    z_soft = float(g_soft.point_value(c2, c2))
    terrain.dragon_vein(g_soft, c2, c2, z_soft, max_km=3.0)


def test_scenario_point_description():
    g_iso = DemGrid(
        np.full((41, 41), np.nan, dtype="float32"),
        Affine(100.0, 0.0, 0.0, 0.0, -100.0, 4100.0),
        "EPSG:32630",
        100.0,
    )
    g_iso.data[20, 20] = 123.0
    terrain.point_description(g_iso, 2050.0, 2050.0)

    n, res = 201, 100.0
    c = n * res / 2.0
    g_plane = _grid_values(lambda x, y: 300.0 + 0.2 * y, n=n, res=res)
    terrain.point_description(g_plane, c, c)
    terrain.point_description(g_plane, -99999.0, -99999.0)


def test_scenario_measure_site_void_and_normal():
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(LONDON[1], LONDON[0])
    n, res = 81, 100.0

    g_ok = _centred_grid(x0, y0, n, res, 0.0)
    terrain.measure_site(
        LONDON[0],
        LONDON[1],
        crs="EPSG:32630",
        resolution_m=res,
        macro_grid=g_ok,
        meso_grid=g_ok,
        facing_deg=180.0,
        with_landforms=False,
    )

    g_void = _centred_grid(x0, y0, n, res, np.nan)
    terrain.measure_site(
        LONDON[0],
        LONDON[1],
        crs="EPSG:32630",
        resolution_m=res,
        macro_grid=g_void,
        meso_grid=g_void,
        facing_deg=0.0,
        with_landforms=False,
    )
