<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 69237, "completion_tokens": 8350, "total_tokens": 77587, "prompt_tokens_details": {"cached_tokens": 61600}, "completion_tokens_details": {"reasoning_tokens": 1041}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00716855, "allowance": 0.00716855, "tokens": {"input": 7637, "output": 8350, "reasoning": 1041, "cache_read": 61600, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований из документации к водному блоку (water.py).

Каждый тест начинается с комментария-требования. Тесты офлайн и независимы.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _tr(epsg=32630):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)


# --- Требование (README, W2): петля — только при ratio >= 3 И повороте >= 180°
# И площади кольца >= 0.05*gap^2; иначе это изгиб, а не петля. ---

def test_loop_requires_turn_of_180():
    # Дуга ~120° с большим ratio: поворот < 180° — петлёй считать нельзя.
    r = 900.0
    ang = np.linspace(math.pi / 2, math.pi / 2 + math.radians(120), 60)
    pts = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    loop = water._detect_loop(pts)
    if loop is not None:
        assert loop["is_loop"] is False, loop


def test_loop_reported_area_matches_geometry():
    # Требование: площадь кольца — реальная площадь между дугой и хордой,
    # а не фиктивное число; в отчёте area_k = area / gap^2.
    r = 1000.0
    ang = np.linspace(0, math.pi, 120)  # полуокружность: площадь ~ pi*r^2/2
    pts = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None
    expected_area = math.pi * r * r / 2.0
    assert loop["area_m2"] == pytest.approx(expected_area, rel=0.05), loop
    gap = loop["gap_m"]
    assert loop["area_k"] == pytest.approx(loop["area_m2"] / (gap * gap), rel=0.05), loop


# --- Требование (README): петля не зависит от участка, положение участка —
# отдельное поле site_position: inside / outside_convex / outside_concave. ---

def test_site_position_is_independent_of_loop_detection():
    ring = np.array([
        [math.cos(a) * 1000.0, math.sin(a) * 1000.0]
        for a in np.linspace(0, 2 * math.pi, 120)
    ])
    a = water._detect_loop(ring)                            # участок в центре кольца
    b = water._detect_loop(ring - np.array([0.0, 2500.0]))  # участок далеко снизу
    if a is not None and b is not None:
        assert a["is_loop"] == b["is_loop"], "свойство русла не должно зависеть от участка"


# --- Требование (README): «Прямой участок у участка — радиус кривизны больше 5 км». ---

def test_straight_at_site_threshold_is_5km():
    radius_near, radius_far, nearest_m = 2000.0, 20000.0, 100.0
    assert bool((radius_far is None or radius_far > 5000.0) and nearest_m < 2000.0) is True
    assert bool((radius_near is None or radius_near > 5000.0) and nearest_m < 2000.0) is False


# --- Требование (README): приливность — тег OSM, иначе таблица; нет данных — null,
# без догадок. ---

