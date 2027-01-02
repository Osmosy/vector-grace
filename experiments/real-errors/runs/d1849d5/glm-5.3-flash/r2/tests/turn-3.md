<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 32001, "completion_tokens": 9382, "total_tokens": 41383, "prompt_tokens_details": {"cached_tokens": 25760}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00639995, "allowance": 0.00639995, "tokens": {"input": 6241, "output": 9382, "reasoning": 4096, "cache_read": 25760, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
# Тесты требований к модулям validate и water_pack (site_pack/1).
# Требования берутся из README.md, docs/calc/water_mouth.md и смысла полей пакета.

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np

from geosite import validate as V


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
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def codes(pack: dict, **kwargs) -> set[str]:
    return {v["code"] for v in V.validate(pack, **kwargs)}


# ---------- validate: инварианты ----------

def test_validate_file_reads_json_from_disk(tmp_path):
    # Требование: geosite validate работает с файлом пакета (validate_file).
    p = tmp_path / "site_pack.json"
    p.write_text(json.dumps(base_pack()), encoding="utf-8")
    assert V.validate_file(p) == []


def test_validate_file_reports_violation(tmp_path):
    p = tmp_path / "bad.json"
    pack = base_pack()
    pack["site"]["elev_m"] = -600.0
    p.write_text(json.dumps(pack), encoding="utf-8")
    assert "I-09" in {v["code"] for v in V.validate_file(p)}


def test_i01_negative_from_deg():
    # Требование: азимуты сектора лежат в [0, 360).
    pack = base_pack()
    pack["sectors"][0]["from_deg"] = -7.5
    assert "I-01" in codes(pack)


def test_i01_bad_water_mountain():
    # Требование: горы входа/выхода воды — из набора 24 гор.
    pack = base_pack()
    pack["water"][0]["in_mountain"] = "ZZ"
    assert "I-01" in codes(pack)


def test_i02_distance_equal_to_radius_is_allowed():
    # Требование: нарушение — только СТРОГО дальше радиуса выборки.
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 20000.0
    assert "I-02" not in codes(pack)


def test_i03_continuity_out_of_range():
    # Требование: непрерывность охраны духа — доля в [0, 1].
    pack = base_pack()
    pack["four_spirits"]["dragon"]["continuity"] = 1.5
    assert "I-03" in codes(pack)


def test_i03_closure_index_out_of_range():
    # Требование (water_mouth.md п.5): closure_index монотонно в [0, 1).
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 1.2,
                                       "width_capped": False, "capped_sides": 0}
    assert "I-03" in codes(pack)


def test_i04_not_fired_when_only_one_side_capped():
    # Требование (water_mouth.md п.6): null обязателен только при ОБЕИХ упёртых сторонах.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.3,
                                       "width_capped": True, "capped_sides": 1, "width_m": 3000.0}
    assert "I-04" not in codes(pack)


def test_i07_not_fired_for_near_or_grazing_crossing():
    # Требование (I-07): правило о входе/выходе в одной горе — для проходящей реки
    # (ближе 3 км, ≥2 пересечений, угол ≥30°); иначе нарушения нет.
    pack = base_pack()
    pack["water"][0]["in_mountain"] = pack["water"][0]["out_mountain"] = "坤"
    pack["water"][0]["crossing_angle_deg"] = 10.0
    assert "I-07" not in codes(pack)
    pack["water"][0]["crossing_angle_deg"] = 90.0
    pack["water"][0]["nearest_m"] = 5000.0
    assert "I-07" not in codes(pack)


def test_i10_flow_conflict_warning_is_enough():
    # Требование (I-10): предупреждение flow_conflict (расхождение OSM и рельефа)
    # закрывает требование отчёта о низкой уверенности.
    pack = base_pack()
    pack["water"][0]["flow_confidence"] = "low"
    pack["quality"]["warnings"] = ["water.flow: flow_conflict — OSM и рельеф расходятся"]
    assert "I-10" not in codes(pack)


def test_i11_missing_terrain_algo_with_sectors():
    # Требование: версии алгоритмов пишутся в каждый пакет для каждого модуля.
    pack = base_pack()
    del pack["algo"]["terrain"]
    assert "I-11" in codes(pack)


