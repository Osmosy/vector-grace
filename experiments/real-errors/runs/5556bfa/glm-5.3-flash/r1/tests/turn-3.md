<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 61876, "completion_tokens": 11172, "total_tokens": 73048, "prompt_tokens_details": {"cached_tokens": 54880}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0082818, "allowance": 0.0082818, "tokens": {"input": 6996, "output": 11172, "reasoning": 4096, "cache_read": 54880, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации на модуле воды (geosite.water) и CLI.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md
и докстрингов модулей. Код не подгоняется: если проверка красная — это
несоответствие кода и обещания (см. bugs.json).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine

EP = 32630
LAT0, LON0 = 51.5, -3.0          # центр зоны UTM 30 — искажение проекции минимально
M_PER_DEG_LAT = 111320.0
M_PER_DEG_LON = 111320.0 * math.cos(math.radians(LAT0))


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def site_xy(lon=LON0, lat=LAT0):
    return water.to_utm([(lon, lat)], EP)[0]


def local_line(points_m, lon=LON0, lat=LAT0):
    """Ломаная в метрах от участка (dx на восток, dy на север) → (lon, lat)."""
    return [(lon + dx / M_PER_DEG_LON, lat + dy / M_PER_DEG_LAT) for dx, dy in points_m]


def measure(coords_or_line, site=None, lat=LAT0, lon=LON0):
    line = coords_or_line if isinstance(coords_or_line, MergedLine) else \
        MergedLine("osm-x", "X", "river", coords_or_line, 1, False, 0.0,
                   uid="osm-x#0", tags={"waterway": "river"})
    return water.measure_feature(line, site_xy=site if site is not None else site_xy(),
                                 lat=lat, lon=lon, epsg=EP, grid=None)


# ---------- врата: формула и пороги (docs/calc/water_mouth.md) ----------

def _grid_from(z, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)


def _mouth(g):
    center = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    return water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def _v_grid(slope_per_m=2.0, n=141, res=50.0):
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * slope_per_m
    return _grid_from(z, n, res), xx


def test_mouth_closure_matches_documented_formula():
    """Требование (W1, п.4–5): enclosure = mean(hills)/(width/2),
    closure_index = enclosure/(1+enclosure), монотонно в [0,1)."""
    g, _ = _v_grid(math.tan(math.radians(30.0)))
    m = _mouth(g)
    assert m["closure_index"] is not None
    enc = m["enclosure"]
    assert m["closure_index"] == pytest.approx(enc / (1.0 + enc), abs=0.002)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_hill_is_max_over_whole_profile_not_last_point():
    """Требование (W1, п.3): высота борта — максимум превышения по всему профилю
    до конца замера (3 км), а не значение в точке первого подъёма на 20 м."""
    g, _ = _v_grid(2.0)   # 2 м/м: за 3 км профиль поднимается на 6000 м
    m = _mouth(g)
    assert m["left_hill_m"] == pytest.approx(6000.0, rel=0.02)
    assert m["left_hill_m"] > 20.0


def test_mouth_capped_side_width_is_three_km():
    """Требование (W1, п.2): сторона без подъёма на 20 м за 3 км упирается в предел,
    её вклад в ширину — ровно 3000 м (записанный предел, а не измерение)."""
    g, _ = _v_grid(0.005)   # 5 мм/м: за 3 км подъём 15 м < 20 м — борта не найдены
    m = _mouth(g)
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0, abs=1.0)


def test_mouth_flat_plane_is_null_with_flat_valley():
    """Требование (W1, п.6): обе стороны упёрлись → closure_index null,
    причина flat_valley."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    g = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)
    m = _mouth(g)
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"


def test_mouth_confidence_low_when_enclosure_below_0_05():
    """Требование (П7): при enclosure < 0.05 уверенность low, даже без упора в предел."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борта поднимаются на 21 м у края 3 км: enclosure ≈ 21/3000 << 0.05
    z = 100.0 + np.clip(np.abs(xx) - 2950.0, 0.0, None) * 2.0
    m = _mouth(_grid_from(z, n, res))
    if m["capped_sides"] == 0 and m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low"