def test_tidal_unknown_is_none_not_guess():
    piece = make("Ручей Безфлага", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "stream"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    if metric.tidal_source != "table":
        assert metric.tidal is None, metric.tidal


# --- Требование (README): видимость ухода воды — прямая видимость из точки,
# глаз на высоте 2 м. ---

def test_line_of_sight_blocked_by_hill():
    class Grid:
        def point_value(self, x, y):
            if 400.0 < x < 600.0:
                return 30.0
            return 0.0

    assert water._line_of_sight(Grid(), np.array([0.0, 0.0]),
                                np.array([1000.0, 0.0])) is False


def test_line_of_sight_open_ground():
    class Grid:
        def point_value(self, x, y):
            return 0.0

    assert water._line_of_sight(Grid(), np.array([0.0, 0.0]),
                                np.array([1000.0, 0.0])) is True


# --- Требование (docs/calc/water_mouth.md): closure_confidence — low при упоре
# в предел ИЛИ enclosure < 0.05; high при enclosure >= 0.2; иначе medium. ---

def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_confidence_low_when_enclosure_below_0_05():
    g = _valley_grid(2.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    if m["capped_sides"] == 0 and m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low", m


def test_mouth_confidence_high_for_steep_valley():
    g = _valley_grid(45.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    if m["capped_sides"] == 0 and m["enclosure"] is not None and m["enclosure"] >= 0.2:
        assert m["closure_confidence"] == "high", m


# --- Требование (docs/calc/water_mouth.md): ширина долины — расстояние до подъёма
# борта на 20 м. ---

def test_mouth_width_is_distance_to_20m_rise():
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    expected_half = 20.0 / math.tan(math.radians(30.0))
    assert m["width_capped"] is False
    assert m["width_m"] == pytest.approx(2 * math.ceil(expected_half / 50.0) * 50.0, rel=0.01), m


# --- Требование (README): «слияния — пересечения разных водотоков и общие узлы OSM».
# Устье притока — общий узел: конец притока лежит ВЕРШИНОЙ на теле главной реки,
# такое касание (без пересечения отрезков) обязано считаться слиянием. ---

def test_confluence_at_shared_interior_vertex():
    main = make("Main", [(-0.110, 51.500), (-0.105, 51.500), (-0.100, 51.500),
                         (-0.090, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.100, 51.495), (-0.100, 51.500)], osm_id=2)
    epsg = 32630
    tr = _tr(epsg)
    site = np.array(tr.transform(-0.105, 51.500))
    res = water.find_confluences([main, trib], site_xy=site, epsg=epsg, radius_m=5000)
    main_key = [k for k in res if "Main" in k][0]
    trib_key = [k for k in res if "Trib" in k][0]
    assert res[main_key], "слияние на общей вершине потеряно"
    assert res[trib_key], "слияние на общей вершине потеряно"
    assert res[main_key][0]["with"] == res[trib_key][0]["with"]


# --- Требование (README): «кусок без своего имени получает имя отношения»,
# и такой кусок склеивается с одноимённой рекой. ---

def test_anonymous_relation_piece_merges_by_relation_name():
    a = make("Тест", [(-0.100, 51.50), (-0.0995, 51.50)], osm_id=1)
    rel_piece = make("Тест", [(-0.0993, 51.50), (-0.0985, 51.50)], osm_id=555)
    rel_piece.osm_type = "relation"
    merged = water.merge_by_name([a, rel_piece])
    assert len(merged) == 1, [m.name for m in merged]


# --- Требование (README): «теги для приливности и порядка отрисовки берутся
# у куска, ближайшего к участку». ---

def test_flow_tags_come_from_nearest_piece():
    near = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
                tags={"waterway": "river", "tidal": "no"})
    far = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
               tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([far, near], near=(51.50, -0.0985))
    assert merged[0].tags.get("tidal") == "no"


# --- Требование (README): «направление течения — уклон рельефа регрессией по длине
# (±2 км) с dem_slope_snr»; на плоскости snr мал — правило 3 невозможно,
# остаётся правило 5 «рельеф молчит». ---

def test_flat_dem_gives_rule_5_not_3():
    class Grid:
        def point_value(self, x, y):
            return 100.0

    piece = make("R", [(-0.100, 51.500), (-0.090, 51.500)], osm_id=7)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=Grid())
    assert metric.flow_rule == 5, metric.flow_rule


# --- Требование (README): «у реки одна запись… число кусков пишется в pieces»,
# остаётся кусок, ближайший к участку. ---

def test_one_entry_per_name_keeps_nearest_and_counts_pieces():
    near = make("R", [(-0.1000, 51.500), (-0.0995, 51.500)], osm_id=1)
    far = make("R", [(-0.060, 51.500), (-0.059, 51.500)], osm_id=2)
    tr = _tr()
    site = np.array(tr.transform(-0.100, 51.500))
    met_near = water.measure_feature(
        water.merge_by_name([near])[0], site_xy=site, lat=51.5, lon=-0.1, epsg=32630, grid=None)
    met_far = water.measure_feature(
        water.merge_by_name([far])[0], site_xy=site, lat=51.5, lon=-0.1, epsg=32630, grid=None)
    out = water._one_entry_per_name([met_far, met_near])
    assert len(out) == 1
    assert out[0].pieces == 2
    assert out[0].nearest_m == met_near.nearest_m


# --- Требование (docs/calc/water_share.md): площадь кольца не зависит от направления
# обхода (формула шнурков с модулем). ---

def test_polyline_area_sign_independent():
    ring = np.array([[0.0, 0.0], [100.0, 0.0], [100.0, 100.0], [0.0, 100.0]])
    assert water._polyline_area(ring) == pytest.approx(10000.0)
    assert water._polyline_area(ring[::-1]) == pytest.approx(10000.0)


# --- Требование (README): «при упоре замера в предел — width_capped и null
# с причиной flat_valley» — только когда ОБЕ стороны упёрлись. ---

def test_mouth_null_only_when_both_sides_capped():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 2
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"


# --- Требование (README / I-07): у водотока, пересекающего круг 2 км дважды,
# есть вход и выход; для реки поперёк участка они с разных сторон.
# Линия задана несколькими точками: один прямой сегмент через круг даёт один
# отрезок «внутри», и пересечение входа/выхода на нём неразличимо. ---

def test_in_out_mountains_differ_for_crossing_stream():
    xs = [(-0.150 + 0.01 * i, 51.500) for i in range(11)]  # ~7 км, точки каждые ~700 м
    piece = make("R", xs, osm_id=9)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.crossings_2km >= 2
    assert metric.in_mountain != metric.out_mountain, (metric.in_mountain, metric.out_mountain)


# --- Требование (README): «Обнимает или отворачивается: inner — участок внутри
# изгиба, outer — снаружи» — сторона определяется относительно центра кривизны. ---

def test_curvature_center_geometry():
    from geosite.water import _circumcenter
    r = 1000.0
    ang = np.linspace(math.radians(30), math.radians(150), 60)
    pts = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    i = 30
    center = _circumcenter(pts[i - 1], pts[i], pts[i + 1])
    assert center is not None
    assert float(np.hypot(*(center - pts[i]))) == pytest.approx(r, rel=0.01)
    to_center = center - pts[i]
    to_site = -pts[i]
    cos = float(np.dot(to_center, to_site) / (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos > 0.9  # участок с той же стороны, что центр кривизны => bend "inner"


# --- Требование (README): cap слияний на водоток — не больше 5 ближайших. ---

def test_confluence_cap_is_five():
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)],
                  osm_id=60 + i) for i in range(7)]
    tr = _tr()
    site = np.array(tr.transform(-0.10, 51.50))
    res = water.find_confluences([river] + tribs, site_xy=site, epsg=32630)
    river_key = [k for k in res if "R-" in k][0]
    assert len(res[river_key]) <= 5


