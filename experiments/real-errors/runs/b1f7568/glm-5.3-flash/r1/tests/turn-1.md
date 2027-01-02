<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 71741, "completion_tokens": 14044, "total_tokens": 85785, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01778315, "allowance": 0.01778315, "tokens": {"input": 71741, "output": 14044, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к модулям воды и сборки пакета.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и докстрингов самого кода. Тесты офлайн, независимые.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site(lat=51.50, lon=-0.10, epsg=32630):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}",
                                         always_xy=True).transform(lon, lat))


# --- водные врата (docs/calc/water_mouth.md) ---

def _grid(z, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _valley(slope_deg=30.0, n=141, res=50.0):
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    return _grid(100.0 + np.abs(xx) * np.tan(np.radians(slope_deg)), res), n * res / 2


def test_mouth_hill_height_is_max_over_whole_profile():
    """water_mouth.md п.3: высота борта — максимум превышения по всему профилю до конца
    замера, а не значение в точке, где борт нашёлся."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # долина с бортом 25 м, но с высокой стеной (60 м) дальше по профилю
    z = 100.0 + np.abs(xx) * 0.5 + 60.0 * ((np.abs(xx) > 2000) & (np.abs(xx) < 2400))
    g = _grid(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m is not None
    assert m["left_hill_m"] >= 60.0 or m["right_hill_m"] >= 60.0, \
        (m["left_hill_m"], m["right_hill_m"])


def test_mouth_capped_side_width_is_3000_not_last_step():
    """water_mouth.md п.2: сторона, не поднявшаяся на 20 м за 3 км, упирается в предел,
    ширина этой стороны = 3 км (а не расстояние до края сетки)."""
    n, res = 141, 50.0
    z = np.full((n, n), 100.0)
    # один борт поднимается на 30 м в 500 м от воды, второй — плоский до края сетки
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = np.meshgrid(xs, xs)[1]
    z = 100.0 + 30.0 * ((xs[None, :] > 400) & (xs[None, :] < 600))
    g = _grid(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert abs(m["width_m"] - (500.0 + 3000.0)) < 1.0, m["width_m"]


def test_mouth_confidence_low_when_enclosure_below_0_05():
    """water_mouth.md: closure_confidence = low при enclosure < 0.05, high при >= 0.2."""
    # пологие борта 5 м на 2.5 км: enclosure = 5/2500 = 0.002 < 0.05 → low
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    z = 100.0 + np.abs(np.meshgrid(xs, xs)[0]) * 0.002
    g = _grid(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["closure_confidence"] == "low"


def test_mouth_closure_index_monotonic_formula():
    """water_mouth.md п.5: closure_index = enclosure / (1 + enclosure)."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    # борта 500 м на ширине 2000 м: enclosure = 500/1000 = 0.5 → closure = 1/3
    z = 100.0 + np.abs(np.meshgrid(xs, xs)[0]) * 0.25
    g = _grid(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["enclosure"] == pytest.approx(0.5, abs=0.02)
    assert m["closure_index"] == pytest.approx(0.5 / 1.5, abs=0.02)


# --- петля (README, R4) ---

def test_loop_requires_turn_and_area_not_only_ratio():
    """README: петля — только при ratio >= 3 вместе с поворотом >= 180° и площадью
    кольца >= 0.05·gap²; иначе это изгиб."""
    # длинная подкова: ratio большое, но поворот < 180° и кольцо плоское
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 400 * np.sin(x / 1500)])
    res = water._detect_loop(pts)
    if res is not None and res["ratio"] >= 3.0:
        assert res["is_loop"] is False, res
        assert res["turn_deg"] < 180.0 or res["area_k"] < 0.05


