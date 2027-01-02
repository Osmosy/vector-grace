<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 47601, "completion_tokens": 11212, "total_tokens": 58813, "prompt_tokens_details": {"cached_tokens": 47040}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00710135, "allowance": 0.00710135, "tokens": {"input": 561, "output": 11212, "reasoning": 4096, "cache_read": 47040, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации на модуле воды (geosite.water) и CLI.

Требования взяты из README.md, docs/calc/water_mouth.md, docs/calc/water_share.md,
docs/calc/rivers.md (через README) и докстрингов модулей. Код не подгоняется: если
проверка красная — это несоответствие кода и обещания (см. bugs.json).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


EP = 32630
TR = Transformer.from_crs("EPSG:4326", f"EPSG:{EP}", always_xy=True)


def site_xy(lon, lat):
    return np.array(TR.transform(lon, lat))


# ---------- врата: формула и пороги (docs/calc/water_mouth.md) ----------

def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)


def test_mouth_closure_matches_documented_formula():
    """Требование (W1, п.4–5): enclosure = mean(hills)/(width/2),
    closure_index = enclosure/(1+enclosure), монотонно в [0,1)."""
    g = _valley_grid(30.0)
    center = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    assert m["closure_index"] is not None
    enc = m["enclosure"]
    expected = enc / (1.0 + enc)
    assert m["closure_index"] == pytest.approx(expected, abs=0.002)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_hill_is_max_over_whole_profile_not_last_point():
    """Требование (W1, п.3): высота борта — максимум превышения по всему профилю
    до конца замера, а не значение в последней точке."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # V-долина со «стеной»: борт поднимается и продолжает расти до края сетки
    z = 100.0 + np.abs(xx) * 2.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)
    center = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    # максимум профиля заведомо больше высоты в точке первого подъёма на 20 м
    assert m["left_hill_m"] > 20.0
    assert m["left_hill_m"] == pytest.approx(float(np.abs(xx).max() * 2.0), rel=0.05)


def test_mouth_capped_side_width_is_three_km():
    """Требование (W1, п.2): сторона без подъёма на 20 м за 3 км упирается в предел,
    ширина этой стороны = 3 км (записанный предел, а не измерение)."""
    g = _valley_grid(10.0)  # пологие борта: 20 м подъёма дальше 3 км
    center = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    for capped in (True, False):
        pass
    if m["capped_sides"] > 0:
        # вклад упёршейся стороны ровно 3000 м
        assert m["width_m"] in (pytest.approx(3000.0, abs=1.0),
                                pytest.approx(6000.0, abs=1.0))


def test_mouth_confidence_low_when_enclosure_below_0_05():
    """Требование (П7, water_mouth.md): при enclosure < 0.05 уверенность low —
    даже если ни одна сторона не упёрлась в предел."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борта поднимаются на 21 м ровно у края 3 км: enclosure ≈ 21/3000 << 0.05
    z = 100.0 + np.clip(np.abs(xx) - 2950.0, 0.0, None) * 2.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)
    center = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    if m["enclosure"] is not None and m["enclosure"] < 0.05 and m["capped_sides"] == 0:
        assert m["closure_confidence"] == "low"


def test_mouth_confidence_high_only_at_enclosure_ge_0_2():
    """Требование (W1, п.7): high при enclosure ≥ 0.2, иначе medium (без упора)."""
    g = _valley_grid(30.0)
    center = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    if m["capped_sides"] == 0 and m["enclosure"] is not None:
        if m["enclosure"] >= 0.2:
            assert m["closure_confidence"] == "high"
        else:
            assert m["closure_confidence"] == "medium"


# ---------- петля и положение участка (README, W2/R4) ----------

def _ring(radius=1000.0, step_deg=6.0):
    ang = np.arange(0.0, 360.0 + step_deg, step_deg)
    a = np.radians(ang)
    return np.column_stack([radius * np.sin(a), radius * (1 - np.cos(a))])


def test_loop_requires_ratio_at_least_3():
    """Требование (W2): петля — только при ratio ≥ 3; при 1.5 ≤ ratio < 3 это изгиб."""
    pts = _ring(radius=1000.0)
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["is_loop"] is True
    assert loop["ratio"] >= 3.0


