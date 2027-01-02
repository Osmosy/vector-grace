from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
from affine import Affine

from geosite import dem, pack as pack_mod, terrain
from geosite import validate as V
from geosite.dem import DemGrid


def _planar_grid():
    n = 51
    res = 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = (100.0 + 0.1 * yy).astype("float32")
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _spike_grid():
    n = 41
    res = 10.0
    z = np.zeros((n, n), dtype="float32")
    z[20, 20] = 1000.0
    z[5, 5] = np.nan
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _flat_grid():
    n = 101
    res = 100.0
    z = np.zeros((n, n), dtype="float32")
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _base_pack():
    return {
        "schema": "site_pack/2",
        "query": {"input": "probe", "kind": "point", "resolved_by": "test"},
        "site": {
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 30.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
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
            "back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "left_vs_right": 1.0,
        },
        "water": [
            {
                "id": "osm-probe-river",
                "name": "Probe",
                "kind": "river",
                "nearest_m": 500.0,
                "geom": "line",
                "visible": True,
                "hidden_share": None,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "length_2km_m": 800.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "probe", "warnings": [], "notes": []},
        "algo": {**V.CODE_VERSIONS, "pack": pack_mod.ALGO_VERSION},
        "attribution": [],
    }


def test_scenario_dem_functions():
    dem.gradient(_planar_grid())
    dem.smooth(_spike_grid(), 30.0)
    dem.tiles_for_bbox(50.2, 51.8, -0.9, 0.8)


def test_scenario_pack_functions(tmp_path):
    pack_mod._prune(
        {
            "probe_outer": {"only_none": None},
            "probe_list": [{"only_none": None}],
            "source": None,
            "dropped": None,
            "keep": 7,
        }
    )

    pack_mod._dump_pack(
        {
            "_probe": "dump",
            "schema": "probe",
            "keep": 1,
            "water": [
                {"id": "a", "nearest_m": 1.0},
                {"id": "b", "nested": {"x": 2}},
            ],
        }
    )

    pack_mod._attribution({"resolution_m": 10})
    pack_mod._attribution(None)

    pack_mod._strip_area_fields(
        {
            "id": "probe-area",
            "geom": "area",
            "in_mountain": "子",
            "loop": {"ratio": 4.0},
            "flow_chosen": "x",
            "length_2km_m": 800.0,
            "same_mountain_reason": "короткий кусок",
            "nearest_m": 12.0,
            "kind": "dock",
            "name": "Probe",
        }
    )
    pack_mod._strip_area_fields(
        {"id": "probe-line", "geom": "line", "in_mountain": "子"}
    )

    objects = [
        SimpleNamespace(
            id="probe-river-zero",
            kind="river",
            nearest_m=0.0,
            confluences=[],
            geom="line",
            name="Zero",
        ),
        SimpleNamespace(
            id="probe-river-far",
            kind="river",
            nearest_m=2500.0,
            confluences=[],
            geom="line",
            name="Far",
        ),
        SimpleNamespace(
            id="probe-lake-1500",
            kind="lake",
            nearest_m=1500.0,
            confluences=[],
            geom="area",
            name="Lake",
        ),
        SimpleNamespace(
            id="probe-dock-1800",
            kind="dock",
            nearest_m=1800.0,
            confluences=[],
            geom="area",
            name="Dock",
        ),
        SimpleNamespace(
            id="probe-far-conf",
            kind="river",
            nearest_m=4000.0,
            confluences=[{"with": "x"}],
            geom="line",
            name="Joined",
        ),
    ]
    pack_mod.trim_water(objects)

    g = _flat_grid()
    frame = terrain.polar_frame(g, 5000.0, 5000.0)
    sectors = [
        {"mountain": sector.name, "rings": sector.rings}
        for sector in terrain.mountain_sectors(g, frame, 0.0)
    ]
    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": sectors,
        "grid_macro": g,
        "x0": 5000.0,
        "y0": 5000.0,
        "point": {
            "slope_deg": 0.0,
            "aspect_deg": 0.0,
            "shape": "плоско / уступ",
            "elev_m": 0.0,
        },
        "four_spirits": {
            "back": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "right": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left_vs_right": 0.0,
        },
        "dragon_vein": {
            "to_peak": None,
            "length_km": 0.0,
            "drop_m": 0.0,
            "bends": 0,
            "saddles": 0,
            "alive": False,
        },
    }
    pack_mod.build_pack(
        query={
            "input": "тест",
            "kind": "point",
            "resolved_by": "test",
            "alternatives": [],
        },
        site={
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 0.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
        orientation={
            "facing_true_deg": 180.0,
            "declination_deg": None,
            "facing_mag_deg": None,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "user_compass",
            "confidence": "high",
            "near_boundary": False,
        },
        chart_year={"value": 2026, "source": "current_year"},
        measured=measured,
        warnings=["тест"],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path / "srtm-pack",
        dem_source="srtm",
        dem_label=dem.SRTM_LABEL,
    )


def test_scenario_validate_rules():
    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 5000.0,
        "ratio": 5.0,
        "turn_deg": 90.0,
        "area_k": 0.2,
    }
    V.validate(pack)

    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 5000.0,
        "ratio": 5.0,
        "turn_deg": 200.0,
        "area_k": 0.01,
    }
    V.validate(pack)

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["hidden_share"] = 0.1
    V.validate(pack)

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["hidden_share"] = 0.9
    V.validate(pack)

    pack = _base_pack()
    pack["algo"]["pack"] = "0.0.1"
    V.validate(pack)

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["hidden_share"] = 0.9
    water["same_mountain_reason"] = "короткий кусок"
    V.warnings(copy.deepcopy(pack))

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["same_mountain_reason"] = "короткий кусок"
    V.warnings(copy.deepcopy(pack))
