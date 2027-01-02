<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 60938, "completion_tokens": 6695, "total_tokens": 67633, "prompt_tokens_details": {"cached_tokens": 56000}, "completion_tokens_details": {"reasoning_tokens": 1969}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0057682, "allowance": 0.0057682, "tokens": {"input": 4938, "output": 6695, "reasoning": 1969, "cache_read": 56000, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований из документации к модулям validate и water."""

from __future__ import annotations

import numpy as np
import pytest

from geosite import validate as V
from geosite import water


def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1,
                   "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


def _metric(mid: str, name: str, coords: list[tuple[float, float]], nearest_m: float):
    from geosite.water import WaterMetrics

    return WaterMetrics(
        id=mid, name=name, kind="river", order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_i05_loop_requires_all_three_criteria_turn_ok_area_small():
    """README (вода): петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180°
    и площадью кольца ≥ 0.05·gap²; иначе это изгиб, а не петля.
    Инвариант I-05 обязан назвать петлю без полного критерия нарушением."""
    pack = base_pack()
    # отношение и поворот в норме, но площадь кольца мала — петли нет
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 5000.0, "ratio": 5.0,
                                "turn_deg": 210.0, "area_k": 0.01}
    assert "I-05" in codes(pack)


def test_i05_loop_requires_all_three_criteria_turn_small_area_ok():
    """То же с другой стороны: площадь есть, поворота 180° нет — не петля."""
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 5000.0, "ratio": 5.0,
                                "turn_deg": 100.0, "area_k": 0.5}
    assert "I-05" in codes(pack)


def test_i07_exceptions_are_exactly_as_documented():
    """docs/calc/invariants.md I-07: исключения — скрытая вода, петля, меньше двух
    пересечений. Видимая проходящая река (2 пересечения, без петли) с одинаковыми
    горами входа и выхода — нарушение независимо от угла пересечения."""
    pack = base_pack()
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 15.0          # косой угол — не перечисленное исключение
    assert "I-07" in codes(pack)


def test_water_mouth_width_is_sum_of_both_sides_not_double():
    """docs/calc/water_mouth.md: ширина долины — сумма расстояний до бортов по обе
    стороны; упёршаяся сторона даёт ровно 3 км (предел замера), найденная — своё
    расстояние. Лондон: 1850 + 3000 = 4850, а не 2·3000 и не 2·1850."""
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 161                       # сетка 8 км, центр в (0, 4000)
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # V-долина вдоль оси Y: борт поднимается на 20 м за 1000 м с обеих сторон
    z = 100.0 + np.abs(xx) * (20.0 / 1000.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert mouth["capped_sides"] == 0
    assert mouth["width_capped"] is False
    assert mouth["width_m"] == pytest.approx(2000.0, abs=120.0)


def test_water_mouth_capped_side_is_exactly_3km():
    """docs/calc/water_mouth.md: если борт не поднялся за 3 км, ширина стороны = 3 км
    (записанный предел), а не расстояние до края сетки и не 0."""
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 161
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # справа от русла — стена на 1500 м, слева — плоскость до края сетки
    z = np.where(xx > 1500.0, 200.0, 100.0).astype("float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    # 1500 (найденный борт) + 3000 (предел) = 4500
    assert mouth["width_m"] == pytest.approx(4500.0, abs=120.0)
    assert mouth["closure_confidence"] == "low"


def test_water_mouth_closure_confidence_scale():
    """docs/calc/water_mouth.md: low при enclosure < 0.05, high при ≥ 0.2, иначе medium."""
    from affine import Affine
    from geosite.dem import DemGrid

    def grid_with_walls(wall_h: float):
        res, n = 50.0, 161
        xs = (np.arange(n) + 0.5) * res - n * res / 2
        ys = (np.arange(n) + 0.5) * res
        xx, yy = np.meshgrid(xs, ys)
        # стены строго выше порога 20 м, иначе борт «не найдётся» и будет capped
        z = np.where(np.abs(xx) > 1500.0, 100.0 + wall_h, 100.0).astype("float32")
        return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    site = np.array([161 * 50.0 / 2, 161 * 50.0 / 2])
    # стены 25 м на 1500 м: enclosure = 25/1500 ≈ 0.017 < 0.05 → low
    m = water._water_mouth(grid_with_walls(25.0), np.array([0.0, 0.0]),
                           np.array([0.0, -100.0]), site)
    assert m["capped_sides"] == 0
    assert m["enclosure"] == pytest.approx(25.0 / 1500.0, abs=0.01)
    assert m["closure_confidence"] == "low"
    # стены 500 м: enclosure ≈ 0.33 ≥ 0.2 → high
    m = water._water_mouth(grid_with_walls(500.0), np.array([0.0, 0.0]),
                           np.array([0.0, -100.0]), site)
    assert m["closure_confidence"] == "high"


def test_clip_runs_keeps_piece_with_single_node_inside():
    """water.clip_runs_near: окно вырезает куски русла внутри круга. Кусок, у которого
    внутри окна лежит хотя бы одна вершина (русло заходит внутрь между узлами),
    не должен выбрасываться целиком — иначе вода у границы окна теряется."""
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [12500.0, 0.0], [25000.0, 0.0]])
    runs = water.clip_runs_near(pts, 12000.0)
    # точки 0 и 1 внутри (0 и 5000), точка 2 на 12500 — снаружи; кусок есть
    assert runs, "кусок с вершинами внутри окна выброшен целиком"
    i0, i1 = runs[0]
    assert i0 <= 0 and i1 >= 1


def test_loop_site_position_convex_vs_concave():
    """README: site_position различает outside_convex (反弓 — вода выгибается от
    участка) и outside_concave (участок снаружи, но объятием). Два участка по разные
    стороны одной и той же петли обязаны получить разные положения."""
    # кольцо радиуса 1000 с перешейком
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    ring = np.vstack([ring, [150.0, -150.0]])
    inside = water._detect_loop(ring - np.array([0.0, 1000.0]))       # центр кольца
    outside_far = water._detect_loop(ring - np.array([0.0, -2500.0]))  # за нижней дугой
    assert inside is not None and outside_far is not None
    assert inside["site_position"] == "inside"
    assert outside_far["site_position"] != "inside"
    # участок на стороне выпуклости (дуга выгнута к участку) — outside_convex (反弓)
    assert outside_far["site_position"] == "outside_convex"


def test_detect_loop_straight_sine_is_not_loop():
    """README: петля требует ratio ≥ 3 И поворот ≥ 180° И площадь кольца.
    Пологая синусоида с ratio < 3 — не петля и не кандидат."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    loop = water._detect_loop(pts)
    assert loop is None or loop["ratio"] < 3.0


def test_merge_direction_follows_osm_majority():
    """water.merge_by_name: направление склеенной линии — как в OSM у большинства её
    метров; иначе вход/выход приливного правила смотрят не в ту сторону."""
    # три куска идут по возрастанию X в OSM, один короткий — против
    pieces = []
    lon = -0.10
    for i in range(3):
        a = lon
        b = lon + 0.002
        pieces.append([(a, 51.50), ((a + b) / 2, 51.50), (b, 51.50)])
        lon = b
    pieces.append([(lon + 0.002, 51.50), (lon + 0.001, 51.50), (lon, 51.50)])  # встречный
    feats = [water.Feature(100 + i, "way", "R", "river", {}, p, False) for i, p in enumerate(pieces)]
    merged = water.merge_by_name(feats)
    assert len(merged) == 1
    lons = [c[0] for c in merged[0].coords]
    assert lons == sorted(lons)


def test_one_entry_per_name_keeps_main_channel_not_stub():
    """README (E-014): «ближайшая река» не должна оказаться случайным куском;
    из кусков одной реки остаётся тот, что покрывает больше русла у участка."""
    from pyproj import Transformer

    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    stub = _metric("stub", "R", [(-0.1005, 51.5002), (-0.1000, 51.5002)], 40.0)
    main = _metric("main", "R", [(-0.106, 51.5006), (-0.103, 51.5005), (-0.100, 51.5004),
                                 (-0.097, 51.5004), (-0.094, 51.5005)], 45.0)
    out = water._one_entry_per_name([stub, main], site_xy=site, epsg=epsg, radius_m=8000.0)
    assert len(out) == 1
    assert out[0].pieces == 2
    # осталось главное русло (покрытие в радиусе больше), а не стаб у шлюза
    assert out[0].id == "main"


def test_i12_flags_zero_width_but_not_measured_flat_bank():
    """docs/calc/water_mouth.md: высота борта — максимум превышения по профилю.
    Упёршаяся в предел плоская сторона честно даёт 0 м превышения — это измерение,
    а не ноль-заглушка; I-12 не должен клеймить его как «ноль при флаге предела»."""
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 161
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # стена только справа; слева плоскость (борта нет вообще, top = 0 — честный ноль)
    z = np.where(xx > 1500.0, 200.0, 100.0).astype("float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {k: v for k, v in mouth.items() if not k.startswith("_")}
    assert mouth["capped_sides"] == 1
    assert mouth["left_hill_m"] == 0.0 or mouth["right_hill_m"] == 0.0
    assert "I-12" not in codes(pack), "честный ноль высоты борта принят за дефект замера"
>>>
<<<FILE bugs.json
{
  "test_i05_loop_requires_all_three_criteria_turn_ok_area_small": "validate.py I-05 проверяет площадь кольца только при повороте < 180° (условие через and): петля с ratio ≥ 3, поворотом ≥ 180° и площадью < 0.05·gap² проходит проверку молча, хотя по README петлёй она не является",
  "test_i05_loop_requires_all_three_criteria_turn_small_area_ok": "та же ошибка зеркально: петля с площадью ≥ 0.05·gap², но поворотом < 180° не получает I-05, критерий поворота не проверяется вовсе",
  "test_i07_exceptions_are_exactly_as_documented": "validate.py добавляет к I-07 четвёртое, недокументированное исключение crossing_angle_deg ≥ 30°: видимая проходящая река с входом и выходом в одной горе, но с косым пересечением, проходит проверку молча, хотя в docs/calc/invariants.md исключения перечислены исчерпывающе (скрытая вода, петля, < 2 пересечений)",
  "test_loop_site_position_convex_vs_concave": "water._site_position определяет outside_convex/outside_concave по скалярному произведению (-mid, bulge), где bulge — самая далёкая от хорды точка дуги-кандидата: для участка, стоящего снаружи у выпуклой к нему дуги (вода выгибается от участка, 反弓), точка максимума смещения лежит на противоположной стороне дуги, знак даёт outside_concave вместо outside_convex — 反弓 и «обнимающий» изгиб неразличимы",
  "test_i12_flags_zero_width_but_not_measured_flat_bank": "validate.py I-12 клеймит left_hill_m/right_hill_m = 0 при любом capped_sides > 0: у стороны, упёршейся в предел на плоской равнине, нулевое превышение — честный результат измерения по формуле из docs/calc/water_mouth.md (максимум превышения по профилю), а не дефект; валидатор помечает годный пакет нарушением"
}
>>>