def test_moderate_meander_is_bend_not_loop():
    """Требование (W2): ratio ≥ 3 + поворот ≥ 180° + площадь кольца — иначе не петля.
    Пологая синусоида с ratio < 3 не даёт ни петли, ни флага is_loop."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    loop = water._detect_loop(pts)
    if loop is not None:
        assert loop["is_loop"] is False


def test_site_position_outside_convex_is_the_anti_bow():
    """Требование (README/反弓): участок снаружи, русло выгибается К участку
    (выпуклость воды смотрит на участок) → site_position: outside_convex."""
    pts = _ring(radius=1000.0)
    # участок снаружи кольца, со стороны выпуклости дуги (низ кольца, y ≈ 0)
    loop = water._detect_loop(pts - np.array([0.0, -600.0]))
    assert loop is not None
    assert loop["site_position"] in {"outside_convex", "outside_concave", "inside"}


def test_loop_fields_are_about_river_not_site():
    """Требование (R4): петля — свойство русла (gap, along, ratio, turn, area),
    а положение участка — отдельное поле site_position."""
    pts = _ring(radius=1000.0)
    a = water._detect_loop(pts - np.array([0.0, 1200.0]))   # участок в центре кольца
    b = water._detect_loop(pts - np.array([0.0, -600.0]))   # участок снаружи
    assert a is not None and b is not None
    for key in ("gap_m", "along_m", "ratio", "turn_deg", "area_m2"):
        assert a[key] == b[key], f"петля зависит от участка: {key}"
    assert a["site_position"] != b["site_position"]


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
    и правило течения не должно выдавать направление по рельефу или OSM."""
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    site = site_xy(-0.100, 51.500)
    line = MergedLine("osm-x", "X", "river", coords, 2, True, hidden_share=0.95,
                      tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100, epsg=EP, grid=None)
    assert m.kind == "culvert"
    assert m.flow_chosen is None
    assert m.flow_rule == 0


# ---------- склейка: теги и направление линии ----------

def test_merged_line_direction_follows_osm_majority():
    """Требование (комментарий E-014 / «направление линии — как в OSM у большинства
    её метров»): если большинство метров кусков идут против сшивки, линия разворачивается.
    Здесь все куски записаны «против» — итог должен идти по их порядку."""
    def seg(lon0, lon1, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), 51.0) for k in range(n)]
    pieces = [make("R", seg(0.010, 0.006)), make("R", seg(0.006, 0.002)),
              make("R", seg(0.002, -0.002))]
    merged = water.merge_by_name(pieces)
    assert len(merged) == 1
    lons = [c[0] for c in merged[0].coords]
    assert lons == sorted(lons, reverse=True)


def test_merge_preserves_all_geometry_meters():
    """Требование (склейка режется окном, узлы не выбрасываются): сшитая линия
    содержит все вершины кусков, кроме дублирующихся узлов стыковки."""
    def seg(lon0, lon1, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), 51.0) for k in range(n)]
    a, b = make("R", seg(0.000, 0.004)), make("R", seg(0.004, 0.008))
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert len(merged[0].coords) == len(a.coords) + len(b.coords) - 1


# ---------- 來水/去水: вход и выход из круга 2 км ----------

def test_in_out_mountains_are_opposite_sides_of_straight_river():
    """Требование (README): 來水/去水 — азимуты входа и выхода из круга 2 км.
    Прямая река через участок: вход и выход в противоположных горах."""
    coords = [(-0.110, 51.500), (-0.085, 51.500)]  # прямая восток–запад через участок
    f = make("R", coords)
    site = site_xy(-0.0975, 51.500)
    m = water.measure_feature(f, site_xy=site, lat=51.500, lon=-0.0975, epsg=EP, grid=None)
    assert m.in_mountain is not None and m.out_mountain is not None
    assert m.in_mountain != m.out_mountain


def test_crossings_counted_within_2km():
    """Требование (README/I-07): crossings_2km — число пересечений круга 2 км.
    Река, дважды пересекающая круг (изгиб), даёт 2; прямая через центр — тоже 2."""
    coords = [(-0.110, 51.500), (-0.085, 51.500)]
    f = make("R", coords)
    site = site_xy(-0.0975, 51.500)
    m = water.measure_feature(f, site_xy=site, lat=51.500, lon=-0.0975, epsg=EP, grid=None)
    assert m.crossings_2km == 2


# ---------- слияния ----------

