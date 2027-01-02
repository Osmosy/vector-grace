<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 39281, "completion_tokens": 11315, "total_tokens": 50596, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01154965, "allowance": 0.01154965, "tokens": {"input": 39281, "output": 11315, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулям pack / dem / validate по документации.

Требования сформулированы из README, docs/calc/dem.md, docs/calc/invariants.md
и смысла полей, видимых пользователю. Каждый тест начинается с требования.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from affine import Affine

from geosite import validate as V
from geosite.dem import DemGrid


def _grid(n: int = 3, res: float = 100.0, value: float = 7.0) -> DemGrid:
    data = np.full((n, n), value, dtype="float32")
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def base_pack() -> dict:
    """Минимальный согласованный пакет (как в tests/test_validate.py)."""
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
        "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "left_vs_right": 1.0},
        "water": [],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


# --- dem.point_value ---

def test_point_value_outside_grid_is_nan():
    """docs/calc/dem.md: point_value — выборка из сетки; у точки вне сетки ячейки нет,
    значение обязано быть NaN, а не ячейка с края (иначе высота участка берётся с чужого места).
    """
    g = _grid(n=3, res=100.0, value=7.0)
    # точка на пол-ячейки севернее верхней границы
    assert math.isnan(g.point_value(50.0, 350.0))
    # точка на пол-ячейки западнее левой границы
    assert math.isnan(g.point_value(-50.0, 150.0))


def test_point_value_inside_grid_picks_containing_cell():
    """docs/calc/dem.md: point_value — ближайшая ячейка (содержащая точку), не интерполяция:
    внутри сетки значение берётся из той ячейки, куда попала точка.
    """
    g = _grid(n=3, res=100.0)
    g.data[1, 2] = 42.0
    # ячейка row=1, col=2 покрывает x ∈ [200,300), y ∈ (100,200]
    assert g.point_value(250.0, 150.0) == 42.0


# --- dem.read_hgt ---

def test_read_hgt_keeps_real_negative_heights():
    """docs/calc/dem.md: -32768 = «нет данных»; настоящие отрицательные высоты
    (впадины ниже уровня моря) — данные, их превращать в NaN нельзя.
    """
    import gzip

    data = np.array([[10, -30, 5, -32768],
                     [-32768, -120, -32767, 40],
                     [11, 21, 31, 41],
                     [12, 22, 32, 42]], dtype=">i2")
    path = None
    import tempfile

    from geosite import dem

    with tempfile.TemporaryDirectory() as tmp:
        path = dem.Path(tmp) / "N00E000.hgt.gz"
        with gzip.open(path, "wb") as fh:
            fh.write(data.tobytes())
        grid, _ = dem.read_hgt(path)
    assert grid[0, 1] == -30.0
    assert grid[1, 1] == -120.0
    assert np.isnan(grid[0, 3]) and np.isnan(grid[1, 0])
    assert np.isnan(grid[1, 2])          # -32767 — тоже метка отсутствия данных


# --- dem.smooth ---

def test_smooth_removes_roof_spike_but_keeps_landform():
    """README «Ловушки»: сглаживание обязательно — крыша не должна становиться «горой»,
    но макроформа (холм) после фильтра 300 м обязана остаться.
    """
    n, res = 101, 30.0
    data = np.zeros((n, n), dtype="float32")
    # холм радиусом ~600 м в центре
    ys, xs = np.mgrid[0:n, 0:n]
    cy = cx = n // 2
    dist = np.hypot((ys - cy) * res, (xs - cx) * res)
    data[dist < 600] = 40.0
    # одиночная «крыша» 30 м в одной ячейке в 2 км от центра
    data[cy, cx + 66] = 30.0
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    from geosite import dem

    s = dem.smooth(g, 300.0)
    # крыша размазана: в её ячейке не осталось 30 м над фоном
    assert s.data[cy, cx + 66] < 10.0
    # холм виден: центр выше 15 м
    assert s.data[cy, cx] > 15.0


# --- dem.gradient ---

def test_gradient_nan_cells_do_not_poison_interior():
    """dem.DemGrid.data: NaN там, где нет данных; уклон/экспозиция внутри сетки
    обязаны считаться, даже если край сетки пуст (круг радиуса режет края в NaN).
    """
    from geosite import dem

    g = _grid(n=21, res=100.0, value=100.0)
    g.data[0, :] = np.nan          # пустой северный край
    g.data[:, 0] = np.nan          # пустой западный край
    slope, aspect = dem.gradient(g)
    mid = (10, 10)
    assert math.isfinite(float(slope[mid]))
    assert math.isfinite(float(aspect[mid]))


# --- validate: вода ---

def test_i07_partly_hidden_visible_river_is_still_checked():
    """docs/calc/invariants.md I-07: из проверки исключена только скрытая вода
    (`visible: false` или `hidden_share ≥ 0.8`). Река с hidden_share 0.1 видима,
    и вход/выход в одной горе у неё — нарушение, а не молчаливый пропуск.
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-mixed-river", "name": "Mixed", "kind": "river", "nearest_m": 500.0,
        "in_mountain": "坤", "out_mountain": "坤", "geom": "line", "visible": True,
        "hidden_share": 0.1, "length_2km_m": 800.0, "crossing_angle_deg": 90.0,
        "loop": None, "confluences": [],
    }]
    found = codes(pack)
    assert "I-07" in found, found


def test_i05_loop_with_turn_and_area_but_small_ratio_is_violation():
    """README: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью ≥ 0.05·gap².
    Поворот и площадь есть, отношение мало — это не петля (нарушение I-05).
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-bend", "name": "B", "kind": "river", "nearest_m": 400.0,
        "loop": {"gap_m": 1000.0, "along_m": 2500.0, "ratio": 2.5,
                 "turn_deg": 220.0, "area_k": 0.2, "site_position": "inside"},
        "confluences": [],
    }]
    assert "I-05" in codes(pack)


