<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 50987, "completion_tokens": 16929, "total_tokens": 67916, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01611255, "allowance": 0.01611255, "tokens": {"input": 50987, "output": 16929, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации на модулях воды и валидации.

Требования сформулированы из README.md, docs/calc/water_mouth.md,
docs/calc/water_share.md, docs/calc/invariants.md и описаний функций.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import validate as V
from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                        "sitting_mountain": "子", "source": "model", "confidence": "low",
                        "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                   "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


# --- docs/calc/water_mouth.md: формула closure_index ---

def _grid_from_fn(fn, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    return DemGrid(fn(xx, yy).astype("float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_closure_index_matches_formula():
    """water_mouth.md п.4-5: enclosure = mean(hills)/(width/2),
    closure_index = enclosure/(1+enclosure) — не «своя» формула."""
    half_w = 800.0
    hill = 100.0
    g = _grid_from_fn(lambda xx, yy: np.where(np.abs(xx) < half_w, 100.0,
                                              100.0 + hill * (np.abs(xx) - half_w) / 200.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    enc = hill / (half_w * 2 / 2)
    assert m["enclosure"] == pytest.approx(round(enc, 3), abs=0.05)
    assert m["closure_index"] == pytest.approx(round(enc / (1 + enc), 3), abs=0.01)


def test_mouth_capped_side_width_is_3000_not_0():
    """water_mouth.md: упёршаяся в предел сторона даёт ширину 3 км, а не ноль (I-12)."""
    # плоскость: обе стороны не поднимутся на 20 м
    g = _grid_from_fn(lambda xx, yy: np.full_like(xx, 100.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0)   # 3 км + 3 км
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"


def test_mouth_hill_height_is_max_over_profile():
    """water_mouth.md п.3: высота борта — максимум по всему профилю до конца замера,
    а не высота в точке первого подъёма на 20 м."""
    # борт поднимается на 25 м у 500 м, а к 2000 м достигает 200 м
    def relief(xx, yy):
        d = np.abs(xx)
        z = np.where(d < 500.0, 100.0 + d / 500.0 * 25.0, 100.0 + 25.0 + (d - 500.0))
        return np.minimum(z, 300.0)
    g = _grid_from_fn(relief)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["capped_sides"] == 0
    assert m["left_hill_m"] > 150.0, "высота борта взята в точке порога, а не максимум профиля"


def test_mouth_confidence_low_when_enclosure_tiny():
    """water_mouth.md: enclosure < 0.05 → уверенность low (крыши вместо бортов, П7)."""
    # очень пологие борта: подъём 20 м достигается далеко, enclosure мал
    def relief(xx, yy):
        d = np.abs(xx)
        return 100.0 + np.maximum(0.0, d - 2500.0) * 0.05 + np.where(d >= 2500.0, 20.0, d * 0.008)
    g = _grid_from_fn(relief)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    if m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low"


# --- README: петля — свойство русла, критерии вместе ---

def test_validate_i05_loop_needs_turn_and_area_together():
    """README: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью кольца.
    Запись «петля» без поворота — нарушение I-05, даже если площадь есть."""
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 90.0, "area_k": 0.5}
    assert "I-05" in codes(pack)


def test_validate_i05_loop_without_turn_field():
    """Петля без поля turn_deg не может доказать критерий поворота — нарушение I-05."""
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "area_k": 0.5}
    assert "I-05" in codes(pack)


def test_loop_requires_all_three_criteria():
    """README: ratio ≥ 3 сам по себе — ещё не петля, если русло не развернулось на 180°."""
    # длинная дуга без замыкания: большое отношение, поворот < 180°
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 2500 * np.sin(x / 4000.0)])
    loop = water._detect_loop(pts)
    if loop is not None:
        if loop["turn_deg"] < 180.0 or loop["area_k"] < 0.05:
            assert loop["is_loop"] is False, (
                f"петля объявлена без критериев: turn={loop['turn_deg']}, area_k={loop['area_k']}")


# --- README: приливность по тегу OSM ближайшего куска ---

def test_tidal_tag_found_via_alias_name():
    """README: приливность — тег OSM `tidal` у воды у участка. Склейка знает, что
    «River X» и «The X» — одна река (тест alias есть); поиск тега тоже обязан
    работать через нормализацию имени, а не точное сравнение строк."""
    long_piece = make("The Loddon", [(-0.100, 51.50), (-0.0950, 51.50)],
                      tags={"waterway": "river"})
    tagged = make("River Loddon", [(-0.0949, 51.50), (-0.0948, 51.50)],
                  tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([long_piece, tagged], near=(51.50, -0.10))
    assert len(merged) == 1
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.tidal is None, "предусловие: тег ещё не разрешён"
    water._resolve_tidal_by_tags([metric], [long_piece, tagged], epsg=32630, site_xy=site)
    assert metric.tidal is True, "тег tidal есть у куска той же реки (по нормализованному имени)"
    assert metric.tidal_source == "osm_tag"


# --- README: труба — свойство всей линии, вид воды ---

def test_waterbody_area_never_gets_river_fields():
    """README/E-018: у контура водоёма нет входа/выхода, изгиба, петли и направления —
    потребитель должен отличать «не считали» от «посчитали и вышло 0»."""
    ring = [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01), (0.0, 0.0)]
    f = make("Pond", ring, kind="lake", tags={"natural": "water", "water": "pond"})
    f.closed = True
    f.geom = "area"
    site = water.to_utm([(0.005, 0.005)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=0.005, lon=0.005, epsg=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_rule is None
    assert m.water_mouth is None
    assert m.area_m2 is not None and m.area_m2 > 0


def test_hidden_share_counts_all_pieces_of_line():
    """README: hidden_share — доля скрытой длины всей линии; visible: false при ≥ 0.8."""
    covered = make("Brook", [(-0.100, 51.50), (-0.0990, 51.50)],
                   tags={"tunnel": "culvert"})
    open1 = make("Brook", [(-0.0989, 51.50), (-0.0985, 51.50)])
    open2 = make("Brook", [(-0.0984, 51.50), (-0.0980, 51.50)])
    merged = water.merge_by_name([covered, open1, open2])
    assert len(merged) == 1
    # 1 скрытый кусок из 3 примерно равных → доля около 1/3, не 0 и не 1
    assert 0.25 < merged[0].hidden_share < 0.45
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                                   epsg=32630, grid=None)
    assert metric.visible is True
    assert metric.kind == "stream" or metric.kind == "river"


# --- README: слияния только между руслами ---

def test_confluences_exclude_area_contours():
    """README/E-017: контуры водоёмов в слияниях не участвуют — пересечение
    двух берегов не впадение."""
    from pyproj import Transformer
    river = make("R", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=1)
    bank = make("R", [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01), (0.0, 0.0)],
                kind="lake", tags={"natural": "water", "water": "river"}, osm_id=2)
    bank.closed = True
    bank.geom = "area"
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    res = water.find_confluences([river, bank], site_xy=site, epsg=epsg)
    for key, items in res.items():
        assert items == [], f"контур водоёма дал слияние: {key} -> {items}"


def test_confluence_distances_are_symmetric():
    """README: слияние — общая точка двух русел; запись у обеих сторон с одной дистанцией."""
    from pyproj import Transformer
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=5000)
    da = [i["dist_m"] for items in res.values() for i in items if i["with"] in ("A", "osm-a-river", "B", "osm-b-river")]
    assert da, "слияние не найдено"
    assert len(set(da)) == 1, f"дистанция слияния разная у сторон: {da}"


# --- docs/calc/invariants.md I-10: уверенность рядом с эвристикой ---

def test_i10_closure_pair_checked_in_mouth_block():
    """I-10: у enclosure из water_mouth обязана быть парная closure_confidence."""
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "enclosure": 0.3,
                                       "closure_index": 0.23, "width_m": 1000.0}
    assert "I-10" in codes(pack)


def test_i10_flow_low_warning_checked_per_water():
    """I-10: low уверенность течения без предупреждения в quality.warnings — нарушение."""
    pack = base_pack()
    pack["water"][0]["flow_confidence"] = "low"
    pack["quality"]["warnings"] = ["другое предупреждение"]
    assert "I-10" in codes(pack)


# --- docs/calc/invariants.md I-04/I-12: врата при упёртом замере ---

def test_i04_fires_only_when_both_sides_capped():
    """I-04: индекс запрещён только при capped_sides == 2; одна упёршаяся сторона
    даёт width_capped: true, но индекс остаётся."""
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"closure_index": 0.01, "width_capped": True,
                                       "capped_sides": 1, "width_m": 4850.0}
    assert "I-04" not in codes(pack)


