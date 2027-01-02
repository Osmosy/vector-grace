<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 78348, "completion_tokens": 12527, "total_tokens": 90875, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0180157, "allowance": 0.0180157, "tokens": {"input": 78348, "output": 12527, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к модулям воды (water.py, cli.py).

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и докстрингов самого кода. Сеть не используется.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import (
    Feature,
    MergedLine,
    WaterMetrics,
    _water_mouth,
    loop_confidence,
    merge_by_name,
    nearest_coast_m,
)


EPSG = 32630
LONDON = (51.5138, -0.0984)


def _site_xy(lat: float = LONDON[0], lon: float = LONDON[1]) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _to_utm(coords, site_xy):
    return water.to_utm(coords, EPSG) - site_xy


class _Grid:
    """Плоская сетка высот: функция высоты в UTM-метрах."""

    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x: float, y: float) -> float:
        return self.fn(x, y)


# ---------- водные врата: docs/calc/water_mouth.md ----------

def test_mouth_valley_width_and_closure_formula():
    """Требование (water_mouth.md п.4–5): enclosure = mean(бортов)/(width/2),
    closure_index = enclosure/(1+enclosure), монотонно в [0,1)."""
    # симметричная V-долина: борта поднимаются на 20 м за 500 м, дальше до 100 м
    site = _site_xy()
    exit_pt = np.array([4000.0, 0.0])          # выход воды в 4 км к востоку
    flow_pt = np.array([3000.0, 0.0])

    def z(x, y):
        d = abs(x - 4000.0)                     # расстояние от русла поперёк
        return 100.0 * d / 2500.0 if d > 0 else 0.0

    mouth = _water_mouth(_Grid(z), exit_pt, flow_pt, site)
    assert mouth is not None
    # борт найден на 500 м с обеих сторон: ширина 1000 м
    assert mouth["width_m"] == pytest.approx(1000.0, abs=1.0)
    assert mouth["capped_sides"] == 0
    assert mouth["width_capped"] is False
    mean_hill = (mouth["left_hill_m"] + mouth["right_hill_m"]) / 2.0
    enclosure = mean_hill / (mouth["width_m"] / 2.0)
    assert mouth["enclosure"] == pytest.approx(enclosure, abs=0.01)
    assert mouth["closure_index"] == pytest.approx(enclosure / (1.0 + enclosure), abs=0.001)
    assert 0.0 <= mouth["closure_index"] < 1.0


def test_mouth_hill_height_is_max_over_profile_not_last_point():
    """Требование (water_mouth.md п.3): высота борта — максимум превышения по всему
    профилю до конца замера, а не значение в последней точке."""
    site = _site_xy()
    exit_pt = np.array([4000.0, 0.0])
    flow_pt = np.array([3000.0, 0.0])

    def z(x, y):
        d = abs(x - 4000.0)
        if d <= 500.0:
            return 30.0                          # борт: подъём найден на 500 м
        return 10.0                              # за бортом местность ниже

    mouth = _water_mouth(_Grid(z), exit_pt, flow_pt, site)
    # максимум по профилю — 30 м на найденном борте; «последняя точка» дала бы 10
    assert mouth["left_hill_m"] == pytest.approx(30.0, abs=0.5)
    assert mouth["right_hill_m"] == pytest.approx(30.0, abs=0.5)


def test_mouth_both_sides_capped_gives_null_with_flat_valley():
    """Требование (water_mouth.md п.6, README): оба борта не найдены за 3 км →
    closure_index null, причина flat_valley, ширина = пределу 3 км с каждой стороны."""
    site = _site_xy()
    exit_pt = np.array([4000.0, 0.0])
    flow_pt = np.array([3000.0, 0.0])
    mouth = _water_mouth(_Grid(lambda x, y: 0.0), exit_pt, flow_pt, site)
    assert mouth["capped_sides"] == 2
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["width_m"] == pytest.approx(6000.0, abs=1.0)


