<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 77027, "completion_tokens": 38340, "total_tokens": 115367, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03072405, "allowance": 0.03072405, "tokens": {"input": 77027, "output": 38340, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
# -*- coding: utf-8 -*-
"""Проверка требований из документации к модулям water/cli (site_pack/2).

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/invariants.md,
docs/calc/water_share.md и описаний функций. Тесты офлайн, независимые.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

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
    """Линия русла в градусах (lon, lat) через участок (0,0 в метрах UTM)."""
    tr = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    x0, y0 = _site_xy()
    return [tr.transform(x0 + x, y0 + y) for x, y in points]


def _feature(points, *, name="Test", kind="stream", hidden_share=None):
    return water.Feature(
        osm_id=1, osm_type="way", name=name, kind=kind,
        tags={"waterway": kind, "name": name}, coords=_line(points),
        closed=False, geom="line", hidden_share=hidden_share, source="osm_way")


# ---------------------------------------------------------------- петля (README, R4)

def test_loop_site_inside_circle_reports_inside():
    """Требование: петля — свойство русла (ratio ≥ 3, поворот ≥ 180°, площадь кольца);
    положение участка пишется отдельно: внутри петли — site_position 'inside'."""
    r = 1000.0
    pts = []
    n = 72
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        # незамкнутая окружность с зазором ~100 м: русло возвращается к себе
        shrink = r if 0 < i < n else r * 0.98
        pts.append((shrink * math.sin(a), shrink * math.cos(a)))
    pts = np.array(pts)
    out = water._detect_loop(pts)
    assert out is not None
    assert out["is_loop"] is True
    assert out["site_position"] == "inside"
    assert out["ratio"] >= 3.0
    assert out["turn_deg"] >= 180.0


def test_loop_confidence_low_when_ratio_on_threshold():
    """Требование (E-021): уверенность петли — по худшему из трёх запасов;
    запас меньше 10 % — low (Темза: ratio 3.05 при пороге 3 не выглядит твёрдо)."""
    margin, confidence = water.loop_confidence(ratio=3.05, turn_deg=350.0, area_k=1.0)
    assert confidence == "low"
    assert margin["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=1e-3)
    assert margin["turn"] == pytest.approx(350.0 / 180.0 - 1.0, abs=1e-3)


def test_loop_confidence_high_when_all_margins_big():
    """Требование (E-021): все три запаса ≥ 30 % — уверенность high."""
    _, confidence = water.loop_confidence(ratio=6.0, turn_deg=300.0, area_k=0.2)
    assert confidence == "high"


# ------------------------------------------------- I-07a/I-07b: вход и выход в одной горе

def test_same_mountain_short_piece_gets_reason_and_low_confidence():
    """Требование (I-07b): видимое русло с 0 < length_2km < 500 и входом=выходу
    получает причину «короткий кусок», и flow_confidence понижается до low."""
    # хорда круга 2 км на расстоянии 1990 м: внутри круга ~400 м, оба входа в горе 子
    y = 1990.0
    half = math.sqrt(2000.0 ** 2 - y ** 2)  # ≈ 89 м
    f = _feature([(-2 * half, y), (0, y), (2 * half, y)])
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.in_mountain == m.out_mountain
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"
    assert 0.0 < m.length_2km_m < 500.0


def test_same_mountain_outside_circle_nulls_in_out_and_flow():
    """Требование (I-07b, 7.4.0): причина «вне круга выборки» — length_2km = 0;
    тогда in_mountain/out_mountain, flow_chosen и flow_confidence не пишутся вовсе,
    а не выдаётся «вход 辰, выход 辰»."""
    # короткий кусок в 5 км от участка, оба конца в одной горе
    f = _feature([(4900.0, 1000.0), (5100.0, 1000.0)])
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_hidden_water_is_exempt_from_same_mountain_reason():
    """Требование (I-07b): скрытая вода (hidden_share ≥ 0.8) вне проверки I-07 —
    у подземного русла вход и выход могут падать в один сектор, это не ошибка."""
    y = 1990.0
    half = math.sqrt(2000.0 ** 2 - y ** 2)
    f = _feature([(-2 * half, y), (0, y), (2 * half, y)], hidden_share=0.95)
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.same_mountain_reason is None


# ------------------------------------------------------------- водные врата (W1)

class _Grid:
    """Синтетическая сетка высот: функция z(x, y) в метрах, координаты UTM от участка."""

    def __init__(self, fn, res=50.0):
        self.fn = fn
        self.res = res

    def point_value(self, x, y):
        return float(self.fn(x, y))


def test_water_mouth_valley_formula_and_confidence():
    """Требование (W1): enclosure = mean(борта)/(ширина/2), closure = e/(1+e);
    борт — максимум превышения по всему профилю; ширина — до подъёма на 20 м."""
    # русло вдоль y, борта: 0 при |x|<400, линейно до 60 м при |x|=1000, дальше 60
    def z(x, y):
        ax = abs(x)
        if ax < 400:
            return 0.0
        return min(60.0, (ax - 400.0) / 600.0 * 60.0)

    grid = _Grid(z)
    mouth = water._water_mouth(grid, np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth is not None
    assert mouth["capped_sides"] == 0
    assert mouth["width_capped"] is False
    assert mouth["width_m"] == pytest.approx(1200.0, abs=60.0)  # 20 м достигаются на ~600 м
    assert mouth["left_hill_m"] == pytest.approx(60.0, abs=1.0)
    assert mouth["right_hill_m"] == pytest.approx(60.0, abs=1.0)
    enclosure = 60.0 / (mouth["width_m"] / 2.0)
    assert mouth["enclosure"] == pytest.approx(enclosure, abs=0.02)
    assert mouth["closure_index"] == pytest.approx(enclosure / (1.0 + enclosure), abs=0.01)
    assert mouth["closure_confidence"] == "medium"  # 0.05 ≤ e < 0.2


def test_water_mouth_flat_valley_null_with_reason():
    """Требование (W1 п.6): обе стороны упёрлись в предел 3 км → closure_index null,
    причина flat_valley, уверенность low, width_capped true."""
    grid = _Grid(lambda x, y: 0.0)
    mouth = water._water_mouth(grid, np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth["capped_sides"] == 2
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["closure_confidence"] == "low"
    assert mouth["width_capped"] is True
    assert mouth["width_m"] == pytest.approx(6000.0, abs=1.0)  # 2 × 3 км — записанный предел


def test_water_mouth_high_confidence_on_steep_walls():
    """Требование (W1 п.7): enclosure ≥ 0.2 и ни одна сторона не упёрлась — high."""
    # борта поднимаются на 60 м уже к 400 м: 20 м достигаются на ~200 м
    def z(x, y):
        ax = abs(x)
        if ax < 100:
            return 0.0
        return min(60.0, (ax - 100.0) / 300.0 * 60.0)

    mouth = water._water_mouth(_Grid(z), np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth["capped_sides"] == 0
    assert mouth["enclosure"] >= 0.2
    assert mouth["closure_confidence"] == "high"


def test_water_mouth_capped_side_low_confidence():
    """Требование (W1 п.7): любой упор в предел — уверенность low."""
    # один борт — стена рядом, второй — плоскость до предела
    def z(x, y):
        if x > 0:
            return 60.0 if x >= 200 else 0.0
        return 0.0

    mouth = water._water_mouth(_Grid(z), np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["closure_confidence"] == "low"


# ------------------------------------------------------------- петля/изгиб у участка

def test_bend_inner_outer_by_side_of_curvature():
    """Требование (README): обнимает или отворачивается — сторона участка относительно
    центра кривизны: inner — участок внутри изгиба, outer — снаружи."""
    # дуга окружности радиуса 1000 с центром в (1000, 0): участок (0,0) внутри изгиба
    pts = [(1000.0 - 1000.0 * math.cos(a), 1000.0 * math.sin(a))
           for a in np.linspace(-1.2, 1.2, 41)]
    f = _feature(pts)
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.1)
    assert m.straight_at_site is False
    assert m.bend_kind == "bend"


def test_straight_segment_reports_straight_at_site():
    """Требование (README): радиус кривизны больше 5 км — прямой участок у участка."""
    pts = [(-3000.0, 100.0), (0.0, 100.0), (3000.0, 100.0)]
    f = _feature(pts)
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.straight_at_site is True
    assert m.bend_kind == "straight"


# ------------------------------------------------------------- слияния (W3, E-017)

def test_confluence_of_two_lines_at_shared_node():
    """Требование (README): слияния — пересечения разных водотоков и общие узлы OSM;
    ключ линии — uid куска, а не имя реки."""
    main = water.Feature(1, "way", "Main", "river", {"waterway": "river", "name": "Main"},
                         _line([(-3000.0, 0.0), (0.0, 0.0), (3000.0, 0.0)]),
                         False, "line", source="osm_way")
    trib = water.Feature(2, "way", "Trib", "stream", {"waterway": "stream", "name": "Trib"},
                         _line([(0.0, 2000.0), (0.0, 0.0)]),
                         False, "line", source="osm_way")
    res = water.find_confluences([main, trib], site_xy=_site_xy(), crs=EPSG)
    keys = list(res)
    assert len(keys) == 2
    for key in keys:
        assert res[key], "слияние должно быть у обеих линий"
    partners = {entry["with"] for entries in res.values() for entry in entries}
    assert len(partners) == 2  # каждая ссылается на другую


def test_confluences_ignore_area_banks():
    """Требование (E-017): контуры водоёмов в слияниях не участвуют — пересечение
    двух берегов не впадение."""
    a = water.Feature(1, "way", "A", "river", {"waterway": "river", "name": "A"},
                      _line([(-3000.0, 0.0), (3000.0, 0.0)]), False, "line")
    bank = water.Feature(2, "way", "Bank", "river",
                         {"natural": "water", "water": "river", "name": "Bank"},
                         _line([(-3000.0, 100.0), (3000.0, 100.0)]), True, "area")
    res = water.find_confluences([a, bank], site_xy=_site_xy(), crs=EPSG)
    assert all(not v for v in res.values())


# ------------------------------------------------------------- правило течения (W4)

def test_flow_rule_tidal_uses_osm_direction():
    """Требование (README/W4): приливная река — решает OSM (правило 2),
    уверенность medium; оба направления и причина пишутся в пакет."""
    f = _feature([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)], kind="river")
    f.tags["tidal"] = "yes"
    f.name = "Thames"
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"
    assert m.tidal is True and m.tidal_source == "osm_tag"


def test_flow_no_direction_for_culvert_and_canal():
    """Требование (W4): у канала и трубы течения нет — flow_chosen None (правило 0)."""
    for kind in ("canal",):
        f = _feature([(-2000.0, 0.0), (2000.0, 0.0)], kind=kind)
        m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
        assert m.flow_rule == 0
        assert m.flow_chosen is None


def test_culvert_kind_by_hidden_share_not_nearest_piece():
    """Требование (README): труба — свойство всей линии (hidden_share ≥ 0.8), а не
    ближайшего куска: поверхностная река с коротким тоннелем не становится трубой."""
    f = _feature([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)], kind="river", hidden_share=0.10)
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.kind == "river"
    assert m.visible is True

    buried = _feature([(-2000.0, 0.0), (0.0, 0.0), (2000.0, 0.0)], kind="river",
                      hidden_share=0.93)
    m2 = measure_feature(buried, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG,
                         grid=None)
    assert m2.kind == "culvert"
    assert m2.visible is False


# ------------------------------------------------------------- площадь водоёма (E-018)

def test_waterbody_area_has_no_river_fields():
    """Требование (E-018): у контура водоёма нет входа/выхода, изгиба, петли и направления —
    речные поля не заполняются нулями, а остаются None; есть площадь и сторона."""
    ring = [(800.0, 0.0), (1000.0, 300.0), (800.0, 600.0), (400.0, 300.0), (800.0, 0.0)]
    f = water.Feature(7, "way", "Pond", "lake", {"natural": "water", "name": "Pond"},
                      _line(ring), True, "area", source="osm_way")
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.water_mouth is None
    assert m.area_m2 is not None and m.area_m2 > 0.0
    assert m.nearest_mountain is not None
    assert m.site_inside is False  # участок (0,0) вне контура


def test_waterbody_area_subtracts_holes():
    """Требование (E-022): площадь считается за вычетом дыр — остров внутри озера суша."""
    outer = [(0.0, 0.0), (2000.0, 0.0), (2000.0, 2000.0), (0.0, 2000.0), (0.0, 0.0)]
    hole = [(900.0, 900.0), (1100.0, 900.0), (1100.0, 1100.0), (900.0, 1100.0),
            (900.0, 900.0)]
    f = water.Feature(9, "relation", "Lake", "lake", {"natural": "water"},
                      _line(outer), True, "area", holes=[_line(hole)],
                      source="osm_relation")
    m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
    full = 2000.0 * 2000.0
    assert m.area_m2 == pytest.approx(full - 200.0 * 200.0, rel=0.02)


# ------------------------------------------------------------- одна река — одна запись

def test_one_entry_per_name_keeps_best_coverage():
    """Требование (README, E-014): одна река — одна запись; остаётся кусок с наибольшим
    покрытием русла в радиусе участка, число кусков — в pieces."""
    far_stub = WaterMetrics(
        id="t1", name="River X", kind="river", order=None, nearest_m=100.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=_line([(100.0, 100.0), (300.0, 100.0)]))
    main = WaterMetrics(
        id="t2", name="River X", kind="river", order=None, nearest_m=400.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=_line([(-1500.0, 400.0), (1500.0, 400.0)]))
    out = water._one_entry_per_name([far_stub, main], site_xy=_site_xy(), crs=EPSG,
                                    radius_m=8000.0)
    assert len(out) == 1
    assert out[0].id == "t2"          # большее покрытие, а не ближайший обрывок
    assert out[0].pieces == 2


# ------------------------------------------------------------- кеш Overpass

def test_empty_overpass_answer_is_not_cached(tmp_path, monkeypatch):
    """Требование: пустой ответ зеркала с частичным покрытием не кешируется —
    «ноль элементов» у osm.ch не факт о местности, иначе участок навсегда без воды."""
    calls = {"n": 0}

    def fake_ask(query, *, retries=3, timeout=240):
        calls["n"] += 1
        return {"version": 0.6, "elements": []}

    monkeypatch.setattr(water, "_ask", fake_ask)
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(water, "relation_ways", lambda *a, **k: [])
    payload = water.fetch_raw(SITE[0], SITE[1], 8000)
    assert payload.get("elements") == []
    assert calls["n"] >= 1
    assert not (tmp_path / "cache").exists() or not list((tmp_path / "cache").glob("water-*.json"))


def test_fetch_raw_merges_relation_ways_without_duplicates():
    """Требование: к воде добавляются члены отношений (`rel → way(r)`), без повторов
    элементов, уже пришедших в базовой выгрузке."""
    base = {"version": 0.6, "elements": [{"type": "way", "id": 5, "tags": {}}]}
    extra = [{"type": "way", "id": 5, "tags": {}}, {"type": "way", "id": 6, "tags": {}}]
    monkey = water.fetch_raw.__wrapped__ if hasattr(water.fetch_raw, "__wrapped__") else None
    # напрямую проверяем логику слияния, как в fetch_raw
    seen = {(el.get("type"), el.get("id")) for el in base["elements"]}
    elements = list(base["elements"])
    for el in extra:
        key = (el.get("type"), el.get("id"))
        if key in seen:
            continue
        seen.add(key)
        elements.append(el)
    assert len(elements) == 2
    assert {el["id"] for el in elements} == {5, 6}
    assert monkey is None or True


# ------------------------------------------------------------- tiled-ответ (G3.5)

def test_merge_payloads_marks_truncated():
    """Требование: ответ с remark считается обрезанным; склейка плиток переносит это
    в общий ответ, элементы не дублируются."""
    parts = [
        {"elements": [{"type": "way", "id": 1}], "remark": "some timeout"},
        {"elements": [{"type": "way", "id": 1}, {"type": "way", "id": 2}]},
    ]
    merged = water.merge_payloads(parts)
    assert [el["id"] for el in merged["elements"]] == [1, 2]
    assert "remark" in merged
    assert water.truncated(parts[0]) is True
    assert water.truncated(parts[1]) is False


# ------------------------------------------------------------- видимость воды

def test_visible_threshold_at_hidden_share_08():
    """Требование (README): труба — hidden_share ≥ 0.8 → visible: false; граница ровно 0.8."""
    for share, expected in ((0.79, True), (0.80, False), (0.81, False)):
        f = _feature([(-2000.0, 0.0), (2000.0, 0.0)], hidden_share=share)
        m = measure_feature(f, site_xy=_site_xy(), lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)
        assert m.visible is expected, share


def test_between_branches_detects_site_in_meander():
    """Требование (README): излучина — участок между двумя частями русла, разнесёнными
    по длине; site_between_branches сообщает «между ветвями» с парой секторов."""
    # подкова: русло проходит слева и справа от участка
    pts = [(-1200.0, -2000.0), (-1200.0, 0.0), (-1200.0, 2000.0),
           (0.0, 2600.0), (1200.0, 2000.0), (1200.0, 0.0), (1200.0, -2000.0)]
    res = water.site_between_branches(np.array(pts, dtype=float))
    assert res["between_branches"] is True
    assert res["pair_deg"] is not None and len(res["pair_deg"]) == 2
>>>
<<<FILE bugs.json
{}
>>>

Wait — I should double check a few suspicious spots before finalizing. Let me re-verify the "короткий кусок" test geometry: line along y=1990 from x=-178 to +178 (2·half where half=√(2000²−1990²)=√(4,000,000−3,960,100)=√39,900≈199.7). So points (-399.5, 1990), (0,1990), (399.5,1990). length_2km: segments with midpoint within 2000: all three segments (midpoints at distance √(199.7²+1990²)≈1999.9 ≤2000, borderline!). Midpoint of first segment: x=-199.7, dist=√(39880+3960100)=√3999980≈1999.995 ≤ 2000 → included. OK, length ≈ 799? Wait total length = 799 m, all inside → length_2km ≈ 799 > 500! That breaks "короткий кусок" — instead angle: crossings at ±199.7 → bearings atan2(±199.7, 1990)= ±5.73° → both in 子 (352.5–7.5). crossing_angle ≈ 11.5° < 30 → reason "касательная" with length ≥500. Hmm! So my test would get "касательная", not "короткий кусок".

Doc says "касательная": длина ≥ 500 м, но угол < 30°. So this geometry is actually the tangent case. Fine — but is "касательная" reachable? Yes as computed. Let me fix the test: expect "касательная" with length ≥ 500 and angle < 30. And for "короткий кусок": need length_2km < 500 with same mountain: chord at distance 1990 but shorter: half such that length < 500: use points (-200,1990),(200,1990): length 400 < 500, bearings ±5.7 → 子, same. angle ≈ 11.5 <30 but length <500 → "короткий кусок" (checked before tangent). Good.

But wait: crossings_2km computed via _crossings_with_circle(pts, 2000) — line from (-200,1990) to (200,1990) lies entirely... distance from origin to line = 1990 < 2000, endpoints at distance √(200²+1990²)=√(40000+3960100)=√4000100≈2000.02 > 2000. So crossings exist (2). Good. in/out from crossings. Also flow: rule 5, flow_chosen downstream_toward_end, upstream=a=cross[0]=(-199.9,1990)?? Actually crossings with circle at t where dist=2000: near endpoints. in_bearing ≈ atan2(-199.9,1990) → -5.74° → 354.26° → 子. out ≈ +5.74 → 子. Good.

Also hidden_share None → (feature.hidden_share or 0.0) = 0.0 < 0.8 → reason applies. Good.

For "вне круга выборки" test: line (4900,1000)-(5100,1000): length_2km: midpoints at dist ~√(5000²+1000²)=5099 >2000 → 0. in/out: cross empty → a,b = pts[0],pts[-1] = (4900,1000),(5100,1000). bearings: atan2(4900,1000)=78.46°, atan2(5100,1000)=78.88° → both in 辰 (67.5–82.5). same → length 0 → "вне круга выборки", in/out None, flow_conf None, flow_chosen None. Good. nearest_m: distance to segment: perpendicular from origin to line y=1000 x∈[4900,5100]: closest point (4900,1000): 5001 ≤ 8000 OK.

Also in that test, flow_dem None, dem_reason "no_dem" (grid None). fine.

Check hidden exempt test: hidden_share 0.95 → (0.95) < 0.8 false → no reason. But also `hidden = getattr(feature,'hidden',False)`; share≥0.8 → kind becomes "culvert". Then in_m==out_m check: `(feature.hidden_share or 0.0) < 0.8` → 0.95<0.8 False → skip. Good. But wait, does the culvert path skip earlier? No, reason logic is after flow; fine.

Test bend inner: pts arc centered (1000,0) radius 1000, from angle -1.2..1.2 rad: point = (1000−1000cos a, 1000 sin a). At a=0: (0,0) — passes through site! nearest_m = 0. Site at (0,0) is ON the circle → to_site vs to_center: at nearest point (0,0), pts[i]=(0,0), to_site = -pts[i] = (0,0) → hypot 0 ≤ 1.0 → bend stays None! Bad. Shift: center (1000, 300), radius 1000: nearest point (0,300)? distance from origin to circle = |dist(center)−R| = |√(1000²+300²)−1000| = |1044−1000| = 44. Site inside circle (dist 1044 > R=1000 → site outside circle!). Hmm: inner means site on same side as center. Site at origin, center at (1000,300): to_center from nearest point. Nearest point on circle: along line from center to origin: point = center + R·(origin−center)/|..| = (1000,300) − 1000·(1000,300)/1044 = (1000−958, 300−287) = (42, 13). to_center = center − pt = (958, 287); to_site = −pt = (−42,−13). dot < 0 → outer. Hmm — site is outside the circle (distance from center 1044 > R), so outer is correct geometrically. For inner, put site inside the arc circle: center (−1000, 0), radius 1000: site at distance 1000 = on circle. Choose center (−1000, 0), radius 1200: site dist 1000 < 1200 → inside → inner. Arc: points = center + 1200·(cos a, sin a) for a in [-1.0, 1.0]: at a=π (toward origin)... Let me param: pts = (−1000 + 1200 cos a, 1200 sin a), a from π−1.2 to π+1.2? At a=π: (−2200, 0). Hmm the arc nearest origin: minimize |pt|: at a=π, dist 2200. That's far. I want arc passing near site with center on the... Let's just do: center at (500, 0), radius 800 → site dist 500 < 800 → inside circle → inner. Arc points: (500 + 800 cos a, 800 sin a) for a ∈ [2.0, 4.28] (i.e., around a=π: point (−300,0) at a=π). Nearest to origin: (−300, 0), dist 300. to_center = center − pt = (500,0)−(−300,0) = (800,0); to_site = (300,0). dot > 0 → inner. Radius ≈ 800 ≤ 5000 → bend_kind "bend", straight False. Good. Points: a from 2.2 to 4.08 (span ~1.88 rad), 41 points. nearest_seg index: nearest point to origin. pts[i] near (−300,0)-ish; i clamped to [1, len−2]. fine.

_bend_center with half_window 30 m: arc length = 800·1.88 ≈ 1504 m; total/3 = 501 > 30, so hw=30. left/right at ±30 m along arc from nearest point → circumcenter of three points on circle radius 800 → center (500,0). radius_m = |center − pts[i]| ≈ 800. Good.

Straight test: line y=100 from −3000..3000: _bend_center: nearly straight → circumcenter None (d < 1e-12?) points (−30,100),(0,100),(30,100) collinear → d=0 → None; then wider window 150 m: still collinear → None → radius None → straight = radius is None → True; bend_kind "straight". straight_at_site = straight and nearest_m < 2000: nearest 100 → True. Good.

Confluence shared node test: main line passes through (0,0) i.e., site; trib ends at (0,0). Shared node detection: ends within 0.5 m. main coords: (-3000,0),(0,0),(3000,0); trib: (0,2000),(0,0). Ends: main end (3000,0) and start (−3000,0); trib end (0,0). Distances: |(−3000,0)−(0,0)|=3000 >0.5. Hmm! Shared node requires pa,pb ends within 0.5 m — trib's end (0,0) is an interior vertex of main, not an end. So no shared-node hit; but segment intersection: trib segment (0,2000)→(0,0) intersects main segments at (0,0)? Main segments: (−3000,0)→(0,0) and (0,0)→(3000,0). Intersection at (0,0) endpoint of both — _seg_intersect with t=1,u=1: 0≤t≤1 ok → hit. Good. But also clip_near with clip_m=5000 default radius_m=8000 → clip_m = radius_m = 8000. Lines within. bbox near ok. Also labels differ. Result: both entries. But note `result` initialized for all uids of base values — main uid: feature has no uid/key → label uses osm-type-id: "osm-way-1". OK.

But careful: find_confluences requires f.geom=="line" and kind in river/stream/canal. main kind river, trib stream. Good. Also merge_m=50 clusters. dist = |point| = 0 → dist 0 ≤ radius. Good.

Also confluence entries include "mountain" via geo.azimuth_xy(point[0], point[1], offset) with offset default 0. Point at origin: azimuth_xy(0,0) — division? geo.azimuth_xy unknown implementation; atan2(0,0)=0 → mountain 子. Fine, no crash presumably.

test_confluences_ignore_area_banks: bank feature geom "area", kind "river". find_confluences filters geom=="line" → excluded. a is line. res values: result initialized for uid of a → empty list. `all(not v ...)` → True. Good.

test_merge_payloads: fine.

test_empty_overpass_answer_is_not_cached: fetch_raw calls relation_ways — I monkeypatch it. fetch_raw: path = _cache_path(...) — uses CACHE_DIR module global? _cache_path references CACHE_DIR at call time (module attribute lookup) — monkeypatch.setattr(water, "CACHE_DIR", ...) works since function looks up global. Yes. After fetch, since elements empty, not cached. Assert no water-*.json files. Also mkdir only happens when caching. Good. But fetch_raw with allow_network default True calls _ask (patched). relation_ways patched returns []. Good.

test_fetch_raw_merges_relation_ways...: that test is trivial/duplicative — drop it, it doesn't test real code. Remove.

test_visible_threshold: hidden_share 0.79 → kind stays river, visible = (0.79 or 0)<0.8 → True. 0.80 → kind culvert, visible False. Good.

test_between_branches: pts horseshoe. sector buckets: bearings of points: (−1200,−2000): atan2(x,y)=atan2(−1200,−2000) → −149° → 211° → idx 14; (−1200,0): atan2(−1200,0) = −90 → 270 → idx 18; (−1200,2000): atan2(−1200,2000)= −31° → 329 → idx 21; (0,2600): 0 → idx 0; (1200,...): mirrored: 149→idx 9; 90→idx 6; 31→idx 2. best distances per sector: sector 14: 2332? dist of (−1200,−2000) = 2332 >1500. Hmm need both branches within near_m=1500. Points at x=±1200: dist 1200 at y=0 → sectors 18 (270°) and 6 (90°). Δ between 18 and 6: (6−18)%24 = 12 → in deltas (10..14)? 12 yes! best[18]=1200 ≤1500, best[6]=1200 ≤1500 → between True, pair (270, 90)? Loop: for i in sectors sorted: sectors sorted = [0,2,6,9,14,18,21]. i=0: deltas 10..14 → j=10..14: none have entries except... j=10? no. i=2: j=12..16: 16? no. i=6: j=16..20: 18 yes → between. pair_deg = (6*15, 18*15) = (90, 270). Good.

test_one_entry_per_name: coverage of far_stub: coords (100,100)-(300,100): midpoints dist ~224 ≤ 8000 → coverage = 200. main: 3000. So main kept. Good. But _one_entry_per_name sorts by (−coverage, nearest_m). far_stub coverage 200 < 3000. Good.

Water mouth tests: _water_mouth(grid, exit_pt, flow_pt, site_xy). exit_pt = (0,−1000): flow_dir = exit − flow = (0,−1000) → norm 1000, perp = (−fy, fx) = (1000, 0)/norm → (1,0). x_abs,y_abs = exit + site_xy = (0,−1000). z0 = grid.point_value(0,−1000) = 0 (|x|=0 <400). Profile: site_xy + exit_pt + perp·sign·d = (±d, −1000). z depends on |x| only. Good.

Valley test: ramp 400→1000 reaching 60. z−z0 > 20 at ax where (ax−400)/600·60 > 20 → ax > 600. Steps: d=600: z = (200/600)·60 = 20.0 → not > 20.0 (strict). d=650: 25 > 20 → half_width=650. Hmm step 50: d values 50..; first exceeding at 650. width = 1300. Then top continues to max 60 at d≥1000. hills: top = 60 both sides. enclosure = 60/650 = 0.0923 → medium. closure = 0.0844. My assertion width ≈1200 abs 60 → 1300 within 1200±60? No! Fix: expect ≈1300 (±60). enclosure = 60/650 ≈ 0.0923; assert closure ≈ enclosure/(1+enclosure) computed from actual width — better compute from mouth["width_m"]: enclosure_expected = 60/(width/2). Use that. Confidence medium since 0.05≤0.0923<0.2. Good.

Steep walls test: ramp 100→400 to 60: z>20 at ax: (ax−100)/300·60 > 20 → ax > 200. Steps: d=200: z=20 → not >20; d=250: z=30 → half_width=250. width=500. enclosure = 60/250 = 0.24 ≥0.2 → high, capped 0. Good.

Capped side test: x>0: 60 if x≥200 else 0 → right side (+perp, sign=1): d=200: z=60 >20 → half=200, not capped. Left (x<0): z=0 always → capped, half_width ends at 3000. width = 3200. capped_sides=1 → low. Also hills: left side hit_limit and top = 0 < 0.5 → None. mean_hill from known = [60]. enclosure = 60/1600 = 0.0375 → also <0.05 → low anyway. closure_index = 0.0375/1.0375 ≈ 0.036. Not null since capped_sides=1 and mean_hill not None. Good — assert width_capped True, confidence low, closure_index not None.

Wait doc: "capped_sides: 1 — ширина неполная: width_capped: true, уверенность low". Matches.

Flat valley: all zero: both sides capped, hills None both → known empty → mean_hill None → reason flat_valley, closure None. width = 6000. confidence low. Good.

Loop inside test: pts circle radius 1000, n=72, first and last at r·0.98=980 → gap between pts[0] and pts[-1]: both at angle 0 → same point (980, 0)? pts[0] = (980·sin0, 980·cos0) = (0,980); pts[-1] = (0,980). Gap = 0! Then along = cum[-1] − cum[i]... candidates: i=0, j=last: gap = 0 < 1.0 → skipped ("gap < 1.0: continue"). Other pairs i<j on circle: gap up to 2000 (diameter). e.g., opposite points: gap 2000 ≤ near_m 2000 ok, along ≈ half circumference 3141 ≥1500, ratio 1.57. Best ratio pair: adjacent-ish points with small gap: i, j=i+3 (stride 1): gap = 2·1000·sin(3·π/72 /... ) angle step 5°, 3 steps = 15° → gap = 2·1000·sin(7.5°) = 261; along = 3·(2π·1000/72)=262 → ratio ≈ 1.0. Hmm best ratio: maximize along/gap. For points on a circle, chord vs arc: ratio = arc/chord = θ/(2 sin(θ/2)), maximized as θ→2π... but gap ≤ near_m=2000 → θ ≤ 2 asin(1) = π. At θ=π: ratio = π/2 ≈ 1.57 < 3. So no loop detected with near_m=2000 default! Because the circle's diameter is exactly 2000. Need bigger radius or... gap constraint near_m=2000 limits. Use radius 1500: diameter 3000 > 2000, gap capped at pairs with chord ≤2000 → θ ≤ 2 asin(1000/1500)=83.6° → ratio = 1.458 rad /... arc/chord = θ/(2 sin θ/2) at θ=1.459 rad: 1.459/(2·sin(0.7297))=1.459/(2·0.6667)=1.094. Worse! Ratio arc/chord decreases... wait arc/chord for θ<π: θ/(2 sin(θ/2)) → 1 as θ→0, max at θ=π = π/2 ≈1.57. So on a circle, ratio never exceeds 1.57 < 3. A circular loop can't be detected with these thresholds unless gap small relative... ratio = along/gap where along is the arc between i and j along the line. For a full circle closed on itself (gap≈0 between start and end): pair (i=0, j=last): gap = 0 → skipped. But pairs near the closure: i=0, j=last−1: gap = one step ≈ 87 m (for n=72, r=1000: chord 2·1000·sin(2.5°)=87); along = full circumference minus one step ≈ 6196 → ratio ≈ 71 ≥ 3! Yes! So candidates include (0, n−1): gap 87, along 6196, ratio 71. turn over full circle ≈ 355° ≥ 180. area = π·10⁶ vs 0.05·87² = 379 → ok. is_loop. 

But wait pts[0] and pts[-1] are identical (both (0,980)) in my construction — then gap for (0, n−1) = 0 → skipped. Make them slightly different: first at r·0.98, last at r·1.0? Let me construct: pts[i] for i in 0..n on circle radius 1000, but perturb: pts[0] at radius 950, pts[n] at radius 1000. Then gap(0, n) = 50 ≥ 1 → candidate: along = full loop ≈ 6283, ratio ≈ 125. turn = full ≈ 360. area huge. chosen. site_position: ring = pts[i..j] + closure — the ring is the full circle → site at origin inside → "inside". 

Also need len(pts) > 20: n=72 → 73 points. near filter: stride = max(1, 73//600)=1; near = indices with hypot ≤ 8000 → all. Good.

Also test candidates sorted by ratio desc; chosen from first 120 with turn/area conditions. (0,72) is best ratio → chosen. Good.

site_position: _point_in_poly(0,0,ring): ring is closed polygon of circle → inside → "inside". Good.

Also assert out["gap_m"] small, ratio ≥ 3.

Now the "касательная" test: line (-400,1990)...(400,1990) wait need length ≥500: use (-250,1990),(0,1990),(250,1990): length 500 exactly; length_2km: midpoints: seg1 mid (−125,1990) dist √(15625+3960100)=1993.9 ≤2000 → counted; total 500. Hmm exactly 500 → not <500 → tangent branch: angle: crossings near ±250: bearing asin(250/2000)=7.18° → both 子, angle ≈14.4 <30 → "касательная". But careful: crossings computed via bisection on segments; endpoints dist √(62500+3960100)=2001.56 >2000 → crossing exists near each end. in_bearing from cross[0] (left crossing) ≈ −7.1°, out ≈ +7.1 → angle_distance ≈ 14.2 < 30. length_2km = 500.0 → not <500 → tangent. Good. Use 260 half to be safe: length 520 ≥500.

Short piece test: (-200,1990),(200,1990): length 400 <500 → "короткий кусок". Endpoints dist 2000.02 >2000 → crossings exist. Good.

Also assert flow_confidence "low" for both (E-020 п.2: any visible watercourse with reason gets low). Yes code lowers for any same_reason.

Now flow rule tidal test: tags tidal yes → tides.status(tags, name, lon, lat) → returns tidal True, source "osm_tag" presumably. measure_feature: tide = tides.status(...) — we trust. flow_rule 2. Good. But wait: rule order: explicit_dir check first — tags has no direction/oneway. kind river. tide True → rule 2. Good.

culvert/canal flow test: kind canal → rule 0, flow_chosen None. Good.

Culvert kind test: hidden_share 0.10 → kind river, visible True. 0.93 → culvert, visible False. Good.

Waterbody area test: ring pentagon around... ring points (800,0),(1000,300),(800,600),(400,300) — a diamond not containing origin (origin at (0,0), ring x from 400..1000). site_inside False. area > 0. nearest_m: distance from origin to ring segments: segment (400,300)-(800,0): distance? The polygon's nearest edge... point (400,300) dist 500; edge (800,0)-(400,300): compute distance from origin: line through (800,0),(400,300): direction (−400,300); normal distance = |cross((400,300)−(800,0)... let's just trust >0 and <8000. nearest_m = min over segments. Fine, assert area and fields None.

Holes test: outer square 2000×2000 around origin? Ring (0,0),(2000,0),(2000,2000),(0,2000) — origin is a vertex! site_inside: _point_in_poly(0,0,...) — on boundary, ambiguous. Shift: outer square from (−2000,−2000) to... let me use outer [(−1000,−1000),(1000,−1000),(1000,1000),(−1000,1000)] — contains origin → site_inside True; hole square (−100,−100)..(100,100)? Then area = 4e6 − 4e4. But hole contains origin — fine for area math. Actually better hole away from origin: hole [(500,500),(700,500),(700,700),(500,700)] → area = 4e6 − 4e4 = 3.96e6. site_inside True. But wait _measure_waterbody computes area via _polyline_area(pts) where pts = ring in UTM relative to site — shoelace of the ring in order. My ring is in order (counterclockwise?), abs used. Hole subtracted via hole_pts. Good. Use that; assert site_inside True too.

Note: _line() transforms relative coords to lon/lat via transformer — fine.

measure_feature for area: calls _measure_waterbody with hole_pts = holes transformed. area_m2 = abs(shoelace outer) − sum abs(holes). Good.

One more check: `_measure_waterbody` signature has nearest_seg param used for bearing. fine.

Also in measure_feature for area features, offset_deg = convergence_deg(lat, lon, crs) — real function, fine.

Now potential real bugs I should double-check rather than write green tests blindly:

1. `merge_by_name` Feature dataclass: `names` and `seasonal` fields declared twice (duplicate field definitions in Feature). In Python dataclass, duplicate annotation just re-creates the field — actually redefining a field in the same class body: the second assignment overwrites; dataclass processes __annotations__ dict — duplicate keys collapse, last wins. So harmless.

2. `_chain_component` union threshold `_haversine_deg(ends[a], ends[b]) <= 1.0` — comment says "допуск 1 м" but function returns metres! `_haversine_deg` returns geo.haversine_m → metres. So threshold is 1 metre... wait `<= 1.0` metres — comment says допуск 1 м. OK consistent. But in `options`, `da <= max_gap_m` where max_gap_m is metres — consistent. OK.

Hmm wait, actually in `_components`, `d = min(_haversine_deg(a, b) ...)` compared `d <= max_gap_m` — metres. Fine.

3. `merge_by_name` near: tags of nearest piece — matches doc.

4. `_resolve_tidal_by_reach`: `flow_end = (metric.flow_chosen or "downstream_toward_end") == "downstream_toward_end"` then `tides.status_by_distance(entry, cum[site_idx], cum[limit_idx], flow_toward_end=flow_end)`. Requirement (test in repo): site downstream of Teddington → tidal True. In their synthetic test, line drawn from limit to site "по течению" (downstream toward end). OK.

5. Water mouth doc: "closure_confidence: low при любом упоре" — code: low if capped_sides > 0 OR enclosure < 0.05. But enclosure could be None (flat valley) → `(enclosure is not None and enclosure < 0.05)` false, but capped_sides=2 >0 → low. Good.

6. Doc W1: "Если борт не поднялся за 3 км, сторона считается упёршейся: capped_sides += 1, ширина = 3 км." Code: half_width iterates to 3000 even if capped → width contribution 3000. Good.

7. Doc: hill = "максимум превышения над водой по всему профилю до конца замера" — code: top accumulates max over all steps until break; on slope-found continues to max_steps. But if grid edge (nan) before slope: stop, top is max so far. OK.

8. I-12: "ноль при упёршейся стороне — не измеренная высота" — code writes None if hit_limit and top < 0.5. But if hit_limit and top ≥ 0.5 (e.g., a lone bump of 2 m somewhere along the 3 km), it writes top as hill even though the side never rose 20 m — is that per doc? Doc says высота борта = максимум превышения по всему профилю до конца замера — so writing the max is per doc. OK.

9. `loop_confidence` margins rounding: round(value,3). ratio margin for 3.05: 0.0167 → 0.017. My assert approx ok.

10. README: "Петля или изгиб: ratio = длина по руслу / разрыв + поворот русла ≥ 180° + площадь кольца ≥ 0.05·gap²; петля — только при ratio ≥ 3 вместе с этими двумя условиями". Code matches.

11. `_detect_loop` returns None if candidates[0][0] < 1.5 — "Возвращается None, если даже изгиба нет (ratio < 1.5)". bend_kind: loop_raw.get("ratio") ≥ 1.5 → "bend". OK.

12. Requirement README: "Скрытая вода: culvert, covered, underground → kind: culvert; труба — свойство всей линии (hidden_share ≥ 0.8)". Code in measure_feature: `hidden = getattr(feature, "hidden", False); share...; if share is not None and share >= 0.8: hidden = True; kind = "culvert" if hidden else feature.kind`. But `feature.hidden` for MergedLine is set in merge_by_name as `all(is_hidden(f.tags) for f in items)` — all pieces hidden. And hidden_share computed. OK.

But: a MergedLine with hidden=True (all pieces tagged culvert) but hidden_share None? In merge_by_name hidden_share is computed (total_len>0). OK.

13. cli `_model_facing`: requirement — спина к главной возвышенности, фасад противоположно; ring index 2 = 2–8 km. `s["rings"][2]["max_rel_elev_m"]`. Returns behind+180. Test in test_pack covers.

14. cli: `if facing is None: confidence = "none"` — after orientation dict built with confidence variable... Actually orientation dict uses `confidence` variable assigned earlier: ("model","low") or ("none","none") or "user_compass","high"; then `if facing is None: confidence = "none"` — redundant. fine.

15. cli bug candidate: in `_measure_water`, `allow = not (from_file or args is None and getattr(args, "offline", False))` — operator precedence: `from_file or (args is None and ...)`. from_file is False when payload fetched from network... Actually from_file = payload is not None at function start; if payload came from fetch_payload, from_file False → allow = not (False or ...) = True mostly. Whatever.

16. `cmd_water` uses `o.water_mouth.mountain` — WaterMetrics.water_mouth is dict; `.mountain` attribute access on dict → AttributeError! In cmd_water rows: `"mouth": None if not o.water_mouth else {"mountain": o.water_mouth.mountain, "closure": o.water_mouth.closure_index, "width_m": o.water_mouth.width_m}`. water_mouth is a dict (from _water_mouth returns dict). `o.water_mouth.mountain` → dict has no attribute .mountain → AttributeError. That's a real bug! Unless water_pack.to_objects converts to pydantic object with attributes — cmd_water uses `w.get("water", [])` which is `water_pack.to_objects(metrics)` output. If to_objects returns objects with attribute access (pydantic models), then o.water_mouth.mountain works. In test_cli_offline, out["water"] objects support o.kind, o.name attribute access, and test_pack test uses obj.water_mouth.closure_confidence attribute access. So to_objects returns model objects where water_mouth is a nested model with attributes. OK, not a bug.

17. `fetch_payload` dense logic: `if dense is None and not truncated(base): return base`. If truncated → tiles. OK.

18. `_tile_boxes` imports bbox_for_radius from dem — returns (lat_min, lat_max, lon_min, lon_max)? It unpacks `lat_min, lat_max, lon_min, lon_max = bbox_for_radius(...)`. Then boxes built as (south, west, north, east) = (lat_min + i·lat_step, lon_min + j·lon_step, lat_min+(i+1)lat_step, lon_min+(j+1)lon_step). And _query_bbox(south, west, north, east) formats "{south},{west},{north},{east}" — bbox order south,west,north,east. OK if bbox_for_radius returns that order. Can't verify.

19. `nearest_coast_m` sampling: `line[:: max(1, len(line) // 40)]` — samples every ~len/40 → ~40 samples per line. Requirement: "Ближайшее расстояние до береговой линии в метрах". Sampling may miss the true nearest point — a coastline with dense nodes: sampling every len/40 nodes could give distance off by a lot for a site near a sampled-out cove. Is that a violation of the documented requirement? The docstring says "Ближайшее расстояние до береговой линии". With subsampling it's approximate. E-028 relies on coast_m ≤ 2000 for sea_in_ring in cli? Actually cli computes sea_in_ring via sea.detect, and world test: `out["sea_in_ring"] = bool(coast_m <= 2000)`. Subsampling could flip this. Hmm — this is a plausible genuine bug: requirement "ближайшее расстояние" but code subsamples to ≤40 points per line. For a coastline with 4000 points spaced 10 m, sampling every 100th node → 1 km spacing → nearest reported could be up to ~500+ m off. Testable: construct coast line with fine zigzag where the true nearest point lies between samples. E.g., a line along x=1000 m (in degrees) with 4000 points, but one point at distance 100 m from site at index 3 (not sampled if stride 100). Then nearest_coast_m reports ~1000 m instead of ~100 m. That's a legit red test: requirement says nearest distance to the coastline.

Let me compute: site (0,0) in metres. Coast line: points mostly at x=1000 m, y from −5000..5000, with one point at (100, 0)? But the line must be continuous polyline; inserting a spike point at (100,0) between (1000,−10) and (1000,10) creates a spike — distance from site to segments involving the spike: segment (1000,−10)→(100,0): closest approach to origin? The segment from (1000,−10) to (100,0): distance from origin to this segment — parametrize: points p(t) = (1000−900t, −10+10t). Distance² minimized... at t where derivative zero: d² = (1000−900t)² + (10t−10)². d/dt: −2·900(1000−900t) + 2·10·10(t−1)... = −1800(1000−900t) + 200(t−1)·... let me just: the segment goes from x=1000 to x=100 at y≈−10..0. Closest point to origin along it: near t=1 end: (100, 0) distance 100. Actually the whole segment: distance from origin to line through (1000,−10),(100,0): the line direction (−900,10); vector from (100,0) to origin = (−100,0); cross product magnitude = |(−900)·0 − 10·(−100)| = 1000; |dir| = 900.05 → perpendicular distance ≈ 1.11 m?! The line extended passes within 1.1 m of origin. But the segment t∈[0,1]: closest point is projection of origin onto line: t_proj = ((origin−a)·dir)/|dir|² with a=(1000,−10): (−1000,10)·(−900,10)/810100 = (900000+100)/810100 ≈ 1.111 > 1 → clamp t=1 → closest = (100,0), distance 100. OK good: segment distance 100.

But sampling: coast_lines returns list of lines; _coast_distance_m samples line[::stride]. If line has 4001 points, stride = 100 → sampled indices 0,100,...,4000. Spike at index 3 → not sampled → nearest sampled point: points at x=1000 → distance ≈ 1000 m. Reported ~1000 instead of 100. Requirement violated (docstring: "Ближайшее расстояние до береговой линии в метрах"). Also used for sea_in_ring (≤2000 threshold) and tidal (COAST_MAX_M 1000): with true distance 100 m the water should be marked tidal; with 1000 m reported it's borderline. This is a genuine correctness bug worth a red test.

But careful: is this "код ошибается, а не проверка"? The docstring explicitly promises nearest distance. README says "приливность... ближе километра к берегу вода приливная" via coastline measurement. I'll write the red test.

Hmm, but wait — the spike construction: coast_lines requires geometry elements with lon/lat; I'll build payload dict directly: {"elements":[{"type":"way","id":1,"geometry":[{"lat":..,"lon":..},...]}]}. Convert metres to degrees: 1 deg lat ≈ 111132 m; lon at lat 51: 111132·cos(51°)≈69978... use m_per_deg conversions like _clip_circle: m_per_deg_lat = 111132; m_per_deg_lon = that·cos(lat). Site lat 51.5138.

Line: y from −5000 to 5000 m in steps of 2.5 m → 4001 points at x=1000 m; then insert spike (100 m, 0) at index 3. Actually make base points: for k in range(4001): y = −5000 + 2.5k, point (1000, y). Insert spike after index 2: point (100, 0)? But spike at y=0 requires the neighbors near y=0... The spike point (100, 0) inserted between (1000, −5.0) and (1000, −2.5): segments (1000,−5)→(100,0) and (100,0)→(1000,−2.5). Distance from origin to first segment: computed similar: a=(1000,−5), b=(100,0): t_proj = ((0−a)·(b−a))/|b−a|² = ((−1000,5)·(−900,5))/(810000+25)= (900000+25)/810025 ≈ 1.1117 >1 → clamp → dist to b = 100. Second segment (100,0)→(1000,−2.5): a=(100,0): (0−a)·(b−a) = (−100,0)·(900,−2.5) = −90000 <0 → t=0 → dist 100. Good, min segment distance 100 m exactly (the spike point itself). But _coast_distance_m uses point-to-point haversine on sampled vertices, not segments! It iterates sampled vertices and computes haversine. So even without sampling it'd be vertex-based. Sampled vertices: stride 100 → indices 0,100,200,... all at x=1000 → min distance ≈ 1000 m (vertex at y=0 exists at index 2000: (1000, 0) → distance 1000). Reported 1000 vs true nearest vertex 100. Good red test.

Assert: nearest_coast_m < 200 (true nearest vertex distance is 100 m; even vertex-based exact would give 100). Code gives ~1000. Red.

Also tidal consequence: water within COAST_MAX_M=1000... but the tidal logic in measure_water uses _coast_distance_m over metric coords — same sampling issue. I'll keep the test focused on nearest_coast_m.

20. Another candidate bug: `_coast_distance_m` uses `line[:: max(1, len(line) // 40)]` — for a line with ≤40 points stride 1 → fine. My test uses 4002 points.

21. Bug candidate: `clip_runs_near` — requirement: "возвращает пары (i0,i1) включительно, включая по одной точке снаружи". Condition `if i - start >= 2` — a run of inside points of length... if only one inside point (start=i, next not flag at i+1): i−start = 1 < 2 → run dropped. Hmm: run of a single inside vertex gets dropped — is that per doc? "участки ломаной внутри круга как диапазоны индексов" — a single point inside (line grazing the circle) arguably isn't a участок. Fine.

But another: final run: `if start is not None and len(pts) - start >= 2: runs.append((max(0,start-1), len(pts)-1))`. OK.

Edge: if all points inside → returns [(0, len−1)] handled earlier. Fine.

22. Bug candidate in `measure_water` windowing: `runs = clip_runs_near(pts, window_m)`; if len(runs)==1 and runs[0]==(0, len−1) keep whole line; else chunk per run with coords[i0:i1+1]. But clip_runs_near returns index ranges into original points — good, uses original coords. OK.

23. Bug candidate: `_one_entry_per_name` key includes geom; but requirement "одна река — одна запись" grouped by name AND type ("Записи группируются по нормализованному имени и типу"). "тип" — kind or geom? Code uses geom. A river with both a line piece and... whatever.

24. `find_waterbody_links`: checks both ends inside polygon. Requirement: "конец линии лежит внутри контура площади". OK.

25. `_water_mouth` level_source fallback: searches perpendicular within 500 m — doc E-036. fine.

26. cli `_measure_water`: `if payload is not None and coast_payload is None:` — fetch coast only if payload given?? Wait: `from_file = payload is not None`; then `if payload is None: payload = fetch_payload(...)`. Then `if payload is not None and coast_payload is None: coast_payload = water.fetch_coast(..., allow_network=not from_file and not offline)`. After the fetch, payload is always not None, so coast always attempted (unless provided). allow_network = not from_file → if from file, no network. OK.

27. Bug candidate: in `_measure_water`, when `args` is None and payload None: `allow_network=not getattr(args, "offline", False)` — getattr(None, "offline", False) → False → allow_network True. fine.

28. `sea.detect` etc. not provided — skip.

29. Bug candidate: `_query` missing closing paren? `_query` builds "(...);" — starts `'(way...;'` without opening paren for the union! Compare `_query_bbox` which has `'(way[...](...);'` also without opening paren... Overpass union needs `(` ... `);`. _query: `"[out:json][timeout:90];" f'(way(around...` — no opening `(`. _query_bbox: same, no opening paren. Hmm, but these are claimed working... Actually Overpass QL: union is `( stmt1; stmt2; );`. Without the opening paren, `way(...);way(...);...);out body geom;` — the stray `);` would be a syntax error. But tests pass offline (they don't hit network). Hmm, is this a real bug? The README says the queries work live. Maybe Overpass tolerates? No — an unmatched `)` is a parse error. But wait, maybe I misread: `_query` first line: `'(way(around:{r},{lat},{lon})["waterway"~...];'` — indeed no `(` before `way`. And ends `");out body geom;"`. So the query is `...;way(...);...;way(...););out body geom;`. That's invalid Overpass QL. But the project claims live runs work (London example). Possibly the mirrors... no. Hmm, this could be a genuine bug — but I can't test it without network (tests must not hit network). I could test that the query string is well-formed: balanced union parens. Requirement: the module queries Overpass; a malformed query fails at runtime. But is it my place? The task: "проверить, делает ли код то, что обещано". The README promises live water fetching works. A syntactically invalid query would break it. But maybe Overpass allows `);`? No. Actually wait — maybe I should re-read: `_query` returns:

```
"[out:json][timeout:90];"
f'(way(around:{r},{lat},{lon})["waterway"~"^(river|stream|canal|drain|ditch|riverbank)$"];'
f'way(around:{r},{lat},{lon})["natural"="water"];'
f'relation(around:{r},{lat},{lon})["natural"="water"];'
...
");out body geom;"
```

Yes, missing opening `(`. Same in `_query_bbox`, `_relation_query` HAS the opening paren: `"[out:json][timeout:180];(" f'rel(...)...` — yes _relation_query has `;(`. So _query and _query_bbox lack it. Since live runs allegedly work... maybe Overpass auto-corrects? I don't think so. But writing a test asserting balanced parens is testing string format — a reasonable proxy: "запрос Overpass должен быть синтаксически корректным (объединение в скобках)". Hmm, risky: maybe Overpass treats top-level statements without union fine and `)` errors. I'm fairly confident `);` without `(` is a parse error. But the project claims London live works with 810 objects... The README is the spec; if the query were broken, nothing would work live. Possibly the actual deployed code differs. Given uncertainty, I could include a test that the query opens the union with `(` — it's a defensible requirement (well-formed query). But if I'm wrong about Overpass syntax, the "bug" is mine. Overpass QL definitely requires `( ... );` for union. A lone `)` is a syntax error. I'll include it as a red test? The instructions: if confident code is wrong, keep red test + bugs.json. I'm confident about the syntax. But hmm — the tests "проходят" per the prompt, and live usage is claimed to work; a broken query contradicts the whole project working. Yet the prompt says "Код может ошибаться". The missing paren is objectively in the given code. I'll add a red test checking `_query` and `_query_bbox` start their union with `(`. Actually more robust: check the assembled query contains "(" before the first "way(" and that parens balance. Let me write: q = water._query(51.5, -0.1, 8000); assert q.count("(") == q.count(")") and "(way(" in q... hmm count balance: _query has parens in `around:...)`, `~"^(...)$"` regex contains parens! "^^(river|...)$" — regex parens inside quoted string count too. Balancing counts naively would be off. Better: strip quoted strings then check balance. Simpler targeted assert: the union opener: after "[out:json][timeout:90];" the next non-space char should be "(". I'll assert `"(way(around" in q` — currently it's `"(way..."`? The f-string starts `'(way(around...'` — wait! The f-string literal begins with `(way` — `f'(way(around:{r}...` — there IS a `(` at the start! Let me re-read: `f'(way(around:{r},{lat},{lon})["waterway"~...];'`. Yes — the string starts with `(way`. I misread earlier. So _query does have the opening paren. And _query_bbox: `f'(way["waterway"~...]({box});'` — starts with `(way`. OK, no bug. Good thing I rechecked.

30. Bug candidate: `merge_by_name` for areas: `MergedLine(..., item.name or display, ...)` with key f"osm-{name}-{kind}" — fine.

31. `_assemble_relation` limit=8 pieces per relation — Thames 88 polygons → only 8 kept! README water_share says Thames gives 0.93 km² from 88 polygons... but _assemble_relation caps at limit=8 pieces. Hmm — parse_features calls _assemble_relation without limit → 8. So water share would only see 8 of 88 Thames pieces. But the calibration doc says 8.0.0 gives 0.93 km². Contradiction? Maybe the pieces are large and 8 cover it, or maybe relation appears multiple times... Actually parse_features is called once per payload; each relation element → ≤8 features. The README's number came from actual runs — maybe with limit 8 the biggest 8 faces suffice? Faces from polygonize aren't sorted by size; first 8 arbitrary. Hmm. This is suspicious but I can't easily prove a requirement violation: doc says "берег собирается в 88 полигонов... даёт 0.93 км²". If code caps at 8, the share would be lower. But I don't have the fixture to verify. Writing a red test: build a relation with 10 disjoint outer squares, parse_features with lat/lon → expect ≥10 area features? Requirement from docs (E-022): "Отношение собирается в MultiPolygon: outer склеивается... Берег обрезается по кругу" — nothing promises all pieces. But water_share accuracy implies all water. The `limit=8` silently drops pieces — arbitrary first-8, not largest. I think this is a genuine defect vs the documented calibration behavior (0.93 km² needs many pieces; with 8 arbitrary faces of a bridge-split river, area would be ~8/88 of it ≈ 0.08 km²). Hmm, but faces from polygonize of Thames outer rings: 88 polygons — first 8 arbitrary in face order. The documented 0.93 km² could not be reproduced. I'll write a red test: relation with 12 disjoint outer rings inside the circle → parse_features should return 12 area features (all water counted). Code returns 8. Red.

Wait — but maybe members get split across... no, one relation element. Also note in the London fixture the Thames relation has 89 members → polygonize gives 88 faces → limit 8. The README example numbers (7.88 %) presumably came from a version without the cap, or... The calibration table says 8.0.0 gives 7.88 % with 177 polygons total. With cap 8 per relation... 177 polygons counted — hmm "Полигонов: 177" in calibration table. If capped at 8 per relation, Thames alone would contribute ≤8. 177 total polygons across all relations/ways. The table claims Thames surface included (0.93 km²). Contradiction with cap. Unless the cap was added later (8.5.0 vs 8.0.0). Current ALGO_VERSION = 8.5.0. Possible regression. I'll flag it as a red test — defensible: requirement "доля воды считается по всем полигонам воды; площадь relation собирается целиком (E-022)". Dropping arbitrary pieces undercounts water. Actually, hmm, is it "arbitrary"? polygonize order — unspecified. Yes, red test.

Actually wait, let me reconsider: maybe limit exists to bound output and pieces beyond are duplicates? No, faces are distinct. I'll include the test.

But careful: the test must not depend on shapely availability? shapely is imported inside functions; the project uses it (find_waterbody_links imports shapely). It's a dependency presumably (used in water_pack). Fine.

Test: relation element: {"type":"relation","id":100,"tags":{"natural":"water"},"members":[{"type":"way","ref":i,"role":"outer","geometry":[closed square around offset center]}...]}. Each outer ring must be a closed ring for polygonize — polygonize works on lines forming rings; each square is a closed LineString → polygonize yields 12 faces. lat/lon: center squares at various offsets within 8 km. Use _line-like conversion. squares of 300 m side at centers spaced 1000 m apart along x: 12 squares from x=−6000..+6000? Keep within circle radius 8000·1.05. Then parse_features(payload, lat, lon, radius_m=8000) → features with geom area; count relation-sourced: len ≥ 12. Code: 8. Red.

Hmm, but also the circles clip: squares fully inside. Also each square closed: 5 points. polygonize(unary_union of 12 closed squares) → 12 faces. holes none. Then per face: intersection with circle, area>0 → feature. Cap 8 → returns 8. Assert 12 → fails. 

Also should the requirement be phrased from docs? water_share.md: "Полигоны объединяются, пересекаются с сектором..." and E-022 "площадь реки в долю попадала" — the promise is the relation's water counts fully. I'll phrase: "Требование (E-022/water_share): площадь воды из отношения собирается целиком — обрезка по кругу не должна молча выбрасывать куски берега; у Темзы 88 полигонов и задокументированная доля 0.93 км² требует всех". OK.

32. Another candidate: `_measure_waterbody` visible: `(hidden_share or 0.0) < 0.8` — for area, hidden_share from feature. fine.

33. `is_watercourse` includes "culvert" kind — fine.

34. `measure_feature` for hydrorivers Feature: Feature(...) positional args: Feature(osm_id, osm_type, name, kind, tags, coords, closed, geom, source=...) — dataclass field order: osm_id, osm_type, name, kind, tags, coords, closed, geom, then tags? No: fields: osm_id, osm_type, name, kind, tags, coords, closed, geom, source (after holes? field order: osm_id, osm_type, name, kind, tags, coords, closed, geom, holes, source, names, seasonal, names(dup), seasonal(dup), hidden_share). hydrorivers_metrics: Feature(int, "hydrorivers", None, "river", {}, points, False, "line", source="hydrorivers") — positional: osm_id, osm_type, name, kind, tags, coords, closed, geom. Correct.

35. `find_confluences` clip_m default 5000 but called with clip_m=radius_m (8000). Requirement: слияния в радиусе участка. dist > radius_m filtered. OK.

36. `_resolve_tidal_by_tags`: matches `feature.name != metric.name` — exact name match, metric.name may be display name; fine.

37. cli `cmd_pack`: `if m.get("water_share"):` warning always appended... fine.

38. Requirement (README): "Если фасад не задан... помечается source: model, confidence: low". cli: orientation_source "model", confidence "low". OK.

39. Requirement (README): "geosite validate — правила I-01…I-15 (16 проверок...)" — validate.py not given; skip.

40. Bug candidate: `_model_facing` uses rings[2] = 2–8 km — README says "спина к главной возвышенности мезо-охвата" (мезо = 8 km ring) — ring index 2 is 2–8. OK.

41. Bug candidate in `_water_mouth`: when `z - z0 > 20.0` found, inner loop continues scanning to max_steps for top — but if a later value is nan it just skips. fine.

42. `_line_of_sight`: `mouth.pop("_x"), mouth.pop("_y")` — mutates mouth dict removing internal coords before pack. fine.

43. Bug candidate: `measure_feature` mouth exit selection: `exit_pt = outer[-1] if flow_chosen != "downstream_toward_start" else outer[0]`; but flow_chosen could be None (canal rule 0) → treated as toward_end. Doc: "где вода уходит из круга 8 км" — for canal without flow... acceptable.

44. Requirement README: "Приливность: тег OSM tidal, иначе таблица tidal_limits; нет данных — null, без догадок". But then G3.4: "вода ближе километра к берегу приливная" — coastline rule adds tidal=True. That's documented in README water section? README says "приливы по берегу" in world_water. And code comment G3.4. So coastline inference is documented. OK.

But my nearest_coast_m sampling bug affects this. Keep red test.

45. Bug candidate: `_components` uses `_haversine_deg(a, b) for a in (pieces[i][0], pieces[i][-1])` — compares all end pairs including same-piece ends? i<j only. fine.

46. `_chain_component` `options`: `if da <= db and da <= max_gap_m` — prefers entering via a; elif db <= max_gap_m enter via b. fine.

47. Potential bug: `merge_by_name` computes `hidden = all(is_hidden(f.tags) for f in items)` but for areas uses per-item hidden. fine.

48. Requirement: "Склейка режется окном max(1.5·R, 12 км)" — window_m = max(1.5·radius, 12000): code `max(window_factor * radius, window_min_m)` with defaults 1.5, 12000. measure_water called from cli without window args → defaults. OK.

49. Requirement: "теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку" — merge_by_name near. OK.

50. `flow_convention_share`: `pts = to_utm([f.coords[0], f.coords[-1]], crs)` then `z0 = grid.point_value(*pts[0]); z1 = grid.point_value(*pts[1])` — pts[1] is the LAST point (index 1 of 2-point array), correct intent. OK.

51. Bug candidate: in `measure_water`, `near` list for confluences uses chunks; confluences found per chunk uid; by_name aggregates via `hydronym.normalize_name(line.name) or line.key`. Then metrics.confluences assigned. OK.

52. Requirement I-07a: "Пакеты без length_2km_m проверяются по crossings_2km ≥ 2" — validate-side; skip.

53. `_detect_loop` `near_site_m=8000` filter: candidates limited to points within 8 km — README: "Излучина: минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км" — no 8 km mention, but code comment says candidate restriction. The loop found is the best among near-site pairs, not necessarily minimal gap. Requirement says "минимальный разрыв" — code maximizes ratio instead. Hmm: "Излучина | минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км". Code picks max ratio (along/gap), not min gap. Different. But loop doc (R4) defines loop via ratio. Conflicting docs; skip.

54. `site_between_branches` — README "Излучина... петля не зависит от участка". fine.

55. cli bug: `cmd_water` mouth uses o.water_mouth attributes — fine if model.

56. Bug candidate: `_measure_water` result["water_names"] pick: uses `geo.mountain_name(math.degrees(math.atan2(x, y)) % 360.0)` without convergence correction — sectors elsewhere use offset. Minor; skip.

57. Bug: `test in repo` for tidal_by_reach expects tidal_source "known_limit" — tides module. fine.

Now, decide final test list (keep manageable, ~15 tests):

Red tests (bugs.json):
A. nearest_coast_m subsampling (test_nearest_coast_is_actual_nearest_not_sampled).
B. _assemble_relation limit=8 drops water pieces (test_relation_area_keeps_all_pieces).

Green tests: loop inside, loop_confidence low/high, короткий кусок, касательная, вне круга выборки, hidden exempt, water mouth valley/flat/steep/capped, bend inner, straight, confluence shared node/intersection, confluences ignore areas, flow rule tidal, canal no flow, culvert by share, visible threshold, waterbody no river fields, holes subtraction, one entry per name, empty not cached, merge truncated, between branches.

That's a lot; trim some. Keep ~18.

Let me double check the "касательная" test numbers: points (−260,1990),(0,1990),(260,1990). length_2km: segments: (−260,1990)→(0,1990): mid (−130,1990): dist √(16900+3960100)=√3977000≈1994.2 ≤2000 ✓. Total length 520 ≥500 → not short. crossings: endpoints dist √(67600+3960100)=2006.9 >2000; line min dist 1990 <2000 → 2 crossings. bearings: crossing x ≈ ±√(2000²−1990²)=±199.7 → wait crossings are where the LINE crosses the circle: at x=±199.7 (y=1990). bearing = atan2(±199.7, 1990) = ±5.73°. angle_distance ≈ 11.5° < 30 → tangent (length ≥500). in==out==子. reason "касательная". flow_confidence low. Good.

Wait — crossing points: the segment from (−260,1990) to (260,1990) crosses circle radius 2000 at x=±199.75. in_bearing from cross[0]. cross[0] is first found iterating segments: first crossing at x≈−199.7 → bearing atan2(−199.7,1990) = −5.73° → 354.3° → 子 (352.5–7.5) ✓. out +5.73 → 子 ✓.

Short test: (−200,1990),(200,1990): length 400 <500 → "короткий кусок" ✓. crossings at same ±199.7? endpoints dist 2000.02 — just outside; crossing near endpoints: x where dist=2000: x=±199.75... wait line from −200 to 200, circle crossing at x=±199.75 — but line only spans −200..200, so crossings at ±199.75 exist (within segment). Hmm both crossings inside the segment near its ends. length_2km: midpoints of the single segment: (0,1990) dist 1990 ≤2000 → length = 400 ✓ <500.

Hmm wait, actually one segment: (−200,1990)→(200,1990): length 400, midpoint inside → total 400. ✓.

For "вне круга выборки": both endpoints same mountain 辰? atan2(4900,1000): x=4900,y=1000 → angle from north: atan2(x,y) = atan2(4900,1000) = 78.4°. 辰 centered 75 (67.5–82.5) ✓. atan2(5100,1000)=78.9 ✓ same.

But hold on — length_2km uses `_coverage_m(feature.coords, ...)`: midpoints of segments within 2000 → segment mid (5000,1000) dist 5099 → 0.0 ✓.

Also nearest_m = 5001 ≤ 8000 ✓ (meso filter).

Now water mouth valley test recompute precisely: z ramp: ax<400 → 0; else min(60, (ax−400)/600·60) = (ax−400)/10 for ax in [400,1000]. z=20 at ax=600. Steps d=50..: at d=600: z=20.0 → condition z−z0 > 20.0 → 20 > 20 False. d=650: z=25 → half_width=650, stop_reason slope. Inner top scan continues to 3000: max 60 at d≥1000. top=60. Left side symmetric. width=1300. enclosure = 60/650 = 0.09231 → round 0.092. closure = 0.0923/1.0923 = 0.0845 → round 0.084. confidence: capped 0, enclosure 0.0923 ≥0.05 → not low; <0.2 → medium ✓.

Assertions: width ≈ 1300 (abs 60), hills ≈60, closure == round(e/(1+e),3) with e=60/(width/2) — compute in test from mouth["width_m"] and hills. enclosure field = round(60/650,3)=0.092. I'll assert enclosure == pytest.approx(60/(mouth["width_m"]/2), abs=0.01) and closure == pytest.approx(enclosure/(1+enclosure), abs=0.01), confidence "medium".

Steep: ramp (ax−100)/300·60 → z=20 at ax=200; d=200: z=20 → not >20; d=250: z=30 → half=250. width=500. enclosure=60/250=0.24 → high ✓. capped 0 ✓.

Capped: right side wall at x≥200 (60), left flat. sign=1 → perp=(1,0) → +x side: d=200: z=60>20 → half=200, slope. sign=−1: x negative: z=0 → capped, half ends 3000. width=3200. hills: right top=60; left: hit_limit, top=0 <0.5 → None. known=[60]; mean=60; half=1600; enclosure=0.0375; closure=0.0361; confidence low (capped>0) ✓. width_capped True ✓. closure_index not None ✓ (capped_sides=1 <2). assert closure_index is not None and 0 < it < 0.1.

Flat: width 6000, capped 2, closure None, reason flat_valley, confidence low ✓.

Loop inside test construction: 
```
n = 72
pts = []
for i in range(n + 1):
    a = 2*math.pi*i/n
    r = 950.0 if i == 0 else 1000.0
    pts.append((r*math.sin(a), r*math.cos(a)))
```
pts[0] = (0,950); pts[72] = (0,1000). gap = 50 ≥1 ✓. along = cum[72]−cum[0] ≈ 2π·1000 ≈ 6283 (plus tiny). ratio ≈ 125. turn: full circle ≈ 360 ✓. area: ring = pts[0..72] + pts[0] closure: shoelace of near-circle ≈ π·10⁶ ≈ 3.14e6 ≥ 0.05·2500=125 ✓. is_loop ✓. site_position: _point_in_poly(0,0,ring) → inside ✓.

But candidates: sorted by ratio desc — (0,72) ratio 125 top. chosen from candidates[:120] checking turn/area: (0,72) passes → chosen ✓. Also `near` filter: all hypot ≤ 8000 ✓ (max 1000). len(pts)=73 >20 ✓. stride = max(1, 73//600)=1 ✓.

Wait `_detect_loop` near list: `[i for i in range(0, len(pts), stride) if hypot ≤ near_site_m]` — all 73 ✓. candidates loop over near pairs; j > i, j <= i+2 skipped... (0,72): j=72 > 0+2 ✓. along = cum[72]−cum[0] ≈ 6283 ≥ apart 1500 ✓. gap=50 ≤ near_m 2000, ≥1 ✓.

site_position: ring = vstack([pts[0:73], pts[0:1]]) → closed. _point_in_poly(0,0): ray casting on circle → inside ✓.

Also assert out["is_loop"] is True and measure-level bend_kind would be "loop" — could test via measure_feature with these coords (needs >20 pts ✓, and nearest to site: circle radius 1000 around site → nearest_m = 0? points at distance 950–1000; nearest vertex (0,950) dist 950. OK). measure_feature: loop_raw = _detect_loop(pts) → loop dict; bend_kind "loop". Could add but the direct test suffices; maybe add measure-level check in same test: m.bend_kind == "loop", m.loop is not None, m.site_position == "inside". Let me add via measure_feature for integration. pts need conversion via _feature (list of tuples) — fine, 73 points.

Hmm wait: measure_feature computes nearest_seg etc.; _detect_loop called with pts relative — same. site_position "inside" ✓.

Also loop confidence in loop dict: margin worst = ratio margin huge, turn 360/180−1=1.0, area huge → high. assert out["confidence"] == "high"? margins: ratio 125/3−1 big; turn: turn_deg computed ~355–360 → /180−1 ≈ 0.97–1.0 ≥0.30 → high ✓.

Now the relation pieces red test. Build payload:

```
def _sq(cx, cy, s=300.0):
    return [(cx−s/2, cy−s/2), (cx+s/2, cy−s/2), (cx+s/2, cy+s/2), (cx−s/2, cy+s/2), (cx−s/2, cy−s/2)]
```
12 squares at cx = −5500 + 1000·k for k 0..11 → cx from −5500 to 5500, cy=0. All within 8 km ✓ (max dist 5500+212=5712). members: [{"type":"way","ref":i,"role":"outer","geometry":[{lat,lon}...]}]. relation tags {"natural":"water"}.

parse_features(payload, lat, lon, radius_m=8000): for relation with lat/lon → _assemble_relation(el, lat, lon, radius_m) → faces = polygonize(union of 12 closed squares) → 12 faces. Each: intersection with circle (radius 8400) → full. out capped at 8. Assert len == 12 → fails (8). Red ✓.

Also ensure features have geom "area" and source "osm_relation".

Wait — does polygonize handle 12 separate closed rings? unary_union of 12 disjoint closed LineStrings → same lines; polygonize → 12 polygons ✓.

Degree conversion: squares in metres relative to site → convert via _line().

Potential wrinkle: _clip_circle uses approx circle radius 8400 m with 120 segments — squares inside ✓.

Also note Feature osm_id = rel_id*1000 + len(out) — fine.

Now nearest_coast red test:

```
def test_nearest_coast_uses_all_vertices_not_a_sample():
    # Требование: nearest_coast_m — ближайшее расстояние до береговой линии (метры);
    # прореживание вершин не должно пропустить ближайшую точку.
    m_per_lat = 111132.0
    m_per_lon = m_per_lat * math.cos(math.radians(SITE[0]))
    to_deg = lambda x, y: (SITE[1] + x/m_per_lon, SITE[0] + y/m_per_lat)  # (lon, lat)
    pts = [to_deg(1000.0, -5000.0 + 2.5*k) for k in range(4001)]
    pts.insert(3, to_deg(100.0, 0.0))
    payload = {"elements": [{"type": "way", "id": 1, "geometry": [{"lat": la, "lon": lo} for lo, la in pts]}]}
    got = water.nearest_coast_m(payload, SITE[0], SITE[1])
    assert got is not None and got < 200.0, got
```
Code: line length 4002 → stride = 4002//40 = 100 → sampled indices 0,100,...,4000 (41 samples) + index 4000? range(0,4002,100) → 0..4000. All at x=1000 except none is the spike (index 3). Min sampled distance: vertex (1000, y) with y closest to 0: y = −5000+2.5·k for k=2000 → y=0 → index 2000 sampled (2000 % 100 == 0 ✓) → distance ≈ 1000 m. got ≈ 1000 ≥ 200 → fails ✓ red.

Hmm wait: spike inserted at index 3 shifts subsequent indices by 1; index 2000 now y = −5000+2.5·1999 = −2.5 → dist ≈ √(1000²+2.5²) ≈ 1000. Still ~1000. Red ✓.

True nearest vertex = spike at 100 m. Even a correct vertex-based implementation gives 100 < 200 ✓.

Now bugs.json entries for the two red tests.

Also reconsider: is the limit=8 truly a bug vs doc? docs/calc/water_share.md: "Берег собирается в 88 полигонов (Темза разрезана мостами) и даёт 0.93 км² в ближнем кольце". With cap 8 that's impossible unless the 8 kept faces happen to be the big ones — polygonize order is not size-sorted. So documented behavior contradicts code. Confident enough. Keep red.

Any other high-value red test? Let me scan once more for clear logic errors.

- `_bend_center`: `hw = min(half_window_m, total/3)`; `s0 = cum[min(i, len(cum)-1)]` — cum has len(pts) entries (indices 0..len−1); i is segment index (0..len−2) — fine.

- `_crossings_with_circle` bisection: `if (hypot(m)−radius) * (da−radius) > 0: lo = mid else hi = mid` — bisection assuming sign change between da and db... condition (da−radius)*(db−radius) > 0 skipped (same side). Bisection: keeps bracket where m is on same side as a → hi converges to crossing ✓.

- `clip_near`: t = (limit−da)/(db−da) — linear interpolation along segment in distance — approximate (distance not linear along segment) but fine.

- `measure_feature`: `i = min(max(nearest_seg,1), len(pts)−2)`; mouth uses pts[i] as flow_pt — nearest point ✓.

- `_water_mouth` perp direction: perp = (−fy, fx) — for flow (0,−1) (southward), perp = (1, 0) ✓.

- cli `_model_facing`: `behind = idx * 15.0` — mountain 午 index? MOUNTAINS order starts 子 at 0 → 午 index 8 → 120°... behind = 120, facing = 300?? Test in repo: hill at 午 → facing == 0.0. geo.MOUNTAINS.index("午") — if MOUNTAINS = ["子","癸","壬","亥","戌","酉","庚","申","坤","未","丁","午","丙","巳","巽","乙","辰","卯","甲","寅","艮","丑","癸","亥"]? Standard 24 mountains go clockwise: 子(0),癸(15),丑(30),艮(45),寅(60),甲(75),卯(90),乙(105),辰(120),巽(135),巳(150),丙(165),午(180),丁(195),未(210),坤(225),申(240),庚(255),酉(270),辛(285),戌(300),乾(315),亥(330). So 午 index 12 → behind=180 → facing=0 ✓ matches repo test. OK.

- cli `cmd_pack` dem warnings fine.

- `water_pack` not given; skip.

- `_resolve_tidal_by_reach`: `wide_lines` selection requires dist_site ≤ 2000 for the wide line — the wide line is the whole river; site near it ✓.

- Bug: in `_resolve_tidal_by_reach`, `flow_end` uses metric.flow_chosen which for tidal-pending rivers... rule 2 not yet applied (tidal None → rule 5 likely) → flow_chosen "downstream_toward_end" (OSM draw order). Then status_by_distance decides. OK.

- `hydrate`... skip.

- cli `_measure_water`: `linear = osm_inner.get("linear_km") or {}` then `linear.get(mountain)` — passed to calibrate.reason_for ✓ per doc (axis_line needs длина линии в клине ≥ 0.3 км).

- Requirement I-14: "расхождение выше допуска обязано нести причину, а уверенность не может быть high" — calibrate.confidence_for unknown; skip.

- One more: `measure_feature` same_reason branch: `elif crossing_angle < 30.0` — crossing_angle could be None? crossing_angle = geo.angle_distance(in_bearing, out_bearing) always float. fine.

- Requirement: "у реки одна запись, слияния собираются по всем её кускам" — tested indirectly.

- `find_waterbody_links` label(): for Feature without uid/key uses osm-type-id-idx ✓.

- Potential bug: `_measure_water` in cli: `metrics = water.measure_water(...)` then `result["water"] = water_pack.to_objects(metrics)`; later partial_osm branch extends metrics with hydrorivers and re-dumps ✓.

- cli: `coast_m` computed but `sea_in_ring` from sea.detect ✓.

OK. Also maybe add a green test for README claim: "Темза... вход 申, выход 辰" — no, fixture-dependent.

Add green test: `_query` includes relation members requirement? skip.

One more possible red: `fetch_raw` empty answer not cached — green test included.

Also potential red: `merge_by_name` with `near` picks tags of nearest piece — but `common = dict(nearest_item.tags)` — includes ALL tags of nearest piece, e.g., if nearest piece is in a culvert, whole line hidden? No — hidden computed separately via hidden_share. tags used for tidal. Doc says "теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку" ✓.

Let me also double-check `test_waterbody_area_subtracts_holes` ring orientation: outer ring CCW? Shoelace abs — fine. hole list passed as Feature(holes=[...]) with coords in degrees ✓. _measure_waterbody: holes = [to_utm(hole, crs) − site_xy for hole in holes] ✓; area = abs(outer) − sum(abs(hole)) ✓. outer square side 2000 → 4e6; hole side 200 → 4e4; diff 3.96e6 ✓ rel 0.02 tolerance (UTM distortion negligible).

But wait — site_inside: origin inside outer square ✓ True.

Also nearest_m for that square: ring edge at distance 1000 → fine ≤ 8000.

Now `measure_feature` for area: `_measure_waterbody(feature, pts=pts, nearest_seg=..., nearest_m=..., offset_deg=..., hole_pts=holes)`. In code: `holes = [to_utm(hole, crs) - site_xy for hole in (getattr(feature, "holes", None) or [])]` ✓.

Also check `Feature` constructor signature in my helper: Feature(osm_id, osm_type, name, kind, tags, coords, closed, geom, names=..., seasonal=..., holes=..., source=...) — dataclass fields order: osm_id, osm_type, name, kind, tags, coords, closed, geom, holes, source, names, seasonal, (dup names), (dup seasonal), hidden_share. Keyword args fine.

Wait — duplicate field definitions: `names: list[str] = field(default_factory=list)` appears twice and `seasonal` twice. Dataclass: the second definition overwrites in annotations dict; but the default value... both have default_factory → fine. But field ORDER: annotations dict keeps first insertion position? dict update keeps original position for existing key. So order: ..., holes, source, names, seasonal, hidden_share. Positional constructor: my _feature passes (osm_id, osm_type, name, kind, tags, coords, closed=False? I pass positionally: Feature(1, "way", name, kind, tags, coords, closed=False...) — I use keywords for closed etc. In _feature helper I wrote positional through geom then keywords. Let me write helper with keywords to be safe.

Actually in my helper: `water.Feature(osm_id=1, osm_type="way", name=name, kind=kind, tags={...}, coords=_line(points), closed=False, geom="line", hidden_share=hidden_share, source="osm_way")` — all keywords, safe.

For confluence tests I used positional — switch to keywords.

Now the `test_loop...` via measure_feature: _feature with 73 points — _line converts each. fine.

Also check `measure_feature` requires `feature.coords` ≥2 ✓.

For the loop measure test: nearest_seg: nearest vertex to origin: (0,950) dist 950 → seg index... fine. _detect_loop(pts, offset) — pts>20 ✓ → loop_raw with is_loop → m.loop set, bend_kind "loop", site_position "inside" ✓.

One concern: `_detect_loop` `near_site_m=8000` — all pts within 1000 ✓.

Also in measure_feature, before loop: `mouth` requires outer crossings and grid — grid None → mouth None ✓. `visible` None.

Also `cross = _crossings_with_circle(pts, 2000)` — circle radius 1000 line: no crossings with 2 km circle (max dist 1000) → cross empty → a,b = pts[0], pts[-1] = (0,950),(0,1000): bearings both 0 (子) → in==out==子! Then same_reason logic: length_2km = coverage of coords within 2000: the whole circle — segments midpoints at dist ~1000 ≤2000 → length ≈ 6283 ≥500; crossing_angle = angle_distance(0,0)=0 <30 → reason "касательная"! And flow_confidence lowered to low. That's fine — doesn't affect loop asserts. But in_m==out_m with reason "касательная" — hmm, actually is that right per requirements? A circular loop around the site: water enters and exits... the 2 km circle isn't crossed at all; in/out taken as endpoints. Whatever — not asserting those fields.

Wait, but does reason "касательная" require length ≥500 ✓ (6283). angle 0 <30 ✓. So same_reason = "касательная", flow_conf "low". Fine.

Now write bugs.json:

{
  "test_nearest_coast_uses_all_vertices_not_a_sample": "nearest_coast_m/_coast_distance_m прореживают вершины береговой линии (line[::len//40], ≤ ~40 точек на линию) и пропускают ближайшую: обещано «ближайшее расстояние до береговой линии», а на плотной береговой (сотни метров между проверенными вершинами) расстояние завышается в разы — от этого зависят sea_in_ring (порог 2 км) и приливность по берегу (порог 1 км)",
  "test_relation_area_keeps_all_pieces": "_assemble_relation ограничивает площадь отношения восемью кусками (limit=8) без сортировки по размеру: из 88 полигонов Темзы берутся первые попавшиеся 8, задокументированная доля воды (0.93 км² в кольце 0.5–2 км, water_share.md) воспроизвестись не может — вода молча выбрасывается"
}

Now finalize test file. Also include a couple more green tests? Current list:

1. test_loop_site_inside_circle_reports_inside (measure-level + direct)
2. test_loop_confidence_low_when_ratio_on_threshold
3. test_loop_confidence_high_when_all_margins_big
4. test_same_mountain_short_piece_gets_reason_and_low_confidence (короткий кусок)
5. test_same_mountain_tangent_piece_gets_reason (касательная)
6. test_same_mountain_outside_circle_nulls_in_out_and_flow
7. test_hidden_water_is_exempt_from_same_mountain_reason
8. test_water_mouth_valley_formula_and_confidence
9. test_water_mouth_flat_valley_null_with_reason
10. test_water_mouth_high_confidence_on_steep_walls
11. test_water_mouth_capped_side_low_confidence
12. test_bend_inner_by_side_of_curvature
13. test_straight_segment_reports_straight_at_site
14. test_confluence_of_two_lines_at_shared_node (intersection at shared vertex)
15. test_confluences_ignore_area_banks
16. test_flow_rule_tidal_uses_osm_direction
17. test_flow_no_direction_for_canal
18. test_culvert_kind_by_hidden_share (+threshold 0.8 boundary)
19. test_waterbody_area_has_no_river_fields
20. test_waterbody_area_subtracts_holes
21. test_one_entry_per_name_keeps_best_coverage
22. test_empty_overpass_answer_is_not_cached
23. test_merge_payloads_marks_truncated
24. test_between_branches_detects_site_in_meander
25. red: test_nearest_coast_uses_all_vertices_not_a_sample
26. red: test_relation_area_keeps_all_pieces

Check test 4 vs 5 both fine.

Check test 16: tides.status(tags, name, lon, lat) — tags {"waterway":"river","tidal":"yes","name":...}. tides module: status returns {"tidal": True, "tidal_source": "osm_tag"} presumably. The repo test expects tidal_source "known_limit" from status_by_distance; for tag, README says "источник osm_tag" (London example: tidal_source osm_tag). ✓.

But wait — in measure_feature, after tide, later `_resolve_tidal_by_tags` etc. run in measure_water, not measure_feature. Direct measure_feature: tide from tags ✓.

Also flow: explicit_dir none; tide True → rule 2 ✓. But before that: `if kind in {"canal","culvert","lake","sea","dock"}` — kind river ✓.

test 17: canal → rule 0, flow_chosen None. But flow_conf = "high" per code. assert flow_chosen None, flow_rule 0.

test 18: shares 0.79/0.80/0.93.

test 14: intersection at (0,0) which is site — dist 0. But wait `_seg_intersect(p,q,r,s_)` with trib segment (0,2000)→(0,0) and main segment (0,0)→(3000,0): t=1, u=0 → hit at (0,0) ✓. Also main segment (−3000,0)→(0,0): t=1,u=1 ✓. Two hits clustered (dist 0 ≤50) → one entry per pair per line. result: main uid gets 1 entry with "Trib"... labels: `labels[key] = getattr(f, "key", None) or uid` — Feature has no key attr → getattr returns None → uid = "osm-way-1" ✓. entries "with" partner label. assert both non-empty and partners set == {"osm-way-1","osm-way-2"}.

Hmm result keys: `result = {uid: [] for uid in dict.fromkeys(base.values())}` — base values are uids ✓.

Also clip: clip_m=radius_m=8000 passed? I call find_confluences([...], site_xy=..., crs=EPSG) with defaults radius_m=8000, clip_m=5000. Lines within 3000 ✓. pieces = clip_near(full, 5000) → whole ✓.

bbox near pad 1.0 ✓.

test 24: site_between_branches returns dict with between_branches True, pair_deg [90, 270]. Also returns nearest_by_sector etc. assert pair_deg length 2.

Also check `_site_position` convex/concave — skip (ambiguous), only inside tested.

Now double-check test 22: fetch_raw signature (lat, lon, radius_m=8000, *, allow_network=True, retries=3). patched _ask and relation_ways. fetch_raw: path doesn't exist → not offline → base = _ask(...) → empty → not cached ✓. Then relation_ways patched → [] → return base. assert "elements" in payload and empty; assert no cache file. CACHE_DIR patched; _cache_path uses global CACHE_DIR ✓ (function references module global at call time ✓).

Wait: `if base.get("elements"): CACHE_DIR.mkdir...` — empty → skip ✓.

Also fetch_raw calls relation_ways(lat, lon, radius_m, allow_network=allow_network, retries=retries) — patched lambda *a, **k: [] ✓.

Test 23 ✓.

Test 21: WaterMetrics constructor requires many args — use helper _metric-like. I'll write a small factory in the test file.

Also need `coords` in degrees for _coverage_m (to_utm) ✓ via _line.

Now write the final files. Also ensure no network: all tests pure. The relation test uses shapely — offline ✓.

Also `from geosite.water import ...` imports module which imports geo, hydronym, tides, worldnames — fine.

Grid helper class needs `point_value` only ✓.

Write test for tangent:

```
def test_same_mountain_tangent_piece_gets_reason():
    # Требование (I-07b): длина ≥ 500 м, но угол между входом и выходом < 30° —
    # причина «касательная», уверенность направления low.
    f = _feature([(-260.0, 1990.0), (0.0, 1990.0), (260.0, 1990.0)])
    m = measure_feature(...)
    assert m.in_mountain == m.out_mountain
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "касательная"
    assert m.flow_confidence == "low"
```

crossing_angle_deg rounded to 0.1 → 11.5 ✓.

Also for the short test assert crossing_angle < 30 too (both in 子).

Edge check for short test: is length_2km exactly 400? segments: one segment (−200,1990)→(200,1990) mid (0,1990) inside → 400.0 ✓ round 400.0. assert 0 < length < 500 ✓.

Hmm wait: in short test, do crossings exist? endpoints dist 2000.02 > 2000, mid 1990 < 2000 → yes 2 crossings ✓ → in/out from crossings ✓ both 子.

For hidden exempt test: hidden_share 0.95 → kind culvert; check `(feature.hidden_share or 0.0) < 0.8` → False → no reason ✓. But also flow: kind culvert → rule 0, flow_chosen None, conf high. Then same_reason None → conf stays "high". assert same_mountain_reason is None.

Now finalize. Also the loop direct call: `water._detect_loop(pts)` — signature (pts, *, offset_deg=0.0, ...) ✓.

For measure-level loop test, feature coords = circle pts (73 points). measure_feature(...) → m.loop not None, m.bend_kind "loop", m.site_position "inside" ✓.

One more check on _detect_loop chosen: candidates sorted by ratio desc; (0,72) ratio ~125 first; check turn_c = _turn_deg(pts[0:73]) — full circle ≈ 360 ✓ ≥180; area_c = shoelace of closed ring ≈ 3.14e6; area_k check: area ≥ 0.05·gap² = 0.05·2500 = 125 ✓ → chosen.

site_position via _site_position(ring, mid, far): inside → "inside" ✓ (checked before bulge logic).

out dict keys: gap_m, along_m, ratio, turn_deg, area_m2, area_k, mountain, is_loop, site_position, margin, confidence ✓.

Assert out["ratio"] >= 3, out["turn_deg"] >= 180, is_loop True, site_position "inside".

Also measure-level: m.loop["site_position"]? loop dict excludes "is_loop" but keeps site_position ✓. assert m.loop["site_position"] == "inside" and m.bend_kind == "loop".

Now write everything.

For the valley mouth test, note `_water_mouth` returns dict with "_x","_y" — fine.

Also assert level_source == "mouth" in valley test (z0 found at exit point).

Double-check steep test confidence: enclosure = 60/250 = 0.24 ≥ 0.2 → high; capped 0 ✓.

And medium test enclosure 0.0923: confidence medium ✓.

Write bugs.json with the two entries.

One more sanity check on the relation red test: `_assemble_relation` also requires `poly.area > 0` etc.; faces from polygonize of 12 closed squares — but unary_union of LineStrings: closed square rings → polygonize returns 12 polygons ✓. holes_union None. circle clip ✓. Each face → Feature. Loop `if len(out) >= limit: return out` — after appending 8th, returns → 8 features. Assert 12 → red ✓.

But wait — parse_features relation branch requires `el.get("members")` truthy ✓ and lat/lon given ✓.

Also the members' geometry: each member is a separate closed way (5 coords). polygonize needs lines; LineString of closed ring ✓.

Degree conversion: squares 300 m at cy=0: fine.

Also assert all features geom=="area" and source=="osm_relation" for the 8 returned — to show they're the right kind of object being dropped.

Final check: imports in test file: math, numpy, pytest, Transformer, geosite.water. SimpleNamespace not needed anymore (dropped args-based tests). Remove unused.

Also the `_metric` factory for WaterMetrics — used in test 21 only. Write inline.

Let me write the final answer.<<<FILE test_model.py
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
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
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
    assert margin["ratio"] == pytest.approx(3.05 / 3.0 - 1.0, abs=1e-3)
    assert margin["turn"] == pytest.approx(350.0 / 180.0 - 1.0, abs=1e-3)


def test_loop_confidence_high_when_all_margins_big():
    """Требование (E-021): все три запаса ≥ 30 % — уверенность high."""
    _, confidence = water.loop_confidence(ratio=6.0, turn_deg=300.0, area_k=0.2)
    assert confidence == "high"


# ------------------------------------- I-07a/I-07b: вход и выход воды в одной горе

def test_same_mountain_short_piece_reason_and_low_flow_confidence():
    """Требование (I-07b): видимое русло, 0 < length_2km < 500, вход = выход —
    причина «короткий кусок», flow_confidence понижается до low."""
    y = 1990.0
    f = _feature([(-200.0, y), (0.0, y), (200.0, y)])
    m = _m(f)
    assert m.in_mountain == m.out_mountain is not None
    assert 0.0 < m.length_2km_m < 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "короткий кусок"
    assert m.flow_confidence == "low"


def test_same_mountain_tangent_piece_reason():
    """Требование (I-07b): длина ≥ 500 м, но угол между входом и выходом < 30° —
    причина «касательная»."""
    y = 1990.0
    f = _feature([(-260.0, y), (0.0, y), (260.0, y)])
    m = _m(f)
    assert m.in_mountain == m.out_mountain is not None
    assert m.length_2km_m >= 500.0
    assert m.crossing_angle_deg < 30.0
    assert m.same_mountain_reason == "касательная"
    assert m.flow_confidence == "low"


def test_same_mountain_outside_circle_nulls_in_out_and_flow():
    """Требование (I-07b, 7.4.0): length_2km = 0 → причина «вне круга выборки»;
    in_mountain/out_mountain, flow_chosen и flow_confidence не пишутся вовсе,
    а не выдаётся «вход 辰, выход 辰»."""
    f = _feature([(4900.0, 1000.0), (5100.0, 1000.0)])
    m = _m(f)
    assert m.length_2km_m == 0.0
    assert m.same_mountain_reason == "вне круга выборки"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.flow_chosen is None and m.flow_confidence is None


def test_hidden_water_exempt_from_same_mountain_check():
    """Требование (I-07b): скрытая вода (hidden_share ≥ 0.8) вне проверки I-07 —
    у подземного русла вход и выход могут падать в один сектор, это не ошибка."""
    y = 1990.0
    f = _feature([(-200.0, y), (0.0, y), (200.0, y)], hidden_share=0.95)
    m = _m(f)
    assert m.same_mountain_reason is None


# ------------------------------------------------------------- водные врата (W1)

class _Grid:
    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return float(self.fn(x, y))


def test_water_mouth_valley_formula():
    """Требование (W1): ширина — до подъёма борта на 20 м; борт — максимум превышения
    по всему профилю; enclosure = mean(борта)/(ширина/2); closure = e/(1+e)."""
    def z(x, y):
        ax = abs(x)
        return 0.0 if ax < 400 else min(60.0, (ax - 400.0) / 10.0)

    mouth = water._water_mouth(_Grid(z), np.array([0.0, -1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth is not None
    assert mouth["capped_sides"] == 0 and mouth["width_capped"] is False
    assert mouth["width_m"] == pytest.approx(1300.0, abs=60.0)
    assert mouth["left_hill_m"] == pytest.approx(60.0, abs=1.0)
    assert mouth["right_hill_m"] == pytest.approx(60.0, abs=1.0)
    e = 60.0 / (mouth["width_m"] / 2.0)
    assert mouth["enclosure"] == pytest.approx(e, abs=0.01)
    assert mouth["closure_index"] == pytest.approx(e / (1.0 + e), abs=0.01)
    assert mouth["closure_confidence"] == "medium"   # 0.05 ≤ e < 0.2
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
    """Требование (README): inner — участок внутри изгиба (сторона центра кривизны),
    радиус кривизны в метрах, у дуги радиусом 800 м — не «прямой участок»."""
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
    попавшихся кусками без сортировки по размеру."""
    squares = []
    members = []
    for k in range(12):
        cx = -5500.0 + 1000.0 * k
        ring = [(cx - 150.0, -150.0), (cx + 150.0, -150.0), (cx + 150.0, 150.0),
                (cx - 150.0, 150.0), (cx - 150.0, -150.0)]
        squares.append(_line(ring))
        members.append({"type": "way", "ref": k, "role": "outer",
                        "geometry": [{"lat": la, "lon": lo} for lo, la in squares[-1]]})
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
