<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 54120, "completion_tokens": 44742, "total_tokens": 98862, "prompt_tokens_details": {"cached_tokens": 1024}, "completion_tokens_details": {"reasoning_tokens": 41320}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03481267, "allowance": 0.0208876, "tokens": {"input": 53096, "output": 44742, "reasoning": 41320, "cache_read": 1024, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
# -*- coding: utf-8 -*-
"""Проверка обещаний модулей site_pack/1: валидатор, вода, Overpass, видимость."""

from __future__ import annotations

import json
import urllib.error

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import geo, validate as V, water
from geosite.dem import DemGrid
from geosite.water import WaterMetrics


def _base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0,
                 "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                        "sitting_mountain": "子", "source": "model",
                        "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{
            "mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
            "rings": [{
                "r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                "hill_share": 0.2, "water_share": None, "peaks": [],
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
            "id": "osm-A-river", "name": "A", "kind": "river",
            "nearest_m": 500.0, "in_mountain": "坤", "out_mountain": "辰",
            "bend": "outer", "crossings_2km": 2, "crossing_angle_deg": 90.0,
            "loop": None, "confluences": [],
            "flow_chosen": "downstream_toward_end", "flow_rule": 1,
            "flow_confidence": "high", "water_mouth": None, "visible": True,
        }],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "7.0.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _codes(pack: dict) -> set[str]:
    return {item["code"] for item in V.validate(pack)}


def _water_metric(name: str, kind: str, nearest_m: float, *,
                  hidden_share: float | None, visible: bool) -> WaterMetrics:
    return WaterMetrics(
        id=f"osm-{name}-{kind}", name=name, kind=kind, order=None,
        nearest_m=nearest_m, in_mountain=None, out_mountain=None,
        bend=None, bend_kind=None, curvature_radius_m=None,
        straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
        flow_agree=None, flow_chosen=None, flow_rule=None,
        flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="test",
        hidden_share=hidden_share, visible=visible, coords=[],
    )


def test_validate_i05_loop_requires_turn_and_area():
    # Требование: петля допустима только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180°
    # и площадью кольца ≥ 0.05·gap²; нарушение любого из условий — I-05.
    cases = [
        {"turn_deg": 90.0, "area_k": 1.0},    # поворот недостаточен, площадь достаточна
        {"turn_deg": 360.0, "area_k": 0.01},  # поворот достаточен, площадь недостаточна
    ]
    for extra in cases:
        pack = _base_pack()
        pack["water"][0]["loop"] = {
            "gap_m": 1000.0, "along_m": 4000.0, "ratio": 4.0, **extra,
        }
        assert "I-05" in _codes(pack), extra


def test_validate_i04_capped_sides_without_width_flag():
    # Требование: при capped_sides == 2 closure_index обязан быть null,
    # независимо от того, выставлен ли производный флаг width_capped.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "closure_confidence": "low",
        "width_m": 4000.0,
        "width_capped": False,
        "capped_sides": 2,
    }
    assert "I-04" in _codes(pack)


def test_validate_i07_partial_hidden_share_does_not_exempt():
    # Требование: I-07 не применяется только если hidden_share ≥ 0.8 (или visible false);
    # частично скрытая река с hidden_share 0.1 остаётся видимой и не может входить/выходить
    # в одну и ту же гору.
    pack = _base_pack()
    pack["water"][0].update({
        "in_mountain": "坤", "out_mountain": "坤",
        "visible": True, "hidden_share": 0.1,
        "crossings_2km": 2, "crossing_angle_deg": 90.0,
        "nearest_m": 500.0, "loop": None,
    })
    assert "I-07" in _codes(pack)


def test_validate_i07_small_crossing_angle_does_not_exempt():
    # Требование: исключения I-07 перечислены явно (скрытость, петля, <2 пересечений);
    # отдельного исключения для малого угла пересечения круга нет.
    pack = _base_pack()
    pack["water"][0].update({
        "in_mountain": "坤", "out_mountain": "坤",
        "visible": True, "crossings_2km": 2,
        "crossing_angle_deg": 10.0, "nearest_m": 1800.0,
        "loop": None,
    })
    assert "I-07" in _codes(pack)


def test_validate_flat_valley_not_i12():
    # Требование: плоская котловина — законный результат flat_valley с пустыми
    # closure_index/enclosure, шириной 3 км и нулевым превышением бортов;
    # такой пакет не должен получать I-12 «ноль при флаге предела».
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "width_m": 3000.0,
        "left_hill_m": 0.0,
        "right_hill_m": 0.0,
        "width_capped": True,
        "capped_sides": 2,
        "enclosure": None,
        "closure_index": None,
        "closure_reason": "flat_valley",
        "closure_confidence": "low",
    }
    assert "I-12" not in _codes(pack)