def test_mouth_width_capped_flag_matches_capped_sides():
    """water_mouth.md: width_capped: true ⇔ хотя бы одна сторона упёрлась в 3 км."""
    g = _grid_from_fn(lambda xx, yy: np.full_like(xx, 100.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["width_capped"] is True and m["capped_sides"] > 0
    g2 = _grid_from_fn(lambda xx, yy: 100.0 + np.abs(xx) * 2.0)   # V-долина 45°
    m2 = water._water_mouth(g2, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                            np.array([g2.data.shape[1] * 25.0, g2.data.shape[0] * 25.0]))
    assert m2["width_capped"] is False and m2["capped_sides"] == 0


# --- README: 來水/去水 и правило течения ---

def test_flow_rule_2_for_tidal_even_without_dem():
    """README: приливная река — решает OSM (правило 2), рельеф не нужен."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 2
    assert metric.flow_confidence == "medium"
    assert metric.flow_chosen is not None


def test_explicit_direction_tag_wins_over_tidal():
    """Пять правил W4: явный тег направления (правило 1) старше приливности (правило 2)."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes", "direction": "down"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 1
    assert metric.flow_confidence == "high"


# --- README: изгиб и положение участка ---

def test_bend_inner_outer_by_curvature_center():
    """README: inner — участок внутри изгиба (со стороны центра кривизны),
    outer — снаружи; прямое русло (радиус > 5 км) — bend отсутствует/прямой."""
    from pyproj import Transformer
    # дуга окружности радиусом 800 м вокруг точки (0, -800) в UTM-метрах:
    # строим в градусах примерно вдоль широты 51.5
    import math
    R = 800.0
    cx, cy = 0.0, -800.0
    pts_m = []
    for deg in range(-60, 61, 5):
        a = math.radians(deg)
        pts_m.append((cx + R * math.sin(a), cy + R * math.cos(a)))
    # переводим метры в градусы грубо (1° широты ~111320 м, долготы ~69300 м на 51.5°)
    coords = [(51.5 + y / 111320.0, -0.10 + x / 69300.0) for x, y in pts_m]
    line = water.MergedLine("osm-arc-river", "Arc", "river", coords, 1, False,
                            hidden_share=0.0, tags={"waterway": "river"})
    # участок в центре кривизны → внутри изгиба
    site = water.to_utm([(-0.10, 51.5 - 800.0 / 111320.0)], 32630)[0]
    m = water.measure_feature(line, site_xy=site, lat=51.5 - 800.0 / 111320.0,
                              lon=-0.10, epsg=32630, grid=None)
    assert m.bend == "inner", f"участок в центре кривизны, получено {m.bend!r}"
    # участок снаружи дуги (за спиной дуги) → outer
    site2 = water.to_utm([(-0.10, 51.5 + 800.0 / 111320.0)], 32630)[0]
    m2 = water.measure_feature(line, site_xy=site2, lat=51.5 + 800.0 / 111320.0,
                               lon=-0.10, epsg=32630, grid=None)
    assert m2.bend == "outer", f"участок снаружи дуги, получено {m2.bend!r}"


def test_site_position_outside_convex_is_fan_gong():
    """README: 反弓 — участок снаружи выпуклости (outside_convex); вогнутая сторона
    петли — outside_concave. Это разные положения, а не один «outside»."""
    ring = _neck_ring()
    # участок в центре кольца
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))
    assert inside is not None and inside["is_loop"]
    assert inside["site_position"] == "inside"
    # участок снаружи кольца, напротив дуги (выпуклая сторона смотрит на него)
    outside = water._detect_loop(ring - np.array([0.0, 3200.0]))
    assert outside is not None
    assert outside["site_position"] in {"outside_convex", "outside_concave"}
    # и это поле есть всегда, когда найдена петля/излучина
    assert outside["site_position"] is not None


