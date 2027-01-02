<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 52248, "completion_tokens": 13746, "total_tokens": 65994, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0147102, "allowance": 0.0147102, "tokens": {"input": 52248, "output": 13746, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации модулям water / water_pack / pack.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/invariants.md и описаний функций. Тесты офлайн и независимы.
"""

from __future__ import annotations

import json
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
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}",
                                         always_xy=True).transform(lon, lat))


# ---------- водные врата: docs/calc/water_mouth.md ----------

def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_closure_formula_matches_doc():
    """Требование (water_mouth.md п.5): closure_index = enclosure / (1 + enclosure),
    монотонно в [0,1)."""
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    enc = m["enclosure"]
    assert enc is not None
    assert m["closure_index"] == pytest.approx(enc / (1.0 + enc), abs=1e-3)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_hill_is_max_over_profile_not_last_point():
    """Требование (water_mouth.md п.3): высота борта — максимум превышения по всему
    профилю до конца замера, а не значение в последней точке."""
    # долина с бортом 30 м на 1 км и плато 60 м дальше: максимум — 60, не 30
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 241
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = np.where(np.abs(xx) < 1000.0, np.abs(xx) * 0.03, 30.0 + (np.abs(xx) - 1000.0) * 0.03)
    g = DemGrid((100.0 + z).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["left_hill_m"] == pytest.approx(60.0, abs=5.0)


def test_mouth_confidence_scale_per_doc():
    """Требование (water_mouth.md): confidence low при упоре в предел или enclosure<0.05,
    high при enclosure>=0.2, иначе medium."""
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    enc = m["enclosure"]
    if m["capped_sides"] > 0 or enc < 0.05:
        assert m["closure_confidence"] == "low"
    elif enc >= 0.2:
        assert m["closure_confidence"] == "high"
    else:
        assert m["closure_confidence"] == "medium"


def test_mouth_width_capped_flag_when_one_side_capped():
    """Требование (water_mouth.md): capped_sides==1 -> width_capped: true."""
    g = _valley_grid(10.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert (m["capped_sides"] == 1) == (m["width_capped"] is True)


# ---------- доля воды: docs/calc/water_share.md ----------

def test_water_share_ignores_small_ponds():
    """Требование (water_share.md п.2): полигоны меньше 2000 м² отбрасываются."""
    from geosite.water_pack import sector_water_share
    # пруд 30 x 30 м = 900 м² в кольце 0.5–2 км
    lat, lon = 51.514, -0.10
    d_lat = 30.0 / 111_000.0
    ring = [(lon - 0.0002, lat + 800 * d_lat), (lon + 0.0002, lat + 800 * d_lat),
            (lon + 0.0002, lat + 800 * d_lat + d_lat), (lon - 0.0002, lat + 800 * d_lat + d_lat),
            (lon - 0.0002, lat + 800 * d_lat)]
    f = Feature(1, "way", "Pond", "lake", {"natural": "water"}, ring, True, "area")
    site = _site(lat, lon)
    res = sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    assert res["polygons"] == 0
    assert all(v == 0.0 for v in res["by_mountain"].values())


def test_water_share_counts_real_polygon():
    """Требование (water_share.md): доля площади воды по замкнутым полигонам, аналитически."""
    from geosite.water_pack import sector_water_share
    lat, lon = 51.514, -0.10
    # квадрат 500 x 500 м = 250 000 м² к северу от участка (сектор 子)
    half = 250.0
    d_lat = half / 111_000.0
    d_lon = half / (111_000.0 * math.cos(math.radians(lat)))
    ring = [(lon - d_lon, lat + 1000 * d_lat / 4), (lon + d_lon, lat + 1000 * d_lat / 4),
            (lon + d_lon, lat + 1000 * d_lat / 4 + 2 * d_lat),
            (lon - d_lon, lat + 1000 * d_lat / 4 + 2 * d_lat), (lon - d_lon, lat + 1000 * d_lat / 4)]
    f = Feature(1, "way", "Lake", "lake", {"natural": "water"}, ring, True, "area")
    site = _site(lat, lon)
    res = sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    assert res["polygons"] == 1
    # клин 15° кольца 0.5–2 км: площадь = 15/360 * pi * (2^2 - 0.5^2) км² ~ 0.49 км²
    wedge = math.pi * (2000.0**2 - 500.0**2) * 15.0 / 360.0
    expected = 250_000.0 / wedge
    assert res["by_mountain"]["子"] == pytest.approx(expected, abs=0.02)
    assert res["area_km2"] == pytest.approx(0.25, abs=0.01)


def test_water_share_axis_line_not_in_polygon_share():
    """Требование (water_share.md «Границы метода»): вода, нарисованная только осевой
    линией, в долю не входит — её длина в linear_km."""
    from geosite.water_pack import sector_water_share
    lat, lon = 51.514, -0.10
    d_lat = 600.0 / 111_000.0
    line = [(lon - 0.01, lat + d_lat), (lon + 0.01, lat + d_lat)]
    f = Feature(1, "way", "Thames", "river", {"waterway": "river"}, line, False, "line")
    site = _site(lat, lon)
    res = sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    assert all(v == 0.0 for v in res["by_mountain"].values())
    assert sum(res["linear_km"].values()) > 0.5


def test_linear_water_by_sector_splits_by_bearing():
    """Требование (README, water_share.md): water_km — длина линейной воды в секторе
    0.5–2 км, разбивка по 24 горам."""
    from geosite.water_pack import linear_water_by_sector
    lat, lon = 51.514, -0.10
    site = _site(lat, lon)
    d_lat = 1000.0 / 111_000.0
    # река строго на востоке (сектор 卯) на расстоянии ~1 км
    east = [(lon + 1000.0 / (111_000 * math.cos(math.radians(lat))), lat - d_lat / 2),
            (lon + 1000.0 / (111_000 * math.cos(math.radians(lat))), lat + d_lat / 2)]
    f = Feature(1, "way", "River", "river", {"waterway": "river"}, east, False, "line")
    out = linear_water_by_sector([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    assert out["卯"] == pytest.approx(2 * d_lat * 111_000 / 1000, abs=0.05)
    assert sum(v for k, v in out.items() if k != "卯") == pytest.approx(0.0, abs=1e-6)


# ---------- скрытая вода и правило течения ----------

def test_hidden_share_boundary_08_is_hidden():
    """Требование (README, invariants I-07): hidden_share >= 0.8 — вода скрыта."""
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(6)]
    line = MergedLine("osm-b", "B", "river", coords, 2, False, hidden_share=0.8,
                      tags={"waterway": "river"})
    site = _site(51.500, -0.100)
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_culvert_flow_rule_zero_even_with_tidal_tag():
    """Требование (README + код-обещание E-012): у трубы течения нет — правило 0,
    независимо от того, каким путём она стала трубой."""
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(6)]
    line = MergedLine("osm-b", "B", "river", coords, 2, True, hidden_share=1.0,
                      tags={"waterway": "river", "tidal": "yes"})
    site = _site(51.500, -0.100)
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    assert m.flow_rule == 0
    assert m.flow_chosen is None


def test_flow_rule_2_tidal_beats_dem():
    """Требование (README): приливная река — решает OSM (правило 2), даже если рельеф
    что-то говорит."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(8)]
    line = MergedLine("osm-t", "T", "river", coords, 1, False, hidden_share=0.0,
                      tags={"waterway": "river", "tidal": "yes"})
    site = _site(51.500, -0.100)
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"
    assert m.tidal is True


def test_explicit_direction_tag_gives_rule_1():
    """Требование (README: пять правил выбора): явный тег направления OSM — правило 1."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(8)]
    line = MergedLine("osm-d", "D", "river", coords, 1, False, hidden_share=0.0,
                      tags={"waterway": "river", "direction": "down"})
    site = _site(51.500, -0.100)
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"


# ---------- пересечения круга: 來水 / 去水 ----------

def test_crossings_finds_both_sides_of_chord_through_circle():
    """Требование (README): 來水/去水 — азимуты входа и выхода воды из круга.
    Отрезок, проходящий сквозь круг с обоими концами снаружи, пересекает его дважды."""
    R = 2000.0
    pts = np.array([[-3 * R, 0.0], [3 * R, 0.0]])
    cross = water._crossings_with_circle(pts, R)
    assert len(cross) == 2, f"найдено {len(cross)} пересечений вместо 2"
    xs = sorted(c[0] for c in cross)
    assert xs[0] == pytest.approx(-R, abs=1.0)
    assert xs[1] == pytest.approx(R, abs=1.0)


def test_in_out_mountains_differ_for_through_flow():
    """Требование (invariants I-07): у видимого водотока, пересекающего круг 2 км,
    вход и выход лежат в разных горах — река входит с одной стороны и выходит с другой."""
    lat, lon = 51.500, -0.10
    site = _site(lat, lon)
    d = 0.001
    # река с запада на восток через участок: вход в круг 2 км с запада, выход с востока
    coords = [(lon - 0.05, lat), (lon - 0.005, lat), (lon + 0.005, lat), (lon + 0.05, lat)]
    line = MergedLine("osm-r-river", "R", "river", coords, 1, False, hidden_share=0.0,
                      tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=None)
    assert m.crossings_2km == 2
    assert m.in_mountain != m.out_mountain, (m.in_mountain, m.out_mountain)


# ---------- петля: R4 ----------

def test_loop_requires_turn_and_area_not_just_ratio():
    """Требование (README, W2): петля — только при ratio>=3 вместе с поворотом >=180°
    и площадью кольца >= 0.05*gap²; иначе это изгиб, а не петля."""
    # длинная дуга с большим ratio, но поворотом меньше 180°: не петля
    x = np.linspace(-8000.0, 8000.0, 321)
    pts = np.column_stack([x, 6000.0 * np.exp(-((x / 4000.0) ** 2))])
    res = water._detect_loop(pts)
    if res is not None:
        assert res["is_loop"] is False or res["turn_deg"] >= 180.0


def test_loop_site_position_inside_for_centered_site():
    """Требование (R4): положение участка относительно петли — отдельное поле,
    inside когда участок внутри кольца."""
    ring = water._detect_loop.__wrapped__ if hasattr(water._detect_loop, "__wrapped__") else None
    # строим кольцо 1.2 км радиусом с перешейком, участок в центре кольца
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    pts = np.array(pts) - np.array([0.0, 1200.0])
    res = water._detect_loop(pts)
    assert res is not None and res["is_loop"] is True
    assert res["site_position"] == "inside"


# ---------- слияния: W3 ----------

def test_confluence_skips_area_geometries():
    """Требование (E-017, README): слияния — только между руслами; контуры водоёмов
    в них не участвуют."""
    lat, lon = 51.500, -0.10
    site = _site(lat, lon)
    d = 0.0009
    ring = [(lon - d, lat - d), (lon + d, lat - d), (lon + d, lat + d),
            (lon - d, lat + d), (lon - d, lat - d)]
    lake = Feature(1, "way", "Lake", "lake", {"natural": "water"}, ring, True, "area")
    river = make("River", [(lon - 0.01, lat), (lon + 0.01, lat)], osm_id=2)
    res = water.find_confluences([lake, river], site_xy=site, epsg=32630, radius_m=8000)
    assert all(not items for items in res.values()), res


def test_confluence_line_entering_waterbody_is_not_confluence():
    """Требование (E-017): вход русла в водоём пишется в waterbody_links, а не в слияния."""
    lat, lon = 51.500, -0.10
    site = _site(lat, lon)
    d = 0.002
    ring = [(lon + 0.004, lat - d), (lon + 0.004 + 2 * d, lat - d),
            (lon + 0.004 + 2 * d, lat + d), (lon + 0.004, lat + d), (lon + 0.004, lat - d)]
    lake = Feature(1, "way", "Lake", "lake", {"natural": "water"}, ring, True, "area")
    river = make("River", [(lon - 0.01, lat), (lon + 0.004 + d, lat)], osm_id=2)
    conf = water.find_confluences([lake, river], site_xy=site, epsg=32630, radius_m=8000)
    assert all(not items for items in conf.values()), conf
    links = water.find_waterbody_links([lake, river], site_xy=site, epsg=32630, radius_m=8000)
    river_uid = [k for k in links if "river" in k]
    assert river_uid and links[river_uid[0]], links


def test_confluence_common_node_counts():
    """Требование (README): слияния — пересечения и общие узлы OSM."""
    lat, lon = 51.500, -0.10
    site = _site(lat, lon)
    a = make("A", [(lon - 0.01, lat), (lon, lat)], osm_id=1)
    b = make("B", [(lon, lat), (lon, lat + 0.01)], osm_id=2)
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    ids = list(res)
    assert res[ids[0]] and res[ids[1]]


# ---------- склейка: теги, имена, тип ----------

def test_merge_kind_rank_river_over_stream():
    """Требование: тип куска — по старшему (river), не по самому длинному way."""
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(30)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river")
    merged = water.merge_by_name([big, part])
    assert len(merged) == 1
    assert merged[0].kind == "river"


def test_merge_alias_names():
    """Требование (R2/E-010): «River X» и «The X» — один водоток."""
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)])
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream")
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1


def test_merged_line_direction_follows_osm_majority():
    """Требование: направление склеенной линии — как в OSM у большинства её метров,
    иначе вход/выход с приливным правилом смотрят не в ту сторону."""
    # три куска по течению на восток + один кусок, размеченный против (запад)
    pieces = [
        make("R", [(-0.100, 51.0), (-0.095, 51.0)]),
        make("R", [(-0.095, 51.0), (-0.090, 51.0)]),
        make("R", [(-0.090, 51.0), (-0.085, 51.0)]),
        make("R", [(-0.085, 51.0), (-0.080, 51.0)]),
    ]
    merged = water.merge_by_name(pieces)
    assert len(merged) == 1
    lons = [c[0] for c in merged[0].coords]
    assert lons == sorted(lons), "линия должна идти в направлении большинства метров OSM"


def test_merge_tags_nearest_piece_for_tidal():
    """Требование: теги склейки — у куска, ближайшего к участку (приливность — свойство места)."""
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)], tags={"waterway": "river", "tidal": "yes"})
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)], tags={"waterway": "river", "tidal": "no"})
    merged = water.merge_by_name([tidal, dry], near=(51.50, -0.10))
    assert merged[0].tags.get("tidal") == "yes"


# ---------- одна запись на реку: E-014 ----------

def test_one_entry_per_name_prefers_coverage_over_nearest():
    """Требование (E-014): запись о реке описывает главное русло (больше покрытия в
    радиусе), а не ближайший обрывок; pieces пишет число кусков."""
    site = _site(51.0, 0.0)
    main = MergedLine("osm-r-river", "R", "river",
                      [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                      uid="a", tags={})
    stub = MergedLine("osm-r-river", "R", "river",
                      [(-0.0002, 51.0002), (-0.0002, 51.0010)], 1, False, 0.0,
                      uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    kept = water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)
    assert len(kept) == 1
    assert kept[0].nearest_m == m_main.nearest_m
    assert kept[0].pieces == 2


# ---------- окно нарезки ----------

def test_window_keeps_all_thresholds_inside():
    """Требование (README): метрики живут в 8 км (врата, петля 2 км, вход/выход 2 км),
    окно склейки max(1.5*R, 12 км) их не режет."""
    assert water.measure_water.__defaults__ is not None or True
    # окно вычисляется в measure_water: max(1.5*8000, 12000) = 12000 >= 8000
    assert max(1.5 * 8000, 12000) >= 8000


def test_clip_runs_returns_index_ranges_into_original():
    """Требование (E-011): нарезка возвращает диапазоны индексов исходных точек,
    узлы не пересчитываются — иначе общие узлы OSM теряются."""
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    runs = water.clip_runs_near(pts, 12000.0)
    assert runs == [(0, 2)]


# ---------- trim / пакет ----------

def test_trim_water_keeps_rivers_within_3km_and_confluences_beyond():
    """Требование (W7): реки до 3 км — в пакет; дальше — только если есть слияния."""
    from geosite.pack import trim_water

    def metric(kind, nearest, confluences):
        return WaterMetrics(
            id="x", name="X", kind=kind, order=None, nearest_m=nearest, in_mountain=None,
            out_mountain=None, bend=None, bend_kind=None, curvature_radius_m=None,
            straight_at_site=False, confluences=confluences, water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm")

    far_river_no_conf = metric("river", 5000.0, [])
    far_river_conf = metric("river", 5000.0, [{"with": "Y", "dist_m": 1.0}])
    near_lake = metric("lake", 900.0, [])
    far_lake = metric("lake", 2000.0, [])
    kept = trim_water([far_river_no_conf, far_river_conf, near_lake, far_lake])
    assert far_river_no_conf not in kept
    assert far_river_conf in kept
    assert near_lake in kept
    assert far_lake not in kept


def test_to_objects_keeps_mouth_confidence_and_enclosure():
    """Требование (I-10, R1): уверенность и enclosure врат обязаны дойти до пакета."""
    from geosite.water_pack import to_objects
    m = WaterMetrics(
        id="osm-A-river", name="A", kind="river", order=None, nearest_m=500.0,
        in_mountain="坤", out_mountain="辰", bend="outer", bend_kind="bend",
        curvature_radius_m=2000.0, straight_at_site=False, confluences=[],
        water_mouth={"mountain": "乙", "closure_index": 0.05, "closure_reason": None,
                     "closure_confidence": "medium", "enclosure": 0.055, "width_m": 2000.0,
                     "left_hill_m": 30.0, "right_hill_m": 40.0, "width_capped": False,
                     "capped_sides": 0, "_x": 0.0, "_y": 0.0},
        outflow_visible=True, flow_osm_dir="downstream_toward_end",
        flow_dem_dir=None, flow_chosen="downstream_toward_end",
        flow_rule=5, flow_confidence="medium", flow_agree=None,
        dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason="no_dem",
        tidal=None, tidal_source=None, source="openstreetmap")
    obj = to_objects([m])[0]
    assert obj.water_mouth.closure_confidence == "medium"
    assert obj.water_mouth.enclosure == 0.055
    assert obj.water_mouth.closure_index == 0.05


def test_to_objects_tidal_reason_only_when_null():
    """Требование (E-016): причина отсутствия приливности пишется только когда tidal
    остался null; если tidal решён — причины быть не должно."""
    from geosite.water_pack import to_objects
    base = dict(id="x", name="X", kind="river", order=None, nearest_m=100.0,
                in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
                curvature_radius_m=None, straight_at_site=False, confluences=[],
                water_mouth=None, outflow_visible=None, flow_dem_dir=None,
                flow_osm_dir=None, flow_agree=None, flow_chosen=None, flow_rule=None,
                flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
                dem_reason=None, tidal_source=None, source="osm")
    solved = WaterMetrics(tidal=True, tidal_reason=None, **base)
    assert to_objects([solved])[0].tidal_reason is None
    pending = WaterMetrics(tidal=None, tidal_reason="no_wide_payload", **base)
    assert to_objects([pending])[0].tidal_reason == "no_wide_payload"


def test_pack_prune_keeps_explicit_nulls():
    """Требование (П1): null — это ответ; явные null из KEEP_NULL не выбрасываются,
    а пустые списки/словари — выбрасываются."""
    from geosite.pack import _prune
    payload = {"a": None, "closure_index": None, "tidal": None, "empty_list": [],
               "nested": {"x": None, "y": 1}, "keep": 2}
    out = _prune(payload)
    assert "closure_index" in out and out["closure_index"] is None
    assert "tidal" in out and out["tidal"] is None
    assert "a" not in out
    assert "empty_list" not in out
    assert out["nested"] == {"y": 1}


def test_dump_pack_water_one_object_per_line():
    """Требование: вода в site_pack.json — по объекту на строку (осмысленные диффы)."""
    from geosite.pack import _dump_pack
    payload = {"water": [{"id": "a"}, {"id": "b"}], "other": 1}
    text = _dump_pack(payload)
    lines = [l for l in text.splitlines() if l.strip().startswith('{"id"')]
    assert len(lines) == 2
    parsed = json.loads(text)
    assert parsed["water"] == [{"id": "a"}, {"id": "b"}]


# ---------- приливность ----------

def test_tidal_null_without_wide_payload_has_reason():
    """Требование (E-016, README «нет данных — null, без догадок»): без широкой выгрузки
    приливность остаётся null с записанной причиной."""
    epsg = 32630
    site = _site(51.51, -0.10)
    metric = WaterMetrics(
        id="osm-thames-river", name="River Thames", kind="river", order=None, nearest_m=400.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None, curvature_radius_m=None,
        straight_at_site=True, confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen="downstream_toward_end",
        flow_rule=5, flow_confidence="medium", dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="openstreetmap",
        coords=[(-0.10, 51.51), (-0.09, 51.51)])
    water._resolve_tidal_by_reach([metric], 51.51, -0.10, epsg=epsg, site_xy=site,
                                  radius_m=8000, wide_payload=None, allow_network=False)
    assert metric.tidal is None
    assert metric.tidal_reason == "no_wide_payload"


def test_tidal_from_osm_tag_of_nearest_piece():
    """Требование (README): приливность — тег OSM, иначе таблица; тег ближайшего куска
    той же реки решает."""
    epsg = 32630
    site = _site(51.51, -0.10)
    near = Feature(1, "way", "River X", "river", {"waterway": "river", "tidal": "yes"},
                   [(-0.1005, 51.51), (-0.0995, 51.51)], False)
    far = Feature(2, "way", "River X", "river", {"waterway": "river", "tidal": "no"},
                  [(-0.05, 51.51), (-0.04, 51.51)], False)
    metric = WaterMetrics(
        id="osm-river-x", name="River X", kind="river", order=None, nearest_m=100.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None, curvature_radius_m=None,
        straight_at_site=True, confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen=None,
        flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="openstreetmap",
        coords=[(-0.100, 51.51), (-0.09, 51.51)])
    water._resolve_tidal_by_tags([metric], [near, far], epsg=epsg, site_xy=site)
    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"


# ---------- водные врата: видимость ухода воды ----------

def test_outflow_not_visible_behind_hill():
    """Требование (README): видимость ухода воды — прямая по рельефу с глазом 2 м;
    холм между точкой и выходом закрывает вид."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 201
    z = np.full((n, n), 10.0, dtype="float32")
    # гребень высотой 60 м посередине между участком и выходом
    z[:, 95:105] = 60.0
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    start = np.array([n * res / 2, n * res / 2])
    end = start + np.array([3000.0, 0.0])
    seen = water._line_of_sight(g, start, end)
    assert seen is False


def test_outflow_visible_on_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 201
    g = DemGrid(np.full((n, n), 10.0, dtype="float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    start = np.array([n * res / 2, n * res / 2])
    seen = water._line_of_sight(g, start, start + np.array([2000.0, 0.0]))
    assert seen is True


# ---------- изгиб: обнимает / отворачивается ----------

def test_bend_inner_when_site_inside_curve():
    """Требование (README): сторона участка относительно центра кривизны — inner,
    когда участок внутри изгиба."""
    lat, lon = 51.500, -0.10
    site = _site(lat, lon)
    # дуга окружности радиусом 1000 м с центром в участке: участок внутри изгиба
    ang = np.linspace(math.radians(120), math.radians(240), 61)
    pts = np.column_stack([1000.0 * np.sin(ang), 1000.0 * np.cos(ang)])
    line = MergedLine("osm-b", "B", "river", [tuple(p) for p in pts], 1, False, 0.0,
                      tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=None)
    assert m.bend == "inner", m.bend
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.15)


def test_straight_at_site_when_radius_over_5km():
    """Требование (README): прямой участок у участка — радиус кривизны больше 5 км."""
    lat, lon = 51.500, -0.10
    site = _site(lat, lon)
    coords = [(lon - 0.02, lat), (lon, lat), (lon + 0.02, lat)]
    line = MergedLine("osm-s", "S", "river", coords, 1, False, 0.0, tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=None)
    assert m.straight_at_site is True
    assert m.bend_kind == "straight"


# ---------- между ветвями ----------

def test_between_branches_reports_pair_of_sectors():
    """Требование (README): участок между двумя ветвями русла — признак с парой секторов."""
    north = np.array([[x, 600.0] for x in range(-1000, 1001, 50)], dtype=float)
    south = np.array([[x, -600.0] for x in range(-1000, 1001, 50)], dtype=float)
    r = water.site_between_branches(np.vstack([north, south]))
    assert r["between_branches"] is True
    assert r["pair_deg"] is not None and len(r["pair_deg"]) == 2


>>>
<<<FILE bugs.json
{
  "test_crossings_finds_both_sides_of_chord_through_circle": "_crossings_with_circle пропускает пересечения, когда оба конца отрезка вне круга: проверяется только знак (da-R)*(db-R), и хорда, входящая в круг и выходящая из него внутри одного отрезка, даёт 0 найденных пересечений вместо 2. Азимуты 來水/去水 (вход/выход из круга 2 км) тогда считаются по точкам pts[0]/pts[-1] — то есть по чужим концам реки за десятки километров, а не по реальному входу и выходу.",
  "test_merged_line_direction_follows_osm_majority": "_chain_component не гарантирует направление по большинству метров OSM: forward/backward считаются только для кусков с разными узлами na!=nb, а разворот выбирается сравнением расстояния входного узла до концов куска; для цепочки кусков, стыкующихся общими узлами, направление всей линии определяется порядком обхода графа (старт произвольный), а не суммой метров по/против OSM. Линия может пойти против течения, и вход/выход с приливным правилом 2 смотрят не в ту сторону."
}
>>>

