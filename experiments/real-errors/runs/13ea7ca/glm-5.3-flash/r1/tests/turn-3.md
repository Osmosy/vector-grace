<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 63237, "completion_tokens": 7090, "total_tokens": 70327, "prompt_tokens_details": {"cached_tokens": 58240}, "completion_tokens_details": {"reasoning_tokens": 2634}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00604175, "allowance": 0.00604175, "tokens": {"input": 4997, "output": 7090, "reasoning": 2634, "cache_read": 58240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к водному модулю (README «Вода», docs/calc/water_mouth.md, R2/R4/W1–W5).

Все тесты офлайн: сети нет, DEM — синтетические сетки, OSM — словари-фикстуры.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import geo, water
from geosite.water import MergedLine


def _line(key, name, kind, coords, tags=None, *, hidden=False, hidden_share=None):
    return MergedLine(key, name, kind, list(coords), 1, hidden,
                      hidden_share=hidden_share, tags=dict(tags or {}))


def _grid_centered(fn, *, n=281, res=50.0):
    """Сетка, у которой участок (начало координат метрик) — центр растра."""
    from affine import Affine
    from geosite.dem import DemGrid

    x0 = y0 = n * res / 2.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx - x0, yy - y0)          # fn работает в координатах относительно участка
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res), np.array([x0, y0])


def _mouth(fn, exit_pt, flow_pt):
    grid, site = _grid_centered(fn)
    return water._water_mouth(grid, np.asarray(exit_pt, float),
                              np.asarray(flow_pt, float), site)


# --- водные врата (docs/calc/water_mouth.md) ---

def test_mouth_width_is_distance_to_20m_rise_each_side():
    # требование W1: ширина долины — расстояние до подъёма борта на 20 м с каждой стороны
    fn = lambda x, y: 100.0 + np.minimum(np.abs(x), 100.0) * 0.4
    m = _mouth(fn, [0.0, 0.0], [0.0, -100.0])
    assert m["width_m"] == pytest.approx(200.0, abs=1.0)
    assert m["capped_sides"] == 0
    assert m["width_capped"] is False


def test_mouth_closure_index_in_half_open_unit_interval():
    # требование: closure_index монотонно в [0, 1) — значение 1.0 недостижимо по формуле
    fn = lambda x, y: 100.0 + np.abs(x) * 0.5
    m = _mouth(fn, [0.0, 0.0], [0.0, -100.0])
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_enclosure_is_mean_hill_over_half_width():
    # требование: enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2)
    fn = lambda x, y: 100.0 + np.minimum(np.abs(x), 200.0) * 0.3
    m = _mouth(fn, [0.0, 0.0], [0.0, -100.0])
    assert m["left_hill_m"] == pytest.approx(60.0, abs=5.0)
    assert m["right_hill_m"] == pytest.approx(60.0, abs=5.0)
    assert m["enclosure"] == pytest.approx(0.6, abs=0.05)


def test_mouth_capped_side_width_is_exactly_3km():
    # требование: борт не поднялся за 3 км → ширина стороны = 3 км (записанный предел,
    # а не измерение); обе стороны → closure_index null, причина flat_valley
    fn = lambda x, y: 100.0 + np.clip(np.abs(x) - 4000.0, 0, None) * 0.5
    m = _mouth(fn, [0.0, 0.0], [0.0, -100.0])
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0, abs=1.0)
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"
    assert m["width_capped"] is True


def test_mouth_confidence_low_when_enclosure_below_0p05():
    # требование (П7): enclosure < 0.05 → уверенность low, даже без упора в предел
    fn = lambda x, y: 100.0 + np.abs(x) * 0.01
    m = _mouth(fn, [0.0, 0.0], [0.0, -100.0])
    if m["capped_sides"] == 0:
        assert m["enclosure"] < 0.05
        assert m["closure_confidence"] == "low"


def test_mouth_hill_is_max_over_profile_not_value_at_stop():
    # требование: высота борта — максимум превышения по всему профилю до конца замера
    fn = lambda x, y: 100.0 + np.clip(np.abs(x), 0, 300.0) * (25.0 / 300.0)
    m = _mouth(fn, [0.0, 0.0], [0.0, -100.0])
    assert m["left_hill_m"] == pytest.approx(25.0, abs=2.0)
    assert m["right_hill_m"] == pytest.approx(25.0, abs=2.0)


