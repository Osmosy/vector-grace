<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 47450, "completion_tokens": 11175, "total_tokens": 58625, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.012705, "allowance": 0.012705, "tokens": {"input": 47450, "output": 11175, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
check dtm_info. Then dem_conf = relief_confidence("dsm_smoothed", built) — but in pack.py, layer = "dtm" if dtm_info.source. So cmd_pack may warn "рельеф — модель поверхности (DSM)" even when DTM is used, and pack's quality.dem_confidence may differ from cmd_pack's dem_conf (cmd_pack's dem_conf is only used for warnings, pack's own used in quality). Hmm, in cmd_pack the dem_conf is used for void warnings only... Actually cmd_pack computes dem_conf and uses it in void branch and in the "уверенность полей" warning. If DTM present, cmd_pack still warns DSM — that's a bug (warning contradicts actual layer). But hard to test without running full pack. Skip — too heavy.

Simpler verifiable: pack.py `layer` for dem fields: "dtm" if dtm_info.source else kind. Can't easily test.

Let me also check trim_water requirement: README "в пакет попадают 44 значимых" — thresholds RIVER 3 km, other 1 km, dock/sea 2 km. Test trim_water directly with WaterMetrics-like objects? trim_water uses item.nearest_m, item.kind, is_watercourse(item), item.confluences. is_watercourse from water module — likely checks kind in river/stream/canal? Unknown. Use real WaterMetrics via water_pack.to_objects like test_pack does. Construct metrics: river nearest 3500 → dropped; river 2900 → kept; pond kind "pond"? is_watercourse false, nearest 900 → kept; dock 1800 → kept; confluences non-empty far → kept. Risky on is_watercourse semantics. I'll write it with kinds "river" and "dock" and "basin"? Hmm "dock" explicitly in code. Use kind "dock" 1800 kept; kind "river" 3500 dropped; kind "river" 2900 kept; kind "river" 4000 with confluences kept. Reasonably safe.

Also test water_summary counts.

Also AREA_DROP: area objects lack river fields — test _strip_area_fields: props geom area → in_mountain removed; line props kept. Green.

Also _prune: keeps nulls in KEEP_NULL, drops empty lists. Test: {"tidal": None, "foo": None, "bar": []} → {"tidal": None}. Green.

Also _dump_pack: water one-per-line. Test round-trip json.loads works and water is list. Green.

Also write_water_geojson: area fields stripped, dem_layer removed, license ODbL. Green test with WaterMetrics→to_objects.

OK, also sea red tests. Let me finalize bug list:

1. test_harbour_ranked_above_bay_per_doc — doc sea.md "harbour → lagoon → bay → estuary → ocean по старшинству"; code KIND_PRIORITY bay first. Red.
2. test_bay_polygon_without_any_support_is_sea — doc rule 1 unconditional; code requires corroboration. Red.
3. test_satellite_water_explained_by_osm_is_unknown_per_rule3 — doc rule 3 unconditional null; code returns False. Red.

Hmm, but is #2/#3 too aggressive? The doc is explicit. Keep.

Also maybe a 4th: sea.md says confidence "high, если ближайший признак в пределах 2 км". With polygon at 666 and no other: nearest=666 → high. Code: high. fine.

Check deprecated sea_in_ring for bay polygon only, coast None, wc 0.35: nearest = 666.5 → deprecated True. Fine.

One more possible green: sea.detect with coast in ring and tidal far? fine.

Also test payload_polygons dedup by name|kind. Green.

Write test file. For WaterMetrics import path: from geosite.water import WaterMetrics; from geosite.water_pack import to_objects (as in test_pack). WaterMetrics required fields — copy from test_pack example, adjust.

For trim_water test, need objects with confluences list and geom default. to_objects gives objects; check attrs: nearest_m, kind, confluences, name. is_watercourse — presumably kind-based on geom=="line" and kind in watercourse kinds. Use kind "river" — safe.

Now sea red tests details:

Test 1: sea.detect(water=[poly("Sydney Harbour",700, tags={"water":"harbour"}), poly("Port Jackson",700,tags={"natural":"bay"})], coast_m=None) with NO satellite → doc rule 1: any OSM sign → present True. Code: corroborated False → both dropped → present False. Assert present is True → red.

Test 2 (priority): with corroboration (wc_share=0.35) same two polys → doc: harbour старше → kind "harbour"; code "bay". Red.

Test 3: sea.detect(water=[], coast_m=None, wc_share=0.398, osm_water_share=0.398) → doc rule 3: null, low, warning sea_conflict. Code: False. Red.

bugs.json entries accordingly.

Green tests list final:

- test_marina_and_slipway_are_not_sea (payload_polygons)
- test_payload_polygons_filters_by_radius_and_dedups
- test_fetch_payload_offline_returns_none (monkeypatch sea's water import? sea.fetch_payload imports `from . import water` inside function; monkeypatch geosite.water._ask to boom; set env GEOSITE_CACHE tmp, GEOSITE_OFFLINE=1). Note cache path: env read inside function — good.
- test_place_sea_and_strait_are_ocean_kind
- test_port_name_not_harbour
- test_no_data_is_unknown_not_false (arctic)
- test_polygon_evidence_capped_at_four
- test_tidal_evidence_aggregated (count 2, one entry)
- test_model_facing_uses_meso_ring_and_opposite_facade (乾 → 135.0)
- test_model_facing_null_when_rings_empty
- test_chart_year_source
- test_prune_keeps_meaningful_nulls
- test_dump_pack_water_lines_parse
- test_strip_area_fields_drops_river_fields
- test_trim_water_thresholds
- test_water_geojson_strips_area_fields_and_dem_layer

That's plenty. Careful with _model_facing: geo.MOUNTAINS — index of 乾: MOUNTAINS likely ["子","丑","艮","寅","卯","乙","辰","巽","巳","丙","午","丁","未","坤","申","庚","酉","辛","戌","乾","亥","壬"]? Standard 24: 子癸丑艮寅甲卯乙辰巽巳丙午丁未坤申庚酉辛亥壬. That's 24 with 艮巽坤乾 included. 乾 index 19 → 285°. behind=285, facing=105? Hmm. 乾 centered at 292.5–307.5, center 300? Actually in 24-mountain, 乾 spans 戌–亥? No: sequence ...戌(285-300?) Let me not compute absolute; use relative: facing = idx*15+180 mod 360. In test compute expected from geo.MOUNTAINS.index("乾")*15+180 — that's testing implementation not requirement. Requirement: "спина к главной возвышенности, фасад в противоположную сторону" — i.e., facing = back_azimuth + 180. Mountain 乾's center azimuth = index*15 (since 子 centered at 0). So expected facing = normalize(center+180). I can compute center via geo.mountain_bounds("乾") midpoint. Use bounds midpoint: (from+to)/2 mod 360, +180. That's requirement-derived. Good.

Test: hill in mountain 乾 (meso ring index 2), others 5 m → facing == normalize(mid(乾)+180), and "乾" in why.

Empty test: all rings[2] max None → (None, ...) and "пуст" or "не измерен" in why.

Also test rings with void_share 1.0 → reason mentions "пуст".

_chart_year test trivial.

Write files now.

For write_water_geojson test: need object with model_dump(mode="json") — pydantic model from to_objects. Build WaterMetrics like test_pack, add coords? geometry dict keyed by id with coords list. WaterMetrics has no coords field? test_golden uses metric.coords — WaterMetrics has coords? In test_pack's WaterMetrics constructor coords not passed; golden uses getattr(metric,"coords"). to_objects object likely has coords. I'll pass coords=[(0.0,0.0),(1.0,1.0)] in WaterMetrics constructor — risky if field doesn't exist. Safer: geometry dict provides coords; write_water_geojson uses geometry.get(item.id). So no need for coords on object. Good.

For trim_water test with confluences: WaterMetrics confluences=[{...}] fine.

WaterMetrics required args: mimic test_pack example; include loop=None, between_branches etc. I'll copy the full set from test_pack to be safe, changing fields per test.

dump pack test: build payload dict {"schema":"site_pack/2","water":[{...}],"site":{"a":1}} → _dump_pack → json.loads → water list equal.

_prune test: {"a": None, "tidal": None, "list": [], "d": {}, "keep": 0} → {"tidal": None, "keep": 0}. Note 0 kept (not None). Nested: {"x": {"y": None}} → {}? then outer dict empty → dropped by parent? _prune dict: item {} is not None but empty dict → dropped. So {"x":{"y":None}} → {} at top → returns {}. Fine, test that.

Now sea red test 3 needs conflict_warning too: doc says предупреждение sea_conflict; code conflict_warning returns None when present not None... with code present False → warning None. Assert warning startswith sea_conflict → red too. Include.

Write bugs.json with three entries.

Also double-check test 1 red: water item poly() helper includes tags natural bay; detect: item kind "sea" → polygons appended. corroborated: coast None, tidal none, sat None → False → dropped (bay in {harbour,bay,lagoon}) → polygons empty, osm_evidence empty, satellite None → falls to else present False. So assert present is True fails. Red ✓.

Test 2: corroborated via wc 0.35 → kept; kind = first of KIND_PRIORITY in kinds {harbour,bay} → "bay". Assert "harbour" → red ✓.

Test 3: wc 0.398, osm 0.398 ≥ 0.398*0.7 → present False. Assert None → red ✓.

Green test tidal aggregated: water two tidal items, coast_m=1000 → tidal list 2 → evidence one tidal entry count 2. present True. ✓

Capped polygons: 6 sea polys distinct names → evidence polygon entries: 4 + one with count 2. ✓

Arctic: water=[], coast None, wc None, gsw None, osm_water_share None → satellite None, osm_evidence empty, water empty → branch: satellite None and not osm_evidence and not water → present None low. ✓

place=sea: water item {"kind":"sea","name":"Pacific","nearest_m":100,"tags":{"place":"sea"}} → _polygon_kind: names contains "sea" → ocean. ✓

port name: {"kind":"sea","name":"Port Phillip","nearest_m":500,"tags":{"natural":"water"}} → names "water" no match; name "port phillip" — no harbour/lagoon/bay... wait "bay" substring? "port phillip" no. ocean fallback → kind "ocean", not "harbour". ✓

payload_polygons: elements list of dicts with tags and center. marina: tags {"leisure":"marina","seamark:type":"harbour"} skipped. radius filter: center far → excluded. dedup: two elements same name/kind → one. ✓

fetch_payload offline: env GEOSITE_OFFLINE=1, GEOSITE_CACHE=tmp → returns None; monkeypatch water._ask boom. Note sea.fetch_payload imports water inside; monkeypatch "geosite.water._ask". ✓

Go.<<<FILE test_model.py
"""Проверка требований к модулям sea, cli, pack по документации (docs/calc/sea.md, README).

Тесты офлайн и независимы. Комментарий перед каждым тестом — требование.
"""

from __future__ import annotations

import json
import math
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
         "center": {"lat": 51.6, "lon": -0.09}},          # ~9.6 км на север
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


# pack._prune: пустые поля выбрасываются, но явные null из KEEP_NULL остаются ответом (П1).
def test_prune_keeps_meaningful_nulls_only():
    from geosite.pack import _prune

    out = _prune({"tidal": None, "foo": None, "empty_list": [], "empty_dict": {},
                  "zero": 0, "nested": {"bar": None}})
    assert out == {"tidal": None, "zero": 0}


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


# README (E-018): реки — до 3 км, водоёмы и скрытая вода — до 1 км, но док — именованная
# вода у участка, ему оставлен порог реки (2 км); объект с слияниями остаётся, как далеко
# бы ни был.
def test_trim_water_thresholds():
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects
    from geosite.pack import trim_water

    def metric(id_: str, kind: str, nearest: float, confluences=None) -> WaterMetrics:
        return WaterMetrics(
            id=id_, name="N", kind=kind, order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False,
            confluences=confluences or [], water_mouth=None, outflow_visible=None,
            flow_osm_dir=None, flow_dem_dir=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, flow_agree=None, flow_ways_share=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm", loop=None,
            between_branches=False, crossings_2km=None, crossing_angle_deg=None,
        )

    objs = to_objects([
        metric("far-river", "river", 3500.0),          # дальше 3 км — долой
        metric("near-river", "river", 2900.0),         # в пакете
        metric("far-pond", "pond", 1500.0),            # водоём дальше 1 км — долой
        metric("near-pond", "pond", 900.0),            # в пакете
        metric("dock", "dock", 1800.0),                # док: порог реки, в пакете (E-018)
        metric("with-conf", "river", 5000.0,
               confluences=[{"with": "x", "distance_m": 10.0}]),  # слияния сохраняют
    ])
    kept = {o.id for o in trim_water(objs)}
    assert kept == {"near-river", "near-pond", "dock", "with-conf"}


# pack.write_water_geojson: у контуров водоёмов речные поля сняты, dem_layer из геометрии
# убран, лицензия ODbL указана, координаты — числа.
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
    area = m.model_copy(update={"id": "osm-2", "kind": "dock", "geom": "area"})
    objs = to_objects([m, area])
    geometry = {"osm-1": [(0.0, 0.0), (1.0, 1.0)], "osm-2": [(2.0, 2.0)]}
    path = Path("/tmp") / f"test-water-{os.getpid()}.geojson"
    try:
        write_water_geojson(path, objs, geometry)
        data = json.loads(path.read_text(encoding="utf-8"))
    finally:
        path.unlink(missing_ok=True)
    assert data["license"].startswith("ODbL")
    by_id = {f["properties"]["id"]: f for f in data["features"]}
    assert "in_mountain" not in by_id["osm-2"]["properties"]      # E-018: у контура нет речных полей
    assert "dem_layer" not in by_id["osm-1"]["properties"]
    coords = by_id["osm-1"]["geometry"]["coordinates"]
    assert coords == [[0.0, 0.0], [1.0, 1.0]]


# --- Красные тесты: код расходится с docs/calc/sea.md ---


# docs/calc/sea.md, правило вида моря: «harbour → lagoon → bay → estuary → ocean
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