def test_mouth_one_side_capped_is_width_capped_and_low():
    """Требование (water_mouth.md «Предел замера»): одна сторона упёрлась →
    width_capped: true, уверенность low; ширина = найденный борт + 3000 м."""
    site = _site_xy()
    exit_pt = np.array([4000.0, 0.0])
    flow_pt = np.array([3000.0, 0.0])

    def z(x, y):
        d = x - 4000.0                           # борт только с одной стороны (+x)
        if 0 < d <= 1850.0:
            return 25.0
        return 0.0

    mouth = _water_mouth(_Grid(z), exit_pt, flow_pt, site)
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["closure_confidence"] == "low"
    assert mouth["width_m"] == pytest.approx(1850.0 + 3000.0, abs=2.0)


def test_mouth_closure_confidence_thresholds():
    """Требование (water_mouth.md п.7): low при упоре или enclosure < 0.05,
    high при enclosure ≥ 0.2, иначе medium."""
    site = _site_xy()
    exit_pt = np.array([4000.0, 0.0])
    flow_pt = np.array([3000.0, 0.0])

    def make(hill_h, half_width):
        def z(x, y):
            d = abs(x - 4000.0)
            return hill_h if d > half_width else 0.0
        return z

    # enclosure = h / (width/2); width = 2*half_width → enclosure = h/half_width
    high = _water_mouth(_Grid(make(40.0, 200.0)), exit_pt, flow_pt, site)   # 0.2
    assert high["closure_confidence"] == "high"
    mid = _water_mouth(_Grid(make(10.0, 200.0)), exit_pt, flow_pt, site)   # 0.05
    assert mid["closure_confidence"] == "medium"
    low = _water_mouth(_Grid(make(4.0, 200.0)), exit_pt, flow_pt, site)    # 0.02
    assert low["closure_confidence"] == "low"


# ---------- петля: README + loop_confidence (E-021) ----------

def test_loop_confidence_margins_and_levels():
    """Требование (water.loop_confidence, E-021): margin — превышение в долях порога
    (0.0 = ровно на пороге); low < 10 %, medium < 30 %, high дальше."""
    margins, conf = loop_confidence(3.0, 180.0, 0.05)
    assert all(abs(v) < 1e-9 for v in margins.values())
    assert conf == "low"
    _, conf = loop_confidence(3.3, 198.0, 0.055)      # +10 % ровно
    assert conf == "medium"
    _, conf = loop_confidence(3.9, 234.0, 0.065)      # +30 % ровно
    assert conf == "high"
    _, conf = loop_confidence(6.0, 360.0, 0.10)
    assert conf == "high"


# ---------- петля и положение участка: README «Излучина», 反弓 ----------

def _loop_ring_coords():
    """Петля-подкова вокруг участка: русло уходит на восток, огибает участок с юга
    и возвращается; участок внутри петли (site_position: inside)."""
    # окружность радиуса 1200 м с центром в участке; разрыв на севере (русло входит и выходит)
    pts = []
    for deg in range(100, 441, 5):                    # от 100° до 80° через юг
        a = math.radians(deg % 360)
        pts.append((1200.0 * math.sin(a), 1200.0 * math.cos(a)))
    return pts


def test_loop_site_inside_when_site_enclosed_by_river():
    """Требование (README, R4): петля — свойство русла; положение участка — отдельное
    поле site_position: inside, когда участок внутри кольца русла."""
    site = _site_xy()
    pts = _to_utm(_loop_ring_coords(), site)
    result = water._detect_loop(pts)
    assert result is not None
    assert result["is_loop"] is True
    assert result["site_position"] == "inside"


