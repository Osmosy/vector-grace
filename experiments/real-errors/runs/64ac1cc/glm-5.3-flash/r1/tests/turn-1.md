<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 49766, "completion_tokens": 12383, "total_tokens": 62149, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0136564, "allowance": 0.0136564, "tokens": {"input": 49766, "output": 12383, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site_xy(lat: float, lon: float, epsg: int = 32630) -> np.ndarray:
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
                    .transform(lon, lat))


def _grid_flat_plateau(plateau_m: float = 30.0, rise_at_m: float = 500.0,
                       n: int = 161, res: float = 50.0):
    """Долина: от руса подъём до plateau_m к расстоянию rise_at_m, дальше плато.

    Оба борта поднимаются на 20 м на rise_at_m и дальше не растут: ширина долины
    2·rise_at_m, высота борта plateau_m, enclosure = plateau/rise_at_m.
    """
    from affine import Affine
    from geosite.dem import DemGrid

    half = n * res / 2.0
    xs = (np.arange(n) + 0.5) * res - half
    yy = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, yy)
    d = np.abs(xx)
    z = np.minimum(d, rise_at_m) / rise_at_m * plateau_m
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res), half


def test_mouth_confidence_medium_in_0_05_0_2_band():
    """docs/calc/water_mouth.md: closure_confidence — high при enclosure ≥ 0.2,
    low при enclosure < 0.05 или упоре в предел, иначе medium. Оба борта найдены,
    enclosure в средней полосе — уверенность обязана быть medium."""
    g, half = _grid_flat_plateau(plateau_m=30.0, rise_at_m=500.0)   # enclosure = 0.06
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    assert m["capped_sides"] == 0
    assert m["closure_index"] is not None
    assert 0.05 <= m["enclosure"] < 0.2, m["enclosure"]
    assert m["closure_confidence"] == "medium", m


def test_mouth_confidence_high_when_enclosure_ge_0_2():
    """docs/calc/water_mouth.md: enclosure ≥ 0.2 без упора — уверенность high."""
    g, half = _grid_flat_plateau(plateau_m=200.0, rise_at_m=500.0)  # enclosure = 0.4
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
    # подъём на 25 м к 500 м, плато, затем стена 120 м с 2000 м — максимум вдали
    z = np.where(d < 500.0, d / 500.0 * 25.0, 25.0)
    z = np.where(d >= 2000.0, 120.0, z)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    assert m["left_hill_m"] == pytest.approx(120.0, abs=1.0), m["left_hill_m"]
    assert m["right_hill_m"] == pytest.approx(120.0, abs=1.0), m["right_hill_m"]


def test_mouth_width_is_distance_to_20m_rise():
    """docs/calc/water_mouth.md п.2: ширина долины — расстояние до подъёма борта
    на 20 м, а не до конца замера и не до максимума."""
    g, half = _grid_flat_plateau(plateau_m=30.0, rise_at_m=500.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([half, half]))
    assert m["width_m"] == pytest.approx(1000.0, abs=1.0), m["width_m"]
    assert m["width_capped"] is False


def test_loop_confidence_margins_formula():
    """water.loop_confidence (E-021): margin — превышение в долях порога, 0.0 ровно
    на пороге; уверенность по худшему из трёх: <10 % low, <30 % medium, дальше high."""
    margins, conf = water.loop_confidence(ratio=3.3, turn_deg=198.0, area_k=0.06)
    assert margins["ratio"] == pytest.approx(0.1, abs=0.005)
    assert margins["turn"] == pytest.approx(0.1, abs=0.005)
    assert margins["area"] == pytest.approx(0.2, abs=0.005)
    assert conf == "medium"

    _, conf_low = water.loop_confidence(ratio=3.05, turn_deg=181.0, area_k=0.051)
    assert conf_low == "low"
    _, conf_high = water.loop_confidence(ratio=6.0, turn_deg=270.0, area_k=0.2)
    assert conf_high == "high"