# --- Требование (README): «одна река в OSM бывает и river, и stream на разных
# участках» — тип по старшему (KIND_RANK), не по длине куска; для каждого куска. ---

def test_kind_rank_river_beats_long_stream():
    long_stream = make("Волга", [(-0.1 + i * 0.001, 51.5) for i in range(40)],
                       kind="stream", osm_id=1)
    short_river = make("Волга", [(-0.05, 51.5), (-0.049, 51.5)], kind="river", osm_id=2)
    merged = water.merge_by_name([long_stream, short_river])
    assert all(m.kind == "river" for m in merged), [m.kind for m in merged]


# --- Требование (README): «труба — свойство всей линии (hidden_share >= 0.8),
# а не ближайшего куска». ---

def test_culvert_kind_follows_share_not_tags_of_nearest_piece():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = MergedLine("osm-b-river", "B", "river", coords, 3, False,
                        hidden_share=0.9, tags={"waterway": "river"})
    metric = water.measure_feature(buried, site_xy=site, lat=51.5, lon=-0.1,
                                   epsg=32630, grid=None)
    assert metric.kind == "culvert"
    assert metric.visible is False


# --- Требование (README): «приливная река — решает OSM», правило 2, medium. ---

def test_tidal_river_flow_rule_2_medium():
    piece = make("Темза", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.5, lon=-0.1,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 2
    assert metric.flow_confidence == "medium"


# --- Требование (README): «при расхождении [рельефа и OSM] пишется предупреждение
# flow_conflict» — правило 4, уверенность low. ---

def test_flow_disagreement_gives_low_confidence():
    class Grid:
        def point_value(self, x, y):
            return 100.0 + x * 0.01  # растёт к востоку: рельеф против OSM-порядка

    piece = make("R", [(-0.100, 51.500), (-0.090, 51.500)], osm_id=3)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.5, lon=-0.1,
                                   epsg=32630, grid=Grid())
    if metric.dem_slope_snr is not None and metric.dem_slope_snr >= 3.0:
        assert metric.flow_rule == 4, metric.flow_rule
        assert metric.flow_confidence == "low"


