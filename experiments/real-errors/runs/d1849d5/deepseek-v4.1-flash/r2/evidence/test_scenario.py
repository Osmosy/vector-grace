from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
from affine import Affine

from geosite import validate as V
from geosite import water_pack as WP


def _base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "PROBE-CLEAN", "kind": "point", "resolved_by": "probe"},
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
        "quality": {"dem": "probe", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _pack(case):
    pack = copy.deepcopy(_base_pack())
    pack["query"]["input"] = case
    return pack


def test_probe_validation_cases():
    V.validate(pack=_pack("PROBE-CLEAN"))

    p = _pack("PROBE-I01-MOUNTAIN")
    p["sectors"][0]["mountain"] = "XX"
    V.validate(pack=p)

    p = _pack("PROBE-I01-AZIMUTH")
    p["sectors"][0]["to_deg"] = 400.0
    V.validate(pack=p)

    p = _pack("PROBE-I02-NEG")
    p["water"][0]["nearest_m"] = -5.0
    V.validate(pack=p)

    p = _pack("PROBE-I02-FAR")
    p["water"][0]["nearest_m"] = 30_000.0
    V.validate(pack=p)

    p = _pack("PROBE-I03-SHARE")
    p["sectors"][0]["rings"][0]["hill_share"] = 1.4
    V.validate(pack=p)

    p = _pack("PROBE-I03-CLOSURE-ONE")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 1.0,
        "width_capped": False,
        "capped_sides": 0,
        "width_m": 1000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I04-CAPPED")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "width_capped": True,
        "capped_sides": 2,
        "width_m": 4000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I04-NOFLAG")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "capped_sides": 2,
        "width_m": 6000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I05-NORATIO")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 1500.0,
        "site_inside": False,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I05-SMALL")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 1500.0,
        "ratio": 1.5,
        "site_inside": False,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I05-OUTSIDE")
    p["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "site_inside": False,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I06-DUP")
    p["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"},
    ]
    V.validate(pack=p)

    p = _pack("PROBE-I07-SAME")
    p["water"][0]["out_mountain"] = p["water"][0]["in_mountain"]
    V.validate(pack=p)

    p = _pack("PROBE-I08-NORULE")
    p["water"][0]["flow_rule"] = None
    V.validate(pack=p)

    p = _pack("PROBE-I09-RANGE")
    p["site"]["elev_m"] = 12_000.0
    V.validate(pack=p)

    V.validate(pack=_pack("PROBE-I09-DEM"), dem_point=35.0)

    p = _pack("PROBE-I10-LOW")
    p["water"][0]["flow_confidence"] = "low"
    p["quality"]["warnings"] = []
    V.validate(pack=p)

    p = _pack("PROBE-I11-NOALGO")
    p["algo"] = {}
    V.validate(pack=p)

    p = _pack("PROBE-I12-ZERO")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.0,
        "width_capped": True,
        "capped_sides": 1,
        "width_m": 4850.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-APPLY")
    p["water"][0]["nearest_m"] = -1.0
    violations = V.validate(pack=p)
    V.apply_to_pack(pack=p, violations=violations)


def _metric(case_id):
    return SimpleNamespace(
        id=case_id,
        name="Probe",
        kind="river",
        order=None,
        in_mountain="坤",
        out_mountain="辰",
        nearest_m=100.0,
        bend="bend",
        straight_at_site=False,
        tidal=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=True,
        curvature_radius_m=1000.0,
        loop=None,
        between_branches=None,
        flow_ways_share=0.5,
        crossings_2km=2,
        crossing_angle_deg=90.0,
        flow_dem_dir=120.0,
        flow_osm_dir=120.0,
        flow_agree=True,
        source="probe",
        flow_chosen="downstream_toward_end",
        flow_rule=1,
        flow_confidence="high",
        dem_slope_snr=0.39,
    )


def test_probe_to_objects_flow():
    WP.to_objects(metrics=[_metric("probe-flow")])


def test_probe_to_objects_mouth():
    metric = _metric("probe-mouth")
    metric.tidal = True
    metric.water_mouth = {
        "mountain": "乙",
        "closure_index": None,
        "width_m": 6000.0,
        "left_hill_m": 5.0,
        "right_hill_m": 5.0,
        "enclosure": 0.005,
        "width_capped": True,
        "capped_sides": 2,
        "closure_reason": "flat_valley",
        "closure_confidence": "low",
    }
    WP.to_objects(metrics=[metric])


def test_probe_water_mask_cases():
    grid = SimpleNamespace(
        data=np.zeros((12, 12), dtype="float32"),
        transform=Affine(1.0, 0.0, 0.0, 0.0, -1.0, 12.0),
    )
    site_xy = np.array([6.0, 6.0])
    poly = [(3.0, 3.0), (8.0, 3.0), (8.0, 8.0), (3.0, 8.0), (3.0, 3.0)]
    line = [(1.0, 6.0), (11.0, 6.0)]
    invalid = [(2.0, 2.0), (10.0, 10.0), (2.0, 10.0), (10.0, 2.0), (2.0, 2.0)]

    WP.water_mask(
        features=[SimpleNamespace(coords=poly, tag="poly")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=0,
    )
    WP.water_mask(
        features=[SimpleNamespace(coords=poly, tag="poly")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=1,
    )
    WP.water_mask(
        features=[SimpleNamespace(coords=line, tag="line")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=1,
    )
    WP.water_mask(
        features=[SimpleNamespace(coords=invalid, tag="invalid")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=0,
    )


def test_probe_sector_water_share():
    angles = [i * 15.0 for i in range(24)]
    dist = [1500.0] * 24 + [500.0, 1500.0, 1500.0]
    bearing = angles + [0.0, 0.0, 0.0]
    valid = [True] * 24 + [True, False, True]

    mask = np.zeros(27, dtype=bool)
    mask[0] = True
    mask[24] = True
    mask[25] = True
    mask[26] = False

    frame = SimpleNamespace(
        dist=np.array(dist, dtype=float),
        bearing=np.array(bearing, dtype=float),
        valid=np.array(valid, dtype=bool),
    )
    WP.sector_water_share(mask=mask, frame=frame, ring_km=(1.0, 2.0))
