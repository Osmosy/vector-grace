<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 11198, "completion_tokens": 11340, "total_tokens": 22538, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0073497, "allowance": 0.0073497, "tokens": {"input": 11198, "output": 11340, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модулей validate и water_pack по документации.

Требования берутся из README.md, docs/calc/water_mouth.md и докстрингов.
Тесты офлайн, независимы друг от друга.
"""

from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine

from geosite import validate as V
from geosite.dem import DemGrid
from geosite.water_pack import sector_water_share, to_objects, water_mask

EPSG = 32630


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
        "water": [],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def small_grid() -> DemGrid:
    n, res = 101, 100.0
    return DemGrid(np.zeros((n, n), dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EPSG}", res)


def fake_metric(**overrides) -> SimpleNamespace:
    base = dict(
        id="osm-X", name="X", kind="river", order=None,
        in_mountain="坤", out_mountain="辰", nearest_m=500.0,
        bend="outer", straight_at_site=False, tidal=None,
        confluences=[], water_mouth=None, outflow_visible=None,
        curvature_radius_m=None, loop=None, between_branches=None,
        flow_ways_share=None, crossings_2km=0, crossing_angle_deg=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        source="osm",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


# ---------- validate: validate не чинит данные ----------

def test_validate_does_not_mutate_pack():
    """Требование (validate.py, докстринг модуля): проверки не чинят данные,
    а называют нарушение кодом — входной пакет не изменяется."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": -5.0})
    before = copy.deepcopy(pack)
    V.validate(pack)
    assert pack == before


def test_apply_to_pack_marks_valid_pack_valid():
    """Требование: pack пишет результат в quality.valid — годный пакет получает valid=True
    и пустой список violations."""
    pack = base_pack()
    violations = V.validate(pack)
    assert violations == []
    V.apply_to_pack(pack, violations)
    assert pack["quality"]["valid"] is True
    assert pack["quality"]["violations"] == []


def test_i10_flow_conflict_warning_is_accepted():
    """Требование (README): при расхождении направления пишется предупреждение
    `flow_conflict` — оно должно гасить I-10 для низкой уверенности."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": 500.0,
                          "flow_chosen": "downstream_toward_end", "flow_rule": 2,
                          "flow_confidence": "low"})
    pack["quality"]["warnings"] = ["flow_conflict: OSM и DEM расходятся"]
    assert "I-10" not in {v["code"] for v in V.validate(pack)}


def test_i04_closure_null_with_both_sides_capped_is_ok():
    """Требование (water_mouth.md, п.6): при capped_sides == 2 closure_index = null —
    это корректный пакет, а не нарушение."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": 500.0,
                          "water_mouth": {"mountain": "乙", "closure_index": None,
                                          "width_capped": True, "capped_sides": 2,
                                          "width_m": 6000.0}})
    assert "I-04" not in {v["code"] for v in V.validate(pack)}


def test_i03_closure_index_one_is_violation():
    """Требование (water_mouth.md, п.5): closure_index живёт в [0, 1) — значение 1.0
    недостижимо по формуле и должно быть нарушением диапазона."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": 500.0,
                          "water_mouth": {"mountain": "乙", "closure_index": 1.0,
                                          "width_capped": False, "capped_sides": 0}})
    assert "I-03" in {v["code"] for v in V.validate(pack)}


def test_i11_terrain_only_pack_does_not_demand_water_algo():
    """Требование (README): версии алгоритмов записываются для посчитанных модулей;
    пакет без воды (этап 2) не должен требовать версии water."""
    pack = base_pack()
    pack["algo"] = {"terrain": "2.0.0"}
    found = {v["code"] for v in V.validate(pack)}
    assert "I-11" not in found or all("algo.water" not in v["path"] for v in V.validate(pack))


def test_validate_file_reads_json(tmp_path):
    """Требование: geosite validate работает по файлу пакета (CLI падает с кодом 1),
    значит validate_file читает JSON с диска."""
    p = tmp_path / "pack.json"
    p.write_text(json.dumps(base_pack()), encoding="utf-8")
    assert V.validate_file(p) == []


# ---------- water_mask: растр воды ----------

def test_water_mask_empty_features_gives_zero_mask():
    """Требование (докстринг): растр воды по сетке рельефа; без объектов — пустая маска
    той же формы, что сетка."""
    g = small_grid()
    mask = water_mask([], epsg=EPSG, site_xy=np.array([5000.0, 5000.0]), grid=g)
    assert mask.shape == g.data.shape
    assert not mask.any()


def test_water_mask_thin_line_is_visible_after_dilation():
    """Требование (докстринг): линии расширяются на radius_px — тонкая линия водотока
    должна давать пиксели маски, иначе река не видна вовсе."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    # линия ~500 м на восток
    x1, y1 = tr.transform(-0.0934, 51.5138)
    feats = [SimpleNamespace(coords=[(-0.0984, 51.5138), (-0.0934, 51.5138)])]
    res = 90.0
    g = DemGrid(np.zeros((200, 200), dtype="float32"),
                Affine(res, 0, x0 - 5000, 0, -res, y0 + 5000), f"EPSG:{EPSG}", res)
    mask = water_mask(feats, epsg=EPSG, site_xy=np.array([x0, y0]), grid=g)
    assert mask.any(), "линия водотока не попала в маску"


