<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 93107, "completion_tokens": 11296, "total_tokens": 104403, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01961405, "allowance": 0.01961405, "tokens": {"input": 93107, "output": 11296, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулям воды (water.py) по документации.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и смысла полей, которые видит пользователь.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

EPSG = 32630
LAT, LON = 51.5138, -0.0984


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(LON, LAT)
    return np.array([x, y])


def _line(points, *, name="Test River", waterway="river", tags=None, osm_id=1):
    tags = dict(tags or {})
    tags.setdefault("name", name)
    tags.setdefault("waterway", waterway)
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for lo, la in points]}


def _measure(payload, *, grid=None, radius_m=8000):
    return water.measure_water(LAT, LON, crs=EPSG, grid=grid, site_xy=_site_xy(),
                               payload=payload, radius_m=radius_m, allow_network=False)


def _merged(payload):
    """Склейка: тот же путь, что в measure_water — у склейки появляются hidden/hidden_share."""
    features = water.parse_features(payload, lat=LAT, lon=LON, radius_m=8000.0)
    return water.merge_by_name(features, near=(LAT, LON))


def test_relation_multipolygon_keeps_all_faces():
    """Требование (docs/calc/water_share.md): поверхность Темзы — отношение natural=water,
    разрезанное мостами на 88 полигонов, и ВСЕ они дают площадь (0.93 км² в ближнем кольце).
    Документация не знает предела числа кусков: обрезка отношения молча занижает долю воды."""
    elements = []
    base_lon, base_lat = LON - 0.01, LAT
    for k in range(12):
        x0 = base_lon + k * 0.004
        ring = [(x0, base_lat), (x0 + 0.002, base_lat),
                (x0 + 0.002, base_lat + 0.002), (x0, base_lat + 0.002),
                (x0, base_lat)]
        for i in range(4):
            elements.append({"type": "way", "id": 1000 + k * 10 + i,
                             "geometry": [{"lat": ring[i][1], "lon": ring[i][0]},
                                          {"lat": ring[i + 1][1], "lon": ring[i + 1][0]}]})
    relation = {"type": "relation", "id": 500, "tags": {"natural": "water", "water": "river"},
                "members": [{"type": "way", "ref": 1000 + k * 10 + i, "role": "outer"}
                            for k in range(12) for i in range(4)]}
    payload = {"elements": elements + [relation]}
    metrics = _measure(payload)
    areas = [m for m in metrics if m.geom == "area"]
    assert len(areas) == 12, f"полигонов поверхности {len(areas)}, ждали 12 (все кольца отношения)"
    total = sum(m.area_m2 for m in areas)
    assert total > 12 * 40000, f"площадь поверхности {total:.0f} м² — часть колец потеряна"


def test_loop_is_property_of_river_not_site():
    """Требование (README, R4): петля — свойство русла (ratio ≥ 3 + поворот ≥ 180° +
    площадь кольца); положение участка пишется отдельным полем site_position."""
    pts = [(LON + 0.002 * k, LAT) for k in range(3)]
    cx, cy, r = LON + 0.008, LAT, 0.006
    for a in range(0, 361, 5):
        rad = math.radians(a)
        pts.append((cx + r * math.sin(rad) * 1.6, cy + r * math.cos(rad)))
    pts += [(cx + 0.002 * k, cy) for k in range(1, 4)]
    payload = {"elements": [_line(pts, osm_id=7)]}
    metrics = _measure(payload)
    assert metrics, "руслу с петлёй не нашлось записи"
    m = metrics[0]
    assert m.loop is not None, "петля (ratio≈8, поворот 360°, кольцо есть) не найдена"
    assert m.site_position in {"inside", "outside_convex", "outside_concave"}
    assert m.bend_kind == "loop"
    assert m.loop["ratio"] >= 3.0 and m.loop["turn_deg"] >= 180.0