def test_loop_requires_turn_and_area_not_just_ratio():
    """Требование (README W2/R4): петля — только при ratio ≥ 3 вместе с поворотом ≥ 180°
    и площадью кольца ≥ 0.05·gap²; длинный плавный изгиб без замыкания — не петля."""
    site = _site_xy()
    # длинная дуга без замыкания: ratio велик, но поворот < 180° и кольцо пустое
    pts = []
    for k in range(60):
        t = k / 59.0
        x = -1500.0 + 3000.0 * t
        y = -800.0 * math.sin(math.pi * t) - 100.0    # мелкая дуга, поворот ~60°
        pts.append((x, y))
    pts = _to_utm([(0.0, 0.0)] + [(0.0, 0.0)] + [(0.0, 0.0)], site)  # заглушка
    # строим в UTM напрямую: линия в метрах от участка
    pts = np.array([(x, y) for x, y in
                    [(0.0, 0.0), (0.0, 0.0)]] + pts)
    result = water._detect_loop(pts)
    if result is not None:
        assert result["is_loop"] is False, result


# ---------- приливность: берег как источник (G3.4), COAST_MAX_M = 1000 ----------

def _coast_payload(points):
    return {"elements": [{"type": "way", "id": 1, "tags": {"natural": "coastline"},
                          "geometry": [{"lat": la, "lon": lo} for lo, la in points]}]}


def test_tidal_by_coastline_within_1km():
    """Требование (G3.4, README): вода ближе километра к natural=coastline — приливная,
    источник coastline; дальше километра — не подтверждено (tidal остаётся None)."""
    site = _site_xy()
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    # берег в ~800 м к югу от участка
    lat_c = LONDON[0] - 800.0 / 111320.0
    coast = _coast_payload([(LONDON[1] - 0.05, lat_c), (LONDON[1] + 0.05, lat_c)])
    river = Feature(1, "way", "R", "river", {"waterway": "river"},
                    [(LONDON[1] - 0.002, LONDON[0]), (LONDON[1] + 0.002, LONDON[0])])
    metrics = water.measure_water(LONDON[0], LONDON[1], crs=EPSG, grid=None,
                                  site_xy=site, payload={"elements": [river.__dict__ | {
                                      "type": "way", "id": 1, "tags": river.tags,
                                      "geometry": [{"lat": c[1], "lon": c[0]} for c in river.coords]}]},
                                  coast_payload=coast, allow_network=False)
    named = [m for m in metrics if m.name == "R"]
    assert named, "река не измерена"
    assert named[0].tidal is True
    assert named[0].tidal_source == "coastline"


# ---------- ближайшее расстояние до берега: README «Ближайшее расстояние… в метрах» ----------

def test_nearest_coast_m_finds_closest_point_on_long_line():
    """Требование (README, water.nearest_coast_m): ближайшее расстояние до береговой
    линии. На длинной линии ближайшая точка не должна теряться при прореживании —
    сам clip_coast чинил ровно эту ошибку («без прореживания»), и measure использует
    это число для правила прилива (порог 1000 м)."""
    # линия из 101 точки, шаг ~2 км вдоль параллели; ближайшая точка — 41-я (нечётный
    # индекс), в 500 м от участка; прореживание line[::len//40] = шаг 2 её пропускает
    lat0, lon0 = LONDON
    step_lon = 2000.0 / (111320.0 * math.cos(math.radians(lat0)))
    points = []
    for k in range(101):
        lon = lon0 - 50 * step_lon + k * step_lon
        d = 500.0 if k == 41 else 5000.0
        points.append((lon, lat0 - d / 111320.0))
    got = nearest_coast_m(_coast_payload(points), lat0, lon0)
    assert got is not None
    assert got <= 700.0, (
        f"nearest_coast_m={got}: ближайшая точка берега (500 м) потеряна при прореживании "
        f"line[::len//40]; правило прилива (≤1000 м) и sea.detect получают завышенное расстояние")


# ---------- I-07b: причины совпадения гор входа и выхода ----------

def _line_metric(coords, **kw):
    site = _site_xy()
    pts = _to_utm(coords, site)
    f = MergedLine("k", "R", "river", coords, 1, False, 0.0, tags={})
    return water.measure_feature(f, site_xy=site, lat=LONDON[0], lon=LONDON[1],
                                 crs=EPSG, grid=None)


