from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid
from geosite.water import MergedLine


def _coords_from_relative(lat, lon, epsg, rel_points):
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(lon, lat)
    coords = []
    for dx, dy in rel_points:
        lo, la = inv.transform(x0 + dx, y0 + dy)
        coords.append((lo, la))
    return x0, y0, coords


def _line(coords, *, name="Test", kind="river", geom="line", hidden_share=0.0):
    return MergedLine(
        key=f"osm-{name}-{kind}",
        name=name,
        kind=kind,
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=hidden_share,
        uid=f"test-{name}",
        tags={"waterway": kind, "name": name},
        geom=geom,
    )


def test_scenario_river_outside_two_km_but_inside_eight_km():
    lat, lon, epsg = 51.5, -0.1, 32630
    x0, y0, coords = _coords_from_relative(
        lat, lon, epsg, [(1500.0, 2600.0), (2600.0, 1500.0)]
    )
    metric = _line(coords, name="Outside2km")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_visibility_must_start_at_site():
    epsg = 32631
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    lon, lat = inv.transform(5000.0, 5000.0)
    x0, y0 = fwd.transform(lon, lat)

    res = 100.0
    n = 250
    left = x0 - 10000.0
    top = y0 + 10000.0
    cols = np.arange(n)
    rows = np.arange(n)
    xs = left + (cols + 0.5) * res
    ys = top - (rows + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    data = np.zeros_like(xx, dtype="float32")

    hill_x, hill_y = x0 + 4000.0, y0
    hill = (xx - hill_x) ** 2 + (yy - hill_y) ** 2 <= 300.0 ** 2
    data[hill] += 100.0

    exit_x = x0 + 8000.0
    for bank_y in (y0 - 1000.0, y0 + 1000.0):
        bank = (xx - exit_x) ** 2 + (yy - bank_y) ** 2 <= 200.0 ** 2
        data[bank] += 60.0

    grid = DemGrid(
        data,
        Affine(res, 0.0, left, 0.0, -res, top),
        f"EPSG:{epsg}",
        res,
    )

    _, _, coords = _coords_from_relative(
        lat, lon, epsg, [(float(x), 0.0) for x in np.arange(0.0, 9001.0, 500.0)]
    )
    metric = _line(coords, name="VisRiver")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_scenario_short_course_reason_and_confidence():
    lat, lon, epsg = 51.5, -0.1, 32630
    x0, y0, coords = _coords_from_relative(
        lat, lon, epsg, [(1000.0, 0.0), (1200.0, 0.0)]
    )
    metric = _line(coords, name="Short")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_area_has_no_river_fields():
    lat, lon, epsg = 51.5, -0.1, 32630
    ring_rel = [(100.0, 100.0), (300.0, 100.0), (300.0, 300.0), (100.0, 300.0), (100.0, 100.0)]
    x0, y0, coords = _coords_from_relative(lat, lon, epsg, ring_rel)
    metric = _line(coords, name="Pond", kind="lake", geom="area")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_circle_geometry_discretization():
    water._crossings_with_circle(
        np.array([[-3000.0, 0.0], [3000.0, 0.0]]),
        2000.0,
    )

    lat, lon, epsg = 51.5, -0.1, 32630
    x0, y0, coords = _coords_from_relative(
        lat, lon, epsg, [(-3000.0, 0.0), (3000.0, 0.0)]
    )
    water._coverage_m(coords, np.array([x0, y0]), epsg, 2000.0)

    water.clip_near(
        np.array([[-20000.0, 0.0], [20000.0, 0.0]]),
        12000.0,
    )
