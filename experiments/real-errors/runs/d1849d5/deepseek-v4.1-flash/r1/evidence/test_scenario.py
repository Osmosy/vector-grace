from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import validate as V
from geosite.water_pack import sector_water_share, to_objects, water_mask


def _pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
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
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_loop_high_ratio_outside_contour():
    pack = _pack()
    pack["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "site_inside": False,
    }
    V.validate(pack)


def test_closure_index_equal_one():
    pack = _pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 1.0,
        "width_capped": False,
        "capped_sides": 0,
        "width_m": 5000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack)


def test_capped_sides_without_width_capped_flag():
    pack = _pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "width_capped": False,
        "capped_sides": 2,
        "width_m": 6000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack)


def test_consistent_both_sides_capped_null_closure():
    pack = _pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": None,
        "width_capped": True,
        "capped_sides": 2,
        "width_m": 6000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
        "closure_reason": "flat_valley",
    }
    V.validate(pack)


def test_negative_confluence_distance():
    pack = _pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": -5.0, "mountain": "卯"}
    ]
    V.validate(pack)


def test_negative_spirit_distance():
    pack = _pack()
    pack["four_spirits"]["tiger"]["dist_km"] = -2.0
    V.validate(pack)


def test_spirit_continuity_out_of_range():
    pack = _pack()
    pack["four_spirits"]["tortoise"]["continuity"] = 1.5
    V.validate(pack)


def test_to_objects_preserves_measurements():
    metric = SimpleNamespace(
        id="osm-T-river",
        name="Thames",
        kind="river",
        order=None,
        in_mountain="坤",
        out_mountain="辰",
        nearest_m=463.6,
        bend="outer",
        bend_kind="loop",
        straight_at_site=False,
        tidal=True,
        confluences=[{"with": "osm-B-river", "dist_m": 100.0, "mountain": "卯"}],
        water_mouth={
            "mountain": "乙",
            "closure_index": 0.25,
            "width_m": 5000.0,
            "left_hill_m": 10.0,
            "right_hill_m": 20.0,
            "width_capped": True,
            "capped_sides": 1,
            "closure_confidence": "low",
            "enclosure": 0.333333,
            "closure_reason": None,
        },
        outflow_visible=False,
        curvature_radius_m=8000.0,
        loop=None,
        between_branches=None,
        flow_ways_share=0.85,
        crossings_2km=2,
        crossing_angle_deg=75.0,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        source=None,
    )
    to_objects([metric])


def _mask_grid():
    epsg = 32631
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    cx, cy = forward.transform(0.0, 0.0)
    n = 20
    res = 20.0
    x0 = cx - 200.0
    y0 = cy - 200.0
    data = np.zeros((n, n), dtype="float32")
    transform = Affine(res, 0.0, x0, 0.0, -res, y0 + n * res)
    grid = SimpleNamespace(data=data, transform=transform)
    site_xy = np.array([cx, cy])
    return epsg, inverse, cx, cy, grid, site_xy


def test_water_mask_empty_line_and_invalid_polygon():
    epsg, inverse, cx, cy, grid, site_xy = _mask_grid()

    water_mask(
        [],
        epsg=epsg,
        site_xy=site_xy,
        grid=grid,
        radius_px=1,
    )

    p_left = inverse.transform(cx - 180.0, cy)
    p_right = inverse.transform(cx + 180.0, cy)
    line_feature = SimpleNamespace(coords=[p_left, p_right])
    water_mask(
        [line_feature],
        epsg=epsg,
        site_xy=site_xy,
        grid=grid,
        radius_px=2,
    )

    p0 = inverse.transform(cx - 100.0, cy - 100.0)
    p1 = inverse.transform(cx + 100.0, cy + 100.0)
    p2 = inverse.transform(cx - 100.0, cy + 100.0)
    p3 = inverse.transform(cx + 100.0, cy - 100.0)
    polygon_feature = SimpleNamespace(coords=[p0, p1, p2, p3, p0])
    water_mask(
        [polygon_feature],
        epsg=epsg,
        site_xy=site_xy,
        grid=grid,
        radius_px=0,
    )


def test_sector_water_share_wraparound_and_ring_filter():
    bearings = list(np.arange(24, dtype=float) * 15.0)
    dists = [3000.0] * 24
    valid = [True] * 24
    mask_values = [False] * 24

    mask_values[0] = True
    mask_values[23] = True

    bearings.extend([0.0, 345.0, 180.0])
    dists.extend([1000.0, 9000.0, 3000.0])
    valid.extend([True, True, False])
    mask_values.extend([True, True, True])

    mask = np.asarray(mask_values, dtype=bool)
    frame = SimpleNamespace(
        bearing=np.asarray(bearings, dtype=float),
        dist=np.asarray(dists, dtype=float),
        valid=np.asarray(valid, dtype=bool),
    )
    sector_water_share(mask, frame, ring_km=(2.0, 8.0))