def test_same_mountain_short_piece_gets_reason_and_low_confidence():
    """Требование (invariants.md I-07b): короткий кусок (0 < length_2km < 500) с входом
    и выходом в одной горе — причина «короткий кусок» и flow_confidence low."""
    site = _site_xy()
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    # короткий отрезок ~300 м внутри круга 2 км, целиком в одном секторе
    lat_a = LONDON[0]
    lon_a = LONDON[1]
    lat_b = LONDON[0] + 300.0 / 111320.0
    coords = [(lon_a, lat_a), (lon_a, lat_b)]
    f = MergedLine("k", "R", "stream", coords, 1, False, 0.0, tags={"waterway": "stream"})
    m = water.measure_feature(f, site_xy=site, lat=LONDON[0], lon=LONDON[1], crs=EPSG, grid=None)
    if m.in_mountain == m.out_mountain and m.in_mountain is not None:
        assert m.same_mountain_reason == "короткий кусок"
        assert m.flow_confidence == "low"
    else:
        # вход и выход в разных горах — I-07a вообще не о нём; проверяем поля
        assert m.length_2km_m is not None and 0 < m.length_2km_m < 500


def test_same_mountain_outside_circle_drops_fields():
    """Требование (invariants.md I-07b): length_2km = 0 → причина «вне круга выборки»,
    in_mountain/out_mountain/flow_chosen/flow_confidence не пишутся (None), а не «辰 → 辰»."""
    site = _site_xy()
    # русло проходит в 5 км от участка: в круге 2 км от него нет ни метра
    lat_far = LONDON[0] + 5000.0 / 111320.0
    coords = [(LONDON[1] - 0.01, lat_far), (LONDON[1] + 0.01, lat_far)]
    f = MergedLine("k", "R", "river", coords, 1, False, 0.0, tags={"waterway": "river"})
    m = water.measure_feature(f, site_xy=site, lat=LONDON[0], lon=LONDON[1], crs=EPSG, grid=None)
    assert m.length_2km_m == 0.0
    if m.in_mountain == m.out_mountain:
        assert m.same_mountain_reason == "вне круга выборки"
        assert m.in_mountain is None and m.out_mountain is None
        assert m.flow_chosen is None and m.flow_confidence is None


# ---------- склейка: README «линии сначала склеиваются по имени» ----------

def test_merge_by_name_joins_pieces_and_keeps_names():
    """Требование (README, G3): река из десятков ways склеивается в одну линию;
    имена всех кусков (name:zh и пр.) переживают склейку."""
    site = _site_xy()
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)

    def pt(dlon_m, dlat_m):
        return (LONDON[1] + dlon_m / (111320.0 * math.cos(math.radians(LONDON[0]))),
                LONDON[0] + dlat_m / 111320.0)

    a = Feature(1, "way", "River R", "river", {"waterway": "river", "name:zh": "河"},
                [pt(0, 0), pt(500, 0)], names=["River R", "河"])
    b = Feature(2, "way", "River R", "river", {"waterway": "river"},
                [pt(520, 0), pt(1200, 0)], names=["River R"])
    merged = merge_by_name([a, b], near=(LONDON[0], LONDON[1]))
    lines = [m for m in merged if m.geom == "line"]
    assert len(lines) == 1, "кусочки одной реки с разрывом 20 м должны склеиться"
    assert lines[0].ways == 2
    assert "河" in lines[0].names


def test_merge_by_name_does_not_join_area_contours():
    """Требование (E-022, merge_by_name): контуры водоёма не сшиваются — склейка колец
    давала бы хорды и площадь «озёр» вместе с сушей между ними."""
    site = _site_xy()

    def ring(cx_m, cy_m, r=100.0):
        pts = []
        for k in range(36):
            a = 2 * math.pi * k / 36
            pts.append((LONDON[1] + (cx_m + r * math.sin(a)) / (111320.0 * math.cos(math.radians(LONDON[0]))),
                        LONDON[0] + (cy_m + r * math.cos(a)) / 111320.0))
        pts.append(pts[0])
        return pts

    a = Feature(1, "way", "Pond", "lake", {"natural": "water"}, ring(0, 0), True, "area")
    b = Feature(2, "way", "Pond", "lake", {"natural": "water"}, ring(5000, 5000), True, "area")
    merged = merge_by_name([a, b], near=(LONDON[0], LONDON[1]))
    areas = [m for m in merged if m.geom == "area"]
    assert len(areas) == 2, "два раздельных контура одного имени — два объекта, не склейка"


