<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 51070, "completion_tokens": 6446, "total_tokens": 57516, "prompt_tokens_details": {"cached_tokens": 44800}, "completion_tokens_details": {"reasoning_tokens": 382}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0055075, "allowance": 0.0055075, "tokens": {"input": 6270, "output": 6446, "reasoning": 382, "cache_read": 44800, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулям pack / dem / validate по документации и смыслу полей."""
from __future__ import annotations

import json
import math

import numpy as np
import pytest
from affine import Affine

from geosite import dem, validate as V
from geosite.dem import DemGrid


def _grid(data, res=100.0, epsg=32630):
    n = data.shape[0]
    return DemGrid(data.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{epsg}", res)


def base_pack() -> dict:
    return {
        "schema": "site_pack/2",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "left_vs_right": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                   "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


# --- I-05: README — петля признаётся только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180°
# и площадью ≥ 0.05·gap²; каждое из двух геометрических условий обязательно ---
def test_i05_loop_turn_below_180_is_not_a_loop():
    # требование: поворот русла ≥ 180° обязателен для петли, даже если площадь и ratio достаточны
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 90.0, "area_k": 0.5, "site_inside": False}
    assert "I-05" in codes(pack)


def test_i05_loop_area_below_threshold_is_not_a_loop():
    # требование: площадь кольца ≥ 0.05·gap² обязательна, даже если поворот и ratio достаточны
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 270.0, "area_k": 0.01, "site_inside": False}
    assert "I-05" in codes(pack)


# --- I-05: оба геометрических условия провалены — нарушение; оба выполнены + ratio ≥ 3 — чисто ---
def test_i05_loop_both_conditions_failed_is_violation():
    # требование: провал поворота И площади вместе с ratio ≥ 3 — не петля
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 90.0, "area_k": 0.01, "site_inside": False}
    assert "I-05" in codes(pack)


def test_i05_loop_all_conditions_met_is_clean():
    # требование: ratio ≥ 3, поворот ≥ 180°, площадь ≥ 0.05·gap² — настоящая петля
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 270.0, "area_k": 0.5, "site_inside": True}
    assert "I-05" not in codes(pack)


# --- I-07b: причина «вне круга выборки» — граница замера, в warnings не попадает;
# остальные причины — попадают только у воды ближе 3 км ---
def test_i07b_reason_outside_sample_ring_not_in_warnings_even_if_near():
    # требование (docs/calc/invariants.md): «вне круга выборки» — не предупреждение
    pack = base_pack()
    w = pack["water"][0]
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 0.0
    w["same_mountain_reason"] = "вне круга выборки"
    assert "I-07" not in codes(pack)
    assert V.warnings(pack) == []


def test_i07b_far_water_with_reason_not_in_warnings():
    # требование: предупреждение I-07b пишется только у воды ближе 3 км
    pack = base_pack()
    w = pack["water"][0]
    w["nearest_m"] = 5000.0
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 120.0
    w["same_mountain_reason"] = "короткий кусок"
    assert V.warnings(pack) == []


# --- I-07a: у касательной (угол < 30°) при длине ≥ 500 м нарушения быть не должно ---
def test_i07a_tangent_course_is_warning_not_violation():
    # требование (invariants I-07b): длина ≥ 500 м, но угол < 30° → причина «касательная»
    pack = base_pack()
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["crossing_angle_deg"] = 10.0
    w["same_mountain_reason"] = "касательная"
    assert "I-07" not in codes(pack)


# --- I-07a: скрытая вода (hidden_share ≥ 0.8) вне проверки ---
def test_i07a_hidden_share_water_excluded():
    # требование: у подземного русла вход и выход могут падать в один сектор — не ошибка
    pack = base_pack()
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    w["hidden_share"] = 0.9
    assert "I-07" not in codes(pack)


# --- I-10: парная уверенность требуется и у enclosure врат (поле → другая пара) ---
def test_i10_enclosure_without_closure_confidence_is_violation():
    # требование: water_mouth.enclosure парен к water_mouth.closure_confidence
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "enclosure": 0.5}
    assert "I-10" in codes(pack)


# --- I-11: расхождение версии любого модуля (не только water) — нарушение ---
def test_i11_terrain_version_mismatch():
    # требование: версия в пакете сверяется с версией кода по каждому модулю
    pack = base_pack()
    pack["algo"]["terrain"] = "0.0.1"
    paths = [v["path"] for v in V.validate(pack) if v["code"] == "I-11"]
    assert "algo.terrain" in paths


# --- I-09: сравнение с DEM — только при расхождении больше 1 м ---
def test_i09_elevation_within_1m_of_dem_ok():
    # требование: допуск 1 м; 0.5 м расхождения — не нарушение
    pack = base_pack()
    assert V.validate(pack, dem_point=30.5) == []


# --- I-03: continuity духов вне [0,1] у новых имён тоже ловится ---
def test_i03_continuity_out_of_range_left():
    # требование: непрерывность охраны — доля, значения вне [0,1] невозможны
    pack = base_pack()
    pack["four_spirits"]["left"]["continuity"] = 1.5
    assert "I-03" in codes(pack)


# --- I-06: порог дубля 50 м; слияния с тем же партнёром дальше 50 м — не дубль ---
def test_i06_same_partner_far_apart_not_duplicate():
    # требование: дубль — тот же партнёр на почти той же дистанции (< 50 м)
    pack = base_pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 800.0, "mountain": "卯"},
    ]
    assert "I-06" not in codes(pack)


# --- I-04: одна упёртая сторона индекс не запрещает ---
def test_i04_one_capped_side_allows_closure_index():
    # требование: нарушение — только когда ОБЕ стороны упёрлись в предел
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "low",
                                       "width_capped": True, "capped_sides": 1, "width_m": 4000.0}
    assert "I-04" not in codes(pack)


# --- I-12: ноль ширины при флаге предела — нарушение и по width_m ---
def test_i12_zero_width_with_cap_flag():
    # требование: при упоре замера в предел нулевые значения недопустимы
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.5,
                                       "closure_confidence": "low",
                                       "width_capped": True, "capped_sides": 1, "width_m": 0.0}
    assert "I-12" in codes(pack)


# --- I-14: причина есть, уверенность не high, расхождение в допуске — чисто ---
def test_i14_reason_with_medium_confidence_within_tolerance_ok():
    # требование: причина нужна только при расхождении выше допуска
    pack = base_pack()
    pack["sectors"][0]["water_share"] = 0.20
    pack["sectors"][0]["water_share_osm"] = 0.20
    pack["sectors"][0]["water_share_wc"] = 0.20
    pack["sectors"][0]["water_share_confidence"] = "medium"
    pack["sectors"][0]["water_share_reason"] = "shadow"
    assert [v for v in V.validate(pack) if v["code"] in {"I-14", "I-15"}] == []


# --- dem.point_value: ближайшая ячейка, вне сетки — NaN, без интерполяции ---
def test_point_value_nearest_cell_not_interpolated():
    # требование (docs/calc/dem.md): выборка — ближайшая ячейка, не билинейная смесь
    data = np.zeros((10, 10))
    data[2, 3] = 77.0
    g = _grid(data)
    # центр ячейки (row=2, col=3): x = 3.5*100, y = 1000 - 2.5*100
    assert g.point_value(350.0, 750.0) == 77.0
    # та же ячейка, смещение в пределах полуячейки — значение не меняется
    assert g.point_value(310.0, 790.0) == 77.0
    # за пределами сетки — NaN, а не 0 и не значение крайнего столбца
    assert math.isnan(g.point_value(-1.0, 500.0))
    assert math.isnan(g.point_value(500.0, 1001.0))


# --- dem.smooth: сглаживание обязано убирать одиночный пик (крышу), сохраняя среднее ---
def test_smooth_removes_single_pixel_spike():
    # требование: фильтр сотен метров убирает крыши-«горы» из DSM
    data = np.full((21, 21), 100.0)
    data[10, 10] = 200.0
    g = _grid(data, res=30.0)
    s = dem.smooth(g, 300.0)
    assert s.data[10, 10] < 130.0
    # ровное поле сглаживание не меняет
    flat = dem.smooth(_grid(np.full((21, 21), 42.0), res=30.0), 300.0)
    assert flat.data[10, 10] == pytest.approx(42.0, abs=1e-3)


def test_smooth_keeps_nan_where_input_nan():
    # требование: отсутствие данных не превращается в высоту
    data = np.full((21, 21), 100.0)
    data[10, 10] = np.nan
    s = dem.smooth(_grid(data, res=30.0), 300.0)
    assert math.isnan(s.data[10, 10])


# --- dem.tiles_for_bbox: на границе тайлов нужны все перекрываемые тайлы ---
def test_tiles_for_bbox_covers_spanning_tiles():
    # требование: участок у меридиана тайла — мозаика из двух тайлов, без дыр
    tiles = dem.tiles_for_bbox(51.9, 52.1, -0.2, 0.2)
    assert (51, -1) in tiles and (51, 0) in tiles and (52, -1) in tiles and (52, 0) in tiles


# --- dem.load_dem: GEOSITE_DEM фиксирует источник — молчаливой подмены нет ---
def test_load_dem_pin_source_does_not_fall_back(monkeypatch):
    # требование (docs/calc/dem.md): GEOSITE_DEM=copernicus — только он, без подмены
    def broken(*a, **k):
        raise RuntimeError("503")
    monkeypatch.setattr(dem, "_load_copernicus", broken)
    monkeypatch.setattr(dem, "_load_srtm",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("не должен вызываться")))
    monkeypatch.setenv("GEOSITE_DEM", "copernicus")
    with pytest.raises(RuntimeError) as exc:
        dem.load_dem(51.5, -0.1, 1.0, epsg=32630, resolution_m=90.0)
    assert "copernicus" in str(exc.value)


# --- dem.load_dem_file: nodata из файла → NaN ---
def test_load_dem_file_marks_nodata(tmp_path):
    # требование: дыры DEM не читаются как высоты
    import rasterio
    from rasterio.transform import from_origin

    data = np.full((5, 5), 25.0, dtype="float32")
    data[2, 2] = -32768.0
    path = tmp_path / "dem.tif"
    with rasterio.open(path, "w", driver="GTiff", height=5, width=5, count=1, dtype="float32",
                       crs="EPSG:32630", transform=from_origin(0, 500, 100, 100), nodata=-32768.0) as dst:
        dst.write(data, 1)
    g = dem.load_dem_file(path)
    assert math.isnan(g.data[2, 2])
    assert g.data[0, 0] == 25.0


# --- dem.gradient: экспозиция — азимут СКАТА, уклон на склоне 45° при dz=dx ---
def test_gradient_aspect_is_downslope_azimuth_west():
    # требование: экспозиция показывает, куда смотрит склон
    data = np.zeros((21, 21))
    for i in range(21):           # высота растёт на восток (x) → склон смотрит на запад (270°)
        data[:, i] = i * 100.0
    g = _grid(data)
    slope, aspect = dem.gradient(g)
    assert slope[10, 10] == pytest.approx(45.0, abs=0.5)
    assert aspect[10, 10] == pytest.approx(270.0, abs=1.0)


# --- pack._prune: явные null-ответы сохраняются, пустые списки выбрасываются ---
def test_prune_keeps_null_answers_drops_empty():
    # требование (П1): null там, где null — ответ (tidal: null без догадок), не удаляется
    from geosite.pack import _prune
    out = _prune({"tidal": None, "notes": [], "name": "X", "nested": {"a": None, "b": 1}})
    assert out == {"tidal": None, "name": "X", "nested": {"b": 1}}


def test_dump_pack_water_one_object_per_line():
    # требование (docstring _dump_pack): вода — по объекту на строку, диффы осмысленны
    from geosite.pack import _dump_pack
    text = _dump_pack({"water": [{"id": "a"}, {"id": "b"}]})
    lines = [l for l in text.splitlines() if '"id"' in l]
    assert len(lines) == 2


def test_dump_pack_empty_water_is_empty_array():
    # требование: пакет без воды всё равно содержит "water": []
    from geosite.pack import _dump_pack
    payload = json.loads(_dump_pack({"water": [], "site": {"elev_m": 1.0}}))
    assert payload["water"] == []


# --- pack.trim_water: скрытая вода до 1 км, док до 2 км, река до 3 км ---
def test_trim_water_thresholds_by_kind():
    # требование: RIVER_KEEP 3000 / OTHER_KEEP 1000 / WATERBODY_KEEP 2000 (W7, E-018)
    from geosite.pack import trim_water

    class Item:
        def __init__(self, kind, nearest, confluences=None):
            self.kind, self.nearest_m, self.confluences = kind, nearest, confluences or []

    river_far = Item("river", 2500.0)
    river_too_far = Item("river", 3500.0)
    pond = Item("pond", 1500.0)
    dock = Item("dock", 1800.0)
    hidden = Item("culvert", 900.0)
    kept = trim_water([river_far, river_too_far, pond, dock, hidden])
    ids = [id(i) for i in kept]
    assert id(river_far) in ids and id(dock) in ids and id(hidden) in ids
    assert id(river_too_far) not in ids and id(pond) not in ids


def test_trim_water_keeps_line_with_confluences():
    # требование: «все слияния» — объект с слияниями остаётся, даже далёкий
    from geosite.pack import trim_water

    class Item:
        kind, nearest_m = "river", 9000.0
        confluences = [{"with": "x", "dist_m": 10.0}]

    assert len(trim_water([Item()])) == 1


# --- pack._strip_area_fields: у водоёма нет речных полей, но имя и дистанция остаются ---
def test_strip_area_fields_drops_river_only_fields():
    # требование (E-018): контур водоёма не несёт in_mountain/flow/петли, но остаётся читаемым
    from geosite.pack import _strip_area_fields
    props = {"geom": "area", "name": "Basin", "kind": "dock", "nearest_m": 100.0,
             "in_mountain": "坤", "flow_chosen": "x", "loop": {"ratio": 4.0}, "confluences": []}
    out = _strip_area_fields(props)
    assert out["name"] == "Basin" and out["nearest_m"] == 100.0 and out["kind"] == "dock"
    for gone in ("in_mountain", "flow_chosen", "loop", "confluences"):
        assert gone not in out


def test_strip_area_fields_leaves_line_untouched():
    # требование: речные поля у линии русла сохраняются
    from geosite.pack import _strip_area_fields
    props = {"geom": "line", "in_mountain": "坤", "flow_chosen": "x"}
    assert _strip_area_fields(props) == props


# --- pack.ALGO: версии только из констант модулей, pack-версия согласована ---
def test_algo_versions_are_strings_and_consistent():
    # требование (I-11, P0): единственный источник версий — константы модулей
    from geosite import pack as pack_mod
    assert all(isinstance(v, str) and v for v in pack_mod.ALGO.values())
    assert pack_mod.ALGO["pack"] == pack_mod.ALGO_VERSION
    assert set(pack_mod.ALGO) == set(V.CODE_VERSIONS) | {"pack"}


# --- validate.apply_to_pack: valid True на объяснимом пакете, warnings не дублируются ---
def test_apply_to_pack_clean_and_no_duplicate_warnings():
    # требование: результат проверки пишется в quality, повторы предупреждений исключены
    pack = base_pack()
    w = pack["water"][0]
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 120.0
    w["same_mountain_reason"] = "короткий кусок"
    pack["quality"]["warnings"] = ["I-07b: osm-A-river — вход и выход в одной горе (короткий кусок)"]
    V.apply_to_pack(pack, V.validate(pack))
    assert pack["quality"]["valid"] is True
    assert pack["quality"]["warnings"].count(
        "I-07b: osm-A-river — вход и выход в одной горе (короткий кусок)") == 1


# --- validate: NaN-высоты не считаются высотами и не дают I-09 ---
def test_i09_nan_elevation_ignored():
    # требование: «нет данных» — не высота вне диапазона
    pack = base_pack()
    pack["sectors"][0]["rings"][0]["max_rel_elev_m"] = float("nan")
    assert "I-09" not in codes(pack)


# --- validate: гора входа/выхода воды проверяется по списку гор ---
def test_i01_bad_water_mountain():
    # требование: азимуты воды — тоже горы 24-горного круга
    pack = base_pack()
    pack["water"][0]["out_mountain"] = "ZZ"
    assert "I-01" in codes(pack)


# --- validate: closure_index вне [0,1] — I-03 ---
def test_i03_closure_index_out_of_range():
    # требование: индекс сомкнутости — доля по определению
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 1.4,
                                       "closure_confidence": "low"}
    assert "I-03" in codes(pack)
>>>

<<<FILE bugs.json
{
  "test_i05_loop_turn_below_180_is_not_a_loop": "validate.py, инвариант I-05: проверка проваливает петлю только когда НЕ выполняются ОБА геометрических условия одновременно (turn_deg < 180 И area_k < 0.05). README обещает: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб», т.е. петля требует выполнения КАЖДОГО условия — поворота ≥ 180° и площади ≥ 0.05·gap². В коде петля с поворотом 90°, но достаточной площадью кольца (area_k = 0.5 ≥ 0.05) и ratio ≥ 3 проходит проверку как петля, хотя по README это изгиб. Нарушение должно ставиться при провале любого из условий (turn_deg < 180 ИЛИ area_k < 0.05) при ratio ≥ 3.",
  "test_i05_loop_area_below_threshold_is_not_a_loop": "Тот же дефект I-05: петля с площадью кольца меньше 0.05·gap² (area_k = 0.01), но с достаточным поворотом (270°) и ratio ≥ 3 не даёт нарушения — условие площади в коде проверяется только в паре с провалом поворота, а README требует оба условия независимо."
}
>>>