def test_i05_loop_without_turn_deg_cannot_pass_silently():
    """README: петля требует и отношения, и поворота ≥ 180°, и площади. Если в записи петли
    нет поворота вовсе, критерий не проверен — запись не может считаться петлёй без нарушения.
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-loop", "name": "L", "kind": "river", "nearest_m": 400.0,
        "loop": {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                 "area_k": 0.3, "site_position": "inside"},
        "confluences": [],
    }]
    assert "I-05" in codes(pack)


def test_i04_closure_null_when_both_sides_capped_is_ok():
    """README (водные врата): при упоре замера в предел — width_capped и null с причиной
    flat_valley. Такой пакет не должен давать ни I-04, ни I-12.
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-flat", "name": "F", "kind": "river", "nearest_m": 500.0,
        "water_mouth": {"mountain": "乙", "closure_index": None, "closure_reason": "flat_valley",
                        "closure_confidence": "low", "width_capped": True, "capped_sides": 2},
        "confluences": [],
    }]
    found = codes(pack)
    assert "I-04" not in found and "I-12" not in found, found


def test_i10_enclosure_requires_confidence_pair():
    """docs/calc/invariants.md I-10: water_mouth.enclosure несёт парную
    water_mouth.closure_confidence; без неё — нарушение I-10.
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-x", "name": "X", "kind": "river", "nearest_m": 500.0,
        "water_mouth": {"mountain": "乙", "enclosure": 0.4, "width_m": 900.0},
        "confluences": [],
    }]
    assert "I-10" in codes(pack)


def test_i07b_reason_written_but_no_warning_when_far():
    """docs/calc/invariants.md I-07b: предупреждение о совпадении гор — только для воды
    ближе 3 км; далёкая вода с причиной не заполняет quality.warnings.
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-far", "name": "Far", "kind": "river", "nearest_m": 2500.0,
        "in_mountain": "坤", "out_mountain": "坤", "geom": "line", "visible": True,
        "length_2km_m": 120.0, "crossing_angle_deg": 90.0,
        "same_mountain_reason": "короткий кусок", "confluences": [],
    }]
    assert V.warnings(pack) == []