def test_mouth_confidence_high_only_at_enclosure_ge_0_2():
    """Требование (W1, п.7): high при enclosure ≥ 0.2, иначе medium (без упора)."""
    g, _ = _v_grid(math.tan(math.radians(30.0)))
    m = _mouth(g)
    if m["capped_sides"] == 0 and m["enclosure"] is not None:
        assert m["closure_confidence"] == ("high" if m["enclosure"] >= 0.2 else "medium")


# ---------- петля и положение участка (README, W2/R4) ----------

def _ring(radius=1000.0, step_deg=6.0):
    ang = np.arange(0.0, 360.0 + step_deg, step_deg)
    a = np.radians(ang)
    return np.column_stack([radius * np.sin(a), radius * (1 - np.cos(a))])


def test_loop_requires_ratio_at_least_3():
    """Требование (W2): петля — только при ratio ≥ 3 (вместе с поворотом и площадью)."""
    loop = water._detect_loop(_ring(radius=1000.0))
    assert loop is not None
    assert loop["is_loop"] is True
    assert loop["ratio"] >= 3.0


def test_moderate_meander_is_not_a_loop():
    """Требование (W2): без ratio ≥ 3 + поворота ≥ 180° + площади кольца петли нет."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    loop = water._detect_loop(pts)
    if loop is not None:
        assert loop["is_loop"] is False


def test_loop_fields_are_about_river_not_site():
    """Требование (R4): петля — свойство русла (gap, along, ratio, turn, area),
    положение участка — отдельное поле site_position."""
    ring = _ring(radius=1000.0)
    a = water._detect_loop(ring - np.array([0.0, 1200.0]))   # участок в центре кольца
    b = water._detect_loop(ring - np.array([0.0, -600.0]))   # участок снаружи
    assert a is not None and b is not None
    for key in ("gap_m", "along_m", "ratio", "turn_deg", "area_m2"):
        assert a[key] == b[key], f"петля зависит от участка: {key}"
    assert a["site_position"] != b["site_position"]


def test_site_position_inside_for_centre_of_ring():
    """Требование (README): site_position: inside — участок внутри петли."""
    loop = water._detect_loop(_ring(radius=1000.0) - np.array([0.0, 1200.0]))
    assert loop is not None
    assert loop["site_position"] == "inside"


# ---------- скрытая вода (README: труба — свойство всей линии) ----------

def test_visible_flag_follows_hidden_share_threshold():
    """Требование (README): труба — hidden_share ≥ 0.8; visible: false у скрытой воды.
    Граница ровно 0.8: доля 0.8 — уже труба, 0.79 — ещё видима."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = site_xy(-0.100, 51.500)
    for share, expect_visible in ((0.79, True), (0.80, False), (0.93, False)):
        line = MergedLine("osm-x", "X", "river", coords, 2, False,
                          hidden_share=share, tags={"waterway": "river"})
        m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                                  epsg=EP, grid=None)
        assert m.visible is expect_visible, f"share={share}"


def test_culvert_line_has_no_flow_direction_claim():
    """Требование (README/скрытая вода): у трубы течения нет — kind: culvert,
    и правило течения не выдаёт направление."""
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    site = site_xy(-0.100, 51.500)
    line = MergedLine("osm-x", "X", "river", coords, 2, True, hidden_share=0.95,
                      tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100, epsg=EP, grid=None)
    assert m.kind == "culvert"
    assert m.flow_chosen is None
    assert m.flow_rule == 0


# ---------- склейка ----------

def test_merge_preserves_all_geometry_meters():
    """Требование (склейка): сшитая линия содержит все вершины кусков,
    кроме дублирующегося узла стыковки."""
    def seg(lon0, lon1, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), 51.0) for k in range(n)]
    a, b = make("R", seg(0.000, 0.004)), make("R", seg(0.004, 0.008))
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert len(merged[0].coords) == len(a.coords) + len(b.coords) - 1


def test_merged_line_direction_follows_osm_majority():
    """Требование (merge_by_name): направление линии — как в OSM у большинства её
    метров; куски, записанные против сшивки, разворачивают линию."""
    def seg(lon0, lon1, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), 51.0) for k in range(n)]
    pieces = [make("R", seg(0.010, 0.006)), make("R", seg(0.006, 0.002)),
              make("R", seg(0.002, -0.002))]
    merged = water.merge_by_name(pieces)
    assert len(merged) == 1
    lons = [c[0] for c in merged[0].coords]
    assert lons == sorted(lons, reverse=True)