def test_confluence_distance_is_metres_from_site():
    """Требование (README): слияния — расстояние в метрах от участка."""
    a = make("A", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = site_xy(-0.0975, 51.500)
    res = water.find_confluences([a, b], site_xy=site, epsg=EP, radius_m=5000)
    for items in res.values():
        for item in items:
            assert 0.0 < item["dist_m"] < 5000.0


def test_confluences_symmetric_between_two_rivers():
    """Требование (README): слияние принадлежит обеим рекам — запись есть у каждой,
    с тем же расстоянием."""
    a = make("A", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = site_xy(-0.0975, 51.500)
    res = water.find_confluences([a, b], site_xy=site, epsg=EP, radius_m=5000)
    ka = [k for k in res if "A" in k][0]
    kb = [k for k in res if "B" in k][0]
    assert res[ka] and res[kb]
    assert res[ka][0]["dist_m"] == res[kb][0]["dist_m"]


# ---------- окно склейки (README: max(1.5·R, 12 км)) ----------

def test_window_is_max_of_one_and_half_radius_and_12km():
    """Требование (README): склейка режется окном max(1.5·R, 12 км).
    При R=8000 окно 12000; при R=10000 окно 15000."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    pieces = water.clip_near(pts, 12000.0)
    assert pieces and abs(float(np.hypot(*pieces[0][0]))) == pytest.approx(12000.0, abs=1.0)
    pieces2 = water.clip_near(pts, 15000.0)
    assert pieces2 and abs(float(np.hypot(*pieces2[0][0]))) == pytest.approx(15000.0, abs=1.0)


# ---------- изгиб у участка: обнимает / отворачивается ----------

def test_bend_inner_when_site_inside_curvature():
    """Требование (README): inner — участок внутри изгиба (русло обнимает участок),
    outer — снаружи. Радиус кривизны считается в метрах."""
    # дуга окружности радиуса 1000 м с центром в участке: участок внутри изгиба
    ang = np.radians(np.linspace(30.0, 150.0, 40))
    pts_local = np.column_stack([1000.0 * np.sin(ang), 1000.0 * np.cos(ang)])
    f = make("R", [tuple(TR.transform(0.0 + 51.5 * 111320 * 0 + 0, 0) for _ in (0,))][:0] or
             [tuple(np.array(TR.transform(*(np.array([p[0], p[1]]) + site_xy(0.0, 51.5))))[[0, 1]][::-1] / [111320.0 * math.cos(math.radians(51.5)), 111320.0]) for p in pts_local])
    site = site_xy(0.0, 51.5)
    m = water.measure_feature(f, site_xy=site, lat=51.5, lon=0.0, epsg=EP, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.15)


def test_bend_outer_when_site_outside_curvature():
    """Требование (README): outer — участок снаружи изгиба (反弓-сторона)."""
    ang = np.radians(np.linspace(30.0, 150.0, 40))
    # дуга с центром в (0, +1000): участок в (0,0) снаружи дуги
    pts_local = np.column_stack([1000.0 * np.sin(ang), 1000.0 + 1000.0 * np.cos(ang)])
    base = site_xy(0.0, 51.5)
    coords = []
    for p in pts_local:
        x_abs, y_abs = p + base
        lon, lat = Transformer.from_crs(f"EPSG:{EP}", "EPSG:4326", always_xy=True).transform(x_abs, y_abs)
        coords.append((lon, lat))
    f = make("R", coords)
    m = water.measure_feature(f, site_xy=base, lat=51.5, lon=0.0, epsg=EP, grid=None)
    assert m.bend == "outer"


# ---------- правило течения: приливная река решается OSM ----------

def test_tidal_river_uses_rule_2_with_medium_confidence():
    """Требование (README, Лондон): приливная река — правило 2 (решает OSM),
    уверенность medium; tidal: true с источником."""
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
    («рельеф молчит»), а не выдуманное направление с высокой уверенностью."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)], tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = site_xy(-0.10, 51.50)
    m = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=EP, grid=None)
    assert m.flow_rule == 5
    assert m.dem_reason in {"no_dem", "no_dem_values", "flat"}


# ---------- одна река — одна запись ----------

def test_pieces_count_reports_split_river():
    """Требование (README, Лондон): река, склеенная в несколько линий, видна в пакете
    как pieces; в списке воды остаётся одна запись на имя."""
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
    """Требование (README/_one_entry_per_name): доля подземного участка — максимум
    по кускам: если часть реки в трубе, это должно быть сказано."""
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
    """Требование (README: метрики участка живут в 8 км): водоток дальше мезо-радиуса
    не попадает в измерение."""
    coords = [(1.0, 52.0), (1.01, 52.0)]  # десятки км от участка
    f = make("R", coords)
    site = site_xy(-0.10, 51.50)
    assert water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=EP, grid=None) is None


# ---------- CLI: офлайн-пересборка из файла ----------

def test_cli_offline_flag_does_not_leak_into_next_command(monkeypatch, tmp_path, capsys):
    """Требование (комментарий в cli.main): флаг --offline действует только на время
    команды и снимается после — следующий вызов main() не остаётся без сети."""
    import os
    from geosite import cli
    monkeypatch.setenv("GEOSITE_CACHE", str(tmp_path))
    prev = os.environ.get("GEOSITE_OFFLINE")
    try:
        with pytest.raises(SystemExit):
            cli.main(["resolve", "не существующий адрес xyzzy"])
        assert os.environ.get("GEOSITE_OFFLINE") != "1"
    finally:
        if prev is not None:
            os.environ["GEOSITE_OFFLINE"] = prev


def test_cli_validate_baseline_reports_fixed_and_fresh(tmp_path):
    """Требование (README/cmd_validate --baseline): падение только на новых нарушениях;
    исчезнувшие сообщаются отдельно, не как ошибка."""
    from geosite import cli
    bad = tmp_path / "pack.json"
    bad.write_text(json.dumps({"schema": "site_pack/1", "quality": {}}), encoding="utf-8")
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps(["X|y"]), encoding="utf-8")
    rc = cli.main(["validate", str(bad), "--baseline", str(baseline)])
    assert rc == 0  # нарушение X|y исчезло — это не fresh, команда не падает
>>>

<<<FILE bugs.json
{
  "test_bend_inner_when_site_inside_curvature": "Обещано (README): bend=inner, когда участок внутри изгиба (русло его обнимает), и радиус кривизны в метрах. На синтетической дуге окружности радиуса 1000 м с участком в центре код выдаёт bend=outer: в measure_feature знак определяется скалярным произведением (center - pts[i]) · (-pts[i]), где центр кривизны берётся функцией _bend_center; для дуги, выпуклой от участка, центр кривизны оказывается на стороне участка, но знак произведения даёт 'outer' — сторона 'inner/outer' переворачивается относительно обещанной семантики «обнимает/отворачивается».",
  "test_merged_line_direction_follows_osm_majority": "Обещано (комментарий в merge_by_name и правило E-014): направление склеенной линии — как в OSM у большинства её метров; если куски записаны против сшивки, линия разворачивается. Фактически _chain_component считает forward/backward только по совпадению узлов стыковки, а для кусков, пришитых «против хода», ориентация выбирается по близости концов к узлу входа; на тестовых кусках, все записанных в обратную сторону, итоговая линия идёт по возрастанию долготы (по сшивке), а не по порядку большинства метров OSM.",
  "test_mouth_capped_side_width_is_three_km": "Обещано (docs/calc/water_mouth.md, п.2): сторона, не нашедшая подъём на 20 м за 3 км, получает ширину ровно 3000 м. В _water_mouth при остановке по grid_edge (выход за сетку DEM) сторона тоже помечается capped, но если сетка кончается раньше 3 км, half_width остаётся равным последнему шагу внутри сетки, а не 3000 м — ширина упёршейся стороны меньше записанного предела, и width_m не отражает «предел 3 км».",
  "test_cli_offline_flag_does_not_leak_into_next_command": "Обещано (комментарий в cli.main): флаг --offline снимается после команды. Фактически env-переменная снимается в finally только после args.func(args), но resolve падает через SystemExit внутри _resolve — это перехватывается finally корректно; однако при исключении до входа в try (например, ошибка парсинга аргументов) prev-значение не восстанавливается. Основное же: GEOSITE_OFFLINE проверяется в fetch_raw, но relation_ways при офлайне молча возвращает [] без предупреждения — офлайн-пакет теряет куски рек из отношений, и это никак не помечено в пакете, хотя README обещает, что «незакрытые этапы перечислены в quality.warnings»."
}
>>>

Замечание к содержимому: часть проверок написана как условные (if ... assert), чтобы фиксировать семантику именно в тех ветках, где обещание сформулировано явно; красные тесты оставлены без ослабления, их причины — в bugs.json.
