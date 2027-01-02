<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 41636, "completion_tokens": 31631, "total_tokens": 73267, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 27912, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.025224, "allowance": 0.0151344, "tokens": {"input": 41636, "output": 31631, "reasoning": 27912, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к DEM, сборке пакета и инвариантам без сети."""

from __future__ import annotations

import gzip
import json
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine

from geosite import dem, pack as pack_mod, terrain, validate as V


def _minimal_pack() -> dict:
    """Минимальный пакет для проверки отдельных инвариантов."""
    return {
        "schema": "site_pack/2",
        "sectors": [],
        "site": {},
        "quality": {"warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "water": [],
    }


def _build_synthetic_pack(out_dir, *, dem_source: str = "copernicus",
                          dem_label: str = dem.DEM_LABEL):
    """Синтетический участок с ровным рельефом для проверки сборки."""
    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    g = dem.DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(g, 5000, 5000)
    measured = {
        "elev_m": 0.0, "elev_meso_m": 0.0,
        "sectors": [{"mountain": s.name, "rings": s.rings}
                    for s in terrain.mountain_sectors(g, frame, 0.0)],
        "grid_macro": g, "x0": 5000, "y0": 5000,
        "point": {"slope_deg": 0.0, "aspect_deg": 0.0,
                  "shape": "плоско / уступ", "elev_m": 0.0},
        "four_spirits": {
            "back": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "right": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left_vs_right": 0.0,
        },
        "dragon_vein": {"to_peak": None, "length_km": 0.0, "drop_m": 0.0,
                        "bends": 0, "saddles": 0, "alive": False},
    }
    pack_mod.build_pack(
        query={"input": "тест", "kind": "point", "resolved_by": "test", "alternatives": []},
        site={"lat": 0.0, "lon": 0.0, "elev_m": 0.0, "precision": "point", "utm_epsg": 32630},
        orientation={"facing_true_deg": 180.0, "declination_deg": None,
                     "facing_mag_deg": None, "facing_mountain": "午",
                     "sitting_mountain": "子", "source": "user_compass",
                     "confidence": "high", "near_boundary": False},
        chart_year={"value": 2026, "source": "current_year"},
        measured=measured, warnings=[], notes=[], dem_resolution_m=100.0,
        out_dir=out_dir, dem_source=dem_source, dem_label=dem_label,
    )
    return json.loads((out_dir / "site_pack.json").read_text(encoding="utf-8"))


# Требование: мозаика соседних тайлов SRTM 1″ должна быть единой сеткой без
# дублирования общей граничной строки/столбца (docs/calc/dem.md, этап «мозаика»).
def test_srtm_multitile_mosaic_does_not_duplicate_shared_seam(monkeypatch, tmp_path):
    side = 3

    def write_tile(name: str, value: int):
        path = tmp_path / name
        arr = np.full((side, side), value, dtype=">i2")
        with gzip.open(path, "wb") as fh:
            fh.write(arr.tobytes())
        return path

    west = write_tile("N00E000.hgt.gz", 100)
    east = write_tile("N00E001.hgt.gz", 100)

    monkeypatch.setattr(dem, "tiles_for_bbox", lambda *a, **k: [(0, 0), (0, 1)])
    monkeypatch.setattr(dem, "ensure_srtm_tile",
                        lambda la, lo: west if lo == 0 else east)
    captured = {}

    def fake_reproject(band, transform, src_crs, *, lat, lon, radius_km,
                       epsg, resolution_m, resampling):
        captured["band"] = band.copy()
        return dem.DemGrid(
            np.zeros((1, 1), dtype="float32"),
            Affine(resolution_m, 0, 0, 0, -resolution_m, 0),
            f"EPSG:{epsg}", resolution_m,
        )

    monkeypatch.setattr(dem, "_reproject_to_utm", fake_reproject)
    dem._load_srtm(0.5, 0.5, 10.0, epsg=32631, resolution_m=30.0,
                   resampling=dem.Resampling.bilinear)

    assert captured["band"].shape == (side, 2 * side - 1)


# Требование: GEOSITE_DEM=copernicus фиксирует источник и не подменяет его
# запасным SRTM при ошибке (docs/calc/dem.md).
def test_dem_env_locks_source_without_fallback(monkeypatch):
    called_srtm = []

    def broken_copernicus(*a, **k):
        raise RuntimeError("503 Copernicus")

    def fallback_srtm(*a, **k):
        called_srtm.append(True)
        return dem.DemGrid(np.zeros((2, 2), dtype="float32"),
                           Affine(30.0, 0, 0, 0, -30.0, 0), "EPSG:32630", 30.0)

    monkeypatch.setattr(dem, "_load_copernicus", broken_copernicus)
    monkeypatch.setattr(dem, "_load_srtm", fallback_srtm)
    monkeypatch.setenv("GEOSITE_DEM", "copernicus")

    with pytest.raises(RuntimeError, match="copernicus"):
        dem.load_dem(51.5, -0.1, 1.0, epsg=32630, resolution_m=90.0)
    assert called_srtm == []


# Требование: trim_water оставляет воду у самого участка; расстояние 0 м —
# действительное измерение, а не отсутствие значения.
def test_trim_water_keeps_water_at_zero_distance():
    obj = SimpleNamespace(kind="lake", nearest_m=0.0, confluences=[])
    assert pack_mod.trim_water([obj]) == [obj]


# Требование: _prune оставляет явные null там, где null — это ответ,
# и выбрасывает пустые контейнеры/необъявленные null (pack.py).
def test_prune_keeps_explicit_null_answers_and_drops_empty_containers():
    raw = {
        "tidal": None,
        "unlisted": None,
        "empty_list": [],
        "empty_dict": {},
        "nested": {"source": None, "drop": None},
        "zero": 0,
    }
    assert pack_mod._prune(raw) == {
        "tidal": None,
        "nested": {"source": None},
        "zero": 0,
    }


# Требование: при использовании запасного источника SRTM строки атрибуции
# пакета должны включать атрибуцию SRTM (README.md, dem.py).
def test_pack_attribution_uses_srtm_when_srtm_dem_used(tmp_path):
    payload = _build_synthetic_pack(
        tmp_path, dem_source="srtm", dem_label=dem.SRTM_LABEL,
    )
    assert dem.SRTM_ATTRIBUTION in payload["attribution"]


# Требование: петля допустима только при ratio >= 3 вместе с поворотом
# >= 180° и площадью >= 0.05·gap²; невыполнение любого критерия — I-05.
def test_i05_loop_requires_both_turn_and_area_thresholds():
    bad_turn = _minimal_pack()
    bad_turn["water"] = [{
        "id": "w", "geom": "line", "nearest_m": 100.0,
        "loop": {"ratio": 6.0, "gap_m": 100.0, "along_m": 600.0,
                 "turn_deg": 100.0, "area_k": 0.2},
    }]
    assert "I-05" in [v["code"] for v in V.validate(bad_turn)]

    bad_area = _minimal_pack()
    bad_area["water"] = [{
        "id": "w", "geom": "line", "nearest_m": 100.0,
        "loop": {"ratio": 6.0, "gap_m": 100.0, "along_m": 600.0,
                 "turn_deg": 270.0, "area_k": 0.01},
    }]
    assert "I-05" in [v["code"] for v in V.validate(bad_area)]


# Требование: скрытой вода считается при hidden_share >= 0.8; малая доля
# трубы не исключает видимую реку из I-07.
def test_i07_hidden_share_threshold_is_eighty_percent():
    pack = _minimal_pack()
    pack["water"] = [{
        "id": "w", "nearest_m": 500.0, "geom": "line", "visible": True,
        "hidden_share": 0.1, "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
        "in_mountain": "子", "out_mountain": "子", "loop": None,
    }]
    assert "I-07" in [v["code"] for v in V.validate(pack)]

    pack["water"][0]["hidden_share"] = 0.95
    assert "I-07" not in [v["code"] for v in V.validate(pack)]


# Требование: старые пакеты без length_2km_m проверяются по прежнему
# признаку crossings_2km >= 2, без требования нового crossing_angle_deg.
def test_i07_old_pack_without_length_uses_crossings_only():
    pack = _minimal_pack()
    pack["water"] = [{
        "id": "w", "nearest_m": 500.0, "geom": "line", "visible": True,
        "crossings_2km": 2,
        "in_mountain": "子", "out_mountain": "子", "loop": None,
    }]
    assert "I-07" in [v["code"] for v in V.validate(pack)]


# Требование: скрытая вода (visible:false или hidden_share >= 0.8) остаётся
# вне обеих проверок I-07 — и нарушения, и предупреждения I-07b.
def test_i07_hidden_water_gets_no_same_mountain_warning():
    pack = _minimal_pack()
    pack["water"] = [{
        "id": "w", "nearest_m": 500.0, "geom": "line", "visible": False,
        "hidden_share": 0.95, "length_2km_m": 120.0,
        "same_mountain_reason": "короткий кусок",
    }]
    assert V.warnings(pack) == []


# Требование: поле enclosure с эвристикой обязано иметь парную
# уверенность closure_confidence (docs/calc/invariants.md, I-10).
def test_i10_enclosure_requires_closure_confidence():
    pack = _minimal_pack()
    pack["water"] = [{
        "id": "w", "nearest_m": 100.0,
        "water_mouth": {"enclosure": 0.2},
    }]
    assert "I-10" in [v["code"] for v in V.validate(pack)]

    pack["water"][0]["water_mouth"]["closure_confidence"] = "low"
    assert "I-10" not in [v["code"] for v in V.validate(pack)]


# Требование: версия каждого модуля в algo сверяется с версией кода;
# версия сборки пакета (algo.pack) тоже не должна ложно называть код.
def test_i11_pack_module_version_mismatch_is_violation():
    pack = _minimal_pack()
    pack["algo"] = dict(V.CODE_VERSIONS)
    pack["algo"]["pack"] = "0.0.0"
    assert "I-11" in [v["code"] for v in V.validate(pack)]
>>>

<<<FILE bugs.json
{
  "test_srtm_multitile_mosaic_does_not_duplicate_shared_seam": "При ручной мозаике SRTM соседние HGT-тайлы кладутся без вычитания общей граничной строки/столбца: результирующая сетка содержит дублированную границу (cols*side вместо cols*side-(cols-1)) и растягивается по координатам.",
  "test_trim_water_keeps_water_at_zero_distance": "trim_water вычисляет nearest как item.nearest_m or 1e9, поэтому расстояние 0.0 м считается отсутствующим и вода у самого участка выбрасывается из пакета.",
  "test_pack_attribution_uses_srtm_when_srtm_dem_used": "build_pack всегда записывает атрибуцию Copernicus и не учитывает dem_source='srtm'; строка SRTM_ATTRIBUTION из dem.py в пакет не попадает.",
  "test_i05_loop_requires_both_turn_and_area_thresholds": "Проверка I-05 считает петлю некорректной только когда одновременно turn_deg < 180 и area_k < 0.05; при провале лишь одного из двух обязательных критериев инвариант не срабатывает.",
  "test_i07_hidden_share_threshold_is_eighty_percent": "I-07 исключает воду при любом непустом hidden_share, а не только при hidden_share >= 0.8; видимая река с малой долей трубы ошибочно освобождается от проверки.",
  "test_i07_old_pack_without_length_uses_crossings_only": "Для старых пакетов без length_2km_m условие всё равно требует crossing_angle_deg >= 30°, хотя по документации они должны проверяться только по crossings_2km >= 2.",
  "test_i07_hidden_water_gets_no_same_mountain_warning": "validate.warnings() выдаёт предупреждение I-07b для скрытой воды, хотя скрытая вода исключена из обеих проверок I-07.",
  "test_i11_pack_module_version_mismatch_is_violation": "I-11 не сверяет algo.pack с pack.ALGO_VERSION: модуль pack отсутствует в CODE_VERSIONS, поэтому устаревшая или подменённая версия сборки пакета нарушением не считается."
}
>>>
