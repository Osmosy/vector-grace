"""Сценарии-провокаторы для логов: только вызовы кода, без assert."""

from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer


def test_scenario_far_arc_has_no_circle_entry():
    """Русло целиком вне круга 2 км, но проходит в 3 км: входа/выхода из круга нет."""
    from geosite import water

    lon0, lat0 = 0.0, 0.0
    epsg = 32631
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = to_utm.transform(lon0, lat0)

    coords = []
    for step in range(12):
        angle = math.radians(5.0 + 80.0 * step / 11.0)
        dx = 3000.0 * math.cos(angle)
        dy = 3000.0 * math.sin(angle)
        lon, lat = inv.transform(x0 + dx, y0 + dy)
        coords.append((lon, lat))

    line = water.MergedLine(
        key="osm-arc-river",
        name="Arc",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="scenario-arc",
        tags={"waterway": "river"},
        geom="line",
    )
    water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=lat0,
        lon=lon0,
        epsg=epsg,
        grid=None,
    )


def test_scenario_visibility_uses_site_coordinates():
    """Есть валидная сетка у участка и водные врата: видимость должна быть булевой."""
    from geosite import water

    lon0, lat0 = -0.0984, 51.5138
    epsg = 32630
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = to_utm.transform(lon0, lat0)

    coords = []
    for dx in np.arange(-10000.0, 10001.0, 500.0):
        lon, lat = inv.transform(x0 + float(dx), y0)
        coords.append((lon, lat))

    line = water.MergedLine(
        key="osm-straight-river",
        name="Straight",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="scenario-straight",
        tags={"waterway": "river"},
        geom="line",
    )

    class GridAroundSite:
        def point_value(self, x, y):
            if (x - x0) ** 2 + (y - y0) ** 2 <= 20000.0 ** 2:
                return 0.0
            return float("nan")

    water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=lat0,
        lon=lon0,
        epsg=epsg,
        grid=GridAroundSite(),
    )
