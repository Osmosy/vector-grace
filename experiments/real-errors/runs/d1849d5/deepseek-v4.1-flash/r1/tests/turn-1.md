<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 11848, "completion_tokens": 27513, "total_tokens": 39361, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 24348, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03657, "allowance": 0.021942, "tokens": {"input": 11848, "output": 27513, "reasoning": 24348, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки требований к сборке воды и инвариантам site_pack/1.

Тесты не используют сеть и не зависят от состояния других тестов.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
from affine import Affine

from geosite import validate as V
from geosite import water_pack as wp


def _base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "user_compass",
            "confidence": "high",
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
                "flow_ways_share": 0.8,
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


def _metric(**overrides) -> SimpleNamespace:
    data = {
        "id": "osm-1-river",
        "name": "A",
        "kind": "river",
        "order": None,
        "in_mountain": "坤",
        "out_mountain": "辰",
        "nearest_m": 500.0,
        "bend": "outer",
        "straight_at_site": False,
        "tidal": True,
        "confluences": [],
        "water_mouth": None,
        "outflow_visible": True,
        "curvature_radius_m": 1500.0,
        "loop": None,
        "between_branches": None,
        "flow_ways_share": 0.8,
        "crossings_2km": 2,
        "crossing_angle_deg": 90.0,
        "flow_dem_dir": None,
        "flow_osm_dir": None,
        "flow_agree": True,
        "source": "osm",
        "flow_chosen": "downstream_toward_end",
        "flow_rule": 2,
        "flow_confidence": "medium",
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_validate_requires_i01_for_orientation_mountain_and_azimuth():
    # Требование: инвариант I-01 проверяет корректность гор и азимутов всего пакета,
    # включая ориентацию участка (оси и истинный азимут фасада).
    pack = _base_pack()
    pack["orientation"]["facing_true_deg"] = 400.0
    pack["orientation"]["facing_mountain"] = "XX"
    assert "I-01" in _codes(pack)


def test_validate_requires_i02_for_negative_confluence_distance():
    # Требование: расстояние слияния — неотрицательная величина; отрицательное
    # расстояние должно нарушать инвариант I-02.
    pack = _base_pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": -10.0, "mountain": "卯"}
    ]
    assert "I-02" in _codes(pack)


def test_validate_requires_i03_for_flow_ways_share_range():
    # Требование: доля flow_ways_share находится в [0, 1]; значение вне диапазона
    # должно нарушать инвариант долей I-03.
    pack = _base_pack()
    pack["water"][0]["flow_ways_share"] = 1.5
    assert "I-03" in _codes(pack)


def test_validate_requires_i08_for_unknown_flow_rule():
    # Требование: направление течения выбирается только одним из пяти правил;
    # ссылка на несуществующее правило не является допустимым выбором (I-08).
    pack = _base_pack()
    pack["water"][0]["flow_rule"] = 6
    assert "I-08" in _codes(pack)


def test_validate_requires_i09_for_four_spirits_elevation_range():
    # Требование: высоты в пакете, включая превышения четырёх духов,
    # должны лежать в допустимом земном диапазоне (I-09).
    pack = _base_pack()
    pack["four_spirits"]["dragon"]["rel_elev_m"] = 12_000.0
    assert "I-09" in _codes(pack)


def test_to_objects_preserves_flow_choice_metadata():
    # Требование: в пакет для каждой воды попадают выбранное направление,
    # номер правила и уверенность: flow_chosen, flow_rule, flow_confidence.
    item = wp.to_objects([_metric()])[0].model_dump()
    assert item.get("flow_chosen") == "downstream_toward_end"
    assert item.get("flow_rule") == 2
    assert item.get("flow_confidence") == "medium"


def test_to_objects_preserves_water_mouth_cap_details():
    # Требование: при упоре профиля водных врат в предел в пакете сохраняются
    # width_capped, capped_sides, closure_reason и closure_confidence.
    mouth = {
        "mountain": "乙",
        "closure_index": None,
        "width_m": 6000.0,
        "left_hill_m": 5.0,
        "right_hill_m": 5.0,
        "width_capped": True,
        "capped_sides": 2,
        "closure_reason": "flat_valley",
        "closure_confidence": "low",
    }
    item = wp.to_objects([_metric(water_mouth=mouth)])[0].model_dump()
    saved = item.get("water_mouth") or {}
    assert saved.get("width_capped") is True
    assert saved.get("capped_sides") == 2
    assert saved.get("closure_reason") == "flat_valley"
    assert saved.get("closure_confidence") == "low"


def test_to_objects_preserves_hidden_water_and_unknown_tidal():
    # Требование: скрытая вода получает kind=culvert, а отсутствие сведений
    # о приливности сохраняется как tidal=null без догадок.
    item = wp.to_objects([
        _metric(kind="culvert", tidal=None, in_mountain=None, out_mountain=None)
    ])[0].model_dump()
    assert item["kind"] == "culvert"
    assert item["tidal"] is None


def test_validate_apply_to_pack_clears_stale_failure():
    # Требование: apply_to_pack записывает актуальный результат validate;
    # после исчезновения нарушений valid становится true, а список очищается.
    pack = _base_pack()
    pack["quality"]["valid"] = False
    pack["quality"]["violations"] = [{"code": "I-02", "path": "x", "message": "old"}]
    V.apply_to_pack(pack, [])
    assert pack["quality"]["valid"] is True
    assert pack["quality"]["violations"] == []


def test_water_mask_grows_lines(monkeypatch):
    # Требование: линии водотоков расширяются на radius_px, чтобы узкая река
    # не терялась на грубой сетке высот.
    monkeypatch.setattr(wp, "to_utm", lambda coords, epsg: list(coords))
    grid = SimpleNamespace(
        data=np.zeros((10, 10), dtype="float32"),
        transform=Affine(10, 0, 0, 0, -10, 100),
    )
    line = SimpleNamespace(coords=[(15.0, 75.0), (85.0, 75.0)])
    base = wp.water_mask([line], epsg=32630, site_xy=np.zeros(2), grid=grid, radius_px=0)
    grown = wp.water_mask([line], epsg=32630, site_xy=np.zeros(2), grid=grid, radius_px=1)
    assert base.sum() > 0
    assert grown.sum() > base.sum()


def test_water_mask_does_not_dilate_filled_polygons(monkeypatch):
    # Требование: radius_px предназначен для расширения только линий;
    # залитый водоём-полигон не должен раздуваться на лишние пиксели.
    monkeypatch.setattr(wp, "to_utm", lambda coords, epsg: list(coords))
    grid = SimpleNamespace(
        data=np.zeros((10, 10), dtype="float32"),
        transform=Affine(10, 0, 0, 0, -10, 100),
    )
    polygon = SimpleNamespace(
        coords=[
            (20.0, 80.0),
            (40.0, 80.0),
            (40.0, 60.0),
            (20.0, 60.0),
            (20.0, 80.0),
        ]
    )
    mask = wp.water_mask([polygon], epsg=32630, site_xy=np.zeros(2), grid=grid, radius_px=1)
    # Полигон накрывает ровно 2×2 центра пикселей; расширять водоём нельзя.
    assert int(mask.sum()) == 4
>>>

<<<FILE bugs.json
{
  "test_validate_requires_i01_for_orientation_mountain_and_azimuth": "validate.py проверяет горы и азимуты только у секторов и воды, но не проверяет orientation.facing_true_deg и orientation.facing_mountain/sitting_mountain.",
  "test_validate_requires_i02_for_negative_confluence_distance": "validate.py проверяет отрицательность только у nearest_m, но пропускает отрицательные dist_m слияний.",
  "test_validate_requires_i03_for_flow_ways_share_range": "validate.py не проверяет, что flow_ways_share находится в диапазоне [0, 1].",
  "test_validate_requires_i08_for_unknown_flow_rule": "validate.py считает допустимым любой непустой flow_rule, хотя правил выбора направления только пять.",
  "test_validate_requires_i09_for_four_spirits_elevation_range": "validate.py проверяет диапазон высот участка и колец секторов, но пропускает rel_elev_m у четырёх духов.",
  "test_to_objects_preserves_flow_choice_metadata": "water_pack.to_objects не переносит flow_chosen, flow_rule и flow_confidence в WaterObject.",
  "test_to_objects_preserves_water_mouth_cap_details": "water_pack.to_objects создаёт WaterMouth без width_capped, capped_sides, closure_reason и closure_confidence, поэтому сведения об упоре замера теряются.",
  "test_water_mask_does_not_dilate_filled_polygons": "water_mask расширяет на radius_px общую маску, включая залитые полигоны водоёмов, хотя расширение предусмотрено только для линий водотоков."
}
>>>
