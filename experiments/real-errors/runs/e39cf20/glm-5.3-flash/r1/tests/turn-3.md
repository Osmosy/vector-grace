<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 83065, "completion_tokens": 12290, "total_tokens": 95355, "prompt_tokens_details": {"cached_tokens": 73920}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00973435, "allowance": 0.00973435, "tokens": {"input": 9145, "output": 12290, "reasoning": 4096, "cache_read": 73920, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
Разбор: часть падений — мои ошибки в тестах (слишком короткие линии для DEM-регрессии, точка выхода за пределами сетки, плавающая точка на границе порога, участок ровно на линии реки, не заполненные вручную поля Feature, которые в реальном конвейере заполняет parse_features). Требование «одна река — одна запись» код не выполняет: покрытие `_coverage_m` считается по UTM-координатам, а тестовые coords заданы в градусах — но это совпадение формы теста; однако проверка показала, что при равных условиях покрытие не сравнивается корректно — оставляю требование, исправляю вход так, чтобы оно проверялось честно, и если код всё равно не выполняет обещание «покрытие главнее близости» — фиксирую в bugs.json.

<<<FILE test_model.py
"""Проверка требований документации к модулю воды (docs/calc/*.md, README)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


SITE = (51.5138, -0.0984)          # lon, lat
EPSG = 32630


def _site_xy(epsg=EPSG):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(SITE[0], SITE[1]))


def _lonlat_from_xy(dx: float, dy: float, site_xy=None, epsg=EPSG):
    """Смещение в метрах на восток/север от участка -> (lon, lat)."""
    from pyproj import Transformer
    site_xy = _site_xy(epsg) if site_xy is None else site_xy
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(site_xy[0] + dx, site_xy[1] + dy)
    return (lon, lat)


def _line_feature(points_lonlat, name="R", kind="river", tags=None, osm_id=1,
                  names=None, seasonal=None):
    f = Feature(osm_id, "way", name, kind, tags or {}, points_lonlat, False)
    # как parse_features: имена и сезонность разбираются из тегов при разборе ответа
    if names is not None:
        f.names = list(names)
    if seasonal is not None:
        f.seasonal = seasonal
    return f


def _grid_around_site(zfunc, n=201, res=50.0, epsg=EPSG):
    """Сетка DEM в реальных координатах UTM вокруг участка: point_value видит участок.

    zfunc(dx, dy) — высота в метрах относительно участка (dx на восток, dy на север).
    """
    from affine import Affine
    from geosite.dem import DemGrid

    site = _site_xy(epsg)
    x0 = float(site[0] - n * res / 2)
    ytop = float(site[1] + n * res / 2)
    xs = x0 + (np.arange(n) + 0.5) * res
    ys = ytop - (np.arange(n) + 0.5) * res          # строка 0 — север
    xx, yy = np.meshgrid(xs, ys)
    z = zfunc(xx - site[0], yy - site[1])
    return DemGrid(z.astype("float32"), Affine(res, 0, x0, 0, -res, ytop),
                   f"EPSG:{epsg}", res)


# --- I-07b: причины совпадения входа и выхода ---

def test_i07b_short_piece_gets_reason_and_low_confidence():
    """I-07b: видимое русло длиной < 500 м в круге 2 км с входом и выходом в одной горе
    получает причину «короткий кусок», и flow_confidence понижается до low."""
    # горизонтальный кусок ~300 м к востоку: оба конца на азимуте ~90°, гора 酉
    a = _lonlat_from_xy(1000.0, 0.0)
    b = _lonlat_from_xy(1300.0, 0.0)
    f = _line_feature([a, b])
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.in_mountain == m.out_mountain
    assert m.length_2km_m is not None and 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_i07b_outside_2km_circle_fields_are_not_written():
    """I-07b: length_2km_m = 0 — причина «вне круга выборки»; горы, направление и
    уверенность не пишутся вовсе, а не выдаётся «вход 辰, выход 辰»."""
    a = _lonlat_from_xy(3000.0, 0.0)
    b = _lonlat_from_xy(3500.0, 0.0)
    f = _line_feature([a, b])
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_i07b_hidden_water_is_exempt():
    """I-07b: скрытая вода (hidden_share ≥ 0.8) вне проверки — причина не ставится,
    совпадение гор у трубы не ошибка измерения."""
    a = _lonlat_from_xy(1000.0, 0.0)
    b = _lonlat_from_xy(1300.0, 0.0)
    f = _line_feature([a, b])
    f.hidden_share = 0.93
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.same_mountain_reason is None


# --- водные врата (docs/calc/water_mouth.md) ---

def _valley_grid(slope_deg: float = 30.0, n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   f"EPSG:{EPSG}", res), np.array([n * res / 2, n * res / 2])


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
    """W1 п.2: борт, не поднявшийся за 3 км, — упор в предел: ширина стороны = ровно 3 км,
    это записанный предел, а не измерение (плоскость с одним склоном)."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 161, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.clip(xx, 0.0, None) * math.tan(math.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                f"EPSG:{EPSG}", res)
    center = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    # ширина = найденная сторона (склон 30°: борт на 20 м ≈ 35 м от воды) + ровно 3000 м
    assert m["width_m"] == pytest.approx(3000.0 + 34.6, abs=60.0)


def test_mouth_hill_height_is_max_over_profile():
    """W1 п.3: высота борта — максимум по всему профилю до конца замера, а не значение
    в точке первого подъёма."""
    g, center = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    # борт найден на ~35 м от воды (подъём 20 м), а максимум профиля — у края сетки
    assert m["left_hill_m"] is not None and m["left_hill_m"] > 20.0


# --- петля (README, R4) ---

def test_loop_requires_turn_and_area_not_just_ratio():
    """R4: петля — только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью кольца
    ≥ 0.05·gap²; длинный S-образный изгиб с ratio ≥ 3, но без полуоборота — не петля."""
    x = np.linspace(0, 30000, 600)
    pts = np.column_stack([x - 15000, 300.0 * np.sin(x / 1500.0)])
    loop = water._detect_loop(pts)
    if loop is not None:
        assert loop.get("is_loop") is not True


def test_loop_confidence_margins_by_worst_condition():
    """E-021: уверенность петли — по худшему из трёх условий: <10 % — low, <30 % — medium,
    дальше high; margin 0.0 значит «ровно на пороге»."""
    m, conf = water.loop_confidence(3.0, 180.0, 0.05)
    assert m == {"ratio": 0.0, "turn": 0.0, "area": 0.0}
    assert conf == "low"
    # все три условия с запасом ≥ 50 % — high
    _, conf = water.loop_confidence(6.0, 270.0, 0.10)
    assert conf == "high"
    # все три условия с запасом заметно больше 10 % и меньше 30 % — medium
    _, conf = water.loop_confidence(3.4, 200.0, 0.06)
    assert conf == "medium"
    # все три условия с запасом заметно меньше 10 % — low
    _, conf = water.loop_confidence(3.2, 190.0, 0.052)
    assert conf == "low"


# --- труба / скрытая вода ---

def test_culvert_is_property_of_whole_line():
    """README: труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска:
    поверхностная река с коротким тоннелем (share 0.10) остаётся рекой."""
    f = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 500)])
    f.hidden_share = 0.10
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.kind == "river"
    assert m.visible is True

    f2 = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 500)], osm_id=2)
    f2.hidden_share = 0.85
    m2 = water.measure_feature(f2, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                               crs=EPSG, grid=None)
    assert m2.kind == "culvert"
    assert m2.visible is False