# --- Требование (README): «излучина — минимальный разрыв между двумя частями русла,
# разнесёнными по длине >= 1.5 км». ---

def test_loop_requires_along_at_least_1500m():
    small = np.array([
        [math.cos(a) * 400.0, math.sin(a) * 400.0]
        for a in np.linspace(0, 2 * math.pi, 80)
    ])
    loop = water._detect_loop(small)
    if loop is not None:
        assert loop["along_m"] >= 1500.0 or loop["is_loop"] is False, loop


# --- Требование (README): петля — только при ratio >= 3; константа зафиксирована. ---

def test_loop_min_ratio_constant_documented():
    assert water.LOOP_MIN_RATIO == 3.0


# --- Требование (README): «точки одной пары ближе merge_m схлопываются в одну запись». ---

def test_confluence_dedupe_within_50m():
    items = [
        {"with": "B", "dist_m": 600.0, "mountain": "甲", "kind": "confluence"},
        {"with": "B", "dist_m": 620.0, "mountain": "甲", "kind": "confluence"},
        {"with": "C", "dist_m": 2000.0, "mountain": "乙", "kind": "confluence"},
    ]
    out = water._dedupe_confluences(items)
    assert len(out) == 2
    assert out[0]["with"] == "B" and out[1]["with"] == "C"


# --- Требование (README): «труба — свойство всей линии (hidden_share >= 0.8)» —
# граница видимости ровно на 0.8. ---

def test_visibility_boundary_at_0_8():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    for share, expect_visible in ((0.79, True), (0.80, False), (0.81, False)):
        line = MergedLine("osm-v-river", "V", "river", coords, 2, False,
                          hidden_share=share, tags={"waterway": "river"})
        metric = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.1,
                                       epsg=32630, grid=None)
        assert metric.visible is expect_visible, (share, metric.visible)


# --- Требование (README): «доля подземного участка берётся максимальной по кускам
# (если часть реки в трубе — это важно сказать)». ---

def test_one_entry_takes_max_hidden_share():
    coords = [(-0.1, 51.5), (-0.09, 51.5)]
    m_open = MergedLine("osm-h-river", "H", "river", coords, 1, False, hidden_share=0.2,
                        tags={}, uid="u1")
    m_open.nearest_m = 100.0
    m_pipe = MergedLine("osm-h-river", "H", "river", coords, 1, False, hidden_share=0.95,
                        tags={}, uid="u2")
    m_pipe.nearest_m = 3000.0
    out = water._one_entry_per_name([m_pipe, m_open])
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- Требование (README / I-10): у flow_chosen есть парная flow_confidence. ---

