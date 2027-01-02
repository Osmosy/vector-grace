<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 77156, "completion_tokens": 9101, "total_tokens": 86257, "prompt_tokens_details": {"cached_tokens": 71680}, "completion_tokens_details": {"reasoning_tokens": 3971}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0075223, "allowance": 0.0075223, "tokens": {"input": 5476, "output": 9101, "reasoning": 3971, "cache_read": 71680, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
# -*- coding: utf-8 -*-
"""Проверка требований документации к модулю воды (docs/calc/*.md, README)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def _line(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    return np.array(tr.transform(0.0, 51.0))


def _utm_points(pts_m):
    """Точки в метрах от участка -> координаты (lon, lat) вокруг (0, 51)."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = _site()
    lon0, lat0 = inv.transform(x0, y0)
    m_per_deg_lat = 111132.0
    m_per_deg_lon = m_per_deg_lat * math.cos(math.radians(51.0))
    return [(lon0 + x / m_per_deg_lon, lat0 + y / m_per_deg_lat) for x, y in pts_m]


# --- I-07b: причины совпадения входа и выхода (docs/calc/invariants.md) ---

def test_same_mountain_outside_ring_clears_fields():
    """I-07b: `вне круга выборки` — русла в круге 2 км нет вовсе; in/out горы, направление
    и уверенность не пишутся, причина записана в объекте."""
    # прямое русло на 3 км севернее: в круг 2 км не входит ни метром
    coords = _utm_points([(-200.0, 3000.0), (-100.0, 3000.0), (0.0, 3000.0),
                          (100.0, 3000.0), (200.0, 3000.0)])
    f = _line("R", coords, osm_id=101)
    m = water.measure_feature(f, site_xy=_site(), lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    # горы входа/выхода и направление не выдаются за измерение
    assert m.in_mountain is None
    assert m.out_mountain is None
    assert m.flow_chosen is None
    assert m.flow_confidence is None


def test_same_mountain_short_piece_keeps_fields_with_low_confidence():
    """I-07b: `короткий кусок` (0 < length_2km < 500) — поля остаются, но уверенность low."""
    # хорда у самой границы круга 2 км: внутри ~200 м русла, оба конца в горе 子
    coords = _utm_points([(-100.0, 1990.0), (0.0, 1990.0), (100.0, 1990.0)])
    f = _line("R", coords, osm_id=102)
    m = water.measure_feature(f, site_xy=_site(), lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.in_mountain == m.out_mountain
    assert m.flow_confidence == "low"
    assert m.flow_chosen is not None


def test_same_mountain_tangent_piece():
    """I-07b: `касательная` — длина ≥ 500 м, но угол между входом и выходом < 30°."""
    # хорда на 1980 м: внутри ~600 м русла, вход и выход расходятся менее чем на 30°
    coords = _utm_points([(-300.0, 1980.0), (-150.0, 1980.0), (0.0, 1980.0),
                          (150.0, 1980.0), (300.0, 1980.0)])
    f = _line("R", coords, osm_id=103)
    m = water.measure_feature(f, site_xy=_site(), lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "касательная"
    assert m.in_mountain == m.out_mountain
    assert m.flow_confidence == "low"


def test_same_mountain_long_piece_with_wide_angle_is_not_excused():
    """I-07a: длинный кусок с углом ≥ 30° не получает причины — совпадение гор было бы
    нарушением, а не объяснённым исключением."""
    # хорда через центр: вход и выход в противоположных горах, совпадения нет
    coords = _utm_points([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)])
    f = _line("R", coords, osm_id=104)
    m = water.measure_feature(f, site_xy=_site(), lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert m.in_mountain != m.out_mountain
    assert m.same_mountain_reason is None


# --- E-021: уверенность петли по превышению порогов ---

def test_loop_confidence_low_at_threshold():
    """E-021: петля ровно на порогах (ratio 3.05 при пороге 3) — уверенность low, не high."""
    margins, confidence = water.loop_confidence(3.05, 180.0, 0.05)
    assert confidence == "low"
    assert margins["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=1e-3)


def test_loop_confidence_high_with_margin():
    """E-021: петля с запасом ≥ 30 % по каждому порогу — уверенность high."""
    margins, confidence = water.loop_confidence(4.5, 270.0, 0.10)
    assert confidence == "high"
    assert min(margins.values()) >= 0.30


def test_loop_confidence_medium_in_between():
    """E-021: запас между 10 % и 30 % — уверенность medium."""
    _, confidence = water.loop_confidence(3.4, 200.0, 0.06)
    assert confidence == "medium"


# --- W1: водные врата, предел замера и высота борта ---

def _grid_from_fn(fn, n=141, res=50.0):
    """Сетка, у которой высота задана относительно центра (точки выхода воды)."""
    from affine import Affine
    from geosite.dem import DemGrid
    c = n * res / 2.0
    xs = (np.arange(n) + 0.5) * res - c
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_one_side_capped_width_is_found_plus_limit():
    """W1: при упоре одной стороны в предел ширина = найденная сторона + 3 км,
    width_capped: true, уверенность low (Лондон: 4850 = 1850 + 3000)."""
    # борт только на востоке (x > 0), запад плоский: восток найден на первом шаге (50 м)
    g = _grid_from_fn(lambda xx, yy: 100.0 + np.where(xx > 0, xx * math.tan(math.radians(30)), 0.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["width_m"] == pytest.approx(50.0 + 3000.0, abs=1.0)
    assert m["closure_confidence"] == "low"
    assert m["closure_index"] is not None


def test_mouth_hill_height_is_max_over_profile_not_at_crossing():
    """W1 п.3: высота борта — максимум превышения по всему профилю до конца замера,
    а не значение в точке, где борт пересёк порог 20 м."""
    # восток: подъём 25 м на первых 250 м (порог пройден), потом спад, дальше стена 60 м
    def relief(xx, yy):
        z = np.zeros_like(xx)
        east = xx > 0
        z[east & (xx <= 250)] = 25.0
        z[east & (xx > 250) & (xx <= 950)] = 0.0
        z[east & (xx > 950)] = 60.0
        return 100.0 + z
    g = _grid_from_fn(relief)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    hills = [round(m["left_hill_m"], 1), round(m["right_hill_m"], 1)]
    assert 60.0 in hills, hills
    # сторона с бордом нашлась на 50 м, упёршаяся сторона — 3 км
    assert m["capped_sides"] == 1
    assert m["width_m"] == pytest.approx(50.0 + 3000.0, abs=1.0)


def test_mouth_closure_confidence_low_when_enclosure_tiny():
    """W1 (П7): enclosure < 0.05 — уверенность принудительно low, даже без упора в предел."""
    # оба борта есть, но очень пологие: порог 20 м достигается только у самого предела
    g = _grid_from_fn(lambda xx, yy: 100.0 + np.abs(xx) * (20.0 / 2900.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["capped_sides"] == 0
    assert m["enclosure"] is not None and m["enclosure"] < 0.05
    assert m["closure_confidence"] == "low"


# --- R4: петля — свойство русла, положение участка — отдельно ---

def test_loop_is_loop_independent_of_site_position():
    """R4: одна и та же геометрия даёт одну петлю; site_position меняется вместе с участком."""
    pts = _circle_pts()                       # участок в центре кольца
    inside = water._detect_loop(pts)
    assert inside is not None and inside["is_loop"] is True
    assert inside["site_position"] == "inside"
    shifted = water._detect_loop(pts + np.array([2500.0, 0.0]))   # участок снаружи
    assert shifted is not None and shifted["is_loop"] is True
    assert shifted["site_position"].startswith("outside")


def _circle_pts(radius=1000.0, steps=240):
    ang = np.linspace(0, 2 * np.pi, steps)
    return np.column_stack([radius * np.cos(ang), radius * np.sin(ang)])


# --- скрытая вода: доля и порог видимости ---

def test_hidden_share_of_merged_line_is_share_of_length():
    """README: труба — свойство всей линии; hidden_share — доля подземной длины, 0…1."""
    covered = _line("C", [(-0.10, 51.50), (-0.0982, 51.50)], tags={"tunnel": "culvert"}, osm_id=7)
    open_part = _line("C", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=8)
    merged = water.merge_by_name([covered, open_part])
    assert len(merged) == 1
    share = merged[0].hidden_share
    assert share is not None and 0.0 < share < 1.0
    # подземная часть ~125 м из ~140 м общей длины
    assert share == pytest.approx(0.9, abs=0.05)


def test_visible_threshold_is_08_share():
    """README: невидима вода с hidden_share ≥ 0.8; 0.79 — ещё видима."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    almost = water.MergedLine("osm-a", "A", "river", coords, 2, False, hidden_share=0.79,
                              tags={"waterway": "river"})
    m = water.measure_feature(almost, site_xy=site, lat=51.500, lon=-0.100,
                              epsg=32630, grid=None)
    assert m.visible is True
    assert m.kind == "river"
    buried = water.MergedLine("osm-b", "B", "river", coords, 2, False, hidden_share=0.80,
                              tags={"waterway": "river"})
    m2 = water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                               epsg=32630, grid=None)
    assert m2.visible is False
    assert m2.kind == "culvert"


# --- приливность: нет данных — null, без догадок ---

def test_tidal_null_when_no_tag_and_not_in_table():
    """README: где нет ни тега OSM, ни записи в таблице — tidal: null, источник не выдумывается."""
    f = _line("Unknown Brook", [(-0.10, 51.50), (-0.098, 51.50)], osm_id=9)
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    m = water.measure_feature(merged[0], site_xy=water.to_utm([(-0.10, 51.50)], 32630)[0],
                              lat=51.50, lon=-0.10, epsg=32630, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


# --- E-018: у контура водоёма нет речных полей ---

def test_area_feature_has_no_river_fields():
    """E-018: контур водоёма не получает вход/выход, изгиб, петлю, течение и приливность."""
    ring = _utm_points([(x * 100.0, y * 100.0) for x, y in
                        [(-5, -5), (5, -5), (5, 5), (-5, 5), (-5, -5)]])
    f = Feature(555, "way", "Basin", "lake", {"natural": "water"}, ring, True)
    f.key = "osm-basin"
    f.geom = "area"
    m = water.measure_feature(f, site_xy=_site(), lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_rule is None
    assert m.tidal is None
    assert m.water_mouth is None
    # но поля водоёма заполнены
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_area_area_subtracts_holes():
    """E-022: площадь водоёма считается за вычетом дыр — остров внутри озера суша."""
    outer = _utm_points([(x, y) for x, y in
                         [(-500, -500), (500, -500), (500, 500), (-500, 500), (-500, -500)]])
    hole = _utm_points([(x, y) for x, y in
                        [(-100, -100), (100, -100), (100, 100), (-100, 100), (-100, -100)]])
    f = Feature(556, "way", "Lake", "lake", {"natural": "water"}, outer, True)
    f.key = "osm-lake"
    f.geom = "area"
    f.holes = [hole]
    m = water.measure_feature(f, site_xy=_site(), lat=51.0, lon=0.0, epsg=32630, grid=None)
    full = 1000.0 * 1000.0
    island = 200.0 * 200.0
    assert m.area_m2 == pytest.approx(full - island, rel=0.05)


# --- склейка: направление линии — как в OSM у большинства метров ---

def test_merge_orientation_follows_osm_direction():
    """Склейка не разворачивает реку: линия идёт в том направлении, куда рисовано большинство
    метров в OSM (иначе вход/выход с приливным правилом смотрят не туда)."""
    # два куска по течению на восток + один короткий кусок, нарисованный обратно
    a = _line("R", [(-0.010, 51.0), (-0.006, 51.0)], osm_id=1)
    b = _line("R", [(-0.006, 51.0), (-0.002, 51.0)], osm_id=2)
    back = _line("R", [(-0.002, 51.0), (-0.0059, 51.0)], osm_id=3)  # нарисован против
    merged = water.merge_by_name([a, b, back])
    assert len(merged) == 1
    lons = [c[0] for c in merged[0].coords]
    assert lons == sorted(lons), "линия должна идти по направлению OSM (на восток)"


# --- W3: слияния — только между руслами ---

def test_confluence_skips_area_features():
    """E-017/I-13: контур водоёма не участвует в слияниях, даже пересекаясь с руслом."""
    ring = _utm_points([(x * 100.0, y * 100.0) for x, y in
                        [(-5, -5), (5, -5), (5, 5), (-5, 5), (-5, -5)]])
    area = Feature(777, "way", "Dock", "dock", {"natural": "water"}, ring, True)
    area.key = "osm-dock"
    area.geom = "area"
    river = _line("R", [(-0.006, 51.0), (0.006, 51.0)], osm_id=10)
    res = water.find_confluences([area, river], site_xy=_site(), epsg=32630, radius_m=8000)
    assert all(not items for items in res.values()), "пересечение русла с контуром — не слияние"


# --- окно склейки: max(1.5·R, 12 км) ---

def test_window_is_max_of_one_and_half_radius_and_12km():
    """README: склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    import inspect
    sig = inspect.signature(water.measure_water)
    assert sig.parameters["window_factor"].default == 1.5
    assert sig.parameters["window_min_m"].default == 12000.0


# --- петля: пороги из документации ---

def test_loop_thresholds_match_docs():
    """README: петля — только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью ≥ 0.05·gap²."""
    assert water.LOOP_MIN_RATIO == 3.0
    assert water.LOOP_MIN_TURN_DEG == 180.0
    assert water.LOOP_MIN_AREA_K == 0.05


def test_loop_below_ratio_threshold_is_not_loop():
    """README: ratio < 3 — не петля, даже при повороте 180° и достаточной площади кольца."""
    # U-образное русло: along 4600, gap 1600 → ratio 2.875 < 3, поворот 180°
    pts = np.array([(0.0, 0.0), (0.0, -500.0), (0.0, -1000.0), (0.0, -1500.0),
                    (400.0, -1500.0), (800.0, -1500.0), (1200.0, -1500.0), (1600.0, -1500.0),
                    (1600.0, -1000.0), (1600.0, -500.0), (1600.0, 0.0)])
    res = water._detect_loop(pts)
    assert res is not None
    assert res["ratio"] < 3.0
    assert res["is_loop"] is False
>>>

<<<FILE bugs.json
{}
>>>

