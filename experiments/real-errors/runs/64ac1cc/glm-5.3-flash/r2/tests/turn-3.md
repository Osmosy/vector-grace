<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 82896, "completion_tokens": 15176, "total_tokens": 98072, "prompt_tokens_details": {"cached_tokens": 71680}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0114208, "allowance": 0.0114208, "tokens": {"input": 11216, "output": 15176, "reasoning": 4096, "cache_read": 71680, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
# -*- coding: utf-8 -*-
"""Проверка требований документации к модулю воды (src/geosite/water.py).

Каждый тест начинается комментарием с требованием — обещанием о результате
из README.md, docs/calc/*.md и докстрингов. Код не подгоняется под проверку.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


def make(name, coords, kind="river", tags=None, osm_id=1, key=None):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = key or f"osm-{name}-{kind}-{osm_id}"
    return f


def line(name, coords, kind="river", tags=None, key="k", hidden=False,
         hidden_share=None, geom="line"):
    """Готовая склейка: measure_feature ожидает hidden_share и tags (как у MergedLine)."""
    return MergedLine(key=key, name=name, kind=kind, coords=list(coords), ways=1,
                      hidden=hidden, hidden_share=hidden_share, tags=dict(tags or {}),
                      geom=geom)


def _tr(epsg=32630):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)


def _site_frame(lon0, lat0, epsg=32630):
    """site_xy в UTM и переводчик «смещение в метрах от участка → (lon, lat)».

    Все синтетические русла строятся как смещения в метрах от участка и переводятся
    в градусы — иначе линия и участок оказываются в разных концах зоны UTM.
    """
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = tr.transform(lon0, lat0)
    site_xy = np.array([x0, y0])

    def to_geo(offset_xy):
        lon, lat = inv.transform(x0 + offset_xy[0], y0 + offset_xy[1])
        return (float(lon), float(lat))

    return site_xy, to_geo


# --- петля (README «Излучина», R4) ---

def test_loop_requires_all_three_conditions():
    """Петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом русла ≥ 180° и площадью
    кольца ≥ 0.05·gap²; иначе это изгиб, а не петля."""
    # змейка: отношение длины к разрыву велико, но накопленный поворот мал
    x = np.linspace(0, 9000, 300)
    pts = np.column_stack([x, 300.0 * np.sin(x / 700.0)])
    loop = water._detect_loop(pts)
    assert loop is None or loop["is_loop"] is False, loop


def test_loop_ratio_threshold_is_three():
    """ratio = длина по руслу / разрыв; петля — только при ratio ≥ 3."""
    assert water.LOOP_MIN_RATIO == 3.0
    left = np.array([[0.0, y] for y in np.arange(0, 4000, 50.0)])
    bottom = np.array([[x, 4000.0] for x in np.arange(0, 1000, 50.0)])
    right = np.array([[1000.0, y] for y in np.arange(4000, 0, -50.0)])
    pts = np.vstack([left, bottom[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None and loop["is_loop"] is True
    assert loop["ratio"] >= 3.0


def test_loop_margin_confidence_scale():
    """loop_confidence: превышение порогов меньше 10 % — low, до 30 % — medium,
    дальше high (E-021); margin 0.0 значит «ровно на пороге»."""
    _, conf = water.loop_confidence(ratio=3.05, turn_deg=185.0, area_k=0.052)
    assert conf == "low"
    _, conf = water.loop_confidence(ratio=3.5, turn_deg=200.0, area_k=0.06)
    assert conf == "medium"
    _, conf = water.loop_confidence(ratio=6.0, turn_deg=300.0, area_k=0.2)
    assert conf == "high"
    m, _ = water.loop_confidence(ratio=3.0, turn_deg=180.0, area_k=0.05)
    assert m["ratio"] == pytest.approx(0.0, abs=1e-6)
    assert m["turn"] == pytest.approx(0.0, abs=1e-6)
    assert m["area"] == pytest.approx(0.0, abs=1e-6)


def test_loop_site_position_fields():
    """Положение участка — отдельное поле site_position: inside / outside_convex /
    outside_concave; петля — свойство русла, а не участка (R4)."""
    ring = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        ring.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    ring.append((125.0, -125.0))
    ring = np.array(ring)
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))
    assert inside is not None and inside["is_loop"] is True
    assert inside["site_position"] == "inside"
    outside = water._detect_loop(ring - np.array([0.0, -600.0]))
    assert outside is not None and outside["is_loop"] is True
    assert outside["site_position"].startswith("outside")


# --- водные врата (docs/calc/water_mouth.md) ---

def _grid_from_field(z_field, res=50.0, half=5000.0):
    """Сетка с участком в центре: DemGrid покрывает [-half, +half] по обеим осям,
    высоты задаёт z_field(расстояние от воды вдоль профиля)."""
    from affine import Affine
    from geosite.dem import DemGrid
    n = int(2 * half / res)
    xs = np.array([res * (i + 0.5) - half for i in range(n)])
    z_rows = []
    for j in range(n):
        z_rows.append(np.array([z_field(xs[i]) for i in range(n)], dtype="float32"))
    data = np.vstack(z_rows)
    return DemGrid(data, Affine(res, 0, -half, 0, -res, half), "EPSG:32630", res)


def test_mouth_closure_formula_monotone():
    """closure_index = enclosure / (1 + enclosure), монотонно в [0, 1)."""
    g = _grid_from_field(lambda d: 100.0 + abs(d) * math.tan(math.radians(30.0)))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.zeros(2))
    enc = m["enclosure"]
    assert enc is not None and enc > 0
    assert m["closure_index"] == pytest.approx(enc / (1.0 + enc), abs=1e-6)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_hill_is_max_over_profile_not_last_point():
    """Высота борта — максимум превышения над водой по всему профилю до конца
    замера, а не значение в последней точке (п.3 формулы)."""
    def z(d):
        rise = 25.0 * min(abs(d) / 500.0, 1.0)
        drop = 20.0 * min(max(abs(d) - 500.0, 0.0) / 2000.0, 1.0)
        return 100.0 + rise - drop

    g = _grid_from_field(z)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.zeros(2))
    assert m["left_hill_m"] >= 24.0, m
    assert m["right_hill_m"] >= 24.0, m


def test_mouth_confidence_high_when_enclosure_big():
    """closure_confidence: high при enclosure ≥ 0.2; без упора в предел low не
    ставится (П7 касается только упора и enclosure < 0.05)."""
    g = _grid_from_field(lambda d: 100.0 + abs(d) * math.tan(math.radians(30.0)))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.zeros(2))
    assert m["capped_sides"] == 0
    assert m["enclosure"] >= 0.2
    assert m["closure_confidence"] == "high"


def test_mouth_width_capped_flag_on_partial_limit():
    """capped_sides: 1 — ширина неполная: width_capped: true, уверенность low."""
    def z(d):
        return 100.0 + (25.0 * d / 300.0 if d > 0 else 0.0)

    g = _grid_from_field(z, half=4000.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.zeros(2))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["closure_confidence"] == "low"
    assert m["closure_index"] is not None


def test_mouth_flat_plane_is_null():
    """capped_sides: 2 — оба борта не найдены: closure_index: null, причина
    flat_valley (П1, П2)."""
    g = _grid_from_field(lambda d: 100.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.zeros(2))
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"
    assert m["width_capped"] is True and m["capped_sides"] == 2


# --- скрытая вода (README, E-013) ---

def test_culvert_kind_by_share_not_nearest_piece():
    """Труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска:
    поверхностная река с коротким тоннелем остаётся рекой."""
    covered = make("M", [(-0.10, 51.50), (-0.0995, 51.50)],
                   tags={"waterway": "river", "tunnel": "culvert"}, osm_id=1)
    open_part = make("M", [(-0.0994, 51.50), (-0.098, 51.50)], osm_id=2)
    merged = water.merge_by_name([covered, open_part], near=(51.50, -0.0995))
    assert len(merged) == 1
    assert merged[0].hidden_share is not None and merged[0].hidden_share < 0.8
    site_xy, to_geo = _site_frame(-0.0995, 51.50)
    coords = [to_geo((-27.0, 0.0)), to_geo((0.0, 0.0)), to_geo((160.0, 0.0))]
    merged[0].coords = coords
    metric = water.measure_feature(merged[0], site_xy=site_xy, lat=51.50, lon=-0.0995,
                                   epsg=32630, grid=None)
    assert metric.kind == "river", "река с коротким тоннелем не должна стать culvert"
    assert metric.visible is True


def test_hidden_share_is_share_of_length():
    """hidden_share — доля подземной длины всей линии, а не число кусков."""
    covered = make("F", [(-0.100, 51.50), (-0.0990, 51.50)],
                   tags={"waterway": "river", "tunnel": "culvert"}, osm_id=1)
    open_part = make("F", [(-0.0989, 51.50), (-0.0950, 51.50)], osm_id=2)
    merged = water.merge_by_name([covered, open_part])
    assert len(merged) == 1
    # скрыто ~0.001° широты (~111 м) из ~450 м → около 0.2, никак не 0.5
    assert merged[0].hidden_share == pytest.approx(0.2, abs=0.1)


# --- склейка (README, E-014, E-017) ---

def test_merge_area_and_line_with_same_name_stay_apart():
    """Контур водоёма и русло с тем же именем — разные объекты: склеенные в одну
    линию, они дают ложные слияния и скачки геометрии (E-017)."""
    river = make("Canal", [(-0.10, 51.50), (-0.098, 51.50)], osm_id=1)
    bank = make("Canal", [(0.0, 51.50), (0.002, 51.50), (0.002, 51.502), (0.0, 51.50)],
                kind="lake", tags={"natural": "water", "water": "canal"}, osm_id=2)
    bank.closed = True
    bank.geom = "area"
    merged = water.merge_by_name([river, bank])
    geoms = sorted(m.geom for m in merged)
    assert geoms == ["area", "line"], [(m.geom, m.name) for m in merged]


def test_merge_line_direction_follows_osm_majority():
    """Направление склеенной линии — как в OSM у большинства её метров: иначе
    вход/выход с приливным правилом смотрели в море наоборот."""
    a = make("R", [(-0.1000, 51.50), (-0.0995, 51.50)], osm_id=1)   # на восток, ~55 м
    b = make("R", [(-0.0994, 51.50), (-0.0989, 51.50)], osm_id=2)   # на восток, ~55 м
    c = make("R", [(-0.0988, 51.50), (-0.0987, 51.50)], osm_id=3)   # на восток, ~11 м
    merged = water.merge_by_name([a, b, c])
    assert len(merged) == 1
    assert merged[0].coords[0][0] < merged[0].coords[-1][0], "линия развёрнута против OSM"


def test_anonymous_pieces_are_not_merged():
    """Анонимные куски (без имени) не склеиваются вовсе."""
    a = make(None, [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=1)
    b = make(None, [(-0.0994, 51.50), (-0.098, 51.50)], osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2


# --- слияния (README, W3, E-017) ---

def test_confluences_exclude_area_features():
    """В слиянии участвуют только линии русла: пересечение двух берегов — не
    впадение (E-017)."""
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    bank1 = make("B1", [(0.0, 51.50), (0.01, 51.50), (0.01, 51.51), (0.0, 51.50)],
                 kind="lake", tags={"natural": "water"}, osm_id=21)
    bank1.closed = True
    bank1.geom = "area"
    bank2 = make("B2", [(0.0005, 51.50), (0.01, 51.505), (0.01, 51.51), (0.0, 51.50)],
                 kind="lake", tags={"natural": "water"}, osm_id=22)
    bank2.closed = True
    bank2.geom = "area"
    site = np.array(_tr().transform(-0.0975, 51.50))
    res = water.find_confluences([a, bank1, bank2], site_xy=site, epsg=32630, radius_m=5000)
    for key, items in res.items():
        assert items == [] or "osm-a" in key, (key, items)


def test_confluence_shared_node_counts():
    """Совпадающие концы линий (общий узел OSM, до 0.5 м) считаются слиянием,
    даже если сегменты не пересекаются."""
    a = make("A", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=11)
    b = make("B", [(-0.0950001, 51.500), (-0.095, 51.505)], osm_id=22)
    site = np.array(_tr().transform(-0.0975, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)
    found = [it for items in res.values() for it in items]
    assert found, "слияние по общему узлу потеряно"


def test_confluence_of_same_river_pieces_not_reported():
    """Куски одной реки, сходящиеся у острова, — не слияние: река не «впадает в
    себя» (E-014). Признак «одной реки» — одинаковое имя (key) кусков."""
    a = make("R", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=11, key="osm-r-river")
    b = make("R", [(-0.095, 51.500), (-0.090, 51.500)], osm_id=12, key="osm-r-river")
    site = np.array(_tr().transform(-0.095, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)
    assert all(items == [] for items in res.values()), res


# --- измерение русла (README «Обнимает или отворачивается», «Прямой участок») ---

def test_bend_inner_outer_by_curvature_center():
    """inner — участок внутри изгиба (со стороны центра кривизны), outer — снаружи."""
    site_xy, to_geo = _site_frame(0.0, 51.5)
    # дуга окружности радиусом 1000 м с центром в участке; участок внутри кривой
    ang = np.linspace(math.radians(200), math.radians(340), 60)
    arc = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    f = line("R", [to_geo(p) for p in arc], key="osm-r-river-1", hidden_share=0.0)
    metric = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.0,
                                   epsg=32630, grid=None)
    assert metric.bend == "inner", metric.bend
    assert metric.curvature_radius_m == pytest.approx(1000.0, rel=0.5)
    # тот же русло, участок за дугой по радиусу — вода «отворачивается»
    shifted = arc + np.array([0.0, 2000.0])
    f2 = line("R", [to_geo(p) for p in shifted], key="osm-r-river-2", hidden_share=0.0)
    metric2 = water.measure_feature(f2, site_xy=site_xy, lat=51.5, lon=0.0,
                                    epsg=32630, grid=None)
    assert metric2.bend == "outer", metric2.bend


def test_straight_at_site_requires_radius_over_5km():
    """Прямой участок у участка — радиус кривизны больше 5 км."""
    site_xy, to_geo = _site_frame(0.0, 51.5)
    ang = np.linspace(math.radians(200), math.radians(340), 60)
    pts = np.column_stack([8000.0 * np.cos(ang), 8000.0 * np.sin(ang)])
    f = line("R", [to_geo(p) for p in pts], key="osm-r-river-1", hidden_share=0.0)
    metric = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.0,
                                   epsg=32630, grid=None)
    assert metric.straight_at_site is True
    assert metric.bend_kind == "straight"


# --- контур водоёма (E-018) ---

def test_waterbody_has_no_river_fields():
    """У контура водоёма нет входа/выхода, изгиба, петли и направления по смыслу;
    речных нулей не пишем — «не считали» отличается от «посчитали и вышло 0»."""
    site_xy, to_geo = _site_frame(0.005, 51.505)
    ring = [to_geo((-350.0, -350.0)), to_geo((350.0, -350.0)),
            to_geo((350.0, 350.0)), to_geo((-350.0, 350.0)), to_geo((-350.0, -350.0))]
    f = line("Pond", ring, kind="lake", tags={"natural": "water"},
             key="osm-pond-lake-1", geom="area")
    metric = water.measure_feature(f, site_xy=site_xy, lat=51.505, lon=0.005,
                                   epsg=32630, grid=None)
    assert metric.geom == "area"
    assert metric.in_mountain is None and metric.out_mountain is None
    assert metric.bend is None and metric.loop is None
    assert metric.flow_chosen is None and metric.flow_confidence is None
    assert metric.water_mouth is None
    assert metric.area_m2 is not None and metric.area_m2 > 0
    assert metric.nearest_mountain is not None


def test_waterbody_site_inside():
    """У водоёма пишется сторона: участок внутри контура или нет."""
    site_xy, to_geo = _site_frame(0.005, 51.505)
    ring = [to_geo((-350.0, -350.0)), to_geo((350.0, -350.0)),
            to_geo((350.0, 350.0)), to_geo((-350.0, 350.0)), to_geo((-350.0, -350.0))]
    f = line("Pond", ring, kind="lake", tags={"natural": "water"},
             key="osm-pond-lake-1", geom="area")
    m_in = water.measure_feature(f, site_xy=site_xy, lat=51.505, lon=0.005,
                                 epsg=32630, grid=None)
    assert m_in.site_inside is True
    ring_out = [to_geo((650.0, -350.0)), to_geo((1350.0, -350.0)),
                to_geo((1350.0, 350.0)), to_geo((650.0, 350.0)), to_geo((650.0, -350.0))]
    f2 = line("Pond2", ring_out, kind="lake", tags={"natural": "water"},
              key="osm-pond2-lake-1", geom="area")
    m_out = water.measure_feature(f2, site_xy=site_xy, lat=51.505, lon=0.005,
                                  epsg=32630, grid=None)
    assert m_out.site_inside is False


# --- I-07b: причина совпадения гор входа и выхода (E-020) ---

def test_same_mountain_reason_culvert_excluded():
    """Скрытая вода (hidden_share ≥ 0.8) остаётся вне проверки I-07: у подземного
    русла вход и выход могут падать в один сектор, это не ошибка измерения."""
    site_xy, to_geo = _site_frame(0.005, 51.5)
    pts = [to_geo((-300.0, 0.0)), to_geo((0.0, 0.0)), to_geo((300.0, 0.0))]
    f = line("Fleet", pts, tags={"waterway": "river", "tunnel": "culvert"},
             key="osm-fleet-river-1", hidden=True, hidden_share=0.93)
    metric = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.005,
                                   epsg=32630, grid=None)
    assert metric.kind == "culvert"
    assert metric.same_mountain_reason is None


def test_flow_chosen_removed_when_course_outside_2km():
    """«Вне круга выборки»: русла в круге 2 км нет вовсе — in_mountain/out_mountain
    не пишутся, flow_chosen и уверенность убираются (I-07b, 7.4.0)."""
    site_xy, to_geo = _site_frame(0.0, 51.5)
    pts = [to_geo((-3000.0, 2300.0)), to_geo((0.0, 2300.0)), to_geo((3000.0, 2300.0))]
    f = line("R", pts, key="osm-r-river-1", hidden_share=0.0)
    metric = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.0,
                                   epsg=32630, grid=None)
    assert metric.length_2km_m == 0.0
    if metric.in_mountain == metric.out_mountain and metric.in_mountain is not None:
        assert metric.in_mountain is None, "горы не измерены — писать их нельзя"
        assert metric.flow_chosen is None
        assert metric.flow_confidence is None


# --- правило течения (README W4, П4) ---

def test_flow_rule_0_no_flow_for_canal_and_culvert():
    """У канала и трубы течения нет: rule 0, flow_chosen None, уверенность high."""
    site_xy, to_geo = _site_frame(0.005, 51.5)
    pts = [to_geo((-300.0, 0.0)), to_geo((300.0, 0.0))]
    canal = line("C", pts, kind="canal", tags={"waterway": "canal"},
                 key="osm-c-canal-1", hidden_share=0.0)
    m1 = water.measure_feature(canal, site_xy=site_xy, lat=51.5, lon=0.005,
                               epsg=32630, grid=None)
    assert m1.flow_rule == 0 and m1.flow_chosen is None and m1.flow_confidence == "high"
    culvert = line("T", pts, tags={"waterway": "river", "tunnel": "culvert"},
                   key="osm-t-river-2", hidden=True, hidden_share=1.0)
    m2 = water.measure_feature(culvert, site_xy=site_xy, lat=51.5, lon=0.005,
                               epsg=32630, grid=None)
    assert m2.kind == "culvert"
    assert m2.flow_rule == 0 and m2.flow_chosen is None


def test_flow_rule_1_explicit_direction_tag():
    """Явный тег direction/oneway в OSM решает направление: rule 1, high."""
    site_xy, to_geo = _site_frame(0.005, 51.5)
    pts = [to_geo((-300.0, 0.0)), to_geo((300.0, 0.0))]
    f = line("R", pts, tags={"waterway": "river", "direction": "forward"},
             key="osm-r-river-1", hidden_share=0.0)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.005,
                              epsg=32630, grid=None)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"
    assert m.flow_chosen == m.flow_osm_dir


def test_dem_direction_from_regression_not_two_points():
    """Направление течения по рельефу — регрессия высот по длине (±2 км), с
    dem_slope_snr; уклон записывается в м/км."""
    from affine import Affine
    from geosite.dem import DemGrid
    site_xy, to_geo = _site_frame(0.005, 51.5)
    x0, y0 = float(site_xy[0]), float(site_xy[1])
    res, half = 50.0, 6000.0
    n = int(2 * half / res)
    xs = x0 - half + res * (np.arange(n) + 0.5)
    ys = y0 + half - res * (np.arange(n) + 0.5)
    xx, yy = np.meshgrid(xs, ys)
    z = 500.0 - (xx - (x0 - half)) / 100.0        # −10 м/км к востоку
    g = DemGrid(z.astype("float32"),
                Affine(res, 0, x0 - half, 0, -res, y0 + half), "EPSG:32630", res)
    # линия начинается в участке и идёт на восток ~550 м, вниз по уклону
    pts_geo = [to_geo((550.0 * k / 79.0, 0.0)) for k in range(80)]
    f = line("R", pts_geo, key="osm-r-river-1", hidden_share=0.0)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.005,
                              epsg=32630, grid=g)
    assert m.dem_slope_m_per_km is not None, "рельеф задан — уклон должен быть измерен"
    assert m.dem_slope_m_per_km < 0, "высота падает к востоку (к концу линии)"
    assert m.dem_reason is None
    assert m.dem_slope_snr is not None and m.dem_slope_snr > 3.0
    assert m.flow_dem_dir == "downstream_toward_end"


# --- приливность (README W5) ---

def test_tidal_none_when_no_tag_and_no_table():
    """Нет ни тега OSM, ни записи в таблице — tidal: null, без догадок."""
    site_xy, to_geo = _site_frame(0.005, 51.5)
    pts = [to_geo((-300.0, 0.0)), to_geo((300.0, 0.0))]
    f = line("Совершенно Неизвестная Река", pts, tags={"waterway": "river"},
             key="osm-unknown-river-1", hidden_share=0.0)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.005,
                              epsg=32630, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


def test_tidal_from_osm_tag():
    """Приливность берётся из тега OSM `tidal`."""
    site_xy, to_geo = _site_frame(0.005, 51.5)
    pts = [to_geo((-300.0, 0.0)), to_geo((300.0, 0.0))]
    f = line("R", pts, tags={"waterway": "river", "tidal": "yes"},
             key="osm-r-river-1", hidden_share=0.0)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.005,
                              epsg=32630, grid=None)
    assert m.tidal is True
    assert m.tidal_source == "osm_tag"


# --- окно склейки и обрезка (README, E-011) ---

def test_measure_water_window_is_max_1_5r_12km():
    """Склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    import inspect
    sig = inspect.signature(water.measure_water)
    assert sig.parameters["window_factor"].default == 1.5
    assert sig.parameters["window_min_m"].default == 12000.0


def test_clip_near_boundary_point_is_on_circle():
    """Точки вне круга выбрасываются, но граница сохраняется точкой пересечения:
    «где вода пересекает радиус» не уезжает на длину шага."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    pieces = water.clip_near(pts, 12000.0)
    assert len(pieces) == 1
    assert abs(float(np.hypot(*pieces[0][0])) - 12000.0) < 1.0
    assert abs(float(np.hypot(*pieces[0][-1])) - 12000.0) < 1.0


def test_crossings_counted_on_clipped_boundary():
    """Пересечения круга 2 км находятся на границе, а не на последнем узле внутри:
    линия через участок даёт ровно два пересечения и угол ~180°."""
    site_xy, to_geo = _site_frame(0.02, 51.50)
    pts = [to_geo((-3000.0, 0.0)), to_geo((0.0, 0.0)), to_geo((3000.0, 0.0))]
    f = line("R", pts, key="osm-r-river-1", hidden_share=0.0)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.5, lon=0.02, epsg=32630, grid=None)
    assert m.crossings_2km == 2, m.crossings_2km
    assert m.crossing_angle_deg == pytest.approx(180.0, abs=5.0)


# --- одна река — одна запись (README, E-014) ---

def _stub_metric(mid, dist, coords, share=None):
    return WaterMetrics(
        id=f"osm-{mid}", name="R", kind="river", order=None, nearest_m=dist,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[],
        water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
        flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
        dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
        tidal=None, tidal_source=None, source="osm", coords=coords,
        hidden_share=share)


def test_one_entry_per_name_keeps_best_coverage():
    """Остаётся кусок, который покрывает больше всего русла в радиусе участка,
    а при равенстве — ближайший; число кусков пишется в pieces (E-014)."""
    stub = [(0.0, 51.50), (0.0005, 51.50)]        # ~55 м — стаб у шлюза
    long_piece = [(0.0, 51.50), (0.004, 51.50)]   # ~440 м — главное русло
    a = _stub_metric("a", 300.0, stub)
    b = _stub_metric("b", 460.0, long_piece)
    out = water._one_entry_per_name([a, b], site_xy=np.zeros(2), epsg=32630, radius_m=2000.0)
    assert len(out) == 1
    assert out[0].pieces == 2
    assert out[0].id == "osm-b", "выбран обрывок вместо главного русла"


def test_pieces_hidden_share_is_max():
    """Доля подземного участка берётся максимальной по кускам: если часть реки в
    трубе — это важно сказать."""
    a = _stub_metric("a", 300.0, [(0.0, 51.5), (0.001, 51.5)], 0.2)
    b = _stub_metric("b", 700.0, [(0.0, 51.5), (0.001, 51.5)], 0.95)
    out = water._one_entry_per_name([a, b])
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- вид куска (E-018) ---

def test_area_with_water_river_is_not_river_kind():
    """Вид описывает поверхность воды, а не русло: у контура с `water=river` это
    lake/dock/sea, а не river (E-018)."""
    assert water._kind_of({"natural": "water", "water": "river", "name": "Thames"}) == "lake"
    assert water._kind_of({"waterway": "riverbank"}) == "lake"
    assert water._kind_of({"natural": "water", "water": "dock"}) == "dock"
    assert water._kind_of({"natural": "water", "water": "sea"}) == "sea"


def test_geom_of_rules():
    """Площадью считается: замкнутый natural=water, riverbank, landuse=reservoir|basin,
    замкнутый waterway без area=no; всё остальное — линия."""
    assert water._geom_of({"natural": "water"}, True) == "area"
    assert water._geom_of({"natural": "water"}, False) == "area"
    assert water._geom_of({"waterway": "riverbank"}, False) == "area"
    assert water._geom_of({"landuse": "reservoir"}, True) == "area"
    assert water._geom_of({"waterway": "river"}, True) == "area"
    assert water._geom_of({"waterway": "river", "area": "no"}, True) == "line"
    assert water._geom_of({"waterway": "river"}, False) == "line"
    assert water._geom_of({"highway": "primary"}, True) == "line"


# --- вход русла в водоём (E-017, waterbody_links) ---

def test_waterbody_link_not_confluence():
    """Вход русла в водоём — не слияние: пишется отдельно в waterbody_links."""
    site_xy, to_geo = _site_frame(-0.0985, 51.503)
    river = make("Trib", [to_geo((-50.0, 0.0)), to_geo((110.0, 0.0))], osm_id=11)
    pond = make("Pond", [to_geo((110.0, 0.0)), to_geo((210.0, 0.0)), to_geo((210.0, 200.0)),
                         to_geo((110.0, 200.0)), to_geo((110.0, 0.0))],
                kind="lake", tags={"natural": "water"}, osm_id=21)
    pond.closed = True
    pond.geom = "area"
    links = water.find_waterbody_links([river, pond], site_xy=site_xy, epsg=32630,
                                       radius_m=8000)
    assert links.get(river.key), "вход русла в водоём не найден"
    entry = links[river.key][0]
    assert entry["kind"] == "enters_waterbody"
    assert "Pond" in entry["water"] or entry["water"] == pond.key


def test_small_ring_is_not_waterbody():
    """Контур меньше 2000 м² — не водоём, а щель в обводке: ссылок он не даёт."""
    site_xy, to_geo = _site_frame(-0.098, 51.502)
    tiny = make("Gap", [to_geo((0.0, 0.0)), to_geo((10.0, 0.0)), to_geo((10.0, 10.0)),
                        to_geo((0.0, 0.0))],
                kind="lake", tags={"natural": "water"}, osm_id=21)
    tiny.closed = True
    tiny.geom = "area"
    river = make("Trib", [to_geo((0.0, 0.0)), to_geo((50.0, 0.0))], osm_id=11)
    links = water.find_waterbody_links([river, tiny], site_xy=site_xy, epsg=32630,
                                       radius_m=8000)
    assert links.get(river.key) is None


# --- кеш и сеть (README) ---

def test_empty_overpass_response_is_not_cached(monkeypatch, tmp_path):
    """Пустой ответ не кешируем: «ноль элементов» у зеркала с частичным покрытием —
    факт о зеркале, а не о местности."""
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    calls = {"n": 0}

    def fake_ask(query, **kwargs):
        calls["n"] += 1
        return {"version": 0.6, "elements": []}

    monkeypatch.setattr(water, "_ask", fake_ask)
    monkeypatch.setattr(water, "relation_ways", lambda *a, **k: [])
    payload = water.fetch_raw(56.33, 44.01, 8000, allow_network=True)
    assert payload["elements"] == []
    assert calls["n"] == 1
    assert list((tmp_path / "cache").glob("water-*.json")) == [], "пустой ответ попал в кеш"


def test_fetch_raw_merges_relation_ways_without_duplicates(monkeypatch, tmp_path):
    """К воде добавляются куски рек из отношений; дубли по (type, id) не пишутся."""
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    base = {"version": 0.6, "elements": [
        {"type": "way", "id": 5, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": 44.0, "lat": 56.33}, {"lon": 44.01, "lat": 56.33}]}]}
    monkeypatch.setattr(water, "_ask", lambda *a, **k: base)
    monkeypatch.setattr(water, "relation_ways",
                        lambda *a, **k: [{"type": "way", "id": 5, "tags": {"name": "R"},
                                          "geometry": [{"lon": 44.0, "lat": 56.33}]}])
    payload = water.fetch_raw(56.33, 44.01, 8000, allow_network=True)
    ids = [(el["type"], el["id"]) for el in payload["elements"]]
    assert len(ids) == len(set(ids)) == 1


# --- зеркала Overpass (комментарий в коде, README) ---

class _FakeResp:
    def __init__(self, body: bytes):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_empty_answer_accepted_only_after_all_mirrors(monkeypatch):
    """Пустой ответ принимается только после того, как его дали все зеркала:
    у зеркала с частичным покрытием «ноль элементов» — пустая база, а не пустая вода."""
    mirrors = []
    monkeypatch.setattr(water, "MIRRORS", ["m1", "m2", "m3"])

    def fake_urlopen(req, timeout=None):
        mirrors.append(req.full_url)
        return _FakeResp(b'{"version": 0.6, "elements": []}')

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda s: None)
    payload = water._ask("query", retries=1)
    assert payload["elements"] == []
    assert mirrors == ["m1", "m2", "m3"], "опрошены не все зеркала"


def test_nonempty_answer_from_first_mirror_wins(monkeypatch):
    """Первый непустой ответ возвращается сразу, остальные зеркала не опрашиваются."""
    asked = []
    monkeypatch.setattr(water, "MIRRORS", ["m1", "m2"])

    def fake_urlopen(req, timeout=None):
        asked.append(req.full_url)
        return _FakeResp(b'{"version": 0.6, "elements": [{"type": "way", "id": 1}]}')

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    payload = water._ask("query")
    assert payload["elements"]
    assert asked == ["m1"]


def test_mirror_error_falls_through_to_next(monkeypatch):
    """Недоступное зеркало не завершает запрос: ответ берётся у следующего."""
    asked = []
    monkeypatch.setattr(water, "MIRRORS", ["m1", "m2"])

    def fake_urlopen(req, timeout=None):
        asked.append(req.full_url)
        if req.full_url == "m1":
            raise TimeoutError("зеркало в очереди")
        return _FakeResp(b'{"version": 0.6, "elements": [{"type": "way", "id": 1}]}')

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda s: None)
    payload = water._ask("query")
    assert payload["elements"]
    assert asked == ["m1", "m2"]


# --- геометрия изгиба (E-014) ---

def test_bend_center_symmetric_window_orientation_independent():
    """Центр кривизны не зависит от направления обхода линии: окно симметричное
    по длине дуги, а не по индексам (E-014)."""
    ang = np.linspace(0.0, math.pi / 2, 30)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    i = 15
    c1 = water._bend_center(pts, i)
    c2 = water._bend_center(pts[::-1].copy(), len(pts) - 1 - i)
    assert c1 is not None and c2 is not None
    assert np.hypot(*(c1 - c2)) < 5.0, (c1, c2)


def test_bend_center_on_straight_line_is_none_or_wide():
    """На ровном участке центр кривизны не выдумывается: радиус уходит за 5 км
    или остаётся None — тогда bend_kind: straight."""
    pts = np.array([[float(x), 0.0] for x in range(0, 10000, 50)])
    c = water._bend_center(pts, 100)
    if c is not None:
        radius = float(np.hypot(*(c - pts[100])))
        assert radius > 5000.0, radius
>>>
<<<FILE bugs.json
{}
>>>
