"""Свои входы: только вызывают код, без assert."""

import math

import numpy as np

from geosite import water, validate as V
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _grid(fn, n=281, res=50.0, x_min=0.0, y_max=None):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = x_min + (np.arange(n) + 0.5) * res
    if y_max is None:
        y_max = n * res
    ys = y_max - (np.arange(n) + 0.5) * res
    z = np.array([[fn(x, y) for x in xs] for y in ys], dtype="float32")
    return DemGrid(z, Affine(res, 0, x_min, 0, -res, y_max), "EPSG:32630", res)


def _site_xy(lon, lat, epsg=32630):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


# --- водные врата (REQ-0001..0003) ---

def test_scenario_mouth_steep_v():
    g = _grid(lambda x, y: 100.0 + abs(x) * math.tan(math.radians(30.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_ridge_rises_after_threshold():
    """Борт поднимается на 20 м, а дальше по профилю ещё выше — высота борта
    должна быть максимумом по профилю (REQ-0001 C2)."""
    def z(x, y):
        base = 100.0 + abs(x) * math.tan(math.radians(15.0))
        return base + max(0.0, (abs(x) - 400.0)) * 0.5
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat_plane():
    g = _grid(lambda x, y: 100.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_one_side_capped_steep_other():
    """Одна сторона — стена (enclosure >= 0.2), другая упирается в предел 3 км:
    уверенность обязана стать low (REQ-0003 C1)."""
    def z(x, y):
        if x >= 0:
            return 100.0 + x * 2.0
        return 100.0
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_grid_edge():
    """Выход воды у края сетки: часть профиля NaN — функция обязана вернуть что-то
    вразумительное или None, но не упасть."""
    g = _grid(lambda x, y: 100.0 + abs(x) * math.tan(math.radians(30.0)), n=60, res=50.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


# --- петля/изгиб (REQ-0004) ---

def _arc_coords(center_lon, center_lat, radius_m, a0, a1, n=400):
    """Дуга окружности радиуса radius_m (метры) в градусах lon/lat."""
    rlat = radius_m / 111_320.0
    rlon = radius_m / (111_320.0 * math.cos(math.radians(center_lat)))
    ang = np.linspace(a0, a1, n)
    return [(center_lon + rlon * math.cos(a), center_lat + rlat * math.sin(a)) for a in ang]


def test_scenario_feature_ring_island():
    """Полное кольцо радиусом 1 км, участок в центре: ratio >= 3, site_inside=True."""
    coords = _arc_coords(-0.004, 51.5, 1000.0, 0.0, 2 * math.pi, n=720)
    f = make("Ring", coords, osm_id=77)
    site = _site_xy(-0.004, 51.5)
    water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.004, epsg=32630, grid=None)


def test_scenario_feature_arc_ratio3_site_outside():
    """Дуга ~300° (ratio ~5), участок далеко снаружи контура:
    ratio >= 3, site_inside=False → bend_kind bend, loop null (REQ-0004 C2)."""
    coords = _arc_coords(-0.004, 51.5, 1000.0, 0.0, math.radians(300), n=500)
    f = make("Arc300", coords, osm_id=78)
    site = _site_xy(-0.004, 51.47)      # ~3.3 км южнее дуги — вне контура
    water.measure_feature(f, site_xy=site, lat=51.47, lon=-0.004, epsg=32630, grid=None)


def test_scenario_feature_arc_ratio2_site_outside():
    """Дуга ~230° (ratio ~2.2 < 3), участок снаружи:
    bend_kind bend, loop null (REQ-0004 C3)."""
    coords = _arc_coords(-0.004, 51.5, 1000.0, 0.0, math.radians(230), n=400)
    f = make("Arc230", coords, osm_id=79)
    site = _site_xy(-0.004, 51.47)
    water.measure_feature(f, site_xy=site, lat=51.47, lon=-0.004, epsg=32630, grid=None)


# --- направление течения (REQ-0006) ---

def test_scenario_flow_tidal_river_rule2():
    """Приливная река (тег tidal=yes) без direction: правило 2, medium."""
    coords = [(-0.010 + 0.0002 * i, 51.5) for i in range(40)]
    f = make("TidalR", coords, osm_id=81, tags={"tidal": "yes", "waterway": "river"})
    site = _site_xy(-0.005, 51.5)
    water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.005, epsg=32630, grid=None)


def test_scenario_flow_dem_conflict_rule4():
    """OSM рисует русло с запада на восток, рельеф поднимается к востоку:
    расхождение, snr велик → правило 4, low (REQ-0006 C2)."""
    from geosite.dem import DemGrid
    from affine import Affine
    lat, lon = 51.5, -3.0
    site = _site_xy(lon, lat)
    n, res = 400, 50.0
    x_min = site[0] - n * res / 2.0
    y_max = site[1] + n * res / 2.0
    xs = x_min + (np.arange(n) + 0.5) * res
    ys = y_max - (np.arange(n) + 0.5) * res
    z = np.array([[100.0 + 0.005 * (x - site[0]) for x in xs] for y in ys], dtype="float32")
    grid = DemGrid(z, Affine(res, 0, x_min, 0, -res, y_max), "EPSG:32630", res)
    coords = [(-3.02 + 0.0008 * i, 51.5) for i in range(50)]
    f = make("Uphill", coords, osm_id=82, tags={"waterway": "river"})
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=grid)


def test_scenario_flow_dem_agree_rule3():
    """OSM рисует русло с запада на восток, рельеф опускается к востоку:
    согласие, snr велик → правило 3, high."""
    from geosite.dem import DemGrid
    from affine import Affine
    lat, lon = 51.5, -3.0
    site = _site_xy(lon, lat)
    n, res = 400, 50.0
    x_min = site[0] - n * res / 2.0
    y_max = site[1] + n * res / 2.0
    xs = x_min + (np.arange(n) + 0.5) * res
    ys = y_max - (np.arange(n) + 0.5) * res
    z = np.array([[100.0 - 0.005 * (x - site[0]) for x in xs] for y in ys], dtype="float32")
    grid = DemGrid(z, Affine(res, 0, x_min, 0, -res, y_max), "EPSG:32630", res)
    coords = [(-3.02 + 0.0008 * i, 51.5) for i in range(50)]
    f = make("Downhill", coords, osm_id=83, tags={"waterway": "river"})
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=grid)


# --- вход/выход круга 2 км (REQ-0005) ---

def test_scenario_inout_circle_crossings():
    pts = np.array([[-5000.0, 0.0], [5000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_inout_diagonal():
    pts = np.array([[-6000.0, -6000.0], [6000.0, 6000.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


# --- приливность (REQ-0007) ---

def test_scenario_tidal_no_data_no_guess():
    coords = [(-0.10, 51.50), (-0.09, 51.50)]
    f = make("NoTagRiver", coords, osm_id=5, tags={})
    site = _site_xy(-0.095, 51.5)
    water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.095, epsg=32630, grid=None)


def test_scenario_tidal_mixed_tags_nearest_piece():
    """Куски одной реки: дальний tidal=yes, ближний tidal=no → берётся ближний."""
    far = make("R", [(-0.20, 51.50), (-0.19, 51.50)], osm_id=6, tags={"tidal": "yes"})
    near = make("R", [(-0.095, 51.50), (-0.09, 51.50)], osm_id=7, tags={"tidal": "no"})
    class M:
        tidal = None
        tidal_source = None
        name = "R"
    water._resolve_tidal_by_tags([M()], [far, near], epsg=32630, site_xy=np.zeros(2))


# --- склейка (REQ-0009) ---

def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_anonymous_contiguous():
    a = make(None, [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make(None, [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


# --- слияния (REQ-0008) ---

def test_scenario_confluences_shared_node():
    """Две линии встречаются концами в общем узле (Y-образно), пересечения нет:
    общий узел обязан дать слияние (REQ-0008 C2)."""
    a = make("Main", [(-0.100, 51.500), (-0.0975, 51.500)], osm_id=1)
    b = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    site = _site_xy(-0.0975, 51.50)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluences_many_tribs():
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    site = _site_xy(-0.10, 51.50)
    water.find_confluences([river] + tribs, site_xy=site, epsg=32630)


# --- валидатор (REQ-0011/0012) ---

def _base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "т", "kind": "point", "resolved_by": "t"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [],
        "four_spirits": {},
        "water": [],
        "quality": {"dem": "t", "warnings": [], "notes": []},
        "algo": {"water": "4.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_scenario_validate_i12_flat_valley_hills_zero():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 2, "flow_confidence": "medium",
                      "water_mouth": {"mountain": "乙", "closure_index": None,
                                      "closure_reason": "flat_valley",
                                      "closure_confidence": "low", "enclosure": None,
                                      "width_m": 6000.0, "left_hill_m": 0.0, "right_hill_m": 0.0,
                                      "width_capped": True, "capped_sides": 2}}]
    V.validate(pack)


def test_scenario_validate_i12_zero_width_one_capped():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 2, "flow_confidence": "medium",
                      "water_mouth": {"mountain": "乙", "closure_index": 0.5,
                                      "closure_confidence": "low", "enclosure": 1.0,
                                      "width_m": 0.0, "left_hill_m": 0.0, "right_hill_m": 20.0,
                                      "width_capped": True, "capped_sides": 1}}]
    V.validate(pack)


def test_scenario_validate_i10_missing_mouth_confidence():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 2, "flow_confidence": "medium",
                      "water_mouth": {"mountain": "乙", "closure_index": 0.01,
                                      "width_m": 1000.0, "left_hill_m": 5.0, "right_hill_m": 5.0,
                                      "width_capped": False, "capped_sides": 0}}]
    V.validate(pack)


def test_scenario_validate_i10_low_flow_no_warning():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 4, "flow_confidence": "low", "water_mouth": None}]
    V.validate(pack)
