from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import geo, validate, water
from geosite.dem import DemGrid
from geosite.water import Feature


def _transformers(lat, lon):
    epsg = geo.utm_epsg(lat, lon)
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    sx, sy = forward.transform(lon, lat)
    return epsg, np.array([sx, sy], dtype=float), inverse


def _coords(inverse, site_xy, dx, dy):
    xs = site_xy[0] + np.asarray(dx, dtype=float)
    ys = site_xy[1] + np.asarray(dy, dtype=float)
    lons, lats = inverse.transform(xs, ys)
    return [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]


def _grid_around(site_xy, epsg, *, half_m, res=100.0, slope_per_m=0.0):
    n = int(round((2.0 * float(half_m)) / float(res))) + 1
    x0 = float(site_xy[0]) - float(half_m)
    y0 = float(site_xy[1]) - float(half_m)
    y_top = y0 + n * float(res)
    xs = x0 + (np.arange(n) + 0.5) * float(res)
    row = 100.0 + float(slope_per_m) * (xs - float(site_xy[0]))
    data = np.tile(row.astype("float32"), (n, 1))
    transform = Affine(float(res), 0.0, x0, 0.0, -float(res), y_top)
    return DemGrid(data, transform, f"EPSG:{epsg}", float(res))


def _way(osm_id, name, inverse, xs, ys):
    lons, lats = inverse.transform(xs, ys)
    geometry = [{"lon": float(lon), "lat": float(lat)} for lon, lat in zip(lons, lats)]
    return {
        "type": "way",
        "id": int(osm_id),
        "tags": {"waterway": "river", "name": name},
        "geometry": geometry,
    }


def test_scenario_visibility_and_tidal_rule():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    grid = _grid_around(site_xy, epsg, half_m=12000.0, res=100.0, slope_per_m=0.0)

    offsets = np.linspace(-500.0, 8500.0, 19)
    coords = _coords(inverse, site_xy, offsets, np.zeros_like(offsets))
    feature = Feature(
        9001,
        "way",
        "ScenarioTidalRiver",
        "river",
        {"waterway": "river", "tidal": "yes"},
        coords,
        False,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_scenario_hidden_kind_and_no_flow():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    offsets = np.array([0.0, 150.0, 300.0])
    coords = _coords(inverse, site_xy, offsets, np.zeros_like(offsets))
    feature = Feature(
        9002,
        "way",
        "ScenarioCulvert",
        "river",
        {"waterway": "river", "tunnel": "culvert"},
        coords,
        False,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_loop_decision():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    angles = np.linspace(0.0, 2.0 * np.pi, 80)
    dx = 1000.0 * np.cos(angles)
    dy = 1000.0 * np.sin(angles)
    coords = _coords(inverse, site_xy, dx, dy)
    feature = Feature(
        9003,
        "way",
        "ScenarioLoop",
        "river",
        {"waterway": "river"},
        coords,
        True,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_flow_agreement_after_measure_water():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    grid = _grid_around(site_xy, epsg, half_m=22000.0, res=100.0, slope_per_m=0.01)

    main_x = site_xy[0] + np.linspace(-2400.0, 2400.0, 25)
    main_y = np.full(25, site_xy[1])
    agree_x = site_xy[0] + np.linspace(2400.0, -2400.0, 25)
    agree_y = np.full(25, site_xy[1] + 800.0)

    elements = [
        _way(9101, "ScenarioMain", inverse, main_x, main_y),
        _way(9102, "ScenarioAgree", inverse, agree_x, agree_y),
    ]
    for index, y_offset in enumerate((1000.0, 2000.0, 3000.0), start=1):
        xs = site_xy[0] + np.array([15000.0, 14000.0])
        ys = np.full(2, site_xy[1] + y_offset)
        elements.append(_way(9110 + index, f"ScenarioDummy{index}", inverse, xs, ys))

    payload = {"elements": elements}
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=grid,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        max_features=2000,
        payload=payload,
        wide_payload=None,
    )


def test_scenario_validate_i04_and_i05_edges():
    pack = {
        "schema": "site_pack/1",
        "site": {"elev_m": 30.0},
        "sectors": [],
        "four_spirits": {},
        "water": [
            {
                "id": "scenario-i04",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "loop": None,
                "confluences": [],
                "water_mouth": {
                    "mountain": "乙",
                    "closure_index": 0.2,
                    "closure_confidence": "low",
                    "enclosure": 0.2,
                    "width_capped": False,
                    "capped_sides": 2,
                    "width_m": 4850.0,
                    "left_hill_m": 10.0,
                    "right_hill_m": 20.0,
                },
            },
            {
                "id": "scenario-i05",
                "kind": "river",
                "nearest_m": 600.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "loop": {
                    "gap_m": 1000.0,
                    "along_m": 5000.0,
                    "ratio": 5.0,
                    "site_inside": False,
                },
                "confluences": [],
            },
        ],
        "quality": {"warnings": [], "notes": []},
        "algo": {"water": "scenario", "terrain": "scenario"},
        "attribution": [],
    }
    validate.validate(pack)