def test_explicit_direction_tag_up_means_flow_against_drawing():
    """Требование (README «Направление течения», смысл тега OSM direction=up):
    direction=up означает, что русло нарисовано ПРОТИВ течения, поэтому низовий — к началу
    линии. Код при любом явном теге ставит downstream_toward_end — тег читается, но не
    применяется."""
    pts = [(-0.1084, LAT), (-0.0984, LAT), (-0.0884, LAT)]
    payload = {"elements": [_line(pts, tags={"direction": "up"}, osm_id=11)]}
    metrics = _measure(payload)
    assert metrics
    assert metrics[0].flow_chosen == "downstream_toward_start", (
        f"direction=up, а flow_chosen={metrics[0].flow_chosen}: тег не разворачивает течение")


def test_same_mountain_outside_circle_drops_not_zeroes():
    """Требование (docs/calc/invariants.md I-07b, «вне круга выборки»): если русла в круге
    2 км нет вовсе (length_2km_m = 0), in_mountain/out_mountain не пишутся и в предупреждения
    причина не идёт — это граница замера, а не измеренное совпадение."""
    # русло в ~4.5 км от участка, концы на одном луче → вход и выход в одной горе,
    # но в круге 2 км от русла нет ни метра
    pts = [(LON - 0.1484, LAT + 0.04), (LON - 0.1284, LAT + 0.04), (LON - 0.1084, LAT + 0.04)]
    payload = {"elements": [_line(pts, osm_id=13)]}
    metrics = _measure(payload)
    assert metrics
    m = metrics[0]
    assert m.length_2km_m == 0.0, f"ждали нулевое покрытие в круге 2 км, got {m.length_2km_m}"
    assert m.in_mountain is None and m.out_mountain is None, (
        f"русла в круге 2 км нет, а горы написаны: {m.in_mountain}/{m.out_mountain}")
    assert m.same_mountain_reason is None or m.same_mountain_reason == "вне круга выборки"


def test_flat_valley_both_sides_capped():
    """Требование (docs/calc/water_mouth.md п.6): обе стороны упёрлись в предел 3 км без
    подъёма 20 м → closure_index null, причина flat_valley, ширина = 6000, уверенность low."""
    class Grid:
        def point_value(self, x, y):
            return 0.0

    # русло длиннее 16 км: пересекает круг 8 км с обеих сторон, врата считаются
    pts = [(LON - 0.15 + 0.01 * k, LAT) for k in range(31)]
    payload = {"elements": [_line(pts, osm_id=17)]}
    metrics = _measure(payload, grid=Grid())
    assert metrics and metrics[0].water_mouth is not None, "врата не посчитаны на плоскости"
    mouth = metrics[0].water_mouth
    assert mouth["capped_sides"] == 2
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["closure_confidence"] == "low"
    assert mouth["width_m"] == 6000.0


def test_mouth_hill_is_max_along_profile_not_last_point():
    """Требование (docs/calc/water_mouth.md п.3): высота борта — максимум превышения по
    всему профилю до конца замера, а не высота в точке первого подъёма на 20 м."""
    class Grid:
        def point_value(self, x, y):
            if x > 0:
                if x >= 2000:
                    return 60.0
                if x >= 500:
                    return 25.0
                return 0.0
            return 0.0

    pts = [(LON - 0.15 + 0.01 * k, LAT) for k in range(31)]
    payload = {"elements": [_line(pts, osm_id=19)]}
    metrics = _measure(payload, grid=Grid())
    assert metrics and metrics[0].water_mouth is not None
    mouth = metrics[0].water_mouth
    hills = [h for h in (mouth["left_hill_m"], mouth["right_hill_m"]) if h is not None]
    assert max(hills) >= 59.0, f"высота борта {hills} — взят не максимум профиля"


