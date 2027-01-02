from __future__ import annotations

import gzip
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.warp import Resampling

from geosite import dem
from geosite import pack as pack_mod
from geosite import validate as validate_mod
from geosite.dem import DemGrid
from geosite.water import WaterMetrics
from geosite.water_pack import to_objects


def _base_pack(case: str) -> dict:
    return {
        "schema": "site_pack/2",
        "query": {"input": case, "kind": "point", "resolved_by": "probe"},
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
        "sectors": [{
            "mountain": "子",
            "from_deg": 352.5,
            "to_deg": 7.5,
            "rings": [{
                "r_km": [2.0, 8.0],
                "max_rel_elev_m": 10.0,
                "mean_rel_elev_m": 2.0,
                "horizon_deg": 0.5,
                "hill_share": 0.2,
                "water_share": None,
                "peaks": [],
            }],
        }],
        "four_spirits": {
            "back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "left_vs_right": 1.0,
        },
        "water": [{
            "id": "osm-A-river",
            "name": "A",
            "kind": "river",
            "geom": "line",
            "nearest_m": 500.0,
            "in_mountain": "坤",
            "out_mountain": "辰",
            "visible": True,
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
        }],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(validate_mod.CODE_VERSIONS),
        "attribution": [],
    }


def _water_metric(nearest_m: float):
    return WaterMetrics(
        id="osm-probe-river",
        name="Probe",
        kind="river",
        order=None,
        nearest_m=nearest_m,
        in_mountain="坤",
        out_mountain="辰",
        bend="outer",
        bend_kind="bend",
        curvature_radius_m=2000.0,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=True,
        flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end",
        flow_chosen="downstream_toward_end",
        flow_rule=1,
        flow_confidence="medium",
        flow_agree=True,
        flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason=None,
        tidal=False,
        tidal_source=None,
        source="osm",
        loop=None,
        between_branches=False,
        crossings_2km=2,
        crossing_angle_deg=90.0,
    )


def test_probe_validate_cases():
    p = _base_pack("probe_i07_hidden_low")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": True,
        "hidden_share": 0.1,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
    })
    validate_mod.validate(p)

    p = _base_pack("probe_i07_hidden_high")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": False,
        "hidden_share": 0.9,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
    })
    validate_mod.validate(p)

    p = _base_pack("probe_i07_old_no_angle")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": True,
        "crossings_2km": 2,
    })
    w.pop("length_2km_m", None)
    w.pop("crossing_angle_deg", None)
    validate_mod.validate(p)

    p = _base_pack("probe_i07_standard")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": True,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
    })
    validate_mod.validate(p)

    p = _base_pack("probe_i05_bad_turn")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 4000.0,
        "ratio": 4.0,
        "turn_deg": 90.0,
        "area_k": 1.0,
        "is_loop": True,
    }
    validate_mod.validate(p)

    p = _base_pack("probe_i05_bad_area")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 4000.0,
        "ratio": 4.0,
        "turn_deg": 270.0,
        "area_k": 0.01,
        "is_loop": True,
    }
    validate_mod.validate(p)

    p = _base_pack("probe_i05_good")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 4000.0,
        "ratio": 4.0,
        "turn_deg": 270.0,
        "area_k": 1.0,
        "is_loop": True,
    }
    validate_mod.validate(p)

    p = _base_pack("probe_i11_landcover_missing")
    p["land_cover"] = {
        "water": 0.10,
        "water_wc": 0.10,
        "built": 0.50,
        "tree": 0.20,
        "open": 0.20,
    }
    p["algo"].pop("landcover", None)
    validate_mod.validate(p)

    p = _base_pack("probe_i11_mismatch")
    p["algo"]["water"] = "0.0.0"
    validate_mod.validate(p)

    p = _base_pack("probe_i10_missing_confidence")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.01,
        "width_m": 100.0,
    }
    validate_mod.validate(p)


def test_probe_validate_warnings_cases():
    p = _base_pack("probe_warn_short")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "length_2km_m": 120.0,
        "crossing_angle_deg": 90.0,
        "same_mountain_reason": "короткий кусок",
    })
    validate_mod.warnings(p)

    p = _base_pack("probe_warn_outside")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "length_2km_m": 0.0,
        "same_mountain_reason": "вне круга выборки",
    })
    validate_mod.warnings(p)


def test_probe_pack_helpers():
    pack_mod._prune({
        "probe_marker": 1,
        "flow_dem_dir": None,
        "confidence": None,
        "foo": None,
        "empty_list": [],
        "empty_dict": {},
        "zero": 0,
        "false_value": False,
        "nested": {
            "water_share": None,
            "drop": None,
        },
    })

    pack_mod._strip_area_fields({
        "probe_marker": 1,
        "geom": "area",
        "name": "Basin",
        "nearest_m": 123.0,
        "in_mountain": "子",
        "confluences": [{"with": "x"}],
        "water_mouth": {"closure_index": 0.1},
    })

    pack_mod._dump_pack({
        "probe_marker": 1,
        "water": [{"id": "a", "x": 1}, {"id": "b", "x": 2}],
    })

    pack_mod._attribution(None)
    pack_mod._attribution({"tile": "probe"})

    pack_mod.trim_water(to_objects([_water_metric(0.0)]))


def test_probe_dem_helpers(tmp_path, monkeypatch):
    dem.tiles_for_bbox(51.2, 52.8, -0.2, 0.2)

    grid = DemGrid(
        np.full((20, 20), 100.0, dtype="float32"),
        Affine(100.0, 0.0, 0.0, 0.0, -100.0, 2000.0),
        "EPSG:32630",
        100.0,
    )
    dem.smooth(grid, 311.0)

    tile0 = tmp_path / "N00E000.hgt.gz"
    tile1 = tmp_path / "N00E001.hgt.gz"
    with gzip.open(tile0, "wb") as fh:
        fh.write(np.zeros((4, 4), dtype=">i2").tobytes())
    with gzip.open(tile1, "wb") as fh:
        fh.write(np.full((4, 4), 1000, dtype=">i2").tobytes())

    paths = {(0, 0): tile0, (0, 1): tile1}

    def fake_ensure_srtm_tile(lat_floor, lon_floor, **kwargs):
        return paths[(int(lat_floor), int(lon_floor))]

    monkeypatch.setattr(dem, "ensure_srtm_tile", fake_ensure_srtm_tile)
    dem._load_srtm(
        0.5,
        0.95,
        22.0,
        epsg=32631,
        resolution_m=1000.0,
        resampling=Resampling.nearest,
    )
