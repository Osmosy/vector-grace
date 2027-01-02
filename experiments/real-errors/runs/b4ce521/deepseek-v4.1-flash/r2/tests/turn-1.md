<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 41636, "completion_tokens": 36360, "total_tokens": 77996, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 33781}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02802377, "allowance": 0.01681426, "tokens": {"input": 41380, "output": 36360, "reasoning": 33781, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import gzip
from types import SimpleNamespace

import numpy as np


def _water_pack(**overrides) -> dict:
    from geosite import validate as V

    item = {
        "id": "osm-test-water",
        "name": "Test",
        "kind": "river",
        "geom": "line",
        "nearest_m": 500.0,
        "in_mountain": "子",
        "out_mountain": "丑",
        "loop": None,
        "confluences": [],
    }
    item.update(overrides)
    return {
        "sectors": [],
        "water": [item],
        "algo": dict(V.CODE_VERSIONS),
        "quality": {"warnings": []},
    }


def _violation_codes(pack: dict) -> set[str]:
    from geosite import validate as V

    return {v["code"] for v in V.validate(pack)}


def test_srtm_mosaic_places_second_tile_at_its_coordinates(monkeypatch, tmp_path):
    # Требование: мозаика соседних тайлов SRTM должна сохранять географические координаты
    # выборок каждого тайла; строка тайла на широте -0.5° не должна попадать на -0.5° со сдвигом.
    from geosite import dem

    side = 3
    north = np.full((side, side), 100, dtype=">i2")
    south = np.array([
        [10, 10, 10],
        [20, 20, 20],
        [30, 30, 30],
    ], dtype=">i2")

    for name, data in (("N00E000.hgt.gz", north), ("S01E000.hgt.gz", south)):
        with gzip.open(tmp_path / name, "wb") as fh:
            fh.write(data.tobytes())

    def fake_ensure_srtm_tile(lat_floor, lon_floor, **kwargs):
        return tmp_path / (dem.srtm_tile_name(lat_floor, lon_floor) + ".hgt.gz")

    captured = {}

    def fake_reproject(band, transform, src_crs, **kwargs):
        captured["band"] = np.asarray(band).copy()
        captured["transform"] = transform
        return SimpleNamespace(source="", label="", attribution="")

    monkeypatch.setattr(dem, "ensure_srtm_tile", fake_ensure_srtm_tile)
    monkeypatch.setattr(dem, "_reproject_to_utm", fake_reproject)

    # 0.05° с. ш., 0.3° в. д., радиус 10 км: широтный охват пересекает границу тайлов 0°/1°,
    # долготный — остаётся внутри одного тайла.
    dem._load_srtm(
        0.05, 0.3, 10.0,
        epsg=32630,
        resolution_m=30.0,
        resampling=dem.Resampling.bilinear,
    )

    transform = captured["transform"]
    step = abs(float(transform.e))
    row_at_minus_half_degree = int(round((float(transform.f) - (-0.5)) / step))

    # В S01E000 строка для -0.5° — вторая (значение 20), а не верхняя строка (10).
    assert captured["band"][row_at_minus_half_degree, 0] == 20.0


def test_point_value_outside_raster_returns_nan():
    # Требование: выборка высоты из DEM вне покрытия сетки не должна возвращать высоту
    # крайней ячейки; вне сетки данных нет, результат — NaN.
    from affine import Affine

    from geosite.dem import DemGrid

    grid = DemGrid(
        np.array([[42.0]], dtype="float32"),
        Affine(30.0, 0.0, 0.0, 0.0, -30.0, 0.0),
        "EPSG:32630",
        30.0,
    )
    # Точка на 1 м западнее западной границы сетки.
    assert np.isnan(grid.point_value(-1.0, -15.0))


def test_trim_water_keeps_zero_distance_river(monkeypatch):
    # Требование: в пакет попадают реки на расстоянии до 3 км; расстояние 0 м — ближайшая
    # возможная вода и не может считаться отсутствием расстояния.
    from geosite import pack, water

    monkeypatch.setattr(water, "is_watercourse", lambda item: True)
    item = SimpleNamespace(
        id="osm-zero-river",
        kind="river",
        geom="line",
        nearest_m=0.0,
        confluences=[],
    )

    kept = pack.trim_water([item])

    assert len(kept) == 1
    assert kept[0] is item


def test_area_strip_removes_new_course_length_and_same_mountain_reason():
    # Требование E-018: у площадного контура водоёма речных полей нет по смыслу.
    # Длина русла в круге 2 км и причина совпадения горы входа/выхода — речные поля,
    # поэтому у geom=area они должны отсутствовать.
    from geosite.pack import _strip_area_fields

    props = {
        "geom": "area",
        "kind": "lake",
        "nearest_m": 10.0,
        "length_2km_m": 800.0,
        "same_mountain_reason": "касательная",
    }

    stripped = _strip_area_fields(props)

    assert "length_2km_m" not in stripped
    assert "same_mountain_reason" not in stripped
    assert stripped["kind"] == "lake"


def test_i07_checks_partly_hidden_visible_river():
    # Требование I-07a: вне проверки остаётся только скрытая вода — visible: false
    # или hidden_share >= 0.8. Видимая река с hidden_share = 0.1 обязана проверяться,
    # и вход/выход в одной горе при длине >= 500 м и угле >= 30° — нарушение.
    pack = _water_pack(
        visible=True,
        hidden_share=0.1,
        in_mountain="子",
        out_mountain="子",
        length_2km_m=800.0,
        crossing_angle_deg=90.0,
    )

    assert "I-07" in _violation_codes(pack)


def test_i07_legacy_package_uses_crossings_without_new_angle():
    # Требование I-07: пакеты без length_2km_m (до 7.1.0) проверяются по прежнему
    # признаку crossings_2km >= 2; отсутствие нового поля crossing_angle_deg не должно
    # отключать эту проверку.
    pack = _water_pack(
        visible=True,
        in_mountain="子",
        out_mountain="子",
        crossings_2km=2,
    )

    assert "I-07" in _violation_codes(pack)


def test_i05_loop_requires_turn_and_area_not_only_ratio():
    # Требование: петлёй считается только объект, одновременно удовлетворяющий
    # ratio >= 3, повороту >= 180° и площади >= 0.05·gap². При ratio >= 3, но повороте
    # меньше 180° это не петля, и пакет с таким loop обязан получить нарушение I-05.
    pack = _water_pack(
        visible=True,
        loop={
            "gap_m": 1000.0,
            "along_m": 5000.0,
            "ratio": 5.0,
            "turn_deg": 20.0,
            "area_k": 0.2,
        },
    )

    assert "I-05" in _violation_codes(pack)


def test_i11_checks_pack_version_against_code():
    # Требование I-11: версия каждого записанного в algo модуля сверяется с версией кода;
    # расхождение — нарушение I-11. Версия сборки пакета записана в algo.pack и тоже
    # должна сверяться.
    from geosite import validate as V

    algo = dict(V.CODE_VERSIONS)
    algo["pack"] = "0.0.0-stale"
    pack = {"algo": algo, "quality": {}}

    violations = V.validate(pack)

    assert any(v["code"] == "I-11" and v["path"] == "algo.pack" for v in violations)
>>>

<<<FILE bugs.json
{
  "test_srtm_mosaic_places_second_tile_at_its_coordinates": "При ручной мозаике SRTM соседний тайл сдвигается на один отсчёт: смещение вычисляется как сторона тайла, а не сторона минус один; выборки южного тайла оказываются примерно на шаг сетки южнее своих координат.",
  "test_point_value_outside_raster_returns_nan": "DemGrid.point_value применяет int() к дробным координатам до проверки границ; при отрицательной колонке/строке от -1 до 0 int() даёт 0, поэтому точка вне сетки возвращает значение крайней ячейки вместо NaN.",
  "test_trim_water_keeps_zero_distance_river": "trim_water заменяет nearest_m на 1e9 через `item.nearest_m or 1e9`; река с реальным расстоянием 0 м выбрасывается из пакета как далёкая.",
  "test_area_strip_removes_new_course_length_and_same_mountain_reason": "AREA_DROP не содержит речных полей length_2km_m и same_mountain_reason, поэтому у площадного контура водоёма они не удаляются, вопреки E-018.",
  "test_i07_checks_partly_hidden_visible_river": "Проверка I-07 исключает воду при любом непустом hidden_share, а не только при hidden_share >= 0.8; видимая река с частично скрытым участком не проверяется.",
  "test_i07_legacy_package_uses_crossings_without_new_angle": "Для старых пакетов без length_2km_m I-07 всё равно требует crossing_angle_deg >= 30°, поэтому признак crossings_2km >= 2 без нового поля не срабатывает.",
  "test_i05_loop_requires_turn_and_area_not_only_ratio": "Валидатор I-05 считает нарушением отсутствие поворота и площади только одновременно (через AND), тогда как петля требует обоих условий вместе с ratio >= 3; при одном невыполненном условии нарушение не фиксируется.",
  "test_i11_checks_pack_version_against_code": "CODE_VERSIONS в validate.py не содержит версию пакета pack, поэтому расхождение algo.pack с ALGO_VERSION кода не даёт нарушения I-11."
}
>>>