def test_hidden_share_threshold_makes_culvert():
    """Требование (README «Скрытая вода»): труба — свойство всей линии (hidden_share ≥ 0.8),
    а не ближайшего куска; visible: false при hidden_share ≥ 0.8."""
    surface = _line([(LON - 0.02, LAT), (LON - 0.01, LAT), (LON, LAT)], osm_id=101)
    tunnel = _line([(LON, LAT), (LON + 0.0004, LAT)], waterway="river",
                   tags={"tunnel": "culvert"}, osm_id=102)
    lines = _merged({"elements": [surface, tunnel]})
    assert len(lines) == 1
    assert lines[0].hidden is False and lines[0].hidden_share < 0.8
    m = water.measure_feature(lines[0], site_xy=_site_xy(), lat=LAT, lon=LON,
                              crs=EPSG, grid=None)
    assert m.kind == "river" and m.visible is True

    tunnel2 = _line([(LON, LAT), (LON + 0.0004, LAT)], waterway="river",
                    tags={"tunnel": "culvert"}, osm_id=103)
    surface2 = _line([(LON + 0.0004, LAT), (LON + 0.0005, LAT)], osm_id=104)
    lines2 = _merged({"elements": [tunnel2, surface2]})
    assert lines2[0].hidden_share >= 0.8
    m2 = water.measure_feature(lines2[0], site_xy=_site_xy(), lat=LAT, lon=LON,
                               crs=EPSG, grid=None)
    assert m2.kind == "culvert" and m2.visible is False


def test_surface_river_with_short_tunnel_is_not_culvert():
    """Требование (README): поверхностная река с коротким тоннелем (hidden_share 0.10)
    не становится трубой — вид остаётся river, вода видимая."""
    surface = _line([(LON - 0.02, LAT), (LON - 0.01, LAT), (LON, LAT)], osm_id=111)
    tunnel = _line([(LON, LAT), (LON + 0.0004, LAT)], waterway="river",
                   tags={"tunnel": "culvert"}, osm_id=112)
    lines = _merged({"elements": [surface, tunnel]})
    m = water.measure_feature(lines[0], site_xy=_site_xy(), lat=LAT, lon=LON,
                              crs=EPSG, grid=None)
    assert m.kind == "river"
    assert m.visible is True


def test_area_feature_has_no_river_fields():
    """Требование (E-018, README): контур водоёма не русло — у него нет входа/выхода,
    изгиба, петли и направления; поля отсутствуют, а не лежат нулями."""
    ring = [(-0.1084, LAT - 0.01), (-0.0884, LAT - 0.01), (-0.0884, LAT),
            (-0.1084, LAT), (-0.1084, LAT - 0.01)]
    payload = {"elements": [_line(ring, name="Lake Z", waterway="river",
                                  tags={"natural": "water"}, osm_id=121)]}
    metrics = _measure(payload)
    areas = [m for m in metrics if m.geom == "area"]
    assert areas, "контур водоёма потерян"
    m = areas[0]
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.water_mouth is None
    assert m.flow_chosen is None and m.flow_rule is None
    assert m.area_m2 is not None and m.area_m2 > 0


def test_area_subtracts_holes():
    """Требование (E-022, README): площадь водоёма считается за вычетом дыр —
    остров внутри озера это суша."""
    outer = [(-0.1084, LAT - 0.01), (-0.0884, LAT - 0.01), (-0.0884, LAT),
             (-0.1084, LAT), (-0.1084, LAT - 0.01)]
    hole = [(-0.1034, LAT - 0.0075), (-0.0984, LAT - 0.0075), (-0.0984, LAT - 0.005),
            (-0.1034, LAT - 0.005), (-0.1034, LAT - 0.0075)]
    plain = water.Feature(131, "way", "Lake P", "lake", {"natural": "water"},
                          outer, True, "area")
    island = water.Feature(132, "way", "Lake H", "lake", {"natural": "water"},
                           outer, True, "area", holes=[hole])
    m2 = water.measure_feature(plain, site_xy=_site_xy(), lat=LAT, lon=LON,
                               crs=EPSG, grid=None)
    m = water.measure_feature(island, site_xy=_site_xy(), lat=LAT, lon=LON,
                              crs=EPSG, grid=None)
    assert m2.area_m2 > m.area_m2, "площадь с дырой не меньше площади без дыры"
    hole_area = m2.area_m2 - m.area_m2
    assert hole_area > 0.5 * 400 * 250, "вычтенная дыра слишком мала — дыра не вычтена"