def test_detect_loop_reports_confidence_and_margins():
    """README: у петли пишутся пороги и уверенность (loop_confidence в пакете);
    _detect_loop обязан нести margin/confidence рядом с ratio."""
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None and loop["is_loop"] is True
    assert "margin" in loop and "confidence" in loop
    assert loop["confidence"] in {"low", "medium", "high"}
    assert loop["margin"]["ratio"] == pytest.approx(loop["ratio"] / 3.0 - 1.0, abs=0.01)


def test_loop_turn_and_area_thresholds_enforced():
    """README/правило R4: петля — только при ratio ≥ 3 вместе с поворотом ≥ 180°
    и площадью кольца ≥ 0.05·gap²; иначе это изгиб, не петля."""
    # длинная дуга без замыкания: поворот < 180°, ratio большой
    ang = np.linspace(-np.pi / 2, np.pi / 2, 120)
    pts = np.column_stack([1000.0 * np.cos(ang) + 1000.0, 1000.0 * np.sin(ang)])
    pts = np.vstack([pts, [[0.0, 0.0]]])
    loop = water._detect_loop(pts)
    assert loop is None or loop["is_loop"] is False, loop


def test_site_position_inside_loop():
    """README: положение участка относительно петли — отдельное поле site_position,
    петля не зависит от участка."""
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200.0 * np.cos(ang), 1200.0 * np.sin(ang)])
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))     # центр кольца
    assert inside is not None and inside["is_loop"] is True
    assert inside["site_position"] == "inside"


def test_same_mountain_outside_2km_circle_fields_not_written():
    """docs/calc/invariants.md I-07b: причина «вне круга выборки» (length_2km_m = 0,
    русла в круге 2 км нет вовсе) — in_mountain/out_mountain не пишутся (7.4.0).

    Русло проходит в ~3 км восточнее участка (внутри 8 км, вне 2 км), идёт с юга на
    север: концы дают разные горы, поэтому код обходит ветку обнуления — а поля всё
    равно не должны писаться, потому что вход/выход не измерены.
    """
    easting = 3000.0
    pts = [(easting, y) for y in np.arange(-6000.0, 6001.0, 100.0)]
    f = _make("R", [(0.0, 0.0)] * 2)  # placeholder, координаты подменим в метрах
    # переводим метры обратно в градусы вокруг опорной точки
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lon0, lat0 = inv.transform(0.0, 0.0)
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    f = _make("R", list(zip(lons, lats)), osm_id=7)
    site_xy = np.array([0.0, 0.0])
    m = water.measure_feature(f, site_xy=site_xy, lat=lat0, lon=lon0, epsg=32630, grid=None)
    assert m is not None
    assert m.length_2km_m == 0.0
    # обещание 7.4.0: пара 來水/去水 не измерена — не пишем ни гор, ни направления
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
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1500.0 * np.cos(ang), 1500.0 * np.sin(ang)])
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform(ring[:, 0], ring[:, 1])
    f = _make("Loop", list(zip(lons, lats)), tags={"waterway": "river", "direction": "forward"},
              osm_id=9)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m is not None
    assert m.loop is not None and m.same_mountain_reason == "петля", \
        (m.same_mountain_reason, m.loop)
    # по документации уверенность правила 1 (явный тег) остаётся high
    assert m.flow_confidence == "high", m.flow_confidence