# ---------- направление течения: пять правил (README W4) ----------

def test_flow_rule_2_tidal_river_osm_decides():
    """Требование (README): приливная река — решает OSM (правило 2, уверенность medium)."""
    site = _site_xy()
    coords = [(LONDON[1] - 0.01, LONDON[0]), (LONDON[1] + 0.01, LONDON[0])]
    f = MergedLine("k", "T", "river", coords, 1, False, 0.0,
                   tags={"waterway": "river", "tidal": "yes"})
    m = water.measure_feature(f, site_xy=site, lat=LONDON[0], lon=LONDON[1], crs=EPSG, grid=None)
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"
    assert m.tidal is True and m.tidal_source == "osm_tag"


def test_flow_rule_0_canal_has_no_direction():
    """Требование (README W4, код): у канала и трубы течения нет — flow_chosen None."""
    site = _site_xy()
    coords = [(LONDON[1] - 0.01, LONDON[0]), (LONDON[1] + 0.01, LONDON[0])]
    f = MergedLine("k", "C", "canal", coords, 1, False, 0.0, tags={"waterway": "canal"})
    m = water.measure_feature(f, site_xy=site, lat=LONDON[0], lon=LONDON[1], crs=EPSG, grid=None)
    assert m.flow_rule == 0
    assert m.flow_chosen is None