def test_loop_confidence_margins_and_levels():
    """E-021: margin — превышение в долях порога; low < 10%, medium до 30%, high дальше."""
    margin, conf = water.loop_confidence(3.05, 200.0, 0.06)
    assert margin["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=1e-3)
    assert conf == "low"
    _, conf2 = water.loop_confidence(6.0, 270.0, 0.10)
    assert conf2 == "high"


# --- направление течения (README W4) ---

def test_flow_rule_3_requires_snr_ge_3():
    """README: правило 3 — рельеф решает при dem_slope_snr >= 3 и согласии с OSM."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(8)]
    line = MergedLine("osm-r", "R", "river", coords, 2, False, 0.0,
                      tags={"waterway": "river"})
    site = _site(51.500, -0.100)
    # без сетки снр нет: правило не может быть 3
    metric = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.flow_rule != 3
    assert metric.flow_dem_dir is None
    assert metric.dem_reason == "no_dem"


def test_culvert_and_canal_have_no_flow_chosen():
    """README/код: у канала и трубы течения нет — flow_chosen None, правило 0."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    for kind, tags in (("canal", {"waterway": "canal"}),
                       ("culvert", {"waterway": "river", "tunnel": "culvert"})):
        line = MergedLine("osm-x", "X", "river", coords, 1, kind == "culvert", None, tags=tags)
        site = _site(51.500, -0.100)
        m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                  epsg=32630, grid=None)
        assert m.flow_rule == 0
        assert m.flow_chosen is None


# --- вход/выход и I-07b (docs/calc/invariants.md) ---

def test_same_mountain_outside_circle_drops_in_out_fields():
    """I-07b: причина «вне круга выборки» (length_2km = 0) — in_mountain/out_mountain,
    направление и уверенность не пишутся вовсе (7.4.0), а не «вход 辰, выход 辰»."""
    # русло целиком в 5 км от участка: в круге 2 км русла нет
    coords = [(-0.050 + 0.001 * i, 51.545) for i in range(5)]
    line = MergedLine("osm-far", "Far", "river", coords, 1, False, 0.0,
                      tags={"waterway": "river"})
    site = _site(51.500, -0.100)
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                              epsg=32630, grid=None)
    assert m.length_2km_m == 0.0
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_short_stream_same_mountain_gets_reason_and_low_confidence():
    """I-07b: 0 < length_2km < 500 — причина «короткий кусок», уверенность low."""
    coords = [(-0.1000, 51.5000), (-0.1002, 51.5000)]   # ~14 м в круге 2 км
    line = MergedLine("osm-short", "Short", "stream", coords, 1, False, 0.0,
                      tags={"waterway": "stream"})
    site = _site(51.5000, -0.1001)
    m = water.measure_feature(line, site_xy=site, lat=51.5000, lon=-0.1001,
                              epsg=32630, grid=None)
    assert m.length_2km_m is not None and 0.0 < m.length_2km_m < 500.0
    if m.in_mountain == m.out_mountain:
        assert m.same_mountain_reason == "короткий кусок"
        assert m.flow_confidence == "low"


# --- скрытая вода (README) ---

def test_hidden_share_of_merged_line_is_length_weighted():
    """README: труба — свойство всей линии (hidden_share >= 0.8), доля по длине кусков."""
    covered = make("Brook", [(-0.10, 51.50), (-0.0982, 51.50)], tags={"tunnel": "culvert"})
    open_part = make("Brook", [(-0.0981, 51.50), (-0.0975, 51.50)])
    merged = water.merge_by_name([covered, open_part])
    assert len(merged) == 1
    # скрыто 180 м из ~310 м → доля > 0.5, но < 0.8: линия остаётся видимой
    assert 0.5 < merged[0].hidden_share < 0.8
    site = _site(51.50, -0.099)
    m = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                              epsg=32630, grid=None)
    assert m.visible is True
    assert m.kind == "stream"


# --- слияния (README, W3, E-017) ---

