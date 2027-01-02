from __future__ import annotations

import numpy as np

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _ll(x_m: float, y_m: float) -> tuple[float, float]:
    return x_m / M_PER_DEG_LON, y_m / M_PER_DEG_LAT


def _rect_coords(x0: float, y0: float, x1: float, y1: float) -> list[tuple[float, float]]:
    return [
        _ll(x0, y0),
        _ll(x1, y0),
        _ll(x1, y1),
        _ll(x0, y1),
        _ll(x0, y0),
    ]


def _poly(x0: float, y0: float, x1: float, y1: float, *, name: str | None = None,
          kind: str = "lake", osm_id: int = 1) -> Feature:
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        coords=_rect_coords(x0, y0, x1, y1),
        closed=True,
        geom="area",
    )


def _frame(gap_right: bool = False) -> list[Feature]:
    out = [
        _poly(-900, 500, 900, 900, osm_id=11),
        _poly(-900, -900, 900, -500, osm_id=12),
        _poly(-900, -900, -500, 900, osm_id=13),
    ]
    if not gap_right:
        out.append(_poly(500, -900, 900, 900, osm_id=14))
    return out


def _line_with_width() -> Feature:
    coords = [_ll(-1200, 0), _ll(1200, 0)]
    try:
        return Feature(
            osm_id=21,
            osm_type="way",
            name="ProbeRiver",
            kind="river",
            coords=coords,
            closed=False,
            geom="line",
            tags={"width": "60"},
        )
    except TypeError:
        feature = Feature(
            osm_id=21,
            osm_type="way",
            name="ProbeRiver",
            kind="river",
            coords=coords,
            closed=False,
            geom="line",
        )
        try:
            setattr(feature, "tags", {"width": "60"})
        except Exception:
            try:
                object.__setattr__(feature, "tags", {"width": "60"})
            except Exception:
                pass
        return feature


def test_probe_ring_island():
    isl.islands(
        features=_frame(),
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        names={"0.0,0.0": "__PROBE_RING__"},
    )


def test_probe_peninsula():
    isl.islands(
        features=_frame(gap_right=True),
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        names={"0.0,0.0": "__PROBE_PENINSULA__"},
    )


def test_probe_width_line_is_continuous():
    features = _frame()
    features.append(_line_with_width())
    isl.islands(
        features=features,
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        names={"0.0,0.0": "__PROBE_LINE__"},
    )


def test_probe_sea_polygons():
    sea_polygons = [
        _rect_coords(-900, 500, 900, 900),
        _rect_coords(-900, -900, 900, -500),
        _rect_coords(-900, -900, -500, 900),
        _rect_coords(500, -900, 900, 900),
    ]
    isl.islands(
        features=[],
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        sea_polygons=sea_polygons,
        names={"0.0,0.0": "__PROBE_SEA__"},
    )


def test_probe_long_island():
    features = [
        _poly(-1700, 150, 1700, 900, osm_id=31),
        _poly(-1700, -900, 1700, -150, osm_id=32),
        _poly(-1700, -900, -1500, 900, osm_id=33),
        _poly(1500, -900, 1700, 900, osm_id=34),
    ]
    isl.islands(
        features=features,
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2500.0,
        names={"0.0,0.0": "__PROBE_LONG__"},
    )


def test_probe_wide_water_is_not_artificial_cut():
    n = 120
    cell = 10.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)

    island = (np.abs(x) < 100.0) & (np.abs(y) < 100.0)
    in_water_box = (np.abs(x) < 300.0) & (np.abs(y) < 300.0)
    water = in_water_box & ~island

    isl.islands_from_mask(
        water=water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs=32631,
        lat=0.0,
        lon=0.0,
        features=(),
        names={"0.0,0.0": "__PROBE_WIDE__"},
    )


def test_probe_narrow_channel():
    n = 120
    cell = 10.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)

    island = (np.abs(x) < 100.0) & (np.abs(y) < 100.0)
    in_water_box = (np.abs(x) < 300.0) & (np.abs(y) < 300.0)
    water = in_water_box & ~island
    channel = (np.abs(x + 5.0) < 1.0) & (np.abs(y) < 100.0)
    water = water | channel

    isl.islands_from_mask(
        water=water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs=32631,
        lat=0.0,
        lon=0.0,
        features=(),
        names={"0.0,0.0": "__PROBE_NARROW__"},
    )


def test_probe_island_touching_circle_edge():
    n = 100
    cell = 30.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)

    circle = np.hypot(x, y) <= 1500.0
    disc = (x - 1000.0) ** 2 + (y - 1000.0) ** 2 <= 250.0 ** 2
    clipped_land = disc & circle

    water = np.ones((n, n), dtype=bool)
    water[clipped_land] = False

    isl.islands_from_mask(
        water=water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs=32631,
        lat=0.0,
        lon=0.0,
        features=(),
        names={"0.0,0.0": "__PROBE_EDGE__"},
    )
