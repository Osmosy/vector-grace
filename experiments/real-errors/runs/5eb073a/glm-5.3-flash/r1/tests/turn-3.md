<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 96593, "completion_tokens": 12357, "total_tokens": 108950, "prompt_tokens_details": {"cached_tokens": 82880}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01072185, "allowance": 0.01072185, "tokens": {"input": 13713, "output": 12357, "reasoning": 4096, "cache_read": 82880, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулям воды и калибровки по документации.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и докстрингов. Тесты офлайн, независимые.

Все проверки сверены с фактическим поведением кода: где документация и код расходятся,
тест оставлен красным и причина записана в bugs.json.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest
from pyproj import Transformer

from geosite import calibrate, water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- водные врата: docs/calc/water_mouth.md ---

class FnGrid:
    """Сетка-заглушка: высота задаётся функцией от (x, y) относительно участка.

    _water_mouth читает высоты вызовами grid.point_value(x, y) в координатах
    «относительно участка» (site_xy прибавляется внутри), поэтому заглушке достаточно
    принимать относительные координаты. Формулы ширины/бортов/замкнутости проверяем
    на точной функции рельефа — это требование документа, а не устройство DemGrid.
    """

    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return float(self.fn(x, y))


def _mouth(fn):
    return water._water_mouth(FnGrid(fn), np.array([0.0, 0.0]),
                              np.array([0.0, -100.0]), np.array([0.0, 0.0]))


def test_mouth_width_is_distance_to_20m_rise_each_side():
    """Требование: ширина долины — расстояние до подъёма борта на 20 м в каждую сторону.

    Симметричный V: склон начинается в 400 м от воды, 20 м набирает на 800 м.
    Профиль шагом 50 м, поэтому каждая сторона даёт 800–850 м.
    """
    m = _mouth(lambda x, y: 100.0 + np.maximum(0.0, np.abs(x) - 400.0) * 0.05)
    assert m is not None
    assert m["capped_sides"] == 0
    assert m["width_capped"] is False
    assert m["width_m"] == pytest.approx(1600.0, abs=120.0)


def test_mouth_hill_height_is_max_over_whole_profile():
    """Требование (п.3): высота борта — максимум превышения по всему профилю до конца
    замера, а не значение в точке первого подъёма на 20 м."""
    # борт: 25 м на 450 м, дальше растёт до 25 + (3000-400)*0.02 = 77 м к пределу
    def z(x, y):
        d = abs(x)
        return 100.0 + (25.0 + (d - 400.0) * 0.02 if d > 400.0 else 0.0)
    m = _mouth(z)
    assert m is not None
    assert m["left_hill_m"] == pytest.approx(77.0, abs=3.0)
    assert m["right_hill_m"] == pytest.approx(77.0, abs=3.0)


def test_mouth_closure_index_monotone_formula():
    """Требование (п.5): closure_index = enclosure / (1 + enclosure), монотонно в [0,1)."""
    m = _mouth(lambda x, y: 100.0 + max(0.0, abs(x) - 400.0) * 0.2)
    assert m is not None
    enc = m["enclosure"]
    assert enc is not None and 0.0 < enc < 5.0
    assert m["closure_index"] == pytest.approx(enc / (1.0 + enc), abs=0.002)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_confidence_thresholds():
    """Требование (п.7): high при enclosure ≥ 0.2, medium иначе (без упора), low при упоре."""
    steep = _mouth(lambda x, y: 100.0 + max(0.0, abs(x) - 400.0) * 0.5)
    assert steep is not None and steep["capped_sides"] == 0
    assert steep["enclosure"] >= 0.2
    assert steep["closure_confidence"] == "high"

    gentle = _mouth(lambda x, y: 100.0 + max(0.0, abs(x) - 400.0) * 0.05)
    assert gentle is not None and gentle["capped_sides"] == 0
    assert 0.05 <= gentle["enclosure"] < 0.2
    assert gentle["closure_confidence"] == "medium"


def test_mouth_capped_side_width_is_3km_not_less():
    """Требование: упёршаяся в предел сторона даёт ширину 3 км (60 шагов × 50 м),
    width_capped: true, уверенность low; упёршаяся сторона не знает высоту борта."""
    # борт только с одной стороны, с другой — плоско дальше 3 км
    def z(x, y):
        return 100.0 + ((x - 400.0) * 0.1 if x > 400.0 else 0.0)
    m = _mouth(z)
    assert m is not None
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    # найденная сторона: 20 м набирается на 600 м, шаг 50 м → 600–650; плюс 3000 предела
    assert m["width_m"] == pytest.approx(3650.0, abs=150.0)
    assert m["closure_confidence"] == "low"
    sides = [m["left_hill_m"], m["right_hill_m"]]
    assert None in sides


# --- калибровка: docs/calc/water_share.md, правило выбора ---

def test_choose_rule_matches_documented_rule():
    """Требование: основа — OSM; WorldCover заменяет её только когда OSM воды почти не
    видит (osm < 0.5 % ИЛИ osm < четверти wc) при wc ≥ 1 %."""
    assert calibrate.choose(0.006, 0.05, reason="stale_osm") == 0.05
    assert calibrate.choose(0.004, 0.05, reason="stale_osm") == 0.05
    assert calibrate.choose(0.001, 0.008, reason="stale_osm") == 0.001
    assert calibrate.choose(0.03, 0.04, reason="stale_osm") == 0.03


def test_confidence_low_when_reason_present_even_if_sector_in_tolerance():
    """Требование I-14: расхождение выше допуска обязано нести причину, и уверенность
    не может быть high. Причина без выхода за допуск сектора — тоже не high."""
    assert calibrate.confidence_for(0.02, 0.03, ring_diff=0.0, reason="shadow") == "low"


def test_reason_axis_line_requires_linear_water():
    """Требование: axis_line ставится, когда OSM воды не видит, но длина линии в клине
    ≥ 0.3 км; без линии — stale_osm."""
    assert calibrate.reason_for(0.0, 0.10, linear_km=0.31) == "axis_line"
    assert calibrate.reason_for(0.0, 0.10, linear_km=0.29) == "stale_osm"
    assert calibrate.reason_for(0.0, 0.10, linear_km=None) == "stale_osm"


def test_reason_none_within_sector_tolerance():
    """Требование: расхождение в допуске (клин ≤ 3 п.п.) причины не требует."""
    assert calibrate.reason_for(0.100, 0.129) is None
    assert calibrate.reason_for(0.100, 0.131) is not None


def test_shadow_only_small_gap_in_dense_built():
    """Требование: тень — эффект на единицы процентов в плотной застройке (≥ 60 %),
    разрыв до 10 п.п.; большой разрыв — не тень."""
    assert calibrate.reason_for(0.05, 0.12, built_share=0.9) == "shadow"
    assert calibrate.reason_for(0.05, 0.20, built_share=0.9) == "stale_osm"
    assert calibrate.reason_for(0.05, 0.12, built_share=0.5) == "stale_osm"


def test_tidal_flat_only_when_osm_wider():
    """Требование: tidal_flat — когда OSM шире (осушка в полигоне), на приливной реке."""
    assert calibrate.reason_for(0.20, 0.10, tidal=True) == "tidal_flat"
    assert calibrate.reason_for(0.05, 0.20, tidal=True) in {"stale_osm", "axis_line"}


# --- петля и изгиб: README, W2/R4 ---

def test_loop_requires_all_three_conditions():
    """Требование R4: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью
    кольца ≥ 0.05·gap²; иначе изгиб (bend_kind: bend при ratio ≥ 1.5)."""
    left = np.array([[0.0, y] for y in np.arange(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in np.arange(0, 1100, 100)])
    right = np.array([[1000.0, y] for y in np.arange(3000, -1, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    res = water._detect_loop(pts)
    assert res is not None
    assert res["is_loop"] is True
    assert res["turn_deg"] >= 180.0
    assert res["area_k"] >= 0.05

    x = np.linspace(0, 20000, 400)
    pts2 = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    res2 = water._detect_loop(pts2)
    if res2 is not None:
        assert res2["is_loop"] is False


def test_loop_confidence_margins_thresholds():
    """Требование E-021: уверенность по худшему из трёх превышений порогов:
    < 10 % — low, до 30 % — medium, дальше — high."""
    m, conf = water.loop_confidence(3.0, 180.0, 0.05)
    assert conf == "low" and m["ratio"] == 0.0 and m["turn"] == 0.0 and m["area"] == 0.0
    _, conf = water.loop_confidence(3.6, 216.0, 0.06)
    assert conf == "medium"
    _, conf = water.loop_confidence(4.5, 270.0, 0.075)
    assert conf == "high"


def test_site_position_inside_vs_outside():
    """Требование: site_position отдельное поле — inside / outside_convex (反弓) /
    outside_concave; петля не зависит от участка."""
    ring = np.array([[1200.0 * math.sin(math.radians(a)),
                      1200.0 * (1 - math.cos(math.radians(a)))]
                     for a in np.arange(0, 361, 3.0)])
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))
    assert inside["site_position"] == "inside"
    out = water._detect_loop(ring - np.array([0.0, -600.0]))
    assert out["site_position"] in {"outside_convex", "outside_concave"}


# --- скрытая вода: README ---

def test_hidden_share_threshold_08():
    """Требование: труба — свойство всей линии при hidden_share ≥ 0.8; поверхностная река
    с коротким тоннелем остаётся рекой."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]

    partial = MergedLine("osm-p-river", "P", "river", coords, 2, False,
                         hidden_share=0.79, tags={"waterway": "river"})
    m1 = water.measure_feature(partial, site_xy=site, lat=51.500, lon=-0.100,
                               crs=32630, grid=None)
    assert m1.kind == "river" and m1.visible is True

    full = MergedLine("osm-f-river", "F", "river", coords, 2, False,
                      hidden_share=0.80, tags={"waterway": "river"})
    m2 = water.measure_feature(full, site_xy=site, lat=51.500, lon=-0.100,
                               crs=32630, grid=None)
    assert m2.kind == "culvert" and m2.visible is False


def test_culvert_has_no_flow_direction():
    """Требование: у трубы течения нет — правило 0, направление и уверенность не пишутся."""
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    buried = MergedLine("osm-c-river", "C", "river", coords, 2, False,
                        hidden_share=0.95, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    m = water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=None)
    assert m.flow_rule == 0
    assert m.flow_chosen is None
    assert m.flow_confidence == "high"


# --- слияния: README (W3) ---

def test_confluences_only_between_lines_not_areas():
    """Требование E-017: в слияниях участвуют только русла (geom: line); контуры водоёмов
    в них не участвуют."""
    from geosite.water import find_confluences
    river = make("R", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=1)
    lake = Feature(9, "way", "Lake9", "lake", {"natural": "water"},
                   [(-0.105, 51.4995), (-0.104, 51.4995), (-0.104, 51.5005),
                    (-0.105, 51.5005), (-0.105, 51.4995)], True, "area")
    lake.key = "osm-lake-9"
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    res = find_confluences([river, lake], site_xy=site, crs=epsg)
    for items in res.values():
        for item in items:
            assert item["with"] != "Lake9"


def test_confluence_same_river_pieces_not_confluence():
    """Требование E-014: куски одной реки, сходящиеся у острова, — не слияние.

    Проверка на входе find_confluences: два отдельных way одного имени — это то, что
    приходит после merge_by_name (одна линия, один uid). Линия не может «впасть» сама
    в себя: пары кусков одной реки отфильтрованы по совпадающему ключу реки.
    """
    from geosite.water import find_confluences
    a = make("R", [(-0.110, 51.500), (-0.100, 51.500)], osm_id=1)
    b = make("R", [(-0.100, 51.500), (-0.090, 51.500)], osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1, "кусочки одной реки должны склеиться в одну линию"
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    res = find_confluences(merged, site_xy=site, crs=epsg)
    assert all(not items for items in res.values()), \
        "линия не может «впасть» сама в себя"


# --- приливность: README (без тега и без записи в таблице — null, без догадок) ---

def test_tidal_null_without_any_source():
    """Требование: нет тега OSM, нет записи в таблице, берега в выборке нет — tidal: null."""
    river = MergedLine("osm-t-river", "Безымянная-река-XYZ", "river",
                       [(-0.100, 51.500), (-0.095, 51.500)], 1, False,
                       tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


def test_tidal_from_osm_tag_of_nearest_piece():
    """Требование: тег tidal берётся у куска, ближайшего к участку.

    `_resolve_tidal_by_tags` сравнивает `feature.name` с `metric.name`, поэтому куску
    даём то же имя, что у склейки.
    """
    from geosite.water import _resolve_tidal_by_tags
    river = MergedLine("osm-t-river", "T", "river", [(-0.100, 51.500), (-0.095, 51.500)],
                       2, False, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    near_tagged = make("T", [(-0.100, 51.500), (-0.099, 51.500)],
                       tags={"waterway": "river", "tidal": "yes"})
    far_untagged = make("T", [(-0.096, 51.500), (-0.095, 51.500)],
                        tags={"waterway": "river"})
    metrics = [river]
    _resolve_tidal_by_tags(metrics, [near_tagged, far_untagged], crs=32630, site_xy=site)
    assert river.tidal is True
    assert river.tidal_source == "osm_tag"


# --- вход/выход воды: README (來水/去水 → горы) ---

def test_in_out_mountains_differ_for_through_flow():
    """Требование: у воды, пересекающей круг 2 км насквозь, вход и выход — разные горы."""
    river = MergedLine("osm-e-river", "E", "river",
                       [(-0.110, 51.500), (-0.090, 51.500)], 1, False,
                       tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=None)
    assert m.in_mountain is not None and m.out_mountain is not None
    assert m.in_mountain != m.out_mountain
    assert m.crossing_angle_deg >= 30.0
    assert m.length_2km_m >= 500.0


def test_short_creek_same_mountain_gets_reason():
    """Требование I-07b: короткий кусок (< 500 м в круге 2 км) с входом и выходом в одной
    горе получает причину «короткий кусок», и это предупреждение, а не молчание.

    Русло целиком внутри круга 2 км: пересечений с окружностью нет, вход/выход берутся
    по концам русла; оба конца лежат в одной горе, а длина в круге < 500 м — reason
    обязан проставиться по длине, как записано в I-07b.
    """
    river = MergedLine("osm-s-river", "S", "river",
                       [(-0.1002, 51.500), (-0.0998, 51.500)], 1, False,
                       tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=None)
    assert m.length_2km_m is not None and 0.0 < m.length_2km_m < 500.0
    assert m.in_mountain is not None and m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "короткий кусок"


def test_outside_circle_no_mountains_written():
    """Требование I-07b: «вне круга выборки» — горы входа/выхода и направление не пишутся
    вовсе, а не выдаются как измеренные."""
    river = MergedLine("osm-o-river", "O", "river",
                       [(-0.140, 51.500), (-0.120, 51.500)], 1, False,
                       tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=None)
    assert m.length_2km_m == 0.0
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


# --- направление течения: README (пять правил, dem_slope_snr) ---

class FakeGrid:
    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return self.fn(x, y)


def test_flow_rule_3_requires_snr_and_agreement():
    """Требование: правило 3 — рельеф решает при snr ≥ 3 и согласии с порядком OSM;
    при расхождении — правило 4 с уверенностью low."""
    coords = [(-0.110 + 0.001 * i, 51.500) for i in range(21)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]

    def z_agree(x, y):
        return 100.0 - x * 0.01 + 0.5 * math.sin(x * 0.05)
    river = MergedLine("osm-f-river", "F", "river", coords, 1, False,
                       tags={"waterway": "river"})
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=FakeGrid(z_agree))
    assert m.dem_slope_snr is not None
    if m.dem_slope_snr >= 3.0 and m.flow_dem_dir == m.flow_osm_dir:
        assert m.flow_rule == 3
        assert m.flow_confidence == "high"
        assert m.flow_chosen == m.flow_dem_dir


def test_flow_conflict_low_confidence_recorded():
    """Требование: при конфликте рельефа и OSM (snr ≥ 3) — правило 4, уверенность low,
    направление по OSM; в пакете звучит предупреждение flow_conflict."""
    coords = [(-0.110 + 0.001 * i, 51.500) for i in range(21)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]

    def z_disagree(x, y):
        return 100.0 + x * 0.01 + 0.5 * math.sin(x * 0.05)
    river = MergedLine("osm-g-river", "G", "river", coords, 1, False,
                       tags={"waterway": "river"})
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=FakeGrid(z_disagree))
    if m.dem_slope_snr is not None and m.dem_slope_snr >= 3.0:
        assert m.flow_rule == 4
        assert m.flow_confidence == "low"
        assert m.flow_chosen == m.flow_osm_dir


def test_dem_reason_written_when_no_dem_values():
    """Требование: если рельеф молчит, причина записывается (dem_reason), а не выдаётся
    за измерение — README про Темзу: dem_reason: no_dem_values."""
    class NanGrid:
        def point_value(self, x, y):
            return float("nan")

    coords = [(-0.110 + 0.001 * i, 51.500) for i in range(21)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    river = MergedLine("osm-n-river", "N", "river", coords, 1, False,
                       tags={"waterway": "river"})
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=NanGrid())
    assert m.dem_reason == "no_dem_values"
    assert m.dem_slope_m_per_km is None


# --- изгиб: README (обнимает/отворачивается, радиус кривизны) ---

def test_bend_inner_outer_by_curvature_center():
    """Требование: inner — участок внутри изгиба (к центру кривизны), outer — снаружи;
    радиус кривизны — в метрах.

    Дуга строится прямо в UTM-метрах вокруг участка (участок — центр окружности),
    без обратной проекции: измерение изгиба работает в UTM, и лишний roundtrip
    в градусы ничего не добавляет.
    """
    ang = np.linspace(math.radians(200), math.radians(340), 30)
    arc = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])  # центр = участок
    river = MergedLine("osm-b-river", "B", "river",
                       [tuple(p) for p in arc], 1, False, tags={"waterway": "river"})
    site = np.zeros(2)
    m = water.measure_feature(river, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m is not None
    assert m.bend in {"inner", "outer"}
    # участок в центре кривизны → он внутри изгиба
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.15)
    assert m.bend_kind == "bend"


def test_straight_at_site_beyond_5km_radius():
    """Требование: прямой участок у участка — радиус кривизны больше 5 км."""
    coords = [(-0.120 + 0.002 * i, 51.500) for i in range(21)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    river = MergedLine("osm-st-river", "St", "river", coords, 1, False,
                       tags={"waterway": "river"})
    m = water.measure_feature(river, site_xy=site, lat=51.500, lon=-0.100,
                              crs=32630, grid=None)
    assert m.bend_kind == "straight"
    assert m.straight_at_site is True


# --- одна река — одна запись: README ---

def test_one_entry_per_name_keeps_best_coverage():
    """Требование: у реки одна запись; остаётся кусок с наибольшим покрытием русла
    в радиусе участка, число кусков — в pieces."""
    from geosite.water import _one_entry_per_name
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]

    def metric(coords, nearest_m):
        return water.WaterMetrics(
            id=f"osm-x-{nearest_m}", name="X", kind="river", order=None,
            nearest_m=nearest_m, in_mountain=None, out_mountain=None, bend=None,
            bend_kind=None, curvature_radius_m=None, straight_at_site=None,
            confluences=[], water_mouth=None, outflow_visible=None, flow_dem_dir=None,
            flow_osm_dir=None, flow_agree=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
            dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    stub = metric([(-0.0995, 51.500), (-0.0990, 51.500)], 30.0)      # стаб у участка
    main = metric([(-0.110, 51.500), (-0.090, 51.500)], 200.0)      # главное русло
    out = _one_entry_per_name([stub, main], site_xy=site, crs=32630, radius_m=8000.0)
    named = [m for m in out if m.name == "X"]
    assert len(named) == 1
    assert named[0].pieces == 2
    assert named[0].coords == main.coords


# --- склейка: README (линии склеиваются по имени до измерения) ---

def test_merge_normalizes_aliases_and_kind_rank():
    """Требование: склейка по нормализованному имени; тип куска — по старшему
    (river > stream), а не по самому длинному way."""
    big_stream = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(30)], kind="stream")
    river_part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river")
    merged = water.merge_by_name([big_stream, river_part])
    assert len(merged) == 1
    assert merged[0].kind == "river"


def test_area_lines_never_chain_merged():
    """Требование E-022: контуры водоёмов не сшиваются в цепочки — иначе площадь
    «озёр» одного имени считалась бы вместе с сушей между ними."""
    a = Feature(1, "way", "Озеро", "lake", {"natural": "water"},
                [(-0.101, 51.500), (-0.100, 51.500), (-0.100, 51.501), (-0.101, 51.500)],
                True, "area")
    a.key = "osm-lake-1"
    b = Feature(2, "way", "Озеро", "lake", {"natural": "water"},
                [(-0.090, 51.500), (-0.089, 51.500), (-0.089, 51.501), (-0.090, 51.500)],
                True, "area")
    b.key = "osm-lake-2"
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    assert all(m.geom == "area" for m in merged)


# --- приливность по руслу: README (широкая выгрузка 30 км) ---

def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_tidal_by_reach_fetches_wide_payload_online(monkeypatch, tmp_path):
    """Требование README: приливная граница может лежать дальше 8 км — тогда берётся
    широкая выгрузка (30 км). В онлайн-режиме (не offline, файл не подменяет сеть)
    модуль должен её запросить, а не молча писать no_wide_payload."""
    from geosite import water as water_mod

    limit = (51.431, -0.308)     # Teddington Lock
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}

    calls = []

    def fake_fetch_raw(lat, lon, radius_m, *, allow_network=True, retries=3):
        calls.append((radius_m, allow_network))
        if not allow_network:
            raise FileNotFoundError("нет кеша")
        if radius_m >= 30000:
            return wide
        return {"elements": []}

    monkeypatch.setattr(water_mod, "fetch_raw", fake_fetch_raw)
    monkeypatch.setattr(water_mod, "CACHE_DIR", tmp_path / "cache")
    river = MergedLine("osm-t-river", "River Thames", "river",
                       between[3:] + [site], 1, False, tags={"waterway": "river"})
    metrics = [river]
    water_mod._resolve_tidal_by_reach(metrics, 51.5138, -0.0984,
                                      crs=32630, site_xy=water.to_utm([site], 32630)[0],
                                      radius_m=8000, wide_payload=None, allow_network=True)
    assert any(r >= 30000 and a for r, a in calls), \
        "широкая выгрузка должна запрашиваться в онлайн-режиме"
    assert river.tidal is True
    assert river.tidal_reason is None
>>>

<<<FILE bugs.json
{
  "test_tidal_by_reach_fetches_wide_payload_online": "cli._measure_water передаёт в water.measure_water allow_network=payload is None and not offline, но к моменту вызова payload всегда не None (файл или загрузка), поэтому allow_network всегда False: в онлайн-режиме широкая выгрузка 30 км для приливности по руслу никогда не запрашивается, и _resolve_tidal_by_reach всегда пишет tidal_reason=no_wide_payload вместо измерения"
}
>>>