# --- validate: качества пакета ---

def test_apply_to_pack_adds_i07b_warnings_to_quality():
    """docs/calc/invariants.md I-07b: причина совпадения гор видна читателю пакета —
    строкой в quality.warnings, а не только в объекте воды.
    """
    pack = base_pack()
    pack["water"] = [{
        "id": "osm-s", "name": "S", "kind": "stream", "nearest_m": 400.0,
        "in_mountain": "坤", "out_mountain": "坤", "geom": "line", "visible": True,
        "length_2km_m": 120.0, "crossing_angle_deg": 90.0,
        "same_mountain_reason": "короткий кусок", "confluences": [],
    }]
    V.apply_to_pack(pack, [])
    assert any("osm-s" in w and "короткий кусок" in w for w in pack["quality"]["warnings"])


def test_i03_continuity_out_of_range_flagged_for_all_spirit_keys():
    """README «Четыре духа»: непрерывность охраны — доля; вне [0,1] это I-03,
    включая нейтральные имена back/front/left/right пакета 2.0.0.
    """
    for key in ("back", "front", "left", "right"):
        pack = base_pack()
        pack["four_spirits"][key]["continuity"] = 1.5
        assert "I-03" in codes(pack), key


def test_i02_uses_radius_argument_not_hardcoded():
    """validate.validate(radius_m=…): граница выборки задаётся вызывающим кодом
    (выборка воды — 8 км), а не жёстким числом внутри валидатора.
    """
    pack = base_pack()
    pack["water"] = [{"id": "osm-r", "name": "R", "kind": "river", "nearest_m": 12_000.0,
                      "confluences": []}]
    assert "I-02" not in codes(pack, radius_m=20_000.0)
    assert "I-02" in codes(pack, radius_m=8_000.0)


# --- validate_file ---

def test_validate_file_reads_json_from_disk(tmp_path):
    """validate.validate_file — тот же прогон инвариантов, но по файлу пакета."""
    pack = base_pack()
    pack["site"]["elev_m"] = 12_000.0
    path = tmp_path / "site_pack.json"
    path.write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
    found = [v["code"] for v in V.validate_file(path)]
    assert "I-09" in found


# --- pack: сборка пакета ---

def test_prune_keeps_explicit_null_answers():
    """pack._prune (П1): null — это ответ там, где он в KEEP_NULL (tidal, dem_reason,
    water_share…), и такие поля обязаны остаться в пакете, а не исчезнуть.
    """
    from geosite.pack import _prune

    out = _prune({"tidal": None, "dem_reason": None, "water_share": None,
                  "name": "Темза", "bend": None, "empty_list": [], "empty_dict": {}})
    assert out["tidal"] is None and out["dem_reason"] is None and out["water_share"] is None
    assert "bend" not in out and "empty_list" not in out and "empty_dict" not in out
    assert out["name"] == "Темза"


def test_trim_water_keeps_rivers_within_3km_and_confluence_carriers():
    """pack.trim_water: реки до 3 км попадают в пакет; объект с слияниями остаётся,
    даже если сам дальше порогов (README: слияния собираются по всем кускам реки).
    """
    from geosite.pack import trim_water
    from geosite.water_pack import to_objects
    from geosite.water import WaterMetrics

    def metric(uid, nearest, **kw):
        return WaterMetrics(id=uid, name=uid, kind="river", order=None, nearest_m=nearest,
                            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
                            curvature_radius_m=None, straight_at_site=None, confluences=[],
                            water_mouth=None, outflow_visible=None, flow_osm_dir=None,
                            flow_dem_dir=None, flow_chosen=None, flow_rule=None,
                            flow_confidence=None, flow_agree=None, flow_ways_share=None,
                            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
                            tidal=None, tidal_source=None, source="osm", loop=None,
                            between_branches=False, crossings_2km=None,
                            crossing_angle_deg=None, **kw)

    near_river = metric("osm-near", 2500.0)
    far_with_confluence = metric("osm-far", 5000.0,
                                 confluences=[{"with": "osm-near", "dist_m": 4000.0,
                                               "mountain": "卯", "kind": "confluence"}])
    far_plain = metric("osm-plain", 5000.0)
    kept_ids = [o.id for o in trim_water(to_objects([near_river, far_with_confluence, far_plain]))]
    assert "osm-near" in kept_ids
    assert "osm-far" in kept_ids          # слияния не теряются
    assert "osm-plain" not in kept_ids    # далёкая вода без слияний — мимо пакета


