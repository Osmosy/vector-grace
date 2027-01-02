"""Свои входы для проберов: только вызовы кода, без assert."""

import math

import numpy as np
from pyproj import Transformer

from geosite import validate as V
from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics

EPSG = 32630
TR = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)


def feat(name, coords, kind="river", tags=None, oid=1):
    f = Feature(oid, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{oid}"
    return f


def seg(lon0, lon1, lat=51.5, n=5):
    return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]


def test_sc_merge_variants():
    a = feat("R", seg(-0.100, -0.099), oid=1)
    b = feat("R", seg(-0.0991, -0.098), oid=2)
    water.merge_by_name([a, b])                       # соседние: одна линия
    far = feat("R", seg(-0.050, -0.049), oid=3)
    water.merge_by_name([a, far])                     # далёкие: две линии
    water.merge_by_name([feat("AliasA", seg(-0.100, -0.099), oid=4),
                         feat("AliasB", seg(-0.0991, -0.098), oid=5)])   # разные имена
    water.merge_by_name([feat("River Probe", seg(-0.100, -0.099), oid=6),
                         feat("The Probe", seg(-0.0991, -0.098), oid=7)])  # псевдонимы


def test_sc_culvert_visibility():
    site = np.array(TR.transform(-0.100, 51.500))
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                        hidden_share=0.95, tags={"waterway": "river"})
    mixed = MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                       hidden_share=0.10, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=EPSG, grid=None)
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=EPSG, grid=None)


def test_sc_tidal_tag():
    f = feat("Т", seg(-0.100, -0.097), tags={"waterway": "river", "tidal": "yes"}, oid=8)
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    site = np.array(TR.transform(-0.100, 51.500))
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=EPSG, grid=None)


def test_sc_loop():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))


def _grid(z, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   f"EPSG:{EPSG}", res)


def test_sc_mouth():
    n = 141
    coords = (np.arange(n) + 0.5) * 50.0
    xx, yy = np.meshgrid(coords, coords)
    center = n * 50.0 / 2.0
    v = _grid(100.0 + np.abs(xx - center) * math.tan(math.radians(30.0)))
    flat = _grid(np.full((n, n), 100.0))
    half = _grid(100.0 + np.maximum(xx - center, 0.0) * math.tan(math.radians(10.0)))
    site = np.array([center, center])
    exit_pt = np.array([0.0, 0.0])
    flow_pt = np.array([0.0, -100.0])
    water._water_mouth(v, exit_pt, flow_pt, site)
    water._water_mouth(flat, exit_pt, flow_pt, site)
    water._water_mouth(half, exit_pt, flow_pt, site)


def test_sc_confluences():
    site = np.array(TR.transform(-0.0975, 51.50))
    main = feat("Main", seg(-0.100, -0.095), oid=11)
    trib = feat("Trib", [(-0.0975, 51.495), (-0.0975, 51.505)], oid=12)
    water.find_confluences([main, trib], site_xy=site, epsg=EPSG)
    river = feat("Cap", seg(-0.12, -0.06), oid=13)
    tribs = [feat(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)],
                  oid=20 + i) for i in range(8)]
    water.find_confluences([river] + tribs,
                           site_xy=np.array(TR.transform(-0.10, 51.50)), epsg=EPSG)


def test_sc_clip_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def _metric(name, nearest_m, coords):
    return WaterMetrics(
        id=f"osm-{name}", name=name, kind="river", order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_sc_one_entry():
    site = np.array(TR.transform(-0.100, 51.500))
    near = _metric("PROBE River", 100.0, [(-0.1005, 51.5), (-0.0995, 51.5)])
    far = _metric("PROBE River", 5000.0, [(-0.050, 51.5), (-0.020, 51.5)])
    water._one_entry_per_name([near, far], site_xy=site, epsg=EPSG, radius_m=8000.0)


def _base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                        "sitting_mountain": "子", "source": "model", "confidence": "low",
                        "near_boundary": False},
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
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_sc_validate_i07_exceptions():
    p = _base_pack()
    p["water"][0].update(in_mountain="坤", out_mountain="坤", visible=False,
                         crossings_2km=2, crossing_angle_deg=90.0, nearest_m=500.0)
    V.validate(p)

    p2 = _base_pack()
    p2["water"][0].update(in_mountain="坤", out_mountain="坤",
                          loop={"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 190.0, "area_k": 0.2},
                          crossings_2km=2, crossing_angle_deg=90.0, nearest_m=500.0)
    V.validate(p2)

    p3 = _base_pack()
    p3["water"][0].update(in_mountain="坤", out_mountain="坤", crossings_2km=0,
                          nearest_m=500.0)
    V.validate(p3)


def test_sc_validate_i07_partial_hidden_and_far():
    p = _base_pack()
    p["water"][0].update(in_mountain="坤", out_mountain="坤", visible=True,
                         hidden_share=0.5, crossings_2km=2, crossing_angle_deg=90.0,
                         nearest_m=500.0)
    V.validate(p)

    p2 = _base_pack()
    p2["water"][0].update(in_mountain="坤", out_mountain="坤", visible=True,
                          crossings_2km=2, crossing_angle_deg=90.0, nearest_m=5000.0)
    V.validate(p2)


def test_sc_validate_i05_area():
    p = _base_pack()
    p["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 1500.0, "ratio": 5.0,
                             "turn_deg": 200.0, "area_k": 0.01}
    V.validate(p)


def test_sc_validate_i10_pair_ok():
    p = _base_pack()
    p["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                    "closure_confidence": "low", "width_m": 100.0}
    V.validate(p)