def test_water_mask_invalid_bowtie_polygon_still_rasterized():
    """Требование (докстринг): невалидные полигоны OSM чинятся buffer(0), а не молча
    пропускаются — самопересекающийся контур должен дать пиксели."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    # «бабочка»: замкнутый самопересекающийся контур ~200 м
    d = 0.002
    bowtie = [(-0.0984, 51.5138), (-0.0984 + d, 51.5138 + d),
              (-0.0984 + d, 51.5138), (-0.0984, 51.5138 + d),
              (-0.0984, 51.5138)]
    feats = [SimpleNamespace(coords=bowtie)]
    res = 90.0
    g = DemGrid(np.zeros((200, 200), dtype="float32"),
                Affine(res, 0, x0 - 5000, 0, -res, y0 + 5000), f"EPSG:{EPSG}", res)
    mask = water_mask(feats, epsg=EPSG, site_xy=np.array([x0, y0]), grid=g)
    assert mask.any(), "невалидный полигон молча пропущен"


# ---------- sector_water_share ----------

def test_sector_water_share_full_and_empty():
    """Требование (докстринг): доля пикселей воды в секторе — сплошная вода в кольце
    даёт 1.0, отсутствие воды — 0.0."""
    from geosite import terrain
    g = small_grid()
    frame = terrain.polar_frame(g, 5000, 5000)
    ring = (frame.dist >= 500) & (frame.dist < 2000) & frame.valid
    full = np.ones(g.data.shape, dtype=bool)
    shares = sector_water_share(full, frame, ring_km=(0.5, 2.0))
    assert len(shares) == 24
    for name, v in shares.items():
        assert v == pytest.approx(1.0), name
    empty = sector_water_share(np.zeros(g.data.shape, dtype=bool), frame, ring_km=(0.5, 2.0))
    assert all(v == 0.0 for v in empty.values())


def test_sector_water_share_respects_sector_boundaries_and_wrap():
    """Требование (README): гора 子 центрирована на севере (352.5…7.5°) — вода
    на азимуте ~5° попадает в 子 и ни в какой другой сектор; кольцо учитывается."""
    from geosite import terrain
    g = small_grid()
    frame = terrain.polar_frame(g, 5000, 5000)
    ring = (frame.dist >= 500) & (frame.dist < 2000) & frame.valid
    in_ring_north = ring & (frame.bearing >= 2.0) & (frame.bearing <= 6.0)
    assert in_ring_north.any(), "тестовые предпосылки не выполнены"
    mask = np.zeros(g.data.shape, dtype=bool)
    mask[in_ring_north] = True
    shares = sector_water_share(mask, frame, ring_km=(0.5, 2.0))
    assert shares["子"] == pytest.approx(1.0)
    others = {k: v for k, v in shares.items() if k != "子"}
    assert all(v == 0.0 for v in others.values()), "вода протекла в чужие сектора"


# ---------- to_objects: сборка WaterObject ----------

def test_to_objects_preserves_culvert_kind():
    """Требование (README): скрытая вода → kind: culvert (засыпанные реки вроде Флита);
    пересборка не должна терять этот признак."""
    objs = to_objects([fake_metric(kind="culvert")])
    assert objs[0].kind == "culvert"


def test_to_objects_does_not_invent_lake_for_unknown_kind():
    """Требование (README): модуль только измеряет, «без догадок» — неизвестный тип
    водотока не имеет права молча превращаться в «lake»."""
    objs = to_objects([fake_metric(kind="ditch")])
    assert objs[0].kind == "ditch"


def test_to_objects_keeps_water_mouth_cap_flags():
    """Требование (README + water_mouth.md): у водных врат пишутся width_capped и причина;
    сборка WaterObject обязана пронести эти поля, иначе инварианты I-04/I-12
    на реальных пакетах непроверяемы."""
    m = fake_metric(water_mouth={"mountain": "乙", "closure_index": None,
                                 "width_capped": True, "capped_sides": 2,
                                 "width_m": 3000.0, "closure_reason": "flat_valley"})
    obj = to_objects([m])[0]
    dump = obj.water_mouth.model_dump() if obj.water_mouth is not None else {}
    assert dump.get("width_capped") is True, "флаг предела замера потерян при сборке"
    assert dump.get("capped_sides") == 2
    assert dump.get("closure_reason") == "flat_valley"
>>>

<<<FILE bugs.json
{
  "test_i03_closure_index_one_is_violation": "validate пропускает closure_index = 1.0, хотя docs/calc/water_mouth.md п.5 обещает диапазон [0, 1): проверка uses `0.0 <= closure <= 1.0` вместо строгой верхней границы.",
  "test_i11_terrain_only_pack_does_not_demand_water_algo": "validate требует algo.water для любого пакета, где есть sectors, даже если воды в пакете нет вовсе: условие `(pack.get(\"water\") or pack.get(\"sectors\")) and not algo.get(module)` проверяет оба модуля сразу, а не по наличию соответствующего раздела.",
  "test_to_objects_does_not_invent_lake_for_unknown_kind": "to_objects молча подменяет неизвестный kind значением \"lake\" (fallback в тернарнике), хотя README обещает измерение без догадок; тип водотока выдумывается.",
  "test_to_objects_keeps_water_mouth_cap_flags": "to_objects собирает WaterMouth только из mountain/closure_index/width_m/left_hill_m/right_hill_m — поля width_capped, capped_sides и closure_reason, обещанные в README и docs/calc/water_mouth.md, теряются, из-за чего инварианты I-04 и I-12 не могут сработать на пакетах, собранных конвейером."
}
>>>
```<<<FILE test_model.py
"""Проверка обещаний модулей validate и water_pack по документации.

