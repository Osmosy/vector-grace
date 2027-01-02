from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import validate as validate_mod
from geosite import water
from geosite.dem import DemGrid
from geosite.water import MergedLine

LAT = 51.5138
LON = -0.0984
EPSG = 32630


def _base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "probe", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": EPSG},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [
            {
                "mountain": "子",
                "from_deg": 352.5,
                "to_deg": 7.5,
                "rings": [
                    {
                        "r_km": [2.0, 8.0],
                        "max_rel_elev_m": 10.0,
                        "mean_rel_elev_m": 2.0,
                        "horizon_deg": 0.5,
                        "hill_share": 0.2,
                        "water_share": None,
                        "peaks": [],
                    }
                ],
            }
        ],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [
            {
                "id": "osm-A-river",
                "name": "A",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "7.0.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _site():
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(LON, LAT)
    return np.array([x0, y0], dtype=float), inverse


def _coords_from_relative(relative_points, site_xy, inverse):
    coords = []
    for dx, dy in relative_points:
        lon, lat = inverse.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        coords.append((float(lon), float(lat)))
    return coords


def _flat_grid(site_xy):
    res = 50.0
    n = 601
    half = n * res / 2.0
    aff = Affine(res, 0.0, float(site_xy[0] - half), 0.0, -res, float(site_xy[1] + half))
    data = np.full((n, n), 10.0, dtype="float32")
    return DemGrid(data, aff, f"EPSG:{EPSG}", res)


def _sloped_y_grid(site_xy, exit_y_abs):
    res = 50.0
    n = 601
    half = n * res / 2.0
    y_top = float(site_xy[1] + half)
    ys = y_top - (np.arange(n, dtype=float) + 0.5) * res
    row_values = 100.0 + 0.08 * np.abs(ys - float(exit_y_abs))
    data = np.repeat(row_values[:, None], n, axis=1).astype("float32")
    aff = Affine(res, 0.0, float(site_xy[0] - half), 0.0, -res, y_top)
    return DemGrid(data, aff, f"EPSG:{EPSG}", res)


def test_probe_validate_invariants():
    # I-07: документированное исключение — только hidden_share >= 0.8, а не 0.1.
    pack = _base_pack()
    pack["water"][0].update(
        {
            "visible": True,
            "hidden_share": 0.1,
            "in_mountain": "坤",
            "out_mountain": "坤",
            "crossings_2km": 2,
            "crossing_angle_deg": 90.0,
            "nearest_m": 500.0,
            "loop": None,
        }
    )
    validate_mod.validate(pack)

    # I-07: малый угол пересечения не является документированным исключением.
    pack = _base_pack()
    pack["water"][0].update(
        {
            "visible": True,
            "in_mountain": "坤",
            "out_mountain": "坤",
            "crossings_2km": 2,
            "crossing_angle_deg": 10.0,
            "nearest_m": 500.0,
            "loop": None,
        }
    )
    validate_mod.validate(pack)

    # I-05: нарушен только критерий поворота при достаточной площади.
    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 500.0,
        "along_m": 3000.0,
        "ratio": 6.0,
        "turn_deg": 10.0,
        "area_k": 1.0,
        "site_inside": False,
    }
    validate_mod.validate(pack)

    # I-04: оба борта упёрлись, но width_capped не выставлен.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "closure_confidence": "low",
        "width_capped": False,
        "capped_sides": 2,
        "width_m": 4000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    validate_mod.validate(pack)

    # I-10: ключ confidence есть, но значение null — это не уверенность.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.01,
        "enclosure": 0.01,
        "closure_confidence": None,
        "width_capped": False,
        "capped_sides": 0,
        "width_m": 4000.0,
    }
    validate_mod.validate(pack)


def test_probe_parse_closed_waterway():
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 9001,
                "tags": {"waterway": "river", "name": "ClosedWaterway"},
                "geometry": [
                    {"lon": -0.1000, "lat": 51.5000},
                    {"lon": -0.0990, "lat": 51.5000},
                    {"lon": -0.0990, "lat": 51.5010},
                    {"lon": -0.1000, "lat": 51.5010},
                    {"lon": -0.1000, "lat": 51.5000},
                ],
            }
        ]
    }
    water.parse_features(payload)


def test_probe_query_for_area_tags():
    water._query(LAT, LON, 8000)


def test_probe_flat_mouth_and_visibility():
    site_xy, inverse = _site()
    grid = _flat_grid(site_xy)
    coords = _coords_from_relative([(-10000.0, 0.0), (10000.0, 0.0)], site_xy, inverse)
    feature = MergedLine(
        "probe-flat-river",
        "ProbeFlat",
        "river",
        coords,
        2,
        False,
        0.0,
        tags={"waterway": "river"},
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_probe_curved_mouth_profile_uses_local_tangent():
    site_xy, inverse = _site()
    exit_y_abs = site_xy[1] + 8000.0
    grid = _sloped_y_grid(site_xy, exit_y_abs)
    coords = _coords_from_relative(
        [
            (-10000.0, 0.0),
            (-4000.0, 0.0),
            (-4000.0, 8000.0),
            (0.0, 8000.0),
        ],
        site_xy,
        inverse,
    )
    feature = MergedLine(
        "probe-curved-river",
        "ProbeCurved",
        "river",
        coords,
        4,
        False,
        0.0,
        tags={"waterway": "river"},
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_probe_far_chunk_confluence():
    site_xy, inverse = _site()

    def make_way(osm_id: int, name: str, relative_points):
        geometry = []
        for lon, lat in _coords_from_relative(relative_points, site_xy, inverse):
            geometry.append({"lon": lon, "lat": lat})
        return {
            "type": "way",
            "id": osm_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": geometry,
        }

    payload = {
        "elements": [
            make_way(7001, "ProbeConfluenceRiver", [(-1000.0, 0.0), (1000.0, 0.0)]),
            make_way(7002, "ProbeConfluenceRiver", [(4500.0, 0.0), (5500.0, 0.0)]),
            make_way(
                7003,
                "ProbeTributary",
                [(-1000.0, 1000.0), (5000.0, 1000.0), (5000.0, 0.0)],
            ),
        ]
    }

    water.measure_water(
        LAT,
        LON,
        epsg=EPSG,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