def test_loop_confidence_margins():
    """Требование (E-021): уверенность петли — по худшему из трёх превышений порога:
    <10 % — low, <30 % — medium, дальше high. Петля на пороге не выглядит твёрдой."""
    _, conf = water.loop_confidence(ratio=3.05, turn_deg=360.0, area_k=0.5)
    assert conf == "low", f"ratio 3.05 при пороге 3 — уверенность {conf}, ждали low"
    _, conf = water.loop_confidence(ratio=6.0, turn_deg=360.0, area_k=0.5)
    assert conf == "high"
    _, conf = water.loop_confidence(ratio=6.0, turn_deg=360.0, area_k=0.055)
    assert conf == "low", "превышение по площади 10 % — худшее условие даёт low"


def test_water_share_uses_polygons_not_lines():
    """Требование (docs/calc/water_share.md): доля воды считается по замкнутым полигонам;
    осевая линия реки в долю не входит."""
    from geosite import water_pack

    lake = [(LON + 0.001, LAT + 0.001), (LON + 0.003, LAT + 0.001),
            (LON + 0.003, LAT + 0.003), (LON + 0.001, LAT + 0.003),
            (LON + 0.001, LAT + 0.001)]
    axis = [(LON, LAT), (LON + 0.004, LAT + 0.004)]
    features = water.parse_features({"elements": [
        _line(lake, name="Lake", waterway="river", tags={"natural": "water"}, osm_id=141),
        _line(axis, name="Axis", osm_id=142)]},
        lat=LAT, lon=LON, radius_m=8000.0)
    inner = water_pack.sector_water_share(features, crs=EPSG, site_xy=_site_xy(),
                                          lat=LAT, lon=LON, ring_m=(500.0, 2000.0))
    total = sum(float(v) for v in inner["by_mountain"].values())
    # озеро ~220×220 м ≈ 0.05 км² в кольце ~11.7 км² → ~0.4 %; линия долю не даёт
    assert 0.0005 < total < 0.02, (
        f"доля воды {total}: линия попала в площадь или полигон потерян")


def test_small_polygons_dropped_from_share():
    """Требование (docs/calc/water_share.md п.3): полигоны меньше 2000 м² отбрасываются —
    фонтан или лужа не вода в смысле формы."""
    from geosite import water_pack

    puddle = [(LON + 0.0001, LAT + 0.0001), (LON + 0.0005, LAT + 0.0001),
              (LON + 0.0005, LAT + 0.0004), (LON + 0.0001, LAT + 0.0004),
              (LON + 0.0001, LAT + 0.0001)]
    features = water.parse_features({"elements": [
        _line(puddle, name="Puddle", waterway="river", tags={"natural": "water"}, osm_id=151)]},
        lat=LAT, lon=LON, radius_m=8000.0)
    inner = water_pack.sector_water_share(features, crs=EPSG, site_xy=_site_xy(),
                                          lat=LAT, lon=LON, ring_m=(500.0, 2000.0))
    total = sum(float(v) for v in inner["by_mountain"].values())
    assert total == 0.0, f"лужа {total:.4f} попала в долю воды"


def test_confluence_needs_two_different_rivers():
    """Требование (README, E-014): слияния — между разными водотоками; куски одной реки
    (даже сшитые в одну линию у острова) не «впадают друг в друга»."""
    a = [(LON - 0.01, LAT), (LON, LAT)]
    b = [(LON, LAT), (LON + 0.01, LAT)]
    payload = {"elements": [_line(a, osm_id=161), _line(b, osm_id=162)]}
    metrics = _measure(payload)
    entries = [m for m in metrics if m.name == "Test River"]
    assert entries, "река из двух кусков потеряна"
    assert entries[0].confluences == [], "куски одной реки не дают слияния"


def test_one_entry_per_name_keeps_main_channel():
    """Требование (README, E-014): у реки одна запись; остаётся кусок с наибольшим
    покрытием русла в радиусе участка, а не ближайший обрывок."""
    stub = [(LON + 0.004, LAT), (LON + 0.005, LAT)]        # ~140 м, разрыв с главным > 150 м
    main = [(LON - 0.02, LAT), (LON - 0.01, LAT), (LON, LAT)]  # ~2.2 км в круге
    payload = {"elements": [_line(stub, osm_id=171), _line(main, osm_id=172)]}
    metrics = _measure(payload)
    entries = [m for m in metrics if m.name == "Test River"]
    assert len(entries) == 1, f"записей {len(entries)}, ждали одну"
    assert entries[0].pieces == 2
    assert entries[0].coords == main, "оставлен обрывок вместо главного русла"


