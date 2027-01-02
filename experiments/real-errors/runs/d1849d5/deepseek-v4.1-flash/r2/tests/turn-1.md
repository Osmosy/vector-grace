<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 11848, "completion_tokens": 28624, "total_tokens": 40472, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 3584, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 25525, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01842475, "allowance": 0.01105485, "tokens": {"input": 8264, "output": 28624, "reasoning": 25525, "cache_read": 3584, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np

from affine import Affine

from geosite import validate as V
from geosite.water_pack import sector_water_share, to_objects, water_mask


def _valid_pack() -> dict:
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
        "sectors": [{
            "mountain": "子",
            "from_deg": 352.5,
            "to_deg": 7.5,
            "rings": [{
                "r_km": [2.0, 8.0],
                "max_rel_elev_m": 10.0,
                "mean_rel_elev_m": 2.0,
                "horizon_deg": 0.5,
                "hill_share": 0.2,
                "water_share": None,
                "peaks": [],
            }],
        }],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [{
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
        }],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _codes(pack: dict) -> set[str]:
    return {item["code"] for item in V.validate(pack)}


def _metric(**overrides):
    base = {
        "id": "osm-A-river",
        "name": "A",
        "kind": "river",
        "order": None,
        "in_mountain": "坤",
        "out_mountain": "辰",
        "nearest_m": 500.0,
        "bend": "outer",
        "straight_at_site": False,
        "tidal": False,
        "confluences": [],
        "water_mouth": None,
        "outflow_visible": True,
        "curvature_radius_m": 8000.0,
        "loop": None,
        "between_branches": None,
        "flow_ways_share": 1.0,
        "crossings_2km": 2,
        "crossing_angle_deg": 90.0,
        "flow_dem_dir": "downstream_toward_end",
        "flow_osm_dir": "downstream_toward_end",
        "flow_agree": True,
        "flow_chosen": "downstream_toward_end",
        "flow_rule": 2,
        "flow_confidence": "medium",
        "dem_slope_snr": 0.39,
        "source": "osm",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


# Требование: сборка WaterObject сохраняет все измеренные признаки водных врат —
# width_capped, capped_sides, enclosure, closure_reason и closure_confidence.
def test_to_objects_keeps_water_mouth_measurements():
    mouth_data = {
        "mountain": "乙",
        "closure_index": None,
        "width_m": 3000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
        "enclosure": 0.0133,
        "width_capped": True,
        "capped_sides": 2,
        "closure_reason": "flat_valley",
        "closure_confidence": "low",
    }
    obj = to_objects([_metric(water_mouth=mouth_data)])[0]

    mouth = obj.water_mouth
    assert mouth is not None
    assert getattr(mouth, "width_capped", None) is True
    assert getattr(mouth, "capped_sides", None) == 2
    assert getattr(mouth, "enclosure", None) == 0.0133
    assert getattr(mouth, "closure_reason", None) == "flat_valley"
    assert getattr(mouth, "closure_confidence", None) == "low"


# Требование: в пакет попадают выбранное направление течения, номер правила,
# уверенность выбора и SNR регрессии по рельефу.
def test_to_objects_keeps_flow_decision_fields():
    obj = to_objects([_metric(
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        dem_slope_snr=0.39,
    )])[0]

    assert getattr(obj, "flow_chosen", None) == "downstream_toward_end"
    assert getattr(obj, "flow_rule", None) == 2
    assert getattr(obj, "flow_confidence", None) == "medium"
    assert getattr(obj, "dem_slope_snr", None) == 0.39


# Требование: петля допустима только при ratio >= 3 и нахождении участка
# внутри её контура (site_inside); иначе это не петля.
def test_validate_loop_requires_site_inside():
    pack = _valid_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 7000.0,
        "ratio": 7.0,
        "site_inside": False,
    }
    assert "I-05" in _codes(pack)


# Требование: расширению на radius_px подвергаются только линейные водотоки;
# залитые полигоны водоёмов растрируются без дополнительного расширения.
def test_water_mask_dilates_only_linear_features():
    n = 9
    res = 0.001
    grid = SimpleNamespace(
        data=np.zeros((n, n), dtype="float32"),
        transform=Affine(res, 0, 0, 0, -res, n * res),
    )
    # Квадрат целиком внутри одного пикселя (центр пикселя столбца/строки 4).
    polygon = SimpleNamespace(coords=[
        (0.0043, 0.0043),
        (0.0047, 0.0043),
        (0.0047, 0.0047),
        (0.0043, 0.0047),
        (0.0043, 0.0043),
    ])

    mask = water_mask(
        [polygon],
        epsg=4326,
        site_xy=np.array([0.0045, 0.0045]),
        grid=grid,
        radius_px=1,
    )
    assert int(mask.sum()) == 1


# Требование: при capped_sides == 2 closure_index обязан быть null независимо
# от согласованности вспомогательного флага width_capped.
def test_validate_capped_sides_forbid_closure_even_without_width_capped():
    pack = _valid_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.2,
        "width_capped": False,
        "capped_sides": 2,
        "width_m": 3000.0,
        "left_hill_m": 1.0,
        "right_hill_m": 1.0,
    }
    assert "I-04" in _codes(pack)


