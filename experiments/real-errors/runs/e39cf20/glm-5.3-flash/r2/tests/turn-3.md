<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 83580, "completion_tokens": 10112, "total_tokens": 93692, "prompt_tokens_details": {"cached_tokens": 77280}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0083194, "allowance": 0.0083194, "tokens": {"input": 6300, "output": 10112, "reasoning": 4096, "cache_read": 77280, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулю воды по документации (docs/calc/*.md, README).

Каждый тест начинается с требования — обещания о результате, а не о коде.
Входы синтетические: линии и сетки строятся в UTM вокруг участка, сеть не нужна.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature, MergedLine

LAT, LON = 51.5, -0.1
EPSG = 32630
_TR = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
SITE_XY = np.array(_TR.transform(LON, LAT))


def _to_deg(pts_utm):
    """UTM-точки относительно участка -> координаты (lon, lat) для Feature."""
    arr = np.asarray(pts_utm, float)
    xs, ys = _INV.transform(arr[:, 0] + SITE_XY[0], arr[:, 1] + SITE_XY[1])
    return list(zip([float(x) for x in xs], [float(y) for y in ys]))


def _line(pts_utm, name="R", kind="river", tags=None, osm_id=1, **extra):
    f = Feature(osm_id, "way", name, kind, tags or {}, _to_deg(np.array(pts_utm, float)), False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    for k, v in extra.items():
        setattr(f, k, v)
    return f


def _merged(pts_utm, key, uid, name="A", kind="river"):
    """Кусок реки в том виде, в каком он доходит до поиска слияний: у кусков одной реки
    один `key` (имя реки) и разные `uid`."""
    return MergedLine(key=key, name=name, kind=kind, coords=_to_deg(np.array(pts_utm, float)),
                      ways=1, hidden=False, uid=uid)


def _measure(f, grid=None):
    return water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=grid)


def _area(coords_utm, name, osm_id, holes=None, source="osm_way"):
    """Контур водоёма: замкнутый, geom=area — как его делает parse_features."""
    f = Feature(osm_id, "way", name, "lake", {"natural": "water"},
                _to_deg(np.array(coords_utm, float)), True, geom="area",
                holes=[_to_deg(np.array(h, float)) for h in (holes or [])],
                source=source)
    f.key = f"osm-{name}-lake-{osm_id}"
    return f


def _arc(radius, a0, a1, step=2.0):
    """Дуга вокруг участка: азимуты в градусах, точки в UTM."""
    angles = np.arange(a0, a1 + step / 2, step)
    return [(radius * math.sin(math.radians(a)), radius * math.cos(math.radians(a)))
            for a in angles]


# --- петля: три условия вместе (README, docs/calc: ratio>=3, поворот>=180, площадь) ---

def test_loop_requires_full_turn_not_only_ratio():
    # Требование: петля — только при ratio>=3 И повороте русла >=180° И площади кольца;
    # русло с ratio>=3, но поворотом 150° — изгиб (bend_kind "bend"), loop отсутствует.
    p1 = np.array([0.0, -6000.0])
    d1 = np.array([0.0, 1.0])
    p2 = p1 + d1 * 6000
    ang = math.radians(150)
    d2 = np.array([d1[0] * math.cos(ang) - d1[1] * math.sin(ang),
                   d1[0] * math.sin(ang) + d1[1] * math.cos(ang)])
    p3 = p2 + d2 * 6000
    pts = np.vstack([p1, p2, p3])
    m = _measure(_line(pts, osm_id=7))
    assert m.loop is None, "поворот 150° < 180° — не петля"
    assert m.bend_kind == "bend", "ratio>=3 при повороте <180° — изгиб, а не straight"


def test_loop_confidence_by_worst_margin():
    # Требование: уверенность петли — по худшему из трёх превышений порогов:
    # <10% — low, <30% — medium, дальше high; margin 0 = ровно на пороге.
    _, conf = water.loop_confidence(3.3, 198.0, 0.055)   # худший margin ~10%
    assert conf == "low"
    _, conf = water.loop_confidence(4.0, 220.0, 0.08)    # turn 22% — худший
    assert conf == "medium"
    _, conf = water.loop_confidence(6.0, 360.0, 0.2)     # все >= 30%
    assert conf == "high"
    margins, _ = water.loop_confidence(3.0, 180.0, 0.05)
    assert margins["ratio"] == 0.0 and margins["turn"] == 0.0 and margins["area"] == 0.0


def test_loop_site_position_inside():
    # Требование: положение участка относительно петли — отдельное поле site_position;
    # участок внутри кольца петли -> "inside".
    ang = np.linspace(0, 2 * math.pi, 240)
    r = 1200.0
    pts = np.column_stack([r * np.sin(ang), r * np.cos(ang)])
    pts = np.vstack([pts, pts[0] + [0.0, 0.01]])          # замкнуть
    m = _measure(_line(pts, osm_id=9))
    assert m.loop is not None and m.loop.get("is_loop") is True
    assert m.site_position == "inside"


# --- водные врата: формула и пределы (docs/calc/water_mouth.md) ---

def _valley_grid(k_left, k_right, n=161, res=50.0):
    """Долина: борт слева с уклоном k_left, справа k_right (0 — плоско). Уровень воды 100."""
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.where(xx < 0, -xx * k_left, 0.0) + np.where(xx > 0, xx * k_right, 0.0)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EPSG}", res)


def test_mouth_closure_index_matches_formula():
    # Требование: closure_index = enclosure / (1 + enclosure),
    # enclosure = mean(борта) / (ширина/2); при enclosure>=0.2 без упора уверенность high.
    k = math.tan(math.radians(30.0))
    g = _valley_grid(k, k)
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                               np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert mouth["capped_sides"] == 0 and mouth["width_capped"] is False
    hill = 50.0 * k                                   # первый шаг 50 м уже выше порога 20 м
    enc = hill / (mouth["width_m"] / 2.0)
    assert mouth["enclosure"] == pytest.approx(enc, abs=0.02)
    assert mouth["closure_index"] == pytest.approx(enc / (1.0 + enc), abs=0.01)
    assert mouth["closure_index"] >= 0.7
    assert mouth["closure_confidence"] == "high"


def test_mouth_one_capped_side_width_is_limit_plus_found():
    # Требование: упёршаяся сторона даёт ширину 3 км (предел замера, не измерение),
    # width_capped=true, уверенность low; closure_index при этом не null.
    k = math.tan(math.radians(30.0))
    g = _valley_grid(k, 0.0)                          # справа борта нет в пределах 3 км
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                               np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["closure_index"] is not None
    assert mouth["closure_confidence"] == "low"


def test_mouth_capped_side_reports_no_hill_height():
    # Требование (I-12): у упёршейся стороны высота борта не пишется — null, а не 0.
    g = _valley_grid(math.tan(math.radians(30.0)), 0.0)
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                               np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    hills = [mouth["left_hill_m"], mouth["right_hill_m"]]
    assert None in hills
    assert all(h != 0.0 for h in hills if h is not None)


# --- I-07a/I-07b: вход и выход воды в одной горе (docs/calc/invariants.md) ---

def test_same_mountain_short_piece_gets_reason_and_low_confidence():
    # Требование: видимое русло ближе 3 км, не петля, с длиной в круге 2 км < 500 м,
    # у которого вход и выход в одной горе, получает причину "короткий кусок"
    # и пониженную до low уверенность направления.
    pts = [(1500.0, -200.0), (1500.0, 200.0)]         # вся линия в одном секторе, длина 400 м
    m = _measure(_line(pts, osm_id=21))
    assert m.in_mountain is not None and m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"
    assert m.length_2km_m is not None and 0.0 < m.length_2km_m < 500.0


def test_same_mountain_tangent_gets_reason():
    # Требование: длина в круге >= 500 м, но угол между входом и выходом < 30° —
    # причина "касательная", уверенность направления low.
    pts = _arc(1500.0, 80.0, 100.0, step=1.0)         # дуга ~524 м внутри круга 2 км
    m = _measure(_line(pts, osm_id=22))
    assert m.in_mountain is not None and m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "касательная"
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg is not None and m.crossing_angle_deg < 30.0
    assert m.flow_confidence == "low"


def test_same_mountain_outside_circle_hides_unmeasured_fields():
    # Требование: русла в круге 2 км нет вовсе -> причина "вне круга выборки", при этом
    # in_mountain/out_mountain не пишутся, направление и уверенность отсутствуют —
    # пакет не выдаёт неизмеренное за измеренное.
    pts = [(3000.0, -500.0), (3000.0, 500.0)]
    m = _measure(_line(pts, osm_id=23))
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None
    assert m.length_2km_m == 0.0


# --- скрытая вода (README: труба — свойство всей линии, hidden_share>=0.8) ---

def test_hidden_share_08_makes_culvert_and_invisible():
    # Требование: доля скрытого участка >= 0.8 -> kind "culvert" и visible false,
    # независимо от тегов ближайшего куска.
    pts = [(0.0, -1000.0), (0.0, 1000.0)]
    m = _measure(_line(pts, osm_id=31, tags={"waterway": "river"}, hidden_share=0.9))
    assert m.kind == "culvert"
    assert m.visible is False


def test_mostly_surface_river_stays_visible():
    # Требование: короткий тоннель не делает поверхностную реку трубой (труба — свойство
    # всей линии, а не ближайшего куска): hidden_share < 0.8 -> вид остаётся river.
    pts = [(0.0, -1000.0), (0.0, 1000.0)]
    m = _measure(_line(pts, osm_id=32, tags={"waterway": "river"}, hidden_share=0.10))
    assert m.kind == "river"
    assert m.visible is True


# --- контур водоёма: только поля водоёма (E-018) ---

def test_waterbody_area_has_no_river_fields():
    # Требование: у контура водоёма нет входа/выхода, изгиба, петли и направления —
    # эти поля отсутствуют (None), а не равны нулю; есть площадь, сторона, site_inside.
    side = 1000.0
    pts = [(-side, -side), (side, -side), (side, side), (-side, side), (-side, -side)]
    m = _measure(_area(pts, "Pond", 41))
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.water_mouth is None
    assert m.flow_chosen is None and m.tidal is None
    assert m.area_m2 is not None and m.area_m2 == pytest.approx(side * side * 4, rel=0.02)
    assert m.site_inside is True
    assert m.nearest_mountain is not None


def test_waterbody_area_subtracts_holes():
    # Требование (E-022): площадь считается за вычетом дыр — остров внутри озера суша.
    outer = [(-1000.0, -1000.0), (1000.0, -1000.0), (1000.0, 1000.0), (-1000.0, 1000.0),
             (-1000.0, -1000.0)]
    hole = [(-400.0, -400.0), (400.0, -400.0), (400.0, 400.0), (-400.0, 400.0), (-400.0, -400.0)]
    m = _measure(_area(outer, "Lake", 42, holes=[hole], source="osm_relation"))
    assert m.area_m2 == pytest.approx(4_000_000.0 - 640_000.0, rel=0.02)


# --- слияния: только русла (E-017, I-13) ---

def test_confluence_ignores_area_contours():
    # Требование: в слияниях участвуют только линии русла; пересечение линии с контуром
    # водоёма — не впадение.
    line = _line([(0.0, -2000.0), (0.0, 2000.0)], name="A", osm_id=51)
    ring = [(-500.0, 1900.0), (500.0, 1900.0), (500.0, 2100.0), (-500.0, 2100.0),
            (-500.0, 1900.0)]
    res = water.find_confluences([line, _area(ring, "B", 52)], site_xy=SITE_XY, crs=EPSG,
                                 radius_m=8000)
    assert all(not items for items in res.values())


def test_waterbody_link_is_reported_separately():
    # Требование (E-017): вход русла в водоём пишется отдельно (waterbody_links),
    # а не как слияние.
    line = _line([(0.0, -2000.0), (0.0, 1990.0)], name="A", osm_id=53)
    ring = [(-500.0, 1900.0), (500.0, 1900.0), (500.0, 2100.0), (-500.0, 2100.0),
            (-500.0, 1900.0)]
    links = water.find_waterbody_links([line, _area(ring, "Pond", 54)],
                                       site_xy=SITE_XY, crs=EPSG, radius_m=8000)
    assert any(entry["kind"] == "enters_waterbody" for items in links.values() for entry in items)


def test_confluence_dedup_close_points():
    # Требование: точки одной пары ближе 50 м схлопываются в одну запись слияния.
    a = _line([(-4000.0, 0.0), (0.0, 0.0), (4000.0, 0.0)], name="A", osm_id=55)
    # зигзаг B пересекает A трижды в пределах 30 м друг от друга — это одно слияние
    b = _line([(0.0, -2000.0), (20.0, 20.0), (-20.0, -30.0), (-100.0, -2000.0)],
              name="B", osm_id=56)
    res = water.find_confluences([a, b], site_xy=SITE_XY, crs=EPSG, radius_m=8000)
    key_a = [k for k in res if k.startswith("osm-A")][0]
    assert len(res[key_a]) == 1


def test_same_river_pieces_are_not_confluence():
    # Требование: куски одной реки (один key, разные uid) не сливаются друг с другом —
    # это её же русло, а не впадение.
    a = _merged([(-10000.0, 0.0), (0.0, 0.0)], "osm-A-river", "osm-A-river#0")
    b = _merged([(0.0, 0.0), (0.0, 8000.0)], "osm-A-river", "osm-A-river#1")
    res = water.find_confluences([a, b], site_xy=SITE_XY, crs=EPSG, radius_m=8000)
    assert all(not items for items in res.values())


# --- склейка и одна запись на реку (E-014, E-022) ---

def test_merge_does_not_stitch_area_contours():
    # Требование: контуры водоёма не сшиваются в одну линию — склейка колец дала бы хорды
    # через сушу; два контура одного имени остаются двумя записями.
    r1 = [(-3000.0, -500.0), (-2000.0, -500.0), (-2000.0, 500.0), (-3000.0, 500.0),
          (-3000.0, -500.0)]
    r2 = [(2000.0, -500.0), (3000.0, -500.0), (3000.0, 500.0), (2000.0, 500.0),
          (2000.0, -500.0)]
    merged = water.merge_by_name([_area(r1, "Ponds", 61), _area(r2, "Ponds", 62)])
    assert len(merged) == 2
    assert all(m.geom == "area" for m in merged)


def test_one_entry_per_name_keeps_best_coverage():
    # Требование: одна река — одна запись; остаётся кусок с наибольшим покрытием русла
    # в радиусе участка, число кусков пишется в pieces, hidden_share берётся максимумом.
    near_big = _line([(100.0, -1500.0), (100.0, 1500.0)], name="R", osm_id=71)
    far_stub = _line([(5000.0, -100.0), (5000.0, 100.0)], name="R", osm_id=72)
    m1, m2 = _measure(near_big), _measure(far_stub)
    m2.hidden_share = 0.9
    kept = water._one_entry_per_name([m1, m2], site_xy=SITE_XY, crs=EPSG, radius_m=8000)
    assert len(kept) == 1
    assert kept[0].pieces == 2
    assert kept[0].hidden_share == 0.9 and kept[0].visible is False
    assert kept[0].nearest_m == pytest.approx(m1.nearest_m)


def test_coverage_m_counts_length_inside_radius():
    # Требование: _coverage_m — метры русла внутри круга заданного радиуса
    # (docs/calc/invariants.md: length_2km_m — «длина русла в круге 2 км»).
    pts = np.array([(0.0, -3000.0), (0.0, 0.0), (0.0, 3000.0)])
    coords = _to_deg(pts)
    assert water._coverage_m(coords, SITE_XY, EPSG, 2000.0) == pytest.approx(4000.0, rel=0.01)
    assert water._coverage_m(coords, SITE_XY, EPSG, 8000.0) == pytest.approx(12000.0, rel=0.01)


# --- обрезка и направление ---

def test_clip_near_keeps_circle_edge_point():
    # Требование: граница круга сохраняется точкой пересечения, а не последним узлом —
    # иначе «где вода пересекает радиус» уезжает на длину шага.
    pts = np.array([[0.0, float(y)] for y in range(0, 10001, 1000)])
    pieces = water.clip_near(pts, 5000.0)
    assert len(pieces) == 1
    dists = np.hypot(pieces[0][:, 0], pieces[0][:, 1])
    assert dists.max() == pytest.approx(5000.0, abs=1.0)


def test_straight_line_reports_no_curvature():
    # Требование: прямой участок у участка — радиус кривизны больше 5 км (или не измерен):
    # bend_kind "straight", straight_at_site true у воды рядом с участком.
    m = _measure(_line([(0.0, -1000.0), (0.0, 1000.0)], osm_id=81))
    assert m.bend_kind == "straight"
    assert m.straight_at_site is True


def test_canal_has_no_flow_direction():
    # Требование: у канала и трубы течения нет — направление не выбирается (rule 0),
    # а не выдаётся по умолчанию.
    m = _measure(_line([(0.0, -1000.0), (0.0, 1000.0)], kind="canal", osm_id=82))
    assert m.flow_rule == 0
    assert m.flow_chosen is None
    assert m.flow_confidence == "high"


def test_tidal_unknown_stays_null():
    # Требование: где нет ни тега tidal, ни записи в таблице, ни берега — tidal null,
    # без догадок (README: «нет данных — null»).
    m = _measure(_line([(0.0, -1000.0), (0.0, 1000.0)], name="Zyxwv River", osm_id=83))
    assert m.tidal is None and m.tidal_source is None


def test_explicit_flow_tag_wins():
    # Требование: явный тег direction у водотока решает направление с высокой
    # уверенностью (правило 1), раньше рельефа и приливности.
    m = _measure(_line([(0.0, -1000.0), (0.0, 1000.0)], osm_id=84,
                       tags={"waterway": "river", "direction": "down"}))
    assert m.flow_rule == 1
    assert m.flow_chosen == "downstream_toward_end"
    assert m.flow_confidence == "high"
    assert m.in_mountain is not None and m.out_mountain is not None
    assert m.in_mountain != m.out_mountain
>>>
<<<FILE bugs.json
{"test_coverage_m_counts_length_inside_radius": "_coverage_m считает длину отрезка целиком, если его середина лежит в круге: отрезок (0,-3000)-(0,0) при радиусе 2000 даёт 3000 м вместо 2000 м внутри круга. По docs/calc/invariants.md length_2km_m — «длина русла в круге 2 км», а завышение на границе круга может переводить короткий ручей через порог 500 м в I-07a/I-07b."}
>>>