def test_mouth_mountain_is_bearing_of_exit_point():
    # требование: водные врата — где вода уходит из круга 8 км; гора — по азимуту точки выхода
    fn = lambda x, y: 100.0 + np.abs(x) * 0.3
    m = _mouth(fn, [6000.0, 0.0], [0.0, 0.0])
    assert m is not None
    assert m["mountain"] == geo.mountain_name(90.0)


# --- петля и изгиб (README W2, R4) ---

def test_loop_requires_ratio_turn_and_area_together():
    # требование W2: петля — только при ratio ≥ 3 И поворот ≥ 180° И площадь ≥ 0.05·gap²;
    # синусоида даёт изгибы, но не петлю
    x = np.linspace(0, 24000, 481)
    pts = np.column_stack([x - 12000, 2000.0 * np.sin(x / 3000.0)])
    loop = water._detect_loop(pts)
    assert loop is None or loop["is_loop"] is False


def test_loop_is_property_of_channel_not_site():
    # требование R4: петля — свойство русла; положение участка не меняет ratio/turn/is_loop
    ring = np.array([(1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a)))
                     for a in np.linspace(0, 2 * math.pi, 120)])
    ring = np.vstack([ring, [125.0, -125.0]])
    a = water._detect_loop(ring - np.array([0.0, 1200.0]))
    b = water._detect_loop(ring - np.array([0.0, -600.0]))
    assert a["is_loop"] and b["is_loop"]
    assert a["ratio"] == b["ratio"]
    assert a["turn_deg"] == b["turn_deg"]
    assert a["site_position"] in {"inside", "outside_convex", "outside_concave"}
    assert b["site_position"] in {"inside", "outside_convex", "outside_concave"}


# --- приливность и правило течения (README W4/W5) ---

def test_flow_rule_1_explicit_direction_tag():
    # требование: явный тег direction решает направление с высокой уверенностью (правило 1)
    f = _line("osm-river-1", "R", "river", [(-0.10, 51.50), (-0.097, 51.50)],
              {"waterway": "river", "direction": "down"})
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"
    assert m.flow_chosen == "downstream_toward_end"


def test_flow_rule_0_no_flow_for_canal_and_culvert():
    # требование: у канала и трубы течения нет — flow_chosen None, правило 0
    for hidden, kind, tags in ((False, "canal", {"waterway": "canal"}),
                               (True, "river", {"waterway": "river"})):
        f = _line("osm-x-1", "X", kind, [(-0.10, 51.50), (-0.097, 51.50)], tags,
                  hidden=hidden, hidden_share=1.0 if hidden else None)
        site = water.to_utm([(-0.10, 51.50)], 32630)[0]
        m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
        assert m.flow_chosen is None
        assert m.flow_rule == 0


def test_in_out_mountains_follow_chosen_flow_direction():
    # требование: 來水 — вход в круг 2 км выше по течению, 去水 — выход ниже;
    # русло запад→восток через участок, течение к востоку → разные горы
    f = _line("osm-river-1", "R", "river",
              [(-0.135, 51.50), (-0.100, 51.50), (-0.065, 51.50)], {"waterway": "river"})
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.crossings_2km >= 2
    assert m.in_mountain != m.out_mountain


def test_crossings_counted_for_invariant_i07():
    # требование I-07: crossings_2km — число пересечений водотоком круга 2 км;
    # < 2 — водоток не пересекает участок, а начинается/кончается рядом.
    # Прямой участок русла с редкими узлами (оба узла дальше 2 км) тоже дважды
    # пересекает круг — это обычная геометрия OSM, а не экзотика.
    f = _line("osm-river-1", "R", "river",
              [(-0.135, 51.50), (-0.065, 51.50)], {"waterway": "river"})
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.crossings_2km == 2
    f2 = _line("osm-river-2", "R2", "river",
               [(-0.099, 51.50), (-0.065, 51.50)], {"waterway": "river"})
    m2 = water.measure_feature(f2, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m2.crossings_2km == 1


# --- скрытая вода (README, R2) ---

def test_visible_false_when_hidden_share_ge_08():
    # требование: hidden_share ≥ 0.8 → kind culvert, visible false — свойство всей линии
    f = _line("osm-h-river", "H", "river", [(-0.100, 51.50), (-0.098, 51.50)],
              {"waterway": "river"}, hidden_share=0.8)
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_visible_true_when_hidden_share_below_08():
    f = _line("osm-h2-river", "H2", "river", [(-0.100, 51.50), (-0.098, 51.50)],
              {"waterway": "river"}, hidden_share=0.79)
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)
    assert m.kind == "river"
    assert m.visible is True


