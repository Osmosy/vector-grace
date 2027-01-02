<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 54120, "completion_tokens": 55590, "total_tokens": 109710, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 51570, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.041472, "allowance": 0.0248832, "tokens": {"input": 54120, "output": 55590, "reasoning": 51570, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from pyproj import Transformer

from geosite import validate as V
from geosite import water


def _base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [
            {
                "mountain": "子",
                "from_deg": 352.5,
                "to_deg": 7.5,
                "rings": [
                    {
                        "r_km": [2.0, 8.0],
                        "max_rel_elev_m": 10.0,
                        "mean_rel_elev_m": 2.0,
                        "horizon_deg": 0.5,
                        "hill_share": 0.2,
                        "water_share": None,
                        "peaks": [],
                    }
                ],
            }
        ],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [
            {
                "id": "osm-A-river",
                "name": "A",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


class _Grid:
    def __init__(self, func):
        self.func = func

    def point_value(self, x: float, y: float) -> float:
        return float(self.func(x, y))


# Требование: I-07 не считает водоток скрытым при hidden_share < 0.8; видимая река с одинаковыми горами входа и выхода должна нарушать инвариант.
def test_validate_i07_visible_river_with_small_hidden_share_still_violates():
    pack = _base_pack()
    w = pack["water"][0]
    w["in_mountain"] = "子"
    w["out_mountain"] = "子"
    w["visible"] = True
    w["hidden_share"] = 0.1
    w["nearest_m"] = 500.0
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 90.0
    assert "I-07" in _codes(pack)


# Требование: исключения I-07 перечислены явно; малый угол пересечения не отменяет запрет одинаковых гор входа и выхода.
def test_validate_i07_same_mountain_with_small_crossing_angle_violates():
    pack = _base_pack()
    w = pack["water"][0]
    w.pop("hidden_share", None)
    w["in_mountain"] = "子"
    w["out_mountain"] = "子"
    w["visible"] = True
    w["nearest_m"] = 500.0
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 5.0
    assert "I-07" in _codes(pack)


# Требование: исключение I-07 действует при hidden_share ≥ 0.8, даже если visible не выставлен в false.
def test_validate_i07_hidden_share_080_is_exception():
    pack = _base_pack()
    w = pack["water"][0]
    w["in_mountain"] = "子"
    w["out_mountain"] = "子"
    w["visible"] = True
    w["hidden_share"] = 0.8
    w["nearest_m"] = 500.0
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 90.0
    assert "I-07" not in _codes(pack)


# Требование: петля допустима только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью кольца ≥ 0.05·gap²; нарушение любого из условий — I-05.
def test_validate_i05_loop_requires_turn_and_area_both():
    cases = [
        {"gap_m": 1000.0, "along_m": 4000.0, "ratio": 4.0, "turn_deg": 90.0, "area_k": 0.2},
        {"gap_m": 1000.0, "along_m": 5000.0, "ratio": 5.0, "turn_deg": 270.0, "area_k": 0.01},
    ]
    missing = []
    for i, loop in enumerate(cases):
        pack = _base_pack()
        pack["water"][0]["loop"] = loop
        if "I-05" not in _codes(pack):
            missing.append(i)
    assert not missing, f"I-05 не выдан для случаев {missing}"


# Требование: clip_runs_near сохраняет участок внутри окна вместе с одной исходной точкой снаружи с каждой стороны.
def test_clip_runs_near_keeps_single_inside_vertex():
    pts = np.array([[-20000.0, 0.0], [0.0, 0.0], [20000.0, 0.0]])
    runs = water.clip_runs_near(pts, 12000.0)
    assert runs == [(0, 2)]


# Требование: clip_near сохраняет часть ломаной, пересекающей круг, даже если оба исходных конца лежат вне круга.
def test_clip_near_keeps_crossing_segment_without_inside_vertices():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]])
    pieces = water.clip_near(pts, 12000.0)
    assert len(pieces) == 1
    assert abs(float(np.hypot(*pieces[0][0])) - 12000.0) < 1.0
    assert abs(float(np.hypot(*pieces[0][-1])) - 12000.0) < 1.0


# Требование: теги склеенной реки берутся у куска, ближайшего к участку по геометрии русла, а не по расстоянию до его вершин.
def test_merge_tags_uses_nearest_chunk_geometry():
    site = (51.50, -0.10)

    long_through_site = water.Feature(
        1,
        "way",
        "Test River",
        "river",
        {"waterway": "river", "tidal": "yes"},
        [(-0.13, 51.50), (-0.07, 51.50)],
        False,
    )
    far_chunk = water.Feature(
        2,
        "way",
        "Test River",
        "river",
        {"waterway": "river", "tidal": "no"},
        [(-0.10, 51.509), (-0.099, 51.509)],
        False,
    )
    merged = water.merge_by_name([long_through_site, far_chunk], near=site)
    assert merged
    assert all(line.tags.get("tidal") == "yes" for line in merged)


# Требование: приливность по тегу ищется у куска той же реки; алиасы «River X» и «The X» — одна река.
def test_tidal_tag_resolution_uses_normalized_river_name():
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.50))
    feature = water.Feature(
        1,
        "way",
        "The Thames",
        "river",
        {"waterway": "river", "tidal": "yes"},
        [(-0.1001, 51.50), (-0.10, 51.50)],
        False,
    )
    metric = SimpleNamespace(
        name="River Thames",
        kind="river",
        geom="line",
        tidal=None,
        tidal_source=None,
    )
    water._resolve_tidal_by_tags([metric], [feature], epsg=epsg, site_xy=site_xy)
    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"