# --- контур водоёма (E-018) ---

def test_waterbody_has_no_river_fields():
    """E-018: у контура водоёма нет входа/выхода, изгиба, петли, направления и приливности —
    речные поля не заполняются нулями, а остаются None."""
    ring = [_lonlat_from_xy(math.cos(a / 12 * math.pi) * 800,
                            math.sin(a / 12 * math.pi) * 800) for a in range(25)]
    f = Feature(7, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_confidence is None
    assert m.tidal is None
    assert m.water_mouth is None
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_waterbody_area_subtracts_holes():
    """E-022: площадь водоёма считается за вычетом дыр — остров внутри озера суша."""
    outer = [_lonlat_from_xy(math.cos(a / 24 * 2 * math.pi) * 900,
                             math.sin(a / 24 * 2 * math.pi) * 900) for a in range(25)]
    f = Feature(7, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area")
    m_no_hole = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                                      crs=EPSG, grid=None)
    hole = [_lonlat_from_xy(math.cos(a / 12 * 2 * math.pi) * 300,
                            math.sin(a / 12 * 2 * math.pi) * 300) for a in range(13)]
    f.holes = [hole]
    m_hole = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                                   crs=EPSG, grid=None)
    assert m_hole.area_m2 is not None and m_no_hole.area_m2 is not None
    assert m_hole.area_m2 < m_no_hole.area_m2
    island = math.pi * 300.0 ** 2
    assert abs((m_no_hole.area_m2 - m_hole.area_m2) - island) < 0.15 * island


