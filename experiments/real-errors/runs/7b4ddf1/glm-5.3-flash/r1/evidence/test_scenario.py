"""Свои входы: только вызывают код, без assert. Дают провeрам материал для записей."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, geom="line"):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False, geom)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_loop_shapes():
    """U-образная петля, кольцо с перешейком, пологая синусоида, прямая."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    u = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(u)

    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200 * np.cos(ang), 1200 * np.sin(ang)])
    ring = np.vstack([ring, [(125.0, -125.0)]])
    water._detect_loop(ring - np.array([0.0, 1200.0]))
    water._detect_loop(ring - np.array([0.0, -600.0]))

    x = np.linspace(0, 20000, 400)
    sine = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(sine)

    straight = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(straight)


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_cases():
    """V-долина 30°, пологая 10°, плоскость."""
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    g10 = _valley_grid(10.0)
    water._water_mouth(g10, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g10.data.shape[1] * 25.0, g10.data.shape[0] * 25.0]))
    res, n = 50.0, 141
    from affine import Affine
    from geosite.dem import DemGrid
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_validate_packs():
    """Чистый пакет и пакеты с нарушениями I-04/I-07/I-10/I-12."""
    from geosite import validate as V

    def base():
        return {
            "schema": "site_pack/1",
            "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
            "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point",
                     "utm_epsg": 32630},
            "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                            "sitting_mountain": "子", "source": "user_compass",
                            "confidence": "high", "near_boundary": False},
            "chart_year": {"value": 2026, "source": "current_year"},
            "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                         "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                    "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                    "hill_share": 0.2, "water_share": None, "peaks": []}]}],
            "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                             "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                             "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                             "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                             "dragon_vs_tiger": 1.0},
            "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                       "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                       "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                       "confluences": [], "flow_chosen": "downstream_toward_end",
                       "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
            "quality": {"dem": "test", "warnings": [], "notes": []},
            "algo": {"water": "7.0.0", "terrain": "2.0.0"},
            "attribution": [],
        }

    clean = base()
    V.validate(clean)

    same_mountain = base()
    same_mountain["water"][0]["out_mountain"] = same_mountain["water"][0]["in_mountain"]
    V.validate(same_mountain)

    hidden_same = base()
    hidden_same["water"][0]["out_mountain"] = hidden_same["water"][0]["in_mountain"]
    hidden_same["water"][0]["visible"] = False
    V.validate(hidden_same)

    loop_same = base()
    loop_same["water"][0]["out_mountain"] = loop_same["water"][0]["in_mountain"]
    loop_same["water"][0]["loop"] = {"ratio": 6.0, "turn_deg": 200.0, "area_k": 0.2}
    V.validate(loop_same)

    few_cross = base()
    few_cross["water"][0]["out_mountain"] = few_cross["water"][0]["in_mountain"]
    few_cross["water"][0]["crossings_2km"] = 1
    V.validate(few_cross)

    no_pair = base()
    del no_pair["water"][0]["flow_confidence"]
    V.validate(no_pair)

    low_conf = base()
    low_conf["water"][0]["flow_confidence"] = "low"
    V.validate(low_conf)

    low_conf_warned = base()
    low_conf_warned["water"][0]["flow_confidence"] = "low"
    low_conf_warned["quality"]["warnings"] = ["water.flow: low"]
    V.validate(low_conf_warned)

    capped_both = base()
    capped_both["water"][0]["water_mouth"] = {"closure_index": 0.4, "width_capped": True,
                                              "capped_sides": 2, "width_m": 4000.0,
                                              "closure_confidence": "low"}
    V.validate(capped_both)

    capped_null = base()
    capped_null["water"][0]["water_mouth"] = {"closure_index": None, "width_capped": True,
                                              "capped_sides": 2, "width_m": 6000.0,
                                              "closure_reason": "flat_valley",
                                              "closure_confidence": "low"}
    V.validate(capped_null)

    zero_capped = base()
    zero_capped["water"][0]["water_mouth"] = {"closure_index": 0.0, "width_capped": True,
                                              "capped_sides": 1, "width_m": 4850.0,
                                              "closure_confidence": "low"}
    V.validate(zero_capped)


def test_scenario_measure_feature_cases():
    """Труба целиком, река с короткой трубой, канал, приливная река, река без тегов."""
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(8)]
    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.95, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.10,
                             tags={"waterway": "river", "tunnel": "culvert"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    canal = water.MergedLine("osm-canal", "Canal", "canal", coords, 1, False,
                             tags={"waterway": "canal"})
    water.measure_feature(canal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    tidal = water.MergedLine("osm-tidal", "Tidal", "river", coords, 1, False,
                             tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    nontidal = water.MergedLine("osm-nontidal", "Nontidal", "river", coords, 1, False,
                                tags={"waterway": "river", "tidal": "no"})
    water.measure_feature(nontidal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    untagged_nameless = water.MergedLine("osm-plain", None, "river", coords, 1, False,
                                         tags={"waterway": "river"})
    water.measure_feature(untagged_nameless, site_xy=site, lat=51.500, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_confluences_and_dedupe():
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    main = make("Main", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.100, 51.494), (-0.100, 51.506)], osm_id=2)
    res = water.find_confluences([main, trib], site_xy=site, epsg=32630, radius_m=8000)
    for items in res.values():
        water._dedupe_confluences(items)

    # дубликаты на входе дедупликации
    water._dedupe_confluences([
        {"with": "B", "dist_m": 500.0, "mountain": "卯"},
        {"with": "B", "dist_m": 520.0, "mountain": "卯"},
        {"with": "C", "dist_m": 900.0, "mountain": "辰"},
    ])


def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
    diag = np.column_stack([np.arange(-20000.0, 20001.0, 500.0),
                            np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(diag, 9000.0)
    inside = np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0]])
    water.clip_near(inside, 12000.0)


def test_scenario_merge_hidden_share():
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=1)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=2)
    water.merge_by_name([covered, open_part])

    fully_open = make("Open River", [(-0.10, 51.50), (-0.098, 51.50)], osm_id=3)
    water.merge_by_name([fully_open])

    alias_a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=4)
    alias_b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], osm_id=5)
    water.merge_by_name([alias_a, alias_b])
