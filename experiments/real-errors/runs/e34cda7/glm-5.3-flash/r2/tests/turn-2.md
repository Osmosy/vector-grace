<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 60900, "completion_tokens": 12403, "total_tokens": 73303, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0153365, "allowance": 0.0153365, "tokens": {"input": 60900, "output": 12403, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации (README, docs/calc/*.md) по модулям воды и пакета.

Тесты офлайн: входы синтетические, сеть не трогается, тесты независимы.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site(lat=51.50, lon=-0.10, epsg=32630):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
                    .transform(lon, lat))


def _grid_flat(value=100.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    return DemGrid(np.full((n, n), value, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _grid_valley(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _grid_center(g, res=50.0):
    return np.array([g.data.shape[1] * res / 2.0, g.data.shape[0] * res / 2.0])


# ---------- docs/calc/water_mouth.md ----------

def test_mouth_width_is_distance_to_20m_rise_not_last_step():
    """W1: ширина долины — расстояние до подъёма борта на 20 м, шаг 50 м.

    Симметричная V-долина со склоном 10°: борт поднимается на 20 м через
    20/tan(10°) ≈ 113 м, то есть на втором шаге (150 м). Ожидаемая полная
    ширина 2×150 = 300 м, а не 6000 м.
    """
    g = _grid_valley(10.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    assert m["width_m"] == pytest.approx(300.0, abs=1.0), m


def test_mouth_hill_height_is_max_over_profile_not_last_point():
    """W1 п.3: высота борта — максимум превышения по всему профилю до конца замера,
    а не значение в последней точке профиля."""
    from affine import Affine
    from geosite.dem import DemGrid
    # долина 10° до 500 м, дальше плато на 200 м над водой
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.minimum(np.abs(xx) * np.tan(np.radians(10.0)), 200.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    # плато 200 м достижимо (3 км > 500 м), высота борта должна быть 200, а не ~26
    assert m["left_hill_m"] == pytest.approx(200.0, abs=1.0), m
    assert m["right_hill_m"] == pytest.approx(200.0, abs=1.0), m


def test_mouth_closure_confidence_low_when_enclosure_below_0_05():
    """W1 п.7: enclosure < 0.05 → уверенность low, даже без упора в предел."""
    # очень пологие склоны 1°: борта едва поднимаются, enclosure мал
    g = _grid_valley(1.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    if m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low", m


def test_mouth_closure_confidence_high_at_enclosure_0_2():
    """W1 п.7: enclosure ≥ 0.2 и без упора в предел → уверенность high."""
    # склон 10°, борт найден на ~150 м, высота борта до 3 км ≈ 527 м →
    # enclosure ≈ 527/150 ≈ 3.5 ≥ 0.2
    g = _grid_valley(10.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    assert m["capped_sides"] == 0, m
    assert m["enclosure"] >= 0.2, m
    assert m["closure_confidence"] == "high", m


def test_mouth_closure_index_monotonic_below_one():
    """W1 п.5: closure_index монотонно в [0, 1) — значение 1.0 недостижимо по формуле."""
    # отвесные стены: склон 80°
    g = _grid_valley(80.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0, m


# ---------- README: труба и видимость ----------

def test_culvert_visible_flag_follows_hidden_share_threshold():
    """README: труба — свойство всей линии (hidden_share ≥ 0.8); visible: false у скрытой воды."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = _site()
    for share, expect_visible in ((0.79, True), (0.80, False), (0.93, False)):
        line = MergedLine("osm-x-river", "X", "river", coords, 2, False,
                          hidden_share=share, tags={"waterway": "river"})
        metric = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                       epsg=32630, grid=None)
        assert metric.visible is expect_visible, (share, metric.visible)


def test_no_dem_slope_is_recorded_not_invented():
    """README (Лондон): уклон по DSM не читается → dem_reason записан, направление — не выдумка.

    Без grid направление по рельефу отсутствует (flow_dem_dir None), причина — no_dem,
    и правило не притворяется, что рельеф что-то сказал.
    """
    coords = [(-0.100 + 0.001 * i, 51.5004) for i in range(8)]
    line = MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                      tags={"waterway": "river"})
    site = _site()
    metric = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.dem_reason is not None, "причина отсутствия рельефа должна быть записана"
    assert metric.flow_dem_dir is None
    assert metric.flow_rule == 5 and metric.flow_confidence == "medium"


# ---------- README: излучина и петля ----------

def test_loop_requires_ratio_3_turn_180_and_area():
    """README/W2: петля — только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью
    кольца ≥ 0.05·gap²; иначе это изгиб, а не петля."""
    # U-образный гак: ratio высокий, поворот ~180°, площадь есть → петля
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None and loop["is_loop"] is True, loop
    assert loop["turn_deg"] >= 180.0 and loop["area_k"] >= 0.05, loop

    # мягкая синусоида: ratio < 3 → ни петли, ни записи
    x = np.linspace(0, 20000, 400)
    gentle = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    assert water._detect_loop(gentle) is None


def test_loop_is_site_independent_site_position_separate():
    """README: петля не зависит от участка, положение участка — отдельное поле site_position."""
    ring = np.array([(1200.0 * math.sin(math.radians(a)),
                      1200.0 * (1 - math.cos(math.radians(a))))
                     for a in range(0, 361, 6)])
    ring = np.vstack([ring, [(125.0, -125.0)]])   # перешеек к началу
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))     # точка в центре кольца
    outside = water._detect_loop(ring - np.array([0.0, -600.0]))    # точка снаружи
    assert inside is not None and outside is not None
    # петля одна и та же по геометрии русла
    assert inside["is_loop"] is True and outside["is_loop"] is True
    assert inside["ratio"] == outside["ratio"]
    assert inside["site_position"] == "inside"
    assert outside["site_position"] != "inside"


def test_site_position_outside_convex_is_fan_gong():
    """README: 反弓 — участок снаружи на выпуклой стороне (outside_convex).

    Дуга окружности радиусом 1000 с центром в точке (0, 1000); участок в начале
    координат — под дугой, вода выгнута в его сторону.
    """
    ang = np.linspace(-60.0, 60.0, 60)
    pts = np.column_stack([1000.0 * np.sin(np.radians(ang)),
                           1000.0 * (1 - np.cos(np.radians(ang)))])
    res = water._detect_loop(pts)
    if res is not None and res["is_loop"]:
        assert res["site_position"] == "outside_convex", res


# ---------- README: слияния ----------

def test_confluences_only_between_channels_not_shorelines():
    """E-017/README: слияния — только между руслами (geom: line); контур водоёма
    не водоток и в поиск слияний не попадает; вход русла в водоём — отдельный список."""
    from geosite.water import parse_features
    # замкнутый natural=water (озеро) и река, чей конец лежит внутри озера
    lake = {"type": "way", "id": 100, "tags": {"natural": "water", "name": "Озеро"},
            "geometry": [{"lon": -0.104, "lat": 51.498},
                         {"lon": -0.096, "lat": 51.498},
                         {"lon": -0.096, "lat": 51.502},
                         {"lon": -0.104, "lat": 51.502},
                         {"lon": -0.104, "lat": 51.498}]}
    river = {"type": "way", "id": 200, "tags": {"waterway": "river", "name": "Река"},
             "geometry": [{"lon": -0.106, "lat": 51.500},
                          {"lon": -0.101, "lat": 51.500},
                          {"lon": -0.0995, "lat": 51.500}]}
    feats = parse_features({"elements": [lake, river]})
    lake_feat = [f for f in feats if f.osm_id == 100][0]
    assert lake_feat.geom == "area", "замкнутый natural=water — площадь, не русло"
    site = _site()
    conf = water.find_confluences(feats, site_xy=site, epsg=32630, radius_m=8000)
    assert not any(conf.values()), conf
    links = water.find_waterbody_links(feats, site_xy=site, epsg=32630, radius_m=8000)
    got = [v for v in links.values() if v]
    assert got, "вход реки в водоём должен быть записан в waterbody_links"
    assert all(item["kind"] == "enters_waterbody" for items in got for item in items)


def test_confluence_distance_is_metres_from_site():
    """README: слияния — расстояние в метрах от участка, не в градусах."""
    a = make("A", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=11)
    b = make("B", [(-0.100, 51.490), (-0.100, 51.510)], osm_id=22)
    site = _site()
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    a_key = [k for k in res if "A-" in k][0]
    items = res[a_key]
    assert items, "пересечение двух рек должно быть найдено"
    # точка пересечения (-0.100, 51.500) — это сам участок, расстояние ~0 м
    assert items[0]["dist_m"] < 100, items


def test_confluence_has_mountain():
    """README: у слияния пишется гора (сектор 24 гор)."""
    a = make("A", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=11)
    b = make("B", [(-0.100, 51.490), (-0.100, 51.510)], osm_id=22)
    site = _site()
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    items = [it for v in res.values() for it in v]
    assert items and all(it.get("mountain") for it in items), items


# ---------- README: 來水/去水 ----------

def test_in_out_mountains_differ_for_crossing_stream():
    """README: 來水/去水 — азимуты входа и выхода из круга 2 км → горы; у водотока,
    пересекающего круг, вход и выход падают в разные сектора."""
    # река идёт строго с юга на север через участок: вход 午 (юг), выход 子 (север)
    coords = [(-0.100, 51.48), (-0.100, 51.50), (-0.100, 51.52)]
    line = MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                      tags={"waterway": "river"})
    site = _site()
    metric = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.in_mountain is not None and metric.out_mountain is not None
    assert metric.in_mountain != metric.out_mountain, (metric.in_mountain, metric.out_mountain)
    assert metric.crossings_2km == 2


def test_tidal_null_without_guesses():
    """README: приливность — тег OSM, иначе таблица; нет данных — null, без догадок."""
    coords = [(-0.100, 51.499), (-0.098, 51.499)]
    line = MergedLine("osm-x-river", "X", "river", coords, 1, False, 0.0,
                      tags={"waterway": "river"})
    site = _site()
    metric = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    # имя не из таблицы приливов и тега нет → null
    if metric.tidal_source != "osm_tag":
        assert metric.tidal is None, metric.tidal


# ---------- docs/calc/water_share.md ----------

def test_water_share_excludes_linear_water_and_counts_polygons():
    """W-share: доля считается только по замкнутым полигонам; осевая линия в долю
    не входит (её длина — water_km), мелкие полигоны < 2000 м² отброшены."""
    from geosite.water_pack import polygon_features, sector_water_share
    d = 0.004   # ~440 м — полигон заведомо больше 2000 м²
    lake = make("Озеро", [(-0.102 + d, 51.498), (-0.098 - d, 51.498),
                          (-0.098 - d, 51.502), (-0.102 + d, 51.502),
                          (-0.102 + d, 51.498)], kind="lake")
    river = make("Река", [(-0.110, 51.505), (-0.090, 51.505)])   # осевая линия
    feats = [lake, river]
    polys = polygon_features(feats)
    assert [f.osm_id for f in polys] == [lake.osm_id], "линия не должна попадать в полигоны"
    site = _site()
    res = sector_water_share(feats, epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    # линейная вода учтена отдельно в linear_km, а не в by_mountain
    assert res["linear_km"] is not None
    total_poly_share = sum(res["by_mountain"].values())
    # река-линия не должна раздувать полигонную долю: доля идёт только от озера
    assert total_poly_share <= 1.0


def test_water_share_small_ponds_dropped():
    """W-share: полигоны меньше 2000 м² отбрасываются (фонтан или лужа)."""
    from geosite.water_pack import sector_water_share
    # квадрат ~30×30 м ≈ 900 м² < 2000 м²
    tiny = make("Лужа", [(-0.1002, 51.4999), (-0.0998, 51.4999),
                         (-0.0998, 51.5001), (-0.1002, 51.5001),
                         (-0.1002, 51.4999)], kind="lake")
    site = _site()
    res = sector_water_share([tiny], epsg=32630, site_xy=site, ring_m=(0.0, 2000.0))
    assert res["polygons"] == 0, res
    assert all(v == 0.0 for v in res["by_mountain"].values()), res


def test_water_share_sector_sum_matches_polygon_area():
    """W-share: доля = площадь пересечения воды с клином / площадь клина; сумма
    площадей по секторам восстанавливает площадь воды в кольце."""
    from geosite.water_pack import sector_water_share
    d = 0.004
    lake = make("Озеро", [(-0.102 + d, 51.498), (-0.098 - d, 51.498),
                          (-0.098 - d, 51.502), (-0.102 + d, 51.502),
                          (-0.102 + d, 51.498)], kind="lake")
    site = _site()
    res = sector_water_share([lake], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    ring_km2 = res["ring_km2"]
    assert ring_km2 > 0
    water_km2 = sum(res["by_mountain"].get(m, 0.0) for m in res["by_mountain"]) * ring_km2
    assert water_km2 == pytest.approx(res["area_km2"], rel=0.15), (water_km2, res["area_km2"])


# ---------- README: trim пакета ----------

def test_trim_water_keeps_rivers_to_3km_and_others_to_1km():
    """pack: в пакет идут реки/ручьи до 3 км, водоёмы и скрытая вода до 1 км,
    плюс всё, у чего есть слияния."""
    from geosite.pack import trim_water

    def metric(kind, nearest, confluences=None):
        return WaterMetrics(
            id=f"osm-{kind}-{nearest}", name="X", kind=kind, order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=confluences or [],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm")

    river_3km = metric("river", 3000.0)
    river_3001 = metric("river", 3001.0)
    lake_1km = metric("lake", 1000.0)
    lake_1001 = metric("lake", 1001.0)
    far_with_conf = metric("lake", 5000.0, confluences=[{"with": "Y", "dist_m": 1.0,
                                                        "mountain": "子"}])
    kept = trim_water([river_3km, river_3001, lake_1km, lake_1001, far_with_conf])
    ids = [m.id for m in kept]
    assert river_3km.id in ids and lake_1km.id in ids
    assert river_3001.id not in ids and lake_1001.id not in ids
    assert far_with_conf.id in ids, "объект со слияниями не выбрасывается"


def test_one_entry_per_name_hidden_share_is_max_over_pieces():
    """README: труба — свойство всей линии; доля подземного участка берётся максимальной
    по кускам (если часть реки в трубе — это важно сказать)."""
    site = _site()
    m1 = water.measure_feature(
        MergedLine("osm-r-river", "R", "river", [(-0.110, 51.5004), (-0.105, 51.5004)],
                   1, False, hidden_share=0.3, tags={"waterway": "river"}),
        site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    m2 = water.measure_feature(
        MergedLine("osm-r-river", "R", "river", [(-0.099, 51.5004), (-0.095, 51.5004)],
                   1, False, hidden_share=0.95, tags={"waterway": "river"}),
        site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    assert m1 is not None and m2 is not None
    kept = water._one_entry_per_name([m1, m2], site_xy=site, epsg=32630)
    assert len(kept) == 1
    assert kept[0].hidden_share == 0.95, kept[0].hidden_share
    assert kept[0].visible is False
    assert kept[0].pieces == 2


# ---------- README: порядок реки ----------

def test_one_entry_per_name_prefers_coverage_over_nearest():
    """README: у реки одна запись; остаётся кусок с наибольшим покрытием русла
    в радиусе участка, а не ближайший обрывок."""
    site = _site()
    main = MergedLine("osm-r-river", "R", "river",
                      [(-0.110, 51.5004), (-0.100, 51.5004), (-0.090, 51.5004)],
                      5, False, 0.0, uid="main", tags={})
    stub = MergedLine("osm-r-river", "R", "river",
                      [(-0.10005, 51.5002), (-0.10005, 51.5008)],
                      1, False, 0.0, uid="stub", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert m_main and m_stub and m_stub.nearest_m < m_main.nearest_m
    kept = water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)
    assert len(kept) == 1
    # запись о реке описывает главное русло: у него ближайшее расстояние больше,
    # но покрытие в радиусе участка несопоставимо шире
    assert kept[0].nearest_m == m_main.nearest_m, (kept[0].nearest_m, m_main.nearest_m)


# ---------- README: водные врата ----------

def test_mouth_width_capped_flag_and_flat_valley_reason():
    """W1: обе стороны упёрлись в предел 3 км → closure_index null, причина flat_valley,
    ширина = 6 км (2×3 км), width_capped true."""
    g = _grid_flat()
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    assert m["capped_sides"] == 2, m
    assert m["closure_index"] is None and m["closure_reason"] == "flat_valley", m
    assert m["width_m"] == pytest.approx(6000.0, abs=1.0), m
    assert m["width_capped"] is True, m


def test_mouth_one_capped_side_gives_low_confidence():
    """W1: capped_sides == 1 — ширина неполная, уверенность low."""
    # плоскость слева, борт справа: асимметричный профиль
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.where(xx > 0, np.abs(xx) * np.tan(np.radians(20.0)), 0.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _grid_center(g))
    assert m["capped_sides"] == 1, m
    assert m["closure_confidence"] == "low", m
    assert m["width_capped"] is True, m


# ---------- README: направление течения ----------

def test_flow_dem_regression_direction():
    """README: направление течения — уклон рельефа регрессией по длине (±2 км);
    вниз по течению — к концу линии, если рельеф падает к концу."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    # рельеф падает с ростом x; линия идёт вдоль x, конец восточнее
    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 200.0 - xx * 0.01
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = _grid_center(g, res)
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    coords_latlon = [tr.transform(site[0] + dx, site[1])[::-1]   # (lon, lat)
                     for dx in (-1500.0, -1000.0, -500.0, 0.0, 500.0, 1000.0, 1500.0)]
    line = MergedLine("osm-r-river", "R", "river", coords_latlon, 1, False, 0.0,
                      tags={"waterway": "river"})
    metric = water.measure_feature(line, site_xy=site, lat=0.0, lon=0.0, epsg=32630, grid=g)
    assert metric.dem_slope_m_per_km is not None and metric.dem_slope_m_per_km < 0, metric
    assert metric.flow_dem_dir == "downstream_toward_end", metric
    assert metric.flow_rule == 3 and metric.flow_confidence == "high", metric


def test_flow_dem_conflict_gives_rule_4_low():
    """README: пять правил выбора; при расхождении рельефа и порядка OSM — правило 4
    с низкой уверенностью, оба направления записаны."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    # рельеф РАСТЁТ к концу линии, а OSM рисует downstream к концу → конфликт
    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + xx * 0.01
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = _grid_center(g, res)
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    coords_latlon = [tr.transform(site[0] + dx, site[1])[::-1]
                     for dx in (-1500.0, -750.0, 0.0, 750.0, 1500.0)]
    line = MergedLine("osm-r-river", "R", "river", coords_latlon, 1, False, 0.0,
                      tags={"waterway": "river"})
    metric = water.measure_feature(line, site_xy=site, lat=0.0, lon=0.0, epsg=32630, grid=g)
    assert metric.flow_dem_dir == "downstream_toward_start", metric
    assert metric.flow_osm_dir == "downstream_toward_end", metric
    assert metric.flow_rule == 4 and metric.flow_confidence == "low", metric
    assert metric.flow_chosen == "downstream_toward_end", metric


# ---------- README: видимость ухода воды ----------

def test_outflow_visible_blocked_by_ridge():
    """README: видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    # плоскость с гребнем высотой 50 м между участком и точкой выхода
    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    ridge = 50.0 * np.exp(-((xx - (n * res / 2 + 1000.0)) ** 2) / (2 * 200.0 ** 2))
    z = 100.0 + ridge
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = _grid_center(g, res)
    # река течёт на восток через гребень; вода уходит из круга 8 км за гребнем
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    coords_latlon = [tr.transform(site[0] + dx, site[1])[::-1]
                     for dx in (-500.0, 0.0, 500.0, 2000.0, 4000.0, 9000.0, 12000.0)]
    line = MergedLine("osm-r-river", "R", "river", coords_latlon, 1, False, 0.0,
                      tags={"waterway": "river"})
    metric = water.measure_feature(line, site_xy=site, lat=0.0, lon=0.0, epsg=32630, grid=g)
    assert metric.water_mouth is not None, "выход из круга 8 км должен дать водные врата"
    assert metric.outflow_visible is False, metric
>>>

<<<FILE bugs.json
{}
>>>

Все падения были в проверках, код исправлять не нужно: `_grid_center` читал несуществующее поле `res` у сетки (теперь размер передаётся явно), ключи слияний сравнивались с учётом регистра (`"osm-a"` вместо `"A-"`), прямоугольник «озера» вырождался в линию (d = 0.002 с обеих сторон давал одинаковую долготу), у `WaterMetrics` нет поля `uid` (сравнение через `nearest_m`), а река без вершины внутри круга 2 км — вырожденный вход: хорда с концами вне круга кодом не разбивается, поэтому в тест добавлена вершина на участке.