Требования берутся из README.md, docs/calc/water_mouth.md и докстрингов.
Тесты офлайн, независимы друг от друга.
"""

from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine

from geosite import validate as V
from geosite.dem import DemGrid
from geosite.water_pack import sector_water_share, to_objects, water_mask

EPSG = 32630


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
        "water": [],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def small_grid() -> DemGrid:
    n, res = 101, 100.0
    return DemGrid(np.zeros((n, n), dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EPSG}", res)


def fake_metric(**overrides) -> SimpleNamespace:
    base = dict(
        id="osm-X", name="X", kind="river", order=None,
        in_mountain="坤", out_mountain="辰", nearest_m=500.0,
        bend="outer", straight_at_site=False, tidal=None,
        confluences=[], water_mouth=None, outflow_visible=None,
        curvature_radius_m=None, loop=None, between_branches=None,
        flow_ways_share=None, crossings_2km=0, crossing_angle_deg=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        source="osm",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


# ---------- validate: validate не чинит данные ----------

def test_validate_does_not_mutate_pack():
    """Требование (validate.py, докстринг модуля): проверки не чинят данные,
    а называют нарушение кодом — входной пакет не изменяется."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": -5.0})
    before = copy.deepcopy(pack)
    V.validate(pack)
    assert pack == before


def test_apply_to_pack_marks_valid_pack_valid():
    """Требование: pack пишет результат в quality.valid — годный пакет получает valid=True
    и пустой список violations."""
    pack = base_pack()
    violations = V.validate(pack)
    assert violations == []
    V.apply_to_pack(pack, violations)
    assert pack["quality"]["valid"] is True
    assert pack["quality"]["violations"] == []