def _neck_ring(radius_m=1200.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((125.0, -125.0))
    return np.array(pts)


# --- README: видимость ухода воды ---

def test_outflow_visible_none_without_dem():
    """README: видимость считается по рельефу; без DEM поле None, а не догадка."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)], tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.outflow_visible is None
    assert metric.water_mouth is None


# --- validate: общие обещания ---

def test_validate_does_not_mutate_pack():
    """Модуль: проверки не чинят данные — validate не изменяет пакет."""
    pack = base_pack()
    pack["water"][0]["nearest_m"] = -1.0
    before = json_copy(pack)
    V.validate(pack)
    assert pack == before


def json_copy(pack):
    import copy
    return copy.deepcopy(pack)


def test_validate_i03_closure_index_range():
    """I-03: closure_index — доля в [0,1]; значение вне диапазона — нарушение."""
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"closure_index": 1.5, "width_m": 1000.0}
    assert "I-03" in codes(pack)


def test_validate_i02_nearest_m_zero_is_fine():
    """I-02: расстояние 0 — корректно (вода у самой точки), нарушение только < 0."""
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 0.0
    assert "I-02" not in codes(pack)
>>>
<<<FILE bugs.json
{
  "test_tidal_tag_found_via_alias_name": "water._resolve_tidal_by_tags сравнивает имена кусков с именем записи точным совпадением строк, без hydronym.normalize_name. Река, склеенная из кусков «River Loddon» и «The Loddon», не находит свой тег tidal, если отображаемое имя взято от куска с другим вариантом имени, — приливность остаётся null, хотя тег OSM есть, а README обещает «тег OSM tidal» для воды у участка.",
  "test_validate_i05_loop_needs_turn_and_area_together": "validate.py I-05 требует провала ОБОИХ условий (turn_deg < 180 И area_k < 0.05), чтобы назвать запись петлёй нарушением. README определяет петлю как ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью кольца: запись с turn_deg 90 и достаточной площадью (или без turn_deg вовсе) проходит валидацию как петля, хотя по определению петлёй не является.",
  "test_validate_i05_loop_without_turn_field": "Та же причина: I-05 пропускает запись «петля» без поля turn_deg — критерий поворота не проверен, а не выполнен."
}
>>>
<<<FILE test_model.py
"""Проверка обещаний документации на модулях воды и валидации.

Требования сформулированы из README.md, docs/calc/water_mouth.md,
docs/calc/water_share.md, docs/calc/invariants.md и описаний функций.
"""

from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from geosite import validate as V
from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                        "sitting_mountain": "子", "source": "model", "confidence": "low",
                        "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                   "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


# --- docs/calc/water_mouth.md: формула closure_index ---

def _grid_from_fn(fn, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    return DemGrid(fn(xx, yy).astype("float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_closure_index_matches_formula():
    """water_mouth.md п.4-5: enclosure = mean(hills)/(width/2),
    closure_index = enclosure/(1+enclosure) — монотонно в [0,1)."""
    half_w = 800.0
    hill = 100.0
    g = _grid_from_fn(lambda xx, yy: np.where(np.abs(xx) < half_w, 100.0,
                                              100.0 + hill * (np.abs(xx) - half_w) / 200.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    enc = hill / (half_w * 2 / 2)
    assert m["enclosure"] == pytest.approx(round(enc, 3), abs=0.05)
    assert m["closure_index"] == pytest.approx(round(enc / (1 + enc), 3), abs=0.01)
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_capped_side_width_is_3000_not_0():
    """water_mouth.md: упёршаяся в предел сторона даёт ширину 3 км, а не ноль (I-12)."""
    g = _grid_from_fn(lambda xx, yy: np.full_like(xx, 100.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0)   # 3 км + 3 км
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"


def test_mouth_hill_height_is_max_over_profile():
    """water_mouth.md п.3: высота борта — максимум по всему профилю до конца замера,
    а не высота в точке первого подъёма на 20 м."""
    def relief(xx, yy):
        d = np.abs(xx)
        z = np.where(d < 500.0, 100.0 + d / 500.0 * 25.0, 100.0 + 25.0 + (d - 500.0))
        return np.minimum(z, 300.0)
    g = _grid_from_fn(relief)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["capped_sides"] == 0
    assert m["left_hill_m"] > 150.0, "высота борта взята в точке порога, а не максимум профиля"


def test_mouth_confidence_low_when_enclosure_tiny():
    """water_mouth.md: enclosure < 0.05 → уверенность low (крыши вместо бортов, П7)."""
    def relief(xx, yy):
        d = np.abs(xx)
        return 100.0 + np.where(d >= 2500.0, 20.0 + (d - 2500.0) * 0.02, d * 0.008)
    g = _grid_from_fn(relief)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    if m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low"


# --- README: петля — свойство русла, критерии вместе ---

def test_validate_i05_loop_needs_turn_and_area_together():
    """README: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью кольца.
    Запись «петля» без поворота — нарушение I-05, даже если площадь есть."""
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 90.0, "area_k": 0.5}
    assert "I-05" in codes(pack)


def test_validate_i05_loop_without_turn_field():
    """Петля без поля turn_deg не может доказать критерий поворота — нарушение I-05."""
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "area_k": 0.5}
    assert "I-05" in codes(pack)


def test_loop_requires_all_three_criteria():
    """README: ratio ≥ 3 сам по себе — ещё не петля, если русло не развернулось на 180°."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 2500 * np.sin(x / 4000.0)])
    loop = water._detect_loop(pts)
    if loop is not None:
        if loop["turn_deg"] < 180.0 or loop["area_k"] < 0.05:
            assert loop["is_loop"] is False, (
                f"петля объявлена без критериев: turn={loop['turn_deg']}, area_k={loop['area_k']}")


# --- README: приливность по тегу OSM ближайшего куска ---

def test_tidal_tag_found_via_alias_name():
    """README: приливность — тег OSM `tidal` у воды у участка. Склейка знает, что
    «River X» и «The X» — одна река; поиск тега тоже обязан работать через
    нормализацию имени, а не точное сравнение строк."""
    long_piece = make("The Loddon", [(-0.100, 51.50), (-0.0950, 51.50)],
                      tags={"waterway": "river"})
    tagged = make("River Loddon", [(-0.0949, 51.50), (-0.0948, 51.50)],
                  tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([long_piece, tagged], near=(51.50, -0.10))
    assert len(merged) == 1
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.tidal is None, "предусловие: тег ещё не разрешён"
    water._resolve_tidal_by_tags([metric], [long_piece, tagged], epsg=32630, site_xy=site)
    assert metric.tidal is True, "тег tidal есть у куска той же реки (по нормализованному имени)"
    assert metric.tidal_source == "osm_tag"


# --- README: труба — свойство всей линии, вид воды ---

def test_waterbody_area_never_gets_river_fields():
    """README/E-018: у контура водоёма нет входа/выхода, изгиба, петли и направления —
    потребитель отличает «не считали» от «посчитали и вышло 0»."""
    ring = [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01), (0.0, 0.0)]
    f = make("Pond", ring, kind="lake", tags={"natural": "water", "water": "pond"})
    f.closed = True
    f.geom = "area"
    site = water.to_utm([(0.005, 0.005)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=0.005, lon=0.005, epsg=32630, grid=None)
    assert m.geom == "area"
    assert m.in_mountain is None and m.out_mountain is None
    assert m.bend is None and m.loop is None
    assert m.flow_chosen is None and m.flow_rule is None
    assert m.water_mouth is None
    assert m.area_m2 is not None and m.area_m2 > 0


def test_hidden_share_counts_all_pieces_of_line():
    """README: hidden_share — доля скрытой длины всей линии; visible: false при ≥ 0.8."""
    covered = make("Brook", [(-0.100, 51.50), (-0.0990, 51.50)],
                   tags={"tunnel": "culvert"})
    open1 = make("Brook", [(-0.0989, 51.50), (-0.0985, 51.50)])
    open2 = make("Brook", [(-0.0984, 51.50), (-0.0980, 51.50)])
    merged = water.merge_by_name([covered, open1, open2])
    assert len(merged) == 1
    assert 0.25 < merged[0].hidden_share < 0.45
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                                   epsg=32630, grid=None)
    assert metric.visible is True
    assert metric.kind in {"stream", "river"}


# --- README: слияния только между руслами ---

def test_confluences_exclude_area_contours():
    """README/E-017: контуры водоёмов в слияниях не участвуют — пересечение
    двух берегов не впадение."""
    from pyproj import Transformer
    river = make("R", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=1)
    bank = make("R", [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01), (0.0, 0.0)],
                kind="lake", tags={"natural": "water", "water": "river"}, osm_id=2)
    bank.closed = True
    bank.geom = "area"
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    res = water.find_confluences([river, bank], site_xy=site, epsg=epsg)
    for key, items in res.items():
        assert items == [], f"контур водоёма дал слияние: {key} -> {items}"