def test_i12_only_zero_values_flagged_with_cap():
    # Требование (I-12): ноль при флаге предела — нарушение; без флага — нет.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "width_capped": False, "capped_sides": 0, "width_m": 0.0}
    assert "I-12" not in codes(pack)
    pack["water"][0]["water_mouth"]["width_capped"] = True
    pack["water"][0]["water_mouth"]["capped_sides"] = 1
    assert "I-12" in codes(pack)


def test_i09_elevation_must_match_dem_within_one_meter():
    # Требование: высота точки совпадает с DEM с точностью 1 м.
    pack = base_pack()
    assert "I-09" not in codes(pack, dem_point=30.8)
    assert "I-09" in codes(pack, dem_point=31.2)


def test_multiple_violations_listed_with_paths():
    # Требование: каждая проверка называет нарушение кодом и путём, не чинит данные.
    pack = base_pack()
    pack["water"][0]["nearest_m"] = -1.0
    pack["sectors"][0]["mountain"] = "XX"
    out = V.validate(pack)
    paths = {v["path"] for v in out}
    assert "water[0].nearest_m" in paths and "sectors[0].mountain" in paths
    assert pack["water"][0]["nearest_m"] == -1.0  # данные не тронуты


def test_missing_sections_do_not_crash():
    # Требование: validate на неполном пакете называет недостающее, а не падает.
    pack = {"schema": "site_pack/1", "site": {"elev_m": 30.0}}
    out = V.validate(pack)
    assert any(v["code"] == "I-11" for v in out)


# ---------- water_pack: сборка WaterObject ----------

def _metrics(**over):
    # Минимальный корректный WaterMetrics: все поля, которые читает to_objects.
    # water_mouth по умолчанию None — содержимое врат проверяется отдельным тестом.
    base = dict(
        id="osm-T-thames", name="Темза", kind="river", order=None,
        in_mountain="坤", out_mountain="辰", nearest_m=463.6,
        bend="outer", straight_at_site=False, tidal=True,
        confluences=[{"with": "osm-L-lea", "dist_m": 4200.0, "mountain": "卯"}],
        water_mouth=None,
        outflow_visible=True, curvature_radius_m=9000.0, loop=None,
        between_branches=None, flow_ways_share=0.5,
        crossings_2km=2, crossing_angle_deg=90.0,
        flow_dem_dir=-0.083, flow_osm_dir="downstream_toward_end", flow_agree=False,
        flow_chosen="downstream_toward_end", flow_rule=2, flow_confidence="medium",
        source="osm",
    )
    base.update(over)
    return SimpleNamespace(**base)


def _as_dict(item):
    return item if isinstance(item, dict) else item.model_dump()


def test_to_objects_keeps_measured_fields():
    # Требование (README «Что считается по каждой воде»): в объект воды попадают
    # расстояние, приливность, слияния, видимость ухода, радиус кривизны, источник.
    from geosite.water_pack import to_objects
    obj = to_objects([_metrics()])[0]
    assert obj.nearest_m == 463.6
    assert obj.tidal is True
    assert obj.outflow_visible is True
    assert obj.curvature_radius_m == 9000.0
    assert len(obj.confluences) == 1
    c = _as_dict(obj.confluences[0])
    assert c["with"] == "osm-L-lea" and c["dist_m"] == 4200.0 and c["mountain"] == "卯"
    assert obj.source == "osm"


def test_to_objects_keeps_culvert_kind():
    # Требование (README «Скрытая вода»): culvert → kind: culvert, без подмены.
    from geosite.water_pack import to_objects
    obj = to_objects([_metrics(kind="culvert")])[0]
    assert obj.kind == "culvert"


def test_to_objects_preserves_flow_decision():
    # Требование (README «Направление течения»): в пакете есть flow_chosen,
    # flow_rule и flow_confidence — они обязаны дойти из измерений в объект пакета.
    from geosite.water_pack import to_objects
    obj = to_objects([_metrics(flow_chosen="downstream_toward_end",
                               flow_rule=2, flow_confidence="medium")])[0]
    assert obj.flow_chosen == "downstream_toward_end"
    assert obj.flow_rule == 2
    assert obj.flow_confidence == "medium"