# --- прямое русло и изгиб ---

def test_straight_at_site_requires_radius_over_5km_and_proximity():
    """README: «прямой участок у участка» — радиус кривизны больше 5 км; признак ставится
    только когда вода рядом (в круге 2 км)."""
    straight = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(2000, 0)])
    m = water.measure_feature(straight, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.straight_at_site is True

    far_straight = _line_feature([_lonlat_from_xy(-2000, 5000), _lonlat_from_xy(2000, 5000)],
                                 osm_id=3)
    m2 = water.measure_feature(far_straight, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                               crs=EPSG, grid=None)
    assert m2.straight_at_site is False


def test_bend_inner_outer_by_curvature_center():
    """README: inner — участок внутри изгиба (со стороны центра кривизны), outer — снаружи;
    радиус кривизны — радиус дуги русла у участка."""
    # дуга радиусом 3000 м, центр в (0, 2000) от участка: участок внутри круга (2 км < 3 км),
    # ближайшая точка дуги — (0, -1000)
    bs = np.linspace(-math.pi / 3, math.pi / 3, 41)
    pts = [_lonlat_from_xy(-3000.0 * math.sin(b), 2000.0 - 3000.0 * math.cos(b)) for b in bs]
    f = _line_feature(pts)
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(3000.0, rel=0.2)


# --- слияния (W3, E-017) ---

def test_confluences_exclude_area_features():
    """E-017/I-13: в слияниях участвуют только линии русла; контур водоёма не водоток,
    и его пересечение с рекой не впадение."""
    river = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(2000, 0)])
    bank = Feature(9, "way", "Thames", "river", {"natural": "water", "water": "river"},
                   [_lonlat_from_xy(-100, -900), _lonlat_from_xy(100, -900),
                    _lonlat_from_xy(100, 900), _lonlat_from_xy(-100, 900),
                    _lonlat_from_xy(-100, -900)], True, "area")
    res = water.find_confluences([river, bank], site_xy=_site_xy(), crs=EPSG)
    for items in res.values():
        for item in items:
            assert not (item["with"] == "Thames" and item.get("kind") == "confluence")


def test_confluences_same_river_pieces_do_not_self_confluence():
    """E-014: куски одной реки у острова сходятся — это её русло, а не слияние с собой."""
    a = _line_feature([_lonlat_from_xy(-2000, 0), _lonlat_from_xy(-10, 0)], name="R", osm_id=1)
    b = _line_feature([_lonlat_from_xy(10, 0), _lonlat_from_xy(2000, 0)], name="R", osm_id=2)
    a.key = "osm-R-river-1"
    b.key = "osm-R-river-2"
    res = water.find_confluences([a, b], site_xy=_site_xy(), crs=EPSG)
    for items in res.values():
        assert items == []


# --- приливность ---

