<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 120891, "completion_tokens": 13153, "total_tokens": 134044, "prompt_tokens_details": {"cached_tokens": 110880}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01140455, "allowance": 0.01140455, "tokens": {"input": 10011, "output": 13153, "reasoning": 4096, "cache_read": 110880, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к воде и калибровке (независимые офлайн-тесты).

Требования взяты из README, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и смысла полей пакета. То, что уже покрыто существующими
тестами, не повторяется.

Геометрические входы строятся в UTM-метрах относительно участка и переводятся в
градусы обратной проекцией — так форма линии в метриках совпадает с задуманной.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import calibrate, water
from geosite.water import Feature, MergedLine

LON0 = -0.10
LAT0 = 51.5
CRS = 32630
M_PER_DEG_LAT = 111320.0


def _deg_from_xy(points_xy_rel: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Точки в метрах UTM относительно участка → градусы (lon, lat)."""
    from pyproj import Transformer

    site = _utm([(LON0, LAT0)])[0]
    tr = Transformer.from_crs(water.geo.crs_str(CRS), "EPSG:4326", always_xy=True)
    out = []
    for x, y in points_xy_rel:
        lon, lat = tr.transform(float(site[0] + x), float(site[1] + y))
        out.append((float(lon), float(lat)))
    return out


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _utm(coords, crs=CRS):
    return water.to_utm(coords, crs)


def _site_of(coords, crs=CRS):
    """Участок — в первой точке русла: метрики считаются относительно него."""
    return _utm([coords[0]], crs)[0]


def _line_metrics(coords, tags=None, hidden_share=None):
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      hidden_share=hidden_share, tags=tags or {"waterway": "river"})
    site = _site_of(coords)
    return water.measure_feature(line, site_xy=site, lat=coords[0][1], lon=coords[0][0],
                                 crs=CRS, grid=None)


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
    а не значение в точке первого превышения 20 м.

    Рельеф: плато 25 м до |x| < 800, дальше гора 60 м. Вода на уровне плато (25 м над
    дном), борт — край плато; если брать высоту в точке первого превышения порога,
    получится ~35 м, а максимум по профилю — 60 м.
    """
    g = _grid_from_fn(lambda x, y: 100.0 + np.where(np.abs(x) < 800.0, 25.0, 60.0))
    m = _mouth(g)
    assert m["capped_sides"] == 0
    assert m["left_hill_m"] == pytest.approx(60.0, abs=3.0)
    assert m["right_hill_m"] == pytest.approx(60.0, abs=3.0)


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
    coords = _deg_from_xy([(0.0, 0.0), (0.0, 300.0)])
    m = _line_metrics(coords)
    assert m.length_2km_m is not None and 0 < m.length_2km_m < 500
    assert m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"
    assert m.flow_chosen is not None          # направление есть, ему не хватает проверки


def test_same_mountain_tangent_gets_reason():
    """Требование I-07b: длина ≥ 500 м, но угол между входом и выходом < 30° —
    причина «касательная»."""
    coords = _deg_from_xy([(0.0, 0.0), (0.0, 1200.0)])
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
    ring = _deg_from_xy([(0, 0), (400, 0), (400, 300), (0, 300), (0, 0)])
    f = Feature(1, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    site = _site_of(ring)
    m = water.measure_feature(f, site_xy=site, lat=ring[0][1], lon=ring[0][0],
                              crs=CRS, grid=None)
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
    outer = _deg_from_xy([(0, 0), (800, 0), (800, 600), (0, 600), (0, 0)])
    hole = _deg_from_xy([(200, 200), (400, 200), (400, 400), (200, 400), (200, 200)])
    f = Feature(1, "way", "Lake", "lake", {"natural": "water"}, outer, True, "area",
                holes=[hole])
    site = _site_of(outer)
    m = water.measure_feature(f, site_xy=site, lat=outer[0][1], lon=outer[0][0],
                              crs=CRS, grid=None)
    full = Feature(2, "way", "Lake2", "lake", {"natural": "water"}, outer, True, "area")
    m2 = water.measure_feature(full, site_xy=site, lat=outer[0][1], lon=outer[0][0],
                               crs=CRS, grid=None)
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m2.area_m2 > m.area_m2


# --- склейка линий ---

def test_merge_direction_follows_osm_majority():
    """Требование: направление склеенной линии — как в OSM у большинства её метров,
    иначе вход/выход с приливным правилом смотрят не туда."""
    a = make("R", _deg_from_xy([(0.0, 0.0), (69.0, 0.0)]), osm_id=1)      # 69 м на восток
    b = Feature(2, "way", "R", "river", {},
                _deg_from_xy([(207.0, 0.0), (69.0, 0.0)]), False)        # 138 м на запад
    b.key = "osm-R-river-2"
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    # направление линии — по OSM большинства метров (кусок b нарисован к западу):
    # в UTM-координатах относительно участка линия начинается восточнее, чем кончается
    pts = _utm(merged[0].coords, CRS) - _site_of(merged[0].coords)
    assert pts[0][0] > pts[-1][0], "линия должна смотреть в сторону большинства метров OSM"


def test_anonymous_pieces_never_merge():
    """Требование: анонимные куски (без имени) не склеиваются вовсе."""
    a = make(None, _deg_from_xy([(0.0, 0.0), (69.0, 0.0)]), osm_id=1)
    b = make(None, _deg_from_xy([(69.0, 0.0), (138.0, 0.0)]), osm_id=2)
    assert len(water.merge_by_name([a, b])) == 2


def test_area_and_line_with_same_name_not_merged():
    """Требование (E-017): контур водоёма и русло с тем же именем — разные объекты."""
    line = make("R", _deg_from_xy([(0.0, 0.0), (69.0, 0.0)]), osm_id=1)
    ring = _deg_from_xy([(0, 1000), (400, 1000), (400, 1300), (0, 1300), (0, 1000)])
    area = Feature(9, "way", "R", "lake", {"natural": "water"}, ring, True, "area")
    area.key = "osm-R-lake-9"
    merged = water.merge_by_name([line, area])
    assert sorted(m.geom for m in merged) == ["area", "line"]


def test_one_entry_per_name_keeps_best_coverage():
    """Требование (E-014): одна река — одна запись; остаётся кусок с наибольшим покрытием
    русла в радиусе участка, а не ближайший обрывок; число кусков — в pieces."""
    stub = _deg_from_xy([(0.0, 0.0), (34.0, 0.0)])
    main = _deg_from_xy([(0.0, 1000.0), (2100.0, 1000.0)])   # ~2.1 км в круге 8 км
    site = _site_of(stub)
    m_stub = water.measure_feature(make("R", stub, osm_id=1), site_xy=site,
                                   lat=stub[0][1], lon=stub[0][0], crs=CRS, grid=None)
    m_main = water.measure_feature(make("R", main, osm_id=2), site_xy=site,
                                   lat=stub[0][1], lon=stub[0][0], crs=CRS, grid=None)
    out = water._one_entry_per_name([m_stub, m_main], site_xy=site, crs=CRS, radius_m=8000.0)
    assert len(out) == 1
    assert out[0].pieces == 2
    assert out[0].coords[0] == pytest.approx(main[0])


def test_one_entry_per_name_hidden_share_is_max():
    """Требование: доля скрытого участка берётся максимальной по кускам — если часть
    реки в трубе, это должно быть видно."""
    c1 = _deg_from_xy([(0.0, 0.0), (69.0, 0.0)])
    c2 = _deg_from_xy([(1000.0, 0.0), (1069.0, 0.0)])
    site = _site_of(c1)
    m1 = water.measure_feature(make("R", c1, osm_id=1), site_xy=site,
                               lat=c1[0][1], lon=c1[0][0], crs=CRS, grid=None)
    m2 = water.measure_feature(make("R", c2, osm_id=2), site_xy=site,
                               lat=c1[0][1], lon=c1[0][0], crs=CRS, grid=None)
    m1.hidden_share = 0.2
    m2.hidden_share = 0.95
    m2.visible = False
    out = water._one_entry_per_name([m1, m2], site_xy=site, crs=CRS, radius_m=8000.0)
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- окно склейки ---

def test_window_cuts_merged_line():
    """Требование: склейка режется окном max(1.5·R, 12 км); при R = 8 км это 12 км —
    за пределами окна русла в пакете быть не должно."""
    coords = _deg_from_xy([(70.0 * i, 0.0) for i in range(300)])   # ~21 км на восток
    site = _site_of(coords)
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in coords]}]}
    metrics = water.measure_water(LAT0, LON0, crs=CRS, grid=None, site_xy=site,
                                  radius_m=8000, payload=payload, allow_network=False)
    far = [m for m in metrics if m.name == "R"]
    assert far, "река потеряна"
    pts = _utm(far[0].coords, CRS) - site
    assert float(np.hypot(pts[:, 0], pts[:, 1]).max()) <= 12000.0 + 2000.0