def test_to_objects_preserves_mouth_cap_flags():
    # Требование (README «Водные врата» + water_mouth.md п.6): при упоре замера в предел
    # в пакете пишутся width_capped и причина (closure_reason); валидатор I-04/I-12
    # читает именно эти поля, поэтому они не должны теряться при сборке.
    from geosite.water_pack import to_objects
    mouth = {"mountain": "乙", "closure_index": 0.01, "width_m": 3000.0,
             "left_hill_m": 12.0, "right_hill_m": 3.0,
             "width_capped": True, "capped_sides": 1, "closure_reason": "flat_valley"}
    obj = to_objects([_metrics(water_mouth=mouth)])[0]
    assert obj.water_mouth.width_capped is True
    assert obj.water_mouth.capped_sides == 1
    assert obj.water_mouth.closure_reason == "flat_valley"


def test_to_objects_mouth_without_cap_flags_still_builds():
    # Требование: водные врата без упора замера (обычный случай) собираются в пакет:
    # width_capped/capped_sides/closure_reason — необязательные поля с разумными
    # значениями по умолчанию (False / 0), а не обязательные.
    from geosite.water_pack import to_objects
    mouth = {"mountain": "乙", "closure_index": 0.4, "width_m": 1200.0,
             "left_hill_m": 40.0, "right_hill_m": 35.0}
    obj = to_objects([_metrics(water_mouth=mouth)])[0]
    assert _as_dict(obj.water_mouth)["closure_index"] == 0.4


# ---------- water_pack: растр воды и доли по секторам ----------

def _grid():
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y1 = tr.transform(-3.010, 0.010)
    n, res = 220, 100.0
    data = np.zeros((n, n), dtype="float32")
    g = DemGrid(data, Affine(res, 0, x0, 0, -res, y1), f"EPSG:{epsg}", res)
    return g, tr


class _Feat:
    def __init__(self, coords):
        self.coords = coords


def test_water_mask_rasterizes_closed_polygon():
    # Требование: залитые водоёмы OSM попадают в маску воды по сетке рельефа.
    # Полигон заведомо крупнее пикселя сетки (≈330 м при шаге 100 м).
    from geosite.water_pack import water_mask
    g, tr = _grid()
    sq = [(-3.0030, 0.0010), (-3.0000, 0.0010), (-3.0000, 0.0040), (-3.0030, 0.0040),
          (-3.0030, 0.0010)]
    mask = water_mask([_Feat(sq)], epsg=32630, site_xy=np.zeros(2), grid=g)
    assert mask.sum() > 0
    cx, cy = tr.transform(-3.0015, 0.0025)
    col = int((cx - g.transform.c) / 100.0)
    row = int((g.transform.f - cy) / 100.0)
    assert mask[row, col]


def test_water_mask_heals_self_intersecting_polygon():
    # Требование (docstring): невалидные полигоны OSM чинятся, а не молча пропускаются.
    # «Бабочка» крупнее пикселя: после buffer(0) остаётся ненулевая площадь.
    from geosite.water_pack import water_mask
    g, _ = _grid()
    bowtie = [(-3.0030, 0.0010), (-3.0000, 0.0040), (-3.0000, 0.0010), (-3.0030, 0.0040),
              (-3.0030, 0.0010)]
    mask = water_mask([_Feat(bowtie)], epsg=32630, site_xy=np.zeros(2), grid=g)
    assert mask.sum() > 0


def test_water_mask_grows_lines_by_radius():
    # Требование (docstring): линии водотоков расширяются на radius_px,
    # иначе узкая река не даёт ни одного пикселя.
    from geosite.water_pack import water_mask
    g, _ = _grid()
    line = [(-3.006, 0.006), (-3.000, 0.006), (-2.994, 0.006)]
    thin = water_mask([_Feat(line)], epsg=32630, site_xy=np.zeros(2), grid=g, radius_px=0)
    grown = water_mask([_Feat(line)], epsg=32630, site_xy=np.zeros(2), grid=g, radius_px=2)
    assert grown.sum() > thin.sum()