def test_same_mountain_short_piece_lowers_confidence():
    """docs/calc/invariants.md I-07b: короткий кусок (0 < length_2km_m < 500) —
    причина пишется и flow_confidence понижается до low."""
    pts = [(0.0, y) for y in np.arange(0.0, 300.0, 10.0)]   # 290 м внутри круга 2 км
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    f = _make("S", list(zip(lons, lats)), tags={"waterway": "stream", "direction": "forward"},
              osm_id=11)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m is not None
    assert 0.0 < m.length_2km_m < 500.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_hidden_line_kind_culvert_by_share_not_nearest_tag():
    """README «Скрытая вода»: труба — свойство всей линии (hidden_share ≥ 0.8),
    а не ближайшего куска. Линия на 90 % в трубе получает kind: culvert, даже если
    теги ближайшего куска чистые."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    covered = [(0.0, y) for y in np.arange(-900.0, 0.0, 10.0)]
    open_part = [(0.0, y) for y in np.arange(10.0, 100.0, 10.0)]
    lons1, lats1 = inv.transform([p[0] for p in covered], [p[1] for p in covered])
    lons2, lats2 = inv.transform([p[0] for p in open_part], [p[1] for p in open_part])
    a = _make("C", list(zip(lons1, lats1)), tags={"waterway": "river", "tunnel": "culvert"}, osm_id=21)
    b = _make("C", list(zip(lons2, lats2)), tags={"waterway": "river"}, osm_id=22)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert merged[0].hidden_share is not None and merged[0].hidden_share >= 0.8
    site = np.array([0.0, 0.0])
    m = water.measure_feature(merged[0], site_xy=site, lat=float(lats2[0]), lon=float(lons2[0]),
                              epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_visible_river_with_short_culvert_stays_visible():
    """README: поверхностная река с коротким тоннелем не становится трубой
    (hidden_share < 0.8 → вид остаётся river, visible true)."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    open_main = [(0.0, y) for y in np.arange(-2000.0, 2000.0, 20.0)]
    tunnel = [(0.0, y) for y in np.arange(2000.0, 2100.0, 10.0)]
    lons1, lats1 = inv.transform([p[0] for p in open_main], [p[1] for p in open_main])
    lons2, lats2 = inv.transform([p[0] for p in tunnel], [p[1] for p in tunnel])
    a = _make("M", list(zip(lons1, lats1)), tags={"waterway": "river"}, osm_id=31)
    b = _make("M", list(zip(lons2, lats2)), tags={"waterway": "river", "tunnel": "culvert"}, osm_id=32)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert merged[0].hidden_share < 0.8
    m = water.measure_feature(merged[0], site_xy=np.array([0.0, 0.0]),
                              lat=float(lats1[0]), lon=float(lons1[0]), epsg=32630, grid=None)
    assert m.kind == "river"
    assert m.visible is True


def test_waterbody_area_has_no_river_fields():
    """docs/calc/invariants.md E-018: у контура водоёма нет входа и выхода по смыслу —
    речные нули не пишутся, потребитель отличает «не считали» от «ноль»."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    ring = [(600.0 * math.cos(t), 600.0 * math.sin(t))
            for t in np.linspace(0, 2 * np.pi, 60)]
    lons, lats = inv.transform([p[0] for p in ring], [p[1] for p in ring])
    f = _make("Pond", list(zip(lons, lats)), kind="lake",
              tags={"natural": "water", "water": "pond"}, osm_id=41)
    f.closed = True
    f.geom = "area"
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.water_mouth is None
    assert m.flow_chosen is None and m.tidal is None
    # но поля водоёма заполнены
    assert m.area_m2 is not None and m.area_m2 > 0
    assert m.nearest_mountain is not None


def test_confluence_between_shorelines_is_not_a_confluence():
    """README/E-017: слияния — только между руслами; контуры водоёмов в них не участвуют."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # два пересекающихся замкнутых контура «берегов»
    ring1 = [(1000.0 * math.cos(t), 1000.0 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 60)]
    ring2 = [(1000.0 * math.cos(t) + 800.0, 1000.0 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 60)]
    feats = []
    for i, ring in enumerate((ring1, ring2)):
        lons, lats = inv.transform([p[0] for p in ring], [p[1] for p in ring])
        f = _make(f"Bank{i}", list(zip(lons, lats)), kind="lake",
                  tags={"natural": "water", "water": "riverbank"}, osm_id=50 + i)
        f.closed = True
        f.geom = "area"
        feats.append(f)
    res = water.find_confluences(feats, site_xy=np.array([0.0, 0.0]), epsg=32630, radius_m=8000)
    assert all(not items for items in res.values()), res


