"""Свои входы: функции только вызывают код проекта, без assert. Лог снимают проферы."""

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
    return DemGrid(data, Affine(res, 0, 0, 0, -res, size * res), "EPSG:32630", res)


def test_scenario_noons_three_cities():
    for lat, lon in (LONDON, SYDNEY, SINGAPORE):
        sun.noons(lat, lon, year=2026)


def test_scenario_noon_side_three_cities():
    for lat, lon in (LONDON, SYDNEY, SINGAPORE):
        sun.noon_side(lat, lon, year=2026)


def test_scenario_horizon_wall_east():
    grid = _grid(0.0)
    for x in (8000.0, 8500.0):
        grid.data[:, int(round(x / 100.0))] = 200.0
    sun.horizon_profile(grid, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)


def test_scenario_horizon_flat():
    grid = _grid(0.0)
    sun.horizon_profile(grid, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)


def test_scenario_illumination_flat_then_walled():
    """Плоский случай первым: профер запомнит его как базу и сверит с ним стену."""
    flat_grid = _grid(0.0)
    flat_profile = sun.horizon_profile(flat_grid, 6000.0, 6000.0, 0.0, max_km=4.0)
    sun.illumination(*LONDON, flat_profile)
    walled_grid = _grid(0.0)
    for x in (8000.0, 8500.0):
        walled_grid.data[:, int(round(x / 100.0))] = 300.0
    walled_profile = sun.horizon_profile(walled_grid, 6000.0, 6000.0, 0.0, max_km=4.0)
    sun.illumination(*LONDON, walled_profile)


def test_scenario_illumination_no_dem():
    sun.illumination(*LONDON, None)


def test_scenario_block_sydney():
    sun.block(*SYDNEY)