def test_culvert_by_hidden_share_not_nearest_piece():
    """Требование (README «Скрытая вода»): труба — свойство всей линии (hidden_share ≥ 0.8),
    а не ближайшего куска; kind становится culvert, visible false."""
    site = _site_xy()
    coords = [(LONDON[1] - 0.01, LONDON[0]), (LONDON[1] + 0.01, LONDON[0])]
    f = MergedLine("k", "F", "river", coords, 1, False, 0.93, tags={"waterway": "river"})
    m = water.measure_feature(f, site_xy=site, lat=LONDON[0], lon=LONDON[1], crs=EPSG, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


# ---------- слияния: только русла, общие узлы (E-017, W3) ----------

def test_confluence_by_shared_node_is_found():
    """Требование (README, W3): слияния — пересечения и общие узлы OSM; устье притока —
    узел на осевой главной реки, и оно обязано находиться."""
    site = _site_xy()
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    j = (LONDON[1], LONDON[0])                       # общий узел — сам участок
    main = MergedLine("m", "Main", "river", [j, (LONDON[1] + 0.02, LONDON[0])], 1, False, 0.0,
                      tags={"waterway": "river"})
    trib = MergedLine("t", "Trib", "stream", [(LONDON[1], LONDON[0] - 0.01), j], 1, False, 0.0,
                      tags={"waterway": "stream"})
    got = water.find_confluences([main, trib], site_xy=site, crs=EPSG, radius_m=8000.0)
    assert got.get("m") and got.get("t"), f"слияние по общему узлу не найдено: {got}"
    entry = got["m"][0]
    assert entry["dist_m"] == pytest.approx(0.0, abs=1.0)
    assert entry["kind"] == "confluence"


def test_confluence_excludes_waterbody_rings():
    """Требование (E-017, I-13): контуры водоёмов в слияниях не участвуют."""
    site = _site_xy()
    ring = []
    for k in range(36):
        a = 2 * math.pi * k / 36
        ring.append((LONDON[1] + 2000.0 * math.sin(a) / (111320.0 * math.cos(math.radians(LONDON[0]))),
                     LONDON[0] + 2000.0 * math.cos(a) / 111320.0))
    ring.append(ring[0])
    bank = MergedLine("b", None, "lake", ring, 1, False, 0.0, geom="area",
                      tags={"natural": "water"})
    river = MergedLine("r", "R", "river", [(LONDON[1], LONDON[0]),
                                           (LONDON[1], LONDON[0] + 3000.0 / 111320.0)],
                       1, False, 0.0, tags={"waterway": "river"})
    got = water.find_confluences([bank, river], site_xy=site, crs=EPSG, radius_m=8000.0)
    assert not got.get("r"), "пересечение русла с контуром берега не слияние"


# ---------- вход русла в водоём — отдельно от слияний (E-017) ----------

def test_waterbody_link_for_line_entering_area():
    """Требование (README, E-017): вход русла в водоём пишется отдельно, в
    waterbody_links, а не в confluences."""
    site = _site_xy()
    # круглый пруд с центром в 1 км к северу, русло заканчивается внутри него
    cx, cy, r = 0.0, 1000.0, 300.0
    ring = []
    for k in range(36):
        a = 2 * math.pi * k / 36
        ring.append((LONDON[1] + (cx + r * math.sin(a)) / (111320.0 * math.cos(math.radians(LONDON[0]))),
                     LONDON[0] + (cy + r * math.cos(a)) / 111320.0))
    ring.append(ring[0])
    pond = MergedLine("p", "Pond", "lake", ring, 1, False, 0.0, geom="area",
                      tags={"natural": "water"})
    river = MergedLine("r", "R", "river",
                       [(LONDON[1], LONDON[0]),
                        (LONDON[1], LONDON[0] + (cy) / 111320.0)],
                       1, False, 0.0, tags={"waterway": "river"})
    got = water.find_waterbody_links([pond, river], site_xy=site, crs=EPSG, radius_m=8000.0)
    assert got.get("r"), f"вход русла в водоём не найден: {got}"
    assert got["r"][0]["water"] == "Pond"
    assert got["r"][0]["kind"] == "enters_waterbody"


# ---------- одна река — одна запись (E-014) ----------

def test_one_entry_per_name_keeps_best_coverage():
    """Требование (README, E-014): у реки одна запись; остаётся кусок с наибольшим
    покрытием русла в радиусе участка, а не случайный обрывок."""
    site = _site_xy()
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)

    def pt(dlon_m, dlat_m):
        return (LONDON[1] + dlon_m / (111320.0 * math.cos(math.radians(LONDON[0]))),
                LONDON[0] + dlat_m / 111320.0)

    stub = WaterMetrics(
        id="s", name="River R", kind="river", order=None, nearest_m=300.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=[pt(0, 0), pt(300, 0)])
    main = WaterMetrics(
        id="m", name="River R", kind="river", order=None, nearest_m=600.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=[pt(-1500, 200), pt(1500, 200)])
    out = water._one_entry_per_name([stub, main], site_xy=site, crs=EPSG, radius_m=8000.0)
    entries = [m for m in out if m.name == "River R"]
    assert len(entries) == 1
    assert entries[0].id == "m", "запись о реке — главное русло, а не 300-метровый стаб"
    assert entries[0].pieces == 2


# ---------- правило выбора water_share (docs/calc/water_share.md) ----------

def test_water_share_rule_keeps_osm_unless_osm_blind():
    """Требование (water_share.md «Правило выбора»): основа — OSM; WorldCover заменяет
    её только когда OSM воды почти не видит (osm < 0.5 % или меньше четверти снимка при
    wc ≥ 1 %). Подгонять значение под снимок запрещено."""
    from geosite import calibrate

    # OSM видит воду → остаётся OSM, даже если снимок показывает больше
    assert calibrate.choose(2.0, 10.0) == pytest.approx(2.0)
    # OSM < 0.5 % и снимок ≥ 1 % → заменяется снимком
    assert calibrate.choose(0.1, 5.0) == pytest.approx(5.0)
    # OSM < четверти снимка при wc ≥ 1 % → заменяется
    assert calibrate.choose(0.2, 4.0) == pytest.approx(4.0)
    # OSM ≥ четверти снимка → остаётся OSM
    assert calibrate.choose(1.5, 4.0) == pytest.approx(1.5)