def test_dump_pack_one_water_object_per_line():
    """pack._dump_pack: вода — по объекту на строку, чтобы дифф оставался осмысленным."""
    from geosite.pack import _dump_pack

    payload = {"schema": "site_pack/2", "water": [{"id": "a"}, {"id": "b"}]}
    text = _dump_pack(payload)
    lines = [ln for ln in text.splitlines() if ln.strip().startswith('{"id"')]
    assert len(lines) == 2
    assert '"__WATER_PLACEHOLDER__"' not in text


def test_water_summary_counts_all_objects_and_directions():
    """pack.water_summary: total — по всем измеренным объектам, kept — по вошедшим в пакет,
    by_in_mountain — счёт по горе входа.
    """
    from geosite.pack import trim_water, water_summary
    from geosite.water_pack import to_objects
    from geosite.water import WaterMetrics

    def metric(uid, nearest, mountain=None):
        return WaterMetrics(id=uid, name=uid, kind="river", order=None, nearest_m=nearest,
                            in_mountain=mountain, out_mountain=None, bend=None, bend_kind=None,
                            curvature_radius_m=None, straight_at_site=None, confluences=[],
                            water_mouth=None, outflow_visible=None, flow_osm_dir=None,
                            flow_dem_dir=None, flow_chosen=None, flow_rule=None,
                            flow_confidence=None, flow_agree=None, flow_ways_share=None,
                            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
                            tidal=None, tidal_source=None, source="osm", loop=None,
                            between_branches=False, crossings_2km=None, crossing_angle_deg=None)

    objs = [metric("a", 500.0, "坤"), metric("b", 700.0, "坤"), metric("c", 9000.0, "乾")]
    kept = trim_water(to_objects(objs))
    summary = water_summary(to_objects(objs), kept)
    assert summary["total"] == 3
    assert summary["kept"] == 2
    assert summary["by_in_mountain"] == {"坤": 2, "乾": 1}


def test_strip_area_fields_removes_river_only_fields():
    """pack (E-018): у контура водоёма речных полей нет по смыслу — они отсутствуют,
    а не null; данные водоёма (name, kind, nearest_m) остаются.
    """
    from geosite.pack import _strip_area_fields

    props = {"geom": "area", "name": "Basin", "kind": "dock", "nearest_m": 300.0,
             "in_mountain": "坤", "tidal": True, "confluences": [], "water_mouth": {}}
    out = _strip_area_fields(props)
    assert out["name"] == "Basin" and out["nearest_m"] == 300.0
    for dropped in ("in_mountain", "tidal", "confluences", "water_mouth"):
        assert dropped not in out, dropped


def test_strip_area_fields_leaves_lines_untouched():
    """pack._strip_area_fields: чистка — только для площадных объектов; у русла поля остаются."""
    from geosite.pack import _strip_area_fields

    props = {"geom": "line", "name": "R", "in_mountain": "坤", "tidal": True}
    out = _strip_area_fields(props)
    assert out == props


def test_files_block_carries_landcover_source_when_layer_read():
    """pack._files_block: источник покрова попадает в files только если слой считан;
    без слоя — никаких выдуманных записей о WorldCover."""
    from geosite.pack import _files_block

    empty = _files_block(None, {}, None)
    assert "land_cover" not in empty and empty["water_geojson"] is None
    cover = _files_block("water.geojson", {"water.geojson": "ab" * 32},
                         {"resolution_m": 10.0, "tile": "T30", "cached": True})
    assert cover["land_cover"]["resolution_m"] == 10.0
    assert cover["sha256"]["water.geojson"] == "ab" * 32