def test_water_mask_empty_input_gives_zeros():
    # Требование: без воды маска — нули, а не ошибка; обрезки короче двух точек пропускаются.
    from geosite.water_pack import water_mask
    g, _ = _grid()
    mask = water_mask([], epsg=32630, site_xy=np.zeros(2), grid=g)
    assert mask.shape == g.data.shape and not mask.any()
    mask2 = water_mask([_Feat([(-3.0, 0.0)])], epsg=32630, site_xy=np.zeros(2), grid=g)
    assert not mask2.any()


def _frame(bearings, dists):
    b = np.asarray(bearings, dtype=float)
    d = np.asarray(dists, dtype=float)
    return SimpleNamespace(bearing=b, dist=d, valid=np.ones(b.shape, dtype=bool))


def test_sector_water_share_full_and_empty():
    # Требование: water_share — доля пикселей воды в секторе, значение в [0, 1],
    # сектора — все 24 горы.
    from geosite.water_pack import sector_water_share
    n = 24
    bearings = np.tile(np.arange(n) * 15.0, 3)
    dists = np.full(n * 3, 500.0)
    mask_all = np.ones(n * 3, dtype=bool)
    mask_none = np.zeros(n * 3, dtype=bool)
    frame = _frame(bearings, dists)
    shares_all = sector_water_share(mask_all, frame, ring_km=(0.0, 1.0))
    shares_none = sector_water_share(mask_none, frame, ring_km=(0.0, 1.0))
    assert all(v == 1.0 for v in shares_all.values())
    assert all(v == 0.0 for v in shares_none.values())
    assert len(shares_all) == 24


def test_sector_water_share_wraparound_sector_zi():
    # Требование (README): гора 子 центрирована на севере и занимает 352.5°…7.5°,
    # то есть сектор должен захватывать азимуты по обе стороны от 0°.
    from geosite.water_pack import sector_water_share
    bearings = np.array([353.0, 359.0, 0.0, 7.0, 8.0, 350.0])
    dists = np.full(6, 500.0)
    mask = np.array([True, True, True, True, False, False])
    shares = sector_water_share(mask, _frame(bearings, dists), ring_km=(0.0, 1.0))
    assert shares["子"] == 1.0
    assert shares["癸"] == 0.0   # 8° — уже гора 癸 (7.5°…22.5°)
    assert shares["亥"] == 0.0   # 350° — гора 亥 (337.5°…352.5°)


def test_sector_water_share_respects_ring_bounds():
    # Требование: кольца заданы как [r0, r1) — вода вне кольца не считается.
    from geosite.water_pack import sector_water_share
    bearings = np.array([0.0, 30.0])
    dists = np.array([1500.0, 500.0])
    mask = np.array([True, True])
    shares = sector_water_share(mask, _frame(bearings, dists), ring_km=(0.0, 1.0))
    assert shares["子"] == 0.0      # 1500 м — вне кольца 0–1 км
    assert shares["丑"] == 1.0      # 500 м, азимут 30° (丑: 22.5°…37.5°) — внутри


def test_sector_water_share_empty_sector_reports_zero():
    # Требование: в секторе без пикселей доля 0.0, а не NaN и не ошибка.
    from geosite.water_pack import sector_water_share
    bearings = np.array([100.0])
    dists = np.array([500.0])
    mask = np.array([True])
    shares = sector_water_share(mask, _frame(bearings, dists), ring_km=(0.0, 1.0))
    assert shares["子"] == 0.0
    assert all(0.0 <= v <= 1.0 for v in shares.values())
>>>

<<<FILE bugs.json
{
  "test_to_objects_preserves_flow_decision": "water_pack.to_objects не переносит flow_chosen, flow_rule и flow_confidence из WaterMetrics в WaterObject, хотя README обещает эти поля в пакете ('в пакете flow_chosen, flow_rule, flow_confidence'), а валидатор I-08/I-10 проверяет именно их в элементах water. Решение о направлении течения теряется при сборке пакета.",
  "test_to_objects_preserves_mouth_cap_flags": "water_pack.to_objects строит WaterMouth только из mountain/closure_index/width_m/left_hill_m/right_hill_m и теряет width_capped, capped_sides и closure_reason. README и docs/calc/water_mouth.md п.6 обещают width_capped и причину flat_valley в пакете; без этих полей инварианты I-04 и I-12 физически не могут сработать на собранном пакете."
}
>>>