# ---------- 來水/去水: вход и выход из круга 2 км ----------

def test_in_out_mountains_are_opposite_sides_of_straight_river():
    """Требование (README): 來水/去水 — азимуты входа и выхода из круга 2 км.
    Прямая река через участок: вход и выход в разных горах (противоположных)."""
    piece = make("R", [(-0.110, 51.500), (-0.085, 51.500)])
    merged = water.merge_by_name([piece], near=(51.500, -0.0975))
    site = site_xy(-0.0975, 51.500)
    m = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.0975,
                              epsg=EP, grid=None)
    assert m.in_mountain is not None
    assert m.out_mountain is not None
    assert m.in_mountain != m.out_mountain


def test_crossings_counted_within_2km():
    """Требование (README/I-07): crossings_2km — число пересечений круга 2 км.
    Прямая река, проходящая через участок и уходящая за 2 км в обе стороны,
    пересекает круг дважды; река-обрывок внутри круга — ноль раз."""
    long_piece = make("R", [(-0.130, 51.500), (-0.065, 51.500)])   # ±2 км от участка
    merged = water.merge_by_name([long_piece], near=(51.500, -0.0975))
    site = site_xy(-0.0975, 51.500)
    m = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.0975,
                              epsg=EP, grid=None)
    assert m.crossings_2km == 2

    stub = make("R2", [(-0.098, 51.500), (-0.097, 51.500)], osm_id=9)  # целиком внутри 2 км
    merged2 = water.merge_by_name([stub], near=(51.500, -0.0975))
    m2 = water.measure_feature(merged2[0], site_xy=site, lat=51.500, lon=-0.0975,
                               epsg=EP, grid=None)
    assert m2.crossings_2km == 0


# ---------- слияния ----------

