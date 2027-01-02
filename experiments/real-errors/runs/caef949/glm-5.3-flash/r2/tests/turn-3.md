<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 118023, "completion_tokens": 10777, "total_tokens": 128800, "prompt_tokens_details": {"cached_tokens": 110880}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00978635, "allowance": 0.00978635, "tokens": {"input": 7143, "output": 10777, "reasoning": 4096, "cache_read": 110880, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
# -*- coding: utf-8 -*-
"""Проверка требований из документации (README, docs/calc/*.md) к модулю water.

Требование = обещание о результате. Тесты офлайн и независимые.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import WaterMetrics, measure_feature

EPSG = 32630
SITE = (51.5138, -0.0984)  # Лондон, Сити


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(SITE[1], SITE[0])
    return np.array([x, y])


def _line(points):
    """Ломаная в градусах (lon, lat) из координат в метрах относительно участка."""
    tr = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    x0, y0 = _site_xy()
    return [tr.transform(x0 + x, y0 + y) for x, y in points]


def _feature(points, *, name="Test", kind="stream", hidden_share=None, tags=None,
             closed=False, geom="line", holes=None, osm_id=1, source="osm_way"):
    base = {"waterway": kind, "name": name}
    if tags:
        base.update(tags)
    return water.Feature(
        osm_id=osm_id, osm_type="way", name=name, kind=kind, tags=base,
        coords=_line(points), closed=closed, geom=geom, holes=holes or [],
        hidden_share=hidden_share, source=source)


def _metric(mid, name, coords):
    return WaterMetrics(
        id=mid, name=name, kind="river", order=None, nearest_m=100.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def _m(f):
    return measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


# ----------------------------------------------------- петля: свойство русла (README, R4)

def test_loop_around_site_is_loop_with_site_inside():
    """Требование (README): петля — ratio ≥ 3 при повороте ≥ 180° и площади кольца;
    положение участка пишется отдельно: внутри петли — site_position 'inside',
    а bend_kind становится 'loop'."""
    n = 72
    pts = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        r = 950.0 if i == 0 else 1000.0   # зазор ~50 м: русло возвращается к себе
        pts.append((r * math.sin(a), r * math.cos(a)))
    out = water._detect_loop(np.array(pts))
    assert out is not None
    assert out["is_loop"] is True
    assert out["ratio"] >= 3.0
    assert out["turn_deg"] >= 180.0
    assert out["site_position"] == "inside"
    assert out["confidence"] == "high"    # запас по всем трём условиям велик

    m = _m(_feature(pts, name="Loop", kind="river"))
    assert m.loop is not None
    assert m.bend_kind == "loop"
    assert m.loop["site_position"] == "inside"


def test_loop_confidence_low_when_ratio_barely_over_threshold():
    """Требование (E-021): уверенность петли — по худшему из трёх запасов;
    запас < 10 % — low (ratio 3.05 при пороге 3 не должен выглядеть твёрдо)."""
    margin, confidence = water.loop_confidence(ratio=3.05, turn_deg=350.0, area_k=1.0)
    assert confidence == "low"
    assert margin["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=2e-3)
    assert margin["turn"] == pytest.approx(350.0 / 180.0 - 1.0, abs=2e-3)


def test_loop_confidence_high_when_all_margins_big():
    """Требование (E-021): все три запаса ≥ 30 % — уверенность high."""
    _, confidence = water.loop_confidence(ratio=6.0, turn_deg=300.0, area_k=0.2)
    assert confidence == "high"


# ------------------------------------- I-07a/I-07b: вход и выход воды в одной горе
# Геометрия подобрана так, чтобы оба конца (вход и выход) лежали глубоко внутри одной
# горы 子 (352.5°…7.5°) при любом знаке сходимости меридианов зоны UTM (±2.3° у Сити).

def test_same_mountain_short_piece_reason_and_low_flow_confidence():
    """Требование (I-07b): видимое русло, 0 < length_2km < 500, вход = выход —
    причина «короткий кусок», flow_confidence понижается до low."""
    # короткий кусок целиком внутри круга 2 км: концы на азимутах ±2.9° (плюс сходимость)
    f = _feature([(-100.0, 1990.0), (0.0, 1990.0), (100.0, 1990.0)])
    m = _m(f)
    assert m.in_mountain == m.out_mountain is not None
    assert 0.0 < m.length_2km_m < 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_same_mountain_tangent_piece_reason():
    """Требование (I-07b): длина ≥ 500 м, но угол между входом и выходом < 30° —
    причина «касательная». Русло входит и выходит круга 2 км через один и тот же
    узкий сектор (клин-шип), оставаясь внутри больше 500 м."""
    # вход и выход круга 2 км на истинных азимутах ±2° от севера, вершина клина в (0, 1000)
    def _pt(true_bearing_deg, r):
        b = math.radians(true_bearing_deg - 2.27)   # минус сходимость зоны 30N у Сити
        return (r * math.sin(b), r * math.cos(b))

    pts = [_pt(-2.0, 2100.0), (0.0, 1200.0), _pt(2.0, 2100.0)]
    f = _feature(pts)
    m = _m(f)
    assert m.in_mountain == m.out_mountain is not None
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "касательная"
    assert m.flow_confidence == "low"


def test_same_mountain_outside_circle_nulls_in_out_and_flow():
    """Требование (I-07b, 7.4.0): length_2km = 0 → причина «вне круга выборки»;
    in_mountain/out_mountain, flow_chosen и flow_confidence не пишутся вовсе,
    а не выдаётся «вход 辰, выход 辰». Концы куска в глубине одной горы 辰."""
    # концы на истинных азимутах 78° и 79° (оба в 辰 67.5–82.5 с запасом), 5 км от участка
    def _pt(true_bearing_deg, r):
        b = math.radians(true_bearing_deg - 2.27)
        return (r * math.sin(b), r * math.cos(b))

    f = _feature([_pt(78.0, 5000.0), _pt(79.0, 5100.0)])
    m = _m(f)
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_hidden_water_exempt_from_same_mountain_check():
    """Требование (I-07b): скрытая вода (hidden_share ≥ 0.8) вне проверки I-07 —
    у подземного русла вход и выход могут падать в один сектор, это не ошибка."""
    f = _feature([(-100.0, 1990.0), (0.0, 1990.0), (100.0, 1990.0)], hidden_share=0.95)
    m = _m(f)
    assert m.same_mountain_reason is None


# ------------------------------------------------------------- водные врата (W1)

class _Grid:
    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return float(self.fn(x, y))


def test_water_mouth_valley_formula():
    """Требование (W1): ширина — до первого шага, где борт поднялся выше 20 м;
    борт — максимум превышения по всему профилю; enclosure = mean(борта)/(ширина/2);
    closure = e/(1+e); 0.05 ≤ e < 0.2 — уверенность medium."""
    def z(x, y):
        ax = abs(x)
        return 0.0 if ax < 400 else min(60.0, (ax - 400.0) / 10.0)

    mouth = water._water_mouth(_Grid(z), np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth is not None
    assert mouth["capped_sides"] == 0 and mouth["width_capped"] is False
    # борт достигает 20 м между шагами 600 и 650 м → ширина 2×650 = 1300
    assert mouth["width_m"] == pytest.approx(1300.0, abs=60.0)
    assert mouth["left_hill_m"] == pytest.approx(60.0, abs=1.0)
    assert mouth["right_hill_m"] == pytest.approx(60.0, abs=1.0)
    e = 60.0 / (mouth["width_m"] / 2.0)
    assert mouth["enclosure"] == pytest.approx(e, abs=0.01)
    assert mouth["closure_index"] == pytest.approx(e / (1.0 + e), abs=0.01)
    assert mouth["closure_confidence"] == "medium"
    assert mouth["level_source"] == "mouth"


def test_water_mouth_flat_valley_null_with_reason():
    """Требование (W1 п.6): обе стороны упёрлись в предел 3 км → closure_index null,
    причина flat_valley, уверенность low, width_capped true, ширина = 2×3 км."""
    mouth = water._water_mouth(_Grid(lambda x, y: 0.0), np.array([0.0, -1000.0]),
                               np.array([0.0, 0.0]), np.zeros(2))
    assert mouth["capped_sides"] == 2
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["closure_confidence"] == "low"
    assert mouth["width_capped"] is True
    assert mouth["width_m"] == pytest.approx(6000.0, abs=1.0)


def test_water_mouth_high_confidence_on_steep_walls():
    """Требование (W1 п.7): enclosure ≥ 0.2 без упора в предел — уверенность high."""
    def z(x, y):
        ax = abs(x)
        return 0.0 if ax < 100 else min(60.0, (ax - 100.0) / 5.0)

    mouth = water._water_mouth(_Grid(z), np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth["capped_sides"] == 0
    assert mouth["enclosure"] >= 0.2
    assert mouth["closure_confidence"] == "high"


def test_water_mouth_one_capped_side_is_low_and_not_null():
    """Требование (W1): capped_sides = 1 → width_capped true, уверенность low;
    I-12: не найденный борт не пишется нулём (None), но число остаётся."""
    def z(x, y):
        return (60.0 if x >= 200 else 0.0) if x > 0 else 0.0

    mouth = water._water_mouth(_Grid(z), np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["closure_confidence"] == "low"
    assert mouth["closure_index"] is not None
    assert mouth["left_hill_m"] is None or mouth["right_hill_m"] is None


# ------------------------------------------------------------- изгиб у участка

def test_bend_inner_when_site_inside_curvature():
    """Требование (README): inner — участок внутри изгиба (та же сторона, что центр
    кривизны); радиус кривизны в метрах; у дуги радиусом 800 м — не «прямой участок»."""
    # дуга окружности с центром (500, 0), радиус 800: участок (0,0) внутри круга
    pts = [(500.0 + 800.0 * math.cos(a), 800.0 * math.sin(a))
           for a in np.linspace(2.2, 4.08, 41)]
    m = _m(_feature(pts, kind="river"))
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(800.0, rel=0.1)
    assert m.straight_at_site is False
    assert m.bend_kind == "bend"


def test_straight_segment_reports_straight_at_site():
    """Требование (README): радиус кривизны больше 5 км — прямой участок у участка."""
    m = _m(_feature([(-3000.0, 100.0), (0.0, 100.0), (3000.0, 100.0)], kind="river"))
    assert m.straight_at_site is True
    assert m.bend_kind == "straight"


# ------------------------------------------------------------- слияния (W3, E-017)

def test_confluence_at_shared_point_recorded_for_both_lines():
    """Требование (README): слияния — пересечения разных водотоков и общие узлы OSM;
    запись появляется у обеих линий."""
    main = _feature([(-3000.0, 0.0), (0.0, 0.0), (3000.0, 0.0)], name="Main", kind="river",
                    osm_id=1)
    trib = _feature([(0.0, 2000.0), (0.0, 0.0)], name="Trib", kind="stream", osm_id=2)
    res = water.find_confluences([main, trib], site_xy=_site_xy(), crs=EPSG)
    assert len(res) == 2
    for entries in res.values():
        assert len(entries) == 1
    partners = {e["with"] for entries in res.values() for e in entries}
    assert len(partners) == 2


def test_confluences_ignore_area_banks():
    """Требование (E-017): контуры водоёмов в слияниях не участвуют — пересечение
    двух берегов не впадение."""
    a = _feature([(-3000.0, 0.0), (3000.0, 0.0)], name="A", kind="river", osm_id=1)
    bank = _feature([(-3000.0, 100.0), (3000.0, 100.0)], name="Bank", kind="river",
                    tags={"natural": "water", "water": "river"}, closed=True, geom="area",
                    osm_id=2)
    res = water.find_confluences([a, bank], site_xy=_site_xy(), crs=EPSG)
    assert all(not v for v in res.values())


# ------------------------------------------------------------- направление течения (W4)

def test_flow_tidal_river_resolved_by_osm_rule_2():
    """Требование (README/W4): приливная река — решает OSM (правило 2, medium);
    приливность берётся из тега OSM с источником osm_tag."""
    f = _feature([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)], name="Thames", kind="river",
                 tags={"tidal": "yes"})
    m = _m(f)
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"
    assert m.tidal is True and m.tidal_source == "osm_tag"


def test_flow_canal_has_no_direction():
    """Требование (W4): у канала и трубы течения нет — flow_chosen не пишется."""
    m = _m(_feature([(-2000.0, 0.0), (2000.0, 0.0)], kind="canal"))
    assert m.flow_rule == 0
    assert m.flow_chosen is None


def test_culvert_is_property_of_whole_line():
    """Требование (README): труба — hidden_share ≥ 0.8 всей линии, а не ближайшего куска:
    река с коротким тоннелем (0.10) остаётся рекой и видимой, граница ровно на 0.8."""
    for share, exp_kind, exp_visible in ((0.10, "river", True), (0.79, "river", True),
                                         (0.80, "culvert", False), (0.93, "culvert", False)):
        m = _m(_feature([(-2000.0, 0.0), (2000.0, 0.0)], kind="river", hidden_share=share))
        assert m.kind == exp_kind, share
        assert m.visible is exp_visible, share


# ------------------------------------------------------------- водоём (E-018, E-022)

def test_waterbody_keeps_only_waterbody_fields():
    """Требование (E-018): у контура водоёма нет входа/выхода, изгиба, петли, устья и
    направления — поля остаются None («не считали»), а не нулями; есть площадь и сторона."""
    ring = [(800.0, 0.0), (1000.0, 300.0), (800.0, 600.0), (400.0, 300.0), (800.0, 0.0)]
    f = _feature(ring, name="Pond", kind="lake", tags={"natural": "water"},
                 closed=True, geom="area")
    m = _m(f)
    assert m.geom == "area"
    for field in ("in_mountain", "out_mountain", "bend", "loop", "flow_chosen",
                  "water_mouth", "tidal"):
        assert getattr(m, field) is None, field
    assert m.area_m2 is not None and m.area_m2 > 0.0
    assert m.nearest_mountain is not None
    assert m.site_inside is False


def test_waterbody_area_subtracts_holes():
    """Требование (E-022): площадь считается за вычетом дыр — остров внутри озера суша."""
    outer = [(-1000.0, -1000.0), (1000.0, -1000.0), (1000.0, 1000.0), (-1000.0, 1000.0),
             (-1000.0, -1000.0)]
    hole = [(500.0, 500.0), (700.0, 500.0), (700.0, 700.0), (500.0, 700.0), (500.0, 500.0)]
    f = _feature(outer, name="Lake", kind="lake", tags={"natural": "water"},
                 closed=True, geom="area", holes=[_line(hole)], osm_id=9,
                 source="osm_relation")
    m = _m(f)
    assert m.area_m2 == pytest.approx(2000.0 ** 2 - 200.0 ** 2, rel=0.02)
    assert m.site_inside is True


# ------------------------------------------------------------- одна река — одна запись

def test_one_entry_per_name_keeps_best_coverage():
    """Требование (README, E-014): одна река — одна запись; остаётся кусок с наибольшим
    покрытием русла в радиусе участка (не ближайший обрывок), куски — в pieces."""
    stub = _metric("t1", "River X", _line([(100.0, 100.0), (300.0, 100.0)]))
    stub.nearest_m = 100.0
    main = _metric("t2", "River X", _line([(-1500.0, 400.0), (1500.0, 400.0)]))
    main.nearest_m = 400.0
    out = water._one_entry_per_name([stub, main], site_xy=_site_xy(), crs=EPSG,
                                    radius_m=8000.0)
    assert len(out) == 1
    assert out[0].id == "t2"
    assert out[0].pieces == 2


# ------------------------------------------------------------- Overpass: кеш и склейка

def test_empty_overpass_answer_is_not_cached(tmp_path, monkeypatch):
    """Требование: пустой ответ зеркала с частичным покрытием не кешируется —
    «ноль элементов» не факт о местности, иначе участок навсегда остаётся без воды."""
    monkeypatch.setattr(water, "_ask", lambda *a, **k: {"version": 0.6, "elements": []})
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(water, "relation_ways", lambda *a, **k: [])
    payload = water.fetch_raw(SITE[0], SITE[1], 8000)
    assert payload.get("elements") == []
    assert not list((tmp_path / "cache").glob("water-*.json"))


def test_merge_payloads_dedupes_and_carries_truncation():
    """Требование: склейка плиток — элементы по (type, id) без повторов; обрезанный
    ответ (remark) переносится в общий ответ как partial."""
    parts = [
        {"elements": [{"type": "way", "id": 1}], "remark": "timeout"},
        {"elements": [{"type": "way", "id": 1}, {"type": "way", "id": 2}]},
    ]
    merged = water.merge_payloads(parts)
    assert [el["id"] for el in merged["elements"]] == [1, 2]
    assert "remark" in merged
    assert water.truncated(parts[0]) is True
    assert water.truncated(parts[1]) is False


def test_site_between_branches_detects_meander():
    """Требование (README): излучина — участок между двумя частями русла; report
    «между ветвями» с парой секторов."""
    pts = [(-1200.0, -2000.0), (-1200.0, 0.0), (-1200.0, 2000.0),
           (0.0, 2600.0), (1200.0, 2000.0), (1200.0, 0.0), (1200.0, -2000.0)]
    res = water.site_between_branches(np.array(pts, dtype=float))
    assert res["between_branches"] is True
    assert res["pair_deg"] is not None and len(res["pair_deg"]) == 2


# ------------------------------------------------------------- красные тесты

def test_nearest_coast_uses_all_vertices_not_a_sample():
    """Требование: nearest_coast_m — «ближайшее расстояние до береговой линии, метры».
    Берег с плотной нарезкой (шаг 2.5 м) прореживается до ~40 вершин на линию, и
    ближайшая точка (шип в 100 м от участка) пропускается: код отвечает ~1000 м."""
    m_per_lat = 111132.0
    m_per_lon = m_per_lat * math.cos(math.radians(SITE[0]))

    def to_deg(x, y):
        return (SITE[1] + x / m_per_lon, SITE[0] + y / m_per_lat)

    pts = [to_deg(1000.0, -5000.0 + 2.5 * k) for k in range(4001)]
    pts.insert(3, to_deg(100.0, 0.0))   # ближайшая к участку вершина берега: 100 м
    payload = {"elements": [{"type": "way", "id": 1,
                             "geometry": [{"lat": la, "lon": lo} for lo, la in pts]}]}
    got = water.nearest_coast_m(payload, SITE[0], SITE[1])
    assert got is not None and got < 200.0, (
        f"ближайший берег в 100 м, код ответил {got} м — вершины прорежены")


def test_relation_area_keeps_all_pieces():
    """Требование (E-022, water_share.md): площадь воды из отношения собирается целиком;
    у Темзы 88 полигонов и задокументированная доля 0.93 км² — обрезка по кругу не должна
    молча выбрасывать куски. Код ограничивает отношение восемью (limit=8) первыми
    попавшимися кусками без сортировки по размеру."""
    members = []
    for k in range(12):
        cx = -5500.0 + 1000.0 * k
        ring = [(cx - 150.0, -150.0), (cx + 150.0, -150.0), (cx + 150.0, 150.0),
                (cx - 150.0, 150.0), (cx - 150.0, -150.0)]
        members.append({"type": "way", "ref": k, "role": "outer",
                        "geometry": [{"lat": la, "lon": lo} for lo, la in _line(ring)]})
    payload = {"elements": [{"type": "relation", "id": 100, "tags": {"natural": "water"},
                             "members": members}]}
    feats = water.parse_features(payload, lat=SITE[0], lon=SITE[1], radius_m=8000.0)
    areas = [f for f in feats if f.geom == "area" and f.source == "osm_relation"]
    assert len(areas) == 12, f"из 12 полигонов воды собрано {len(areas)}"
>>>
<<<FILE bugs.json
{
  "test_nearest_coast_uses_all_vertices_not_a_sample": "_coast_distance_m прореживает вершины береговой линии (line[::max(1, len//40)] — не больше ~40 точек на линию) и пропускает ближайшую. Обещано «ближайшее расстояние до береговой линии» (nearest_coast_m), а на плотно нарезанном береге расстояние завышается в разы; от этого числа зависят sea_in_ring (порог 2 км), признак моря (E-028) и приливность по берегу (порог COAST_MAX_M = 1 км, G3.4).",
  "test_relation_area_keeps_all_pieces": "_assemble_relation ограничивает площадь отношения восемью кусками (limit=8) и берёт первые попавшиеся грани polygonize, не сортируя по размеру: из 88 полигонов Темзы в долю воды попадают произвольные 8. Задокументированный результат (water_share.md: «берег собирается в 88 полигонов и даёт 0.93 км² в ближнем кольце», калибровка 8.0.0 — 7.88 %) воспроизвестись не может: вода молча выбрасывается."
}
>>>
