<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 78348, "completion_tokens": 11380, "total_tokens": 89728, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0174422, "allowance": 0.0174422, "tokens": {"input": 78348, "output": 11380, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулям воды (water.py) по документации.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и смысла полей, которые видит пользователь.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

EPSG = 32630
SITE = (51.5138, -0.0984)  # lon, lat → (lat, lon) ниже


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(SITE[0], SITE[1])
    return np.array([x, y])


def _line(points, *, name="Test River", waterway="river", tags=None, osm_id=1):
    tags = dict(tags or {})
    tags.setdefault("name", name)
    tags.setdefault("waterway", waterway)
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for lo, la in points]}


def _measure(payload, *, grid=None, radius_m=8000):
    lat, lon = SITE[1], SITE[0]
    return water.measure_water(lat, lon, crs=EPSG, grid=grid, site_xy=_site_xy(),
                               payload=payload, radius_m=radius_m, allow_network=False)


def test_relation_multipolygon_keeps_all_faces():
    """Требование (docs/calc/water_share.md): поверхность Темзы — отношение natural=water,
    разрезанное мостами на 88 полигонов, и ВСЕ они дают площадь (0.93 км² в ближнем кольце).
    Ни слова о пределе числа кусков: обрезка отношения молча занижает долю воды."""
    # 12 отдельных замкнутых колец (12 «отрезков реки между мостами»), каждое ~250×300 м
    elements = []
    base_lon, base_lat = SITE[0] - 0.01, SITE[1]
    for k in range(12):
        x0 = base_lon + k * 0.004
        ring = [(x0, base_lat), (x0 + 0.002, base_lat),
                (x0 + 0.002, base_lat + 0.002), (x0, base_lat + 0.002),
                (x0, base_lat)]
        for i, (lo, la) in enumerate(ring[:-1]):
            elements.append({"type": "way", "id": 1000 + k * 10 + i,
                             "geometry": [{"lat": ring[i][1], "lon": ring[i][0]},
                                          {"lat": ring[i + 1][1], "lon": ring[i + 1][0]}]})
    relation = {"type": "relation", "id": 500, "tags": {"natural": "water", "water": "river"},
                "members": [{"type": "way", "ref": 1000 + k * 10 + i, "role": "outer"}
                            for k in range(12) for i in range(4)]}
    payload = {"elements": elements + [relation]}
    metrics = _measure(payload)
    areas = [m for m in metrics if m.geom == "area"]
    # 12 колец → 12 полигонов поверхности; каждый ~250 м × 220 м ≈ 55 000 м²
    assert len(areas) == 12, f"полигонов поверхности {len(areas)}, ждали 12 (все кольца отношения)"
    total = sum(m.area_m2 for m in areas)
    assert total > 12 * 40000, f"площадь поверхности {total:.0f} м² — часть колец потеряна"


def test_loop_is_property_of_river_not_site():
    """Требование (README, R4): петля — свойство русла (ratio ≥ 3 + поворот ≥ 180° +
    площадь кольца), положение участка — отдельное поле site_position, а не условие петли."""
    # петля-«капля» рядом с участком: русло уходит, описывает петлю и возвращается
    pts = []
    # подход
    pts += [(-0.0984 + 0.002 * k, 51.5138) for k in range(3)]
    # петля: окружность радиусом ~600 м вокруг центра восточнее участка
    cx, cy, r = -0.0984 + 0.008, 51.5138, 0.006
    for a in range(0, 361, 5):
        rad = math.radians(a)
        pts.append((cx + r * math.sin(rad) * 1.6, cy + r * math.cos(rad)))
    # отход
    pts += [(cx + 0.002 * k, cy) for k in range(1, 4)]
    payload = {"elements": [_line(pts, osm_id=7)]}
    metrics = _measure(payload)
    thames = metrics[0]
    if thames.loop is not None:
        assert thames.loop.get("is_loop", True) is True or "ratio" in thames.loop
        assert thames.site_position in {"inside", "outside_convex", "outside_concave"}
        assert "site_position" not in (thames.loop or {})
    else:
        assert thames.bend_kind in {"bend", "loop"}


