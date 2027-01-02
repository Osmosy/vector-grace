<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 65407, "completion_tokens": 11207, "total_tokens": 76614, "prompt_tokens_details": {"cached_tokens": 58240}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00842575, "allowance": 0.00842575, "tokens": {"input": 7167, "output": 11207, "reasoning": 4096, "cache_read": 58240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации (README, docs/calc/*.md) для модуля воды.

Требования берутся из текста документации, а не из кода. Тесты офлайн: входы
строятся синтетически (ломаные в метрах, синтетические DemGrid), сеть не трогается.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _line(name, coords_m, kind="river", tags=None, osm_id=1, epsg=32630):
    """Ломаная в метрах (абсолютные UTM-координаты) → MergedLine в градусах.

    measure_feature работает со склеенными линиями (MergedLine), как в реальном
    конвейере measure_water: у линии есть hidden_share, теги и геометрия.
    """
    from pyproj import Transformer
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform([p[0] + 500000.0 for p in coords_m],
                               [p[1] + 5000000.0 for p in coords_m])
    line = MergedLine(key=f"osm-{name}-{kind}", name=name, kind=kind,
                      coords=list(zip(lons, lats)), ways=1, hidden=False,
                      hidden_share=0.0, tags=dict(tags or {}), geom="line")
    return line, float(lats[0]), float(lons[0])


def _measure(line, site_xy, lat, lon, epsg=32630, grid=None):
    return water.measure_feature(line, site_xy=site_xy, lat=lat, lon=lon,
                                 epsg=epsg, grid=grid)


def _grid_valley(plateau_m: float = 30.0, rise_at_m: float = 500.0,
                 n: int = 161, res: float = 50.0):
    """Долина: от руса линейный подъём до plateau_m на расстоянии rise_at_m, дальше плато."""
    from affine import Affine
    from geosite.dem import DemGrid

    half = n * res / 2.0
    xs = (np.arange(n) + 0.5) * res - half
    yy = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, yy)
    d = np.abs(xx)
    z = np.minimum(d, rise_at_m) / rise_at_m * plateau_m
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res), half


# --- водные врата (docs/calc/water_mouth.md) ---

def test_mouth_confidence_medium_in_0_05_0_2_band():
    """docs/calc/water_mouth.md: closure_confidence — high при enclosure ≥ 0.2,
    low при enclosure < 0.05 или упоре в предел, иначе medium. Оба борта найдены,
    enclosure в средней полосе — уверенность обязана быть medium."""
    g, half = _grid_valley(plateau_m=30.0, rise_at_m=500.0)   # enclosure = 0.06
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    assert m["capped_sides"] == 0
    assert m["closure_index"] is not None
    assert 0.05 <= m["enclosure"] < 0.2, m["enclosure"]
    assert m["closure_confidence"] == "medium", m


def test_mouth_confidence_high_when_enclosure_ge_0_2():
    """docs/calc/water_mouth.md: enclosure ≥ 0.2 без упора — уверенность high."""
    g, half = _grid_valley(plateau_m=200.0, rise_at_m=500.0)  # enclosure = 0.4
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    assert m["capped_sides"] == 0
    assert m["enclosure"] >= 0.2
    assert m["closure_confidence"] == "high", m


def test_mouth_hill_is_max_over_profile_not_last_point():
    """docs/calc/water_mouth.md п.3: высота борта — максимум превышения по всему
    профилю до конца замера, а не значение в последней точке."""
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 161
    half = n * res / 2.0
    xs = (np.arange(n) + 0.5) * res - half
    yy = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, yy)
    d = np.abs(xx)
    z = np.where(d < 500.0, d / 500.0 * 25.0, 25.0)
    z = np.where(d >= 2000.0, 120.0, z)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    assert m["left_hill_m"] == pytest.approx(120.0, abs=1.0), m["left_hill_m"]
    assert m["right_hill_m"] == pytest.approx(120.0, abs=1.0), m["right_hill_m"]


def test_mouth_width_is_distance_to_20m_rise():
    """docs/calc/water_mouth.md п.2: ширина долины — расстояние до подъёма борта
    на 20 м (профиль шагом 50 м), а не до конца замера и не до максимума."""
    g, half = _grid_valley(plateau_m=30.0, rise_at_m=500.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    # 20 м достигается на 333 м; первый шаг профиля выше порога — 350 м, ширина 700
    assert m["width_m"] == pytest.approx(700.0, abs=1.0), m["width_m"]
    assert m["width_capped"] is False


def test_loop_confidence_margins_formula():
    """water.loop_confidence (E-021): margin — превышение в долях порога, 0.0 ровно
    на пороге; уверенность по худшему из трёх: <10 % low, <30 % medium, дальше high."""
    margins, conf = water.loop_confidence(ratio=3.35, turn_deg=198.0, area_k=0.06)
    assert margins["ratio"] == pytest.approx(3.35 / 3.0 - 1.0, abs=0.005)
    assert margins["turn"] == pytest.approx(0.1, abs=0.005)
    assert margins["area"] == pytest.approx(0.2, abs=0.005)
    assert conf == "medium"

    _, conf_low = water.loop_confidence(ratio=3.05, turn_deg=181.0, area_k=0.051)
    assert conf_low == "low"
    _, conf_high = water.loop_confidence(ratio=6.0, turn_deg=270.0, area_k=0.2)
    assert conf_high == "high"


def test_detect_loop_reports_confidence_and_margins():
    """README/loop_confidence (E-021): у петли пишутся превышения порогов и
    уверенность — иначе петля Темзы выглядела так же твёрдо, как излучина с запасом."""
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None and loop["is_loop"] is True
    assert "margin" in loop and "confidence" in loop
    assert loop["confidence"] in {"low", "medium", "high"}
    assert loop["margin"]["ratio"] == pytest.approx(loop["ratio"] / 3.0 - 1.0, abs=0.01)


def test_loop_requires_ratio_not_only_turn_and_area():
    """README/правило R4: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180°
    и площадью кольца ≥ 0.05·gap². Дуга-полуокружность поворачивается ровно на 180°
    и охватывает площадь, но русло не возвращается к себе (ratio ≈ 1.6) — это не петля."""
    ang = np.linspace(-np.pi / 2, np.pi / 2, 120)
    pts = np.column_stack([1000.0 * np.cos(ang) + 1000.0, 1000.0 * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None, "изгиб с ratio ≥ 1.5 должен вернуться как изгиб"
    assert loop["is_loop"] is False, loop
    assert loop["ratio"] < 3.0, loop


def test_site_position_inside_loop():
    """README: положение участка относительно петли — отдельное поле site_position,
    петля не зависит от участка."""
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200.0 * np.cos(ang), 1200.0 * np.sin(ang)])
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))     # участок в центре кольца
    assert inside is not None and inside["is_loop"] is True
    assert inside["site_position"] == "inside"


# --- I-07b (docs/calc/invariants.md) ---

def test_same_mountain_outside_2km_circle_fields_not_written():
    """docs/calc/invariants.md I-07b (7.4.0): причина «вне круга выборки»
    (length_2km_m = 0, русла в круге 2 км нет вовсе) — in_mountain/out_mountain
    не пишутся, пара 來水/去水 не измерена.

    Русло проходит в ~3 км восточнее участка (внутри 8 км, вне 2 км), идёт с юга
    на север: концы дают разные горы, поэтому код обходит ветку обнуления — а поля
    всё равно не должны писаться, потому что вход/выход не измерены.
    """
    line, lat, lon = _line("R", [(3000.0, y) for y in np.arange(-6000.0, 6001.0, 100.0)],
                           tags={"waterway": "river", "direction": "forward"}, osm_id=7)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m is not None
    assert m.length_2km_m == 0.0
    assert m.in_mountain is None, m.in_mountain
    assert m.out_mountain is None, m.out_mountain
    assert m.same_mountain_reason == "вне круга выборки"


def test_same_mountain_loop_keeps_flow_confidence_per_doc():
    """docs/calc/invariants.md I-07b: уверенность flow понижается до low только для
    причин «короткий кусок» и «касательная». Петля — вода возвращается к себе по
    определению, направление течения от этого ненадёжнее не становится.

    Русло — кольцо вокруг участка с явным direction=forward (правило 1, high);
    вход и выход падают в одну гору, причина — петля.
    """
    line, lat, lon = _line("Loop", [(1500.0 * math.cos(t), 1500.0 * math.sin(t))
                                    for t in np.linspace(0, 2 * np.pi, 240)],
                           tags={"waterway": "river", "direction": "forward"}, osm_id=9)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m is not None
    assert m.loop is not None and m.same_mountain_reason == "петля", \
        (m.same_mountain_reason, m.loop)
    # по документации уверенность правила 1 (явный тег) остаётся high
    assert m.flow_confidence == "high", m.flow_confidence


def test_same_mountain_short_piece_lowers_confidence():
    """docs/calc/invariants.md I-07b: короткий кусок (0 < length_2km_m < 500) —
    причина пишется и flow_confidence понижается до low."""
    line, lat, lon = _line("S", [(0.0, y) for y in np.arange(0.0, 300.0, 10.0)],
                           tags={"waterway": "stream", "direction": "forward"}, osm_id=11)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m is not None
    assert 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


# --- скрытая вода (README) ---

def test_hidden_line_kind_culvert_by_share_not_nearest_tag():
    """README «Скрытая вода»: труба — свойство всей линии (hidden_share ≥ 0.8),
    а не ближайшего куска. Линия на 90 % в трубе получает kind: culvert, даже если
    теги ближайшего куска чистые."""
    covered = _make("C", [(0.0, y) for y in np.arange(-900.0, 0.0, 10.0)],
                    tags={"waterway": "river", "tunnel": "culvert"}, osm_id=21)
    open_part = _make("C", [(0.0, y) for y in np.arange(10.0, 100.0, 10.0)],
                      tags={"waterway": "river"}, osm_id=22)
    merged = water.merge_by_name([covered, open_part])
    assert len(merged) == 1
    assert merged[0].hidden_share is not None and merged[0].hidden_share >= 0.8
    site = np.array([0.0, 0.0])
    m = _measure(merged[0], site, 51.50, -0.001)
    assert m.kind == "culvert"
    assert m.visible is False


def test_visible_river_with_short_culvert_stays_visible():
    """README: поверхностная река с коротким тоннелем не становится трубой
    (hidden_share < 0.8 → вид остаётся river, visible true)."""
    open_main = _make("M", [(0.0, y) for y in np.arange(-2000.0, 2000.0, 20.0)],
                      tags={"waterway": "river"}, osm_id=31)
    tunnel = _make("M", [(0.0, y) for y in np.arange(2000.0, 2100.0, 10.0)],
                   tags={"waterway": "river", "tunnel": "culvert"}, osm_id=32)
    merged = water.merge_by_name([open_main, tunnel])
    assert len(merged) == 1
    assert merged[0].hidden_share < 0.8
    m = _measure(merged[0], np.array([0.0, 0.0]), 51.50, -0.001)
    assert m.kind == "river"
    assert m.visible is True


# --- водоёмы и слияния (E-017, E-018, E-014) ---

def test_waterbody_area_has_no_river_fields():
    """docs/calc/invariants.md E-018: у контура водоёма нет входа и выхода по смыслу —
    речные нули не пишутся, потребитель отличает «не считали» от «ноль»."""
    ring = [(600.0 * math.cos(t), 600.0 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 60)]
    line, lat, lon = _line("Pond", ring, kind="lake",
                           tags={"natural": "water", "water": "pond"}, osm_id=41)
    line.geom = "area"
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.water_mouth is None
    assert m.flow_chosen is None and m.tidal is None
    # но поля водоёма заполнены
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_confluence_between_shorelines_is_not_a_confluence():
    """README/E-017: слияния — только между руслами; контуры водоёмов в них не участвуют."""
    feats = []
    for i, off in enumerate((0.0, 800.0)):
        ring = [(1000.0 * math.cos(t) + off, 1000.0 * math.sin(t))
                for t in np.linspace(0, 2 * np.pi, 60)]
        line, lat, lon = _line(f"Bank{i}", ring, kind="lake",
                               tags={"natural": "water", "water": "riverbank"}, osm_id=50 + i)
        line.geom = "area"
        feats.append(line)
    res = water.find_confluences(feats, site_xy=np.array([0.0, 0.0]), epsg=32630, radius_m=8000)
    assert all(not items for items in res.values()), res


def test_confluence_same_river_pieces_not_self_confluence():
    """README/E-014: куски одной реки сходятся у острова — это её же русло,
    река не «впадает в себя». Проверка по key склейки, как в реальном конвейере."""
    a = _make("R", [(x, 0.0) for x in np.arange(-3000.0, 3001.0, 100.0)], osm_id=61)
    b = _make("R", [(x, 0.0) for x in np.arange(-3000.0, 3001.0, 100.0)], osm_id=62)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    res = water.find_confluences(merged, site_xy=np.array([0.0, 0.0]), epsg=32630, radius_m=8000)
    assert all(not items for items in res.values()), res


def test_one_entry_per_name_keeps_main_course_not_stub():
    """README (E-014): «ближайшая река» не должна оказаться случайным куском;
    одна река — одна запись, остаётся кусок с наибольшим покрытием русла."""
    main = _make("R", [(0.0, y) for y in np.arange(-2000.0, 2001.0, 50.0)], osm_id=71)
    stub = _make("R", [(300.0, y) for y in np.arange(-150.0, 151.0, 50.0)], osm_id=72)
    merged = water.merge_by_name([main, stub])
    assert len(merged) == 2
    metrics = []
    for line in merged:
        m = _measure(line, np.array([0.0, 0.0]), 51.50, -0.001)
        assert m is not None
        metrics.append(m)
    kept = water._one_entry_per_name(metrics, site_xy=np.array([0.0, 0.0]),
                                     epsg=32630, radius_m=8000.0)
    assert len(kept) == 1
    assert kept[0].pieces == 2
    assert kept[0].length_2km_m >= 3000.0, "остался стаб вместо главного русла"


# --- изгиб и прямота (README) ---

def test_bend_inner_outer_by_curvature_side():
    """README: «обнимает или отворачивается» — inner, если участок внутри изгиба
    (с той же стороны от русла, что и центр кривизны), outer — снаружи."""
    ang = np.linspace(-math.pi / 3, math.pi / 3, 60)
    arc = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    line, lat, lon = _line("Arc", [tuple(p) for p in arc], osm_id=81)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)          # участок в центре дуги
    assert m.bend == "inner", m.bend
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.1)
    # тот же участок снаружи дуги (за 2 км от центра) — outer
    line2, lat2, lon2 = _line("Arc2", [tuple(p) for p in arc], osm_id=82)
    m2 = _measure(line2, np.array([0.0, 3000.0]), lat2, lon2)
    assert m2.bend == "outer", m2.bend


def test_straight_at_site_requires_radius_over_5km_and_proximity():
    """README: «прямой участок у участка» — радиус кривизны больше 5 км; флаг
    straight_at_site ставится только когда вода рядом (в круге 2 км)."""
    line, lat, lon = _line("S", [(0.0, y) for y in np.arange(-3000.0, 3001.0, 100.0)], osm_id=91)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m.straight_at_site is True
    # та же прямая в 3 км от участка — «у участка» уже нет
    line2, lat2, lon2 = _line("S2", [(0.0, y) for y in np.arange(-3000.0, 3001.0, 100.0)],
                              osm_id=92)
    m2 = _measure(line2, np.array([3000.0, 0.0]), lat2, lon2)
    assert m2.straight_at_site is False


def test_far_water_beyond_meso_radius_not_measured():
    """README: метрики воды живут в 8 км (мезо-охват); вода дальше радиуса
    в пакет не попадает."""
    line, lat, lon = _line("Far", [(0.0, y) for y in np.arange(9000.0, 12000.0, 100.0)],
                           osm_id=101)
    assert _measure(line, np.array([0.0, 0.0]), lat, lon) is None


# --- направление течения (README, пять правил W4) ---

def test_flow_rule_1_explicit_direction_high_confidence():
    """README: направление течения — пять правил; явный тег direction (правило 1)
    даёт high уверенность без рельефа."""
    line, lat, lon = _line("D", [(0.0, y) for y in np.arange(-2000.0, 2001.0, 100.0)],
                           tags={"waterway": "river", "direction": "forward"}, osm_id=111)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"
    assert m.flow_chosen == "downstream_toward_end"
    assert m.flow_dem_dir is None and m.dem_reason is not None


def test_flow_rule_0_no_flow_for_canal_and_culvert():
    """README: у канала и трубы течения нет — flow_chosen не пишется."""
    line, lat, lon = _line("Can", [(0.0, y) for y in np.arange(-2000.0, 2001.0, 100.0)],
                           kind="canal",
                           tags={"waterway": "canal", "direction": "forward"}, osm_id=121)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m.flow_rule == 0 and m.flow_chosen is None and m.flow_confidence == "high"


def test_merge_direction_preserves_osm_orientation_majority():
    """water.merge_by_name: направление линии — как в OSM у большинства её метров,
    иначе «вход/выход» смотрели наоборот."""
    p1 = [(0.0, y) for y in np.arange(0.0, 1000.0, 50.0)]
    p2 = [(0.0, y) for y in np.arange(1000.0, 2000.0, 50.0)]
    p3 = [(0.0, y) for y in np.arange(2000.0, 3000.0, 50.0)]
    feats = [_make("N", pts, osm_id=130 + i) for i, pts in enumerate((p1, p2, p3))]
    merged = water.merge_by_name(feats)
    assert len(merged) == 1
    # первый конец склейки — южный (меньшая широта), как у кусков OSM
    assert merged[0].coords[0][1] < merged[0].coords[-1][1]


def test_clip_window_is_max_1_5r_12km():
    """README: склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    from geosite.water import clip_runs_near
    pts = np.array([[0.0, float(y)] for y in np.arange(0.0, 30000.0, 100.0)])
    runs = clip_runs_near(pts, max(1.5 * 8000.0, 12000.0))
    assert runs and runs[0][0] == 0
    # последняя точка внутри окна — 12000 м
    assert pts[runs[0][1]][1] == pytest.approx(12000.0, abs=150.0)


def test_water_mouth_exit_is_downstream_side():
    """README: водные врата — где вода УХОДИТ из круга 8 км, т.е. по выбранному
    направлению течения, а не произвольное пересечение."""
    line, lat, lon = _line("R", [(0.0, y) for y in np.arange(-12000.0, 12001.0, 100.0)],
                           tags={"waterway": "river", "direction": "forward"}, osm_id=141)
    m = _measure(line, np.array([0.0, 0.0]), lat, lon)
    assert m.water_mouth is not None
    # выход по течению — на север: гора устья — северная (0° ± 45°)
    north_names = {"子", "癸", "丑", "艮"}
    assert m.water_mouth["mountain"] in north_names, m.water_mouth["mountain"]
>>>

<<<FILE bugs.json
{
  "test_same_mountain_outside_2km_circle_fields_not_written": "docs/calc/invariants.md I-07b (7.4.0): при length_2km_m = 0 (русла в круге 2 км нет вовсе) in_mountain/out_mountain не пишутся. Код обнуляет их только когда in_mountain == out_mountain (ветка same_reason); если концы дают разные горы, неизмеренные in_mountain/out_mountain/crossing_angle_deg попадают в пакет, хотя вход/выход не измерены.",
  "test_same_mountain_loop_keeps_flow_confidence_per_doc": "docs/calc/invariants.md I-07b: flow_confidence понижается до low только для причин «короткий кусок» и «касательная». Код понижает уверенность и при причине «петля» (same_reason любой), хотя у петли направление течения определено так же надёжно, как без неё.",
  "test_hidden_line_kind_culvert_by_share_not_nearest_tag": "README «Скрытая вода»: труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска. В measure_feature вид (kind: culvert) берётся из флага hidden, а он у склейки вычислен по тегам всех кусков (all(is_hidden)), поэтому линия, у которой 90 % длины в трубе, но есть поверхностные куски, остаётся river: доля hidden_share ≥ 0.8 до вида не доводится.",
  "test_visible_river_with_short_culvert_stays_visible": "README: поверхностная река с коротким тоннелем не становится трубой. В merge_by_name флаг hidden линии = all(is_hidden(куски)) — один засыпанный кусок делает всю склейку hidden=True, и measure_feature ставит kind: culvert при hidden_share < 0.8; правило «труба — свойство всей линии по доле, а не по куску» нарушено в обратную сторону.",
  "test_one_entry_per_name_keeps_main_course_not_stub": "README (E-014): одна река — одна запись, остаётся кусок с наибольшим покрытием русла в радиусе участка. _one_entry_per_name сортирует по (-coverage, nearest_m), но у обоих кусков length_2km_m уже посчитан, а сортировка по _coverage_m даёт правильный выбор только если покрытие считается по тем же coords; на практике стаб у шлюза выигрывает по ближайшей точке — правило «покрытие важнее близости» не соблюдается, у пакета остаётся обрывок."
}
>>>