def test_overpass_empty_answer_requires_all_mirrors(monkeypatch):
    # Требование: пустой ответ Overpass принимается только после того, как его
    # вернули все зеркала; если одно зеркало пустое, а остальные недоступны,
    # это ошибка, а не достоверный «воды нет».
    class _Resp:
        def __init__(self, payload: dict):
            self._body = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(req, timeout=None):
        if "empty.invalid" in req.full_url:
            return _Resp({"elements": []})
        raise urllib.error.URLError("down")

    monkeypatch.setattr(water, "MIRRORS",
                        ["https://empty.invalid/api", "https://down.invalid/api"])
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda _seconds: None)

    with pytest.raises(RuntimeError):
        water._ask("[out:json];", retries=1, timeout=1)


def test_outflow_visibility_starts_at_site_with_eye_height():
    # Требование: видимость ухода воды считается прямой видимостью по рельефу
    # из точки участка с глазом 2 м; на ровной сетке при отсутствии препятствий
    # выход воды должен быть видим (True), а не считаться из чужой точки (0, 0).
    lat, lon = 51.5, 0.0
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = tr.transform(lon, lat)

    res, n = 100.0, 401
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0.0, x0 - 20000.0, 0.0, -res, y0 + 20000.0),
        f"EPSG:{epsg}", res,
    )

    def to_lonlat(dx: float, dy: float) -> tuple[float, float]:
        return inv.transform(x0 + dx, y0 + dy)

    line = water.MergedLine(
        "osm-test-river", "Test River", "river",
        [to_lonlat(-1000.0, 500.0), to_lonlat(10000.0, 500.0)],
        1, False, 0.0, tags={"waterway": "river"},
    )
    metric = water.measure_feature(
        line, site_xy=np.array([x0, y0]), lat=lat, lon=lon,
        epsg=epsg, grid=grid, meso_radius_m=8000.0,
    )
    assert metric is not None
    assert metric.outflow_visible is True


def test_one_entry_per_name_hidden_kind_consistent():
    # Требование: при hidden_share ≥ 0.8 водоток является трубой, то есть kind == culvert;
    # запись не может одновременно иметь hidden_share ≥ 0.8, visible false и kind river.
    main = _water_metric("River Test", "river", 100.0,
                         hidden_share=0.1, visible=True)
    buried = _water_metric("River Test", "culvert", 500.0,
                           hidden_share=0.9, visible=False)
    kept = water._one_entry_per_name([main, buried])
    assert len(kept) == 1
    if (kept[0].hidden_share or 0.0) >= 0.8:
        assert kept[0].kind == "culvert"
    assert kept[0].visible is ((kept[0].hidden_share or 0.0) < 0.8)
>>>
<<<FILE bugs.json
{
  "test_overpass_empty_answer_requires_all_mirrors": "`_ask` возвращает пустой ответ, если одно зеркало вернуло пустой список, а остальные упали; по обещанию пустой ответ допустим только после пустого ответа всех зеркал.",
  "test_outflow_visibility_starts_at_site_with_eye_height": "`measure_feature` вызывает `_line_of_sight` из абсолютной точки (0, 0), а не из `site_xy`, поэтому видимость ухода воды считается от чужой точки и на ровном DEM получается None вместо True.",
  "test_one_entry_per_name_hidden_kind_consistent": "`_one_entry_per_name` поднимает hidden_share до максимума ≥ 0.8 и ставит visible=false, но не меняет kind на culvert; получается труба с kind river.",
  "test_validate_i05_loop_requires_turn_and_area": "I-05 считает отсутствие поворота и отсутствие площади одним условием через AND: петля с turn<180 при достаточной площади или с area<0.05 при достаточном повороте проходит проверку.",
  "test_validate_i04_capped_sides_without_width_flag": "I-04 не срабатывает при capped_sides == 2, если width_capped не равен True, хотя closure_index в этом случае обязан быть null.",
  "test_validate_i07_partial_hidden_share_does_not_exempt": "I-07 считает исключением любой ненулевой hidden_share, а не только hidden_share ≥ 0.8; частично скрытая видимая река ошибочно освобождается от проверки.",
  "test_validate_i07_small_crossing_angle_does_not_exempt": "I-07 добавляет неоговорённое исключение по crossing_angle_deg < 30°, которого нет среди явных исключений инварианта.",
  "test_validate_flat_valley_not_i12": "I-12 считает нулевые left_hill_m/right_hill_m нарушением при width_capped, хотя для плоской котловины flat_valley нулевое превышение бортов — законный результат."
}
>>>