# Требование: flow_ways_share — доля, поэтому она должна лежать в [0, 1].
def test_validate_flow_ways_share_is_fraction():
    pack = _valid_pack()
    pack["water"][0]["flow_ways_share"] = 1.5
    assert "I-03" in _codes(pack)


# Требование: видимые поля ориентации — азимут и имена гор — должны быть
# допустимыми: азимут в [0, 360), гора из списка 24 гор.
def test_validate_orientation_mountain_and_azimuth():
    bad_mountain = _valid_pack()
    bad_mountain["orientation"]["facing_mountain"] = "XX"
    assert "I-01" in _codes(bad_mountain)

    bad_azimuth = _valid_pack()
    bad_azimuth["orientation"]["facing_true_deg"] = 400.0
    assert "I-01" in _codes(bad_azimuth)


# Требование: расстояние до слияния — физическое расстояние в метрах,
# поэтому отрицательное значение нарушает инвариант расстояний I-02.
def test_validate_confluence_distance_nonnegative():
    pack = _valid_pack()
    pack["water"][0]["confluences"] = [{
        "with": "osm-B-river",
        "dist_m": -5.0,
        "mountain": "卯",
    }]
    assert "I-02" in _codes(pack)


# Требование: доля воды считается в каждом из 24 секторов и в заданном кольце;
# сектор 子 охватывает направление через север (352.5°…7.5°).
def test_sector_water_share_wraps_north_sector():
    frame = SimpleNamespace(
        dist=np.array([1000.0, 1000.0, 3000.0]),
        bearing=np.array([355.0, 90.0, 355.0]),
        valid=np.array([True, True, True]),
    )
    mask = np.array([True, True, True])
    shares = sector_water_share(mask, frame, ring_km=(0.5, 2.0))

    assert shares["子"] == 1.0
    assert shares["卯"] == 1.0
    assert shares["午"] == 0.0
>>>
<<<FILE bugs.json
{
  "test_to_objects_keeps_water_mouth_measurements": "to_objects создаёт WaterMouth только из mountain, closure_index, width_m, left_hill_m и right_hill_m и теряет width_capped, capped_sides, enclosure, closure_reason и closure_confidence.",
  "test_to_objects_keeps_flow_decision_fields": "to_objects не переносит в WaterObject поля flow_chosen, flow_rule, flow_confidence и dem_slope_snr, хотя они обещаны в пакете и проверяются инвариантами.",
  "test_validate_loop_requires_site_inside": "I-05 проверяет только ratio >= 3 и не отклоняет петлю с site_inside == false, хотя петлёй она считается только при обоих условиях.",
  "test_water_mask_dilates_only_linear_features": "water_mask расширяет бинарную маску после растрирования всех геометрий, поэтому лишним образом расширяет и залитые полигоны водоёмов, а не только линии.",
  "test_validate_capped_sides_forbid_closure_even_without_width_capped": "I-04 срабатывает только при width_capped is True, хотя по формуле при capped_sides == 2 closure_index обязан быть null независимо от этого флага.",
  "test_validate_flow_ways_share_is_fraction": "validate не проверяет flow_ways_share на диапазон [0, 1], хотя это доля и код I-03 отвечает за индексы и доли.",
  "test_validate_orientation_mountain_and_azimuth": "validate не проверяет orientation.facing_mountain, sitting_mountain и facing_true_deg на допустимость горы и диапазон азимута.",
  "test_validate_confluence_distance_nonnegative": "validate не проверяет отрицательное расстояние dist_m у слияний, хотя I-02 отвечает за расстояния."
}
>>>