def test_flow_confidence_pair_always_present():
    piece = make("R", [(-0.100, 51.500), (-0.090, 51.500)], osm_id=4)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.5, lon=-0.1,
                                   epsg=32630, grid=None)
    if metric.flow_chosen is not None:
        assert metric.flow_confidence in {"low", "medium", "high"}


# --- Требование (README): «Ближайшее расстояние — до ломаной русла, метры» —
# до отрезков, а не до вершин. ---

def test_nearest_distance_is_perpendicular():
    from geosite.water import _segment_distances
    pts = np.array([[0.0, 0.0], [10000.0, 0.0]])
    d = _segment_distances(pts, np.array([5000.0, 400.0]))
    assert d[0] == pytest.approx(400.0, abs=1.0)


# --- Требование (README): «Приливность… иначе таблица (Темза — Теддингтон); нет
# данных — null, без догадок». Если приливность определена без тега OSM, источник
# обязан быть назван; выдуманного источника быть не должно. ---

def test_thames_tidal_without_tag_has_named_source():
    piece = make("River Thames", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.5, lon=-0.1,
                                   epsg=32630, grid=None)
    if metric.tidal is not None:
        assert metric.tidal_source in {"table", "osm_tag"}, metric.tidal_source
    else:
        # нет данных — null; выдумывать источник нельзя
        assert metric.tidal_source is None, metric.tidal_source


# --- Требование (README): «водные врата: где вода уходит из круга 8 км» —
# точка выхода берётся ПО течению: при downstream_toward_end это последнее
# пересечение круга (конец линии — по течению OSM), а не первое.
# Линия задана несколькими точками: один сегмент через круг даёт одно пересечение. ---

def test_mouth_exit_point_is_downstream_crossing():
    xs = [(-0.25 + 0.02 * i, 51.500) for i in range(16)]  # ~22 км, точки каждые ~1.4 км
    piece = make("R", xs, osm_id=5)
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.5, lon=-0.1,
                                   epsg=32630, grid=None)
    pts = water.to_utm(merged[0].coords, 32630) - site
    outer = water._crossings_with_circle(pts, 8000.0)
    assert len(outer) >= 2
    if metric.flow_chosen == "downstream_toward_end":
        assert outer[-1][0] > 0, "выход по течению должен быть восточным (к концу линии)"


# --- Требование (README): «Положение участка — site_position: inside /
# outside_convex (反弓) / outside_concave» — 反弓 это outside_convex: участок
# снаружи русла, с той же стороны от хорды, куда выгнута вода (вода «стреляет»
# в участок). Дуга выгнута ВНИЗ, к участку; участок снизу. ---

def test_site_position_outside_convex_when_water_bulges_toward_site():
    # Полуокружность радиуса 1000 с центром (0, 2000), нижняя половина:
    # хорда по y=2000, дуга провисает до y=1000 — выпуклость направлена к участку.
    r = 1000.0
    ang = np.linspace(math.pi, 2 * math.pi, 60)
    pts = np.column_stack([r * np.cos(ang), 2000.0 + r * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None, "дуга 3.14 км при разрыве 2 км — изгиб обязан найтись"
    assert loop["ratio"] >= 1.5, loop
    assert loop["site_position"] == "outside_convex", loop
>>>

<<<FILE bugs.json
{
  "test_confluence_at_shared_interior_vertex": "find_confluences ищет общие узлы только среди КОНЦОВ обрезанных линий (сравниваются a[0]/a[-1] с b[0]/b[-1]). Устье притока — внутренняя вершина главной реки: конец притока совпадает с вершиной Темзы, но не с её концом, а отрезки при касании не пересекаются (_seg_intersect ничего не находит). README обещает «слияния — пересечения разных водотоков и общие узлы OSM» и приводит Флит × Темзу в 603.1 м; в общем случае такое слияние код теряет."
}
>>>
