"""Свои входы для проферов: функции только вызывают код, без assert."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import validate as V
from geosite.water import (Feature, _detect_loop, _one_entry_per_name, _water_mouth,
                           clip_near, find_confluences, loop_confidence,
                           measure_feature, merge_by_name)


def _feat(name, coords, kind="river", tags=None, osm_id=1, geom="line"):
    closed = len(coords) > 3 and coords[0] == coords[-1]
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, closed, geom)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _metrics(name, n, *, nearest=100.0, hidden=None, geom="line"):
    from geosite.water import WaterMetrics
    out = []
    for i in range(n):
        out.append(WaterMetrics(
            id=f"osm-{name}-{i}", name=name, kind="river", order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=[],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm", hidden_share=hidden, geom=geom,
            coords=[(0.0, 51.5), (0.001, 51.5)]))
    return out


def test_scenario_merge_alias():
    a = _feat("River Zed", [(0.00, 51.50), (0.001, 51.50)], osm_id=1)
    b = _feat("The Zed", [(0.0011, 51.50), (0.002, 51.50)], osm_id=2)
    merge_by_name([a, b])


def test_scenario_merge_diff_names():
    a = _feat("AlphaQ", [(0.00, 51.50), (0.001, 51.50)], osm_id=1)
    b = _feat("BetaQ", [(0.0011, 51.50), (0.002, 51.50)], osm_id=2)
    merge_by_name([a, b])


def test_scenario_merge_uids():
    a = _feat("FarQ", [(0.00, 51.50), (0.001, 51.50)], osm_id=1)
    b = _feat("FarQ", [(0.05, 51.50), (0.051, 51.50)], osm_id=2)
    merge_by_name([a, b])


def test_scenario_merge_tags():
    near_tidal = _feat("TagQ", [(0.00, 51.50), (0.001, 51.50)],
                       tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    far_dry = _feat("TagQ", [(0.0011, 51.50), (0.002, 51.50)],
                    tags={"waterway": "river", "tidal": "no"}, osm_id=2)
    merge_by_name([near_tidal, far_dry], near=(51.50, 0.00))
    open_part = _feat("ComQ", [(0.00, 51.50), (0.001, 51.50)],
                      tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    culvert = _feat("ComQ", [(0.0011, 51.50), (0.002, 51.50)],
                    tags={"waterway": "river", "tidal": "yes", "tunnel": "culvert"}, osm_id=4)
    merge_by_name([open_part, culvert])


def test_scenario_loop_confidence():
    # по границам всех трёх зон уверенности: low / medium / high
    loop_confidence(3.05, 185.0, 0.06)      # worst ~1.7% -> low
    loop_confidence(3.6, 200.0, 0.07)       # worst ~13% -> medium
    loop_confidence(6.0, 270.0, 0.20)       # worst 50% -> high
    loop_confidence(4.0, 190.0, 0.06)       # worst ~5.6% -> low
    loop_confidence(9.0, 350.0, 0.40)       # worst ~94% -> high


def test_scenario_loop_shapes():
    # кольцо с перешейком: полный оборот, короткий разрыв — это петля по правилу
    # (замкнутая окружность без перешейка петлёй не считается: ratio = дуга/хорда < 3)
    radius, neck, step = 1200.0, 250.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius * math.sin(a), radius * (1 - math.cos(a))))
        angle += step
    pts.append((neck / 2, -neck / 2))
    _detect_loop(np.array(pts))
    # прямая
    _detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)], dtype=float))
    # пологая волна
    x = np.linspace(0, 20000, 400)
    _detect_loop(np.column_stack([x - 10000, 300 * np.sin(x / 2000)]))


def test_scenario_mouth():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    v = (100.0 + np.abs(xx) * math.tan(math.radians(30.0))).astype("float32")
    g = DemGrid(v, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    _water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    _water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_clip():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    clip_near(pts, 12000.0)


def test_scenario_confluences():
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    a = _feat("ConfA", [(-0.005, 51.50), (0.005, 51.50)], osm_id=11)
    b = _feat("ConfB", [(0.0, 51.495), (0.0, 51.505)], osm_id=22)
    find_confluences([a, b], site_xy=site, epsg=epsg)
    # контур водоёма поверх линии: слияния быть не должно
    ring = [(0.0, 51.499), (0.004, 51.499), (0.004, 51.501), (0.0, 51.501), (0.0, 51.499)]
    area = _feat("PondQ", ring, kind="lake", tags={"natural": "water"}, osm_id=33, geom="area")
    c = _feat("ConfC", [(-0.005, 51.50), (0.005, 51.50)], osm_id=44)
    find_confluences([area, c], site_xy=site, epsg=epsg)


def test_scenario_measure_culvert():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    covered = _feat("CulvQ", [(0.0, 51.50), (0.001, 51.50)],
                    tags={"tunnel": "culvert"}, osm_id=1)
    open_part = _feat("CulvQ", [(0.0011, 51.50), (0.002, 51.50)], osm_id=2)
    merged = merge_by_name([covered, open_part])
    measure_feature(merged[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)
    visible = _feat("VisQ", [(0.0, 51.50), (0.002, 51.50)], osm_id=3)
    m = merge_by_name([visible])
    measure_feature(m[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)


def test_scenario_measure_area():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    ring = [(0.0, 51.499), (0.004, 51.499), (0.004, 51.501), (0.0, 51.501), (0.0, 51.499)]
    area = _feat("PondQ", ring, kind="lake", tags={"natural": "water"}, osm_id=9, geom="area")
    merged = merge_by_name([area])
    measure_feature(merged[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)


def test_scenario_measure_off_circle():
    """Русло проходит в ~3 км от участка: в круге 2 км его нет вовсе (вне круга выборки).

    Линия короткая и касательная, поэтому концы падают в одну гору, но длины русла
    внутри круга 2 км — ноль метров.
    """
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    lat_n = 51.50 + 3000.0 / 111320.0          # ~3 км к северу
    far = _feat("FarLineQ", [(-0.005, lat_n), (0.005, lat_n)], osm_id=7)
    merged = merge_by_name([far])
    measure_feature(merged[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)


def test_scenario_one_entry():
    _one_entry_per_name(_metrics("GrpQ", 3, hidden=0.1) + _metrics("GrpQ", 2, hidden=0.9))


def test_scenario_validate_i07a():
    def base():
        return {
            "schema": "site_pack/1",
            "query": {"input": "t", "kind": "point", "resolved_by": "test"},
            "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point",
                     "utm_epsg": 32630},
            "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                            "sitting_mountain": "子", "source": "model",
                            "confidence": "low", "near_boundary": False},
            "chart_year": {"value": 2026, "source": "current_year"},
            "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                         "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                    "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                    "hill_share": 0.2, "water_share": None, "peaks": []}]}],
            "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                             "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                             "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                             "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                             "left_vs_right": 1.0},
            "water": [{"id": "osm-A-river", "name": "A", "kind": "river",
                       "nearest_m": 500.0, "in_mountain": "坤", "out_mountain": "坤",
                       "bend": "outer", "crossings_2km": 2, "crossing_angle_deg": 90.0,
                       "length_2km_m": 800.0, "visible": True, "geom": "line",
                       "loop": None, "confluences": [],
                       "flow_chosen": "downstream_toward_end", "flow_rule": 1,
                       "flow_confidence": "high", "water_mouth": None}],
            "quality": {"dem": "test", "warnings": [], "notes": []},
            "algo": dict(V.CODE_VERSIONS),
            "attribution": [],
        }

    pack = base()
    V.validate(pack)
    pack["water"][0]["visible"] = False
    V.validate(pack)
