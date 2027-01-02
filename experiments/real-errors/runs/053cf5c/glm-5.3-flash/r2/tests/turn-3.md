<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 59214, "completion_tokens": 7013, "total_tokens": 66227, "prompt_tokens_details": {"cached_tokens": 53760}, "completion_tokens_details": {"reasoning_tokens": 2656}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0059374, "allowance": 0.0059374, "tokens": {"input": 5454, "output": 7013, "reasoning": 2656, "cache_read": 53760, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулям sea, cli, pack по документации (docs/calc/sea.md, README).

Тесты офлайн и независимы. Комментарий перед каждым тестом — требование.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from geosite import sea


def poly(name: str, distance: float, *, kind: str = "sea", area: float = 1e7,
         tags: dict | None = None) -> dict:
    return {"kind": kind, "name": name, "nearest_m": distance, "area_m2": area,
            "nearest_mountain": "庚", "tags": tags or {"natural": "water", "water": "bay"}}


# docs/calc/sea.md, «Поле в пакете» и payload_polygons: марины и причалы (leisure=marina,
# slipway) — не море, даже если на них висит seamark:type=harbour.
def test_marina_and_slipway_are_not_sea_polygons():
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"leisure": "marina", "seamark:type": "harbour",
                                          "name": "Marina"},
         "center": {"lat": 51.5, "lon": -0.09}},
        {"type": "way", "id": 2, "tags": {"leisure": "slipway", "name": "Slip"},
         "center": {"lat": 51.5, "lon": -0.09}},
        {"type": "way", "id": 3, "tags": {"natural": "bay", "name": "Bay"},
         "center": {"lat": 51.5, "lon": -0.09}},
    ]}
    out = sea.payload_polygons(payload, 51.5, -0.09, radius_km=8.0)
    names = [i["name"] for i in out]
    assert "Marina" not in names and "Slip" not in names
    assert "Bay" in names


# sea.py, payload_polygons: расстояние считается от центра элемента; за пределами радиуса
# признак не попадает в список; дубли (то же имя и вид) схлопываются.
def test_payload_polygons_filters_by_radius_and_dedups():
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Far Bay"},
         "center": {"lat": 51.6, "lon": -0.09}},          # ~11 км на север
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Near Bay"},
         "center": {"lat": 51.51, "lon": -0.09}},
        {"type": "way", "id": 3, "tags": {"natural": "bay", "name": "Near Bay"},
         "center": {"lat": 51.512, "lon": -0.09}},
    ]}
    out = sea.payload_polygons(payload, 51.5, -0.09, radius_km=8.0)
    names = [i["name"] for i in out]
    assert "Far Bay" not in names
    assert names.count("Near Bay") == 1


# sea.py, fetch_payload: офлайн (без кеша) — None, «не смотрели», и сеть не трогается.
def test_fetch_payload_offline_returns_none_without_network(monkeypatch, tmp_path):
    from geosite import water as water_mod

    def boom(*a, **k):
        raise AssertionError("fetch_payload не должен ходить в сеть офлайн")

    monkeypatch.setattr(water_mod, "_ask", boom)
    monkeypatch.setenv("GEOSITE_CACHE", str(tmp_path))
    monkeypatch.setenv("GEOSITE_OFFLINE", "1")
    assert sea.fetch_payload(51.5, -0.09, 8000, allow_network=True) is None


# docs/calc/sea.md: вид моря по тегам — place=sea|ocean даёт «океан», а не гавань или залив.
def test_place_sea_tag_is_ocean_kind():
    got = sea.detect(water=[{"kind": "sea", "name": "Pacific Ocean", "nearest_m": 3000.0,
                             "area_m2": None, "tags": {"place": "sea"}}],
                     coast_m=None, wc_share=0.5)
    assert got["kind"] == "ocean"
    assert got["kind_ru"] == "океан"


# docs/calc/sea.md: «Слово "Port" в имени гаванью не считается» — Port Phillip без тегов
# гавани не делает вид моря «гаванью».
def test_port_in_name_is_not_harbour():
    got = sea.detect(water=[poly("Port Phillip", 500.0, tags={"natural": "water"})],
                     coast_m=None, wc_share=0.5)
    assert got["kind"] != "harbour"


# docs/calc/sea.md, правило 4 и арктический случай: нет ни OSM-признаков, ни снимка —
# present: null, confidence: low; «нет данных» — это не «моря нет».
def test_no_data_at_all_is_unknown_not_false():
    got = sea.detect(water=[], coast_m=None, coast_wide_m=None, wc_share=None, gsw_share=None)
    assert got["present"] is None
    assert got["confidence"] == "low"
    assert got["note"] and "не подтверждено" in got["note"]


# sea.py, detect: площадей моря больше четырёх — в evidence первые четыре, остальные
# одной записью с count.
def test_polygon_evidence_capped_at_four():
    items = [poly(f"Bay {i}", 100.0 + i) for i in range(6)]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    polygon_evidence = [e for e in got["evidence"] if e["kind"] == "polygon"]
    counted = [e for e in polygon_evidence if "count" in e]
    named = [e for e in polygon_evidence if "name" in e]
    assert len(named) == 4
    assert counted and counted[0]["count"] == 2