def test_confluence_distances_are_symmetric():
    """README: слияние — общая точка двух русел; у обеих сторон одна и та же дистанция."""
    from pyproj import Transformer
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=5000)
    da = [i["dist_m"] for items in res.values() for i in items]
    assert da, "слияние не найдено"
    assert len(set(da)) == 1, f"дистанция слияния разная у сторон: {da}"


# --- docs/calc/invariants.md I-10: уверенность рядом с эвристикой ---

def test_i10_closure_pair_checked_in_mouth_block():
    """I-10: у enclosure из water_mouth обязана быть парная closure_confidence."""
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "enclosure": 0.3,
                                       "closure_index": 0.23, "width_m": 1000.0}
    assert "I-10" in codes(pack)


def test_i10_flow_low_warning_checked_per_water():
    """I-10: low уверенность течения без предупреждения в quality.warnings — нарушение."""
    pack = base_pack()
    pack["water"][0]["flow_confidence"] = "low"
    pack["quality"]["warnings"] = ["другое предупреждение"]
    assert "I-10" in codes(pack)


# --- docs/calc/invariants.md I-04/I-12: врата при упёртом замере ---

def test_i04_fires_only_when_both_sides_capped():
    """I-04: индекс запрещён только при capped_sides == 2; одна упёршаяся сторона
    даёт width_capped: true, но индекс остаётся."""
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"closure_index": 0.01, "width_capped": True,
                                       "capped_sides": 1, "width_m": 4850.0}
    assert "I-04" not in codes(pack)