def test_confluence_same_river_pieces_not_self_confluence():
    """README/E-014: куски одной реки сходятся у острова — это её же русло,
    река не «впадает в себя»."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # два куска одной реки, пересекающиеся благодаря изгибу-подкове
    a_pts = [(x, 0.0) for x in np.arange(-3000.0, 3001.0, 100.0)]
    b_pts = [(x, 0.0) for x in np.arange(-3000.0, 3001.0, 100.0)]
    lons_a, lats_a = inv.transform([p[0] for p in a_pts], [p[1] for p in a_pts])
    lons_b, lats_b = inv.transform([p[0] for p in b_pts], [p[1] for p in b_pts])
    a = _make("R", list(zip(lons_a, lats_a)), osm_id=61)
    b = _make("R", list(zip(lons_b, lats_b)), osm_id=62)
    res = water.find_confluences([a, b], site_xy=np.array([0.0, 0.0]), epsg=32630, radius_m=8000)
    assert all(not items for items in res.values()), res


def test_one_entry_per_name_keeps_main_course_not_stub():
    """README (E-014): «ближайшая река» не должна оказаться случайным куском;
    одна река — одна запись, остаётся кусок с наибольшим покрытием русла."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # главный ствол 4 км север-юг через участок и короткий стаб 300 м в 100 м от участка
    main = [(0.0, y) for y in np.arange(-2000.0, 2001.0, 50.0)]
    stub = [(300.0, y) for y in np.arange(-150.0, 151.0, 50.0)]
    lons_m, lats_m = inv.transform([p[0] for p in main], [p[1] for p in main])
    lons_s, lats_s = inv.transform([p[0] for p in stub], [p[1] for p in stub])
    a = _make("R", list(zip(lons_m, lats_m)), osm_id=71)
    b = _make("R", list(zip(lons_s, lats_s)), osm_id=72)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    from geosite.water import WaterMetrics
    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=np.array([0.0, 0.0]),
                                  lat=float(lats_m[0]), lon=float(lons_m[0]),
                                  epsg=32630, grid=None)
        assert m is not None
        metrics.append(m)
    kept = water._one_entry_per_name(metrics, site_xy=np.array([0.0, 0.0]),
                                     epsg=32630, radius_m=8000.0)
    assert len(kept) == 1
    assert kept[0].pieces == 2
    assert kept[0].length_2km_m >= 3000.0, "остался стаб вместо главного русла"