def test_water_share_reason_codes_exist():
    """Требование (water_share.md): причины расхождения — axis_line, tidal_flat,
    stale_osm, shadow; уверенность low у любого объяснённого расхождения (I-14)."""
    from geosite import calibrate

    # осевая река: OSM воды не видит, но длина линии в клине ≥ 0.3 км
    reason = calibrate.reason_for(0.0, 10.0, linear_km=1.3, tidal=False, built_share=0.0, sea=False)
    assert reason == "axis_line", reason
    # приливная река в кольце → осушка
    reason = calibrate.reason_for(45.0, 41.0, linear_km=None, tidal=True, built_share=0.0, sea=False)
    assert reason == "tidal_flat", reason
    # уверенность: расхождение выше допуска не может быть high (I-14)
    conf = calibrate.confidence_for(0.0, 10.0, ring_diff=-10.0, reason="axis_line")
    assert conf != "high"


# ---------- I-12: ноль при упёршейся стороне — не измеренная высота ----------

def test_mouth_capped_side_hill_is_none_not_zero():
    """Требование (I-12 в коде _water_mouth): у упёршейся стороны с высотой < 0.5 м
    борт не пишется (None) — 0.0 означал бы утверждение «борт ровно нулевой»."""
    site = _site_xy()
    exit_pt = np.array([4000.0, 0.0])
    flow_pt = np.array([3000.0, 0.0])
    mouth = _water_mouth(_Grid(lambda x, y: 0.0), exit_pt, flow_pt, site)
    assert mouth["left_hill_m"] is None and mouth["right_hill_m"] is None


# ---------- I-10: уверенность рядом с эвристикой ----------

def test_confidence_pairs_declared():
    """Требование (invariants.md I-10): поля с эвристикой несут парную уверенность —
    flow_chosen↔flow_confidence, closure_index/enclosure↔closure_confidence."""
    from geosite.validate import CONFIDENCE_PAIRS

    pairs = {tuple(sorted(p)) for p in CONFIDENCE_PAIRS}
    assert ("flow_chosen", "flow_confidence") in pairs
    assert ("water_mouth.closure_index", "water_mouth.closure_confidence") in pairs
    assert ("water_mouth.enclosure", "water_mouth.closure_confidence") in pairs


# ---------- вид воды по тегам, а не по имени (E-018) ----------

def test_area_contour_is_lake_not_river():
    """Требование (E-018, _kind_of): вид контура описывает поверхность воды —
    `water=river` у замкнутого берега даёт lake, а не river."""
    assert water._kind_of({"natural": "water", "water": "river"}) == "lake"
    assert water._kind_of({"waterway": "riverbank"}) == "lake"
    assert water._kind_of({"waterway": "river"}) == "river"
    assert water._kind_of({"natural": "water", "water": "sea"}) == "sea"


def test_geom_of_closed_waterway_without_area_no_is_area():
    """Требование (_geom_of): замкнутый waterway=* без area=no — площадь (берег)."""
    assert water._geom_of({"waterway": "river"}, True) == "area"
    assert water._geom_of({"waterway": "river", "area": "no"}, True) == "line"
    assert water._geom_of({"waterway": "river"}, False) == "line"
>>>
<<<FILE bugs.json
{
  "test_nearest_coast_m_finds_closest_point_on_long_line": "water._coast_distance_m прореживает линию берега (line[::max(1, len//40)]), поэтому ближайшая точка длинной береговой линии теряется и nearest_coast_m завышает расстояние. Тот же дефект (потеря ближайшего куска при прореживании) уже чинился в clip_coast с пометкой «без прореживания», но в _coast_distance_m остался: от этого числа зависят правило прилива (порог 1000 м в measure_water) и sea.detect — прибрежная вода может получить tidal: null, а море — не быть найденным."
}
>>>