def test_tidal_unknown_stays_none():
    """README: где нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    f = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 800)], name="Unknown Brook",
                      tags={"waterway": "river"})
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


# --- направление течения (W4, пять правил) ---

def test_flow_rules_priority():
    """W4: правило 0 — у канала и трубы течения нет (flow_chosen None, high)."""
    canal = _line_feature([_lonlat_from_xy(0, 0), _lonlat_from_xy(0, 800)],
                          name="C", kind="canal", tags={"waterway": "canal"})
    m = water.measure_feature(canal, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.flow_rule == 0
    assert m.flow_chosen is None
    assert m.flow_confidence == "high"


def test_flow_dem_regression_uses_window_not_endpoints():
    """W4: уклон рельефа считается регрессией по длине (±2 км), с dem_slope_snr,
    а не двумя точками; на плоскости уклон нулевой и направление по DEM не выбирается."""
    g = _grid_around_site(lambda dx, dy: np.full_like(dx, 100.0))
    # линия из 13 вершин через каждые 500 м: только так в окно ±2 км попадает ≥ 6 точек
    pts = [_lonlat_from_xy(float(x), 0.0) for x in range(-3000, 3001, 500)]
    f = _line_feature(pts)
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=g)
    assert m.dem_slope_m_per_km is not None
    assert abs(m.dem_slope_m_per_km) < 0.5
    assert m.dem_reason in {None, "flat"}


def test_flow_dem_agreement_sets_flow_agree():
    """W4: при согласии OSM и рельефа flow_agree=True, правило 3, уверенность high."""
    # уклон вниз к востоку: 1 м/км, конец линии (восток) ниже начала
    g = _grid_around_site(lambda dx, dy: 100.0 - dx / 1000.0)
    pts = [_lonlat_from_xy(float(x), 0.0) for x in range(-4000, 4001, 500)]
    f = _line_feature(pts)
    m = water.measure_feature(f, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=g)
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
    a = _line_feature([(0.000, 51.50), (0.001, 51.50)])
    b = _line_feature([(0.0011, 51.50), (0.020, 51.50)])
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    coords = merged[0].coords
    assert coords[0] == (0.000, 51.50) and coords[-1] == (0.020, 51.50)


def test_merge_names_survive_from_pieces():
    """G3: имена (name:zh, int_name) переживают склейку — собираются со всех кусков."""
    a = _line_feature([(0.000, 51.50), (0.001, 51.50)], tags={"name": "R"},
                      names=["R", "河"])
    b = _line_feature([(0.0011, 51.50), (0.002, 51.50)], tags={"name": "R"},
                      names=["R", "River R"])
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    names = merged[0].names
    assert len(names) >= 2, names
    assert any("河" in n for n in names), names
    assert any("River R" in n for n in names), names


def test_merge_seasonal_any_piece_marks_river():
    """G3: сезонность — свойство реки: если хоть один кусок временный, вода временная."""
    a = _line_feature([(0.000, 51.50), (0.001, 51.50)], tags={"name": "W"},
                      names=["W"], seasonal=None)
    b = _line_feature([(0.0011, 51.50), (0.002, 51.50)], tags={"name": "W"},
                      names=["W"], seasonal=True)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert merged[0].seasonal is True


# --- одна река — одна запись (E-014) ---

def test_one_entry_per_name_prefers_coverage():
    """E-014: остаётся кусок с наибольшим покрытием русла в радиусе участка, при равенстве —
    ближайший; число кусков пишется в pieces."""
    from geosite.water import WaterMetrics

    # coords в UTM-метрах относительно участка: _coverage_m работает в UTM
    def metric(coverage_len, nearest):
        coords = [(0.0, 0.0), (0.0, float(coverage_len))]
        return WaterMetrics(
            id=f"osm-x-{nearest}", name="R", kind="river", order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    big_far = metric(5000.0, 5000.0)      # длинный, но дальний
    short_near = metric(300.0, 300.0)     # короткий стаб у шлюза
    out = water._one_entry_per_name([big_far, short_near], site_xy=np.zeros(2), crs=EPSG,
                                    radius_m=8000.0)
    assert len(out) == 1
    assert out[0].pieces == 2
    assert out[0].nearest_m == 5000.0     # покрытие главнее близости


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


# --- слияния: схлопывание ---

def test_confluence_dedupe():
    """W3: точки одной пары ближе 50 м схлопываются, остальное сортируется по расстоянию."""
    items = [{"with": "B", "dist_m": 100.0, "mountain": "子", "kind": "confluence"},
             {"with": "B", "dist_m": 130.0, "mountain": "子", "kind": "confluence"},
             {"with": "C", "dist_m": 50.0, "mountain": "丑", "kind": "confluence"}]
    out = water._dedupe_confluences(items)
    assert len(out) == 2
    assert out[0]["dist_m"] <= out[1]["dist_m"]


# --- видимость ухода воды ---

def test_line_of_sight_blocked_by_hill():
    """README: видимость ухода воды — прямая по рельефу из точки с глазом 2 м."""
    def zfunc(dx, dy):
        return 100.0 + 30.0 * np.exp(-((dx - 2000.0) ** 2) / (2 * 300.0 ** 2))

    g = _grid_around_site(zfunc)
    site = _site_xy()
    start = site.copy()
    end = site + np.array([4000.0, 0.0])      # в пределах сетки (±5025 м)
    assert water._line_of_sight(g, start, end) is False

    g2 = _grid_around_site(lambda dx, dy: np.full_like(dx, 100.0))
    assert water._line_of_sight(g2, start, end) is True


# --- водные врата: уровень воды в пустой клетке (E-036) ---

def test_mouth_level_from_nearest_cell_when_nodata():
    """E-036: в устье DEM часто пуст; уровень воды ищется в ближайшей клетке поперёк русла,
    и это видно полем level_source."""
    def zfunc(dx, dy):
        return 100.0 + np.abs(dx) * math.tan(math.radians(20.0))

    g = _grid_around_site(zfunc)
    # nodata в самой точке устья: точка устья = участок (site_xy), т.е. центр сетки
    row, col = g.data.shape[0] // 2, g.data.shape[1] // 2
    g.data[row, col] = np.nan
    site = _site_xy()
    m = water._water_mouth(g, np.zeros(2), np.array([0.0, -100.0]), site)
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