def test_bend_inner_outer_by_curvature_side():
    """README: «обнимает или отворачивается» — inner, если участок внутри изгиба
    (с той же стороны от русла, что и центр кривизны), outer — снаружи."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # дуга окружности радиуса 1000 с центром в начале координат; участок в центре — inner
    ang = np.linspace(-math.pi / 3, math.pi / 3, 60)
    arc = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    lons, lats = inv.transform(arc[:, 0], arc[:, 1])
    f = _make("Arc", list(zip(lons, lats)), osm_id=81)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m.bend == "inner", m.bend
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.1)
    # тот же участок снаружи дуги (за 2 км от центра) — outer
    site2 = np.array([0.0, 3000.0])
    lons2, lats2 = inv.transform(arc[:, 0], arc[:, 1] + 0.0)
    f2 = _make("Arc2", list(zip(lons2, lats2)), osm_id=82)
    m2 = water.measure_feature(f2, site_xy=site2, lat=float(lats2[0]), lon=float(lons2[0]),
                               epsg=32630, grid=None)
    assert m2.bend == "outer", m2.bend


def test_straight_at_site_requires_radius_over_5km_and_proximity():
    """README: «прямой участок у участка» — радиус кривизны больше 5 км; флаг
    straight_at_site ставится только когда вода рядом (в круге 2 км)."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    straight = [(0.0, y) for y in np.arange(-3000.0, 3001.0, 100.0)]
    lons, lats = inv.transform([p[0] for p in straight], [p[1] for p in straight])
    f = _make("S", list(zip(lons, lats)), osm_id=91)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m.straight_at_site is True
    # та же прямая в 3 км от участка — «у участка» уже нет
    f2 = _make("S2", list(zip(lons, lats)), osm_id=92)
    m2 = water.measure_feature(f2, site_xy=np.array([3000.0, 0.0]),
                               lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m2.straight_at_site is False


def test_far_water_beyond_meso_radius_not_measured():
    """README: метрики воды живут в 8 км (мезо-охват); вода дальше радиуса
    в пакет не попадает."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    far = [(0.0, y) for y in np.arange(9000.0, 12000.0, 100.0)]
    lons, lats = inv.transform([p[0] for p in far], [p[1] for p in far])
    f = _make("Far", list(zip(lons, lats)), osm_id=101)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m is None


def test_flow_rule_1_explicit_direction_high_confidence():
    """README: направление течения — пять правил; явный тег direction (правило 1)
    даёт high уверенность без рельефа."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    pts = [(0.0, y) for y in np.arange(-2000.0, 2001.0, 100.0)]
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    f = _make("D", list(zip(lons, lats)), tags={"waterway": "river", "direction": "forward"},
              osm_id=111)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"
    assert m.flow_chosen == "downstream_toward_end"
    assert m.flow_dem_dir is None and m.dem_reason is not None


def test_flow_rule_0_no_flow_for_canal_and_culvert():
    """README: у канала и трубы течения нет — flow_chosen не пишется."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    pts = [(0.0, y) for y in np.arange(-2000.0, 2001.0, 100.0)]
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    canal = _make("Can", list(zip(lons, lats)), kind="canal",
                  tags={"waterway": "canal", "direction": "forward"}, osm_id=121)
    m = water.measure_feature(canal, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m.flow_rule == 0 and m.flow_chosen is None and m.flow_confidence == "high"


def test_merge_direction_preserves_osm_orientation_majority():
    """water.merge_by_name: направление линии — как в OSM у большинства её метров,
    иначе «вход/выход» смотрели наоборот."""
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # три куска нарисованы с юга на север (y растёт), склейка обязана сохранить порядок
    p1 = [(0.0, y) for y in np.arange(0.0, 1000.0, 50.0)]
    p2 = [(0.0, y) for y in np.arange(1000.0, 2000.0, 50.0)]
    p3 = [(0.0, y) for y in np.arange(2000.0, 3000.0, 50.0)]
    feats = []
    for i, pts in enumerate((p1, p2, p3)):
        lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
        feats.append(_make("N", list(zip(lons, lats)), osm_id=130 + i))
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
    from pyproj import Transformer
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # прямая русла с юга на север через участок; явное направление forward (юг→север)
    pts = [(0.0, y) for y in np.arange(-12000.0, 12001.0, 100.0)]
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    f = _make("R", list(zip(lons, lats)), tags={"waterway": "river", "direction": "forward"},
              osm_id=141)
    m = water.measure_feature(f, site_xy=np.array([0.0, 0.0]),
                              lat=float(lats[0]), lon=float(lons[0]), epsg=32630, grid=None)
    assert m.water_mouth is not None
    # выход по течению — на север: гора устья — северная (0° ± 45°)
    north_names = {"子", "癸", "丑", "艮"}
    assert m.water_mouth["mountain"] in north_names, m.water_mouth["mountain"]
>>>

<<<FILE bugs.json
{
  "test_same_mountain_outside_2km_circle_fields_not_written": "docs/calc/invariants.md I-07b (7.4.0): при length_2km_m = 0 (русла в круге 2 км нет вовсе) in_mountain/out_mountain не пишутся. Код обнуляет их только когда in_mountain == out_mountain (ветка same_reason); если концы дают разные горы, непомеренные in_mountain/out_mountain/crossing_angle_deg попадают в пакет, хотя вход/выход не измерены.",
  "test_same_mountain_loop_keeps_flow_confidence_per_doc": "docs/calc/invariants.md I-07b: flow_confidence понижается до low только для причин «короткий кусок» и «касательная». Код понижает уверенность и при причине «петля» (same_reason любой), хотя у петли направление течения определено так же надёжно, как без неё."
}
>>>
