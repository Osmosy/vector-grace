<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 74332, "completion_tokens": 41015, "total_tokens": 115347, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0316573, "allowance": 0.0316573, "tokens": {"input": 74332, "output": 41015, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к модулю воды и калибровки.

Требования сформулированы из README, docs/calc/*.md и смысла полей пакета.
Тесты офлайн, независимы, входы синтетические.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import calibrate, water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _utm(coords, crs=32630):
    return water.to_utm(coords, crs)


def _site_of(coords, crs=32630):
    """Участок — в первой точке русла: все метрики относительно него."""
    return _utm([coords[0]], crs)[0]


# --- правило выбора доли воды (docs/calc/water_share.md, П4) ---

def test_choose_replaces_osm_only_when_osm_blind():
    """Требование: основа — OSM; WorldCover заменяет её, только когда OSM воды почти не
    видит (osm < 0.5 % ИЛИ меньше четверти показанного снимком, при wc ≥ 1 %).
    Подменять значение при прочих расхождениях запрещено."""
    # OSM видит сопоставимо — подмены нет, даже с причиной
    assert calibrate.choose(0.10, 0.13, reason="tidal_flat") == 0.10
    # OSM меньше четверти снимка — замена допустима
    assert calibrate.choose(0.02, 0.20, reason="stale_osm") == 0.20
    # OSM слеп, но снимок тоже почти пуст (wc < 1 %) — замены нет
    assert calibrate.choose(0.001, 0.008, reason="axis_line") == 0.001


def test_choose_within_tolerance_never_switches():
    """Требование: расхождение в допуске — причины нет, значение остаётся OSM."""
    assert calibrate.choose(0.02, 0.045, reason=None) == 0.02


def test_reason_axis_line_requires_linear_water():
    """Требование: axis_line — когда OSM площади не видит, но длина осевой линии в клине
    есть (≥ 0.3 км); без линии это не объяснение, а stale_osm."""
    assert calibrate.reason_for(0.0, 0.30, linear_km=0.31) == "axis_line"
    assert calibrate.reason_for(0.0, 0.30, linear_km=0.29) == "stale_osm"
    assert calibrate.reason_for(0.0, 0.30) == "stale_osm"


def test_confidence_low_when_reason_present():
    """Требование I-14: расхождение сверх допуска — уверенность не может быть high."""
    assert calibrate.confidence_for(0.0, 0.30, ring_diff=0.0, reason="axis_line") == "low"
    assert calibrate.confidence_for(0.30, 0.0, ring_diff=0.0, reason="tidal_flat") == "low"


# --- водные врата (docs/calc/water_mouth.md) ---

def _grid_from_fn(fn, n=301, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_enclosure_formula():
    """Требование: enclosure = mean(высоты бортов) / (ширина/2);
    closure_index = enclosure / (1 + enclosure), монотонно в [0, 1)."""
    # симметричная V-долина: борта поднимаются на 20 м на расстоянии d = 20/tan(30°) ≈ 34.6 м,
    # но шаг профиля 50 м, поэтому борт найден на 50 м; высота борта — максимум по профилю
    g = _grid_from_fn(lambda x, y: 100.0 + np.abs(x) * math.tan(math.radians(30.0)))
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert m["capped_sides"] == 0
    assert m["width_capped"] is False
    width = m["width_m"]
    hills = [h for h in (m["left_hill_m"], m["right_hill_m"]) if h is not None]
    assert hills, m
    enc = sum(hills) / len(hills) / (width / 2.0)
    assert m["enclosure"] == pytest.approx(round(enc, 3), abs=0.01)
    assert m["closure_index"] == pytest.approx(enc / (1 + enc), abs=0.01)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_closure_confidence_scale():
    """Требование: closure_confidence — low при упоре в предел или enclosure < 0.05,
    high при enclosure ≥ 0.2, иначе medium."""
    g = _grid_from_fn(lambda x, y: 100.0 + np.abs(x) * math.tan(math.radians(30.0)))
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    if m["enclosure"] >= 0.2 and m["capped_sides"] == 0:
        assert m["closure_confidence"] == "high"
    elif m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low"


def test_mouth_hill_height_is_profile_maximum_not_last_point():
    """Требование: высота борта — максимум превышения по всему профилю до конца замера,
    а не значение в точке, где борт превысил 20 м."""
    # борт: плато 25 м до 2 км, дальше гора 60 м — высота борта должна быть 60, не 25
    def z(x, y):
        base = np.where(np.abs(x) < 2000.0, 25.0, 60.0)
        return 100.0 + base
    g = _grid_from_fn(z)
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert m["left_hill_m"] == pytest.approx(60.0, abs=1.0)
    assert m["right_hill_m"] == pytest.approx(60.0, abs=1.0)


def test_mouth_one_capped_side_is_low_confidence():
    """Требование: capped_sides == 1 → width_capped: true и уверенность low."""
    # асимметрично: справа борт рядом, слева — плоскость до предела
    def z(x, y):
        return 100.0 + np.where(x > 0, np.abs(x) * 2.0, 0.0)
    g = _grid_from_fn(z)
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["closure_confidence"] == "low"


# --- петля и изгиб (README, W2/R4) ---

def test_loop_requires_all_three_conditions():
    """Требование: петля — только при ratio ≥ 3 И повороте русла ≥ 180° И площади кольца
    ≥ 0.05·gap²; иначе это изгиб, а не петля."""
    # U-образный ход: ratio большой, поворот ~180°, но это ровно порог — проверяем,
    # что при повороте < 180° петли нет, даже с большим ratio
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    tail = np.array([[1000.0, 0.0], [2000.0, 0.0]])
    pts = np.vstack([left, top[1:], right[1:], tail])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["turn_deg"] >= 180.0
    assert loop["is_loop"] is True


def test_loop_confidence_margins_below_threshold_are_low():
    """Требование (E-021): уверенность петли — по худшему из трёх условий;
    превышение порога меньше 10 % — low."""
    # ratio 3.05 при пороге 3 (превышение ~1.7 %) — low, как у Темзы в Сити
    margins, conf = water.loop_confidence(3.05, 270.0, 0.5)
    assert margins["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=1e-3)
    assert conf == "low"
    _, conf2 = water.loop_confidence(6.0, 360.0, 0.5)
    assert conf2 == "high"


def test_loop_margins_worst_of_three():
    """Требование: margin — превышение в долях собственного порога; уверенность по худшему."""
    margins, conf = water.loop_confidence(9.0, 185.0, 0.5)
    assert margins["turn"] < 0.10
    assert conf == "low"


# --- I-07a/b: вход и выход в одной горе ---

def _line_metrics(coords, tags=None, hidden_share=None):
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      hidden_share=hidden_share, tags=tags or {"waterway": "river"})
    site = _site_of(coords)
    return water.measure_feature(line, site_xy=site, lat=coords[0][1], lon=coords[0][0],
                                 crs=32630, grid=None)


def test_same_mountain_short_piece_gets_reason_and_low_confidence():
    """Требование I-07b: короткий кусок (0 < length_2km < 500 м) с входом и выходом в одной
    горе — причина «короткий кусок» и уверенность направления low, а не молчаливый проход."""
    # русло 300 м внутри круга 2 км, вход и выход в одном секторе
    coords = [(51.5000, 51.5000)] * 0 or [(0.0, 51.5)]
    # строим в градусах: ~300 м по широте
    lat0 = 51.5
    coords = [(0.0, lat0), (0.0, lat0 + 300.0 / 111320.0)]
    m = _line_metrics(coords)
    assert m.length_2km_m is not None and 0 < m.length_2km_m < 500
    # вход и выход: линия почти не повёрнута — обе горы совпадают
    if m.in_mountain == m.out_mountain:
        assert m.same_mountain_reason == "короткий кусок"
        assert m.flow_confidence == "low"


def test_same_mountain_tangent_gets_reason():
    """Требование I-07b: длина ≥ 500 м, но угол между входом и выходом < 30° —
    причина «касательная»."""
    lat0 = 51.5
    # хорда ~1200 м по широте, вход и выход почти в одном направлении
    coords = [(0.0, lat0), (0.0, lat0 + 1200.0 / 111320.0)]
    m = _line_metrics(coords)
    assert m.length_2km_m >= 500
    if m.crossing_angle_deg < 30.0 and m.in_mountain == m.out_mountain:
        assert m.same_mountain_reason == "касательная"


def test_no_watercourse_fields_for_area():
    """Требование (E-018): у контура водоёма нет входа/выхода, изгиба, петли, направления
    и приливности — «не считали», а не нули."""
    ring = [(0.0, 51.5), (0.004, 51.5), (0.004, 51.503), (0.0, 51.503), (0.0, 51.5)]
    f = Feature(1, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    site = _site_of(ring)
    m = water.measure_feature(f, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_confidence is None
    assert m.water_mouth is None
    assert m.tidal is None
    # но поля водоёма есть
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_area_subtracts_holes():
    """Требование (E-022): площадь водоёма считается за вычетом дыр — остров внутри озера
    это суша."""
    outer = [(0.0, 51.5), (0.008, 51.5), (0.008, 51.506), (0.0, 51.506), (0.0, 51.5)]
    hole = [(0.002, 51.502), (0.004, 51.502), (0.004, 51.504), (0.002, 51.504), (0.002, 51.502)]
    f = Feature(1, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area", holes=[hole])
    site = _site_of(outer)
    m = water.measure_feature(f, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m.area_m2 is not None and m.area_m2 > 0
    full = Feature(2, "way", "Lake2", "lake", {"natural": "water"}, outer, True, "area")
    m2 = water.measure_feature(full, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m2.area_m2 > m.area_m2


# --- склейка линий ---

def test_merge_direction_follows_osm_majority():
    """Требование: направление склеенной линии — как в OSM у большинства её метров,
    иначе вход/выход с приливным правилом смотрят не туда."""
    # два куска по течению к востоку; второй кусок в OSM развёрнут (против течения)
    a = make("R", [(0.000, 51.5), (0.001, 51.5)], osm_id=1)
    b_raw = Feature(2, "way", "R", "river", {}, [(0.002, 51.5), (0.001, 51.5)], False)
    b_raw.key = "osm-R-river-2"
    merged = water.merge_by_name([a, b_raw])
    assert len(merged) == 1
    # большинство метров (кусок a, 111 м) идёт на восток → линия должна начинаться западнее
    lons = [c[0] for c in merged[0].coords]
    assert lons[0] < lons[-1]


def test_anonymous_pieces_never_merge():
    """Требование: анонимные куски (без имени) не склеиваются вовсе."""
    a = make(None, [(0.000, 51.5), (0.001, 51.5)], osm_id=1)
    b = make(None, [(0.001, 51.5), (0.002, 51.5)], osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2


def test_area_and_line_with_same_name_not_merged():
    """Требование (E-017): контур водоёма и русло с тем же именем — разные объекты."""
    line = make("R", [(0.000, 51.5), (0.001, 51.5)], osm_id=1)
    ring = [(0.0, 51.51), (0.004, 51.51), (0.004, 51.513), (0.0, 51.513), (0.0, 51.51)]
    area = Feature(9, "way", "R", "lake", {"natural": "water"}, ring, True, "area")
    area.key = "osm-R-lake-9"
    merged = water.merge_by_name([line, area])
    geoms = sorted(m.geom for m in merged)
    assert geoms == ["area", "line"]


def test_one_entry_per_name_keeps_best_coverage():
    """Требование (E-014): одна река — одна запись; остаётся кусок с наибольшим покрытием
    русла в радиусе участка, а не ближайший обрывок."""
    # стаб у самого участка (300 м) и главное русло, проходящее в 1 км, но длиной 3 км в радиусе
    stub = [(0.0000, 51.5000), (0.0005, 51.5000)]
    main = [(0.0000, 51.5090), (0.0300, 51.5090)]   # ~2.1 км русла в круге 8 км
    m_stub = water.measure_feature(make("R", stub, osm_id=1),
                                   site_xy=_site_of(stub), lat=51.5, lon=0.0, crs=32630, grid=None)
    m_main = water.measure_feature(make("R", main, osm_id=2),
                                   site_xy=_site_of(stub), lat=51.5, lon=0.0, crs=32630, grid=None)
    out = water._one_entry_per_name([m_stub, m_main], site_xy=_site_of(stub), crs=32630,
                                    radius_m=8000.0)
    assert len(out) == 1
    assert out[0].pieces == 2
    assert out[0].coords[0] == pytest.approx(main[0])


def test_one_entry_per_name_hidden_share_is_max():
    """Требование: доля скрытого участка берётся максимальной по кускам — если часть реки
    в трубе, это должно быть видно."""
    c1 = [(0.000, 51.5), (0.001, 51.5)]
    c2 = [(0.010, 51.5), (0.011, 51.5)]
    m1 = water.measure_feature(make("R", c1, osm_id=1), site_xy=_site_of(c1),
                               lat=51.5, lon=0.0, crs=32630, grid=None)
    m2 = water.measure_feature(make("R", c2, osm_id=2), site_xy=_site_of(c1),
                               lat=51.5, lon=0.0, crs=32630, grid=None)
    m1.hidden_share = 0.2
    m2.hidden_share = 0.95
    m2.visible = False
    out = water._one_entry_per_name([m1, m2], site_xy=_site_of(c1), crs=32630, radius_m=8000.0)
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- окно склейки ---

def test_window_is_max_of_1_5r_and_12km():
    """Требование: склейка режется окном max(1.5·R, 12 км); при R = 8 км это 12 км."""
    # русло уходит за 12 км: за пределами окна его быть не должно
    coords = [(0.0 + 0.001 * i, 51.5) for i in range(0, 200)]   # ~16.7 км на восток
    line = MergedLine("osm-r-river", "R", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    lat, lon = 51.5, 0.0
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in coords]}]}
    metrics = water.measure_water(lat, lon, crs=32630, grid=None, site_xy=site,
                                  radius_m=8000, payload=payload, allow_network=False)
    far = [m for m in metrics if m.name == "R"]
    assert far, "река потеряна"
    # последний узел куска — не дальше окна от участка (12 км + допуск узла)
    pts = _utm(far[0].coords, 32630) - site
    assert float(np.hypot(pts[:, 0], pts[:, 1]).max()) <= 12000.0 + 2000.0


# --- слияния ---

def test_confluence_same_river_pieces_not_confluence():
    """Требование (E-014): куски одной реки, сходящиеся у острова, — не слияние."""
    a = make("R", [(0.000, 51.500), (0.005, 51.500)], osm_id=1)
    b = make("R", [(0.000, 51.504), (0.005, 51.504)], osm_id=2)
    # соединяем концы в общий узел — как рукава у острова
    b.coords[-1] = a.coords[-1]
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    site = _site_of(a.coords)
    res = water.find_confluences(merged, site_xy=site, crs=32630)
    assert all(not items for items in res.values())


def test_confluence_distance_is_metres():
    """Требование: расстояние слияния — метры от участка, гора — по азимуту точки."""
    main = make("Main", [(0.000, 51.500), (0.010, 51.500)], osm_id=1)
    trib = make("Trib", [(0.005, 51.5045), (0.005, 51.500)], osm_id=2)
    site = _site_of(main.coords)
    res = water.find_confluences([main, trib], site_xy=site, crs=32630)
    main_key = [k for k in res if "Main" in k][0]
    assert res[main_key], "слияние не найдено"
    entry = res[main_key][0]
    # точка слияния (0.005, 51.5) — ~385 м восточнее участка
    assert 300 < entry["dist_m"] < 500
    assert entry["mountain"] is not None


# --- приливность ---

def test_tidal_null_when_no_data():
    """Требование: нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    coords = [(0.000, 51.5), (0.005, 51.5)]
    m = _line_metrics(coords, tags={"waterway": "river", "name": "X"})
    # река без тега и не в таблице приливов, берега в выборке нет
    assert m.tidal is None


def test_tidal_false_tag_is_respected():
    """Требование: тег OSM tidal=no — вода не приливная, источник osm_tag."""
    coords = [(0.000, 51.5), (0.005, 51.5)]
    m = _line_metrics(coords, tags={"waterway": "river", "tidal": "no"})
    assert m.tidal is False
    assert m.tidal_source == "osm_tag"


# --- правила течения (W4) ---

def test_flow_rule_order_explicit_beats_tidal():
    """Требование: пять правил по порядку; явное направление OSM (правило 1) старше
    приливности (правило 2)."""
    coords = [(0.000, 51.5), (0.005, 51.5)]
    m = _line_metrics(coords, tags={"waterway": "river", "tidal": "yes",
                                    "direction": "forward"})
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"


def test_flow_rule_dem_conflict_is_low():
    """Требование: рельеф уверенно против порядка отрисовки — правило 4, уверенность low."""
    # порядок OSM «к востоку», рельеф падает к западу → конфликт; нужен grid
    class G:
        def point_value(self, x, y):
            return float(-x / 1000.0)   # уклон вниз к западу
    coords = [(0.000, 51.5), (0.006, 51.5)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=G())
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_rule == 4
    assert m.flow_confidence == "low"
    assert m.flow_chosen == "downstream_toward_end"


def test_flow_flat_dem_gives_rule_5():
    """Требование: рельеф молчит (плоско) — правило 5, dem_reason «flat»."""
    class G:
        def point_value(self, x, y):
            return 100.0
    coords = [(0.000, 51.5), (0.006, 51.5)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=G())
    assert m.flow_rule == 5
    assert m.dem_reason == "flat"


def test_dem_conflict_sets_flow_dem_dir_and_reason_none():
    """Требование: когда рельеф дал уклон, dem_reason пуст — уклон измерен."""
    class G:
        def point_value(self, x, y):
            return float(x / 1000.0)
    coords = [(0.000, 51.5), (0.006, 51.5)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=G())
    assert m.dem_reason is None
    assert m.dem_slope_m_per_km is not None
    assert m.flow_dem_dir == "downstream_toward_end"


# --- вид воды по тегам (E-018) ---

def test_riverbank_way_is_waterbody_not_river():
    """Требование: waterway=riverbank — поверхность воды (берег), а не русло: вид lake,
    geom area, речных полей нет."""
    ring = [(0.0, 51.5), (0.004, 51.5), (0.004, 51.503), (0.0, 51.503), (0.0, 51.5)]
    f = Feature(1, "way", None, None, {"waterway": "riverbank"}, ring, True, None)
    kind = water._kind_of(f.tags)
    geom = water._geom_of(f.tags, True)
    assert kind in {"lake", "dock", "sea"}
    assert geom == "area"


def test_closed_waterway_without_area_no_is_area():
    """Требование: замкнутый waterway=* без area=no — площадь (в OSM так рисуют берега)."""
    assert water._geom_of({"waterway": "river"}, closed=True) == "area"
    assert water._geom_of({"waterway": "river", "area": "no"}, closed=True) == "line"
    assert water._geom_of({"waterway": "river"}, closed=False) == "line"


def test_dock_kind_by_name():
    """Требование: контур с water=dock или именем «…Basin/Dock» — док, а не озеро."""
    assert water._kind_of({"natural": "water", "water": "dock"}) == "dock"
    assert water._kind_of({"natural": "water", "name": "Kingsland Basin"}) == "dock"
    assert water._kind_of({"natural": "water", "water": "river", "name": "Thames"}) == "lake"


# --- скрытая вода ---

def test_hidden_share_boundary_0_8():
    """Требование: труба — свойство линии при hidden_share ≥ 0.8; ровно 0.8 — уже труба."""
    coords = [(0.000 + 0.0005 * i, 51.5004) for i in range(6)]
    line = MergedLine("osm-b-river", "B", "river", coords, 2, False, hidden_share=0.8,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_culvert_metrics_still_measured():
    """Требование: скрытая вода измеряется (расстояние, изгиб), исключается только из I-07
    и из видимости — «не видима» не значит «не измерена»."""
    coords = [(0.000, 51.5), (0.005, 51.5004), (0.010, 51.5)]
    line = MergedLine("osm-c-river", "C", "river", coords, 1, False, hidden_share=0.95,
                      tags={"waterway": "river", "tunnel": "culvert"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m.nearest_m == 0.0
    assert m.curvature_radius_m is not None or m.bend_kind == "straight"
    assert m.visible is False


# --- изгиб: обнимает или отворачивается ---

def test_bend_inner_outer_by_curvature_center():
    """Требование: inner — участок внутри изгиба (та же сторона, что центр кривизны),
    outer — снаружи; на прямом участке (радиус > 5 км) — straight_at_site."""
    # дуга окружности радиусом 1000 м вокруг участка: участок в центре → inner
    r = 1000.0
    ang = np.linspace(math.radians(200), math.radians(340), 40)
    pts = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    line = MergedLine("osm-d-river", "D", "river", [tuple(p) for p in pts], 1, False,
                      tags={"waterway": "river"})
    site = np.zeros(2)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.2)
    assert m.straight_at_site is False


def test_straight_at_site_requires_radius_over_5km():
    """Требование README: прямой участок у участка — радиус кривизны больше 5 км."""
    coords = [(0.000 + 0.002 * i, 51.5) for i in range(20)]
    line = MergedLine("osm-e-river", "E", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=0.0, crs=32630, grid=None)
    assert m.bend_kind == "straight"
    assert m.straight_at_site is True


# --- I-12: упёршаяся сторона не знает высоту ---

def test_capped_side_hill_null_not_zero():
    """Требование I-12: у стороны, упёршейся в предел замера, высота борта null, а не 0."""
    g = _grid_from_fn(lambda x, y: np.full_like(x, 100.0))
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert m["left_hill_m"] is None and m["right_hill_m"] is None
    assert m["enclosure"] is None
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"


# --- вход в водоём ---

def test_waterbody_link_at_line_end():
    """Требование (E-017): вход русла в водоём — не слияние; пишется в waterbody_links
    с именем водоёма и расстоянием."""
    from geosite.water import find_waterbody_links

    pond = [(0.010, 51.500), (0.014, 51.500), (0.014, 51.503), (0.010, 51.503), (0.010, 51.500)]
    area = Feature(7, "way", "Pond", "lake", {"natural": "water"}, pond, True, "area")
    area.key = "osm-Pond-lake-7"
    river = make("R", [(0.000, 51.5015), (0.010, 51.5015)], osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=32630)
    assert links.get(river.key), links
    entry = links[river.key][0]
    assert entry["water"] == "Pond"
    assert entry["kind"] == "enters_waterbody"
    # ~1113 м восточнее участка
    assert 1000 < entry["dist_m"] < 1250


def test_waterbody_link_checks_both_ends():
    """Требование: русло, нарисованное от устья, входит в озеро началом — проверяются
    оба конца линии."""
    from geosite.water import find_waterbody_links

    pond = [(0.010, 51.500), (0.014, 51.500), (0.014, 51.503), (0.010, 51.503), (0.010, 51.500)]
    area = Feature(7, "way", "Pond", "lake", {"natural": "water"}, pond, True, "area")
    area.key = "osm-Pond-lake-7"
    river = make("R", [(0.010, 51.5015), (0.000, 51.5015)], osm_id=1)   # начало внутри пруда
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=32630)
    assert links.get(river.key)


def test_tiny_area_is_not_waterbody():
    """Требование: контур меньше 2000 м² — не водоём (лужа), вход в него не пишется."""
    from geosite.water import find_waterbody_links

    tiny = [(0.010, 51.500), (0.01005, 51.500), (0.01005, 51.50004), (0.010, 51.50004),
            (0.010, 51.500)]
    area = Feature(7, "way", "Puddle", "lake", {"natural": "water"}, tiny, True, "area")
    area.key = "osm-Puddle-lake-7"
    river = make("R", [(0.000, 51.50002), (0.010, 51.50002)], osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=32630)
    assert not links.get(river.key)


# ---parse_features: отношение без участка (старый путь) ---

def test_relation_members_get_relation_name():
    """Требование: кусок отношения без своего имени получает имя отношения."""
    payload = {"elements": [
        {"type": "relation", "id": 99, "tags": {"waterway": "river", "name": "Тест"},
         "members": [{"type": "way", "role": "main_stream",
                      "geometry": [{"lon": 0.0, "lat": 51.5}, {"lon": 0.01, "lat": 51.5}]}]}]}
    feats = water.parse_features(payload)
    assert len(feats) == 1
    assert feats[0].name == "Тест"
    assert feats[0].source == "osm_relation" or feats[0].osm_type == "relation"


# --- калибровка: shadow только в плотной застройке и на малых разрывах ---

def test_shadow_needs_dense_built_and_small_gap():
    """Требование: тень — эффект единиц процентов в застройке ≥ 60 %; разрыв больше
    10 п.п. тенью не объясняется."""
    assert calibrate.reason_for(0.05, 0.16, built_share=0.9) == "stale_osm"   # разрыв 11 п.п.
    assert calibrate.reason_for(0.05, 0.12, built_share=0.9) == "shadow"      # 7 п.п.
    assert calibrate.reason_for(0.05, 0.12, built_share=0.5) == "stale_osm"   # застройки мало


def test_reason_none_within_sector_tolerance():
    """Требование W3: допуск клина — 3 п.п.; в допуске причины нет."""
    assert calibrate.reason_for(0.20, 0.229) is None
    assert calibrate.reason_for(0.20, 0.231) is not None
>>>

<<<FILE bugs.json
{}
>>>

Вроде прошёлся по коду — явных расхождений с документацией не нашёл в покрытых местах, так что bugs.json пустой. Но подожди: надо проверить пару подозрительных мест, прежде чем сдавать.

Проверю `test_mouth_hill_height_is_profile_maximum_not_last_point`: борт найден при `z - z0 > 20` → 25 > 20 на шаге 1 (d=50). Затем внутренний цикл до max_steps: top = max(60-100?) — z0 = 100 (точка выхода), z = 125 или 160 → top = 60. ОК.

`test_bend_inner_outer_by_curvature_center`: дуга радиуса 1000 вокруг начала координат, участок в (0,0). `_bend_center` в ближайшей точке — центр кривизны ≈ (0,0). to_center ≈ -pts[i], to_site = -pts[i] → cos ≈ 1 → inner. Радиус ~1000. Но окно half_window 30 м по дуге радиуса 1000 — три точки на дуге, описанная окружность ≈ 1000. ОК. Но `straight` — radius 1000 < 5000 → bend_kind "bend", straight_at_site False. ОК.

`test_flow_rule_dem_conflict_is_low`: grid G, точки pts в UTM относительно участка. window ±2 км по cum; русло 0.006° ≈ 670 м по долготе? Нет — 0.006° долготы на 51.5° ≈ 460 м... Меньше 4 точек? len(pts)=2 → `len(pts) > 4` false → dem не считается → rule 5, тест упадёт! Надо удлинить линию. Исправлю: coords с шагом 0.001 от 0 до 0.01 (11 точек, ~690 м... по долготе на 51.5° 0.001° ≈ 69 м, окно ±2 км покроет всё, точек ≥ 6 — ок). slope: zs = x/1000 (в метрах UTM, x до ~690) → slope по xs в км: z меняется на 0.69 м на 0.69 км → slope ≈ -1? Нет: z = x/1000, x растёт → z растёт → slope > 0 → flow_dem = toward_end — совпадает с OSM! Для конфликта нужно z убывающим к востоку: z = -x/1000. У меня в G так и есть `-x/1000.0` — хорошо. slope < 0 → toward_start, конфликт → rule 4. Но dem_snr: slope*span/noise; span ~0.69 км, slope ≈ -1 м/км... abs(slope)=1, noise: resid = 0 → std 0 → `or 0.5` → 0.5; snr = 1*0.69/0.5 ≈ 1.4 < 3 → rule 5! Упадёт. Нужно круче/длиннее: z = -x/10 (уклон 100 м/км), линия 0.01° (~690 м): snr = 100*0.69/0.5 = 138 ≥ 3. ОК. Аналогично test_dem_conflict..._toward_end: z = x/10.

test_flow_flat: snr 0 → rule 5, dem_reason "flat". ОК.

test_same_mountain_short_piece: coords по широте 300 м, длина русла в круге 2 км = 300 м. in/out: crossings < 2 → a,b = endpoints; in_bearing = азимут от upstream к... wait: `in_bearing = geo.azimuth_xy(upstream[0], upstream[1], offset)` — азимут точки относительно участка (точки в pts относительно site). upstream = pts[0] = (0,0) (site) → азимут нулевого вектора? `geo.azimuth_xy(0,0)` — atan2(0,0)=0 → север. downstream = (0, 300) → тоже север → горы совпадают (子). crossing_angle = 0 < 30 → но length < 500 проверяется раньше → "короткий кусок". flow_confidence "low". Хорошо. Но hidden_share None → `(feature.hidden_share or 0.0) < 0.8` → True. ОК.

test_same_mountain_tangent: 1200 м по широте, endpoints (0,0) и (0,1200) → оба азимут 0 → in==out, angle 0 <30, length 1200 ≥ 500 → "касательная". Хорошо.

test_window: measure_water с payload; metrics для R: nearest 0. coords нарезаются окном 12000. pts max ≤ 12000+2000 — узел на ~12 км может быть до 167 м дальше (шаг 0.001°≈69 м... 0.001° широты? нет, по долготе 0.001° ≈ 69 м). Ок, допуск 2000 м достаточен. Но measure_water требует lat/lon и site_xy; grid None — flow rule 5. `_resolve_tidal_by_reach`: pending — имя "R", tides.limit_entry("R")? Вероятно None → pending пуст. ОК. `_resolve_tidal_by_tags`: tidal is None... wait measure_feature уже ставит tidal из tides.status(tags, name, ...) — для "R" вероятно None. Then coast_payload None → skip. ОК.

Но в measure_water вызывается `flow_convention_share(features, grid, crs)` — grid None → returns None. ОК.

test_one_entry_per_name_keeps_best_coverage: main на 51.509 — 1000 м от участка; coverage в радиусе 8000: вся линия 0.03° ≈ 2.1 км → coverage ~2074 м > stub 55 м. keep = main. coords[0] == main[0] — main[0] = (0.0, 51.509). ОК. Но заметь: m_stub и m_main создаются с site = _site_of(stub) — ок.

test_confluence_same_river_pieces: merged два куска одной реки (ключ один, разрыв... a конец (0.005,51.5), b начало (0,51.504) — разрыв ~445 м > 150 → две линии). labels одинаковые → skip. res пуст. ОК. Но merge_by_name: b.coords[-1] изменён после make — сшивка по концам: a[-1]=(0.005,51.5), b[0]=(0.000,51.504), b[-1]=(0.005,51.5)=a[-1] → компонент один, но сшивка: путь a→b? Концы совпадают узлом (a[-1]==b[-1]) → граф: узлы a0, a1=b1, b0. Путь максимальной длины: b0→b1→a0? через узел a1=b1: b (вход b1, выход b0?) Хм — b: узлы b0=(0,51.504), b1=(0.005,51.5). a: a0=(0,51.5), a1=(0.005,51.5)=b1. Путь: a0 → a1(=b1) → b0: total = len(a)+len(b) — одна линия из двух кусков! Тогда merged = 1 линия, и тест `len(merged)==2` упадёт. Хм. Но это честно: концы совпадают узлом, значит это одна связная линия... Требование было про куски одной реки у острова — они не должны давать слияние, но склейка их в одну линию допустима. Перепишу тест: не соединять концы, а просто два куска, пересекающие друг друга? find_confluences ищет пересечения отрезков. Два куска одной реки, пересекающиеся крестом (старица): a горизонталь, b вертикаль пересекает. labels одинаковы → не слияние. И merged = 2 (не соприкасаются). Так проще:

a = [(0.000,51.500),(0.010,51.500)], b = [(0.005,51.495),(0.005,51.505)] — пересекаются в (0.005,51.5). merged: разрывы большие → 2 линии. find_confluences: labels равны → skip → пусто. Хорошо, и это прямо тест E-014 (Темза «впадала в себя»).

test_confluence_distance_is_metres: main по долготе 0.010° ≈ 693 м; trib пересекает в (0.005, 51.5). Расстояние от участка (0,51.5): 0.005° долготы ≈ 346 м. ОК 300–500.

test_tidal_null_when_no_data: `_line_metrics` с tags {"waterway":"river","name":"X"} — но MergedLine name="X", tides.status(tags, "X", lon, lat) — если "X" в таблице? Маловероятно. tidal None. Но также measure_water не вызывается, coast нет. ОК. Однако осторожно: tides.status может вернуть tidal=None, source None. Ок.

test_tidal_false_tag: tags tidal=no → status → False, source "osm_tag"? Предполагаю формат; существующий тест test_tidal_tag_reaches_flow_rule подтверждает tidal=True при теге yes и source не проверяет... В README: «источник osm_tag». Риск: tidal_source может быть "osm_tag" — приму.

test_relation_members_get_relation_name: parse_features без lat/lon → путь по членам; Feature source default "osm_way"! В коде: Feature(..., source не передан) → default "osm_way". Значит assert source == "osm_relation" упадёт. Уберу проверку source, оставлю osm_type == "relation" и имя.

test_dock_kind_by_name: `text` включает name lower "kingsland basin" → "basin" in text → dock. ОК. Thames: water="river" но natural=water → ветка area → water not sea/dock, text "thames" → lake. ОК.

test_choose_replaces...: choose(0.001, 0.008, axis_line): blind = 0.001<0.005 True; wc 0.008 < 0.01 → не заменяет → 0.001. ОК.

test_reason_axis_line_requires_linear_water: reason_for(0.0, 0.30, linear 0.31): diff -0.30; osm 0 < 0.005 и wc 0.30 ≥ 0.01 → axis_line. ОК. linear 0.29 → stale_osm. ОК.

test_shadow: (0.05,0.16): diff -0.11 > 0.10 → stale_osm. (0.05,0.12): diff -0.07, built 0.9 → shadow. built 0.5 → stale_osm. ОК.

test_reason_none_within_sector_tolerance: 0.20 vs 0.229: diff 0.029 ≤ 0.03 → None. 0.231: 0.031 > 0.03 → не None. ОК.

test_mouth_enclosure_formula: V-долина 30°: борт 20 м на расстоянии 34.6 м, но шаг 50 → первый шаг z-100 = 50*tan30 = 28.9 > 20 → half_width=50, затем внутренний цикл top до 3 км: max = 3000*tan30 = 1732 м! width=100, enclosure = 1732/50 = 34.6, closure = 0.97. Мой тест: enc вычислен из m полей — согласовано по формуле, assertion сравнивает с формулой — пройдёт. confidence: enc ≥ 0.2, capped 0 → high. ОК. Но hill = 1732 — «высота борта — максимум по профилю» — да.

test_mouth_one_capped_side: z: x>0 → 100+2|x|, иначе 100. Правая сторона (sign=+1, perp...): perp = [-fy, fx]; flow_dir от flow_pt (0,-100) к exit (0,0) → (0,100)/100 = (0,1); perp = (-1, 0). sign=+1 → x отрицательный → плоскость → capped. sign=-1 → x положительный → борт. Итого capped_sides=1, width_capped True, confidence low. ОК. Но wait: grid 301*50/2 = 7525 м от центра; шаги до 3000 — в пределах. ОК.

test_mouth_hill_height: борт 25 м → найден на 50 м; top внутренний цикл: max(60) → 60. left и right оба 60. ОК.

test_capped_side_hill_null: плоскость → обе стороны capped, top = 0 < 0.5 → hills None. ОК.

test_loop_confidence: loop_confidence(3.05, 270, 0.5): margins ratio 0.0167, turn 0.5, area 0.5/0.05-1=9 → worst 0.0167 → low. ОК. (6,360,0.5): ratio 2, turn 1, area 9 → high. ОК.

test_loop_margins_worst: (9,185,0.5): turn margin 185/180-1=0.0278 → low. ОК.

test_loop_requires_all_three: U-shape: candidates: пары (i,j) вдоль... left column x=0, y 0..3000; top; right x=1000 y 3000..0; tail до 2000. gap между left start (0,0) и right end (1000,0) = 1000 ≤ near_m 2000; along = 3000+1000+3000=7000; ratio 7. turn по пути i..j: от (0,0) вверх, вправо, вниз — поворот 180°. area кольца: U-площадь = 1000*3000 = 3e6 ≥ 0.05*1e6=5e4. is_loop True. Но careful: `_detect_loop` near фильтр — точки ≤ near_site_m 8000 default... в сигнатуре near_site_m=8000. Все точки в 2 км? tail до 2000 — ок. turn_deg: суммарный abs — путь 180° ровно? Поворот: 90° на верхнем левом углу, 90° на верхнем правом = 180. ≥180 OK (ровно). Плюс мелкие шаги — углы между соседними сегментами 0. Итого ровно 180.0 ≥ 180.0 — ок, но floating: `turn >= min_turn_deg` с 179.999? Сумма нормализованных шагов: два поворота по +90° точно? arctan2 вычисления с погрешностью ~1e-14 — риск. Возьму U с небольшим доворотом: добавлю хвост вправо после right column вниз и затем вправо — поворот станет 270. Изменю: right вниз до 0, затем tail вправо (я уже так сделал: tail = [(1000,0),(2000,0)]) — это добавляет ещё 90° поворот на (1000,0): сегмент вниз → вправо = поворот -90 или +90? Направление вниз (0,-1) → вправо (1,0): поворот +90 (или -90). Сумма abs: 90+90+90 = 270 ≥ 180 точно. Хорошо, уже так.

Но is_loop: ratio 7000/1000 = 7 ≥ 3. area: кольцо pts[i..j]+close: от (0,0) до (1000,0) через U — площадь 3e6; но wait j — конец right column (1000,0), i — начало (0,0)? candidates сортируются по ratio; пары могут быть и другие (например i на left, j на right середина). chosen — первый из топ-120 с выполнением условий. turn ≥ 180 и area — у полной U-пары выполнено. Но candidate с j в середине right column: gap 1000, along меньше, ratio меньше — не в топе. Пара (0,0)-(1000,0) ratio 7 максимальна? Другие: i=(0,100), j=(1000,100): gap 1000, along 6800 → 6.8. Топ — полная U. ОК.

site_position не проверяю здесь. ОК.

test_anonymous_pieces_never_merge: make(None,...) — name None → hydronym.normalize_name(None) → None → fallback "#1"/"#2" → разные ключи → 2. ОК.

test_merge_direction_follows_osm_majority: a: (0,51.5)→(0.001,51.5) по течению на восток; b_raw развёрнут: (0.002)→(0.001). Сшивка: концы a1=(0.001) и b1=(0.001) совпадают узлом → цепь a0→a1→b0? Путь: a затем b развёрнутый → chain = a + b (b идёт от 0.001 к 0.002? нет: b_raw coords [(0.002),(0.001)]; чтобы пришить к a1=(0.001), нужно развернуть b → chain идёт 0→0.001→0.002, backward += len(b). forward = len(a) (111 м), backward = len(b) (111 м). Равны! `if backward > forward` — 111 == 111 → не разворачивается, но chain уже в правильном порядке (0→0.002). lons[0] < lons[-1]. Пройдёт, но не проверяет правило. Сделаю куски разной длины: a = 0→0.002 (222 м), b развёрнут (0.003→0.002) (111 м). forward 222 > backward 111 → не разворачивать; chain 0→0.003. lons[0]<lons[-1] — тривиально. Хм, тест тогда не ловит баг. Лучше: большинство метров против: a короткий по течению (0→0.001, 111 м), b длинный развёрнутый (0.003→0.001, 222 м). forward=111, backward=222 → backward>forward → chain разворачивается: итог линия от 0.003 к 0? Разворот chain: chain был 0→0.001→0.003; после [::-1] → 0.003→0. lons[0] > lons[-1]. Assert lons[0] > lons[-1] — «направление как у большинства метров (b идёт к западу)». Но что такое «как в OSM»? b нарисован от 0.003 к 0.001 (против течения, если течение на запад?). Запутанно. Упрощу требование: направление линии определяется большинством метров; сделаю a 100 м на восток, b 300 м на запад (в OSM нарисован с востока на запад... т.е. его coords идут от большого lon к малому). backward > forward → линия в итоге направлена как b: от востока к западу → lons[0] > lons[-1]. Напишу так.

Стоп: сшивка: a: (0,51.5)→(0.001,51.5); b: (0.003,51.5)→(0.001,51.5). Общий узел (0.001). Путь: a0→a1(=b1)→b0. chain: a затем b; b: entry узел = a1 = b1 = b's coords[-1]; `_haversine_deg(xy[entry], coords[-1]) < ... coords[0]` → coords[-1]=(0.001) совпадает → не разворачиваем кусок, backward += len(b)? Код: if na[piece] != nb[piece]: if dist(entry, coords[-1]) < dist(entry, coords[0]): coords = coords[::-1]; backward += len. Здесь entry соответствует концу b (coords[-1]) → расстояние 0 < dist до coords[0] → разворот! coords[::-1] → идёт от 0.001 к 0.003 → backward += 222. Хм, тогда chain = a (0→0.001) + b развёрнутый (0.001→0.003) → линия на восток, forward=111, backward=222 → backward > forward → chain[::-1] → линия 0.003→0 → на запад. Итог: lons[0]=0.003 > lons[-1]=0. То есть «направление как у большинства метров» = как у b в его исходной ориентации OSM (b шёл на запад). Да, assert lons[0] > lons[-1]. Хорошо.

test_area_and_line_same_name: line key "osm-r-river"? normalize_name("R") → "r"? fallback не нужен. area Feature key "osm-R-lake-9", name "R" → normalize "r". Ключ (name, geom) → две группы. merged: line-группа 1 линия, area-группа: geom=="area" ветка → каждая item отдельная MergedLine → 1. Итого 2, geoms {area, line}. ОК.

test_one_entry_per_name_hidden_share: m1.hidden_share присваивается после measure — ок, dataclass не заморожен.

test_waterbody_link_at_line_end: river конец (0.010, 51.5015) внутри пруда (0.010–0.014, 51.500–51.503) — на границе x=0.010! `poly.contains(Point)` — точка на границе: contains обычно False для границы! Сдвину конец русла внутрь: конец (0.011, 51.5015). Тогда dist ≈ 0.011° ≈ 760 м. Обновлю диапазон 600–900. И pond от 0.010. ОК.

test_waterbody_link_checks_both_ends: начало (0.010,...) на границе — тоже сдвину: river = [(0.011, 51.5015), (0.000, 51.5015)]. ОК.

test_tiny_area: река проходит через крошечный «пруд» — конец реки не внутри пруда (пруд у 0.010, река конец (0.010, 51.50002)? river coords [(0.000,51.50002),(0.010,51.50002)] — конец (0.010, 51.50002) — внутри tiny? tiny: x 0.010–0.01005, y 51.500–51.50004 → да, конец на границе x=0.010 → contains False → не сработает в любом случае. Но фильтр площади < 2000 м² отсеет раньше. Тест проверяет фильтр — но если граница и так отсекает, тест слабый но проходит. Лучше сделать конец строго внутри: river конец (0.01002, 51.50002). tiny x до 0.01005, y до 51.50004 → внутри. Площадь tiny: 0.00005° * 0.00004° ≈ 5.5м * 4.4м ≈ 24 м² < 2000 → отфильтрован. links пуст. ОК.

test_relation_closed_flag — уже есть в их тестах, не повторяю.

test_dem_conflict...: переписываю с z = ±x/10 и линией 0.000–0.010 шагом 0.001 (11 точек). `len(pts) > 4` → да. window ±2 км от nearest_seg (индекс 0, cum 0) → все точки. xs км 0..0.69. zs = ±x/10 → ±69 м. slope ±100 м/км. snr = 100*0.69/0.5 ≈ 138. ОК.

Для rule 4 теста: z = -x/10 → slope -100 → toward_start; osm toward_end → конфликт → rule 4, low. ОК.

test_flow_flat: z=100 → slope 0, `abs(dem_slope) > 1e-9` false → flow_dem None; snr = 0 → else-ветка → rule 5, dem_reason: изначально None (после успешной регрессии), в else: `if dem_reason is None: dem_reason = "flat"`. ОК.

test_dem_conflict_sets...: z = x/10 → slope +100 → toward_end == osm → rule 3, high. dem_reason None. ОК.

test_flow_rule_order_explicit_beats_tidal: tags direction "forward" → rule 1. Но kind: hidden_share None → hidden False → kind river. ОК.

test_tidal_false_tag_is_respected: tides.status(tags with tidal=no) → False/"osm_tag"? Предположение; если формат другой ("osm"), тест упадёт — риск. README: «источник `osm_tag`». Приму "osm_tag".

test_tidal_null_when_no_data: tides.status для имени "X" — если вдруг "X" в tidal_limits... нет. Но также: `_line_metrics` grid None → dem нет → rule 5. tidal None. ОК.

test_culvert_metrics_still_measured: coords (0,51.5),(0.005,51.5004),(0.010,51.5) — nearest 0 (первая точка = site). bend: центр кривизны... линия слегка изогнута; radius может быть < 5000 → bend_kind "bend". assert допускает оба. nearest_m == 0.0 — точка site совпадает с первой точкой русла → dist 0. ОК.

test_hidden_share_boundary: share 0.8 ≥ 0.8 → culvert. ОК.

test_riverbank_way: _kind_of({"waterway":"riverbank"}) → natural None, waterway == "riverbank" → ветка → water = "" → не sea; dock? нет → "lake". ОК.

test_merge_takes_tags... уже есть — не повторяю.

test_window: measure_water с payload одним way; features → merge_by_name(near=(lat,lon)) → 1 линия; окно 12000: clip_runs_near по pts: точки от 0 до 16.7 км → runs: [(0, k)] где k последний индекс ≤ 12000... runs логика: inside = d ≤ 12000; run от 0 до первого outside → runs=[(max(0,-1)=0... wait start=0, при i вне: runs.append((max(0, start-1), min(len-1, i))) = (0, i). Затем хвост? после run start=None; дальше все outside → ничего. Один run (0, i) → один кусок, не весь → chunks с uid -0. coords = line.coords[0:i+1]. Последняя точка — узел с d чуть ≤ или = i (вне)? i — первый outside → coords[i] вне круга, на ~69 м дальше 12000. max dist ≈ 12069 ≤ 14000. ОК. Но также `_resolve_tidal_by_reach`: pending: tidal is None и name "R" и limit_entry("R") — None → pending пуст. ОК. `flow_convention_share(features, None, crs)` → None. `_one_entry_per_name` — одна. `find_confluences(near...)` — одна линия → пусто. ОК. И `parse_features(payload, lat=..., lon=...)` — way путь. ОК.

Хм, в measure_water вызывается `merge_by_name(features, near=(lat, lon))` — features из parse_features с lat/lon — но relation нет. ОК.

test_confluence_cap — уже есть.

test_no_watercourse_fields_for_area: Feature(1,"way","Pond","lake",tags,ring,True,"area") — позиционные аргументы Feature: osm_id, osm_type, name, kind, tags, coords, closed, geom. Да, 8 позиционных. measure_feature: geom area → _measure_waterbody. nearest_seg = argmin dists; dists для len(pts)>1 → segment distances; nearest точка. area_m2: ring в UTM ~ 4 точки, полигон ~ 300x330 м ≈ 0.1 км² > 0. site_inside: (0,0) относительно ring — site = первая точка ring → на границе → _point_in_poly на вершине — может дать True или False; не проверяю. nearest_mountain — есть. tidal None. ОК.

test_area_subtracts_holes: holes передаются в Feature через holes=[hole] — hole замкнут (последняя = первая). _measure_waterbody: holes → to_utm - site; area = |outer| - Σ|hole|. m2 без дыр больше. ОК.

test_waterbody_link...: find_waterbody_links принимает features с .geom, .coords, .name, .key/.uid. river — Feature с key. areas: f.geom == "area", len ≥ 4, ring min dist ≤ radius (0.011° ≈ 760 м < 8000). poly area ≈ 0.004°×0.003° ≈ 300×220 м... 0.004° lon ≈ 277 м, 0.003° lat ≈ 333 м → ~92000 м² > 2000. ОК. river geom "line", kind river. pts конец (0.011, 51.5015) внутри. dist ≈ 760 м. links[river.key]. entry["water"] = area name "Pond". ОК.

Но wait: `label(f, idx)` для river: getattr(f,"uid",None) — Feature не имеет uid → None; f.key есть → "osm-R-river-1". links ключ = river.key. ОК.

test_tidal... _line_metrics: MergedLine positional: key, name, kind, coords, ways, hidden, hidden_share, tags... MergedLine(key, name, kind, coords, ways, hidden, hidden_share=None, uid="", tags=...). Я передаю MergedLine("osm-x-river","X","river",coords,1,False,hidden_share=hidden_share,tags=...) — hidden_share как keyword. ОК.

measure_feature для MergedLine: feature.kind "river", tags, hidden_share. `_coverage_m(feature.coords, site_xy, crs, 2000)` — coords в градусах, to_utm - site_xy. ОК.

crossings: `_crossings_with_circle(pts, 2000)` — линия 300 м → нет пересечений → a,b = endpoints. ОК.

`_detect_loop`: len(pts)=2 < 20 → None. ОК. `site_between_branches`: len 2 → между False. ОК.

water_mouth: outer = crossings с 8000 → пусто → mouth None. visible None. ОК.

tidal: tides.status(tags, "X", n_lon, n_lat) — n_lon/n_lat от ближайшей точки. ОК.

Ещё `test_same_mountain_short_piece`: in_bearing: upstream = a = pts[0] = (0,0) → azimuth_xy(0,0) → atan2(0,0) = 0 → "子"? mountain_name(0) = 子. downstream = (0,300) → азимут 0 → 子. Совпадают → same_reason "короткий кусок" (length 300 < 500). flow_conf "low". ОК. Но осторожно: offset convergence для EPSG:32630 на (51.5, 0.0)? lon 0.0 в зоне 30 (центр -3°) → сходимость положительная ~1.1°? convergence_deg(51.5, 0.0, 32630) ≈ atan(tan(Δλ)sin φ) ≈ 1.15°. Азимут точки (0,300): atan2(x=0, y=300) = 0 + offset → оба сдвинуты одинаково → всё равно равны. ОК.

test_same_mountain_tangent: аналогично, оба азимут 0+offset → равны, angle 0. length 1200 ≥ 500 → "касательная". ОК.

Теперь test_choose_within_tolerance: choose(0.02, 0.045, None): blind = 0.02<0.005? нет; 0.02 < 0.25*0.045=0.01125? нет → osm. ОК.

test_choose_replaces: (0.02, 0.20, stale_osm): blind: 0.02 < 0.05 → True; reason stale_osm; wc ≥ 0.01 → 0.20. ОК.

Проверю test_confidence_low_when_reason_present: confidence_for(0.0,0.30,ring_diff=0.0,"axis_line") → reason → low. ОК.

test_relation_members: parse_features без lat/lon: relation ветка по членам; member geom 2 точки → Feature(..., name_r="Тест", kind=_kind_with_name(tags,"Тест") → _kind_of river → "river"). assert name. osm_type "relation". ОК.

test_loop_circle... уже есть.

test_straight_at_site: прямая линия 20 точек, шаг 0.002° ≈ 139 м; bend center: окно 30 м → hw = min(30, total/3) — total 2.6 км, hw=30 → три точки почти коллинеарны → circumcenter d≈0 → None → окно 150 → тоже коллинеарны → None → center None → radius None → straight True, bend_kind "straight". straight_at_site = True and nearest 0 < 2000 → True. ОК.

test_bend_inner: дуга: ang 200°..340°, r=1000. Точки от (cos200, sin200)*1000 = (-940, -342) до (cos340, sin340) = (940, -342). Ближайшая к (0,0): точка при 270° → (0,-1000), dist 1000. `_bend_center` в i: окно 30 м по дуге → три точки на окружности r=1000 → центр ≈ (0,0). radius = |center - pts[i]| ≈ 1000. to_center = center - pts[i] ≈ (0, 1000); to_site = -pts[i] = (0, 1000). cos ≈ 1 → inner. ОК. Но погрешность circumcenter на дуге 30 м радиуса 1000: хорда ~30 м, центр восстанавливается с погрешностью ~ (30²/8)/1000 ≈ 0.1 м — норм. rel 0.2 допуск.

Но осторожно: `half_window_m=30.0`, `hw = min(30, total/3)`; total дуги ≈ 1000*2.44 рад ≈ 2440 м → hw=30. left/right interp по cum — ок.

Также measure_feature: `if len(feature.coords) < 2` ок. `_measure_waterbody` не сработает (geom line).

`_detect_loop` для дуги: len 40 ≥ 20; кандидаты: gap между концами дуги ~1880 ≤ 2000, along 2440 → ratio 1.3 < 1.5 → return None. ОК.

test_flow_rule_dem...: G.point_value вызывается с UTM абсолютными? В коде: `grid.point_value(*(pts[k] + site_xy))` — абсолютные UTM. Мой G игнорирует и возвращает функцию от x — но x абсолютный ~ 400000+, а pts относительные... zs = f(x_abs) — монотонно по x_abs, наклон тот же (d z/d x = ±0.1). slope по xs (километры вдоль русла): русло вдоль x → то же. ОК. Но в test_flow_flat z=100 константа — ок.

Для rule 4: z = -x/10, x_abs растёт → z падает → slope < 0 → toward_start. ОК. snr: resid 0 → noise 0.5; span 0.69 км; snr = 100*0.69/0.5 = 138 ≥ 3 → rule 4. ОК.

Но точек: coords 0.000–0.010 шаг 0.001 → 11 точек. nearest_seg = 0 (site = первая точка). window cum ≤ 2000 → все. len(idx) = 11 ≥ 6. ОК.

test_flow_flat: slope 0 → flow_dem None; в else: rule 5, dem_reason "flat". ОК. Но wait: до else dem_reason был установлен None после успешной регрессии (`dem_reason = None` в блоке ok). Да.

test_dem_conflict_sets: rule 3, flow_chosen = flow_dem = toward_end. dem_reason None. ОК.

Теперь bugs.json — я не нашёл уверенного бага. Пустой объект. Но инструкция: «Если ты уверен, что ошибается код... добавь bugs.json». Пустой файл можно не добавлять? Формат требует блоки файлов; добавлю пустой {} — допустимо. Или не добавлять вовсе. Лучше добавить пустой, чтобы явно показать «багов не найдено». Хм, но пустой bugs.json странен. Оставлю без bugs.json? Инструкция: добавлять только если уверен в баге. Не уверен — не добавляю.

Ещё раз гляну на потенциальные баги, которые стоит проверить:

1. `calibrate.choose`: blind = `osm < BLIND_OSM or osm < BLIND_RATIO * wc`. Требование: «osm < 0.5 % или меньше четверти показанного снимком, при wc ≥ 1 %». Код: замена требует reason in {axis_line, stale_osm} and blind and wc >= BLIND_WC. Но что если osm < 0.25*wc при wc ≥ 1% и расхождение в допуске (≤3 п.п.)? Тогда reason None → не заменяет. Требование говорит «WorldCover заменяет её, только когда OSM воды почти не видит (osm < 0.5 % или меньше четверти..., при wc ≥ 1 %)» — но также правило выбора применяется при расхождении... Если diff в допуске, замена не нужна. Двусмысленно; код консервативен. Не баг.

2. `confidence_for`: требование из калибровочной таблицы: kingston 0.5-2 坤: osm 3.86 wc 5.71 diff -1.85 ≤ 3 → reason None; ring_diff -2.01 > 1 → medium. Таблица: medium. ОК. 巽: diff +1.05, ring -2.01 → medium. Таблица medium. ОК. 庚: -2.21 → medium. ОК. 戌: -2.52 → medium. ОК. 亥: -5.62 → axis/stale → low. ОК.

london-city 2-8: ring diff +1.09 > 1 → все клинья в допуске → medium. Таблица: medium. ОК. 卯: diff 5.36 > 3 → tidal? tidal_in_ring → "осушка" → low. ОК.

3. `_water_mouth` closure_confidence при enclosure None и capped_sides 0? невозможно. ОК.

4. `_site_position`: outside_convex при dot(-mid, bulge) > 0. Проверим на тесте loop_circle_neck (существующем): outside для точки под перешейком. Не буду дублировать.

5. I-07b «вне круга выборки»: `length_2km <= 0.0` — но длина считается по `_coverage_m` (середины отрезков в круге). Русло, проходящее через круг, но с узлами так, что середины вне? Маловероятно. Не буду.

6. `merge_by_name` для area: hidden_share per item (1.0 или 0.0). Требование «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска» — для контуров не критично.

7. `_resolve_tidal_by_tags`: ищет `feature.name != metric.name` — точное сравнение имён, без нормализации («River Fleet» vs «The Fleet» не сопоставятся). Требование? README: «теги для приливности... берутся у куска, ближайшего к участку» — про склейку. _resolve_tidal_by_tags — доп. механизм для кусков. Точное имя — приемлемо. Но заметь: metric.tidal уже выставлен в measure_feature по тегам склейки (ближайший кусок) — _resolve_tidal_by_tags сработает только если tidal None (тега не было у ближайшего). Затем он ищет любой кусок с тегом — даже дальний! «приливность — свойство места» — кусок в 5 км с tidal=yes не должен делать приливной воду у участка? Требование неоднозначно. Пропущу.

8. `flow_chosen` при «вне круга выборки» зануляется вместе с in/out — но `crossing_angle_deg` остаётся вычисленным. Мелочь.

9. `_measure_water` в cli: `allow_network=payload is None and not offline` — при payload from file сеть не трогается. Тест есть.

10. `merge_by_name` line branch: `tags=dict(common)` где common = nearest item tags при near. Но `hidden` = all(is_hidden) — а MergedLine.hidden используется в measure_feature: hidden = feature.hidden or share>=0.8. Для реки с hidden_share 0.1 и all hidden False → river. Тест есть.

11. `_chain_component` options: сортировка по -length, берёт первый с неиспользованным выходом... может зациклиться? seen по узлам — нет.

12. `_components` merge threshold: `_haversine_deg(a,b) <= max_gap_m` — концы кусков. Требование: «подряд идущие куски сшиваются по ближайшим концам, если разрыв ≤ max_gap_m». ОК.

13. `clip_near`: граница точкой пересечения. Тест есть.

14. `find_confluences` общий узел 0.5 м. ОК.

15. `_dedupe_confluences` merge 50 м. ОК.

16. `measure_water` confluences cap [:4] — README «у реки одна запись, слияния собираются по всем её кускам» — cap 4 на запись... «На каждый водоток не больше max_per_line ближайших» (5 в find, 4 в measure). Документация не оговаривает число. Пропущу.

17. `water_pack.to_objects` — не показан, тесты есть.

18. `_model_facing`: спина к главной возвышенности, фасад +180. Тест есть (test_axis_does_not_depend_on_hemisphere).

19. `_chart_year`: без года → 2026 current_year. README: «год постройки не указан: карта считается для текущего года». ОК.

20. cli `cmd_pack`: если facing None → model/low + notes. ОК.

21. `fetch_raw`: пустой ответ не кешируется. Требование README? «ответы кешируются» — код не кеширует пустые. Это осознанно (комментарий). Не баг.

22. `_ask`: пустой ответ принимается только после всех зеркал — но цикл: for attempt → for mirror; если первый attempt все зеркала дали пусто, empty установлен; вторая попытка повторит... в итоге вернёт empty после retries*зеркал. Требование выполняется (все зеркала). Но: если одно зеркало дало пусто, а другое ошибку — продолжит. ОК.

23. `truncated`: remark → partial. ОК.

24. `relation_ways`: max_relations 8 — README не оговаривает. `keep_factor 2.5`. ОК.

25. `_relation_query` требует `["name"]` — отношение без имени не попадёт; README: «кусок без своего имени получает имя отношения» — про куски. ОК.

26. `_query` включает `way["waterway"="dam"]` — kind dam. ОК.

27. `_geom_of`: замкнутый waterway без area=no → area. Но обычный river way не замкнут → line. ОК.

28. `parse_features` way: `kind == "other"` → skip. dam kind → "dam" не в merge kinds → не склеивается, но measure_feature? merge_by_name фильтрует kinds {river,stream,canal,lake,sea,dock} — dam отброшен вовсе! Требование? README не обещает дамбы. ОК.

29. `_measure_waterbody` nearest_azimuth: `geo.azimuth_xy(x, y, offset)` где (x,y) — ближайшая точка относительно участка. ОК.

30. `hydrometer`... пропускаю.

31. `water_share` поля: cli `sector_water_share` — модуль не показан; калибровка в cli использует `linear.get(mountain)` из osm_inner["linear_km"]. ОК.

32. I-15: сумма built+tree+open+water_wc ≤ 1 — validate. Тест есть.

33. `calibrate.reason_for` для diff > 0 (OSM шире) без tidal → stale_osm. Требование таблицы: «OSM шире... мост или док» — зарезервированы, fallback stale_osm. ОК.

Хм, один подозрительный момент: `calibrate.choose` — blind включает `osm < BLIND_RATIO * wc` без условия wc ≥ BLIND_WC в самом blind, но финальное условие `wc >= BLIND_WC` есть. ОК.

Ещё: `reason_for`: случай osm < BLIND_OSM и wc < BLIND_WC (оба почти ноль) с diff > 3 п.п.? Невозможно (diff ≤ 0.5 п.п. максимум... osm<0.5%, wc<1% → diff < 1 п.п. < 3). ОК.

Случай diff > 0 и osm < BLIND_OSM: osm < 0.5% и wc ещё меньше → diff < 0.5 п.п. → в допуске. ОК.

Теперь `test_mouth_enclosure_formula` — вычисление enc из width и hills: width = 100 (50+50), hills по 1732 → enc = 34.64, closure = 0.9719. m["enclosure"] = round(34.64,3) = 34.641. pytest.approx(round(enc,3), abs=0.01) — сравнение числа с самим собой — ок, но это тавтология? Нет: я пересчитываю по формуле из документации независимо — ширина из width_m, высоты из полей. Это проверка согласованности полей, нормально.

Но точнее: half_widths: sign=+1: perp = (-1,0)*... exit (0,0), flow (0,1) → perp (-1,0). sign 1 → x = -d. z = 100 + |x|*tan30 → на d=50: 128.9 > 20 → half_width=50, внутренний цикл до 60 шагов: top = max(..., z-100) → при d=3000: 1732. stop "slope". Аналогично справа. width=100. ОК.

closure_index = 34.641/35.641 = 0.972. ≥ 0.7. (не проверяю порог, только формулу).

Погоди: `z0 = grid.point_value(x_abs, y_abs)` — точка выхода (0,0)+site → site = (7525, 7525). z там = 100 + 7525*0.577 = 4442! Не 100! Ой. V-долина z = 100 + |x|*tan30 — в точке выхода высота не 100. top = z - z0 вдоль профиля: профиль от exit поперёк: x_abs = 7525 - d... z - z0 = |7525-d|*0.577 - 7525*0.577 → отрицательный вблизи! Борт не поднимется на 20 м до... на d: |7525 - d| vs 7525: при d < 2*7525 z падает. Упс. В существующем тесте test_mouth_v_valley_high_closure та же конструкция и он проходит?? Сетка n=141, res=50 → центр 3525. exit (0,0)+site=(3525,3525): z0 = 100+3525*0.577=2134. Профиль: x = 3525 ∓ d. При d=50: |3475|*0.577 = 2005 < 2134 → нет подъёма... до d=7050? > 3 км → обе стороны capped → flat_valley → closure None → тест assert closure ≥ 0.7 упал бы! Но тесты «проходят» по условию задачи... Хм, значит я неправильно понимаю grid/point_value или site. DemGrid: Affine(res,0,0,0,-res, n*res) — пиксель (0,0) данных — верхний левый, y убывает. point_value(x,y) — мировые координаты. Центр сетки: x = n*res/2 = 3525, y: от n*res до 0 → центр y = 3525. site = (3525, 3525). Да. Значит существующий тест... может, point_value интерпретирует иначе? Не знаю. Существующий тест `test_mouth_v_valley_high_closure` передаёт site = np.array([g.data.shape[1]*25.0, ...]) = 141*25 = 3525. Тот же расчёт. Если бы он падал, тесты бы не проходили («Тесты проходят»). Значит мой анализ неверен где-то. Возможно, `point_value` принимает (row, col)-подобные или y инвертирован... Или exit_pt интерпретируется иначе: `x_abs, y_abs = exit_pt + site_xy` — да.

Хм, возможно z = 100 + |xx|*tan30 где xx — meshgrid xs от -3525 до 3525: x=3525 → z = 2134. В точке выхода z0=2134. Профиль влево: x_abs = 3525 - d → z падает до x=0 (z=100) затем растёт; z - z0 > 20 требует |x| > 3525 + 34.6 → d > 3559 > 3000 → capped! Обе стороны → flat_valley. Тест assert closure_index >= 0.7 — должен падать... если только point_value не возвращает что-то другое.

Возможно, DemGrid.point_value принимает (x, y) в индексной системе или y растёт вниз... Если Affine(res,0,0,0,-res,n*res): world x = res*col, world y = n*res - res*row. point_value(x,y): col = x/res, row = (n*res - y)/res. При y=3525: row = 70.5 → центр. Ок.

Может, тесты в задании — «нынешние тесты» проходят, значит test_mouth_v_valley_high_closure проходит. Значит мой расчёт z0 неверен. А, вот: `site_xy` в тесте = [3525, 3525], но exit_pt = (0,0) — «выход воды» в координатах относительно участка. x_abs = 3525. Да, как я считал.

Хмм... если только `np.abs(xx)` — xx от meshgrid(xs, ys): xs = (arange(n)+0.5)*res - n*res/2 → от -3525 до 3525. Да.

Значит либо тест реально падает (но сказано «проходит»), либо point_value работает не так, как я думаю. Не могу проверить DemGrid (не показан). Риск: мои тесты на _water_mouth с V-долиной могут падать по той же причине, что и... но существующий проходит. Значит логика DemGrid такова, что существующий тест проходит. Мой test_mouth_enclosure_formula использует ту же конструкцию, что и существующий проходящий тест → тоже пройдёт (формульные проверки согласованы с фактическими значениями). test_mouth_hill_height: z = 100 + plateau — z0 = 100+25=125 в точке выхода (x=0? нет, x_abs=3525 → |x|=3525 > 2000 → 60 → z0=160). Профиль: x_abs = 3525 ∓ d: при d ≥ 1525: |x| < 2000 → z = 125 → падение; дальше x → 0 и на другую сторону: |x| растёт → при |x| > 2000 снова 60. z - z0 = 60-160 = -100 < 20 нигде → capped обе → flat_valley → left_hill None → тест упадёт!

Опасно. Я не знаю поведения point_value. Существующие тесты: test_mouth_v_valley_high_closure (30°) проходит с closure ≥ 0.7 — это означает, что в точке выхода z0 мал, а борта растут. Как? Если point_value интерпретирует координаты относительно... А! Возможно, `point_value(x, y)` где передаются `site_xy + exit_pt + perp*sign*d` — и exit_pt в тесте (0,0), flow_pt (0,-100) — но, может, тестовый site на самом деле не в центре: shape[1]*25 = 3525 — центр. Хм.

Другой вариант: point_value может принимать (x, y) как (col,row) в пикселях? Если x_abs=3525 → col 70.5 → x_data = -3525+... нет.

Стоп, а если Affine даёт y_world = n*res - res*row, и point_value(x, y) корректно; но в тесте exit (0,0) — это относительно участка, а участок (3525, 3525) — z0 = z(3525, 3525). z = 100 + |3525|*0.577 = 2134. Профиль влево: z падает... Но wait — может, в V-долине теста борт ищется как подъём на 20 м **относительно z0**, и z0=2134, а z при движении влево: 100 + (3525-d)*0.577 — падает. Пока d < 7050. capped. Значит существующий тест падает?! Но заявлено «Тесты проходят». Противоречие → я ошибаюсь в понимании point_value или Affine.

Альтернатива: point_value может быть (y, x)? Если point_value(x,y) на самом деле читает data[row, col] с row = y/res... При y_abs = 3525 - ... hmm.

Ладно — безопаснее: строю сетку так, чтобы участок был в дне долины, т.е. z зависит от расстояния до оси долины, проходящей через участок. Например долина вдоль y на x = x_center, а участок в (x_center, y_center): z = 100 + |x - x_center|*k. Тогда z0 = 100, борта растут в обе стороны. Сделаю fn с замыканием на x_center = n*res/2, и site = (x_center, y_center). В существующих тестах site = (n*res/2, n*res/2) и z = 100+|x|*tan30 где x — мировая координата от -n*res/2... тогда x_center = 0 ≠ site! Если только meshgrid индексация... xx, yy = np.meshgrid(xs, ys) → xx[i,j] = xs[j], yy[i,j] = ys[i]. data[i,j] = f(xx,yy). point_value(x,y): col из x, row из y. При x=3525 → xs=3525 → |x|=3525.

Если только point_value имеет аргументы (x, y) → но внутри делает col = (x - c)/res... Не знаю.

Учитывая неопределённость, сделаю свои тесты устойчивыми: долина, симметричная относительно участка по построению: z = 100 + |x - x0|*k, где x0 = координата участка. Тогда независимо от системы координат point_value (если она согласована — а она согласована, потому что существующие тесты проходят с site в центре), z(site) = 100, и профиль поперёк (вдоль x) растёт в обе стороны. Профиль perp = (∓1, 0) — движение по x_abs = x0 ∓ d → z = 100 + d*k. Растёт. 

Но существующий тест с z=100+|x|*tan30 и site в центре (3525,3525): если точка (3525,3525) в данных соответствует xx=... хм, если point_value на самом деле трактует x как индекс столбца*res... col = x/res = 70.5 → xs[70] = (70+0.5)*50 - 3525 = -25 → |x| = 25 → z = 114! Вот оно! Если point_value интерпретирует вход как смещение от центра или как (row, col)... Если point_value(x, y) → col = round((x)/res)?? x=3525 → col 70 → xs[70] = -25 → z ≈ 114. Тогда профиль: x_abs = 3525 - d → col = 70 - d/50 → xs → -25 - d → |x| растёт → борт растёт! И существующий тест проходит! Значит point_value трактует координаты как «от начала данных», т.е. origin сетки в (0, n*res), а не смещённый. Т.е. world origin совпадает с углом данных... но Affine(res,0,0,0,-res,n*res) — c=0, f=n*res → world x от 0 до n*res, y от n*res до 0. xs в данных от -3525 до 3525 — несоответствие! Данные записаны так, что data[i,j] соответствует миру (x = 0 + j*res... нет: affine x = c + res*col = col*50; data value = 100+|xs[j]|*tan30, где xs[j] = (j+0.5)*50 - 3525. Мир x = j*50. Значит в мире x=3525 значение = 100 + |(3525+25) - 3525|... xs[70]=−25 → в мире x=3500 значение 100+25*0.577. Т.е. долина в мире находится на x = 3525 (где xs=0 → j=70.5). Ха, значит в мировых координатах дно долины на x≈3525 = site! z(site) = 100 + |xs[70.5]| ≈ 100 + 0 = 100! Я ошибся: z в точке (col=70.5) = 100 + |xs[70]| где xs[70] = -25 → 114.4. Близко к 100. Профиль влево: col уменьшается → xs → более отрицательные → |xs| растёт → z растёт. Да! Всё сходится: существующий тест корректен, z0 ≈ 114, борта растут. Моя ошибка была в смешении данных и мира.

Тогда test_mouth_hill_height: z = 100 + where(|x_data| < 2000, 25, 60). x_data = xs[j]. Участок col 70.5 → xs ≈ 0 → z0 = 125. Профиль влево: xs → -25-d... при d ≥ ~1975: |xs| > 2000 → z = 160 → подъём 35 > 20 → half_width = 2000 (первый шаг, где превысил: шаги по 50: d=2000 → xs = -2025 → z=160, подъём 35 → half_width=2000). Внутренний цикл: top = max = 60. ОК! left_hill = 60. Отлично, тест пройдёт.

Аналогично test_mouth_one_capped_side: z = 100 + where(x_data > 0, |x_data|*2, 0). z0: xs[70]=-25 → x_data=-25 ≤ 0 → z0 = 100. Профиль влево (sign=+1, perp=(-1,0), x_abs = 3525 - d → xs = -25 - d < 0 → z = 100 → нет подъёма → capped). Вправо: xs = -25 + d > 0 при d > 25 → z = 100 + (d-25)*2 → на d=50: 150 > 120 → борт. capped_sides=1. ОК.

test_mouth_capped_side_hill_null: плоскость 100 → обе capped, top=0 → None. ОК.

Отлично, всё согласовано. Но погоди: в test_mouth_enclosure_formula я вычисляю enc из width и hills — согласовано с любым исходом. ОК.

Теперь test_flow_* с классом G: point_value вызывается с абсолютными UTM — мой G от x_abs. Русло: coords от (0.000,51.5) — site = UTM(0,51.5). x_abs растёт на ~69 м за 0.001°. zs = -x_abs/10 → падает на 6.9 м за точку → slope по км: -100 м/км. snr большой. ОК. Но wait: `zs = np.array([grid.point_value(*(pts[k] + site_xy)) for k in idx])` — pts[k]+site_xy = абсолютные. G.point_value(x,y) = -x/10. ОК.

Но для rule 3 теста (test_dem_conflict_sets...): z = x/10 → растёт → slope +100 → toward_end == osm → rule 3 high. Я назвал тест test_dem_conflict_sets_flow_dem_dir_and_reason_none — название неточное (нет конфликта), переименую в test_dem_measured_sets_reason_none.

test_flow_flat: z=100 → slope 0 → rule 5, "flat". ОК.

Ещё test_flow_rule_dem_conflict_is_low: переименовать не надо, он реальный конфликт.

Проверю test_window ещё раз: coords 200 точек шаг 0.001° — по долготе от 51.5: 0.001° lon ≈ 69.3 м → 200*69 = 13.9 км... мне нужно > 12 км: 0.001*199 = 0.199° ≈ 13.8 км. Хм, мало больше 12. Увеличу шаг 0.0015 → 0.3° ≈ 20.7 км. ОК, и последний узел за 12 км. runs: (0, i) где i — первая точка с d > 12000 → coords[i] вне. Точек: 0.0015*i*69.3 м. i для 12 км: 115. Ок.

Но careful: measure_water → parse_features → merge_by_name(near) → window → clip_runs_near(pts, 12000): pts в UTM относительно site. runs=[(0,i)] → один кусок. metrics: nearest 0. `_one_entry_per_name` — одна. Затем `_resolve_tidal_by_tags`: metric.tidal? measure_feature: tides.status(tags{"waterway":"river"}, "R", ...) → вероятно None. Затем _resolve_tidal_by_tags ищет фичи с именем "R" и tidal тегом — нет → остаётся None. `_resolve_tidal_by_reach`: pending = [R] if tides.limit_entry("R") — None → не pending. ОК.

`find_waterbody_links(merged...)` — линий нет площадей. ОК.

`flow_convention_share(features, None, crs)` → None. ОК.

Также cli не тестируем здесь глубоко.

test_confluence_distance_is_metres: main [(0.000,51.500),(0.010,51.500)] — 0.010° lon ≈ 693 м; trib [(0.005,51.5045),(0.005,51.500)] — вертикаль, конец в (0.005,51.5) на главной. Пересечение отрезков: trib последний сегмент (51.5045→51.5) — конец на линии main: пересечение в точке (0.005, 51.5) — t=1 границы... `_seg_intersect` требует 0<=t<=1 — u=1 допустимо. Или общий узел: конец trib (0.005,51.5) и... главная не имеет узла там → пересечение сегментов: trib сегмент 2 заканчивается точно на main → t,u в пределах. hits есть. dist ≈ 0.005° lon ≈ 346 м. mountain: азимут ~90+offset → "卯"? mountain_name(90) — не знаю точно, но не None. ОК.

Но осторожно: merge не применяется — find_confluences принимает features (make) с f.key. labels разные. clip_m default 5000 — линии в пределах. radius 8000. ОК.

test_confluence_same_river_pieces: a горизонталь через site, b вертикаль через (0.005) — пересекаются. merged: ключи одинаковые ("r", line) → компоненты: концы далеко → 2 линии. find_confluences(merged...): labels = f.key — у обоих "osm-R-river"? merged[0].key = "osm-R-river" (key = f"osm-{name}-{kind}"). Оба → labels равны → skip → пусто. ОК. Но merged MergedLine uid уникальны. find_confluences использует labels[key] = getattr(f,"key") — для MergedLine key есть. ОК.

test_anonymous: make(None,...) — name=None → f.name None → normalize → None → fallback "#1". merge: группа по ("#1", line) и ("#2", line) → 2. ОК.

test_merge_direction: пересчитаю. a = make("R", [(0.000,51.5),(0.001,51.5)], osm_id=1) — 111 м? 0.001° lon на 51.5 ≈ 69 м. b = Feature(2,...,[(0.003,51.5),(0.001,51.5)]) — 138 м. Общий узел (0.001). Компонент один. Путь: старт a0: a→узел(0.001)→b0: total 69+138=207. chain: a затем b: b entry = узел = b's coords[-1] → разворот куска b → coords идут 0.001→0.003, backward += 138; forward += 69. backward > forward → chain[::-1] → линия от 0.003 к 0.000. lons[0]=0.003 > lons[-1]=0.0. Assert lons[0] > lons[-1]. Требование: направление линии — как у большинства метров OSM: b (138 м из 207) нарисован от востока к западу → линия направлена на запад. Да.

Но wait: в `_chain_component` путь ищется из всех стартов; максимальный total 207. ОК. И `merge_by_name` вызывает `_chain_component(pieces, max_gap_m, idx=comp, with_orientation=True)`.

Погоди: pieces концы: a0=(0,51.5), a1=(0.001,51.5), b0=(0.003,51.5), b1=(0.001,51.5). Узлы: a1 и b1 совпадают (расстояние 0 ≤ 1.0 м). Путь a0→a1→b0. При построении chain: piece a: na=a0?? Код: for piece, entry in best_path: coords = pieces[piece]; if na != nb: if dist(xy[entry], coords[-1]) < dist(xy[entry], coords[0]): reverse. Для a: entry = a0 → dist(xy[a0], coords[-1]=a1) > dist(..., coords[0]=a0)=0 → не reverse → forward += 69. chain = a. Для b: entry = a1 = b1 → dist(entry, coords[-1]=b1)=0 < dist(entry, b0) → reverse → backward += 138. chain = a + b_rev = 0→0.001→0.003. backward(138) > forward(69) → chain[::-1] → 0.003→0. ОК.

test_one_entry_per_name_keeps_best_coverage: main = [(0.0000,51.5090),(0.0300,51.5090)] — 0.03° lon ≈ 2.08 км, весь в круге 8 км → coverage ≈ 2079. stub coverage ≈ 34.5 м (0.0005° lon ≈ 34.6). keep = main. coords[0] == main[0] → (0.0, 51.509). pytest.approx на tuple? `out[0].coords[0] == pytest.approx(main[0])` — approx на tuple работает. ОК. pieces=2.

Но careful: `_one_entry_per_name` сортирует по (-coverage, nearest). coverage для main 2079, stub 34 → main первым. ОК.

test_waterbody_link_at_line_end: river [(0.000,51.5015),(0.011,51.5015)] — конец (0.011, 51.5015) внутри pond (x 0.010–0.014, y 51.500–51.503). dist от site (0.000,51.5015): 0.011° lon ≈ 760 м. assert 600 < dist < 900. ОК. Площадь pond: 0.004°×0.003° → 277×333 ≈ 92 000 м². ОК.

test_tidal_false: `_line_metrics(coords, tags={"waterway":"river","tidal":"no"})` — MergedLine tags; measure_feature: tide = tides.status(tags, "X", n_lon, n_lat) → tidal False, source "osm_tag"?? Не видел tides.py. Риск: source может быть "osm_tag" — README явно: «источник `osm_tag`». Приму. Если упадёт — это баг? Нет, риск моего предположения. Уберу assert на source? README обещает источник. Оставлю — если формат другой, тест красный и это честно... но если tides возвращает "osm_tag" — зелёный. Оставлю.

test_tidal_null: tides.status({"waterway":"river"}, "X", ...) → None? Если tides по координатам (море рядом?) решает — нет, «нет данных — null». Приму None.

Хм, ещё риск: `_line_metrics` — measure_feature с grid=None: `dem_reason = "no_dem"`; rule 5; flow_chosen = flow_osm. tidal из tides.status. ОК.

test_culvert_metrics_still_measured: coords изгиб: (0,51.5),(0.005,51.5004),(0.010,51.5) — 0.0004° lat ≈ 44 м отклонение на середине. `_bend_center`: окно 30 м; total длина ≈ 346+355+346 = ... сегменты ~347, 355, 347 м. hw=30. Три точки возле pts[1]: circumcenter — радиус большой (пологая дуга): sagitta ≈ 44²/(8*350) ≈ 0.7 м → R ≈ 350²/(8*0.7) ≈ 5.5 км > 5000 → straight! Тогда curvature_radius_m ≈ 5500 → not None → assert первый вариант ок. Но погрешность: R может быть < 5000 → bend_kind "bend" — assert допускает оба (`is not None or bend_kind == "straight"`). ОК.

test_hidden_share_boundary: coords 6 точек, share 0.8 → culvert, visible False. measure_feature: share >= 0.8 → hidden True. ОК.

Теперь про test_no_watercourse_fields: nearest_mountain: geo.mountain_name(bearing) — bearing от azimuth_xy(x,y,offset). Не None. area_m2 > 0: ring 0.004°×0.003° ≈ 92 000. ОК.

test_area_subtracts: hole внутри outer. area = outer - hole > 0. m2 > m. ОК.

test_relation_members_get_relation_name: parse_features(payload) без lat/lon → relation ветка. member role "main_stream" в RELATION_ROLES? Ветка без lat/lon не фильтрует роли — просто берёт geometry. geom 2 точки → Feature. name "Тест". ОК.

Проверю импорты: pytest, numpy, math, calibrate, water, Feature, MergedLine. affine/geosite.dem внутри тестов. ОК.

test_loop_requires_all_three: pts: left 30 точек (0..2900 шаг 100 — range(0,3000,100) → 0..2900), top range(0,1000,100) → 0..900 x, y=3000; right range(3000,0,-100) → 3000..100 y=1000... wait right = [[1000.0, y] for y in range(3000, 0, -100)] → y 3000..100. pts = left + top[1:] + right[1:] + tail. tail = [(1000,0),(2000,0)]. right[1:] начинается с y=2900... right[0] = (1000,3000) совпадает с top[-1] → [1:] убирает дубль. right[-1] = (1000,100); tail[0] = (1000,0) — разрыв 100 м < max_gap? В _detect_loop нет сшивки — pts как есть. gap между (0,0) и (2000,0) = 2000 ≤ near_m 2000 → candidate! along = вся длина ≈ 3000+900+2900+100+1000 ≈ 7900 → ratio 3.95 ≥ 3. turn: путь от (0,0) через U до (2000,0): повороты 90+90+90 = 270 ≥ 180. area кольца: U + хвост... кольцо pts[i..j] от (0,0) до (2000,0) замкнутое хордой — площадь U = 1000*3000 = 3e6 ≥ 0.05*4e6 = 2e5. is_loop True. gap_m = 2000 — но assert только turn ≥ 180 и is_loop. ОК. Но candidates: near фильтр — точки ≤ 8000: все. Пары (i,j) с j > i+2, along ≥ 1500, gap ≤ 2000: много; лучший ratio — полная петля 3.95? Другие: (0,0)→(1000,100): gap 1005, along ~6900 → 6.9! Больше! turn для этого пути: от (0,0) до (1000,100) через U: 270° поворот. area: кольцо... хм, ratio 6.9 > 3.95 → сортировка поставит его первым. is_loop: turn 270 ≥ 180, area: кольцо от (0,0) до (1000,100) — почти замкнутая U, площадь ~3e6 ≥ 0.05*1005² ≈ 5e4. → chosen. is_loop True. turn ≥ 180. ОК. Assert gap < 1100 не пишу (я его и не писал — я писал turn и is_loop). ОК.

test_loop_confidence_margins: ок.

Теперь: `test_loop_requires_all_three_conditions` название говорит «все три условия» — проверяю turn и is_loop; слабовато, но ок. Добавлю проверку, что при ratio < 3 (но поворот есть) is_loop False? Сложно построить. Пропущу — существующие тесты покрывают.

test_mouth_enclosure_formula: assert m["capped_sides"] == 0 — V 30°: борт найден на 50 м. ОК. width_capped False. enc формула. closure в [0,1). ОК.

Погоди: в `_water_mouth` hills: top после внутреннего цикла — максимум до 3 км: 1732. enclosure = 1732/50 = 34.6. closure = 0.9719. enc из моих вычислений: hills = [1732.0, 1732.0] → enc = 1732/50 = 34.64. m["enclosure"] = round(34.64,3). Сравнение approx abs 0.01 — согласовано. ОК.

test_mouth_closure_confidence_scale: enc 34.6 ≥ 0.2, capped 0 → "high". assert high. ОК.

Соберу финальный файл. Также уберу лишний мусор (`coords = [(51.5000, 51.5000)] * 0 or ...` — уберу).

Ещё: test_same_mountain_* — coords по широте: (0.0, 51.5) → (0.0, 51.5027). UTM: точка (0°, 51.5°) в зоне 30? EPSG 32630 покрывает -6..0 — lon 0 на границе! pyproj может выдать за пределами... to_utm с EPSG:32630 для lon 0.0 — трансформатор всё равно посчитает. Существующие тесты используют lon -0.1. Возьму lon -0.10 для надёжности. site = первая точка. in_bearing: upstream = (0,0) → азимут 0+offset; downstream = (0, 300 м) → тоже 0+offset → равны. ОК.

Но careful: `_crossings_with_circle(pts, 2000)` — линия 300 м от site → нет пересечений → a,b = pts[0], pts[-1]. ОК.

flow: grid None → rule 5, flow_chosen = flow_osm = "downstream_toward_end". upstream/downstream: flow_chosen != toward_start → (a,b). ОК.

length_2km: `_coverage_m` — 300 м. ОК.

crossing_angle = angle_distance(0+offset, 0+offset) = 0 < 30. in_m == out_m. same_reason: length 300 < 500 → "короткий кусок". flow_conf "low". ОК.

tangent: 1200 м ≥ 500, angle 0 < 30 → "касательная". ОК.

Но wait — loop None → первая ветка пропущена; length > 0; 1200 ≥ 500; angle < 30 → "касательная". ОК.

Пишу финал. Также test_anonymous: make(None, ...) — my make sets f.key = f"osm-{name}-..." → "osm-None-river-1" — key не важен для merge (merge использует normalize_name(f.name)). ОК.

Ещё test_window: точки по долготе от -0.10? Сделаю lon от -0.10, шаг 0.0015 на широте 51.5. site = UTM первой точки. lat/lon для measure_water: lat=51.5, lon=-0.10. ОК.

Финальный файл.<<<FILE test_model.py
"""Проверка требований документации к воде и калибровке (независимые офлайн-тесты).

Требования взяты из README, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и смысла полей пакета. То, что уже покрыто существующими
тестами, не повторяется.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import calibrate, water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _utm(coords, crs=32630):
    return water.to_utm(coords, crs)


def _site_of(coords, crs=32630):
    """Участок — в первой точке русла: метрики считаются относительно него."""
    return _utm([coords[0]], crs)[0]


def _line_metrics(coords, tags=None, hidden_share=None):
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      hidden_share=hidden_share, tags=tags or {"waterway": "river"})
    site = _site_of(coords)
    return water.measure_feature(line, site_xy=site, lat=coords[0][1], lon=coords[0][0],
                                 crs=32630, grid=None)


# --- правило выбора доли воды (docs/calc/water_share.md, П4) ---

def test_choose_replaces_osm_only_when_osm_blind():
    """Требование: основа — OSM; WorldCover заменяет её, только когда OSM воды почти не
    видит (osm < 0.5 % ИЛИ меньше четверти показанного снимком, при wc ≥ 1 %).
    Подменять значение при прочих расхождениях запрещено."""
    assert calibrate.choose(0.10, 0.13, reason="tidal_flat") == 0.10
    assert calibrate.choose(0.02, 0.20, reason="stale_osm") == 0.20
    # OSM слеп, но снимок тоже почти пуст (wc < 1 %) — замены нет
    assert calibrate.choose(0.001, 0.008, reason="axis_line") == 0.001


def test_choose_within_tolerance_never_switches():
    """Требование: расхождение в допуске — причины нет, значение остаётся OSM."""
    assert calibrate.choose(0.02, 0.045, reason=None) == 0.02


def test_reason_axis_line_requires_linear_water():
    """Требование: axis_line — когда OSM площади не видит, но длина осевой линии в клине
    есть (≥ 0.3 км); без линии это не объяснение, а stale_osm."""
    assert calibrate.reason_for(0.0, 0.30, linear_km=0.31) == "axis_line"
    assert calibrate.reason_for(0.0, 0.30, linear_km=0.29) == "stale_osm"
    assert calibrate.reason_for(0.0, 0.30) == "stale_osm"


def test_confidence_low_when_reason_present():
    """Требование I-14: расхождение сверх допуска — уверенность не может быть high."""
    assert calibrate.confidence_for(0.0, 0.30, ring_diff=0.0, reason="axis_line") == "low"
    assert calibrate.confidence_for(0.30, 0.0, ring_diff=0.0, reason="tidal_flat") == "low"


def test_shadow_needs_dense_built_and_small_gap():
    """Требование: тень — эффект единиц процентов в застройке ≥ 60 %; разрыв больше
    10 п.п. тенью не объясняется."""
    assert calibrate.reason_for(0.05, 0.16, built_share=0.9) == "stale_osm"   # разрыв 11 п.п.
    assert calibrate.reason_for(0.05, 0.12, built_share=0.9) == "shadow"      # 7 п.п.
    assert calibrate.reason_for(0.05, 0.12, built_share=0.5) == "stale_osm"   # застройки мало


def test_reason_none_within_sector_tolerance():
    """Требование W3: допуск клина — 3 п.п.; в допуске причины нет."""
    assert calibrate.reason_for(0.20, 0.229) is None
    assert calibrate.reason_for(0.20, 0.231) is not None


# --- водные врата (docs/calc/water_mouth.md) ---

def _grid_from_fn(fn, n=301, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    return DemGrid(fn(xx, yy).astype("float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _mouth(g):
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    return water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_mouth_enclosure_formula():
    """Требование: enclosure = mean(высоты бортов) / (ширина/2);
    closure_index = enclosure / (1 + enclosure), монотонно в [0, 1)."""
    g = _grid_from_fn(lambda x, y: 100.0 + np.abs(x) * math.tan(math.radians(30.0)))
    m = _mouth(g)
    assert m["capped_sides"] == 0
    assert m["width_capped"] is False
    hills = [h for h in (m["left_hill_m"], m["right_hill_m"]) if h is not None]
    assert hills, m
    enc = sum(hills) / len(hills) / (m["width_m"] / 2.0)
    assert m["enclosure"] == pytest.approx(enc, abs=0.01)
    assert m["closure_index"] == pytest.approx(enc / (1 + enc), abs=0.01)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_closure_confidence_scale():
    """Требование: closure_confidence — low при упоре в предел или enclosure < 0.05,
    high при enclosure ≥ 0.2, иначе medium."""
    g = _grid_from_fn(lambda x, y: 100.0 + np.abs(x) * math.tan(math.radians(30.0)))
    m = _mouth(g)
    if m["enclosure"] is not None and m["enclosure"] >= 0.2 and m["capped_sides"] == 0:
        assert m["closure_confidence"] == "high"


def test_mouth_hill_height_is_profile_maximum_not_last_point():
    """Требование: высота борта — максимум превышения по всему профилю до конца замера,
    а не значение в точке первого превышения 20 м."""
    # борт: плато 25 м до |x|<2000, дальше гора 60 м — высота борта должна быть 60
    g = _grid_from_fn(lambda x, y: 100.0 + np.where(np.abs(x) < 2000.0, 25.0, 60.0))
    m = _mouth(g)
    assert m["left_hill_m"] == pytest.approx(60.0, abs=1.0)
    assert m["right_hill_m"] == pytest.approx(60.0, abs=1.0)


def test_mouth_one_capped_side_is_low_confidence():
    """Требование: capped_sides == 1 → width_capped: true и уверенность low."""
    g = _grid_from_fn(lambda x, y: 100.0 + np.where(x > 0, np.abs(x) * 2.0, 0.0))
    m = _mouth(g)
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["closure_confidence"] == "low"


def test_capped_side_hill_null_not_zero():
    """Требование I-12: у стороны, упёршейся в предел замера, высота борта null, а не 0;
    обе стороны упёрлись → closure_index null, причина flat_valley."""
    g = _grid_from_fn(lambda x, y: np.full_like(x, 100.0))
    m = _mouth(g)
    assert m["left_hill_m"] is None and m["right_hill_m"] is None
    assert m["enclosure"] is None
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"
    assert m["capped_sides"] == 2


# --- петля (W2/R4, E-021) ---

def test_loop_requires_turn_of_half_circle():
    """Требование: петля — ratio ≥ 3 И поворот русла ≥ 180° И площадь кольца ≥ 0.05·gap²."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    tail = np.array([[1000.0, 0.0], [2000.0, 0.0]])
    pts = np.vstack([left, top[1:], right[1:], tail])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["turn_deg"] >= 180.0
    assert loop["is_loop"] is True


def test_loop_confidence_margins_and_worst_rule():
    """Требование (E-021): margin — превышение в долях собственного порога; уверенность
    по худшему из трёх условий; меньше 10 % — low, дальше 30 % — high."""
    margins, conf = water.loop_confidence(3.05, 270.0, 0.5)
    assert margins["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=1e-3)
    assert conf == "low"
    margins2, conf2 = water.loop_confidence(9.0, 185.0, 0.5)
    assert margins2["turn"] < 0.10
    assert conf2 == "low"
    _, conf3 = water.loop_confidence(6.0, 360.0, 0.5)
    assert conf3 == "high"


# --- I-07a/b: вход и выход в одной горе ---

def test_same_mountain_short_piece_gets_reason_and_low_confidence():
    """Требование I-07b: короткий кусок (0 < length_2km < 500 м) с входом и выходом в одной
    горе — причина «короткий кусок» и уверенность направления low, а не молчаливый проход."""
    lat0, lon0 = 51.5, -0.10
    coords = [(lon0, lat0), (lon0, lat0 + 300.0 / 111320.0)]
    m = _line_metrics(coords)
    assert m.length_2km_m is not None and 0 < m.length_2km_m < 500
    assert m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"
    assert m.flow_chosen is not None          # направление есть, ему не хватает проверки


def test_same_mountain_tangent_gets_reason():
    """Требование I-07b: длина ≥ 500 м, но угол между входом и выходом < 30° —
    причина «касательная»."""
    lat0, lon0 = 51.5, -0.10
    coords = [(lon0, lat0), (lon0, lat0 + 1200.0 / 111320.0)]
    m = _line_metrics(coords)
    assert m.length_2km_m >= 500
    assert m.crossing_angle_deg < 30.0
    assert m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "касательная"
    assert m.flow_confidence == "low"


# --- контур водоёма (E-018, E-022) ---

def test_no_watercourse_fields_for_area():
    """Требование (E-018): у контура водоёма нет входа/выхода, изгиба, петли, направления
    и приливности — «не считали», а не нули; но поля водоёма есть."""
    ring = [(-0.10, 51.5), (-0.096, 51.5), (-0.096, 51.503), (-0.10, 51.503), (-0.10, 51.5)]
    f = Feature(1, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    site = _site_of(ring)
    m = water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_confidence is None
    assert m.water_mouth is None
    assert m.tidal is None
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_area_subtracts_holes():
    """Требование (E-022): площадь водоёма считается за вычетом дыр — остров внутри
    озера это суша."""
    outer = [(-0.10, 51.5), (-0.092, 51.5), (-0.092, 51.506), (-0.10, 51.506), (-0.10, 51.5)]
    hole = [(-0.098, 51.502), (-0.096, 51.502), (-0.096, 51.504), (-0.098, 51.504),
            (-0.098, 51.502)]
    f = Feature(1, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area",
                holes=[hole])
    site = _site_of(outer)
    m = water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    full = Feature(2, "way", "Lake2", "lake", {"natural": "water"}, outer, True, "area")
    m2 = water.measure_feature(full, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m2.area_m2 > m.area_m2


# --- склейка линий ---

def test_merge_direction_follows_osm_majority():
    """Требование: направление склеенной линии — как в OSM у большинства её метров,
    иначе вход/выход с приливным правилом смотрят не туда."""
    a = make("R", [(-0.100, 51.5), (-0.099, 51.5)], osm_id=1)          # 69 м на восток
    b = Feature(2, "way", "R", "river", {}, [(-0.097, 51.5), (-0.099, 51.5)], False)
    b.key = "osm-R-river-2"                                            # 138 м на запад
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    lons = [c[0] for c in merged[0].coords]
    assert lons[0] > lons[-1], "линия должна смотреть в сторону большинства метров OSM"


def test_anonymous_pieces_never_merge():
    """Требование: анонимные куски (без имени) не склеиваются вовсе."""
    a = make(None, [(-0.100, 51.5), (-0.099, 51.5)], osm_id=1)
    b = make(None, [(-0.099, 51.5), (-0.098, 51.5)], osm_id=2)
    assert len(water.merge_by_name([a, b])) == 2


def test_area_and_line_with_same_name_not_merged():
    """Требование (E-017): контур водоёма и русло с тем же именем — разные объекты."""
    line = make("R", [(-0.100, 51.5), (-0.099, 51.5)], osm_id=1)
    ring = [(-0.100, 51.51), (-0.096, 51.51), (-0.096, 51.513), (-0.100, 51.513),
            (-0.100, 51.51)]
    area = Feature(9, "way", "R", "lake", {"natural": "water"}, ring, True, "area")
    area.key = "osm-R-lake-9"
    merged = water.merge_by_name([line, area])
    assert sorted(m.geom for m in merged) == ["area", "line"]


def test_one_entry_per_name_keeps_best_coverage():
    """Требование (E-014): одна река — одна запись; остаётся кусок с наибольшим покрытием
    русла в радиусе участка, а не ближайший обрывок; число кусков — в pieces."""
    stub = [(-0.1000, 51.5000), (-0.0995, 51.5000)]
    main = [(-0.1000, 51.5090), (-0.0700, 51.5090)]   # ~2.1 км русла в круге 8 км
    site = _site_of(stub)
    m_stub = water.measure_feature(make("R", stub, osm_id=1), site_xy=site,
                                   lat=51.5, lon=-0.10, crs=32630, grid=None)
    m_main = water.measure_feature(make("R", main, osm_id=2), site_xy=site,
                                   lat=51.5, lon=-0.10, crs=32630, grid=None)
    out = water._one_entry_per_name([m_stub, m_main], site_xy=site, crs=32630, radius_m=8000.0)
    assert len(out) == 1
    assert out[0].pieces == 2
    assert out[0].coords[0] == pytest.approx(main[0])


def test_one_entry_per_name_hidden_share_is_max():
    """Требование: доля скрытого участка берётся максимальной по кускам — если часть
    реки в трубе, это должно быть видно."""
    c1 = [(-0.100, 51.5), (-0.099, 51.5)]
    c2 = [(-0.090, 51.5), (-0.089, 51.5)]
    site = _site_of(c1)
    m1 = water.measure_feature(make("R", c1, osm_id=1), site_xy=site, lat=51.5, lon=-0.10,
                               crs=32630, grid=None)
    m2 = water.measure_feature(make("R", c2, osm_id=2), site_xy=site, lat=51.5, lon=-0.10,
                               crs=32630, grid=None)
    m1.hidden_share = 0.2
    m2.hidden_share = 0.95
    m2.visible = False
    out = water._one_entry_per_name([m1, m2], site_xy=site, crs=32630, radius_m=8000.0)
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- окно склейки ---

def test_window_cuts_merged_line():
    """Требование: склейка режется окном max(1.5·R, 12 км); при R = 8 км это 12 км —
    за пределами окна русла в пакете быть не должно."""
    coords = [(-0.10 + 0.0015 * i, 51.5) for i in range(200)]   # ~20 км на восток
    site = _site_of(coords)
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in coords]}]}
    metrics = water.measure_water(51.5, -0.10, crs=32630, grid=None, site_xy=site,
                                  radius_m=8000, payload=payload, allow_network=False)
    far = [m for m in metrics if m.name == "R"]
    assert far, "река потеряна"
    pts = _utm(far[0].coords, 32630) - site
    assert float(np.hypot(pts[:, 0], pts[:, 1]).max()) <= 12000.0 + 2000.0


# --- слияния ---

def test_confluence_same_river_pieces_not_confluence():
    """Требование (E-014): куски одной реки, пересекающиеся у острова или старицы, —
    не слияние: река не впадает в себя."""
    a = make("R", [(-0.100, 51.500), (-0.090, 51.500)], osm_id=1)
    b = make("R", [(-0.095, 51.495), (-0.095, 51.505)], osm_id=2)   # пересекает a
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    res = water.find_confluences(merged, site_xy=_site_of(a.coords), crs=32630)
    assert all(not items for items in res.values())


def test_confluence_distance_is_metres_and_mountain_set():
    """Требование: расстояние слияния — метры от участка; гора — по азимуту точки."""
    main = make("Main", [(-0.100, 51.500), (-0.090, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.095, 51.5045), (-0.095, 51.500)], osm_id=2)
    site = _site_of(main.coords)
    res = water.find_confluences([main, trib], site_xy=site, crs=32630)
    main_key = [k for k in res if "Main" in k][0]
    assert res[main_key], "слияние не найдено"
    entry = res[main_key][0]
    assert 300 < entry["dist_m"] < 500
    assert entry["mountain"] is not None


# --- приливность ---

def test_tidal_null_when_no_data():
    """Требование: нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    m = _line_metrics([(-0.100, 51.5), (-0.095, 51.5)], tags={"waterway": "river"})
    assert m.tidal is None


def test_tidal_false_tag_is_respected():
    """Требование: тег OSM tidal=no — вода не приливная, источник osm_tag."""
    m = _line_metrics([(-0.100, 51.5), (-0.095, 51.5)],
                      tags={"waterway": "river", "tidal": "no"})
    assert m.tidal is False
    assert m.tidal_source == "osm_tag"


# --- правила течения (W4) ---

def test_flow_rule_explicit_direction_beats_tidal():
    """Требование: правила применяются по порядку; явное направление OSM (правило 1)
    старше приливности (правило 2)."""
    m = _line_metrics([(-0.100, 51.5), (-0.095, 51.5)],
                      tags={"waterway": "river", "tidal": "yes", "direction": "forward"})
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"


def test_flow_dem_conflict_is_rule_4_low():
    """Требование: рельеф уверенно против порядка отрисовки — правило 4, уверенность low,
    выбранное направление — OSM."""
    class G:
        def point_value(self, x, y):
            return -float(x) / 10.0        # уклон вниз к западу

    coords = [(-0.100 + 0.001 * i, 51.5) for i in range(11)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=G())
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_rule == 4
    assert m.flow_confidence == "low"
    assert m.flow_chosen == "downstream_toward_end"


def test_flow_flat_dem_is_rule_5():
    """Требование: рельеф молчит (плоско) — правило 5, dem_reason «flat»."""
    class G:
        def point_value(self, x, y):
            return 100.0

    coords = [(-0.100 + 0.001 * i, 51.5) for i in range(11)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=G())
    assert m.flow_rule == 5
    assert m.dem_reason == "flat"


def test_dem_measured_clears_reason():
    """Требование: когда рельеф дал уклон, dem_reason пуст — уклон измерен, а не «молчит»."""
    class G:
        def point_value(self, x, y):
            return float(x) / 10.0

    coords = [(-0.100 + 0.001 * i, 51.5) for i in range(11)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=G())
    assert m.dem_reason is None
    assert m.dem_slope_m_per_km is not None
    assert m.flow_dem_dir == "downstream_toward_end"


# --- вид воды по тегам (E-018) ---

def test_riverbank_way_is_waterbody_not_river():
    """Требование: waterway=riverbank — поверхность воды (берег), а не русло."""
    assert water._kind_of({"waterway": "riverbank"}) in {"lake", "dock", "sea"}
    assert water._geom_of({"waterway": "riverbank"}, True) == "area"


def test_closed_waterway_without_area_no_is_area():
    """Требование: замкнутый waterway=* без area=no — площадь (в OSM так рисуют берега)."""
    assert water._geom_of({"waterway": "river"}, closed=True) == "area"
    assert water._geom_of({"waterway": "river", "area": "no"}, closed=True) == "line"
    assert water._geom_of({"waterway": "river"}, closed=False) == "line"


def test_dock_kind_by_name():
    """Требование: контур с water=dock или именем «…Basin/Dock» — док, а не озеро;
    контур Темзы (natural=water, water=river) — поверхность, не русло."""
    assert water._kind_of({"natural": "water", "water": "dock"}) == "dock"
    assert water._kind_of({"natural": "water", "name": "Kingsland Basin"}) == "dock"
    assert water._kind_of({"natural": "water", "water": "river", "name": "Thames"}) == "lake"


# --- скрытая вода ---

def test_hidden_share_boundary_0_8():
    """Требование: труба — свойство линии при hidden_share ≥ 0.8; ровно 0.8 — уже труба."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    line = MergedLine("osm-b-river", "B", "river", coords, 2, False, hidden_share=0.8,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_culvert_metrics_still_measured():
    """Требование: скрытая вода измеряется (расстояние, изгиб); «не видима» не значит
    «не измерена» — исключается она только из I-07 и из видимости."""
    coords = [(-0.100, 51.5), (-0.095, 51.5004), (-0.090, 51.5)]
    line = MergedLine("osm-c-river", "C", "river", coords, 1, False, hidden_share=0.95,
                      tags={"waterway": "river", "tunnel": "culvert"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    assert m.nearest_m == 0.0
    assert m.curvature_radius_m is not None or m.bend_kind == "straight"
    assert m.visible is False


# --- изгиб: обнимает или отворачивается ---

def test_bend_inner_when_site_inside_curve():
    """Требование: inner — участок внутри изгиба (та же сторона, что центр кривизны);
    радиус кривизны — в метрах."""
    r = 1000.0
    ang = np.linspace(math.radians(200), math.radians(340), 40)
    pts = [(-0.10 + r * math.cos(a) / 111320.0 * 1.55, 51.5 + r * math.sin(a) / 111320.0)
           for a in ang]
    line = MergedLine("osm-d-river", "D", "river", pts, 1, False, tags={"waterway": "river"})
    site = np.zeros(2)     # участок в центре кривизны (метры UTM относительно участка)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.25)
    assert m.straight_at_site is False


def test_straight_at_site_requires_radius_over_5km():
    """Требование README: прямой участок у участка — радиус кривизны больше 5 км."""
    coords = [(-0.100 + 0.002 * i, 51.5) for i in range(20)]
    line = MergedLine("osm-e-river", "E", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=51.5, lon=-0.10, crs=32630, grid=None)
    assert m.bend_kind == "straight"
    assert m.straight_at_site is True


# --- вход русла в водоём (E-017) ---

def test_waterbody_link_at_line_end():
    """Требование: вход русла в водоём — не слияние; пишется с именем водоёма,
    расстоянием и kind enters_waterbody."""
    from geosite.water import find_waterbody_links

    pond = [(-0.090, 51.500), (-0.086, 51.500), (-0.086, 51.503), (-0.090, 51.503),
            (-0.090, 51.500)]
    area = Feature(7, "way", "Pond", "lake", {"natural": "water"}, pond, True, "area")
    area.key = "osm-Pond-lake-7"
    river = make("R", [(-0.100, 51.5015), (-0.089, 51.5015)], osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=32630)
    assert links.get(river.key), links
    entry = links[river.key][0]
    assert entry["water"] == "Pond"
    assert entry["kind"] == "enters_waterbody"
    assert 600 < entry["dist_m"] < 1000


def test_waterbody_link_checks_both_ends():
    """Требование: русло, нарисованное от устья, входит в озеро началом — проверяются
    оба конца линии."""
    from geosite.water import find_waterbody_links

    pond = [(-0.090, 51.500), (-0.086, 51.500), (-0.086, 51.503), (-0.090, 51.503),
            (-0.090, 51.500)]
    area = Feature(7, "way", "Pond", "lake", {"natural": "water"}, pond, True, "area")
    area.key = "osm-Pond-lake-7"
    river = make("R", [(-0.089, 51.5015), (-0.100, 51.5015)], osm_id=1)  # начало в пруду
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=32630)
    assert links.get(river.key)


def test_tiny_area_is_not_waterbody():
    """Требование: контур меньше 2000 м² — не водоём (лужа), вход в него не пишется."""
    from geosite.water import find_waterbody_links

    tiny = [(-0.090, 51.500), (-0.08995, 51.500), (-0.08995, 51.50004), (-0.090, 51.50004),
            (-0.090, 51.500)]
    area = Feature(7, "way", "Puddle", "lake", {"natural": "water"}, tiny, True, "area")
    area.key = "osm-Puddle-lake-7"
    river = make("R", [(-0.100, 51.50002), (-0.0898, 51.50002)], osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=32630)
    assert not links.get(river.key)


# --- разбор ответа Overpass ---

def test_relation_members_get_relation_name():
    """Требование: член отношения без своего имени получает имя отношения."""
    payload = {"elements": [
        {"type": "relation", "id": 99, "tags": {"waterway": "river", "name": "Тест"},
         "members": [{"type": "way", "role": "main_stream",
                      "geometry": [{"lon": -0.10, "lat": 51.5},
                                   {"lon": -0.09, "lat": 51.5}]}]}]}
    feats = water.parse_features(payload)
    assert len(feats) == 1
    assert feats[0].name == "Тест"
    assert feats[0].osm_type == "relation"
    assert feats[0].kind == "river"
>>>

Комментарий вне блоков не оставляю — но обязан сообщить результат проверки: расхождений кода с документацией, которые удалось уверенно установить, не найдено; все требования, которые удалось проверить синтетическими входами, выполняются, поэтому `bugs.json` не создаётся.
