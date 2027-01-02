"""Сценарные вызовы: только запускают код, без assert (проверяет provers.py)."""

import os

import numpy as np
import pytest

from geosite import water


def _grid_flat_or_valley():
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, yy)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_line_of_sight_from_site():
    """Луч видимости от участка к вратам на реальной геометрии."""
    g = _grid_flat_or_valley()
    n, res = g.data.shape[0], 50.0
    site = np.array([n * res / 2, n * res / 2])
    mouth = site + np.array([1500.0, 0.0])
    water._line_of_sight(g, site, mouth)


def test_scenario_loop_variants():
    straight = np.array([[x, 0.0] for x in np.arange(0, 10001, 100.0)])
    water._detect_loop(straight)
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))


def test_scenario_measure_feature_visibility_and_inout():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    coords = [(-0.105 + 0.001 * i, 51.50) for i in range(10)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.3, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_water_mouth_capped():
    g = _grid_flat_or_valley()
    n, res = g.data.shape[0], 50.0
    site = np.array([n * res / 2, n * res / 2])
    exit_pt = np.array([0.0, 0.0])
    flow_pt = np.array([0.0, -100.0])
    water._water_mouth(g, exit_pt, flow_pt, site)


def test_scenario_confluences_beyond_3km():
    """REQ-0002: две линии, пересекающиеся в ~5 км от участка, допускаются до поиска
    (окно clip_m = 8 км) и дают слияние дальше 3 км."""
    os.environ["PROBE_SITE_LAT"] = "51.50"
    os.environ["PROBE_SITE_LON"] = "-0.10"
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    # участок около (-0.10, 51.50); ~5 км восточнее — примерно (-0.055, 51.50)
    a = water.Feature(11, "way", "A", "river", {"waterway": "river"},
                      [(-0.09, 51.50), (-0.02, 51.50)], False)
    b = water.Feature(22, "way", "B", "stream", {"waterway": "stream"},
                      [(-0.055, 51.47), (-0.055, 51.53)], False)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000, clip_m=8000.0)