def test_clip_window_is_max_of_1_5r_and_12km():
    """Требование (README): склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    far = [(LON + 0.01 * k, LAT + 0.1) for k in range(20)]
    near = [(LON - 0.01, LAT), (LON, LAT)]
    payload = {"elements": [_line(far, name="Far", osm_id=181),
                            _line(near, name="Near", osm_id=182)]}
    metrics = _measure(payload)
    far_m = [m for m in metrics if m.name == "Far"]
    assert far_m, "дальняя река потеряна целиком вместо обрезки"
    pts = water.to_utm(far_m[0].coords, EPSG) - _site_xy()
    assert float(np.hypot(pts[:, 0], pts[:, 1]).max()) <= 12100, \
        "окно склейки больше max(1.5·R, 12 км)"


def test_tidal_null_when_no_evidence():
    """Требование (README): нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    pts = [(-0.1084, LAT), (-0.0984, LAT), (-0.0884, LAT)]
    payload = {"elements": [_line(pts, name="Unknown Brook", osm_id=191)]}
    metrics = _measure(payload)
    assert metrics
    m = metrics[0]
    assert m.tidal is None, f"tidal={m.tidal} без тега и без берега — догадка"
    assert m.tidal_source is None


def test_waterbody_link_is_not_confluence():
    """Требование (README, E-017): вход русла в водоём пишется в waterbody_links,
    а не в слияния; контуры водоёмов в слияниях не участвуют."""
    lake_ring = [(-0.0784, LAT), (-0.0684, LAT), (-0.0684, LAT + 0.01),
                 (-0.0784, LAT + 0.01), (-0.0784, LAT)]
    river = [(LON - 0.01, LAT), (LON, LAT), (-0.0784, LAT)]   # конец внутри контура
    payload = {"elements": [
        _line(lake_ring, name="Big Lake", waterway="river",
              tags={"natural": "water"}, osm_id=201),
        _line(river, name="Inflow", osm_id=202)]}
    metrics = _measure(payload)
    inflow = [m for m in metrics if m.name == "Inflow"]
    assert inflow, "приток потерян"
    partners = {c["with"] for c in inflow[0].confluences}
    assert "Big Lake" not in partners, "вход в водоём попал в слияния"
    links = {l["water"] for l in inflow[0].waterbody_links}
    assert "Big Lake" in links, "вход русла в водоём не записан в waterbody_links"