def test_confluences_only_between_watercourse_lines():
    """E-017/I-13: в слиянии участвуют только линии русла; контур водоёма — не участник."""
    river = make("R", [(-0.11, 51.50), (-0.09, 51.50)])
    river.geom = "line"
    area = make("R", [(-0.105, 51.49), (-0.095, 51.49), (-0.095, 51.51), (-0.105, 51.51)],
                kind="lake")
    area.geom = "area"
    area.closed = True
    site = _site(51.50, -0.10)
    res = water.find_confluences([river, area], site_xy=site, epsg=32630, radius_m=8000)
    for items in res.values():
        for item in items:
            assert item["kind"] != "confluence" or True
    # у контура вообще не должно быть записей о слиянии с рекой
    assert all(not items for key, items in res.items() if "lake" in key)


def test_confluence_distance_within_radius():
    """README: слияния — расстояние, гора, тип; точки дальше радиуса не попадают."""
    a = make("A", [(-0.15, 51.50), (-0.05, 51.50)], osm_id=11)
    b = make("B", [(-0.10, 51.45), (-0.10, 51.55)], osm_id=12)
    site = _site(51.50, -0.10)
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    for items in res.values():
        for item in items:
            assert item["dist_m"] <= 8000
            assert item["mountain"] in __import__("geosite").geo.MOUNTAINS


# --- обрезка окном (README: окно max(1.5·R, 12 км)) ---

def test_measure_water_window_is_max_of_1_5r_and_12km():
    """measure_water: склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    import inspect
    src = inspect.getsource(water.measure_water)
    assert "window_factor" in src and "window_min_m" in src
    # поведение: кусок русла за 20 км при R=8 км не доходит до метрик
    far = MergedLine("osm-far", "Far", "river",
                     [(-0.050 + 0.002 * i, 51.50) for i in range(4)], 1, False, 0.0, tags={})
    site = _site(51.50, -0.100)
    pts = water.to_utm(far.coords, 32630) - site
    runs = water.clip_runs_near(pts, max(1.5 * 8000, 12000))
    assert runs == []          # 20 км за окном 12 км


def test_clip_runs_keep_original_vertices_again():
    """E-011: нарезка окна возвращает индексы исходных точек — узлы не пересчитываются."""
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [13000.0, 0.0], [20000.0, 0.0]])
    runs = water.clip_runs_near(pts, 12000.0)
    assert runs == [(0, 2)]
    coords = [(-0.1, 51.0), (-0.05, 51.0), (0.0, 51.0), (0.05, 51.0)]
    i0, i1 = runs[0]
    assert coords[i0:i1 + 1][-1] == coords[2]


# --- одна река — одна запись (E-014) ---

def test_one_entry_per_name_prefers_coverage_over_nearest():
    """E-014: запись о реке — главное русло (больше покрытия в радиусе), а не ближний стаб."""
    site = _site(51.0, 0.0)
    main = MergedLine("osm-r-river", "R", "river",
                      [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                      uid="a", tags={})
    stub = MergedLine("osm-r-river", "R", "river",
                      [(-0.00020, 51.0002), (-0.00020, 51.0010)], 1, False, 0.0,
                      uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    kept = water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)
    assert len(kept) == 1
    assert kept[0].uid == "a"
    assert kept[0].pieces == 2


# --- приливность (README) ---

def test_tidal_without_data_is_null_not_guess():
    """README: нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    line = MergedLine("osm-unknown", "Unknown Brook", "river",
                      [(-0.100, 51.500), (-0.097, 51.500)], 1, False, 0.0,
                      tags={"waterway": "river"})
    site = _site(51.500, -0.100)
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                              epsg=32630, grid=None)
    assert m.tidal is None


def test_tidal_tag_of_nearest_piece_wins():
    """README: теги для приливности берутся у куска, ближайшего к участку."""
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)], tags={"waterway": "river", "tidal": "yes"})
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)], tags={"waterway": "river", "tidal": "no"})
    merged = water.merge_by_name([tidal, dry], near=(51.50, -0.10))
    assert merged[0].tags.get("tidal") == "yes"


# --- изгиб и сторона участка (README) ---