def test_i10_flow_conflict_warning_is_accepted():
    """Требование (README): при расхождении направления пишется предупреждение
    `flow_conflict` — оно должно гасить I-10 для низкой уверенности."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": 500.0,
                          "flow_chosen": "downstream_toward_end", "flow_rule": 2,
                          "flow_confidence": "low"})
    pack["quality"]["warnings"] = ["flow_conflict: OSM и DEM расходятся"]
    assert "I-10" not in {v["code"] for v in V.validate(pack)}


def test_i04_closure_null_with_both_sides_capped_is_ok():
    """Требование (water_mouth.md, п.6): при capped_sides == 2 closure_index = null —
    это корректный пакет, а не нарушение."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": 500.0,
                          "water_mouth": {"mountain": "乙", "closure_index": None,
                                          "width_capped": True, "capped_sides": 2,
                                          "width_m": 6000.0}})
    assert "I-04" not in {v["code"] for v in V.validate(pack)}


def test_i03_closure_index_one_is_violation():
    """Требование (water_mouth.md, п.5): closure_index живёт в [0, 1) — значение 1.0
    недостижимо по формуле и должно быть нарушением диапазона."""
    pack = base_pack()
    pack["water"].append({"id": "w", "kind": "river", "nearest_m": 500.0,
                          "water_mouth": {"mountain": "乙", "closure_index": 1.0,
                                          "width_capped": False, "capped_sides": 0}})
    assert "I-03" in {v["code"] for v in V.validate(pack)}


def test_i11_terrain_only_pack_does_not_demand_water_algo():
    """Требование (README): версии алгоритмов записываются для посчитанных модулей;
    пакет без воды (этап 2) не должен требовать версии water."""
    pack = base_pack()
    pack["algo"] = {"terrain": "2.0.0"}
    found = {v["code"] for v in V.validate(pack)}
    assert "I-11" not in found or all("algo.water" not in v["path"] for v in V.validate(pack))


def test_validate_file_reads_json(tmp_path):
    """Требование: geosite validate работает по файлу пакета (CLI падает с кодом 1),
    значит validate_file читает JSON с диска."""
    p = tmp_path / "pack.json"
    p.write_text(json.dumps(base_pack()), encoding="utf-8")
    assert V.validate_file(p) == []


# ---------- water_mask: растр воды ----------

def test_water_mask_empty_features_gives_zero_mask():
    """Требование (докстринг): растр воды по сетке рельефа; без объектов — пустая маска
    той же формы, что сетка."""
    g = small_grid()
    mask = water_mask([], epsg=EPSG, site_xy=np.array([5000.0, 5000.0]), grid=g)
    assert mask.shape == g.data.shape
    assert not mask.any()


def test_water_mask_thin_line_is_visible_after_dilation():
    """Требование (докстринг): линии расширяются на radius_px — тонкая линия водотока
    должна давать пиксели маски, иначе река не видна вовсе."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    feats = [SimpleNamespace(coords=[(-0.0984, 51.5138), (-0.0934, 51.5138)])]
    res = 90.0
    g = DemGrid(np.zeros((200, 200), dtype="float32"),
                Affine(res, 0, x0 - 5000, 0, -res, y0 + 5000), f"EPSG:{EPSG}", res)
    mask = water_mask(feats, epsg=EPSG, site_xy=np.array([x0, y0]), grid=g)
    assert mask.any(), "линия водотока не попала в маску"


def test_water_mask_invalid_bowtie_polygon_still_rasterized():
    """Требование (докстринг): невалидные полигоны OSM чинятся buffer(0), а не молча
    пропускаются — самопересекающийся контур должен дать пиксели."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    d = 0.002
    bowtie = [(-0.0984, 51.5138), (-0.0984 + d, 51.5138 + d),
              (-0.0984 + d, 51.5138), (-0.0984, 51.5138 + d),
              (-0.0984, 51.5138)]
    feats = [SimpleNamespace(coords=bowtie)]
    res = 90.0
    g = DemGrid(np.zeros((200, 200), dtype="float32"),
                Affine(res, 0, x0 - 5000, 0, -res, y0 + 5000), f"EPSG:{EPSG}", res)
    mask = water_mask(feats, epsg=EPSG, site_xy=np.array([x0, y0]), grid=g)
    assert mask.any(), "невалидный полигон молча пропущен"


# ---------- sector_water_share ----------

