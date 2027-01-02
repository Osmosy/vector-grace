from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import cli, geo, pack, sea, terrain
from geosite.dem import DemGrid
from geosite.water import WaterMetrics
from geosite.water_pack import to_objects


def test_sea_detection_edges():
    # OSM-полигон без подтверждения берегом/снимком
    sea.detect(
        water=[{
            "kind": "sea",
            "name": "Test Bay",
            "nearest_m": 500.0,
            "area_m2": 1_000_000.0,
            "tags": {"natural": "bay"},
        }],
        coast_m=None,
    )

    # Приливная вода: берег известен только в расширенном круге 15 км
    sea.detect(
        water=[{
            "kind": "river",
            "name": "Tidal Test",
            "nearest_m": 400.0,
            "tidal": True,
        }],
        coast_m=None,
        coast_wide_m=12000.0,
    )

    # Ни OSM, ни снимка
    sea.detect(water=[], coast_m=None)

    # lagoon + bay: проверить старшинство видов
    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Test Lagoon",
                "nearest_m": 500.0,
                "tags": {"water": "lagoon"},
            },
            {
                "kind": "sea",
                "name": "Test Bay Two",
                "nearest_m": 600.0,
                "tags": {"natural": "bay"},
            },
        ],
        coast_m=None,
        wc_share=0.5,
    )

    # estuary
    sea.detect(
        water=[{
            "kind": "sea",
            "name": "Test Estuary",
            "nearest_m": 500.0,
            "tags": {"water": "estuary"},
        }],
        coast_m=None,
        wc_share=0.5,
    )


def test_payload_polygon_edges():
    lagoon_payload = {
        "elements": [{
            "type": "way",
            "id": 10,
            "center": {"lat": 51.5, "lon": -0.1},
            "tags": {"water": "lagoon", "name": "Test Lagoon"},
        }]
    }
    sea.payload_polygons(lagoon_payload, 51.5138, -0.0984, 8.0)

    node_payload = {
        "elements": [{
            "type": "node",
            "id": 11,
            "lat": 51.51,
            "lon": -0.1,
            "tags": {"place": "ocean", "name": "Test Ocean"},
        }]
    }
    sea.payload_polygons(node_payload, 51.5138, -0.0984, 8.0)


def test_pack_helpers_edges():
    pack._prune({
        "sea": {"present": None, "confidence": "low", "note": "unknown"},
        "water_mouth": {
            "width_m": None,
            "width_capped": True,
            "closure_reason": "flat_valley",
        },
    })

    pack._strip_area_fields({
        "geom": "area",
        "length_2km_m": 123.4,
        "same_mountain_reason": "short",
        "in_mountain": "子",
        "out_mountain": "午",
    })

    metric = WaterMetrics(
        id="osm-zero-river",
        name="Zero River",
        kind="river",
        order=None,
        nearest_m=0.0,
        in_mountain="坤",
        out_mountain="辰",
        bend="outer",
        bend_kind="bend",
        curvature_radius_m=2000.0,
        straight_at_site=False,
        confluences=[],
        water_mouth={
            "mountain": "乙",
            "closure_index": 0.01,
            "closure_reason": None,
            "closure_confidence": "low",
            "enclosure": 0.01,
            "width_m": 4850.0,
            "left_hill_m": 5.7,
            "right_hill_m": 44.5,
            "width_capped": True,
            "capped_sides": 1,
            "_x": 0.0,
            "_y": 0.0,
        },
        outflow_visible=True,
        flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end",
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        flow_agree=True,
        flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason=None,
        tidal=True,
        tidal_source="osm_tag",
        source="osm",
        loop=None,
        between_branches=False,
        crossings_2km=2,
        crossing_angle_deg=90.0,
    )
    objects = to_objects([metric])
    pack.trim_water(objects)


def test_model_facing_empty_edges():
    sectors = []
    for mountain in geo.MOUNTAINS:
        sectors.append({
            "mountain": mountain,
            "rings": [
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None, "void_share": 1.0},
            ],
        })
    cli._model_facing({"sectors": sectors})


def test_build_pack_unknown_sea(tmp_path):
    epsg = 32630
    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{epsg}", res)
    frame = terrain.polar_frame(g, 5000, 5000)
    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": [
            {"mountain": s.name, "rings": s.rings}
            for s in terrain.mountain_sectors(g, frame, 0.0)
        ],
        "grid_macro": g,
        "x0": 5000,
        "y0": 5000,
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
        "sea": {
            "present": None,
            "confidence": "low",
            "note": "unknown",
        },
    }
    pack.build_pack(
        query={
            "input": "test",
            "kind": "point",
            "resolved_by": "test",
            "alternatives": [],
        },
        site={
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 0.0,
            "precision": "point",
            "utm_epsg": epsg,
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
        warnings=["test"],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path,
    )