# Требование: enclosure = mean(hills)/(width/2), closure_index = enclosure/(1+enclosure), уверенность high при enclosure ≥ 0.2 и без упора.
def test_water_mouth_formula_and_confidence():
    def heights(x, y):
        if abs(x) > 1e-9:
            return 100.0
        if y > 0:
            if abs(y - 150.0) < 1e-6:
                return 130.0
            if abs(y - 250.0) < 1e-6:
                return 150.0
            return 100.0
        if y < 0:
            yy = -y
            if abs(yy - 100.0) < 1e-6:
                return 140.0
            if abs(yy - 200.0) < 1e-6:
                return 160.0
            return 100.0
        return 100.0

    m = water._water_mouth(
        _Grid(heights),
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([0.0, 0.0]),
    )
    assert m is not None
    assert m["width_m"] == 250.0
    assert m["left_hill_m"] == 50.0
    assert m["right_hill_m"] == 60.0
    assert m["enclosure"] == 0.44
    assert m["closure_index"] == 0.306
    assert m["capped_sides"] == 0
    assert m["closure_confidence"] == "high"


# Требование: высота борта — максимум по всему профилю до конца замера; неподнявшаяся за 3 км сторона даёт half-width 3000 м и low confidence.
def test_water_mouth_side_height_is_max_and_capped_width():
    def heights(x, y):
        if abs(x) > 1e-9:
            return 100.0
        if y > 0:
            if abs(y - 100.0) < 1e-6:
                return 140.0
            if abs(y - 500.0) < 1e-6:
                return 170.0
            if y > 600.0:
                return 100.0
            return 100.0
        return 100.0

    m = water._water_mouth(
        _Grid(heights),
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([0.0, 0.0]),
    )
    assert m is not None
    assert m["left_hill_m"] == 70.0
    assert m["width_m"] == 3100.0
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["closure_confidence"] == "low"


# Требование: видимость ухода воды считается из точки участка с глазом 2 м; на ровной местности устье видно.
def test_outflow_visibility_uses_site_position(monkeypatch):
    epsg = 32630
    site_xy = np.array([530000.0, 5710000.0])
    rel = [
        (-1000.0, 0.0),
        (-500.0, 0.0),
        (0.0, 0.0),
        (1000.0, 0.0),
        (2000.0, 0.0),
        (4000.0, 0.0),
        (6000.0, 0.0),
        (7000.0, 0.0),
        (9000.0, 0.0),
    ]

    def fake_to_utm(coords, epsg_arg):
        return np.array([site_xy + np.asarray(p, dtype=float) for p in rel], dtype=float)

    monkeypatch.setattr(water, "to_utm", fake_to_utm)

    class FlatNearSite:
        def point_value(self, x, y):
            if (site_xy[0] - 2000.0 <= x <= site_xy[0] + 12000.0
                    and abs(y - site_xy[1]) <= 5000.0):
                return 100.0
            return float("nan")

    merged = water.MergedLine(
        "osm-test-river",
        "Test River",
        "river",
        [(0.0, 0.0)] * len(rel),
        1,
        False,
        hidden_share=0.0,
        tags={},
    )
    metric = water.measure_feature(
        merged,
        site_xy=site_xy,
        lat=0.0,
        lon=0.0,
        epsg=epsg,
        grid=FlatNearSite(),
        meso_radius_m=8000.0,
    )
    assert metric is not None
    assert metric.outflow_visible is True
>>>
<<<FILE bugs.json
{
  "test_validate_i07_visible_river_with_small_hidden_share_still_violates": "I-07 считает исключением любой ненулевой hidden_share, а не только hidden_share ≥ 0.8; при 0.1 нарушение не выдаётся.",
  "test_validate_i07_same_mountain_with_small_crossing_angle_violates": "I-07 дополнительно требует crossing_angle_deg ≥ 30°, хотя такого исключения в документации нет; при одинаковой горе и малом угле нарушение не выдаётся.",
  "test_validate_i05_loop_requires_turn_and_area_both": "I-05 проверяет нехватку поворота и площади только одновременно через AND; при нарушении только одного условия петля ошибочно принимается.",
  "test_clip_runs_near_keeps_single_inside_vertex": "clip_runs_near отбрасывает участок с единственной вершиной внутри окна из-за условия i - start >= 2; должен возвращать диапазон с соседними внешними вершинами.",
  "test_clip_near_keeps_crossing_segment_without_inside_vertices": "clip_near не находит часть отрезка внутри круга, если оба конца отрезка вне круга, хотя отрезок пересекает окно.",
  "test_merge_tags_uses_nearest_chunk_geometry": "merge_by_name выбирает ближайший кусок по расстоянию до вершин, а не до ломаной; длинный кусок, проходящий через участок, проигрывает более далёкому по геометрии куску с близкой вершиной.",
  "test_tidal_tag_resolution_uses_normalized_river_name": "_resolve_tidal_by_tags сравнивает имена кусков без нормализации, поэтому алиас «The Thames» не считается той же рекой, что «River Thames».",
  "test_outflow_visibility_uses_site_position": "measure_feature вызывает _line_of_sight из абсолютной точки (0, 0) вместо координат участка site_xy, поэтому на обычной UTM-сетке видимость ухода воды не измеряется и возвращает null."
}
>>>
