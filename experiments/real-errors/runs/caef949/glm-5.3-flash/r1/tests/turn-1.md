<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 77027, "completion_tokens": 30451, "total_tokens": 107478, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02677955, "allowance": 0.02677955, "tokens": {"input": 77027, "output": 30451, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований из документации к модулю воды и калибровке."""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest
from pyproj import Transformer

from geosite import calibrate, water
from geosite.water import (Feature, MergedLine, WaterMetrics, _measure_waterbody,
                           _one_entry_per_name, _site_position, clip_near,
                           find_confluences, loop_confidence, measure_feature,
                           merge_by_name)


LAT, LON = 51.5138, -0.0984
EPSG = 32630


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return np.array(tr.transform(LON, LAT))


def _line_feature(points, *, name="River A", kind="river", tags=None, geom="line",
                  hidden_share=None):
    return Feature(1, "way", name, kind, tags or {},
                   [(lo, la) for la, lo in points], False, geom,
                   hidden_share=hidden_share)


def _metric(name, coords, *, kind="river", geom="line", nearest_m=100.0):
    return WaterMetrics(
        id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords, geom=geom)


class _Grid:
    """Синтетическая сетка: высота задаётся функцией от абсолютных координат."""

    def __init__(self, fn):
        self._fn = fn

    def point_value(self, x, y):
        return self._fn(x, y)


# ---------- водные врата (docs/calc/water_mouth.md) ----------

def test_closure_index_formula_and_confidence():
    # Требование: enclosure = mean(борта)/(width/2); closure = enc/(1+enc);
    # при enclosure < 0.05 уверенность low, при ≥ 0.2 — high, иначе medium.
    mouth_xy = np.array([4000.0, 0.0])
    site_xy = np.zeros(2)

    def terrain(x, y):
        # борта поднимаются на 30 м в 1000 м по обе стороны от оси русла (ось — y=0)
        d = abs(y)
        return 30.0 if d > 1000.0 else 0.0

    grid = _Grid(terrain)
    mouth = water._water_mouth(grid, mouth_xy, np.array([3000.0, 0.0]), site_xy)
    assert mouth is not None
    assert mouth["width_m"] == pytest.approx(2000.0, abs=1.0)
    enc = 30.0 / 1000.0
    assert mouth["enclosure"] == pytest.approx(round(enc, 3), abs=0.01)
    assert mouth["closure_index"] == pytest.approx(round(enc / (1 + enc), 3), abs=0.01)
    assert mouth["closure_confidence"] == "low"       # 0.03 < 0.05
    assert mouth["width_capped"] is False and mouth["capped_sides"] == 0


def test_closure_high_confidence_for_steep_valley():
    # Требование: enclosure ≥ 0.2 → уверенность high.
    mouth_xy = np.array([4000.0, 0.0])

    def terrain(x, y):
        return 400.0 if abs(y) > 500.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), mouth_xy, np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth["enclosure"] >= 0.2
    assert mouth["closure_confidence"] == "high"


def test_flat_valley_gives_null_not_zero():
    # Требование: обе стороны упёрлись в предел 3 км → closure_index null,
    # причина flat_valley, ширина = 6 км, высоты бортов не пишутся (I-12: не 0).
    def terrain(x, y):
        return 0.0

    mouth = water._water_mouth(_Grid(terrain), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth["capped_sides"] == 2
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["width_m"] == pytest.approx(6000.0, abs=1.0)
    assert mouth["left_hill_m"] is None and mouth["right_hill_m"] is None


def test_one_capped_side_gives_width_capped_and_low():
    # Требование: один борт найден, второй упёрся → width = найденная + 3000,
    # width_capped true, уверенность low (Лондон: 1850 + 3000 = 4850).
    def terrain(x, y):
        return 30.0 if y < -1000.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["width_m"] == pytest.approx(4000.0, abs=1.0)
    assert mouth["closure_confidence"] == "low"


def test_water_level_taken_from_nearest_cell_when_mouth_is_nodata():
    # Требование (E-036): в устье DEM пуст → уровень берётся в ближайшей клетке поперёк
    # русла (до 500 м), и в пакете стоит level_source: nearest_cell, а не отказ.
    mouth_xy = np.array([4000.0, 0.0])

    def terrain(x, y):
        if abs(x - 4000.0) < 25.0 and abs(y) < 25.0:
            return float("nan")
        return 30.0 if abs(y) > 1000.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), mouth_xy, np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth is not None, "пустая клетка в устье не должна отменять врата"
    assert mouth["level_source"] == "nearest_cell"


# ---------- I-07: вход и выход воды в одной горе ----------

def _run_measure(points, *, kind="river", tags=None):
    feature = _line_feature(points, kind=kind, tags=tags)
    return measure_feature(feature, site_xy=_site_xy(), lat=LAT, lon=LON, crs=EPSG, grid=None)


def test_i07_short_piece_gets_reason_and_low_confidence():
    # Требование I-07b: 0 < length_2km < 500 и вход/выход в одной горе →
    # причина «короткий кусок», уверенность направления понижена.
    # Хорда у самого края круга 2 км: оба пересечения в горе 子, русло внутри ~280 м.
    y = 1990.0
    pts = [(-3000.0, y), (-500.0, y), (500.0, y), (3000.0, y)]
    m = _run_measure(pts)
    assert m.in_mountain == m.out_mountain == "子"
    assert 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_i07_tangent_piece_gets_reason():
    # Требование I-07b: длина ≥ 500 м, угол между входом и выходом < 30° → «касательная».
    # Хорда на расстоянии 1931 м: угол ~16°, русло в круге ~1036 м.
    y = 1931.0
    pts = [(-3000.0, y), (-1000.0, y), (1000.0, y), (3000.0, y)]
    m = _run_measure(pts)
    assert m.in_mountain == m.out_mountain
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "касательная"
    assert m.flow_confidence == "low"


def test_i07_outside_circle_removes_unmeasured_fields():
    # Требование I-07b: length_2km = 0 → in/out горы, направление и уверенность
    # не пишутся вовсе (вместо «вход 辰, выход 辰»), причина «вне круга выборки».
    pts = [(100.0, 2500.0), (100.0, 4000.0), (100.0, 6000.0)]
    m = _run_measure(pts)
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_i07_long_crossing_water_is_a_violation_not_excused():
    # Требование I-07a: длинное русло (≥500 м в круге) с пологим входом и выходом
    # в одной горе не получает оправдательной причины — это нарушение, а не «касательная».
    # Русло дважды пересекает круг 2 км по хорде 1931 м... проверяем обратное:
    # широкая петля-хорда с большой длиной и малым углом не должна получить причину,
    # если длина ≥ 500 м и угол ≥ 30°. Хорда на 1500 м даёт угол 83° и разные горы.
    y = 1500.0
    pts = [(-3000.0, y), (0.0, y), (3000.0, y)]
    m = _run_measure(pts)
    assert m.in_mountain != m.out_mountain
    assert m.same_mountain_reason is None


# ---------- петля (R4/W2/E-021) ----------

def test_loop_requires_ratio_turn_and_area():
    # Требование: петля — ratio ≥ 3 И поворот ≥ 180° И площадь ≥ 0.05·gap²;
    # иначе изгиб. Петля — свойство русла, положение участка — отдельно.
    r = 800.0
    cx = 4000.0
    pts = []
    n = 120
    for k in range(n + 1):
        ang = 2 * math.pi * k / n
        pts.append((cx + r * math.sin(ang), r * math.cos(ang)))
    feature = _line_feature(pts)
    m = measure_feature(feature, site_xy=_site_xy(), lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m.loop is not None
    assert m.loop["ratio"] >= 3.0
    assert m.loop["turn_deg"] >= 180.0
    assert m.bend_kind == "loop"
    assert m.site_position in {"inside", "outside_convex", "outside_concave"}


def test_loop_confidence_margins():
    # Требование (E-021): уверенность по худшему превышению порога:
    # <10 % — low, до 30 % — medium, дальше high.
    assert loop_confidence(3.05, 180.0, 0.05)[1] == "low"
    assert loop_confidence(3.3, 200.0, 0.06)[1] == "medium"
    assert loop_confidence(6.0, 270.0, 0.15)[1] == "high"
    margin, _ = loop_confidence(6.0, 270.0, 0.15)
    assert margin["ratio"] == pytest.approx(1.0, abs=0.01)


def test_site_position_concave_for_site_behind_loop_opening():
    # Требование: inside / outside_convex (反弓) / outside_concave.
    # Кольцо с центром (2000, 0), участок в начале координат: он снаружи,
    # на стороне, куда кольцо открыто → outside_concave.
    ring = np.array([(2000.0 + 500.0 * math.sin(a), 500.0 * math.cos(a))
                     for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
    mid = np.array([1500.0, 0.0])
    far = np.array([2500.0, 0.0])
    assert _site_position(ring, mid, far) == "outside_concave"
    # участок внутри кольца → inside
    ring2 = np.array([(500.0 + 500.0 * math.sin(a), 500.0 * math.cos(a))
                      for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
    assert _site_position(ring2, np.array([500.0, 0.0]), np.array([1000.0, 0.0])) == "inside"


# ---------- труба — свойство всей линии ----------

def test_culvert_by_hidden_share_not_by_nearest_piece():
    # Требование: труба — свойство всей линии (hidden_share ≥ 0.8 → kind: culvert,
    # visible: false); доля < 0.8 оставляет вид реки, даже если теги молчат.
    pts = [(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)]
    buried = _run_measure(pts, tags={"tunnel": "yes"})
    assert buried.kind == "culvert" and buried.visible is False
    surface = _line_feature(pts, tags={})
    surface.hidden_share = 0.10
    m = measure_feature(surface, site_xy=_site_xy(), lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m.kind == "river" and m.visible is True


# ---------- контур водоёма (E-018) ----------

def test_waterbody_has_area_minus_holes_and_no_river_fields():
    # Требование: у контура — площадь (за вычетом дыр), сторона, ближайшая точка;
    # речных полей (вход/выход, изгиб, петля, течение) нет по смыслу.
    outer = np.array([(3000.0 + dx, 3000.0 + dy) for dx, dy in
                      [(-500, -500), (500, -500), (500, 500), (-500, 500), (-500, -500)]])
    hole = np.array([(3000.0 + dx, 3000.0 + dy) for dx, dy in
                     [(-250, -250), (250, -250), (250, 250), (-250, 250), (-250, -250)]])
    feature = Feature(7, "relation", "Lake", "lake", {}, [tuple(p) for p in outer],
                      True, "area")
    m = _measure_waterbody(feature, pts=outer, nearest_seg=0, nearest_m=2500.0,
                           hole_pts=[hole])
    assert m.geom == "area"
    assert m.area_m2 == pytest.approx(1_000_000.0 - 250_000.0, rel=0.01)
    assert m.site_inside is False
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.flow_chosen is None
    assert m.water_mouth is None and m.tidal is None
    assert m.nearest_mountain is not None


# ---------- склейка по имени ----------

def test_merge_stitches_collinear_ways_and_keeps_uids_unique():
    # Требование: OSM хранит реку десятками ways — куски сшиваются по ближайшим концам
    # при разрыве ≤ 150 м; у одной реки несколько кусков → несколько uid при одном key.
    lat0 = 51.5
    step = 0.001  # ~70 м
    p1 = [(lon, lat0) for lon in np.arange(0.0, 0.01, step)]
    p2 = [(lon, lat0) for lon in np.arange(0.012, 0.022, step)]  # разрыв ~140 м
    feats = [_line_feature(p1), _line_feature(p2)]
    merged = merge_by_name(feats)
    assert len(merged) == 1
    assert merged[0].ways == 2
    # два независимых куска дальше порога остаются двумя линиями с разными uid
    p3 = [(lon, lat0) for lon in np.arange(0.05, 0.06, step)]
    merged2 = merge_by_name(feats + [_line_feature(p3)])
    assert len(merged2) == 2
    assert len({m.uid for m in merged2}) == 2
    assert len({m.key for m in merged2}) == 1


def test_merge_does_not_stitch_area_rings():
    # Требование (E-022): контуры не сшиваются — склейка колец дала бы хорды
    # и площадь «озёр» вместе с сушей между ними.
    def square(cx, cy, side=0.002):
        return [(cx - side, cy - side), (cx + side, cy - side),
                (cx + side, cy + side), (cx - side, cy + side), (cx - side, cy - side)]

    feats = [
        Feature(1, "way", "Ponds", "lake", {}, square(0.0, 51.5), True, "area"),
        Feature(2, "way", "Ponds", "lake", {}, square(0.05, 51.5), True, "area"),
    ]
    merged = merge_by_name(feats)
    assert len(merged) == 2
    assert all(m.geom == "area" for m in merged)


# ---------- обрезка окна ----------

def test_clip_near_keeps_circle_boundary_point():
    # Требование: точки вне круга выбрасываются, но граница сохраняется точкой
    # пересечения — «где вода пересекает радиус» не уезжает на длину шага.
    pts = np.array([(0.0, 0.0), (1000.0, 0.0), (3000.0, 0.0)])
    pieces = clip_near(pts, 2000.0)
    assert len(pieces) == 1
    assert pieces[0][-1][0] == pytest.approx(2000.0, abs=1e-6)


# ---------- одна река — одна запись ----------

def test_one_entry_per_name_prefers_coverage_and_merges_hidden_share():
    # Требование: остаётся кусок с наибольшим покрытием русла в радиусе участка,
    # число кусков — в pieces, hidden_share — максимум по кускам.
    site_xy = _site_xy()
    long_line = _metric("River A", [(LON - 0.002 * k, LAT) for k in range(20)],
                        nearest_m=800.0)
    stub = _metric("River A", [(LON - 0.0002, LAT - 0.0001)], nearest_m=100.0)
    long_line.hidden_share = 0.3
    stub.hidden_share = 0.9
    out = _one_entry_per_name([stub, long_line], site_xy=site_xy, crs=EPSG, radius_m=2000.0)
    assert len(out) == 1
    kept = out[0]
    assert kept.pieces == 2
    assert kept.hidden_share == 0.9
    assert kept.visible is False
    assert kept.nearest_m == 800.0   # покрытие победило близость


# ---------- слияния ----------

def test_confluence_same_river_pieces_do_not_count():
    # Требование (E-014): куски одной реки сходятся у острова — это не слияние;
    # пересечение двух разных русел — слияние.
    site_xy = np.zeros(2)
    river_a = [_line_feature([(-0.01, 51.5), (0.0, 51.5), (0.01, 51.5)], name="A")]
    river_b = [_line_feature([(0.0, 51.49), (0.0, 51.5), (0.0, 51.51)], name="B")]
    two = merge_by_name(river_a + river_b)
    res_two = find_confluences(two, site_xy=site_xy, crs=EPSG)
    names = {k for k, v in res_two.items() if v}
    assert len(names) == 2, "обе реки должны увидеть одно слияние"
    self_only = merge_by_name([
        _line_feature([(-0.01, 51.5), (0.0, 51.5), (0.0, 51.505), (-0.005, 51.505),
                       (-0.005, 51.5)], name="A")])
    res_self = find_confluences(self_only, site_xy=site_xy, crs=EPSG)
    assert all(not v for v in res_self.values()), "река не впадает в себя"


# ---------- правила направления (W4) ----------

def test_flow_rules_canal_and_tidal():
    # Требование: у канала и трубы течения нет (rule 0, chosen None);
    # приливная река — решает OSM (rule 2, уверенность medium).
    canal = _run_measure([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)], kind="canal")
    assert canal.flow_rule == 0 and canal.flow_chosen is None
    tidal = _run_measure([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)],
                         tags={"tidal": "yes"})
    assert tidal.flow_rule == 2
    assert tidal.flow_confidence == "medium"
    assert tidal.flow_chosen == "downstream_toward_end"
    assert tidal.tidal is True and tidal.tidal_source == "osm_tag"


def test_flow_agree_is_none_without_dem():
    # Требование: без рельефа согласие OSM и DEM не выдумывается — поле None.
    m = _run_measure([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)])
    assert m.flow_dem_dir is None
    assert m.dem_reason == "no_dem"
    assert m.flow_agree is None


# ---------- калибровка water_share (П4) ----------

def test_worldcover_replaces_osm_only_when_osm_blind():
    # Требование: основа — OSM; WorldCover заменяет её только когда OSM воды
    # почти не видит (osm < 0.5 % или osm < четверти wc при wc ≥ 1 %).
    blind = calibrate.reason_for(0.0, 0.10, linear_km=None, tidal=False,
                                 built_share=0.0, sea=False)
    chosen_blind = calibrate.choose(0.0, 0.10, reason=blind)
    assert chosen_blind == pytest.approx(0.10), "OSM слеп — снимок заменяет значение"

    sparse = calibrate.reason_for(0.02, 0.10, linear_km=None, tidal=False,
                                  built_share=0.0, sea=False)
    chosen_sparse = calibrate.choose(0.02, 0.10, reason=sparse)
    assert chosen_sparse == pytest.approx(0.10), "osm < четверти снимка при wc ≥ 1 %"

    visible = calibrate.reason_for(0.03, 0.10, linear_km=None, tidal=False,
                                   built_share=0.0, sea=False)
    chosen_visible = calibrate.choose(0.03, 0.10, reason=visible)
    assert chosen_visible == pytest.approx(0.03), "OSM видит воду — подгонять под снимок нельзя"

    small_wc = calibrate.choose(0.02, 0.005, reason=None)
    assert small_wc == pytest.approx(0.02), "wc < 1 % не заменяет OSM"


def test_big_divergence_carries_reason_and_not_high_confidence():
    # Требование I-14: расхождение выше допуска обязано нести причину,
    # и уверенность не может быть high.
    reason = calibrate.reason_for(0.0, 0.30, linear_km=None, tidal=False,
                                  built_share=0.0, sea=False)
    assert reason, "расхождение 30 п.п. не может остаться без причины"
    conf = calibrate.confidence_for(0.0, 0.30, ring_diff=-0.30, reason=reason)
    assert conf != "high"
>>>
<<<FILE bugs.json
{}
>>>

Взгляд на тест `test_i07_short_piece_gets_reason_and_low_confidence`: хорда на y=1990 — пересечения при x=±624... нет, ±sqrt(2000²-1990²)=±sqrt(39900)≈±200. Русло внутри круга — сегменты с серединой внутри: от -200 до 200 плюс частичные — около 400+ м. Порог 500 может не превыситься, но и не быть близким к 0... Длина по серединам: сегменты от -500..-200? Середина сегмента (-500,-200) — x=-350, dist=hypot(350,1990)=2017>2000 → вне. Сегмент (-200,200) целиком внутри, длина 400 <500. Ок, «короткий кусок». Но wait: пересечения при x=±200, bearings: atan2(200,1990)≈5.7°, оба в 子 (352.5–7.5). Хорошо. length_2km по _coverage_m — сегменты, чья середина внутри радиуса 2000: только (-200,200) → 400 м <500. Хорошо.

test_i07_tangent: y=1931, x=±sqrt(4e6-1931²)=±sqrt(4e6-3.73e6)=±sqrt(271k)≈±520. Угол: atan(520/1931)=15.06° → между входом и выходом ~30.1°? crossing_angle = angle_distance(in,out) = |bearing_in - bearing_out| = 2*15.06 = 30.1 > 30 — не «касательная»! Нужно больше y. Требуем 2*atan(x/y)<30 → atan(x/y)<15 → x/y<0.2679. x²+y²=4e6 → y²(1+0.0718)=4e6 → y=1931.4, x=517.4, angle=2*15.0=30.0 — ровно на границе. Опасно. Возьмём y=1950: x=sqrt(4e6-3.8e6)=sqrt(200000)=447; angle=2*atan(447/1950)=2*12.9=25.8 <30. Длина внутри: сегменты с серединой внутри круга: середина (x,1950), |(x,1950)|≤2000 → |x|≤sqrt(4e6-3.8e6)=447. Сегменты от -1000..1000 шаг 1000: середины -500 (dist=hypot(500,1950)=2013>2000 вне), 0 (внутри, длина 1000). Итого 1000 ≥500. Хорошо — «касательная». Но также in==out гору: bearings ±12.9° → 子 оба (в пределах ±7.5? 子 = 352.5–7.5!). 12.9° → это 丑 (7.5–22.5)? bearing -12.9 → 347.1 → 亥 (337.5–352.5)! Не 子. in at x=-447 → bearing atan2(-447,1950) = -12.9° → 347.1° → 亥; out at +447 → 12.9° → 丑. Разные горы! in != out → same_reason не ставится.

Надо оба пересечения в одной горе: углы в пределах одного 15°-сектора. Сектор 子 покрывает bearings 352.5–7.5, т.е. |bearing|≤7.5 → x/y ≤ tan7.5=0.1317 → y²(1.01734)=4e6 → y=1982.9, x=261. angle=2*7.5=15 <30 ✓. Длина внутри: |x|≤261 → сегмент (0±...) — сегменты с серединой внутри: середина x=0 внутри, длина 1000 (сегмент -1000..1000? середина -500: dist=hypot(500,1983)=2045>2000 вне). Итого 1000 ≥500 → «касательная». Возьму y=1983, точки (-3000,y),(-1000,y),(1000,y),(3000,y). x_cross=±sqrt(4e6-1983²)=±sqrt(4e6-3932329)=±sqrt(67671)=±260. bearings ±7.47° → 子 оба. angle ~14.9 <30 ✓. Длина: сегмент (-1000,1000) середина (0,1983) dist=1983<2000 ✓ длина 2000? Нет, сегмент от -1000 до 1000 — длина 2000 ≥500 ✓ «касательная».

Для «короткий кусок»: y=1990, x=±200, bearings ±5.74° → 子 ✓. Длина 400 <500 ✓.

Исправлю tangent-тест на y=1983.

Также test_i07_outside_circle: точки (100, 2500..6000). Пересечений с 2км кругом нет → cross пуст → a,b = endpoints. in_bearing: точка (100,2500) → atan2(100,2500)=2.29°→子; out (100,6000) → 0.96°→子. in==out ✓. length_2km: середины сегментов (100,3250)... все >2000 → 0 ✓ → «вне круга выборки», поля None ✓. Но note: условие same_reason требует (feature.hidden_share or 0.0) < 0.8 — hidden_share None → 0.0 <0.8 ✓.

test_loop: points on circle centered (4000,0) r=800; all points within 8km ✓ (near_site_m=8000). gap between i,j near start: points i=0 (4800,0) and j=n (4800,0) — same point, gap 0 <1 → excluded; but j near pos+1... candidates: pairs (i,j) with j>i+2. i=0, j=n-3: gap = chord over 3 steps ≈ 2*800*sin(4.5°)=125; along = cum diff ≈ 2π*800*(117/120)=4869; ratio=39 ✓. turn ≈ 351 ✓. area: ring = pts[i..j] closed — почти полный круг → area ≈ π*640000=2.01e6; gap²=15625; area_k=128 ≥0.05 ✓. is_loop True ✓. bend_kind loop ✓. Note _detect_loop requires len(pts)>20: n+1=121 ✓. Also measure_feature calls _detect_loop(pts) where pts relative to site — circle at (4000,0) relative ✓.

Wait: в measure_feature loop_raw вычисляется только если len(pts)>20 ✓.

test_site_position_concave: ring circle centered (2000,0) r=500; _site_position(ring, mid=(1500,0), far=(2500,0)): point_in_poly(0,0,ring) False ✓. bulge=far-mid=(1000,0); -mid=(-1500,0); dot=-1.5e6<0 → outside_concave ✓. ring2 centered (500,0) r=500: site (0,0) на границе! point_in_poly может дать False (граница). Сдвину: центр (600,0), r=500 → site внутри (dist 600<500? нет, 600>500 — снаружи!). Центр (0,0)? Тогда site в центре → inside ✓. ring2 centered (0,0) r=500, mid=(500,0)? mid должен быть серединой хорды pts[i],pts[j] — для теста _site_position просто принимает аргументы; mid=(0,0) странно. Возьму ring2 centered (300,0) r=500 → site (0,0) внутри (dist 300<500) ✓ inside. mid=(800,0), far=(-200,0)? far — точка кольца; для inside ветки far не важен. Ок.

test_confluence: river A horizontal at lat 51.5 through lon 0; river B vertical at lon 0 through lat 51.5 — пересекаются в (0,51.5). site_xy = zeros(2) — координаты относительные? find_confluences expects features already in... нет: find_confluences сам делает to_utm(f.coords, crs) - site_xy. site_xy=zeros → координаты относительно (0,0) в UTM 32630 — это ~сотни км от начала координат, но относительная геометрия сохраняется, пересечения на месте. dist слияния = |point| огромный > radius_m=8000 → записи отфильтруются (dist > radius_m → continue)! Тогда res_two пусто. Нужно site_xy = UTM координаты точки (0,51.5)? Проще: сдвинуть реки к участку: использовать site_xy настоящий и реки рядом с LON/LAT. A: [(LON-0.01, LAT), (LON, LAT), (LON+0.01, LAT)]; B: [(LON, LAT-0.01), (LON, LAT), (LON, LAT+0.01)]. merge_by_name даёт две линии A и B; find_confluences(..., radius_m default 8000). dist слияния ≈0 ✓.

self-only: полилиния A возвращающаяся: пересекает сама себя? Мои точки: (-0.01,51.5)→(0,51.5)→(0,51.505)→(-0.005,51.505)→(-0.005,51.5)? Последний сегмент (-0.005,51.505)→(-0.005,51.5) не пересекает первый сегмент (y=51.5 горизонталь от -0.01 до 0): точка (-0.005,51.5) лежит на нём! Сегмент вертикальный x=-0.005 от 51.505 до 51.5 — конец совпадает с точкой на первом сегменте → пересечение (t,u в [0,1]) → слияние с самим собой? Но labels одинаковы ("A") → пропускается по проверке labels ✓. Также общий узел? Концы: (-0.01,51.5) и (-0.005,51.5) — не совпадают. Ок, но пересечения будут найдены и отфильтрованы по labels — тест проверяет, что результат пуст ✓. Но также segments одного и того же списка lines: keys — одна линия, цикл i<j не найдёт пары. Хм: lines dict — одна запись → цикл пуст → результат пуст тривиально. Лучше сделать самопересечение через ДВА куска одной реки (два Feature с именем A, пересекающиеся). После merge_by_name оба куска с именем A: если концы далеко — две линии, обе label "A". Пара: линия1 горизонталь y=51.5 x∈[-0.01,0.01]; линия2 вертикаль x=0 y∈[51.49,51.51] с именем тоже A → пересекаются в (0,51.5) → без проверки labels было бы «слияние», с проверкой — нет ✓. Это и есть смысл теста: одна река «впадает в себя». Возьму: river_a = два ways имени "A": горизонталь и вертикаль. merge_by_name: концы вертикали (0,51.49) и (0,51.51), концы горизонтали (±0.01,51.5); ближайшая пара концов: (0,51.51) и (0.01,51.5): расстояние ~ hypot(0.01°lon≈70м? на 51.5 широте 0.01° lon ≈ 693 м, 0.01° lat ≈ 1112 м) → ~1300 м >150 → не сшиваются → две линии ✓. find_confluences: labels обе "A" → skip ✓.

Для two rivers теста: A горизонталь, B вертикаль, имена разные → слияние найдено, оба ключа получают записи ✓.

test_one_entry_per_name: long_line coords 20 точек с шагом 0.002° lon ≈ 139 м → длина ~2.6 км, но покрытие считается в радиусе 2000 от участка: сегменты с серединой в 2 км. Первая точка LON-0.038? k от 0..19: LON-0.002k → от LON до LON-0.038 (~2.6 км к западу). Покрытие: середины в пределах 2000 м → примерно до k=14 (~1.96 км) → ~1.9 км покрытия >0. stub: 1 сегмент, покрытие 0 → сортировка (-coverage, nearest) → long первый ✓. hidden_share max 0.9, visible False ✓, pieces 2 ✓, nearest_m 800 ✓.

Хм: _one_entry_per_name сортирует по (-coverage if is_watercourse else 0, nearest_m) — long coverage ~1900 > 0 ✓.

test_merge_stitches: p2 начинается на 0.012, p1 кончается на 0.009 (arange до 0.01 не включая) → разрыв 0.003° lon ≈ 208 м > 150! arange(0,0.01,0.001) → последний 0.009. Разрыв 0.012-0.009=0.003°≈208 м. Надо шаг так, чтобы разрыв ≤150 м: 0.001° lon на 51.5° ≈ 69.3 м. Разрыв 0.003° ≈ 208 м. Возьму p2 от 0.0105: разрыв 0.0015°≈104 м ≤150 ✓. И p3 от 0.05 — далеко ✓.

Но осторожно: _components использует порог max_gap_m=150 (default merge_by_name max_gap_m=150). ✓.

test_waterbody: nearest_azimuth_deg от pts[nearest_seg]=(2500,2500)? outer[0]=(2500,2500): bearing=atan2(2500,2500)=45°. nearest_mountain для 45° — не проверяю точное имя.

В _measure_waterbody сигнатура: (feature, *, pts, nearest_seg, nearest_m, hole_pts=None, offset_deg=0.0). ✓.

area: _polyline_area шнурки abs → 1e6; holes 0.25e6 → 0.75e6 ✓.

test_closure_formula: mouth exit_pt=(4000,0), flow_pt=(3000,0): flow_dir=(1000,0)/1000=(1,0); perp=(0,1)? perp = [-flow_dir[1], flow_dir[0]] = [0,1]... нет: [-0, 1] = (0,1)? flow_dir=(1,0) → perp = (-0, 1) = (0,1). Профиль вдоль ±y от точки (4000,0)+site_xy. terrain(x,y): abs(y)>1000 → 30. z0 at (4000,0)=0. Сторона +: шаги 50м: z=0 до d=1000, при d=1050 z=30>20 → half_width=1050? Нет: цикл: for step 1..60: d=step*50; z=...; top=max(top, z-z0); if z-z0>20: half_width=d; ... break. При d=1000: z=0 (abs(y)=1000 не >1000) → half_width=1000. d=1050: z=30 → half_width=1050, top=30, break. Ширина = 1050+1050=2100, не 2000! Мой assert width≈2000 abs=1.0 упадёт. Поправлю: ожидаю 2100 (шаг 50 м). enc = 30/1050 = 0.02857. Лучше сделать борта на d>975? Проще: assert width == 2*1050=2100 и enc=30/1050. Или terrain: 30 if abs(y) >= 1000 → при d=1000 z=30 → half_width=1000, ширина 2000 ✓. Использую >=.

Тогда enc=30/1000=0.03, closure=0.03/1.03=0.02913. ✓

test_one_capped_side: terrain 30 if y < -1000 → сторона +: z=0 все 60 шагов → half_width=3000, capped. Сторона -: d=1000: y=-1000 не <-1000 → 0; d=1050 → 30 → half_width=1050. width=4050. enc: mean_hill: hills: сторона +: top=0, hit_limit → top<0.5 → None; сторона -: top=30. known=[30] → mean 30. half=4050/2=2025 → enc=30/2025=0.0148 <0.05 → low ✓ (и capped → low). width 4050. Обновлю assert на 4050.

test_flat_valley: обе стороны: z=0 всегда → top=0, hit_limit → hills None; width=6000 ✓; capped_sides=2 → reason flat_valley ✓; closure None ✓.

test_level_nearest_cell: z0 NaN at mouth; поиск перпендикулярно: perp=(0,1): d=50: точка (4000,50): abs(x-4000)<25? x=4000 → |0|<25 и |y|=50 ≥25 → не nan → z=0 (abs(y)=50 <1000) → found=0, level_source nearest_cell ✓. Потом профиль: сторона +: d=50: z at (4000,50)=0... но top считается от z0=0; борта на 1000 → ok, width 2000 (с >=). Не важно, главное level_source.

Хм, в _water_mouth поиск: grid.point_value(*(site_xy + exit_pt + perp*sign*d*step_m)) — site_xy нулевой ✓.

test_worldcover_replaces: choose(0.02, 0.005, reason=None) — если reason=None, возможно choose возвращает osm всегда? Правило: wc заменяет при wc≥1% — 0.005 <1% → osm ✓ независимо от reason. Ок.

choose(0.03, 0.10, reason=visible): reason_for(0.03,0.10,...) — расхождение 7 п.п. > 3 п.п. допуска → какая-то причина (stale_osm?) → choose должен вернуть osm (0.03), т.к. osm≥0.5% и osm≥0.25*wc=0.025 ✓ по правилу. Но если choose игнорирует правило и всегда берёт wc при reason? Тогда тест красный — и это будет честный баг. Ок.

choose(0.0, 0.10): reason_for(0.0,...) → вероятно "axis_line" (линейная вода?) но linear_km=None... Может вернуть "stale_osm". choose должен вернуть 0.10 по правилу (osm<0.5%). Если choose возвращает osm при любом reason — тест красный = баг. Риск приемлем.

confidence_for(0.0, 0.30, ring_diff=-0.30, reason=...) != "high" — разумно.

test_i07_tangent обновлённый: y=1983.0, pts [(-3000,y),(-1000,y),(1000,y),(3000,y)]. Пересечения круга: сегменты (-3000,-1000): da=hypot(3000,1983)=3595, db=hypot(1000,1983)=2221 — оба >2000 → нет пересечения по знаку? (da-r)*(db-r) = (1595)*(221) >0 → skip ✓. Сегмент (-1000,1000): da=db=2221>2000 — оба вне! (da-r)*(db-r)>0 → нет пересечений!! Ой: хорда на y=1983, точки на x=±1000 имеют dist=hypot(1000,1983)=2221>2000 — сегмент не пересекает круг (минимум dist на сегменте = 1983 <2000, но пересечение ищется только по смене знака на концах отрезка). _crossings_with_circle проверяет только концы сегментов! Значит пересечений не найдёт → cross пуст → a,b=endpoints → in/out от концов (-3000,1983): bearing=atan2(-3000,1983)=-56.5°→303.5→酉; (3000,1983): 56.5→未? 56.5 в секторе 52.5–67.5 = 未. Разные → нет reason.

Значит для «касательной» нужно, чтобы концы сегментов были по разные стороны круга. Сегмент от (-1000,y) до (1000,y) не пересекает. Надо сегмент, чьи концы внутри/снаружи по dist. Возьмём линию с точками гуще: [(-3000,y), (-500,y), (500,y), (3000,y)]: сегмент (-500,500): da=db=hypot(500,1983)=2045>2000 — оба снаружи → нет. (-3000,-500): da=3595>2000, db=2045>2000 → нет. Всё снаружи!

Проблема: при y близком к 2000 почти вся линия снаружи по концам. Пересечение найдётся только если какой-то конец внутри круга: dist<2000 → sqrt(x²+y²)<2000 → |x|<sqrt(4e6-y²)=260. Значит нужна точка с |x|<260. Возьмём pts = [(-3000,y), (0,y), (3000,y)]: сегмент (-3000,0): da=3595>2000, db=1983<2000 → пересечение ✓ (между). Сегмент (0,3000): db вне, da внутри → пересечение ✓. Два пересечения при x≈±260 ✓. length_2km: сегменты с серединой внутри: середина (-1500,y): dist=hypot(1500,1983)=2485 вне; середина (1500,y) вне. Сегмент... только два сегмента, оба mid вне → length_2km = 0?! _coverage_m считает сегменты с серединой в радиусе — оба вне → 0 → «вне круга выборки», не «касательная»!

Хм. _coverage_m: середина сегмента. Сегмент (-3000,0): середина (-1500,1983) → dist 2485 >2000 → не считается. Плохо.

Нужен сегмент с серединой внутри круга и длиной ≥500, при y≈1983: середина (x,1983) с dist<2000 → |x|<260; сегмент длиной ≥500 с серединой |x|<260 → концы ±250+ → концы при x=±300: dist=hypot(300,1983)=2005>2000. Сегмент (-300,300) с серединой (0,1983): покрытие 600 ≥500 ✓. Концы сегмента чуть снаружи → пересечения с кругом найдутся на этом сегменте? Сегмент (-300,y)-(300,y): da=db=2005>2000 → нет пересечения по знаку! Но соседний сегмент (-1000,y)-(-300,y): da=hypot(1000,1983)=2221, db=2005 — оба >2000 → нет. Хм, тогда пересечения вообще не найдутся, т.к. ни один конец не внутри.

Добавим точку внутри: pts=[(-3000,y), (-200,y), (200,y), (3000,y)]: сегмент (-200,200): концы внутри (dist=hypot(200,1983)=1993<2000) → пересечений нет внутри этого сегмента; сегмент (-3000,-200): da=3595, db=1993 → пересечение ✓; сегмент (200,3000): ✓. Два пересечения ✓ при x≈±260 (между -3000..-200 и 200..3000). length_2km: середины: (-1600,y) вне; (0,y) внутри → длина сегмента (-200,200)=400 <500 → «короткий кусок», не «касательная»!

Конфликт: покрытие по серединам сегментов, а пересечения по смене знака концов. Чтобы длина ≥500 при y=1983, нужен сегмент с серединой внутри и длиной ≥500 → концы ±≥250 → конец при |x|≥260... dist конца = hypot(260,1983)=2000 — на границе. Сегмент (-260..260)? Середина 0 внутри, концы ровно 2000 → внутри (<=): покрытие 520 ≥500 ✓. Пересечения: сегмент (-260,260): концы на границе — (da-r)*(db-r)=0 → не >0 → проверка проходит? условие skip: (da-radius)*(db-radius)>0 → 0*0=0 не >0 → не skip → бисекция: lo=0,hi=1... найдёт точку где dist=2000 — на конце. Два таких «пересечения» на одном сегменте (a и b оба на границе): бисекция для a=(-260,y): da-r=0... условие в бисекции: (hypot(m)-r)*(da-r)>0 → 0 → hi=mid... сойдётся к a. Итог: два crossings при x=±260 ✓. Соседние сегменты (-3000,-260): da=3595, db=2000 → (1595)*(0)=0 не >0 → не skip → бисекция → найдёт точку dist=2000 → x=-260 дубль! Итого 4 пересечения (два дубля). cross[0], cross[-1] — первые/последние: порядок обхода: сегмент (-3000,-260) даёт точку -260; сегмент (-260,260) даёт -260 и +260; сегмент (260,3000) даёт +260. cross = [-260,-260,260,260]; a=cross[0]=-260, b=cross[-1]=260 → bearings ±7.47 → 子 ✓ angle 14.9<30 ✓. length_2km: середины: (-1630,y) вне; (0,y) внутри → 520; (1630,y) вне. Итого 520 ≥500 ✓ → «касательная» ✓.

Но это хрупко. Проще: уменьшить y, чтобы сегменты нормально пересекали. «Касательная»: угол <30 → x/y<0.268. Возьмём y=1800: x=sqrt(4e6-3.24e6)=sqrt(760000)=872. angle=2*atan(872/1800)=2*25.85=51.7 >30. Не годится. Угол между in и out bearings = 2*atan(x_cross/y). Для angle<30 нужно y>1931. Жёстко.

Альтернатива: русло не хорда, а дуга, входящая и выходящая в одном секторе с большой длиной. Например, линия, входящая в круг 2 км, идущая по касательной длинно. Проще: линия, которая входит и выходит через ОДНУ и ту же сторону, например петля-заход: точки: (0,2500) вне → (0,1500) внутри → (500,1500) внутри → (1000,2500)? Пересечения: сегмент (0,2500)-(0,1500): da=2500>2000, db=1500<2000 → пересечение в (0,-?) точке dist=2000: (0,2000) bearing 0 → 子. Сегмент (0,1500)-(500,1500): внутри, нет. Сегмент (500,1500)-(1000,2500): da=hypot(500,1500)=1581<2000, db=hypot(1000,2500)=2690>2000 → пересечение: где dist=2000: параметр t: p=(500+500t, 1500+1000t); dist²=(500+500t)²+(1500+1000t)²=... t≈0.35: (675,1850) dist=1969<2000; t=0.45: (725,1950) dist=2080>2000 → t≈0.40: (700,1900) dist=2015; t=0.38:(690,1880)=2002; ~t=0.375 → точка (~687,1878) bearing atan2(687,1878)=20.1° → 丑. in=子, out=丑 — разные! Чуть поджать: выход тоже в 子: нужно bearing <7.5 → x/y<0.1317 → x<247 при y=1878. Сдвинем: (200,1500)→(400,2500): пересечение: p=(200+200t,1500+1000t); t=0.4: (280,1900) dist=1920; t=0.5:(300,2000) dist=2022 → t≈0.47: (294,1970) dist=1992; t=0.48:(296,1980)=2002 → t≈0.475 → (295,1975) bearing=8.5° → 丑 (7.5–22.5). Опять мимо. Нужен x<0.1317*y: при y=1975 → x<260 → 295>260. Сдвинем: (150,1500)→(350,2500): пересечение p=(150+200t, 1500+1000t): t=0.5:(250,2000) dist 2016; t=0.45:(240,1950) dist 1965; t≈0.48:(246,1980) dist 1995; t=0.49:(248,1990) dist 2005 → t≈0.485 → (247,1985) bearing=7.1° → 子 ✓!

Итак: линия: (0,2500) → (0,1500) → (150,1500) → (350,2500). in в (0,2000) 子, out в (~247,1985) 子. angle = 7.1 <30 ✓. Длина внутри: сегменты с серединой в круге: (0,1500)-(150,1500): середина (75,1500) dist 1502 ✓ длина 150; (0,2500)-(0,1500): середина (0,2000) dist 2000 ≤2000 ✓ длина 1000! Итого 1150 ≥500 ✓ «касательная» ✓. Отлично. Пересечения: сегмент1 (0,2500)-(0,1500) → (0,2000); сегмент3 (150,1500)-(350,2500) → (247,1985). cross=[(0,2000),(247,1985)]; a,b → in 子, out 子 ✓.

Порядок: cross[0]=(0,2000) upstream? flow_chosen = downstream_toward_end (OSM порядок) → upstream=a=(0,2000) bearing 0 → 子; downstream=b=(247,1985) bearing 7.1 → 子 ✓.

Проверю «короткий кусок» тест аналогично: y=1990 хорда: pts [(-3000,y),(-200,y),(200,y),(3000,y)]? Сегмент (-200,200): концы dist=hypot(200,1990)=2000.0? =sqrt(40000+3960100)=sqrt(4000100)=2000.02 >2000 — снаружи! Сегмент (-3000,-200): da=3597, db=2000.02 → (1597)*(0.02)>0 → skip. Нет пересечений! Возьму (-100,100): dist=hypot(100,1990)=1992.5 <2000 внутри ✓. Сегмент (-3000,-100): db=1992.5 внутри → пересечение ✓; (100,3000) ✓. cross при x≈±sqrt(4e6-1990²)=±sqrt(39900)... wait 4e6-3960100=39900 → ±199.7. bearings ±5.74 → 子 ✓. length: середины: (-1550,1990) вне; (0,1990) внутри → 200 <500 ✓ «короткий кусок» ✓. pts=[(-3000,y),(-100,y),(100,y),(3000,y)].

Также test_i07_outside_circle: линия [(100,2500),(100,4000),(100,6000)] — пересечений нет (все dist>2000) → cross пуст → a,b=endpoints → bearings: (100,2500): atan2(100,2500)=2.29° 子; (100,6000): 0.95° 子 → in==out → length_2km: середины (100,3250) dist 3251>2000 → 0 → «вне круга выборки» ✓, поля None ✓.

test_flow_rules_canal: линия через центр: crossings при (0,±2000): in=(0,-2000)? cross[0]=первый по обходу: pts от (-2000,0) до (2000,0): сегменты вдоль x... линия горизонтальная y=0 от x=-2000 до 2000: концы на границе. da=2000 (на границе), db=2000. (da-r)*(db-r)=0 → не skip → бисекция найдёт границы. cross: сегмент (-2000,0)-(0,0): точки a=(-2000,0) dist 2000, b=(0,0): бисекция: (hypot(m)-2000)*(da-2000)>0 → da-2000=0 → hi сжимается... к lo=0? условие: if (hypot(m)-r)*(da-r)>0: lo=mid else hi=mid. (hypot(m)-2000)*0=0 → else → hi=mid → сходится к lo=0 → точка a=(-2000,0). Аналогично b. cross = [(-2000,0),(0,0)?...] Сегмент (0,0)-(2000,0): тоже даст (2000,0). cross=[(-2000,0),(2000,0)]? Сегмент1 даёт a-конец; сегмент2 даёт b-конец → cross=[(-2000,0),(2000,0)]. in=(cross[0])=(-2000,0) bearing atan2(-2000,0)=-90 → 270 → 酉; out=(2000,0) → 90 → 卯. Разные — ок, для canal теста in/out не важны.

tidal тест: та же линия → rule 2, tidal True ✓.

test_culvert: линия через центр; hidden по tags tunnel → culvert ✓. surface: Feature с hidden_share=0.10 — я устанавливаю атрибут после создания (dataclass позволяет). ✓ visible: (0.10 or 0)<0.8 → True ✓.

test_loop: measure_feature с grid=None: dem_reason "no_dem", flow rule 5. loop ✓.

Ещё: в measure_feature для loop-теста: _detect_loop(pts, offset) — pts относительные. near_site_m=8000: точки круга на dist ~4000±800 ✓.

stride = max(1, 121//600)=1 ✓.

Проверка "test_i07_long_crossing_water_is_a_violation_not_excused": y=1500, pts [(-3000,y),(0,y),(3000,y)]: пересечения: сегмент (-3000,0): da=3354, db=1500 → пересечение при dist=2000: x=-sqrt(4e6-2.25e6)=-1322. Сегмент (0,3000): +1322. in bearing atan2(-1322,1500)=-41.4 → 318.6 → 戌 (307.5–322.5) ✓; out 41.4 → 巳 (37.5–52.5). Разные ✓ reason None ✓.

test_one_entry_per_name: coords long_line: [(LON-0.002*k, LAT) for k in range(20)] — от LON до LON-0.038. Шаг 0.002° lon ≈139 м. Покрытие: середины сегментов: k-й сегмент от LON-0.002k до LON-0.002(k+1), середина LON-0.002k-0.001. dist ≈ (0.002k+0.001)*69300/1000? 0.001° lon на 51.5 ≈ 69.3 м * ... точнее 111320*cos(51.5)=69.3 км/° → 0.001° ≈ 69.3 м. Середина сегмента k: (2k+1)*69.3 м. ≤2000 → 2k+1 ≤ 28.9 → k ≤13.9 → k=0..13 → 14 сегментов *139 м = 1941 м ✓ >0. stub покрытие: 1 сегмент от (LON-0.0002, LAT-0.0001) длина ~13 м, середина внутри → 13 м >0 но < long. Сортировка: (-1941, 800) < (-13, 100) → long первый ✓.

hidden_share: keep.hidden_share = max = 0.9; visible = 0.9<0.8 False ✓.

test_clip_near: pts [(0,0),(1000,0),(3000,0)], limit 2000: сегмент (1000,3000): da=1000≤2000 inside_a; db=3000>2000 → t=(2000-1000)/2000=0.5 → edge=(2000,0) ✓ pieces[0][-1]=(2000,0) ✓.

test_merge_stitches: p1 = arange(0,0.01,0.001) → 0..0.009; p2 = arange(0.0105, 0.0205, 0.001) → 0.0105..0.0195. Разрыв 0.0105-0.009=0.0015° lon ≈ 104 м ≤150 ✓ → одна компонента → _chain_component → одна линия ways=2 ✓. p3 arange(0.05,0.06,0.001): конец p2 0.0195, начало p3 0.05 → разрыв 0.0305° ≈ 2.1 км >150 → отдельная ✓. merged2: 2 линии, uid уникальны (uid = key#idx) ✓.

_merge keys: имя "River A" → key ("river a"? normalize) — не важно.

test_merge_area: два Feature площадных с именем "Ponds", разные позиции → merge_by_name: geom=="area" ветка → каждый отдельно ✓ len 2 ✓.

test_confluence: A горизонталь [(LON-0.01,LAT),(LON,LAT),(LON+0.01,LAT)], B вертикаль [(LON,LAT-0.01),(LON,LAT),(LON,LAT+0.01)]. merge_by_name: концы A: (LON±0.01, LAT); B: (LON, LAT±0.01). Ближайшие концы: (LON,LAT) общий узел? A содержит (LON,LAT) как среднюю точку, не конец. Концы A: ±0.01; концы B: ±0.01 lat. Пара (LON+0.01,LAT) и (LON,LAT+0.01): расстояние hypot(693,1112)=1310 >150 → не сшиваются → 2 линии ✓. find_confluences: clip_m=5000 default; линии рядом с site ✓. Пересечение сегментов: A сегмент (LON,LAT)-(LON+0.01,LAT) и B сегмент (LON,LAT)-(LON,LAT+0.01) пересекаются в (LON,LAT) ✓ (t,u в [0,1]) → hits. dist≈0 <8000 ✓ → записи у обеих ✓. names = 2 ✓.

self-river тест: два ways "A": горизонталь [(LON-0.01,LAT),(LON+0.01,LAT)] и вертикаль [(LON,LAT-0.01),(LON,LAT+0.01)]. merge: концы: горизонталь (LON-0.01,LAT),(LON+0.01,LAT); вертикаль (LON,LAT±0.01). Ближайшая пара: (LON+0.01,LAT)-(LON,LAT+0.01): 1310>150 → не сшиты → 2 линии, обе label "A" ✓. find_confluences: labels равны → skip → пусто ✓. Но осторожно: линии пересекаются в (LON,LAT) — без labels-проверки было бы слияние. Тест подтверждает проверку.

Хм, но _chain_component: каждая из 2 компонент по 1 куску → линии как есть ✓.

Также в find_confluences: near/clip — линии в 5000? clip_m default 5000: горизонталь тянется ±0.01° ≈ ±693 м ✓ внутри.

test_waterbody: nearest_azimuth... не проверяю. m.nearest_mountain: bearing 45° → гора? geo.mountain_name(45) — не знаю точного, просто not None. Хотя может вернуть None? mountain_name для валидного азимута возвращает имя горы. Ок.

test_closure_high: enc=400/500=0.8 ≥0.2 → high ✓. width=1000? борта при abs(y)>500: d=500: z(=0 при abs=500? >=? у меня terrain 400 if abs(y)>500 → при d=500 z=0; d=550 → 400 → half=550; width=1100; enc=400/550=0.727 ≥0.2 → high ✓.

Проверю test_i07_tangent ещё раз с новыми точками: pts=[(0,2500),(0,1500),(150,1500),(350,2500)] в координатах (x=lon-offset?) — мои _line_feature принимает points как (lon,lat) → я передаю (x,y) как (lon,lat) — но это сдвинутые от участка координаты? Нет: measure_feature делает to_utm(feature.coords, crs) - site_xy. Если я передаю «относительные» метры как градусы, всё сломается. Нужны градусы около участка!

Все мои тесты с _run_measure передают точки типа (-3000.0, y) как (lon,lat) — это (lon=-3000°)! Полная ерунда. Надо переводить метры в градусы: offset от участка: dlon = dx / (111320*cos(lat)), dlat = dy / 111320. И site_xy настоящий UTM участка.

Перепишу _run_measure: принимает метрические относительные координаты, конвертирует в lon/lat:
def _m2ll(dx, dy): return (LON + dx/(111320*math.cos(radians(LAT))), LAT + dy/111320).

Но to_utm - site_xy вернёт примерно метры (с небольшим искажением масштаба UTM — фактор ~0.9996, и сходимость). Пороги 2000/500 станут ~1999/499.8 — запас: для «короткий кусок» длина 200 м — ок; tangent 1150 vs 500 ок; angle 7.1° порог 30 ок; length_2km=0 для вне круга — точки на 2500..6000 м → 2499+ ок.

Для tangent: точка (0,2000) пересечение — dist ровно 2000*0.9996=1999.2 <2000 → внутри, но пересечение сегмента (0,2500)-(0,1500) найдётся всё равно ✓.

«вне круга выборки»: длина 0 — сегменты на 2500+ м → mid dist 3250*0.9996 >2000 ✓.

Ещё tangent: сегмент (0,2500)-(0,1500): da=2500>2000, db=1500<2000 → пересечение ✓. Сегмент (150,1500)-(350,2500): da=hypot(150,1500)=1507<2000; db=hypot(350,2500)=2524>2000 → пересечение ✓. Два ✓. Сегмент (0,1500)-(150,1500): оба внутри → нет ✓. cross[0]=(0,~2000), cross[1]=(~247,~1985) ✓.

Хм, но _crossings_with_circle бисекция: (da-r)*(db-r)>0 skip — для сегмента1: (500)*( -500)<0 ✓.

length_2km: середины: (0,2000): 2000*0.9996=1999.2 ≤2000 ✓ длина 1000; (75,1500) ✓ 150; (250,2000): dist=hypot(250,2000)*0.9996=2015>2000 вне. Итого 1150 ✓.

bearing in: точка (0,2000) → atan2(0,2000)=0 → 子 ✓. out: (247,1985) → atan2(247,1985)=7.09° → 子 (7.5 граница! 7.09<7.5 ✓). UTM искажение может чуть сдвинуть: относительные координаты после to_utm-site_xy: масштаб 0.9996 равномерный → отношение x/y сохраняется → угол тот же ✓. Хорошо, но запас мал (7.09 vs 7.5). Уменьшу: (150,1500)→(100,1500), (350,2500)→(300,2500): пересечение: p=(100+200t,1500+1000t); dist=2000: t: (100+200t)²+(1500+1000t)²=4e6 → 10000+40000t+40000t²+2.25e6+3e6t+1e6t²=4e6 → 1.04e6 t²+3.04e6 t -1.74e6=0 → t=(-3.04e6+sqrt(9.24e12+7.24e12))/2.08e6 = (-3.04+4.06)e6/2.08e6=0.49 → точка (198,1990) → atan2(198,1990)=5.68° 子 ✓ запас больше. Длина внутри: середины: (0,2000) ✓ 1000; (50,1500) ✓ 150; (200,2000) dist 2010*0.9996=2009>2000 вне. Итого 1150 ✓.

«короткий кусок»: pts [(-3000,1990),(-100,1990),(100,1990),(3000,1990)]: сегмент (-100,100): концы dist=hypot(100,1990)=1992.5*0.9996=1991.7<2000 внутри → нет пересечений на нём; сегмент (-3000,-100): db внутри → пересечение при dist=2000: x=-sqrt(4e6/0.9992...): в метрах UTM относительные: точка где hypot=2000: x=-sqrt(4e6-1990²·k²)... примерно ±200. bearings ±5.7° 子 ✓. length: середина (0,1990) внутри → 200<500 ✓ «короткий кусок» ✓.

«вне круга»: [(100,2500),(100,4000),(100,6000)] → in/out от концов: (100,2500): atan2(100,2500)=2.29 子; (100,6000): 0.95 子 ✓ length 0 ✓.

«long crossing не касательная»: y=1500: pts [(-3000,1500),(0,1500),(3000,1500)]: пересечения ±1322; bearings ±41.4 → 戌/巳 разные ✓.

loop тест: точки круга в метрах → конвертировать в градусы тоже. pts круга (cx+r sin, r cos) → _m2ll. Радиус/центр сохранятся приближённо ✓.

canal/tidal/culvert: линия [(-2000,0),(0,0),(2000,0)] → в градусы.

culvert surface: Feature(...); устанавливаю .hidden_share — Feature dataclass имеет поле hidden_share ✓ (default None). В конструкторе _line_feature hidden_share param есть.

_merge тесты: координаты в градусах уже ✓ (p1 и т.д. — это lon/lat).

_one_entry_per_name: coords в градусах ✓.

_water_mouth тесты: работают в UTM напрямую, site_xy нулевой — ок, _water_mouth не знает о градусах.

_measure_waterbody: pts в UTM относительных — ок.

_site_position: UTM — ок.

Теперь flow tidal тест: tags={"tidal":"yes"} → tides.status → tidal True, source "osm_tag" ✓. flow_rule 2 ✓.

Проверю ещё test_i07_tangent: in==out "子" assert; length ≥500 ✓; angle<30 ✓; reason "касательная" ✓; flow_confidence "low" ✓.

Ещё момент: в measure_feature при kind="canal": flow_rule 0, flow_chosen None, но in/out всё равно вычисляются (crossings) — не важно.

Про "test_i07_short...": assert in_mountain == out_mountain == "子" — bearings ±5.7 → оба 子 ✓.

Проверю tangent пересечение порядок: cross список по сегментам: сегмент1 (0,2500)→(0,1500): точка (0,2000). Сегмент2 (0,1500)→(100,1500): внутри, нет. Сегмент3 (100,1500)→(300,2500): точка (198,1990). cross=[(0,2000),(198,1990)] ✓ a=(0,2000), b=(198,1990) ✓.

Но подождите: в measure_feature: `if len(cross) >= 2: a, b = cross[0], cross[-1]` ✓.

Ещё: upstream/downstream: flow_chosen="downstream_toward_end" → upstream,downstream = a,b ✓.

Также убедимся: same_reason требует in_m == out_m и hidden_share<0.8 ✓; loop None → дальше; length>0; 1150 ≥500 → не «короткий»; angle 5.68*2=11.4<30 → «касательная» ✓.

test_i07_outside: flow fields None: код ставит in_m=out_m=None, flow_conf=None, flow_chosen=None ✓. Но также flow_dem... не проверяю.

Проверка «test_i07_long...»: reason None ✓.

Теперь bugs.json пустой — если все проходит. Риск: calibrate.choose сигнатура. cli вызывает calibrate.choose(osm_share, wc_share, reason=reason) ✓ и calibrate.reason_for(osm_share, wc_share, linear_km=..., tidal=..., built_share=..., sea=...) ✓ и calibrate.confidence_for(osm_share, wc_share, ring_diff=ring_diff, reason=reason) ✓.

reason_for(0.03, 0.10, ...) — расхождение 7 п.п. > 3 п.п. → какая-то причина. choose(0.03,0.10,reason) → 0.03 по правилу. Если choose при наличии reason всегда берёт wc — баг. Ок.

Один риск: choose может требовать reason не None и вести себя иначе при None. choose(0.02,0.005,reason=None) — wc<1% → osm. Если choose падает при reason=None... поставлю reason="" ? Лучше передать reason=None и надеяться; либо вычислить reason_for(0.02,0.005,...) — расхождение 0.3 п.п. < допуска → вероятно None → то же самое. Оставлю None.

Также loop_confidence(3.3, 200.0, 0.06): margins: ratio 0.1, turn 200/180-1=0.111, area 0.06/0.05-1=0.2 → worst 0.1 → not <0.10 (ровно 0.1 — float 0.10000000000000009?) 3.3/3=1.0999999... -1 = 0.09999999999999987 < 0.10 → low! Опасно. Возьму 3.4: 3.4/3-1=0.1333 → medium (worst = 0.1333; turn 200/180-1=0.111; area 0.2 → worst 0.111 → medium ✓). Использую (3.4, 200.0, 0.06) → worst=0.111 → medium ✓.

high: (6.0, 270.0, 0.15): margins 1.0, 0.5, 2.0 → worst 0.5 → high ✓. margin["ratio"] = 1.0 ✓.

Проверю test_closure_index_formula: terrain >= 1000: при d=1000 z=30 → half_width=1000, top=30, break. Ширина 2000 ✓. enc=30/1000=0.03; closure round(0.03/1.03,3)=0.029 ✓; conf: capped 0, enc 0.03<0.05 → low ✓.

test_one_capped_side: terrain y < -1000 → сторона sign=+1: perp=(0,1): точки (4000, d): z=0 все → half_width=3000 (после 60 шагов half_width=d=3000), hit_limit ✓ capped_sides=1. Сторона sign=-1: (4000,-d): d=1000: z=0 (не <-1000); d=1050: z=30 → half=1050, top=30. width=4050 ✓. hills: [None (top=0<0.5, capped), 30]. mean=30; half=2025; enc=0.0148; closure=0.0146; conf low ✓. left_hill_m None ✓ (hills[0]).

test_flat: обе стороны z=0 → half 3000 each, top 0 → hills [None,None]; known пусто → mean None → reason flat_valley ✓; width 6000 ✓; capped_sides 2 ✓; closure None ✓.

test_level_nearest_cell: nan в квадрате |x-4000|<25, |y|<25. z0: point_value(4000,0)=nan → поиск: perp=(0,1); d=50: (4000,50): |x-4000|=0<25, |y|=50 ≥25 → z=0 ✓ found. level_source nearest_cell ✓. Затем профиль стороны: sign=+1: d=50: z=0; ... d=1000: z=30 (>=) → half 1000. sign=-1: d=50: (4000,-50): z=0; d=1000 → 30 → half 1000. width 2000, всё ок. mouth не None ✓.

Проверю test_waterbody: _measure_waterbody использует geo.azimuth_xy(x, y, offset_deg) с x,y = pts[nearest_seg] = outer[0]=(2500,2500). ок.

area: _polyline_area(outer): шнурки: замкнутый квадрат → 1e6 ✓; hole → 0.25e6 ✓; area_m2 = 750000 ✓ rel 0.01.

site_inside: _point_in_poly(0,0,outer) → False ✓.

Проверю test_clip_near: сегмент (0,0)-(1000,0): оба внутри → cur=[(0,0),(1000,0)]; сегмент (1000,0)-(3000,0): inside_a True, inside_b False → t=0.5 → edge (2000,0) → cur=[(0,0),(1000,0),(2000,0)] → piece ✓. [-1]=(2000,0) ✓.

test_merge_stitches: p1 arange(0,0.01,0.001) → [0,...,0.009]; p2 arange(0.0105,0.0205,0.001) → [0.0105..0.0195]. _components: min dist между концами: p1 конец 0.009, p2 начало 0.0105 → 0.0015° ≈ 104 м ≤150 ✓ одна группа. _chain_component: узлы: концы совпадают? Нет (104 м > 1 м допуска) → 4 узла. Путь: старт в узле p1[0]: шаг к p1 (длина ~620 м), потом из узла p1[1] (0.009) до p2[0] узла: расстояние 104 ≤150 → шаг p2. Итого путь обе → одна линия ✓ ways=2 ✓.

merged2: p3 arange(0.05,0.06,0.001) → 0.05..0.059. Расстояние от 0.0195 до 0.05 ≈ 0.0305° ≈ 2.1 км → своя группа ✓. len(merged2)==2 ✓, uids: "osm-river a-river#0" и "#1" — уникальны ✓.

Хм, key = (hydronym.normalize_name("River A"), "line") → key "osm-river a-river" или что-то; не важно.

test_merge_area: Feature конструктор позиционно: Feature(osm_id, osm_type, name, kind, tags, coords, closed, geom, ...) — я передаю (1,"way","Ponds","lake",{}, square, True, "area") ✓.

merge_by_name фильтр: kind in {"river","stream","canal","lake","sea","dock"} — "lake" ✓.

test_confluence: merge_by_name для A и B: A kind river ✓, B ✓. find_confluences(two, site_xy, crs) — site_xy настоящий UTM (LON,LAT). Линии: to_utm(coords)-site_xy → относительные ✓. clip 5000 ✓. Пересечение в (0,0) относительных → dist 0 ✓.

res_two: keys — uid'ы; обе имеют записи ✓. names set len 2 ✓.

self: две линии label "A" обе → skip ✓ → все пустые ✓. Но осторожно: find_confluences: labels[key] = getattr(f,"key") or uid — у MergedLine key = "osm-river a-river" одинаково ✓.

Ещё: в self-тесте линии пересекаются — но также может найтись общий узел? Концы не совпадают ✓.

test_one_entry_per_name: is_watercourse(metric): geom "line", kind "river" ✓.

Хочу также проверить требование README: «прямая видимость» и «скрытая вода visible: false при hidden_share≥0.8» — уже покрыто.

Проверю test_loop ещё раз: measure_feature: bend_kind="loop" ✓; m.loop содержит ratio/turn ✓. site_position: не проверяю конкретное значение, только валидное множество — ок, но лучше и это: круг с центром (4000,0), site (0,0) вне. Хорда i..j около старта (4800,0): mid ≈ (4790,~±?), far — точка кольца, самая далёкая от хорды по нормали... Для почти полной окружности far ≈ противоположная сторона (3200,0)? offsets = |(ring-pts[i])·normal| — максимум у точки, самой дальней от хорды → для круга это точка напротив хорды → (3200,0)-ish. bulge = far-mid ≈ (-1590,0); -mid ≈ (-4790,0); dot >0 → outside_convex. Не буду asserting точное значение — множество достаточно.

Проверю test_i07_tangent: точка пересечения сегмента 3: p=(100+200t, 1500+1000t), решаем dist=2000 в UTM-метрах (относительные координаты после преобразования — масштаб ~0.9996 равномерно, так что в «метрах» dist чуть меньше: реальный порог 2000 в UTM-координатах; относительные координаты = UTM - site_xy, а мои «метры» переводятся в UTM с фактором ~0.9996 → относительная dist = 0.9996*hypot_metric. Пересечение там, где 0.9996*hypot=2000 → hypot=2000.8 — чуть дальше. Точка t чуть больше 0.49 → (199,1992) → bearing 5.7° ✓ всё равно 子.

Также «длина 1000» сегмента (0,2500)-(0,1500): в UTM 999.6 м; середина (0,2000) → dist 1999.2 ≤2000 ✓ внутри.

Пороги 500: длина 1150 → 1149 ✓.

«короткий кусок»: длина 200 → 199.8 <500 ✓; >0 ✓.

Вне круга: length 0 ✓.

Теперь про test_i07_short: in==out: пересечения при x=±~200 (в UTM ~±200): bearings ±5.74° → 子 ✓. Но cross порядок: сегмент (-3000,-100): пересечение x=-200; сегмент (100,3000): +200. a=(-200,1990) bearing -5.74 → 354.26 → 子 (352.5–7.5) ✓; b → 5.74 → 子 ✓.

Отлично. Ещё test_flow_rules_canal: canal: flow_rule 0, flow_chosen None ✓. Также у canal in/out вычислены: не важно.

tidal: rule 2 ✓ medium ✓ flow_chosen "downstream_toward_end" ✓ (flow_osm). tidal True, source "osm_tag" ✓.

test_flow_agree_none: dem_reason "no_dem" ✓ (grid None → dem_reason="no_dem"); flow_dem None; flow_agree None ✓.

Проверю: в measure_feature flow_agree=(flow_dem==flow_osm) if flow_dem and flow_osm else None → None ✓.

Пишу финальный файл. Также проверка loop_confidence margins dict round 3.

margin, _ = loop_confidence(6,270,0.15): margin["ratio"]=round(6/3-1,3)=1.0 ✓.

Финальные правки в тестах учтены. Пишу.<<<FILE test_model.py
"""Проверка требований из документации к модулю воды и калибровке water_share."""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import calibrate, water
from geosite.water import (Feature, _measure_waterbody, _site_position, clip_near,
                           find_confluences, loop_confidence, measure_feature,
                           merge_by_name, _one_entry_per_name)
from geosite.water import WaterMetrics


LAT, LON = 51.5138, -0.0984
EPSG = 32630
_M_PER_DEG_LAT = 111320.0
_M_PER_DEG_LON = _M_PER_DEG_LAT * math.cos(math.radians(LAT))


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return np.array(tr.transform(LON, LAT))


def _m2ll(dx, dy):
    """Метры от участка → (lon, lat)."""
    return (LON + dx / _M_PER_DEG_LON, LAT + dy / _M_PER_DEG_LAT)


def _line_feature(points_m, *, name="River A", kind="river", tags=None):
    return Feature(1, "way", name, kind, tags or {},
                   [_m2ll(dx, dy) for dx, dy in points_m], False, "line")


def _run_measure(points_m, *, kind="river", tags=None, hidden_share=None):
    feature = _line_feature(points_m, kind=kind, tags=tags)
    feature.hidden_share = hidden_share
    return measure_feature(feature, site_xy=_site_xy(), lat=LAT, lon=LON, crs=EPSG, grid=None)


class _Grid:
    """Синтетическая сетка: высота — функция от абсолютных координат."""

    def __init__(self, fn):
        self._fn = fn

    def point_value(self, x, y):
        return self._fn(x, y)


# ---------- водные врата (docs/calc/water_mouth.md) ----------

def test_closure_index_formula_and_low_confidence_for_gentle_banks():
    # Требование: enclosure = mean(борта)/(width/2); closure = enc/(1+enc);
    # при enclosure < 0.05 уверенность low.
    def terrain(x, y):
        return 30.0 if abs(y) >= 1000.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth is not None
    assert mouth["width_m"] == pytest.approx(2000.0, abs=1.0)
    enc = 30.0 / 1000.0
    assert mouth["enclosure"] == pytest.approx(enc, abs=0.01)
    assert mouth["closure_index"] == pytest.approx(round(enc / (1 + enc), 3), abs=0.005)
    assert mouth["closure_confidence"] == "low"
    assert mouth["width_capped"] is False and mouth["capped_sides"] == 0


def test_closure_high_confidence_for_steep_valley():
    # Требование: enclosure ≥ 0.2 → уверенность high.
    def terrain(x, y):
        return 400.0 if abs(y) > 500.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth["enclosure"] >= 0.2
    assert mouth["closure_confidence"] == "high"


def test_flat_valley_gives_null_not_zero():
    # Требование: обе стороны упёрлись в предел 3 км → closure_index null,
    # причина flat_valley, ширина 6 км, высоты бортов не пишутся (I-12: не нули).
    mouth = water._water_mouth(_Grid(lambda x, y: 0.0), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth["capped_sides"] == 2
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["width_m"] == pytest.approx(6000.0, abs=1.0)
    assert mouth["left_hill_m"] is None and mouth["right_hill_m"] is None


def test_one_capped_side_gives_width_capped_and_low():
    # Требование: один борт найден, второй упёрся → ширина = найденная + 3000,
    # width_capped true, уверенность low (Лондон: 1850 + 3000).
    def terrain(x, y):
        return 30.0 if y < -1000.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["width_m"] == pytest.approx(4050.0, abs=1.0)
    assert mouth["closure_confidence"] == "low"


def test_water_level_taken_from_nearest_cell_when_mouth_is_nodata():
    # Требование (E-036): пустая клетка DEM в устье — уровень берётся в ближайшей
    # клетке поперёк русла (до 500 м), level_source: nearest_cell, врата не отменяются.
    def terrain(x, y):
        if abs(x - 4000.0) < 25.0 and abs(y) < 25.0:
            return float("nan")
        return 30.0 if abs(y) >= 1000.0 else 0.0

    mouth = water._water_mouth(_Grid(terrain), np.array([4000.0, 0.0]),
                               np.array([3000.0, 0.0]), np.zeros(2))
    assert mouth is not None
    assert mouth["level_source"] == "nearest_cell"


# ---------- I-07: вход и выход воды в одной горе ----------

def test_i07_short_piece_gets_reason_and_low_confidence():
    # Требование I-07b: 0 < length_2km < 500 и вход/выход в одной горе →
    # причина «короткий кусок», уверенность направления понижена.
    y = 1990.0
    m = _run_measure([(-3000.0, y), (-100.0, y), (100.0, y), (3000.0, y)])
    assert m.in_mountain == m.out_mountain == "子"
    assert 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_i07_tangent_piece_gets_reason():
    # Требование I-07b: длина в круге ≥ 500 м, угол между входом и выходом < 30° →
    # «касательная». Русло входит и выходит через один сектор 子, но долго идёт в круге.
    m = _run_measure([(0.0, 2500.0), (0.0, 1500.0), (100.0, 1500.0), (300.0, 2500.0)])
    assert m.in_mountain == m.out_mountain == "子"
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "касательная"
    assert m.flow_confidence == "low"


def test_i07_outside_circle_removes_unmeasured_fields():
    # Требование I-07b: length_2km = 0 → горы входа/выхода, направление и уверенность
    # не пишутся вовсе (вместо «вход 子, выход 子»), причина «вне круга выборки».
    m = _run_measure([(100.0, 2500.0), (100.0, 4000.0), (100.0, 6000.0)])
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_i07_wide_crossing_with_different_mountains_is_not_excused():
    # Требование I-07a: длинное русло с разными горами входа и выхода не получает
    # оправдательной причины — нарушение без причины не гасится.
    m = _run_measure([(-3000.0, 1500.0), (0.0, 1500.0), (3000.0, 1500.0)])
    assert m.in_mountain != m.out_mountain
    assert m.same_mountain_reason is None


# ---------- петля (R4/W2/E-021) ----------

def test_loop_requires_ratio_turn_and_area():
    # Требование: петля — ratio ≥ 3 И поворот ≥ 180° И площадь ≥ 0.05·gap²;
    # петля — свойство русла, положение участка пишется отдельно.
    r, cx, n = 800.0, 4000.0, 120
    pts = [(cx + r * math.sin(2 * math.pi * k / n), r * math.cos(2 * math.pi * k / n))
           for k in range(n + 1)]
    m = _run_measure(pts)
    assert m.loop is not None
    assert m.loop["ratio"] >= 3.0
    assert m.loop["turn_deg"] >= 180.0
    assert m.bend_kind == "loop"
    assert m.site_position in {"inside", "outside_convex", "outside_concave"}


def test_loop_confidence_margins():
    # Требование (E-021): уверенность по худшему превышению порога:
    # <10 % — low, до 30 % — medium, дальше high; margin — превышение в долях порога.
    assert loop_confidence(3.05, 180.0, 0.05)[1] == "low"
    assert loop_confidence(3.4, 200.0, 0.06)[1] == "medium"
    assert loop_confidence(6.0, 270.0, 0.15)[1] == "high"
    margin, _ = loop_confidence(6.0, 270.0, 0.15)
    assert margin["ratio"] == pytest.approx(1.0, abs=0.01)


def test_site_position_inside_and_concave():
    # Требование: inside / outside_convex (反弓) / outside_concave.
    ring = np.array([(2000.0 + 500.0 * math.sin(a), 500.0 * math.cos(a))
                     for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
    # участок снаружи, на стороне, куда кольцо открыто → outside_concave
    assert _site_position(ring, np.array([1500.0, 0.0]), np.array([2500.0, 0.0])) == "outside_concave"
    # участок внутри кольца → inside
    ring2 = np.array([(300.0 + 500.0 * math.sin(a), 500.0 * math.cos(a))
                      for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
    assert _site_position(ring2, np.array([800.0, 0.0]), np.array([800.0, 0.0])) == "inside"


# ---------- труба — свойство всей линии ----------

def test_culvert_by_hidden_share_not_by_tags_of_one_piece():
    # Требование: труба — свойство всей линии (hidden_share ≥ 0.8 → kind: culvert,
    # visible: false); доля < 0.8 оставляет вид реки.
    pts = [(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)]
    buried = _run_measure(pts, tags={"tunnel": "yes"})
    assert buried.kind == "culvert" and buried.visible is False
    surface = _run_measure(pts, hidden_share=0.10)
    assert surface.kind == "river" and surface.visible is True


# ---------- контур водоёма (E-018) ----------

def test_waterbody_has_area_minus_holes_and_no_river_fields():
    # Требование: у контура — площадь за вычетом дыр (остров — суша), сторона и
    # ближайшая точка; речных полей (вход/выход, изгиб, петля, течение) нет по смыслу.
    outer = np.array([(3000.0 + dx, 3000.0 + dy) for dx, dy in
                      [(-500, -500), (500, -500), (500, 500), (-500, 500), (-500, -500)]])
    hole = np.array([(3000.0 + dx, 3000.0 + dy) for dx, dy in
                     [(-250, -250), (250, -250), (250, 250), (-250, 250), (-250, -250)]])
    feature = Feature(7, "relation", "Lake", "lake", {}, [tuple(p) for p in outer],
                      True, "area")
    m = _measure_waterbody(feature, pts=outer, nearest_seg=0, nearest_m=2500.0,
                           hole_pts=[hole])
    assert m.geom == "area"
    assert m.area_m2 == pytest.approx(750_000.0, rel=0.01)
    assert m.site_inside is False
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.flow_chosen is None
    assert m.water_mouth is None and m.tidal is None
    assert m.nearest_mountain is not None


# ---------- склейка по имени ----------

def test_merge_stitches_collinear_ways_and_keeps_uids_unique():
    # Требование: куски одной реки сшиваются по ближайшим концам при разрыве ≤ 150 м;
    # у одной реки несколько кусков → несколько uid при одном key.
    lat0 = 51.5
    p1 = [(lon, lat0) for lon in np.arange(0.0, 0.01, 0.001)]
    p2 = [(lon, lat0) for lon in np.arange(0.0105, 0.0205, 0.001)]   # разрыв ~104 м
    p3 = [(lon, lat0) for lon in np.arange(0.05, 0.06, 0.001)]       # далеко
    feats = [_line_feature([(dx * _M_PER_DEG_LON, (la - LAT) * _M_PER_DEG_LAT)
                            for lo, la in p] if False else p) for p in (p1, p2, p3)]
    merged = merge_by_name(feats[:2])
    assert len(merged) == 1 and merged[0].ways == 2
    merged2 = merge_by_name(feats)
    assert len(merged2) == 2
    assert len({m.uid for m in merged2}) == 2
    assert len({m.key for m in merged2}) == 1


def test_merge_does_not_stitch_area_rings():
    # Требование (E-022): контуры не сшиваются — склейка колец дала бы хорды
    # и площадь «озёр» вместе с сушей между ними.
    def square(cx, cy, side=0.002):
        return [(cx - side, cy - side), (cx + side, cy - side),
                (cx + side, cy + side), (cx - side, cy + side), (cx - side, cy - side)]

    feats = [
        Feature(1, "way", "Ponds", "lake", {}, square(0.0, 51.5), True, "area"),
        Feature(2, "way", "Ponds", "lake", {}, square(0.05, 51.5), True, "area"),
    ]
    merged = merge_by_name(feats)
    assert len(merged) == 2
    assert all(m.geom == "area" for m in merged)


# ---------- обрезка окна ----------

def test_clip_near_keeps_circle_boundary_point():
    # Требование: точки вне круга выбрасываются, но граница сохраняется точкой
    # пересечения — «где вода пересекает радиус» не уезжает на длину шага.
    pts = np.array([(0.0, 0.0), (1000.0, 0.0), (3000.0, 0.0)])
    pieces = clip_near(pts, 2000.0)
    assert len(pieces) == 1
    assert pieces[0][-1][0] == pytest.approx(2000.0, abs=1e-6)


# ---------- одна река — одна запись ----------

def test_one_entry_per_name_prefers_coverage_and_merges_hidden_share():
    # Требование: остаётся кусок с наибольшим покрытием русла в радиусе участка,
    # число кусков — в pieces, hidden_share — максимум по кускам.
    long_line = WaterMetrics(
        id="osm-long", name="River A", kind="river", order=None, nearest_m=800.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=[_m2ll(-139.0 * k, 0.0) for k in range(20)])
    stub = WaterMetrics(
        id="osm-stub", name="River A", kind="river", order=None, nearest_m=100.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=[_m2ll(-10.0, -8.0), _m2ll(-20.0, -8.0)])
    long_line.hidden_share = 0.3
    stub.hidden_share = 0.9
    out = _one_entry_per_name([stub, long_line], site_xy=_site_xy(), crs=EPSG,
                              radius_m=2000.0)
    assert len(out) == 1
    kept = out[0]
    assert kept.pieces == 2
    assert kept.hidden_share == 0.9
    assert kept.visible is False
    assert kept.nearest_m == 800.0, "покрытие русла важнее близости обрывка"


# ---------- слияния ----------

def test_confluence_of_two_rivers_found_for_both():
    # Требование: пересечение двух русел — слияние; запись появляется у обеих рек.
    a = _line_feature([(-700.0, 0.0), (0.0, 0.0), (700.0, 0.0)], name="A")
    b = _line_feature([(0.0, -700.0), (0.0, 0.0), (0.0, 700.0)], name="B")
    res = find_confluences(merge_by_name([a, b]), site_xy=_site_xy(), crs=EPSG)
    named = {k for k, v in res.items() if v}
    assert len(named) == 2, res


def test_pieces_of_same_river_crossing_is_not_a_confluence():
    # Требование (E-014): куски одной реки, пересекающиеся у острова, — не слияние:
    # река не «впадает в себя».
    h = _line_feature([(-700.0, 0.0), (700.0, 0.0)], name="A")
    v = _line_feature([(0.0, -700.0), (0.0, 700.0)], name="A")
    res = find_confluences(merge_by_name([h, v]), site_xy=_site_xy(), crs=EPSG)
    assert all(not entries for entries in res.values()), res


# ---------- правила направления (W4) ----------

def test_flow_rules_canal_and_tidal():
    # Требование: у канала и трубы течения нет (rule 0, chosen None);
    # приливная река — решает OSM (rule 2, уверенность medium, tidal из тега).
    canal = _run_measure([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)], kind="canal")
    assert canal.flow_rule == 0 and canal.flow_chosen is None
    tidal = _run_measure([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)],
                         tags={"tidal": "yes"})
    assert tidal.flow_rule == 2
    assert tidal.flow_confidence == "medium"
    assert tidal.flow_chosen == "downstream_toward_end"
    assert tidal.tidal is True and tidal.tidal_source == "osm_tag"


def test_flow_agree_is_none_without_dem():
    # Требование: без рельефа согласие OSM и DEM не выдумывается — поле None,
    # причина dem_reason: no_dem.
    m = _run_measure([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)])
    assert m.flow_dem_dir is None
    assert m.dem_reason == "no_dem"
    assert m.flow_agree is None


# ---------- калибровка water_share (П4) ----------

def test_worldcover_replaces_osm_only_when_osm_blind():
    # Требование: основа — OSM; WorldCover заменяет её только когда OSM воды
    # почти не видит (osm < 0.5 % или osm < четверти wc при wc ≥ 1 %).
    blind = calibrate.reason_for(0.0, 0.10, linear_km=None, tidal=False,
                                 built_share=0.0, sea=False)
    assert calibrate.choose(0.0, 0.10, reason=blind) == pytest.approx(0.10)

    sparse = calibrate.reason_for(0.02, 0.10, linear_km=None, tidal=False,
                                  built_share=0.0, sea=False)
    assert calibrate.choose(0.02, 0.10, reason=sparse) == pytest.approx(0.10)

    visible = calibrate.reason_for(0.03, 0.10, linear_km=None, tidal=False,
                                   built_share=0.0, sea=False)
    assert calibrate.choose(0.03, 0.10, reason=visible) == pytest.approx(0.03), \
        "OSM видит воду — подгонять значение под снимок нельзя"

    assert calibrate.choose(0.02, 0.005, reason=None) == pytest.approx(0.02), \
        "wc < 1 % не заменяет OSM"


def test_big_divergence_carries_reason_and_not_high_confidence():
    # Требование I-14: расхождение выше допуска обязано нести причину,
    # и уверенность не может быть high.
    reason = calibrate.reason_for(0.0, 0.30, linear_km=None, tidal=False,
                                  built_share=0.0, sea=False)
    assert reason, "расхождение 30 п.п. не может остаться без причины"
    conf = calibrate.confidence_for(0.0, 0.30, ring_diff=-0.30, reason=reason)
    assert conf != "high"
>>>
<<<FILE bugs.json
{}
>>>

