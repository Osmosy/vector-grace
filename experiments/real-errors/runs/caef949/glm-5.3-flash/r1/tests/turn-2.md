<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 103751, "completion_tokens": 7821, "total_tokens": 111572, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2047}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01947315, "allowance": 0.01947315, "tokens": {"input": 103751, "output": 7821, "reasoning": 2047, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований из документации к модулю воды и калибровке water_share."""

from __future__ import annotations

import math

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
_M_PER_DEG_LAT = 111320.0
_M_PER_DEG_LON = _M_PER_DEG_LAT * math.cos(math.radians(LAT))


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return np.array(tr.transform(LON, LAT))


def _m2ll(dx, dy):
    """Метры от участка → (lon, lat)."""
    return (LON + dx / _M_PER_DEG_LON, LAT + dy / _M_PER_DEG_LAT)


def _line_feature(points_m, *, name="River A", kind="river", tags=None,
                  hidden_share=None):
    """Feature с координатами, заданными в метрах от участка."""
    return Feature(1, "way", name, kind, tags or {},
                   [_m2ll(dx, dy) for dx, dy in points_m], False, "line",
                   hidden_share=hidden_share)


def _deg_feature(points_ll, *, name="River A", kind="river"):
    """Feature с координатами в градусах (для склейки и слияний)."""
    return Feature(1, "way", name, kind, {}, [(lo, la) for lo, la in points_ll],
                   False, "line")


def _merged_line(points_m, *, name="River A", kind="river", tags=None,
                 hidden=False, hidden_share=None):
    """MergedLine — то, что measure_feature получает в живом конвейере."""
    return MergedLine(f"osm-{name}", name, kind,
                      [_m2ll(dx, dy) for dx, dy in points_m], 1, hidden,
                      hidden_share, tags=dict(tags or {}))


def _run_measure(points_m, *, kind="river", tags=None, hidden_share=None,
                 feature=None):
    if feature is None:
        feature = _line_feature(points_m, kind=kind, tags=tags,
                                hidden_share=hidden_share)
    return measure_feature(feature, site_xy=_site_xy(), lat=LAT, lon=LON,
                           crs=EPSG, grid=None)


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
    # оправдательной причины — нарушение не гасится подстановкой повода.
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
    assert _site_position(ring, np.array([1500.0, 0.0]),
                          np.array([2500.0, 0.0])) == "outside_concave"
    # участок внутри кольца → inside
    ring2 = np.array([(300.0 + 500.0 * math.sin(a), 500.0 * math.cos(a))
                      for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
    assert _site_position(ring2, np.array([800.0, 0.0]),
                          np.array([800.0, 0.0])) == "inside"


# ---------- труба — свойство всей линии ----------

def test_culvert_by_hidden_share_not_by_tags_of_one_piece():
    # Требование: труба — свойство всей линии: hidden_share ≥ 0.8 → kind: culvert,
    # visible: false; доля < 0.8 оставляет вид реки, даже если у куска тег трубы.
    pts = [(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)]
    buried = _run_measure(None, feature=_merged_line(pts, tags={"tunnel": "yes"},
                                                     hidden=True, hidden_share=0.9))
    assert buried.kind == "culvert" and buried.visible is False
    surface = _run_measure(None, feature=_merged_line(pts, hidden=False,
                                                      hidden_share=0.10))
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
    p1 = [(LON + k * 0.001, lat0) for k in range(10)]          # 0 … 0.009
    p2 = [(LON + 0.0105 + k * 0.001, lat0) for k in range(10)]  # разрыв ~104 м
    p3 = [(LON + 0.05 + k * 0.001, lat0) for k in range(10)]    # далеко
    feats = [_deg_feature(p) for p in (p1, p2, p3)]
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
    def metric(suffix, nearest_m, coords):
        return WaterMetrics(
            id=f"osm-{suffix}", name="River A", kind="river", order=None,
            nearest_m=nearest_m, in_mountain=None, out_mountain=None, bend=None,
            bend_kind=None, curvature_radius_m=None, straight_at_site=False,
            confluences=[], water_mouth=None, outflow_visible=None, flow_dem_dir=None,
            flow_osm_dir=None, flow_agree=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
            dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    long_line = metric("long", 800.0,
                       [_m2ll(-139.0 * k, 0.0) for k in range(20)])
    stub = metric("stub", 100.0, [_m2ll(-10.0, -8.0), _m2ll(-20.0, -8.0)])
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
    a = _deg_feature([(LON - 0.006, LAT), (LON, LAT), (LON + 0.006, LAT)], name="A")
    b = _deg_feature([(LON, LAT - 0.006), (LON, LAT), (LON, LAT + 0.006)], name="B")
    res = find_confluences(merge_by_name([a, b]), site_xy=_site_xy(), crs=EPSG)
    named = {k for k, v in res.items() if v}
    assert len(named) == 2, res


def test_pieces_of_same_river_crossing_is_not_a_confluence():
    # Требование (E-014): куски одной реки, пересекающиеся у острова, — не слияние:
    # река не «впадает в себя».
    h = _deg_feature([(LON - 0.006, LAT), (LON + 0.006, LAT)], name="A")
    v = _deg_feature([(LON, LAT - 0.006), (LON, LAT + 0.006)], name="A")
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
