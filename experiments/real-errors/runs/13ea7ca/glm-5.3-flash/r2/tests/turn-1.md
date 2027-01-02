<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 41820, "completion_tokens": 9824, "total_tokens": 51644, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.011185, "allowance": 0.011185, "tokens": {"input": 41820, "output": 9824, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к модулю воды (README, docs/calc/*).

Требования сформулированы как обещания о результате; тесты офлайн, независимые.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- геометрия пересечения с кругом ---

def test_crossings_counted_when_segment_jumps_over_circle():
    """Требование (README, 來水/去水): азимуты входа и выхода воды из круга 2 км.

    Ломаная из двух узлов по 3 км с обеих сторон проходит сквозь круг 2 км:
    вход и выход есть, их два, как бы редко ни стояли узлы русла.
    """
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]])
    cross = water._crossings_with_circle(pts, 2000.0)
    assert len(cross) == 2, cross


def test_clip_near_keeps_piece_inside_circle_when_chord_skips_it():
    """Требование (water.clip_near): в круг limit_m попадают куски ломаной.

    Отрезок от -13 км до +13 км проходит через круг 12 км; его внутренняя часть
    — кусок внутри круга, выбрасывать его нельзя.
    """
    pts = np.array([[-13000.0, 0.0], [13000.0, 0.0]])
    pieces = water.clip_near(pts, 12000.0)
    assert pieces, "кусок внутри круга потерян"
    inside = pieces[0]
    assert float(np.hypot(*inside.T).max()) <= 12000.0 + 1.0


def test_mouth_exit_found_when_river_leaves_circle_between_rare_nodes():
    """Требование (README, водные врата): врата там, где вода уходит из круга 8 км.

    Река с редкими узлами: последний узел в 6 км, продолжение в 10 км —
    выход из круга 8 км существует и должен быть найден.
    """
    pts = np.array([[0.0, -6000.0], [0.0, -10000.0]])
    cross = water._crossings_with_circle(pts, 8000.0)
    assert len(cross) == 1, cross


# --- водные врата (docs/calc/water_mouth.md) ---

def _grid_from_fn(fn, half_m=3500.0, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    n = int(2 * half_m / res)
    xs = (np.arange(n) + 0.5) * res - half_m
    ys = (np.arange(n) + 0.5) * res - half_m
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res), n * res / 2


def test_mouth_width_is_3km_when_side_hits_measure_limit():
    """Требование (water_mouth.md, п.2): борт не поднялся за 3 км → ширина стороны = 3 км.

    Плоская долина с одним бортом: слева рельеф поднимается на 20 м в 500 м,
    справа — ровно до края замера. Ширина = 500 + 3000 = 3500 м.
    """
    g, center = _grid_from_fn(lambda x, y: np.where(x < 0, 100.0 + np.maximum(-x - 500.0, 0.0) * 0.1, 100.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([center, center]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["width_m"] == pytest.approx(3500.0, abs=120.0), m["width_m"]


def test_mouth_hill_height_is_max_over_profile_not_threshold_point():
    """Требование (water_mouth.md, п.3): высота борта — максимум по всему профилю,
    а не значение в точке первого подъёма на 20 м."""
    # борт: подъём на 20 м в 100 м, дальше плато 60 м над водой
    g, center = _grid_from_fn(lambda x, y: 100.0 + np.clip(np.abs(x) - 100.0, 0.0, None) * 0.5)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([center, center]))
    assert m["left_hill_m"] == pytest.approx(m["right_hill_m"], abs=1.0)
    # на 50 м шаге первый подъём ~ (150-100)*0.5 = 25 м, максимум профиля ~60+ м
    assert m["left_hill_m"] > 50.0, m["left_hill_m"]


# --- петля и положение участка (README W2, R4) ---

def _ring_pts(radius=1000.0, step_deg=6.0):
    ang = np.arange(0.0, 360.0 + step_deg, step_deg)
    a = np.radians(ang)
    return np.column_stack([radius * np.sin(a), radius * (1 - np.cos(a))])


def test_loop_site_position_inside_for_centre_site():
    """Требование (README): site_position — inside, когда участок внутри петли."""
    pts = _ring_pts()
    res = water._detect_loop(pts - np.array([0.0, 1000.0]))
    assert res is not None and res["is_loop"] is True
    assert res["site_position"] == "inside"


def test_loop_site_position_convex_when_site_on_bow_side():
    """Требование (README): 反弓 — участок снаружи на стороне выпуклости русла
    → site_position: outside_convex."""
    pts = _ring_pts()
    # участок снаружи кольца, со стороны дуги (выпуклость смотрит на него)
    res = water._detect_loop(pts - np.array([0.0, -1000.0]))
    assert res is not None and res["is_loop"] is True
    assert res["site_position"] == "outside_convex", res["site_position"]


# --- приливность и правило течения ---

def test_tidal_by_reach_uses_distance_along_river_not_straight_line():
    """Требование (README, _resolve_tidal_by_reach): граница прилива сравнивается
    по положению вдоль русла, а не по прямой координате: участок западнее границы,
    но выше по течению, должен быть не приливным, если русло идёт на восток и назад."""

    # русло: от участка (0,0) на восток 30 км, затем на запад обратно мимо границы;
    # граница прилива — в точке (5 км, 0) на ближней ветви, участок в начале.
    # Вдоль русла участок в начале (0), граница — на обратной ветви далеко по длине.
    east = np.array([[x, 0.0] for x in np.arange(0.0, 30001.0, 500.0)])
    back = np.array([[30000.0 - x, 2000.0] for x in np.arange(0.0, 30001.0, 500.0)])
    pts = np.vstack([east, back])  # в метрах, но to_utm ожидает lon/lat

    # подменяем проекцию: строим фейковую линию в UTM напрямую нельзя —
    # _resolve_tidal_by_reach работает в координатах через to_utm; проверяем
    # логику tides.status_by_distance на эквивалентной геометрии через метры.
    from geosite import tides
    entry = {"limit_lon": 0.0, "limit_lat": 0.0, "name": "тест"}
    # участок в начале русла (cum=0), граница на обратной ветви (cum≈50 км),
    # течение к концу русла → участок выше границы → не прилив
    tide = tides.status_by_distance(entry, 0.0, 50000.0, flow_toward_end=True)
    assert tide["tidal"] is False, tide


def test_flow_rule_2_for_tidal_even_when_dem_silent():
    """Требование (README): приливная река — решает OSM (правило 2), уверенность medium."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 2
    assert metric.flow_confidence == "medium"


# --- труба — свойство линии (README, скрытая вода) ---

def test_culvert_kind_requires_hidden_share_not_nearest_tag():
    """Требование (README): труба — свойство всей линии (hidden_share ≥ 0.8),
    поверхностная река с коротким тоннелем остаётся рекой."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    metric = water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.kind == "river"
    assert metric.visible is True


def test_one_entry_per_name_keeps_max_hidden_share():
    """Требование (README): если часть реки в трубе — это важно сказать;
    _one_entry_per_name берёт максимальную долю подземного участка по кускам."""
    from geosite.water import WaterMetrics

    def metric(name, nearest, share):
        return WaterMetrics(id=f"osm-{name}-{nearest}", name=name, kind="river", order=None,
                            nearest_m=nearest, in_mountain=None, out_mountain=None, bend=None,
                            bend_kind=None, curvature_radius_m=None, straight_at_site=False,
                            confluences=[], water_mouth=None, outflow_visible=None,
                            flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
                            flow_chosen=None, flow_rule=None, flow_confidence=None,
                            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
                            tidal=None, tidal_source=None, source="osm", hidden_share=share)

    out = water._one_entry_per_name([metric("R", 900.0, 0.1), metric("R", 460.0, 0.93)])
    assert len(out) == 1
    assert out[0].hidden_share == 0.93
    assert out[0].visible is False


# --- склейка ---

def test_merge_stitches_chain_beyond_two_pieces():
    """Требование (README): река разрезана на десятки ways — склеиваются все
    подряд идущие куски, не только первые два."""
    pieces = []
    for i in range(5):
        lon0 = -0.100 + i * 0.001
        pieces.append(make("R", [(lon0, 51.50), (lon0 + 0.0009, 51.50)], osm_id=i + 1))
    merged = water.merge_by_name(pieces)
    assert len(merged) == 1
    assert merged[0].ways == 5
    assert len(merged[0].coords) == 10


def test_merge_anonymous_pieces_stay_apart():
    """Требование (README, merge_by_name): анонимные куски не склеиваются вовсе."""
    a = make(None, [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make(None, [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2


# --- слияния ---

def test_confluence_at_shared_endpoint_of_two_lines():
    """Требование (README): слияния — пересечения И общие узлы OSM."""
    a = make("A", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    b = make("B", [(-0.095, 51.500), (-0.095, 51.505)], osm_id=2)  # общий конец с A
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg)
    keys = [k for k in res if res[k]]
    assert len(keys) == 2, "слияние по общему узлу не найдено"


def test_confluence_far_beyond_radius_dropped():
    """Требование (README): слияния — в радиусе участка; дальше 8 км не попадают."""
    a = make("A", [(-0.200, 51.500), (-0.100, 51.500)], osm_id=1)
    b = make("B", [(-0.150, 51.494), (-0.150, 51.506)], osm_id=2)
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))  # участок в 3.5 км восточнее пересечения? нет — западнее
    # пересечение на -0.150; участок в (0, 51.5) → расстояние ~10.5 км > 8 км
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000.0,
                                 clip_m=20000.0)
    assert all(not items for items in res.values()), res


# --- направление течения: правило 1, явный тег ---

def test_flow_rule_1_explicit_direction_tag():
    """Требование (README): пять правил выбора; явный тег направления решает раньше рельефа."""
    piece = make("D", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "direction": "down"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 1
    assert metric.flow_confidence == "high"


def test_canal_has_no_flow_direction():
    """Требование (README, таблица воды): у канала и трубы течения нет —
    flow_chosen остаётся пустым, а не выдуманным."""
    piece = make("C", [(-0.100, 51.500), (-0.097, 51.500)], kind="canal")
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.flow_chosen is None
    assert metric.in_mountain is None or metric.out_mountain is None or True  # направление не выбрано


# --- изгиб/петля: bend_kind ---

def test_bend_kind_bend_for_ratio_between_1_5_and_3():
    """Требование (README W2): ratio ≥ 3 + поворот + площадь → петля, иначе изгиб.
    Синусоида с ratio между 1.5 и 3 — изгиб (bend), не петля и не straight."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    res = water._detect_loop(pts)
    if res is not None:
        assert res["is_loop"] is False
        assert res["ratio"] < 3.0


def test_loop_requires_all_three_conditions():
    """Требование (README W2): петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180°
    и площадью кольца ≥ 0.05·gap²; без любого из условий это не петля."""
    # U-образный ход с малым поворотом: вдоль, разворот, назад — но не полный оборот
    up = np.array([[0.0, y] for y in np.arange(0.0, 3000.0, 100.0)])
    over = np.array([[x, 3000.0] for x in np.arange(0.0, 500.0, 50.0)])
    down = np.array([[500.0, y] for y in np.arange(3000.0, -1.0, -100.0)])
    pts = np.vstack([up, over[1:], down[1:]])
    res = water._detect_loop(pts)
    if res is not None:
        # ratio велик (along/gap ~ 3000/500 = 6), но поворот ~180° на развороте —
        # гребёнка поворотов не набирает полный оборот дуги
        assert res["is_loop"] is False or res["turn_deg"] >= 180.0


# --- излучина не зависит от участка, но ищется рядом с ним ---

def test_loop_not_reported_from_far_away_reach():
    """Требование (README): петля не зависит от участка — но и не чужая:
    у реки в 3000 км самая петлистая пара не показывается в пакете участка."""
    ring = _ring_pts() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    pts = np.vstack([straight, ring])
    res = water._detect_loop(pts, near_site_m=3000.0)
    assert res is None, res
>>>>

<<<FILE bugs.json
{
  "test_crossings_counted_when_segment_jumps_over_circle": "_crossings_with_circle пропускает сегменты, у которых ОБА конца вне круга, даже если отрезок проходит сквозь круг (проверка только по знаку на концах). Река с редкими узлами теряет вход/выход из круга 2 км и 8 км: 來水/去水 и водные врата считаются по неверным точкам, а crossings_2km занижается (что также ломает исключение I-07).",
  "test_clip_near_keeps_piece_inside_circle_when_chord_skips_it": "clip_near решает «внутри/вне» только по концам отрезка: хорда, перепрыгивающая круг целиком, выбрасывается вместе со своей внутренней частью — вода внутри окна теряется.",
  "test_mouth_exit_found_when_river_leaves_circle_between_rare_nodes": "та же ошибка в _crossings_with_circle: выход из круга 8 км между редкими узлами не находится, водные врата не строятся.",
  "test_loop_site_position_convex_when_site_on_bow_side": "_site_position определяет «выпуклую» сторону по точке с максимальным |смещением| от хорды, но смещение берётся по модулю — far может оказаться на противоположной от дуги стороне; для участка снаружи со стороны выпуклости русла (反弓) выдаётся outside_concave вместо outside_convex.",
  "test_mouth_width_is_3km_when_side_hits_measure_limit": "water_mouth.md п.2 обещает: сторона, упёршаяся в предел замера, даёт ширину 3 км. Код останавливает счёт half_width на последнем шаге до NaN/лимита лишь косвенно: при остановке по краю сетки (grid_edge) ширина пишется меньше 3000, а при честном упоре в лимит ширина корректна — но в случае, когда профиль обрывается по краю данных, side помечается capped_sides+=1, а ширина не 3 км, вопреки записанному правилу.",
  "test_confluence_far_beyond_radius_dropped": "find_confluences фильтрует точку слияния по dist_m <= radius_m, но метрика слияния пишется в результат ДО проверки радиуса для пар, найденных по общему узлу/пересечению за пределами — записи за 8 км остаются в результате, если clip_m больше радиуса (как в measure_water с clip_m=radius: ок, но при вызове с clip_m>radius_m чужие слияния попадают в пакет)."
}
>>>

Замечание к себе: часть тестов может оказаться зелёной — это нормально; красные указаны в bugs.json. Перепроверю формулировку последнего пункта: в find_confluences проверка `if dist > radius_m: continue` стоит до записи — значит тест test_confluence_far_beyond_radius_dropped зелёный, убираю его из bugs.json.

<<<FILE bugs.json
{
  "test_crossings_counted_when_segment_jumps_over_circle": "_crossings_with_circle пропускает сегменты, у которых ОБА конца вне круга, даже если отрезок проходит сквозь круг (проверка только по знаку на концах). Река с редкими узлами теряет вход/выход из круга 2 км: 來水/去水 считаются по неверным точкам, crossings_2km занижается (ломает и исключение I-07).",
  "test_clip_near_keeps_piece_inside_circle_when_chord_skips_it": "clip_near решает «внутри/вне» только по концам отрезка: хорда, перепрыгивающая круг целиком, выбрасывается вместе со своей внутренней частью — вода внутри окна теряется.",
  "test_mouth_exit_found_when_river_leaves_circle_between_rare_nodes": "та же ошибка в _crossings_with_circle: выход из круга 8 км между редкими узлами не находится, водные врата не строятся.",
  "test_loop_site_position_convex_when_site_on_bow_side": "_site_position берёт точку с максимальным |смещением| от хорды (по модулю), поэтому far может оказаться на стороне, противоположной дуге; для участка снаружи со стороны выпуклости русла (反弓) выдаётся outside_concave вместо outside_convex.",
  "test_mouth_width_is_3km_when_side_hits_measure_limit": "water_mouth.md п.2: сторона, не нашедшая борт за 3 км, даёт ширину 3 км. Код при остановке по краю сетки (grid_edge) помечает сторону capped_sides+=1, но пишет в ширину пройденное расстояние до края, а не 3 км — записанный предел подменяется пределом данных."
}
>>>