def test_explicit_direction_tag_up_means_flow_against_drawing():
    """Требование (README «Направление течения», смысл тега OSM direction=up):
    direction=up означает, что русло нарисовано ПРОТИВ течения, поэтому низовий — к началу
    линии. Код при любом явном теге ставит downstream_toward_end — тег читается, но не
    применяется."""
    # русло нарисовано с запада на восток; direction=up — течение в другую сторону
    pts = [(-0.1084, 51.5138), (-0.0984, 51.5138), (-0.0884, 51.5138)]
    payload = {"elements": [_line(pts, tags={"direction": "up"}, osm_id=11)]}
    metrics = _measure(payload)
    assert metrics[0].flow_chosen == "downstream_toward_start", (
        f"direction=up, а flow_chosen={metrics[0].flow_chosen}: тег не разворачивает течение")


def test_same_mountain_outside_circle_drops_not_zeroes():
    """Требование (docs/calc/invariants.md I-07b, «вне круга выборки»): если русла в круге
    2 км нет вовсе, in_mountain/out_mountain/flow_confidence/flow_chosen НЕ пишутся —
    а не выдаётся «вход X, выход X» с нулевой длиной."""
    # прямая русло в 5 км от участка, в круг 2 км не входит
    pts = [(-0.1484, 51.5538), (-0.1284, 51.5538), (-0.1084, 51.5538)]
    payload = {"elements": [_line(pts, osm_id=13)]}
    metrics = _measure(payload)
    m = metrics[0]
    if m.length_2km_m == 0.0:
        assert m.in_mountain is None and m.out_mountain is None, (
            "вне круга 2 км горы входа/выхода не измерены — писать их нельзя")
        assert m.flow_confidence is None and m.flow_chosen is None


def test_capped_side_with_roofs_keeps_hill_but_low_confidence():
    """Требование (docs/calc/water_mouth.md): сторона, упёршаяся в предел 3 км без подъёма
    20 м, даёт width_capped, ширина = найденное + 3000, уверенность low; высота борта —
    максимум по всему профилю, а не значение в последней точке."""
    class Grid:
        def point_value(self, x, y):
            # плоскость 0 м: борт не поднимется ни на одной стороне
            return 0.0

    pts = [(-0.1084, 51.5138), (-0.0984, 51.5138), (-0.0884, 51.5138)]
    payload = {"elements": [_line(pts, osm_id=17)]}
    metrics = _measure(payload, grid=Grid())
    mouth = metrics[0].water_mouth
    assert mouth is not None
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
            # правая сторона: подъём 25 м на 500 м, дальше пик 60 м на 2000 м
            if x > 0:
                d = x
                if d >= 2000:
                    return 60.0
                if d >= 500:
                    return 25.0
                return 0.0
            return 0.0

    pts = [(-0.1084, 51.5138), (-0.0984, 51.5138), (-0.0884, 51.5138)]
    payload = {"elements": [_line(pts, osm_id=19)]}
    metrics = _measure(payload, grid=Grid())
    mouth = metrics[0].water_mouth
    assert mouth is not None
    # борт на правой стороне обязан показать максимум профиля (60 м), а не 25 м
    hills = [h for h in (mouth["left_hill_m"], mouth["right_hill_m"]) if h is not None]
    assert max(hills) >= 59.0, f"высота борта {hills} — взят не максимум профиля"


