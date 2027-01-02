"""Сценарные вызовы для проверки требований (без assert — только вызовы)."""

from types import SimpleNamespace

import numpy as np

from geosite import validate as V
from geosite.water_pack import to_objects, water_mask, sector_water_share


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


def _water(pack, **over):
    w = dict(pack["water"][0])
    w.update(over)
    pack["water"] = [w]
    return pack


def test_clean_pack():
    V.validate(base_pack())


def test_each_code_fires():
    mutations = {
        "I-01": lambda p: p["sectors"][0].update(mountain="XX"),
        "I-02": lambda p: _water(p, nearest_m=-5.0),
        "I-03": lambda p: p["sectors"][0]["rings"][0].update(hill_share=1.4),
        "I-04": lambda p: _water(p, water_mouth={"mountain": "乙", "closure_index": 0.4,
                                                 "width_capped": True, "capped_sides": 2,
                                                 "width_m": 4000.0}),
        "I-05": lambda p: _water(p, loop={"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5}),
        "I-06": lambda p: _water(p, confluences=[
            {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
            {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"}]),
        "I-07": lambda p: _water(p, out_mountain="坤"),
        "I-08": lambda p: _water(p, flow_rule=None),
        "I-09": lambda p: p["site"].update(elev_m=12000.0),
        "I-10": lambda p: _water(p, flow_confidence="low"),
        "I-11": lambda p: p.update(algo={}),
        "I-12": lambda p: _water(p, water_mouth={"mountain": "乙", "closure_index": 0.0,
                                                 "width_capped": True, "capped_sides": 1,
                                                 "width_m": 4850.0}),
    }
    for code, mut in mutations.items():
        pack = base_pack()
        mut(pack)
        V.validate(pack)


def test_i04_gap_capped_sides_without_flag():
    """REQ-0001#C1: capped_sides=2, closure задан, флага width_capped нет."""
    pack = _water(base_pack(), water_mouth={"mountain": "乙", "closure_index": 0.4,
                                            "capped_sides": 2, "width_m": 3000.0,
                                            "left_hill_m": 5.0, "right_hill_m": 2.0})
    V.validate(pack)


def test_i05_loop_ratio_ok_but_site_outside():
    """REQ-0002#C1: ratio >= 3, но участок вне контура — по README это не петля."""
    pack = _water(base_pack(), loop={"gap_m": 300.0, "along_m": 2000.0,
                                     "ratio": 6.7, "site_inside": False})
    V.validate(pack)


def test_closure_index_equal_one():
    """REQ-0003#C1: closure_index = 1.0 вне допустимого диапазона [0,1)."""
    pack = _water(base_pack(), water_mouth={"mountain": "乙", "closure_index": 1.0,
                                            "width_m": 3000.0})
    V.validate(pack)


def _metrics(kind, with_mouth):
    return SimpleNamespace(
        id=f"osm-{kind}", name=kind.title(), kind=kind, order=None,
        in_mountain="坤", out_mountain="辰", nearest_m=500.0, bend="outer",
        straight_at_site=False, tidal=True, confluences=[],
        water_mouth=with_mouth, outflow_visible=True, curvature_radius_m=None,
        loop=None, between_branches=None, flow_ways_share=None,
        crossings_2km=2, crossing_angle_deg=90.0,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        source="osm",
        flow_chosen="downstream_toward_end", flow_rule=2, flow_confidence="medium",
    )


def test_to_objects_rich():
    """REQ-0004/0005/0006: перенос полей решения течения, врат и kind."""
    mouth = {"mountain": "乙", "closure_index": 0.4, "width_m": 3000.0,
             "left_hill_m": 5.0, "right_hill_m": 2.0,
             "width_capped": True, "capped_sides": 2,
             "closure_reason": "flat_valley", "closure_confidence": "low"}
    metrics = [_metrics("river", mouth),
               _metrics("culvert", None),
               _metrics("swamp", None)]
    to_objects(metrics)


def test_to_objects_documented_kinds():
    metrics = [_metrics(k, None) for k in ("river", "stream", "canal", "lake", "sea", "dock")]
    to_objects(metrics)


def _grid_and_features():
    from affine import Affine
    from geosite.water import to_utm

    coords = [[-0.0984, 51.5138], [-0.0974, 51.5138]]
    pts = to_utm(coords, 32630)
    transform = Affine(90.0, 0.0, pts[0][0] - 900.0, 0.0, -90.0, pts[0][1] + 900.0)
    grid = SimpleNamespace(data=np.zeros((20, 20), dtype="uint8"), transform=transform)
    return grid, coords


def test_water_mask_polygon_and_line():
    """REQ-0007#C2: полигон водоёма и линия водотока дают отмеченные пиксели."""
    grid, _ = _grid_and_features()
    # длинная линия водотока (~1.4 км) через растр
    line = [[-0.0984, 51.5138], [-0.0804, 51.5138]]
    # замкнутый полигон водоёма ~600 м
    poly = [[-0.0984, 51.5138], [-0.0934, 51.5138], [-0.0934, 51.5168],
            [-0.0984, 51.5168], [-0.0984, 51.5138]]
    feats = [SimpleNamespace(coords=line), SimpleNamespace(coords=poly)]
    water_mask(feats, epsg=32630, site_xy=np.array([0.0, 0.0]), grid=grid)


def test_water_mask_empty():
    """REQ-0007#C1: без объектов растр пуст."""
    grid, _ = _grid_and_features()
    water_mask([], epsg=32630, site_xy=np.array([0.0, 0.0]), grid=grid)


def _frame(n=40, res=90.0):
    yy, xx = np.mgrid[0:n, 0:n]
    dx = (xx - n / 2) * res
    dy = (n / 2 - yy) * res
    dist = np.hypot(dx, dy)
    bearing = (np.degrees(np.arctan2(dx, dy))) % 360.0
    valid = (dist >= 400.0) & (dist < 1600.0)
    return SimpleNamespace(dist=dist, bearing=bearing, valid=valid), dx, dy


def test_sector_share_blob_east():
    """REQ-0008: вода на востоке (гора 卯) и её отсутствие в остальных секторах."""
    frame, dx, dy = _frame()
    mask = np.zeros(dx.shape, dtype=bool)
    mask[(dx > 300) & (dx < 800) & (np.abs(dy) < 150)] = True
    sector_water_share(mask, frame, ring_km=(0.4, 1.6))


def test_sector_share_blob_north_wrap():
    """REQ-0008: вода около севера — сектор 子 через границу 352.5…7.5."""
    frame, dx, dy = _frame()
    mask = np.zeros(dx.shape, dtype=bool)
    mask[(dy > 300) & (dy < 800) & (np.abs(dx) < 150)] = True
    sector_water_share(mask, frame, ring_km=(0.4, 1.6))


def test_sector_share_no_water():
    frame, _, _ = _frame()
    mask = np.zeros((40, 40), dtype=bool)
    sector_water_share(mask, frame, ring_km=(0.4, 1.6))
