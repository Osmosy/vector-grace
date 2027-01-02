"""Сценарные входы: только вызывают код, без assert.

REQ-0006: сетка с пустотой (NaN) в точке участка — проверка E-031 через measure_site
с DEM-файлом, собранным на месте.
"""

from __future__ import annotations

import numpy as np
import pytest

from geosite import terrain

rasterio = pytest.importorskip("rasterio")


def _write_void_tif(tmp_path, n=121, res=90.0):
    """DEM 90 м: всё измерено, кроме центра (квадрат пустоты ~270 м вокруг точки)."""
    from rasterio.transform import Affine

    data = np.full((n, n), 50.0, dtype="float32")
    c = n // 2
    yy, xx = np.mgrid[0:n, 0:n]
    void = (np.abs(xx - c) <= 2) & (np.abs(yy - c) <= 2)
    data[void] = np.nan
    transform = Affine(res, 0, 0, 0, -res, n * res)
    path = tmp_path / "void_dem.tif"
    with rasterio.open(path, "w", driver="GTiff", height=n, width=n, count=1,
                       dtype="float32", crs="EPSG:32630", transform=transform,
                       nodata=np.nan) as dst:
        dst.write(data, 1)
    return path


def test_measure_site_on_dem_void(tmp_path):
    """Точка в пустоте DEM: жила и духи не должны подменять «не измерено» нулём."""
    path = _write_void_tif(tmp_path)
    x0 = (121 / 2) * 90.0
    y0 = 121 * 90.0 - (121 / 2) * 90.0
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(x0, y0)
    terrain.measure_site(lat, lon, crs=32630, resolution_m=90.0, macro_km=5.0,
                         facing_deg=180.0, dem_path=path, with_landforms=False)


def test_measure_site_on_south_slope(tmp_path):
    """REQ-0007: плоский склон к югу — уклон, экспозиция, форма, превышение."""
    from rasterio.transform import Affine

    n, res = 121, 90.0
    yy, _xx = np.mgrid[0:n, 0:n]
    ys = n * res - (yy + 0.5) * res
    data = (300.0 + 0.2 * ys).astype("float32")
    transform = Affine(res, 0, 0, 0, -res, n * res)
    path = tmp_path / "slope_dem.tif"
    with rasterio.open(path, "w", driver="GTiff", height=n, width=n, count=1,
                       dtype="float32", crs="EPSG:32630", transform=transform) as dst:
        dst.write(data, 1)
    x0 = (n / 2) * res
    y0 = (n / 2) * res
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(x0, y0)
    terrain.measure_site(lat, lon, crs=32630, resolution_m=90.0, macro_km=5.0,
                         facing_deg=180.0, dem_path=path, with_landforms=False)