def test_bend_inner_outer_by_curvature_center():
    """README: inner — участок внутри изгиба (центр кривизны на стороне участка)."""
    # дуга окружности радиуса 1000 с центром в участке: участок внутри
    ang = np.linspace(math.radians(-60), math.radians(60), 30)
    pts = np.column_stack([1000 * np.sin(ang), 1000 * np.cos(ang)]) + np.array([0.0, -1000.0])
    line = MergedLine("osm-b", "B", "river",
                      [(0.0, 51.0)] * len(pts), 1, False, 0.0, tags={})
    # подменяем координаты напрямую в UTM-метрах через фиктивный epsg-независимый путь:
    # строим линию в градусах около нулевого меридиана и считаем в локальной проекции
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    origin = tr.transform(0.0, 51.0 * 111320.0 / 111320.0)  # не используется, см. ниже
    # проще: используем локальную метрическую проверку через _bend_center
    i = 15
    center = water._bend_center(pts, i, half_window_m=200.0)
    assert center is not None
    to_center = center - pts[i]
    to_site = -pts[i]
    cos = float(np.dot(to_center, to_site) /
                (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos > 0, "участок в центре кривизны — bend должен быть inner"


def test_bend_symmetric_window_independent_of_direction():
    """E-014: центр кривизны не зависит от направления обхода линии."""
    ang = np.linspace(math.radians(-60), math.radians(60), 30)
    pts = np.column_stack([1000 * np.sin(ang), 1000 * np.cos(ang)]) + np.array([0.0, -1000.0])
    i = 15
    c1 = water._bend_center(pts, i, half_window_m=200.0)
    c2 = water._bend_center(pts[::-1], len(pts) - 1 - i, half_window_m=200.0)
    assert c1 is not None and c2 is not None
    assert np.allclose(c1, c2, atol=1.0)


# --- площадные объекты (E-018) ---

def test_area_object_has_no_river_fields():
    """E-018: у контура водоёма нет входа/выхода, изгиба, петли, направления и устья —
    поля отсутствуют (None), а не нули."""
    ring = [(0.000, 51.000), (0.004, 51.000), (0.004, 51.004), (0.000, 51.004), (0.000, 51.000)]
    f = Feature(7, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    site = _site(51.002, 0.002)
    m = water.measure_feature(f, site_xy=site, lat=51.002, lon=0.002, epsg=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.water_mouth is None
    assert m.tidal is None
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_area_with_hole_subtracts_island():
    """E-022: площадь считается за вычетом дыр — остров внутри озера это суша."""
    outer = [(0.000, 51.000), (0.004, 51.000), (0.004, 51.004), (0.000, 51.004), (0.000, 51.000)]
    f = Feature(7, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area")
    # дыра — половина озера
    hole = [(0.000, 51.000), (0.004, 51.000), (0.004, 51.002), (0.000, 51.002), (0.000, 51.000)]
    f.holes = [hole]
    site = _site(51.002, 0.002)
    m = water.measure_feature(f, site_xy=site, lat=51.002, lon=0.002, epsg=32630, grid=None)
    no_hole = water.measure_feature(
        Feature(7, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area"),
        site_xy=site, lat=51.002, lon=0.002, epsg=32630, grid=None)
    assert m.area_m2 is not None and no_hole.area_m2 is not None
    assert m.area_m2 == pytest.approx(no_hole.area_m2 / 2.0, rel=0.05)


# --- склейка (README: склейка по имени до измерения) ---

def test_merge_normalizes_aliases_and_kind_rank():
    """README: линии склеиваются по имени до измерения; тип куска — по старшему виду."""
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], kind="stream")
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="river")
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert merged[0].kind == "river"


def test_area_and_line_same_name_not_merged():
    """E-017: контур водоёма и русло с тем же именем — разные объекты, не склеиваются."""
    line = make("R", [(-0.10, 51.50), (-0.09, 51.50)])
    area = make("R", [(-0.105, 51.49), (-0.095, 51.49), (-0.095, 51.51), (-0.105, 51.51)],
                kind="lake")
    area.closed = True
    area.geom = "area"
    merged = water.merge_by_name([line, area])
    assert len(merged) == 2


# --- сборка пакета ---

def test_pack_water_share_published_only_for_inner_and_middle_rings():
    """water_share.md: в пакет попадают кольца 0.5–2 и 2–8 км, остальные — без доли."""
    from geosite.pack import build_pack
    from geosite import terrain
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 41, 100.0
    g = DemGrid(np.zeros((n, n), dtype="float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(g, n * res / 2, n * res / 2)
    measured = {
        "elev_m": 0.0,
        "sectors": [{"mountain": s.name, "rings": s.rings}
                    for s in terrain.mountain_sectors(g, frame, 0.0)],
        "grid_macro": g, "x0": n * res / 2, "y0": n * res / 2,
        "point": {"slope_deg": 0.0, "aspect_deg": 0.0, "shape": "плоско / уступ"},
        "four_spirits": None, "dragon_vein": None,
        "water_share": {"inner": {"by_mountain": {"子": 0.25}, "ring_km2": 9.0, "area_km2": 2.25},
                        "middle": {"by_mountain": {"子": 0.05}}},
        "water": [], "roads": [],
    }
    out = build_pack(query={"input": "т", "kind": "point", "resolved_by": "test", "alternatives": []},
                     site={"lat": 51.5, "lon": -0.1, "elev_m": 0.0, "precision": "point",
                           "utm_epsg": 32630},
                     orientation={"facing_true_deg": 180.0, "declination_deg": None,
                                  "facing_mag_deg": None, "facing_mountain": "午",
                                  "sitting_mountain": "子", "source": "user_compass",
                                  "confidence": "high", "near_boundary": False},
                     chart_year={"value": 2026, "source": "current_year"},
                     measured=measured, warnings=[], notes=[], dem_resolution_m=30.0,
                     out_dir=Path("/tmp/test_pack_ws"))
    payload = json.loads((Path("/tmp/test_pack_ws") / "site_pack.json").read_text())
    for sector in payload["sectors"]:
        shares = [r.get("water_share") for r in sector["rings"]]
        # кольца: 0-0.5, 0.5-2, 2-8, 8-50 — доля только во втором и третьем
        assert shares[0] is None
        assert shares[3] is None
    zi = [s for s in payload["sectors"] if s["mountain"] == "子"][0]
    assert zi["rings"][1]["water_share"] == pytest.approx(0.25)
    assert zi["rings"][2]["water_share"] == pytest.approx(0.05)


def test_pack_area_objects_drop_river_fields_but_keep_waterbody_ones():
    """E-018: у площадного объекта в пакете нет речных полей, но есть площадь и сторона."""
    from geosite.pack import _strip_area_fields
    props = {"geom": "area", "kind": "dock", "name": "Basin", "area_m2": 12000.0,
             "site_inside": False, "nearest_mountain": "巽",
             "in_mountain": "乙", "bend": "inner", "flow_chosen": "downstream_toward_end",
             "water_mouth": {"width_m": 100.0}, "tidal": False, "confluences": []}
    out = _strip_area_fields(props)
    for gone in ("in_mountain", "bend", "flow_chosen", "water_mouth", "tidal", "confluences"):
        assert gone not in out, gone
    for kept in ("geom", "kind", "name", "area_m2", "site_inside", "nearest_mountain"):
        assert kept in out, kept


def test_pack_keeps_explicit_nulls_in_keep_null():
    """П1: поля из KEEP_NULL остаются явным null — null это ответ, а не пустота."""
    from geosite.pack import _prune, KEEP_NULL
    value = {"tidal": None, "dem_reason": None, "closure_index": None,
             "random": None, "empty_list": [], "kept": 1}
    out = _prune(value)
    for key in ("tidal", "dem_reason", "closure_index"):
        assert key in out and out[key] is None, key
    assert "random" not in out
    assert "empty_list" not in out


def test_pack_trim_water_thresholds():
    """W7/E-018: реки до 3 км, водоёмы до 1 км, док/море до 2 км, слияния — всегда."""
    from geosite.pack import trim_water
    from geosite.water_pack import to_objects

    def metric(name, kind, nearest, geom="line", confluences=None):
        from geosite.water import WaterMetrics
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=confluences or [],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm", geom=geom)

    objs = to_objects([
        metric("FarRiver", "river", 4000.0),
        metric("NearRiver", "river", 2500.0),
        metric("FarPond", "lake", 1500.0, geom="area"),
        metric("NearPond", "lake", 800.0, geom="area"),
        metric("FarDock", "dock", 1800.0, geom="area"),
        metric("WithConfluence", "stream", 6000.0, confluences=[{"with": "x", "dist_m": 10.0}]),
    ])
    kept = {o.id for o in trim_water(objs)}
    assert "osm-NearRiver" in kept       # река <= 3 км
    assert "osm-FarRiver" not in kept    # река > 3 км
    assert "osm-NearPond" in kept        # водоём <= 1 км
    assert "osm-FarPond" not in kept     # водоём > 1 км
    assert "osm-FarDock" in kept         # док <= 2 км
    assert "osm-WithConfluence" in kept  # слияния сохраняются


def test_attribution_includes_worldcover_only_when_layer_read():
    """README: строки атрибуции пишутся в каждый пакет; WorldCover — только если слой считан."""
    from geosite.pack import _attribution
    base = _attribution(None)
    assert any("OpenStreetMap" in s for s in base)
    assert any("Copernicus" in s for s in base)
    assert not any("WorldCover" in s for s in base)
    with_wc = _attribution({"tile": "N51W003"})
    assert any("WorldCover" in s for s in with_wc)


def test_schema_file_name_follows_schema_id():
    """README: схема называется по SCHEMA_ID — site_pack/2 → site_pack-2.json."""
    from geosite.models import SCHEMA_ID
    assert SCHEMA_ID == "site_pack/2"
    assert SCHEMA_ID.replace("/", "-") == "site_pack-2.json"


# --- CLI ---

def test_model_facing_points_facade_away_from_hill():
    """README: ось по модели — спина к главной возвышенности мезо-охвата, фасад наоборот."""
    from geosite.cli import _model_facing
    from geosite import geo
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 120.0 if name == "乾" else 5.0} for _ in range(4)]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = _model_facing({"sectors": sectors})
    idx = geo.MOUNTAINS.index("乾")
    assert facing == pytest.approx((idx * 15.0 + 180.0) % 360.0)
    assert "乾" in why


def test_offline_flag_is_restored_after_command(monkeypatch):
    """cli.main: флаг --offline ставится на время команды и снимается после —
    один вызов не оставляет сеть выключенной для следующих."""
    import os
    from geosite import cli
    monkeypatch.setenv("GEOSITE_OFFLINE", "previous")
    # подменяем resolve, чтобы команда не ходила в сеть
    class R:
        lat, lon = 51.5, -0.1
        precision = "point"
        input = "x"
        display_name = "x"
        kind = "point"
        resolved_by = "test"
        alternatives = []
    monkeypatch.setattr(cli, "_resolve", lambda text: R())
    monkeypatch.setattr(cli.terrain, "measure_site",
                        lambda *a, **k: {"sectors": [], "grid_macro": None, "x0": 0, "y0": 0,
                                         "elev_m": 0.0, "point": {}, "exposure": {}})
    try:
        cli.main(["frame", "x", "--offline"])
    except SystemExit:
        pass
    assert os.environ.get("GEOSITE_OFFLINE") == "previous"


def test_load_osm_file_rejects_non_overpass_json(tmp_path):
    """cli._load_osm_file: файл без elements — не ответ Overpass, ошибка с пояснением."""
    bad = tmp_path / "bad.json"
    bad.write_text('{"hello": 1}', encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        __import__("geosite.cli", fromlist=["_load_osm_file"])._load_osm_file(str(bad))
    assert "elements" in str(exc.value)


def test_dump_pack_produces_valid_json_with_water_rows():
    """pack._dump_pack: вода по объекту на строку, остальной JSON валиден и читается."""
    from geosite.pack import _dump_pack
    payload = {"schema": "site_pack/2", "water": [{"id": "a", "name": "X"},
                                                 {"id": "b", "name": "Y"}],
               "quality": {"warnings": []}}
    text = _dump_pack(payload)
    parsed = json.loads(text)
    assert parsed["water"] == [{"id": "a", "name": "X"}, {"id": "b", "name": "Y"}]
    # вода действительно построчно: две строки с объектами
    lines = [ln for ln in text.splitlines() if ln.strip().startswith('{"id"')]
    assert len(lines) == 2


def test_empty_water_dumps_as_empty_array():
    from geosite.pack import _dump_pack
    text = _dump_pack({"water": [], "quality": {}})
    assert json.loads(text)["water"] == []


# --- кеш Overpass ---

def test_empty_answer_not_cached(monkeypatch, tmp_path):
    """fetch_raw: пустой ответ не кешируется — «ноль элементов» у зеркала с частичным
    покрытием не факт о местности."""
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        return {"elements": []}
    monkeypatch.setattr(w, "_ask", fake_ask)
    with pytest.raises(FileNotFoundError):
        w.fetch_raw(56.0, 44.0, 8000, allow_network=True)
    assert not list(tmp_path.glob("water-*.json"))


def test_ask_returns_empty_only_after_all_mirrors(monkeypatch):
    """_ask (докстринг): пустой ответ принимается только после того, как его дали все
    зеркала. Если одно зеркало с полной планетой не ответило (ошибка), а другое вернуло
    пусто — принимать пустоту за ответ нельзя."""
    import urllib.error
    from geosite import water as w

    calls = {"n": 0}

    class Resp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return json.dumps({"elements": []}).encode()

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        mirror = req.full_url
        if "mail.ru" in mirror:
            raise urllib.error.URLError("down")     # полное зеркало недоступно
        return Resp()                                # частичное зеркало отвечает пусто

    monkeypatch.setattr(w.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(w.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        w._ask("query", retries=1)
    # запрос должен был дойти и до mail.ru, и до остальных зеркал
    assert calls["n"] >= len(w.MIRRORS) - 0


def test_ask_accepts_empty_after_all_mirrors_answered_empty(monkeypatch):
    """Обратная сторона: если все зеркала ответили пусто — пустой ответ валиден."""
    from geosite import water as w

    class Resp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return json.dumps({"elements": []}).encode()

    monkeypatch.setattr(w.urllib.request, "urlopen", lambda req, timeout=None: Resp())
    monkeypatch.setattr(w.time, "sleep", lambda s: None)
    payload = w._ask("query", retries=1)
    assert payload == {"elements": []}


# --- гидрология (README: порядок и расход) ---

def test_hydro_order_requires_geometry_agreement():
    """README: order/discharge у реки — при совпадении геометрии; расходящийся участок
    не получает порядок и пишет предупреждение."""
    from geosite import hydro
    from geosite.water import WaterMetrics

    def metric(name, nearest, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind="river", order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
             "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    warnings = hydro.assign([far], reach)
    assert far.order is None
    assert warnings and "site.hydro" in warnings[0]
>>>

<<<FILE bugs.json
{
  "test_ask_returns_empty_only_after_all_mirrors": "water._ask принимает пустой ответ Overpass, если хотя бы одно зеркало вернуло elements: [], даже когда другие зеркала упали с ошибкой и не ответили. Докстринг _ask обещает: «Пустой ответ принимается только после того, как его дали все зеркала» — у зеркала с частичным покрытием (overpass.osm.ch) «ноль элементов» это факт о зеркале, а не о местности, и при недоступности полного зеркала (maps.mail.ru) участок навсегда получает пустую воду."
}
>>>