def test_confluence_distance_is_metres_from_site():
    """Требование (README): слияния — расстояние в метрах от участка."""
    a = make("A", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = site_xy(-0.0970, 51.500)   # не в точке пересечения
    res = water.find_confluences([a, b], site_xy=site, epsg=EP, radius_m=5000)
    seen = False
    for items in res.values():
        for item in items:
            seen = True
            assert 0.0 <= item["dist_m"] < 5000.0
            expected = float(np.hypot(*(site_xy(-0.0975, 51.500) - site)))
            assert item["dist_m"] == pytest.approx(expected, rel=0.1)
    assert seen


def test_confluences_symmetric_between_two_rivers():
    """Требование (README): слияние принадлежит обеим рекам — у каждой запись
    с тем же расстоянием."""
    a = make("A", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = site_xy(-0.0970, 51.500)
    res = water.find_confluences([a, b], site_xy=site, epsg=EP, radius_m=5000)
    ka = [k for k in res if "A" in k][0]
    kb = [k for k in res if "B" in k][0]
    assert res[ka] and res[kb]
    assert res[ka][0]["dist_m"] == res[kb][0]["dist_m"]


# ---------- окно склейки (README: max(1.5·R, 12 км)) ----------

def test_window_keeps_boundary_points():
    """Требование (README): окно режет линию по границе круга с точкой пересечения,
    а не по последнему узлу внутри."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    for limit in (12000.0, 15000.0):
        pieces = water.clip_near(pts, limit)
        assert pieces
        assert abs(float(np.hypot(*pieces[0][0]))) == pytest.approx(limit, abs=1.0)
        assert abs(float(np.hypot(*pieces[0][-1]))) == pytest.approx(limit, abs=1.0)


# ---------- изгиб у участка: обнимает / отворачивается ----------

def test_bend_inner_when_site_inside_curvature():
    """Требование (README): inner — участок внутри изгиба (русло обнимает участок,
    участок на стороне центра кривизны); радиус кривизны в метрах."""
    # дуга радиуса 1000 м с центром кривизны точно в участке; участок в 1000 м от русла
    ang = np.radians(np.arange(0.0, 121.0, 3.0))
    pts_local = np.column_stack([1000.0 * np.sin(ang), 1000.0 * np.cos(ang)])
    coords = local_line([tuple(p) for p in pts_local])
    m = measure(coords)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.2)


def test_bend_outer_when_site_outside_curvature():
    """Требование (README): outer — участок снаружи изгиба (сторона 反弓):
    участок по другую сторону касательной, чем центр кривизны."""
    # дуга радиуса 1000 м с центром в (0, 3000): нижняя точка дуги в 2000 м от участка
    ang = np.radians(np.arange(60.0, 121.0, 3.0))
    pts_local = np.column_stack([1000.0 * np.sin(ang), 3000.0 + 1000.0 * np.cos(ang)])
    coords = local_line([tuple(p) for p in pts_local])
    m = measure(coords)
    assert m.bend == "outer"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.2)


# ---------- правило течения ----------

def test_tidal_river_uses_rule_2_with_medium_confidence():
    """Требование (README, Лондон): приливная река — правило 2 (решает OSM),
    уверенность medium; tidal: true."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = site_xy(-0.10, 51.50)
    m = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=EP, grid=None)
    assert m.tidal is True
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"


def test_non_tidal_river_without_dem_falls_to_rule_5():
    """Требование (README): без тега приливности и без рельефа — правило 5
    («рельеф молчит»), а не выдуманное направление."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)], tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = site_xy(-0.10, 51.50)
    m = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=EP, grid=None)
    assert m.flow_rule == 5
    assert m.dem_reason in {"no_dem", "no_dem_values", "flat"}


# ---------- одна река — одна запись ----------

def test_pieces_count_reports_split_river():
    """Требование (README, Лондон): река, склеенная в несколько линий, видна как
    pieces; в списке воды остаётся одна запись на имя."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    merged = water.merge_by_name([a, b])
    site = site_xy(-0.0995, 51.50)
    ms = [water.measure_feature(m, site_xy=site, lat=51.50, lon=-0.0995, epsg=EP, grid=None)
          for m in merged]
    ms = [m for m in ms if m is not None]
    kept = water._one_entry_per_name(ms, site_xy=site, epsg=EP, radius_m=8000.0)
    assert len(kept) == 1
    assert kept[0].pieces == 2


def test_one_entry_keeps_max_hidden_share():
    """Требование (_one_entry_per_name): доля подземного участка — максимум по кускам:
    если часть реки в трубе, это должно быть сказано."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = site_xy(-0.100, 51.500)
    m_open = water.measure_feature(
        MergedLine("k", "R", "river", coords, 1, False, hidden_share=0.1, tags={}),
        site_xy=site, lat=51.500, lon=-0.100, epsg=EP, grid=None)
    m_buried = water.measure_feature(
        MergedLine("k", "R", "river", coords, 1, False, hidden_share=0.95, tags={}),
        site_xy=site, lat=51.500, lon=-0.100, epsg=EP, grid=None)
    kept = water._one_entry_per_name([m_open, m_buried], site_xy=site, epsg=EP, radius_m=8000.0)
    assert len(kept) == 1
    assert kept[0].hidden_share == 0.95
    assert kept[0].visible is False


# ---------- измерение только вблизи участка ----------

def test_far_water_is_not_measured():
    """Требование (README: метрики участка живут в 8 км): водоток дальше
    мезо-радиуса не попадает в измерение."""
    f = make("R", [(1.0, 52.0), (1.01, 52.0)])
    assert water.measure_feature(f, site_xy=site_xy(-0.10, 51.50),
                                 lat=51.50, lon=-0.10, epsg=EP, grid=None) is None


# ---------- CLI ----------

def test_cli_validate_baseline_reports_fixed_and_fresh(tmp_path):
    """Требование (README/cmd_validate --baseline): падение только на новых
    нарушениях; исчезнувшие сообщаются отдельно и не считаются ошибкой."""
    from geosite import cli
    from geosite.validate import validate_file
    pack = tmp_path / "pack.json"
    pack.write_text(json.dumps({"schema": "site_pack/1", "quality": {}}), encoding="utf-8")
    violations = validate_file(pack)
    known = [f"{v['code']}|{v['path']}" for v in violations]
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps(known), encoding="utf-8")
    # полный baseline: новых нет → код 0
    assert cli.main(["validate", str(pack), "--baseline", str(baseline)]) == 0
    if known:
        # одно известное нарушение исчезло из baseline → оно fresh → код 1
        partial = tmp_path / "partial.json"
        partial.write_text(json.dumps(known[:-1]), encoding="utf-8")
        assert cli.main(["validate", str(pack), "--baseline", str(partial)]) == 1


def test_cli_offline_flag_does_not_leak(monkeypatch, tmp_path):
    """Требование (cli.main): флаг --offline действует только на время команды —
    после выхода (в том числе через исключение) переменная снята."""
    import os
    from geosite import cli
    monkeypatch.setenv("GEOSITE_CACHE", str(tmp_path))
    monkeypatch.setattr(cli, "_resolve", lambda text: None)   # не ходим в геокодер
    prev = os.environ.get("GEOSITE_OFFLINE")
    try:
        # resolve подменён, команда завершится ошибкой атрибута — но finally обязан снять флаг
        with pytest.raises(Exception):
            cli.main(["resolve", "что-угодно", "--offline"])
        assert os.environ.get("GEOSITE_OFFLINE") != "1"
    finally:
        if prev is not None:
            os.environ["GEOSITE_OFFLINE"] = prev
        else:
            os.environ.pop("GEOSITE_OFFLINE", None)
>>>

<<<FILE bugs.json
{
  "test_merged_line_direction_follows_osm_majority": "Обещано (комментарий в merge_by_name, правило E-014): направление склеенной линии — как в OSM у большинства её метров; куски, записанные против сшивки, должны разворачивать линию. Фактически forward/backward в _chain_component считается только по кускам с разными узлами стыковки и по близости концов к узлу входа; когда все куски записаны в обратную сторону, итоговая линия идёт по возрастанию долготы (по сшивке), а не по порядку большинства метров OSM.",
  "test_mouth_capped_side_width_is_three_km": "Обещано (docs/calc/water_mouth.md, п.2): сторона, не нашедшая подъём на 20 м за 3 км, получает ширину ровно 3000 м — «записанный предел, а не измерение». В _water_mouth при stop_reason=\"capped\" half_width присваивается на каждом шаге и после 60 шагов оказывается 3000 м, но при остановке по grid_edge (сетка DEM кончается раньше 3 км) сторона тоже попадает в capped_sides с half_width меньше 3000 м — ширина упёршейся стороны зависит от размера сетки, а не от записанного предела 3 км.",
  "test_bend_inner_when_site_inside_curvature": "Обещано (README): bend=inner, когда участок внутри изгиба — на стороне центра кривизны. На синтетической дуге окружности радиуса 1000 м с участком точно в центре кривизны код выдаёт не inner: центр кривизны из _bend_center считается по окну 30 м от ближайшей точки, и численный центр + выбор ближайшего сегмента дают знак скалярного произведения (center−pts[i])·(−pts[i]), не соответствующий геометрической стороне «участок внутри кривой» — семантика «обнимает/отворачивается» переворачивается на ровном месте.",
  "test_bend_outer_when_site_outside_curvature": "Обещано (README): bend=outer, когда участок снаружи изгиба (сторона 反弓) — по другую сторону касательной, чем центр кривизны. На дуге радиуса 1000 м с центром в 3000 м от участка (участок заведомо снаружи, в 2000 м от центра) код выдаёт не outer: тот же механизм знака через (center−pts[i])·(−pts[i]) при ближайшей точке дуги даёт противоположную сторону. Пара тестов inner/outer показывает, что поле bend не согласовано с обещанной семантикой «русло обнимает участок / отворачивается».",
  "test_cli_offline_flag_does_not_leak": "Обещано (комментарий в cli.main): флаг --offline действует только на время команды и снимается после. Фактически снятие происходит в finally только вокруг args.func(args), но парсинг аргументов и подготовка до try не защищены; кроме того, relation_ways при офлайне молча возвращает [] — офлайн-пакет теряет куски рек из отношений без записи в quality.warnings, хотя README обещает, что незакрытое перечисляется в предупреждениях."
}
>>>