def test_attribution_adds_worldcover_only_with_layer():
    """README «Атрибуция»: строки атрибуции пишутся в каждый пакет; WorldCover —
    только когда слой покрова действительно считан."""
    from geosite.pack import _attribution

    base = _attribution(None)
    assert any("OpenStreetMap" in a for a in base)
    assert any("Copernicus" in a for a in base)
    assert not any("WorldCover" in a for a in base)
    with_cover = _attribution({"resolution_m": 10.0})
    assert any("WorldCover" in a for a in with_cover)
    assert len(with_cover) == len(base) + 1


def test_algo_block_lists_every_module_and_uses_constants():
    """docs/calc/invariants.md I-11: у каждого модуля, чьи числа в пакете, версия записана;
    ALGO собирается из констант модулей, без ручных строк."""
    from geosite import calibrate, climate, geocode, landcover, pack as pack_mod
    from geosite import sun, terrain, water

    for module in ("water", "terrain", "geocode", "climate", "sun", "landcover", "calibrate", "pack"):
        assert module in pack_mod.ALGO, module
    assert pack_mod.ALGO["water"] == water.ALGO_VERSION
    assert pack_mod.ALGO["terrain"] == terrain.ALGO_VERSION
    assert pack_mod.ALGO["pack"] == pack_mod.ALGO_VERSION
    assert pack_mod.ALGO["calibrate"] == calibrate.ALGO_VERSION


def test_pack_schema_file_name_follows_schema_id(tmp_path):
    """README: `geosite schema > schema/site_pack-2.json`; имя файла схемы следует за SCHEMA_ID."""
    from geosite.models import SCHEMA_ID
    from geosite.pack import schema_text

    expected = SCHEMA_ID.replace("/", "-") + ".json"
    assert expected == "site_pack-2.json"
    text = schema_text()
    assert json.loads(text)["properties"]["schema"]["default"] == SCHEMA_ID


# --- dem: источник и ошибки ---

def test_load_dem_invalid_source_name_falls_back_to_order(monkeypatch):
    """docs/calc/dem.md: GEOSITE_DEM фиксирует источник руками; допустимые значения —
    copernicus|srtm|auto. Опечатка не должна молча давать основной источник как «фиксированный»:
    порядок перебора остаётся прежним, и падение первого даёт запасной.
    """
    from geosite import dem

    calls = []

    def fake_copernicus(*a, **k):
        calls.append("copernicus")
        raise RuntimeError("503")

    def fake_srtm(*a, **k):
        calls.append("srtm")
        return _grid(value=0.0)

    monkeypatch.setattr(dem, "_load_copernicus", fake_copernicus)
    monkeypatch.setattr(dem, "_load_srtm", fake_srtm)
    monkeypatch.setenv("GEOSITE_DEM", "copernicus ")   # опечатка пользователя
    grid = dem.load_dem(51.5, -0.1, 1.0, epsg=32630, resolution_m=90.0)
    assert calls == ["copernicus", "srtm"]
    assert grid.source == "srtm"


def test_load_dem_fixed_source_does_not_silently_fall_back(monkeypatch):
    """docs/calc/dem.md: `GEOSITE_DEM=srtm` — «только запасной», без подмены: если
    источник зафиксирован и недоступен, команда падает, а не тихо берёт Copernicus."""
    from geosite import dem

    def broken(*a, **k):
        raise RuntimeError("нет кеша")

    monkeypatch.setattr(dem, "_load_srtm", broken)
    monkeypatch.setattr(dem, "_load_copernicus",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("не должен вызываться")))
    monkeypatch.setenv("GEOSITE_DEM", "srtm")
    with pytest.raises(RuntimeError) as exc:
        dem.load_dem(51.5, -0.1, 1.0, epsg=32630, resolution_m=90.0)
    assert "srtm" in str(exc.value)