def test_sector_water_share_full_and_empty():
    """Требование (докстринг): доля пикселей воды в секторе — сплошная вода в кольце
    даёт 1.0, отсутствие воды — 0.0."""
    from geosite import terrain
    g = small_grid()
    frame = terrain.polar_frame(g, 5000, 5000)
    full = np.ones(g.data.shape, dtype=bool)
    shares = sector_water_share(full, frame, ring_km=(0.5, 2.0))
    assert len(shares) == 24
    for name, v in shares.items():
        assert v == pytest.approx(1.0), name
    empty = sector_water_share(np.zeros(g.data.shape, dtype=bool), frame, ring_km=(0.5, 2.0))
    assert all(v == 0.0 for v in empty.values())


def test_sector_water_share_respects_sector_boundaries_and_wrap():
    """Требование (README): гора 子 центрирована на севере (352.5…7.5°) — вода
    на азимуте ~5° попадает в 子 и ни в какой другой сектор; кольцо учитывается."""
    from geosite import terrain
    g = small_grid()
    frame = terrain.polar_frame(g, 5000, 5000)
    ring = (frame.dist >= 500) & (frame.dist < 2000) & frame.valid
    in_ring_north = ring & (frame.bearing >= 2.0) & (frame.bearing <= 6.0)
    assert in_ring_north.any(), "тестовые предпосылки не выполнены"
    mask = np.zeros(g.data.shape, dtype=bool)
    mask[in_ring_north] = True
    shares = sector_water_share(mask, frame, ring_km=(0.5, 2.0))
    assert shares["子"] == pytest.approx(1.0)
    others = {k: v for k, v in shares.items() if k != "子"}
    assert all(v == 0.0 for v in others.values()), "вода протекла в чужие сектора"


# ---------- to_objects: сборка WaterObject ----------

def test_to_objects_preserves_culvert_kind():
    """Требование (README): скрытая вода → kind: culvert (засыпанные реки вроде Флита);
    пересборка не должна терять этот признак."""
    objs = to_objects([fake_metric(kind="culvert")])
    assert objs[0].kind == "culvert"


def test_to_objects_does_not_invent_lake_for_unknown_kind():
    """Требование (README): модуль только измеряет, «без догадок» — неизвестный тип
    водотока не имеет права молча превращаться в «lake»."""
    objs = to_objects([fake_metric(kind="ditch")])
    assert objs[0].kind == "ditch"


def test_to_objects_keeps_water_mouth_cap_flags():
    """Требование (README + water_mouth.md): у водных врат пишутся width_capped и причина
    (`flat_valley`); сборка WaterObject обязана пронести эти поля, иначе инварианты
    I-04/I-12 на реальных пакетах непроверяемы."""
    m = fake_metric(water_mouth={"mountain": "乙", "closure_index": None,
                                 "width_capped": True, "capped_sides": 2,
                                 "width_m": 3000.0, "closure_reason": "flat_valley"})
    obj = to_objects([m])[0]
    dump = obj.water_mouth.model_dump() if obj.water_mouth is not None else {}
    assert dump.get("width_capped") is True, "флаг предела замера потерян при сборке"
    assert dump.get("capped_sides") == 2
    assert dump.get("closure_reason") == "flat_valley"
>>>

<<<FILE bugs.json
{
  "test_i03_closure_index_one_is_violation": "validate пропускает closure_index = 1.0, хотя docs/calc/water_mouth.md п.5 обещает диапазон [0, 1): проверка uses `0.0 <= closure <= 1.0` вместо строгой верхней границы.",
  "test_i11_terrain_only_pack_does_not_demand_water_algo": "validate требует algo.water для любого пакета, где есть sectors, даже если воды в пакете нет вовсе: условие `(pack.get(\"water\") or pack.get(\"sectors\")) and not algo.get(module)` проверяет оба модуля сразу, а не по наличию соответствующего раздела.",
  "test_to_objects_does_not_invent_lake_for_unknown_kind": "to_objects молча подменяет неизвестный kind значением \"lake\" (fallback в тернарнике), хотя README обещает измерение без догадок; тип водотока выдумывается.",
  "test_to_objects_keeps_water_mouth_cap_flags": "to_objects собирает WaterMouth только из mountain/closure_index/width_m/left_hill_m/right_hill_m — поля width_capped, capped_sides и closure_reason, обещанные в README и docs/calc/water_mouth.md, теряются, из-за чего инварианты I-04 и I-12 не могут сработать на пакетах, собранных конвейером."
}
>>>
```