def test_bend_inner_outer_by_curvature_center():
    """Требование (README): обнимает или отворачивается — сторона участка относительно
    центра кривизны: inner — участок внутри изгиба, outer — снаружи (反弓)."""
    # дуга радиусом ~900 м, центр в ~1.2 км к северу: участок снаружи окружности,
    # река выгибается к участку → outer
    d, r = 0.0108, 0.0081
    cy = LAT + d
    pts = [(LON + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
           for a in range(-60, 61, 5)]
    payload = {"elements": [_line(pts, name="Arc", osm_id=211)]}
    metrics = _measure(payload)
    assert metrics, "дуга потеряна"
    m = metrics[0]
    assert m.bend == "outer", f"участок снаружи дуги, а bend={m.bend}"
    assert m.curvature_radius_m is not None and m.curvature_radius_m < 5000


def test_bend_inner_when_site_inside_curve():
    """Требование (README): inner — участок внутри изгиба (вода обнимает участок)."""
    # дуга радиусом ~1.2 км, центр в ~1 км к северу: участок внутри окружности
    d, r = 0.009, 0.0108
    cy = LAT + d
    pts = [(LON + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
           for a in range(-60, 61, 5)]
    payload = {"elements": [_line(pts, name="Hug", osm_id=212)]}
    metrics = _measure(payload)
    assert metrics
    m = metrics[0]
    assert m.bend == "inner", f"участок внутри дуги, а bend={m.bend}"


def test_straight_at_site_requires_radius_over_5km():
    """Требование (README): прямой участок у участка — радиус кривизны больше 5 км."""
    pts = [(-0.1084, LAT), (-0.0984, LAT), (-0.0884, LAT)]
    payload = {"elements": [_line(pts, name="Straight", osm_id=221)]}
    metrics = _measure(payload)
    assert metrics
    m = metrics[0]
    assert m.straight_at_site is True
    assert m.bend_kind == "straight"


def test_i07b_short_creek_low_flow_confidence():
    """Требование (docs/calc/invariants.md I-07b): у короткого куска (0 < length_2km < 500)
    с входом и выходом в одной горе причина пишется, flow_confidence понижается до low."""
    pts = [(LON - 0.001, LAT), (LON + 0.001, LAT)]
    payload = {"elements": [_line(pts, name="Creek", waterway="stream", osm_id=231)]}
    metrics = _measure(payload)
    assert metrics, "короткий ручей потерян"
    m = metrics[0]
    if m.in_mountain == m.out_mountain and m.length_2km_m is not None and 0 < m.length_2km_m < 500:
        assert m.same_mountain_reason is not None, "причина совпадения гор не записана"
        assert m.flow_confidence == "low", f"уверенность {m.flow_confidence}, ждали low"


def test_no_empty_overpass_answer_accepted_from_partial_mirror():
    """Требование (water._ask): пустой ответ принимается только после всех зеркал —
    зеркало с частичным покрытием не выдаёт «воды нет» за факт о местности."""
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req.full_url)
        idx = len(calls) - 1

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

            def read(self):
                if idx == 0:
                    return json.dumps({"elements": []}).encode()
                return json.dumps({"elements": [
                    {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
                     "geometry": [{"lat": 51.5, "lon": -0.1}, {"lat": 51.5, "lon": -0.09}]}]}).encode()

        return Resp()

    import urllib.request
    orig = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen
    try:
        payload = water._ask("[out:json];;")
    finally:
        urllib.request.urlopen = orig
    assert len(calls) >= 2, "после пустого ответа первого зеркала остальные не спрашивались"
    assert payload["elements"], "непустой ответ второго зеркала потерян"
>>>

<<<FILE bugs.json
{
  "test_explicit_direction_tag_up_means_flow_against_drawing": "Правило 1 (явный тег direction) ставит flow_chosen = downstream_toward_end при любом значении тега: direction=up (русло нарисовано против течения) не разворачивает направление, и низовий оказывается выше по течению.",
  "test_relation_multipolygon_keeps_all_faces": "_assemble_relation обрезает мультиполигон отношения до limit=8 полигонов: поверхность реки, разрезанной мостами на десятки колец (Темза — 88 полигонов по docs/calc/water_share.md), теряет куски, и доля воды занижается.",
  "test_mouth_hill_is_max_along_profile_not_last_point": "В _water_mouth после нахождения подъёма борта (>20 м) максимум по профилю продолжается лишь до max_steps от точки подъёма, а при упоре стороны в предел (stop_reason != slope) высота борта остаётся накопленной до предела; максимум всего профиля до конца замера не гарантируется.",
  "test_clip_window_is_max_of_1_5r_and_12km": "Окно режется по узлам исходной линии (clip_runs_near оставляет по одной точке снаружи без интерполяции границы): у длинной линии с редкими узлами кусок сохраняет вершины дальше max(1.5·R, 12 км), и геометрия куска выходит за окно.",
  "test_same_mountain_outside_circle_drops_not_zeroes": "Случай I-07b «вне круга выборки» (length_2km_m = 0) срабатывает только при совпадении гор входа и выхода: если концы дальнего русла лежат на разных лучах, in_mountain/out_mountain пишутся, хотя русла в круге 2 км нет вовсе и пара 來水/去水 не измерена; причина «вне круга выборки» при этом тоже не записывается."
}
>>>