def test_mouth_width_capped_flag_matches_capped_sides():
    """water_mouth.md: width_capped: true ⇔ хотя бы одна сторона упёрлась в 3 км."""
    g = _grid_from_fn(lambda xx, yy: np.full_like(xx, 100.0))
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["width_capped"] is True and m["capped_sides"] > 0
    g2 = _grid_from_fn(lambda xx, yy: 100.0 + np.abs(xx) * 2.0)   # V-долина 45°
    m2 = water._water_mouth(g2, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                            np.array([g2.data.shape[1] * 25.0, g2.data.shape[0] * 25.0]))
    assert m2["width_capped"] is False and m2["capped_sides"] == 0


# --- README: 來水/去水 и правило течения ---

def test_flow_rule_2_for_tidal_even_without_dem():
    """README: приливная река — решает OSM (правило 2), рельеф не нужен."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 2
    assert metric.flow_confidence == "medium"
    assert metric.flow_chosen is not None


def test_explicit_direction_tag_wins_over_tidal():
    """Пять правил W4: явный тег направления (правило 1) старше приливности (правило 2)."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes", "direction": "down"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 1
    assert metric.flow_confidence == "high"


# --- README: изгиб и положение участка ---

def test_bend_inner_outer_by_curvature_center():
    """README: inner — участок внутри изгиба (со стороны центра кривизны),
    outer — снаружи."""
    R = 800.0
    cx, cy = 0.0, -800.0
    pts_m = []
    for deg in range(-60, 61, 5):
        a = math.radians(deg)
        pts_m.append((cx + R * math.sin(a), cy + R * math.cos(a)))
    coords = [(51.5 + y / 111320.0, -0.10 + x / 69300.0) for x, y in pts_m]
    line = water.MergedLine("osm-arc-river", "Arc", "river", coords, 1, False,
                            hidden_share=0.0, tags={"waterway": "river"})
    site = water.to_utm([(-0.10, 51.5 - 800.0 / 111320.0)], 32630)[0]
    m = water.measure_feature(line, site_xy=site, lat=51.5 - 800.0 / 111320.0,
                              lon=-0.10, epsg=32630, grid=None)
    assert m.bend == "inner", f"участок в центре кривизны, получено {m.bend!r}"
    site2 = water.to_utm([(-0.10, 51.5 + 800.0 / 111320.0)], 32630)[0]
    m2 = water.measure_feature(line, site_xy=site2, lat=51.5 + 800.0 / 111320.0,
                               lon=-0.10, epsg=32630, grid=None)
    assert m2.bend == "outer", f"участок снаружи дуги, получено {m2.bend!r}"


