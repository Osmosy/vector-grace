"""Дополнительные входы для проверки обещаний geosite (без assert)."""

from __future__ import annotations


def test_sea_wide_coast_corroborates_bay_and_tidal():
    from geosite import sea

    bay = {
        "kind": "sea",
        "name": "Wide Bay",
        "nearest_m": 500.0,
        "area_m2": 1.0e7,
        "nearest_mountain": "庚",
        "tags": {"natural": "bay"},
    }
    sea.detect(
        water=[bay],
        radius_km=8.0,
        coast_m=None,
        coast_wide_m=12000.0,
        wc_share=None,
        gsw_share=None,
        sea_polygons=None,
        osm_water_share=None,
    )

    tidal_river = {
        "kind": "river",
        "name": "Tidal River",
        "nearest_m": 400.0,
        "tidal": True,
    }
    sea.detect(
        water=[tidal_river],
        radius_km=8.0,
        coast_m=None,
        coast_wide_m=12000.0,
        wc_share=None,
        gsw_share=None,
        sea_polygons=None,
        osm_water_share=None,
    )


def test_prune_keeps_unknown_sea_present():
    from geosite import pack

    pack._prune(
        {
            "_probe_prune_sea": True,
            "sea": {"present": None, "confidence": "low"},
        }
    )


def test_trim_water_single_river_distances():
    from geosite import pack
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects

    def river(distance: float):
        metric = WaterMetrics(
            id=f"probe-{distance}",
            name=f"probe-{distance}",
            kind="river",
            order=None,
            nearest_m=float(distance),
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
            flow_rule=2,
            flow_confidence="medium",
            flow_agree=True,
            flow_ways_share=0.5,
            dem_slope_m_per_km=-0.1,
            dem_slope_snr=1.0,
            dem_reason=None,
            tidal=False,
            tidal_source=None,
            source="osm",
            loop=None,
            between_branches=False,
            crossings_2km=2,
            crossing_angle_deg=90.0,
        )
        return to_objects([metric])[0]

    for distance in (0.0, 500.0, 3001.0):
        pack.trim_water([river(distance)])


def test_model_facing_without_measured_relief():
    from geosite import cli, geo

    sectors = [
        {
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": None, "void_share": 1.0},
            ],
        }
        for name in geo.MOUNTAINS
    ]
    cli._model_facing({"sectors": sectors})


def test_build_pack_with_near_ring_dtm_and_long_vein(tmp_path):
    import numpy as np
    from affine import Affine

    from geosite import pack, terrain
    from geosite.dem import DemGrid

    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    grid = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(grid, 5000.0, 5000.0)

    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": [
            {"mountain": s.name, "rings": s.rings}
            for s in terrain.mountain_sectors(grid, frame, 0.0)
        ],
        "grid_macro": grid,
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
            "length_km": 20.0,
            "drop_m": 50.0,
            "bends": 2,
            "saddles": 1,
            "alive": True,
        },
        "dtm_info": {
            "source": "gedtm30",
            "name": "synthetic near DTM",
            "resolution_m": 30.0,
            "vertical_datum": "EGM2008",
            "scope": "near_ring",
        },
    }

    pack.build_pack(
        query={
            "input": "probe",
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
        warnings=["probe"],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path / "near-dtm-pack",
    )
