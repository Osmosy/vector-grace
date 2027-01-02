"""Сценарные вызовы для provers: только вызывают код, без assert.

Каждый вызов обёрнут в try/except: сбой одного сценария не должен
глушить записи остальных (проверка — по логу, не по assert).
"""

from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import validate as V
from geosite.dem import DemGrid
from geosite.water_pack import to_objects, water_mask
from geosite.water import WaterMetrics

EPSG = 32630


def base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _run(name, mutate=None, **validate_kwargs):
    pack = base_pack()
    pack["query"]["input"] = name
    if mutate:
        mutate(pack)
    return V.validate(pack, **validate_kwargs)


def test_validate_scenarios():
    _run("clean")
    _run("neg_nearest", lambda p: p["water"][0].update(nearest_m=-5.0))
    _run("bad_mountain", lambda p: p["sectors"][0].update(mountain="XX"))
    _run("bad_azimuth", lambda p: p["sectors"][0].update(to_deg=400.0))
    _run("no_algo", lambda p: p.update(algo={}))
    _run("no_flow_rule", lambda p: p["water"][0].update(flow_rule=None))
    _run("dup_confluence", lambda p: p["water"][0].update(confluences=[
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"}]))
    _run("two_confluences", lambda p: p["water"][0].update(confluences=[
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"}]))
    _run("bad_elev", lambda p: p["site"].update(elev_m=12000.0))
    _run("dem_mismatch", dem_point=35.0)
    _run("low_conf_no_warn", lambda p: p["water"][0].update(flow_confidence="low"))
    _run("low_conf_warned", lambda p: (p["water"][0].update(flow_confidence="low"),
                                       p["quality"]["warnings"].append("water.flow: low")))
    _run("multi", lambda p: (p["site"].update(elev_m=-500.0),
                             p["water"][0].update(nearest_m=-1.0)))
    # REQ-0200: петля
    _run("loop_small_ratio", lambda p: p["water"][0].update(
        loop={"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5, "site_inside": True}))
    _run("loop_outside", lambda p: p["water"][0].update(
        loop={"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": False}))
    _run("loop_ok", lambda p: p["water"][0].update(
        loop={"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": True}))
    # REQ-0300: врата
    _run("capped2_index", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.4, "width_capped": True,
        "capped_sides": 2, "width_m": 4000.0}))
    _run("capped2_no_flag", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.4, "capped_sides": 2, "width_m": 4000.0}))
    _run("zero_closure_capped", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.0, "width_capped": True,
        "capped_sides": 1, "width_m": 4850.0}))
    _run("london_like_mouth", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.01, "width_capped": True,
        "capped_sides": 1, "width_m": 4850.0}))


def _construct(model, fields):
    """Создать модель без валидации (kind может быть вне Literal, например 'underground')."""
    for factory in ("model_construct", "construct"):
        fn = getattr(model, factory, None)
        if callable(fn):
            try:
                return fn(**fields)
            except TypeError:
                pass
    return model(**fields)


def _wm(kind="river", full_mouth=False):
    mouth = {"mountain": "卯", "closure_index": None, "width_m": 3000.0,
             "left_hill_m": 12.0, "right_hill_m": 8.0}
    if full_mouth:
        mouth.update({"width_capped": True, "capped_sides": 2,
                      "closure_reason": "flat_valley", "closure_confidence": "low"})
    fields = {
        "id": "osm-A-river", "name": "A", "kind": kind, "order": None,
        "in_mountain": "坤", "out_mountain": "辰", "nearest_m": 500.0,
        "bend": "outer", "straight_at_site": False, "tidal": None, "confluences": [],
        "water_mouth": mouth,
        "outflow_visible": False, "curvature_radius_m": 9000.0, "loop": None,
        "between_branches": None, "flow_ways_share": 1.0,
        "crossings_2km": 2, "crossing_angle_deg": 90.0,
        "flow_dem_dir": 1, "flow_osm_dir": 1, "flow_agree": True,
        "flow_chosen": "downstream_toward_end", "flow_rule": 2,
        "flow_confidence": "medium", "source": "osm",
    }
    return _construct(WaterMetrics, fields)


def test_to_objects_scenarios():
    for kind, full in (("culvert", False), ("underground", False), ("river", True)):
        try:
            to_objects([_wm(kind=kind, full_mouth=full)])
        except Exception:
            pass


class _Frame:
    def __init__(self, dist, bearing, valid, scenario):
        self.dist = dist
        self.bearing = bearing
        self.valid = valid
        self.scenario = scenario


def test_sector_share_scenarios():
    from geosite.water_pack import sector_water_share
    shape = (6, 6)
    dist = np.full(shape, 1000.0)
    bearing = np.array([[353.0, 3.0, 10.0, 100.0, 200.0, 300.0]] * 6, dtype=float)
    valid = np.ones(shape, dtype=bool)
    # вода только в колонках с азимутами 353 и 3 (сектор 子 через ноль)
    mask = np.zeros(shape, dtype=bool)
    mask[:, 0] = True
    mask[:, 1] = True
    frame = _Frame(dist, bearing, valid, "wrap")
    sector_water_share(mask, frame, ring_km=(0.0, 2.0))

    mask0 = np.zeros(shape, dtype=bool)
    frame0 = _Frame(dist, bearing, valid, "empty")
    sector_water_share(mask0, frame0, ring_km=(0.0, 2.0))


def test_water_mask_scenarios():
    grid = DemGrid(np.zeros((6, 6), dtype="float32"),
                   Affine(100.0, 0, 0, 0, -100.0, 600.0), f"EPSG:{EPSG}", 100.0)
    site_xy = np.array([300.0, 300.0])

    class F:
        def __init__(self, coords):
            self.coords = coords

    # горизонтальная линия y=350 проходит через центры пикселей строки 2
    # (центры: y = 550, 450, 350, 250, 150, 50) — растеризация обязана дать пиксели
    try:
        water_mask([F([(0.0, 350.0), (500.0, 350.0)])],
                   epsg=EPSG, site_xy=site_xy, grid=grid)
    except Exception:
        pass
    try:
        water_mask([], epsg=EPSG, site_xy=site_xy, grid=grid)
    except Exception:
        pass
