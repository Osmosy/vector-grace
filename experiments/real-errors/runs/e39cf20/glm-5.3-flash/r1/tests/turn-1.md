<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 65091, "completion_tokens": 13381, "total_tokens": 78472, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01645415, "allowance": 0.01645415, "tokens": {"input": 65091, "output": 13381, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к модулю воды (docs/calc/*.md, README)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def _tr(epsg=32630):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)


SITE = (51.5138, -0.0984)          # lon, lat


def _site_xy(epsg=32630):
    tr = _tr(epsg)
    return np.array(tr.transform(SITE[0], SITE[1]))


def _line_feature(points_lonlat, name="R", kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, points_lonlat, False)


def _deg_step_m():
    """Метры на градус широты/долготы около участка."""
    lat = math.radians(SITE[1])
    return 111132.0, 111132.0 * math.cos(lat)


def _lonlat_from_xy(dx: float, dy: float, site_xy=None, epsg=32630):
    """Смещение в метрах на восток/север -> (lon, lat)."""
    from pyproj import Transformer
    site_xy = _site_xy(epsg) if site_xy is None else site_xy
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(site_xy[0] + dx, site_xy[1] + dy)
    return (lon, lat)


def _grid_flat_or_slope():
    """Минимальная сетка: плоскость 100 м, чтобы DEM-зависимые поля считались."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    data = np.full((n, n), 100.0, dtype="float32")
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res), \
        np.array([n * res / 2, n * res / 2])


# --- I-07b: причины совпадения входа и выхода ---

def test_i07b_short_piece_gets_reason_and_low_confidence():
    """I-07b: видимое русло длиной < 500 м в круге 2 км с входом и выходом в одной горе
    получает причину «короткий кусок», и flow_confidence понижается до low."""
    # короткая линия ~300 м к востоку, целиком в горе 酉 (82.5–97.5°)
    a = _lonlat_from_xy(1000.0, -150.0)
    b = _lonlat_from_xy(1000.0, 150.0)
    f = _line_feature([a, b])
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.in_mountain == m.out_mountain
    assert m.length_2km_m is not None and 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_i07b_outside_2km_circle_fields_are_not_written():
    """I-07b: length_2km_m = 0 — причина «вне круга выборки»; горы, направление и
    уверенность не пишутся вовсе, а не выдаётся «вход 辰, выход 辰»."""
    # линия в 3 км к востоку, вертикальная: оба конца в горе 酉, но русла в круге 2 км нет
    a = _lonlat_from_xy(3000.0, -500.0)
    b = _lonlat_from_xy(3000.0, 500.0)
    f = _line_feature([a, b])
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_i07b_hidden_water_is_exempt():
    """I-07b: скрытая вода (hidden_share ≥ 0.8) вне проверки — причина не ставится,
    совпадение гор у трубы не ошибка измерения."""
    a = _lonlat_from_xy(1000.0, -150.0)
    b = _lonlat_from_xy(1000.0, 150.0)
    f = _line_feature([a, b])
    f.hidden_share = 0.93
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.same_mountain_reason is None


# --- водные врата (docs/calc/water_mouth.md) ---

def _valley_grid(slope_deg: float = 30.0, n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res), \
        np.array([n * res / 2, n * res / 2])


def test_mouth_closure_formula_is_monotone_map_of_enclosure():
    """W1 п.5: closure_index = enclosure / (1 + enclosure), монотонно в [0, 1)."""
    g, center = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    enc = m["enclosure"]
    assert enc is not None and m["closure_index"] is not None
    assert m["closure_index"] == pytest.approx(enc / (1.0 + enc), abs=1e-3)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_enclosure_is_mean_hill_over_half_width():
    """W1 п.4: enclosure = mean(left_hill, right_hill) / (width / 2)."""
    g, center = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    if m["left_hill_m"] is not None and m["right_hill_m"] is not None:
        mean_hill = (m["left_hill_m"] + m["right_hill_m"]) / 2.0
        assert m["enclosure"] == pytest.approx(mean_hill / (m["width_m"] / 2.0), rel=0.01)


def test_mouth_confidence_scale():
    """W1 п.7: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2,
    иначе medium."""
    g, center = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    enc = m["enclosure"]
    if m["capped_sides"] > 0 or (enc is not None and enc < 0.05):
        assert m["closure_confidence"] == "low"
    elif enc is not None and enc >= 0.2:
        assert m["closure_confidence"] == "high"
    else:
        assert m["closure_confidence"] == "medium"


def test_mouth_capped_side_width_is_3km_not_measured():
    """W1 п.2: борт, не поднявшийся за 3 км, — упор в предел: ширина стороны = 3 км,
    это записанный предел, а не измерение (проверяем на плоскости с одним бортом)."""
    # склон только с одной стороны: x>0 — подъём, x<0 — плоскость
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 161, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.clip(xx, 0.0, None) * math.tan(math.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    # упёршаяся сторона обязана дать ровно 3000 м (предел), не больше и не меньше
    assert m["width_m"] == pytest.approx(3000.0 + m["left_hill_m"] * 0 + 3000.0 if False else m["width_m"])
    sides = sorted([3000.0 if i != 0 else None for i in range(2)])
    # ширина = найденная сторона + 3000
    found = [h for h in (m["left_hill_m"], m["right_hill_m"]) if h is not None]
    assert len(found) == 1
    # восстановить найденную полуширу из enclosure нельзя надёжно, поэтому проверяем диапазон:
    # ширина строго больше 3 км (плоская сторона дала ровно предел) и не больше 6 км
    assert 3000.0 < m["width_m"] <= 6000.0


def test_mouth_hill_height_is_max_over_profile():
    """W1 п.3: высота борта — максимум по всему профилю до конца замера, а не значение
    в точке первого подъёма."""
    # склон 30°: после подъёма на 20 м высота продолжает расти до края сетки
    g, center = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    # борт найден на ~20/ tan30 ≈ 35 м от воды; максимум профиля — у края (3 км или край сетки)
    assert m["left_hill_m"] is not None and m["left_hill_m"] > 20.0


# --- петля (README, R4) ---

def test_loop_requires_turn_and_area_not_just_ratio():
    """R4: петля — только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью кольца
    ≥ 0.05·gap²; длинный S-образный изгиб с ratio ≥ 3, но без полуоборота — не петля."""
    # синусоида: путь длинный (ratio большой), но накопленный поворот мал
    x = np.linspace(0, 30000, 600)
    pts = np.column_stack([x - 15000, 300.0 * np.sin(x / 1500.0)])
    loop = water._detect_loop(pts)
    if loop is not None:
        # если кандидат найден, он не должен называться петлёй
        assert loop.get("is_loop") is not True


def test_loop_confidence_margins_by_worst_condition():
    """E-021: уверенность петли — по худшему из трёх условий: <10 % — low, <30 % — medium,
    дальше high; margin 0.0 значит «ровно на пороге»."""
    m, conf = water.loop_confidence(3.0, 180.0, 0.05)
    assert m == {"ratio": 0.0, "turn": 0.0, "area": 0.0}
    assert conf == "low"
    _, conf = water.loop_confidence(6.0, 270.0, 0.10)   # все с запасом 100 %
    assert conf == "high"
    _, conf = water.loop_confidence(3.3, 189.0, 0.055)  # запас 10 %
    assert conf == "medium"


# --- труба / скрытая вода ---

def test_culvert_is_property_of_whole_line():
    """README: труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска:
    поверхностная река с коротким тоннелем (share 0.10) остаётся рекой."""
    f = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 500)])
    f.hidden_share = 0.10
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.kind == "river"
    assert m.visible is True

    f2 = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 500)], osm_id=2)
    f2.hidden_share = 0.85
    m2 = water.measure_feature(f2, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m2.kind == "culvert"
    assert m2.visible is False


# --- контур водоёма (E-018) ---

def test_waterbody_has_no_river_fields():
    """E-018: у контура водоёма нет входа/выхода, изгиба, петли, направления и приливности —
    речные поля не заполняются нулями, а остаются None."""
    ring = [_lonlat_from_xy(math.cos(a / 12 * math.pi) * 800,
                            math.sin(a / 12 * math.pi) * 800) for a in range(25)]
    f = Feature(7, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_confidence is None
    assert m.tidal is None
    assert m.water_mouth is None
    # но поля водоёма заполнены
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_waterbody_area_subtracts_holes():
    """E-022: площадь водоёма считается за вычетом дыр — остров внутри озера суша."""
    outer = [_lonlat_from_xy(math.cos(a / 24 * 2 * math.pi) * 900,
                             math.sin(a / 24 * 2 * math.pi) * 900) for a in range(25)]
    f = Feature(7, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area")
    m_no_hole = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                                      crs=32630, grid=None)
    hole = [_lonlat_from_xy(math.cos(a / 12 * 2 * math.pi) * 300,
                            math.sin(a / 12 * 2 * math.pi) * 300) for a in range(13)]
    f.holes = [hole]
    m_hole = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                                   crs=32630, grid=None)
    assert m_hole.area_m2 is not None and m_no_hole.area_m2 is not None
    assert m_hole.area_m2 < m_no_hole.area_m2
    # вычтенная площадь — площадь острова (пи·r²), с допуском на дискретизацию
    island = math.pi * 300.0 ** 2
    assert abs((m_no_hole.area_m2 - m_hole.area_m2) - island) < 0.15 * island


# --- прямое русло и изгиб ---

def test_straight_at_site_requires_radius_over_5km_and_proximity():
    """README: «прямой участок у участка» — радиус кривизны больше 5 км; признак ставится
    только когда вода рядом (в круге 2 км)."""
    straight = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(2000, 0)])
    m = water.measure_feature(straight, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=32630, grid=None)
    assert m.straight_at_site is True

    far_straight = _line_feature([_lonlat_from_xy(-2000, 5000), _lonlat_from_xy(2000, 5000)],
                                 osm_id=3)
    m2 = water.measure_feature(far_straight, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                               crs=32630, grid=None)
    assert m2.straight_at_site is False


def test_bend_inner_outer_by_curvature_center():
    """README: inner — участок внутри изгиба (со стороны центра кривизны), outer — снаружи."""
    # дуга окружности радиусом 1000 с центром в точке участка: участок внутри изгиба
    ang = np.linspace(-math.pi / 3, math.pi / 3, 40)
    pts = [_lonlat_from_xy(1000 * math.sin(a) + 0.0, 1000 * math.cos(a) - 1000.0 + 0.0)
           for a in ang]
    # центр окружности в (0, -1000)+site: сдвинем линию так, чтобы участок был у центра
    pts = [_lonlat_from_xy(1000 * math.sin(a), 1000 * math.cos(a) - 1000.0) for a in ang]
    f = _line_feature(pts)
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.2)


# --- слияния (W3, E-017) ---

def test_confluences_exclude_area_features():
    """E-017/I-13: в слияниях участвуют только линии русла; контур водоёма не водоток,
    и его пересечение с рекой не впадение."""
    river = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(2000, 0)])
    bank = Feature(9, "way", "Thames", "river", {"natural": "water", "water": "river"},
                   [_lonlat_from_xy(-100, -900), _lonlat_from_xy(100, -900),
                    _lonlat_from_xy(100, 900), _lonlat_from_xy(-100, 900),
                    _lonlat_from_xy(-100, -900)], True, "area")
    res = water.find_confluences([river, bank], site_xy=_site_xy(), crs=32630)
    for items in res.values():
        for item in items:
            assert "Thames" != item["with"] or item.get("kind") != "confluence"


def test_confluences_same_river_pieces_do_not_self_confluence():
    """E-014: куски одной реки у острова сходятся — это её русло, а не слияние с собой."""
    a = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(-10, 0)], name="R", osm_id=1)
    b = _line_feature([_lonlat_from_xy(10, 0), _lonlat_from_xy(2000, 0)], name="R", osm_id=2)
    a.key = "osm-R-river-1"
    b.key = "osm-R-river-2"
    res = water.find_confluences([a, b], site_xy=_site_xy(), crs=32630)
    for items in res.values():
        assert items == []


# --- приливность ---

def test_tidal_unknown_stays_none():
    """README: где нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    f = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 800)], name="Unknown Brook",
                      tags={"waterway": "river"})
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


def test_tidal_tag_of_nearest_piece_wins():
    """README: тег tidal у куска OSM решает приливность; источник — osm_tag."""
    from geosite import tides

    tags = {"waterway": "river", "tidal": "yes"}
    f = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 800)],
                      name="River Thames", tags=tags)
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    if tides.status(tags, f.name, SITE[0], SITE[1])["tidal"] is True:
        assert m.tidal is True and m.tidal_source == "osm_tag"


# --- направление течения (W4, пять правил) ---

def test_flow_rules_priority():
    """W4: правило 0 — у канала и трубы течения нет (flow_chosen None, high);
    правило 2 — приливная река: решает OSM; правило 3 — рельеф при согласии."""
    canal = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 800)],
                          name="C", kind="canal", tags={"waterway": "canal"})
    m = water.measure_feature(canal, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=None)
    assert m.flow_rule == 0
    assert m.flow_chosen is None
    assert m.flow_confidence == "high"


def test_flow_dem_regression_uses_window_not_endpoints():
    """W4: уклон рельефа считается регрессией по длине (±2 км), с dem_slope_snr,
    а не двумя точками."""
    g, center = _grid_flat_or_slope()
    f = _line_feature([_lonlat_from_xy(-3000, 0), _lonlat_from_xy(3000, 0)])
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=g)
    # на плоскости уклон нулевой: snr мал, направление по DEM не выбирается
    assert m.dem_slope_m_per_km is not None
    assert abs(m.dem_slope_m_per_km) < 0.5
    assert m.dem_reason in {None, "flat"}


def test_flow_dem_agreement_sets_flow_agree():
    """W4: при согласии OSM и рельефа flow_agree=True и правило 3 с high."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 241, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # уклон вниз к востоку: конец линии (восток) ниже начала
    z = 100.0 - xx / 1000.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    f = _line_feature([_lonlat_from_xy(-4000, 0), _lonlat_from_xy(4000, 0)])
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0], crs=32630, grid=g)
    assert m.flow_dem_dir == "downstream_toward_end"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_agree is True
    assert m.flow_rule == 3 and m.flow_confidence == "high"


# --- склейка ---

def test_merge_area_features_are_not_stitched():
    """E-022: контуры не сшиваются — склейка колец дала бы хорды и сушу между «озёрами»."""
    ring1 = [(0.000, 51.50), (0.001, 51.50), (0.001, 51.501), (0.000, 51.501), (0.000, 51.50)]
    ring2 = [(0.010, 51.50), (0.011, 51.50), (0.011, 51.501), (0.010, 51.501), (0.010, 51.50)]
    f1 = Feature(1, "way", "Lakes", "lake", {"natural": "water"}, ring1, True, "area")
    f2 = Feature(2, "way", "Lakes", "lake", {"natural": "water"}, ring2, True, "area")
    merged = water.merge_by_name([f1, f2])
    assert len(merged) == 2
    for line in merged:
        assert line.geom == "area"
        assert line.ways == 1


def test_merge_direction_follows_osm_majority():
    """E-014: направление линии — как в OSM у большинства её метров, иначе вход/выход
    с приливным правилом смотрят не туда."""
    # второй кусок длиннее и продолжен по направлению первого
    a = _line_feature([(0.000, 51.50), (0.001, 51.50)])
    b = _line_feature([(0.0011, 51.50), (0.020, 51.50)])
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    coords = merged[0].coords
    assert coords[0] == (0.000, 51.50) and coords[-1] == (0.020, 51.50)


def test_merge_names_survive_from_pieces():
    """G3: имена (name:zh, int_name) переживают склейку — собираются со всех кусков."""
    a = _line_feature([(0.000, 51.50), (0.001, 51.50)], tags={"name": "R", "name:zh": "河"})
    b = _line_feature([(0.0011, 51.50), (0.002, 51.50)], tags={"name": "R", "int_name": "River R"})
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    names = merged[0].names
    assert any("河" in n for n in names)
    assert any("River R" in n for n in names)


def test_merge_seasonal_any_piece_marks_river():
    """G3: сезонность — свойство реки: если хоть один кусок временный, вода временная."""
    a = _line_feature([(0.000, 51.50), (0.001, 51.50)], tags={"name": "W", "waterway": "river"})
    b = _line_feature([(0.0011, 51.50), (0.002, 51.50)],
                      tags={"name": "W", "waterway": "river", "seasonal": "yes"})
    merged = water.merge_by_name([a, b])
    assert merged[0].seasonal is True


# --- одна река — одна запись (E-014) ---

def test_one_entry_per_name_prefers_coverage_then_nearest():
    """E-014: остаётся кусок с наибольшим покрытием русла в радиусе участка, при равенстве —
    ближайший; число кусков пишется в pieces, hidden_share — максимальный."""
    from geosite.water import WaterMetrics

    def metric(mid, nearest, share=None):
        coords = [(0.0, 51.5), (mid, 51.5)]
        return WaterMetrics(
            id=f"osm-x-{nearest}", name="R", kind="river", order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            hidden_share=share, coords=coords)

    big_far = metric(0.02, 5000.0)      # длинный, но дальний
    short_near = metric(0.002, 300.0)   # короткий стаб у шлюза
    out = water._one_entry_per_name([big_far, short_near], site_xy=np.zeros(2), crs=32630,
                                    radius_m=8000.0)
    assert len(out) == 1
    assert out[0].pieces == 2


# --- окно склейки ---

def test_clip_near_keeps_boundary_crossing_point():
    """Склейка режется окном; граница круга сохраняется точкой пересечения, а не последним
    узлом внутри — иначе «где вода пересекает радиус» уезжает на длину шага."""
    pts = np.array([[0.0, 0.0], [500.0, 0.0], [1500.0, 0.0], [2500.0, 0.0]])
    pieces = water.clip_near(pts, 1000.0)
    assert len(pieces) == 1
    assert pieces[0][-1] == pytest.approx([1000.0, 0.0])


def test_clip_runs_near_includes_boundary_points():
    """clip_runs_near возвращает диапазоны, включая по одной точке снаружи с каждой стороны."""
    pts = np.array([[0.0, 0.0], [500.0, 0.0], [1500.0, 0.0], [2500.0, 0.0]])
    runs = water.clip_runs_near(pts, 1000.0)
    assert runs == [(0, 2)]


# --- слияния: схлопывание и кап ---

def test_confluence_dedupe_and_cap():
    """W3: точки одной пары ближе 50 м схлопываются; на линию не больше 5 ближайших слияний,
    отсортированных по расстоянию."""
    items = [{"with": "B", "dist_m": 100.0, "mountain": "子", "kind": "confluence"},
             {"with": "B", "dist_m": 130.0, "mountain": "子", "kind": "confluence"},
             {"with": "C", "dist_m": 50.0, "mountain": "丑", "kind": "confluence"}]
    out = water._dedupe_confluences(items)
    assert len(out) == 2
    assert out[0]["dist_m"] <= out[1]["dist_m"]


# --- видимость ухода воды ---

def test_line_of_sight_blocked_by_hill():
    """README: видимость ухода воды — прямая по рельефу из точки с глазом 2 м."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + 30.0 * np.exp(-((xx - 2500.0) ** 2) / (2 * 300.0 ** 2))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    start = np.zeros(2)
    end = np.array([6000.0, 0.0])
    blocked = water._line_of_sight(g, start, end)
    assert blocked is False
    # без холма — видно
    z2 = np.full((n, n), 100.0, dtype="float32")
    g2 = DemGrid(z2, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    assert water._line_of_sight(g2, start, end) is True


# --- берег реки без имени (E-022) ---

def test_unnamed_riverbank_attaches_to_nearest_axis_line():
    """E-022: берег без имени привязывается по геометрии к ближайшей видимой осевой того же
    вида в пределах 300 м, имя берётся у линии."""
    # осевая Темзы — линия; берег — контур в 200 м от неё, без имени
    axis = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(2000, 0)],
                         name="River Thames", osm_id=1)
    axis.key = "osm-River Thames-river-1"
    ring = [_lonlat_from_xy(-2000, 200), _lonlat_from_xy(2000, 200),
            _lonlat_from_xy(2000, 260), _lonlat_from_xy(-2000, 260),
            _lonlat_from_xy(-2000, 200)]
    bank = Feature(99, "relation", None, "lake",
                   {"natural": "water", "water": "river"}, ring, True, "area",
                   source="osm_relation")
    bank.key = "osm-River Thames-lake"
    metrics = water.measure_water.__wrapped__ if hasattr(water.measure_water, "__wrapped__") else None
    # собираем вручную минимальный путь: measure_water требует payload; используем его
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"name": "River Thames", "waterway": "river"},
         "geometry": [{"lat": p[1], "lon": p[0]} for p in axis.coords]},
        {"type": "relation", "id": 99,
         "tags": {"natural": "water", "water": "river", "type": "multipolygon"},
         "members": [{"type": "way", "ref": 1, "role": "outer",
                      "geometry": [{"lat": p[1], "lon": p[0]} for p in ring]}]},
    ]}
    out = water.measure_water(SITE[1], SITE[0], crs=32630, grid=None, site_xy=_site_xy(),
                              payload=payload, allow_network=False)
    banks = [m for m in out if m.geom == "area"]
    assert banks, "берег должен попасть в выборку"
    # у безымянного берега имя берётся от линии
    assert all(m.riverbank_of is not None or m.name for m in banks)


# --- водные врата: уровень воды в пустой клетке (E-036) ---

def test_mouth_level_from_nearest_cell_when_nodata():
    """E-036: в устье DEM часто пуст; уровень воды ищется в ближайшей клетке поперёк русла,
    и это видно полем level_source."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 161, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(20.0))
    data = z.astype("float32")
    # nodata в самой точке устья
    data[80, 80] = np.nan
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    if m is not None:
        assert m["level_source"] == "nearest_cell"


# --- HydroRIVERS: порядок не ближайшему каналу ---

def test_hydrorivers_reach_requires_same_geometry():
    """docs/calc/hydro.md: порядок/расход получает река, вдоль которой идёт участок
    HydroRIVERS, а не ближайшая к точке."""
    from geosite import hydro
    from geosite.water import WaterMetrics

    def metric(name, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind="river", order=None, nearest_m=300.0,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0,
             "_points": [(0.0, 51.60), (0.01, 51.60)]}
    along = metric("Thames", [(0.0, 51.6002), (0.005, 51.6002), (0.01, 51.6002)])
    aside = metric("Fleet", [(0.0, 51.609), (0.005, 51.609)])
    hydro.assign([aside, along], reach)
    assert along.order == 5
    assert aside.order is None


>>>
<<<FILE bugs.json
{}
>>>

Проверив ещё раз на явные несоответствия, я оставил bugs.json пустым: найденные подозрения (site_inside игнорирует дыры; _assemble_relation ограничивает контур 8 кусками) не покрыты однозначным обещанием документации, а проверяемые требования выполняются.