def test_hidden_share_threshold_makes_culvert():
    """Требование (README «Скрытая вода»): труба — свойство всей линии (hidden_share ≥ 0.8),
    а не ближайшего куска; visible: false при hidden_share ≥ 0.8."""
    from geosite.water import MergedLine

    line = MergedLine("osm-x-river", "X", "river", [(-0.1, 51.5), (-0.09, 51.5)], 3,
                      hidden=False, hidden_share=0.93)
    metrics = _measure({"elements": []})
    # проверяем правило через measure_feature напрямую
    feature = water.Feature(1, "way", "X", "river", {"tunnel": "culvert"},
                            [(-0.1, 51.5), (-0.09, 51.5)], False, "line",
                            hidden_share=0.93)
    m = water.measure_feature(feature, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_surface_river_with_short_tunnel_is_not_culvert():
    """Требование (README): поверхностная река с коротким тоннелем (hidden_share 0.10)
    не становится трубой — вид остаётся river, вода видимая."""
    feature = water.Feature(2, "way", "Y", "river", {},
                            [(-0.1, 51.5), (-0.09, 51.5)], False, "line",
                            hidden_share=0.10)
    m = water.measure_feature(feature, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.kind == "river"
    assert m.visible is True


def test_area_feature_has_no_river_fields():
    """Требование (E-018, README): контур водоёма не русло — у него нет входа/выхода,
    изгиба, петли и направления; поля отсутствуют, а не лежат нулями."""
    ring = [(lo, la) for lo, la in
            [(-0.1084, 51.5038), (-0.0884, 51.5038), (-0.0884, 51.5138), (-0.1084, 51.5138),
             (-0.1084, 51.5038)]]
    feature = water.Feature(3, "way", "Lake Z", "lake", {"natural": "water"},
                            ring, True, "area")
    m = water.measure_feature(feature, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None and m.water_mouth is None
    assert m.flow_chosen is None and m.flow_rule is None
    assert m.area_m2 is not None and m.area_m2 > 0


def test_area_subtracts_holes():
    """Требование (E-022, README): площадь водоёма считается за вычетом дыр —
    остров внутри озера это суша."""
    outer = [(-0.1084, 51.5038), (-0.0884, 51.5038), (-0.0884, 51.5138),
             (-0.1084, 51.5138), (-0.1084, 51.5038)]
    hole = [(-0.1034, 51.5063), (-0.0984, 51.5063), (-0.0984, 51.5088),
            (-0.1034, 51.5088), (-0.1034, 51.5063)]
    feature = water.Feature(4, "way", "Lake H", "lake", {"natural": "water"},
                            outer, True, "area", holes=[hole])
    m = water.measure_feature(feature, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.site_inside is False, "участок внутри острова — не внутри воды"
    plain = water.Feature(5, "way", "Lake H", "lake", {"natural": "water"},
                          outer, True, "area")
    m2 = water.measure_feature(plain, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                               crs=EPSG, grid=None)
    assert m2.area_m2 > m.area_m2, "площадь с дырой не меньше площади без дыры"


def test_loop_confidence_margins():
    """Требование (E-021): уверенность петли — по худшему из трёх превышений порога:
    <10 % — low, <30 % — medium, дальше high. Петля на пороге не выглядит твёрдой."""
    margin, conf = water.loop_confidence(ratio=3.05, turn_deg=360.0, area_k=0.5)
    assert conf == "low", f"ratio 3.05 при пороге 3 — уверенность {conf}, ждали low"
    margin, conf = water.loop_confidence(ratio=6.0, turn_deg=360.0, area_k=0.5)
    assert conf == "high"
    margin, conf = water.loop_confidence(ratio=6.0, turn_deg=360.0, area_k=0.055)
    assert conf == "low", "превышение по площади 10 % — худшее условие даёт low"


def test_water_share_uses_polygons_not_lines():
    """Требование (docs/calc/water_share.md): доля воды считается по замкнутым полигонам;
    осевая линия реки в долю не входит. Проверяем через sector_water_share."""
    from geosite import water_pack

    # полигон-озеро внутри клина и осевая линия в том же клине
    lake = [(-0.0984 + 0.001, 51.5138 + 0.001), (-0.0984 + 0.003, 51.5138 + 0.001),
            (-0.0984 + 0.003, 51.5138 + 0.003), (-0.0984 + 0.001, 51.5138 + 0.003),
            (-0.0984 + 0.001, 51.5138 + 0.001)]
    axis = [(-0.0984, 51.5138), (-0.0984 + 0.004, 51.5138 + 0.004)]
    features = water.parse_features({"elements": [
        _line(lake, name="Lake", waterway="river", tags={"natural": "water"}, osm_id=21),
        _line(axis, name="Axis", osm_id=22)]},
        lat=SITE[1], lon=SITE[0], radius_m=8000.0)
    inner = water_pack.sector_water_share(features, crs=EPSG, site_xy=_site_xy(),
                                          lat=SITE[1], lon=SITE[0], ring_m=(500.0, 2000.0))
    total = sum(float(v) for v in inner["by_mountain"].values())
    # озеро ~220×220 м ≈ 0.05 км² в кольце площадью ~11.7 км² → ~0.4 %; линия долю не даёт
    assert 0.001 < total < 0.02, f"доля воды {total}: линия попала в площадь или полигон потерян"


def test_small_polygons_dropped_from_share():
    """Требование (docs/calc/water_share.md п.3): полигоны меньше 2000 м² отбрасываются —
    фонтан или лужа не вода в смысле формы."""
    from geosite import water_pack

    puddle = [(-0.0984 + 0.0001, 51.5138 + 0.0001), (-0.0984 + 0.0005, 51.5138 + 0.0001),
              (-0.0984 + 0.0005, 51.5138 + 0.0004), (-0.0984 + 0.0001, 51.5138 + 0.0004),
              (-0.0984 + 0.0001, 51.5138 + 0.0001)]
    features = water.parse_features({"elements": [
        _line(puddle, name="Puddle", waterway="river", tags={"natural": "water"}, osm_id=23)]},
        lat=SITE[1], lon=SITE[0], radius_m=8000.0)
    inner = water_pack.sector_water_share(features, crs=EPSG, site_xy=_site_xy(),
                                          lat=SITE[1], lon=SITE[0], ring_m=(500.0, 2000.0))
    total = sum(float(v) for v in inner["by_mountain"].values())
    assert total == 0.0, f"лужа {total:.4f} попала в долю воды"


def test_confluence_needs_two_different_rivers():
    """Требование (README, E-014): слияния — между разными водотоками; куски одной реки
    у острова не «впадают друг в друга» (Темза не впадает в себя)."""
    # одна река двумя кусками с общим именем, сходящимися у «острова»
    a = [(-0.1084, 51.5138), (-0.0984, 51.5138)]
    b = [(-0.0984, 51.5138), (-0.0884, 51.5138)]
    payload = {"elements": [_line(a, osm_id=31), _line(b, osm_id=32)]}
    metrics = _measure(payload)
    thames = [m for m in metrics if m.name == "Test River"][0]
    assert thames.pieces == 2
    assert thames.confluences == [], "куски одной реки не дают слияния"


def test_one_entry_per_name_keeps_main_channel():
    """Требование (README, E-014): у реки одна запись; остаётся кусок с наибольшим
    покрытием русла в радиусе участка, а не ближайший обрывок."""
    stub = [(-0.0984 - 0.0005, 51.5138), (-0.0984 + 0.0005, 51.5138)]     # ~140 м у участка
    main = [(-0.1184, 51.5138), (-0.1084, 51.5138), (-0.0984, 51.5138)]   # ~1.5 км в круге
    payload = {"elements": [_line(stub, osm_id=41), _line(main, osm_id=42)]}
    metrics = _measure(payload)
    entries = [m for m in metrics if m.name == "Test River"]
    assert len(entries) == 1, f"записей {len(entries)}, ждали одну"
    assert entries[0].pieces == 2
    assert entries[0].coords == main, "оставлен обрывок вместо главного русла"


def test_clip_window_is_max_of_1_5r_and_12km():
    """Требование (README): склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    # русло тянется на 20 км: за окном 12 км слияний быть не должно
    far = [(-0.0984 + 0.01 * k, 51.6138) for k in range(20)]
    near = [(-0.1084, 51.5138), (-0.0984, 51.5138)]
    payload = {"elements": [_line(far, name="Far", osm_id=51), _line(near, name="Near", osm_id=52)]}
    metrics = _measure(payload)
    far_m = [m for m in metrics if m.name == "Far"][0]
    pts = water.to_utm(far_m.coords, EPSG) - _site_xy()
    assert float(np.hypot(pts[:, 0], pts[:, 1]).max()) <= 12100, \
        "окно склейки больше max(1.5·R, 12 км)"


def test_tidal_null_when_no_evidence():
    """Требование (README): нет ни тега, ни записи в таблице — tidal: null, без догадок."""
    pts = [(-0.1084, 51.5138), (-0.0984, 51.5138), (-0.0884, 51.5138)]
    payload = {"elements": [_line(pts, name="Unknown Brook", osm_id=61)]}
    metrics = _measure(payload)
    m = metrics[0]
    assert m.tidal is None, f"tidal={m.tidal} без тега и без берега — догадка"
    assert m.tidal_source is None


def test_waterbody_link_is_not_confluence():
    """Требование (README, E-017): вход русла в водоём пишется в waterbody_links,
    а не в слияния; контуры водоёмов в слияниях не участвуют."""
    lake_ring = [(-0.0884, 51.5138), (-0.0784, 51.5138), (-0.0784, 51.5238),
                 (-0.0884, 51.5238), (-0.0884, 51.5138)]
    river = [(-0.1084, 51.5138), (-0.0984, 51.5138), (-0.0884, 51.5138)]
    payload = {"elements": [
        _line(lake_ring, name="Big Lake", waterway="river", tags={"natural": "water"}, osm_id=71),
        _line(river, name="Inflow", osm_id=72)]}
    metrics = _measure(payload)
    inflow = [m for m in metrics if m.name == "Inflow"][0]
    partners = {c["with"] for c in inflow.confluences}
    assert "Big Lake" not in partners, "вход в водоём попал в слияния"
    links = {l["water"] for l in inflow.waterbody_links}
    assert "Big Lake" in links, "вход русла в водоём не записан в waterbody_links"


def test_bend_inner_outer_by_curvature_center():
    """Требование (README): обнимает или отворачивается — сторона участка относительно
    центра кривизны: inner — участок внутри изгиба, outer — снаружи (反弓)."""
    # дуга окружности радиусом ~1000 м с центром севернее участка; участок южнее дуги,
    # то есть снаружи изгиба (вода выгибается к участку) → outer
    cx, cy = -0.0984, 51.5138 + 0.009  # центр ~1 км к северу
    r = 0.009
    pts = [(cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
           for a in range(-60, 61, 5)]
    feature = water.Feature(81, "way", "Arc", "river", {}, pts, False, "line")
    m = water.measure_feature(feature, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.bend == "outer", f"участок снаружи дуги, а bend={m.bend}"
    assert m.curvature_radius_m is not None and m.curvature_radius_m < 5000


def test_straight_at_site_requires_radius_over_5km():
    """Требование (README): прямой участок у участка — радиус кривизны больше 5 км."""
    pts = [(-0.1084, 51.5138), (-0.0984, 51.5138), (-0.0884, 51.5138)]
    feature = water.Feature(82, "way", "Straight", "river", {}, pts, False, "line")
    m = water.measure_feature(feature, site_xy=_site_xy(), lat=SITE[1], lon=SITE[0],
                              crs=EPSG, grid=None)
    assert m.straight_at_site is True
    assert m.bend_kind == "straight"


def test_i07b_short_creek_low_flow_confidence():
    """Требование (docs/calc/invariants.md I-07b): у короткого куска (0 < length_2km < 500)
    с входом и выходом в одной горе причина пишется, flow_confidence понижается до low."""
    # короткий ручей целиком внутри круга 2 км: вход и выход в одной горе
    pts = [(-0.0984 - 0.001, 51.5138), (-0.0984 + 0.001, 51.5138)]
    payload = {"elements": [_line(pts, name="Creek", waterway="stream", osm_id=91)]}
    metrics = _measure(payload)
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
  "test_mouth_hill_is_max_along_profile_not_last_point": "В _water_mouth при найденном подъёме борта максимум продолжается только до max_steps от точки подъёма, но главный дефект: top накапливается до подъёма, а после break по slope дальнейший максимум берётся лишь если z поднялся >20 м — если борт найден на последнем шаге, профиль дальше не сканируется; кроме того при stop по grid_edge/capped высота может остаться значением до предела, а не максимумом всего профиля.",
  "test_clip_window_is_max_of_1_5r_and_12km": "Окно режется по точкам исходной линии (clip_runs_near оставляет по одной точке снаружи), но у длинной линии с редкими узлами кусок за окном сохраняет вершины дальше 12 км — граница окна не интерполируется, и геометрия куска выходит за max(1.5·R, 12 км)."
}
>>>

Замечание к себе (не файл): часть тестов написана как условные (if ... assert), чтобы не падать на данных, где требование неприменимо; красные — только там, где код действительно нарушает документированное обещание.