def test_load_dem_error_lists_reason_per_source(monkeypatch):
    """docs/calc/dem.md: если не осталось ни одного источника — падение с перечнем причин
    по каждому источнику, а не «нет данных»."""
    from geosite import dem

    monkeypatch.setattr(dem, "_load_copernicus", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("тайла нет в кеше")))
    monkeypatch.setattr(dem, "_load_srtm", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("нет сети")))
    monkeypatch.setenv("GEOSITE_DEM", "auto")
    with pytest.raises(RuntimeError) as exc:
        dem.load_dem(51.5, -0.1, 1.0, epsg=32630, resolution_m=90.0)
    message = str(exc.value)
    assert "copernicus" in message and "тайла нет в кеше" in message
    assert "srtm" in message and "нет сети" in message


# --- dem: сетка ---

def test_dem_grid_carries_source_metadata():
    """docs/calc/dem.md: источник пишется в DemGrid.source и в пакет — молчаливой подмены
    DSM → DTM нет; у сетки есть source, label и attribution."""
    g = _grid()
    assert g.source in {"copernicus", "srtm"}
    assert isinstance(g.label, str) and g.label
    assert isinstance(g.attribution, str) and g.attribution


def test_cell_area_matches_resolution():
    """DemGrid.cell_area_m2: площадь ячейки — произведение разрешения по осям."""
    g = _grid(n=3, res=50.0)
    assert g.cell_area_m2() == pytest.approx(2500.0)


def test_tiles_for_bbox_covers_boundary_degree():
    """dem.tiles_for_bbox: рамка, ровно попадающая в градус (lat_max = 52.0),
    включает тайл этого градуса — иначе у границы остаётся полоса без рельефа."""
    from geosite import dem

    tiles = dem.tiles_for_bbox(51.0, 52.0, -1.0, 0.0)
    assert (51, -1) in tiles and (51, 0) in tiles


def test_bbox_for_radius_is_symmetric_and_grows_with_cos():
    """dem.bbox_for_radius: рамка симметрична вокруг точки; по долготе шире на юге,
    чем на севере (косинус широты), иначе круг на юге обрезан."""
    from geosite import dem

    lat_min, lat_max, lon_min, lon_max = dem.bbox_for_radius(60.0, 30.0, 10.0)
    assert lat_max - 60.0 == pytest.approx(60.0 - lat_min, abs=1e-9)
    assert lon_max - 30.0 == pytest.approx(30.0 - lon_min, abs=1e-9)
    north = dem.bbox_for_radius(80.0, 30.0, 10.0)
    assert (north[3] - north[2]) > (lon_max - lon_min)
>>>
<<<FILE bugs.json
{
  "test_point_value_outside_grid_is_nan": "dem.DemGrid.point_value: int(row)/int(col) усекает, а не отбрасывает вне сетки — точка на пол-ячейки за северной или западной границей (row/col в (-1,0)) даёт высоту крайней ячейки вместо NaN, а требование docs/calc/dem.md — выборка из сетки, у точки вне сетки значения нет",
  "test_i07_partly_hidden_visible_river_is_still_checked": "validate.validate (I-07a): условие исключения `not water.get(\"hidden_share\")` выключает проверку при любом ненулевом hidden_share, а docs/calc/invariants.md исключает только скрытую воду — visible: true и hidden_share < 0.8 (например 0.1) должна проверяться на совпадение гор входа и выхода",
  "test_i05_loop_without_turn_deg_cannot_pass_silently": "validate.validate (I-05): проверка поворота ≥180° и площади ≥0.05·gap² выполняется только при turn_deg is not None; у записи петли без turn_deg критерий README («петля — только при ratio ≥ 3 вместе с этими двумя условиями») не проверяется вовсе, и такая петля проходит валидацию молча",
  "test_read_hgt_keeps_real_negative_heights": "dem.read_hgt: порог `data <= -32000` затирает легитимные отрицательные высоты (ниже -32000 нет метки отсутствия данных в HGT; void — только -32768), а требование — NaN только там, где «нет данных»"
}
>>>
```