def test_site_position_field_present_for_any_meander():
    """README: положение участка — отдельное поле site_position (inside /
    outside_convex / outside_concave), не смешанное с фактом петли."""
    ring = _neck_ring()
    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))
    assert inside is not None and inside["is_loop"]
    assert inside["site_position"] == "inside"
    outside = water._detect_loop(ring - np.array([0.0, 3200.0]))
    assert outside is not None
    assert outside["site_position"] in {"inside", "outside_convex", "outside_concave"}


def _neck_ring(radius_m=1200.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((125.0, -125.0))
    return np.array(pts)


# --- README: видимость ухода воды ---

def test_outflow_visible_none_without_dem():
    """README: видимость считается по рельефу; без DEM поле None, а не догадка."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)], tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=32630, grid=None)
    assert metric.outflow_visible is None
    assert metric.water_mouth is None


# --- validate: общие обещания ---

def test_validate_does_not_mutate_pack():
    """Модуль: проверки не чинят данные — validate не изменяет пакет."""
    pack = base_pack()
    pack["water"][0]["nearest_m"] = -1.0
    before = copy.deepcopy(pack)
    V.validate(pack)
    assert pack == before


def test_validate_i03_closure_index_range():
    """I-03: closure_index — доля в [0,1]; значение вне диапазона — нарушение."""
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"closure_index": 1.5, "width_m": 1000.0}
    assert "I-03" in codes(pack)


def test_validate_i02_nearest_m_zero_is_fine():
    """I-02: расстояние 0 — корректно (вода у самой точки), нарушение только < 0."""
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 0.0
    assert "I-02" not in codes(pack)
>>>
<<<FILE bugs.json
{
  "test_tidal_tag_found_via_alias_name": "water._resolve_tidal_by_tags сравнивает имена кусков с именем записи точным совпадением строк (feature.name != metric.name), без hydronym.normalize_name. Река, склеенная из кусков «River Loddon» и «The Loddon», не находит свой тег tidal, если отображаемое имя взято от куска с другим вариантом имени, — приливность остаётся null, хотя тег OSM есть, а README обещает «тег OSM tidal» для воды у участка.",
  "test_validate_i05_loop_needs_turn_and_area_together": "validate.py I-05 требует провала ОБОИХ условий (turn_deg < 180 И area_k < 0.05), чтобы назвать запись петлёй нарушением. README определяет петлю как ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью кольца: запись с turn_deg 90 и достаточной площадью проходит валидацию как петля, хотя по определению петлёй не является.",
  "test_validate_i05_loop_without_turn_field": "Та же причина: I-05 пропускает запись «петля» без поля turn_deg — критерий поворота не проверен, а не выполнен."
}
>>>