# --- слияния ---

def test_confluence_same_river_pieces_not_confluence():
    """Требование (E-014): куски одной реки, пересекающиеся у острова или старицы, —
    не слияние: река не впадает в себя."""
    a = make("R", _deg_from_xy([(0.0, 0.0), (700.0, 0.0)]), osm_id=1)
    b = make("R", _deg_from_xy([(350.0, -350.0), (350.0, 350.0)]), osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    res = water.find_confluences(merged, site_xy=_site_of(a.coords), crs=CRS)
    assert all(not items for items in res.values())


def test_confluence_distance_is_metres_and_mountain_set():
    """Требование: расстояние слияния — метры от участка; гора — по азимуту точки."""
    main = make("Main", _deg_from_xy([(0.0, 0.0), (700.0, 0.0)]), osm_id=1)
    trib = make("Trib", _deg_from_xy([(350.0, 320.0), (350.0, 0.0)]), osm_id=2)
    site = _site_of(main.coords)
    res = water.find_confluences([main, trib], site_xy=site, crs=CRS)
    main_key = [k for k in res if "Main" in k][0]
    assert res[main_key], "слияние не найдено"
    entry = res[main_key][0]
    assert 300 < entry["dist_m"] < 400
    assert entry["mountain"] is not None


# --- приливность ---

def test_tidal_null_when_no_data():
    """Требование: нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    m = _line_metrics(_deg_from_xy([(0.0, 0.0), (350.0, 0.0)]), tags={"waterway": "river"})
    assert m.tidal is None


def test_tidal_false_tag_is_respected():
    """Требование: тег OSM tidal=no — вода не приливная, источник osm_tag."""
    m = _line_metrics(_deg_from_xy([(0.0, 0.0), (350.0, 0.0)]),
                      tags={"waterway": "river", "tidal": "no"})
    assert m.tidal is False
    assert m.tidal_source == "osm_tag"


# --- правила течения (W4) ---

def test_flow_rule_explicit_direction_beats_tidal():
    """Требование: правила применяются по порядку; явное направление OSM (правило 1)
    старше приливности (правило 2)."""
    m = _line_metrics(_deg_from_xy([(0.0, 0.0), (350.0, 0.0)]),
                      tags={"waterway": "river", "tidal": "yes", "direction": "forward"})
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"


def test_flow_dem_conflict_is_rule_4_low():
    """Требование: рельеф уверенно против порядка отрисовки — правило 4, уверенность low,
    выбранное направление — OSM.

    Линия длиннее 4 км, чтобы окно регрессии ±2 км дало достаточно точек, а уклон
    (100 м/км на протяжении 4 км) даёт snr сильно выше порога 3.
    """
    class G:
        def point_value(self, x, y):
            return -float(x) / 10.0        # уклон вниз к западу

    coords = _deg_from_xy([(70.0 * i, 0.0) for i in range(60)])     # ~4.2 км
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=G())
    assert m.dem_reason is None
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km < 0
    assert m.dem_slope_snr is not None and m.dem_slope_snr >= 3.0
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

    coords = _deg_from_xy([(70.0 * i, 0.0) for i in range(60)])
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=G())
    assert m.flow_rule == 5
    assert m.dem_reason == "flat"


def test_dem_measured_clears_reason():
    """Требование: когда рельеф дал уклон, dem_reason пуст — уклон измерен, а не «молчит»."""
    class G:
        def point_value(self, x, y):
            return float(x) / 10.0

    coords = _deg_from_xy([(70.0 * i, 0.0) for i in range(60)])
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=G())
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
    coords = _deg_from_xy([(70.0 * i, 30.0) for i in range(6)])
    line = MergedLine("osm-b-river", "B", "river", coords, 2, False, hidden_share=0.8,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_culvert_metrics_still_measured():
    """Требование: скрытая вода измеряется (расстояние, изгиб); «не видима» не значит
    «не измерена» — исключается она только из I-07 и из видимости."""
    coords = _deg_from_xy([(0.0, 0.0), (350.0, 30.0), (700.0, 0.0)])
    line = MergedLine("osm-c-river", "C", "river", coords, 1, False, hidden_share=0.95,
                      tags={"waterway": "river", "tunnel": "culvert"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=None)
    assert m.nearest_m == 0.0
    assert m.curvature_radius_m is not None or m.bend_kind == "straight"
    assert m.visible is False


# --- изгиб: обнимает или отворачивается ---

def test_bend_inner_when_site_inside_curve():
    """Требование: inner — участок внутри изгиба (та же сторона, что центр кривизны);
    радиус кривизны — в метрах.

    Дуга строится в UTM-метрах (радиус 1000 м вокруг участка) и переводится в градусы,
    чтобы форма в метриках была именно окружностью. Участок — в центре кривизны.
    """
    r = 1000.0
    ang = np.linspace(math.radians(200), math.radians(340), 41)
    pts = _deg_from_xy([(r * math.cos(a), r * math.sin(a)) for a in ang])
    line = MergedLine("osm-d-river", "D", "river", pts, 1, False, tags={"waterway": "river"})
    site = _utm([(LON0, LAT0)], CRS)[0]
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=None)
    assert m.nearest_m == pytest.approx(1000.0, rel=0.05)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.35)
    assert m.straight_at_site is False


def test_straight_at_site_requires_radius_over_5km():
    """Требование README: прямой участок у участка — радиус кривизны больше 5 км."""
    coords = _deg_from_xy([(140.0 * i, 0.0) for i in range(20)])
    line = MergedLine("osm-e-river", "E", "river", coords, 1, False,
                      tags={"waterway": "river"})
    site = _site_of(coords)
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, crs=CRS, grid=None)
    assert m.bend_kind == "straight"
    assert m.straight_at_site is True


# --- вход русла в водоём (E-017) ---

def test_waterbody_link_at_line_end():
    """Требование: вход русла в водоём — не слияние; пишется с именем водоёма,
    расстоянием и kind enters_waterbody.

    Конец русла заведён строго внутрь контура (не на границу): `Polygon.contains`
    границу не считает содержащей.
    """
    from geosite.water import find_waterbody_links

    pond = _deg_from_xy([(700.0, 0.0), (1000.0, 0.0), (1000.0, 300.0), (700.0, 300.0),
                         (700.0, 0.0)])
    area = Feature(7, "way", "Pond", "lake", {"natural": "water"}, pond, True, "area")
    area.key = "osm-Pond-lake-7"
    river = make("R", _deg_from_xy([(0.0, 150.0), (760.0, 150.0)]), osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=CRS)
    assert links.get(river.key), links
    entry = links[river.key][0]
    assert entry["water"] == "Pond"
    assert entry["kind"] == "enters_waterbody"
    assert 700 < entry["dist_m"] < 820


def test_waterbody_link_checks_both_ends():
    """Требование: русло, нарисованное от устья, входит в озеро началом — проверяются
    оба конца линии."""
    from geosite.water import find_waterbody_links

    pond = _deg_from_xy([(700.0, 0.0), (1000.0, 0.0), (1000.0, 300.0), (700.0, 300.0),
                         (700.0, 0.0)])
    area = Feature(7, "way", "Pond", "lake", {"natural": "water"}, pond, True, "area")
    area.key = "osm-Pond-lake-7"
    river = make("R", _deg_from_xy([(760.0, 150.0), (0.0, 150.0)]), osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=CRS)
    assert links.get(river.key)


def test_tiny_area_is_not_waterbody():
    """Требование: контур меньше 2000 м² — не водоём (лужа), вход в него не пишется."""
    from geosite.water import find_waterbody_links

    tiny = _deg_from_xy([(700.0, 0.0), (705.0, 0.0), (705.0, 3.0), (700.0, 3.0),
                         (700.0, 0.0)])
    area = Feature(7, "way", "Puddle", "lake", {"natural": "water"}, tiny, True, "area")
    area.key = "osm-Puddle-lake-7"
    river = make("R", _deg_from_xy([(0.0, 1.5), (702.0, 1.5)]), osm_id=1)
    river.key = "osm-R-river-1"
    site = _site_of(river.coords)
    links = find_waterbody_links([river, area], site_xy=site, crs=CRS)
    assert not links.get(river.key)


# --- разбор ответа Overpass ---

def test_relation_members_get_relation_name():
    """Требование: член отношения без своего имени получает имя отношения."""
    payload = {"elements": [
        {"type": "relation", "id": 99, "tags": {"waterway": "river", "name": "Тест"},
         "members": [{"type": "way", "role": "main_stream",
                      "geometry": [{"lon": LON0, "lat": LAT0},
                                   {"lon": LON0 + 0.01, "lat": LAT0}]}]}]}
    feats = water.parse_features(payload)
    assert len(feats) == 1
    assert feats[0].name == "Тест"
    assert feats[0].osm_type == "relation"
    assert feats[0].kind == "river"
>>>

<<<FILE bugs.json
{}
>>>