# sea.py, detect: приливные объекты дают ОДНО доказательство kind=tidal с count,
# а не запись на каждый объект.
def test_tidal_evidence_is_aggregated():
    items = [{"kind": "river", "name": "Река А", "nearest_m": 400.0, "tidal": True},
             {"kind": "river", "name": "Река Б", "nearest_m": 900.0, "tidal": True}]
    got = sea.detect(water=items, coast_m=1000.0)
    tidal_evidence = [e for e in got["evidence"] if e["kind"] == "tidal"]
    assert len(tidal_evidence) == 1
    assert tidal_evidence[0]["count"] == 2
    assert got["present"] is True


# README: «Если фасад не задан, ось считается по модели (спина к главной возвышенности
# мезо-охвата)» — фасад в противоположную сторону от горы с максимумом кольца 2–8 км.
def test_model_facing_points_away_from_back_hill():
    from geosite import cli, geo

    target = "乾"
    lo, hi = geo.mountain_bounds(target)
    center = geo.normalize_deg((lo + hi) / 2.0)
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 0.0}] * 2 + [
            {"max_rel_elev_m": 120.0 if name == target else 5.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing == pytest.approx(geo.normalize_deg(center + 180.0))
    assert target in why


# E-029 / cli._model_facing: если возвышенности не измерить (пустые кольца, точка в воде
# или вне DEM), ось остаётся null с причиной, а не «спиной на север» по умолчанию.
def test_model_facing_is_none_when_meso_ring_unmeasured():
    from geosite import cli, geo

    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 0.0}] * 2 + [{"max_rel_elev_m": None, "void_share": 1.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing is None
    assert "пуст" in why


# cli._chart_year: год не указан — текущий год с source=current_year; указан — source=user.
def test_chart_year_source():
    from geosite import cli

    assert cli._chart_year(None) == {"value": cli._chart_year(None)["value"],
                                     "source": "current_year"}
    assert cli._chart_year(2018) == {"value": 2018, "source": "user"}


# pack._prune (П1): «Выбросить пустые поля, оставив явные null там, где null — это ответ».
# Явные null из KEEP_NULL остаются, обычные null и пустые списки/словари выбрасываются.
def test_prune_keeps_meaningful_nulls_only():
    from geosite.pack import _prune

    out = _prune({"tidal": None, "closure_index": None, "foo": None,
                  "empty_list": [], "empty_dict": {}})
    assert out.get("tidal") is None
    assert out.get("closure_index") is None
    assert "foo" not in out
    assert "empty_list" not in out
    assert "empty_dict" not in out


# pack._dump_pack: пакет остаётся корректным JSON, вода — списком объектов.
def test_dump_pack_roundtrip():
    from geosite.pack import _dump_pack

    payload = {"schema": "site_pack/2", "water": [{"id": "a", "name": "Река"}],
               "site": {"lat": 51.5}}
    text = _dump_pack(payload)
    parsed = json.loads(text)
    assert parsed["water"] == [{"id": "a", "name": "Река"}]
    assert parsed["site"] == {"lat": 51.5}


# pack (E-018): у контура водоёма речных полей быть не должно — они отсутствуют, а не null;
# у линии русла поля остаются.
def test_strip_area_fields_drops_river_fields_only_for_areas():
    from geosite.pack import _strip_area_fields

    area = {"geom": "area", "name": "Док", "in_mountain": "坤", "tidal": True,
            "water_mouth": {"a": 1}}
    stripped = _strip_area_fields(area)
    assert "in_mountain" not in stripped and "tidal" not in stripped
    assert "water_mouth" not in stripped
    assert stripped["name"] == "Док"

    line = {"geom": "line", "name": "Река", "in_mountain": "坤", "tidal": True}
    assert _strip_area_fields(line) == line


# README (E-018): реки — до 3 км, док — именованная вода у участка, ему оставлен порог
# реки (2 км); объект с слияниями остаётся, как далеко бы ни был.
def test_trim_water_thresholds():
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects
    from geosite.pack import trim_water

    base = to_objects([WaterMetrics(
        id="base", name="N", kind="river", order=None, nearest_m=100.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[],
        water_mouth=None, outflow_visible=None, flow_osm_dir=None, flow_dem_dir=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, flow_agree=None,
        flow_ways_share=None, dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="osm", loop=None,
        between_branches=False, crossings_2km=None, crossing_angle_deg=None,
    )])[0]
    cls = type(base)

    def make(id_: str, kind: str, nearest: float, confluences=None):
        return cls.model_copy(base, update={"id": id_, "kind": kind, "nearest_m": nearest,
                                            "confluences": confluences or []})

    objs = [
        make("far-river", "river", 3500.0),            # русло дальше 3 км — долой
        make("near-river", "river", 2900.0),           # в пакете
        make("far-dock", "dock", 2500.0),              # док дальше 2 км — долой
        make("near-dock", "dock", 1800.0),             # док: порог реки, в пакете (E-018)
        make("with-conf", "river", 5000.0,
             confluences=[{"with": "x"}]),             # слияния сохраняют объект
    ]
    kept = {o.id for o in trim_water(objs)}
    assert kept == {"near-river", "near-dock", "with-conf"}


# pack.write_water_geojson: dem_layer из геометрии убран, лицензия ODbL указана,
# координаты — числа.
def test_water_geojson_content():
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects
    from geosite.pack import write_water_geojson

    m = WaterMetrics(
        id="osm-1", name="Река", kind="river", order=None, nearest_m=500.0,
        in_mountain="坤", out_mountain="辰", bend="outer", bend_kind="bend",
        curvature_radius_m=2000.0, straight_at_site=False, confluences=[],
        water_mouth=None, outflow_visible=None, flow_osm_dir=None, flow_dem_dir=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, flow_agree=None,
        flow_ways_share=None, dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="osm", loop=None,
        between_branches=False, crossings_2km=None, crossing_angle_deg=None,
    )
    objs = to_objects([m])
    geometry = {"osm-1": [(0.0, 0.0), (1.0, 1.0)]}
    path = Path("/tmp") / f"test-water-{os.getpid()}.geojson"
    try:
        write_water_geojson(path, objs, geometry)
        data = json.loads(path.read_text(encoding="utf-8"))
    finally:
        path.unlink(missing_ok=True)
    assert data["license"].startswith("ODbL")
    by_id = {f["properties"]["id"]: f for f in data["features"]}
    assert "dem_layer" not in by_id["osm-1"]["properties"]
    coords = by_id["osm-1"]["geometry"]["coordinates"]
    assert coords == [[0.0, 0.0], [1.0, 1.0]]


# --- Красные тесты: код расходится с docs/calc/sea.md ---


# docs/calc/sea.md, «Поле в пакете»: вид моря «harbour → lagoon → bay → estuary → ocean
# по старшинству тегов» — гавань старше залива. Код ставит bay выше harbour.
def test_harbour_ranked_above_bay_per_doc():
    got = sea.detect(water=[poly("Sydney Harbour", 700.0, tags={"water": "harbour"}),
                            poly("Port Jackson", 700.0, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.35)
    assert got["kind"] == "harbour", got["kind"]


# docs/calc/sea.md, правило согласия 1: «Есть любой признак OSM (coastline, polygon, tidal)
# → present: true» — безусловно. Код требует второго подтверждения для polygon.
def test_bay_polygon_alone_is_sea_per_doc_rule_1():
    got = sea.detect(water=[poly("Port Jackson", 666.5, tags={"natural": "bay"})],
                     coast_m=None, wc_share=None, gsw_share=None)
    assert got["present"] is True, got["present"]


# docs/calc/sea.md, правило согласия 3: «OSM молчит, а снимок показывает ≥ 30 % постоянной
# воды → present: null, confidence: low, предупреждение sea_conflict» — безусловно.
# Код при osm_water_share ≥ 0.7·снимок молча пишет false и не выдаёт предупреждение.
def test_satellite_water_explained_by_osm_is_unknown_per_rule_3():
    got = sea.detect(water=[], coast_m=None, coast_wide_m=None, wc_share=0.398,
                     osm_water_share=0.398)
    assert got["present"] is None, got["present"]
    assert got["confidence"] == "low"
    assert sea.conflict_warning(got) and sea.conflict_warning(got).startswith("sea_conflict")
>>>

<<<FILE bugs.json
{
  "test_harbour_ranked_above_bay_per_doc": "docs/calc/sea.md задаёт старшинство вида моря «harbour → lagoon → bay → estuary → ocean», но в sea.py KIND_PRIORITY = [\"bay\", \"harbour\", ...] — залив вытесняет гавань, хотя документ требует обратного порядка.",
  "test_bay_polygon_alone_is_sea_per_doc_rule_1": "docs/calc/sea.md, правило согласия 1: любой признак OSM (включая polygon) безусловно даёт present: true. В sea.py полигоны моря (bay/harbour/lagoon) без второго подтверждения (берег в 15 км, прилив или снимок ≥ 30 %) выбрасываются (corroborated/dropped), и море записывается как false — тихая замена «признака есть» на «моря нет».",
  "test_satellite_water_explained_by_osm_is_unknown_per_rule_3": "docs/calc/sea.md, правило согласия 3: «OSM молчит, а снимок показывает ≥ 30 % воды → present: null, confidence: low, предупреждение sea_conflict» — безусловно («тихо писать false запрещено»). В sea.py есть недокументированная ветка INLAND_EXPLAINS_RATIO = 0.7: если OSM-вода объясняет ≥ 70 % воды снимка, пишется present: false, confidence: medium и предупреждение не выдаётся."
}
>>>
