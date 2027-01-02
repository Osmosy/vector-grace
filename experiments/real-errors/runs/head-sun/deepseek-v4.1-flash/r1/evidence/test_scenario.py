from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import sun
from geosite.dem import DemGrid

LONDON = (51.5138, -0.0984)
SYDNEY = (-33.8568, 151.2153)
SINGAPORE = (1.3521, 103.8198)


def _grid(value: float = 0.0, size: int = 120, res: float = 100.0) -> DemGrid:
    data = np.full((size, size), value, dtype="float32")
    transform = Affine(res, 0, 0, 0, -res, size * res)
    return DemGrid(data, transform, "EPSG:32630", res)


def test_sun_scenario_noon_facts():
    sun.noons(*LONDON, year=2026)
    sun.noons(*SYDNEY, year=2026)
    sun.noon_side(*LONDON, year=2026)
    sun.noon_side(*SYDNEY, year=2026)
    sun.noon_side(*SINGAPORE, year=2026)
    sun.position(*LONDON, 172, 12.0)


def test_sun_scenario_helpers():
    sun.side8(0)
    sun.side8(45)
    sun.side8(90)
    sun.side8(350)
    sun.solar_noon_hour(0.0, 30.0, 172)
    sun.solar_noon_hour(0.0, -30.0, 172)


def test_sun_scenario_horizon_and_voids():
    g = _grid(0.0)
    sun.horizon_profile(g, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)

    walled = _grid(0.0)
    for col in (80, 85):
        walled.data[:, col] = 200.0
    sun.horizon_profile(walled, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)

    holes = _grid(0.0)
    holes.data[:, 90:] = np.nan
    sun.horizon_profile(holes, 3000.0, 3000.0, 0.0, max_km=4.0, bins=72)

    elevated_site = _grid(0.0)
    sun.horizon_profile(elevated_site, 6000.0, 6000.0, 100.0, max_km=1.0, bins=72)


def test_sun_scenario_illumination():
    flat_profile = [0.0] * 72
    high_profile = [90.0] * 72
    sun.illumination(*LONDON, flat_profile, step_min=20, year=2026)
    sun.illumination(*LONDON, high_profile, step_min=20, year=2026)
    sun.illumination(*LONDON, None, step_min=20, year=2026)


def test_sun_scenario_block_with_dem():
    g = _grid(0.0)
    sun.block(
        *LONDON,
        grid=g,
        x0=6000.0,
        y0=6000.0,
        z0=0.0,
        max_km=4.0,
        year=2026,
        layer="dsm_smoothed",
    )