# --- прямолинейность у участка (README) ---

def test_straight_at_site_requires_radius_over_5km_and_near():
    # требование: «прямой участок у участка» — радиус кривизны больше 5 км и вода рядом
    f = _line("osm-river-1", "R", "river",
              [(-0.105, 51.50), (-0.100, 51.50), (-0.095, 51.50)], {"waterway": "river"})
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.straight_at_site is True
    f2 = _line("osm-river-2", "B", "river",
               [(-0.105, 51.50), (-0.100, 51.50), (-0.100, 51.504), (-0.096, 51.504)],
               {"waterway": "river"})
    m2 = water.measure_feature(f2, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m2.straight_at_site is False


# --- склейка (README: линии склеиваются по имени, потом измеряются) ---

def test_merge_respects_max_gap_150m():
    # требование: сшивка только если разрыв между концами не больше 150 м
    a = _line("osm-r-1", "R", "river", [(-0.100, 51.50), (-0.0995, 51.50)])
    b = _line("osm-r-2", "R", "river", [(-0.0994, 51.50), (-0.099, 51.50)])
    assert len(water.merge_by_name([a, b])) == 1
    c = _line("osm-r-3", "R", "river", [(-0.0940, 51.50), (-0.0935, 51.50)])
    assert len(water.merge_by_name([a, c])) == 2


def test_one_entry_per_name_keeps_nearest_and_max_hidden_share():
    # требование: одна река — одна запись; остаётся ближайший кусок,
    # hidden_share — максимум по кускам, visible пересчитывается
    from geosite.water import WaterMetrics

    def metric(mid, nearest, share):
        return WaterMetrics(mid, "Fleet", "river", None, nearest, None, None, None, None,
                            None, False, [], None, None, None, None, None, None, None,
                            None, None, None, None, None, None, "osm",
                            hidden_share=share, visible=(share is None or share < 0.8))
    out = water._one_entry_per_name([metric("a", 900.0, 0.2), metric("b", 400.0, 0.95)])
    assert len(out) == 1
    assert out[0].nearest_m == 400.0
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- слияния (W3) ---

def test_confluence_dedupe_by_distance_and_partner():
    # требование: точки одной пары ближе 50 м схлопываются в одну запись
    items = [{"with": "A", "dist_m": 100.0, "mountain": "子", "kind": "confluence"},
             {"with": "A", "dist_m": 120.0, "mountain": "子", "kind": "confluence"},
             {"with": "B", "dist_m": 110.0, "mountain": "丑", "kind": "confluence"}]
    out = water._dedupe_confluences(items)
    assert len(out) == 2
    assert {o["with"] for o in out} == {"A", "B"}


def test_confluences_not_reported_beyond_radius():
    # требование: слияние дальше радиуса участка в пакет не попадает
    from pyproj import Transformer

    a = _line("osm-a-river", "A", "river", [(-0.11, 51.50), (-0.09, 51.50)])
    b = _line("osm-b-river", "B", "river", [(-0.085, 51.505), (-0.085, 51.495)])
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=1000.0)
    a_key = [k for k in res if "a" in k][0]
    assert res[a_key] == []
>>>

<<<FILE bugs.json
{
  "test_crossings_counted_for_invariant_i07": "water._crossings_with_circle пропускает отрезок, у которого ОБА конца вне круга, но который проходит через круг хордой (предварительная проверка (da-r)*(db-r)>0 → continue). Прямой участок русла с узлами только за пределами 2 км — обычная геометрия OSM — даёт crossings_2km=0 вместо 2, а водные врата (круг 8 км) и вход/выход 來水/去水 (круг 2 км) молча выпадают в запасной путь «по концам линии». Требование I-07/README: crossings_2km — число пересечений круга, а не число узлов внутри него."
}
>>>
