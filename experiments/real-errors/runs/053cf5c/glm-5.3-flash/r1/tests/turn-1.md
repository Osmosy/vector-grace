<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 47450, "completion_tokens": 7140, "total_tokens": 54590, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0106875, "allowance": 0.0106875, "tokens": {"input": 47450, "output": 7140, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации против кода: море (sea.md), пакет (pack.py), CLI."""

from __future__ import annotations

import math
from types import SimpleNamespace

from geosite import sea
from geosite.pack import trim_water


def _water_obj(kind="river", name="Река", nearest=500.0, tidal=None, geom="line",
               confluences=()):
    return SimpleNamespace(kind=kind, name=name, nearest_m=nearest, tidal=tidal,
                           geom=geom, confluences=list(confluences))


# --- море: правила согласия из docs/calc/sea.md ---

# sea.md, признак `tidal`: «приливная вода (tidal=yes), только если берег в 15 км».
# Берег найден расширенным запросом (coast_wide_m = 10 км), в 8-км выборке его нет
# (coast_m = None) — берег в 15 км есть, значит приливная вода должна стать признаком.
def test_tidal_evidence_counts_coast_found_in_wide_ring():
    tidal = {"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}
    got = sea.detect(water=[tidal], coast_m=None, coast_wide_m=10000.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "tidal" in kinds, f"признаков нет: {sorted(kinds)}"
    assert got["present"] is True


# sea.md, признак `polygon`: «площадь воды с признаком моря: natural=bay,
# water=bay|lagoon|harbour…». Лагуна с тегом water=lagoon — признак моря по документации;
# отбрасывать её только из-за отсутствия natural=bay нельзя.
def test_lagoon_polygon_is_documented_sea_evidence():
    lagoon = {"kind": "sea", "name": "Laguna", "nearest_m": 900.0, "area_m2": 5e6,
              "tags": {"water": "lagoon"}}
    got = sea.detect(water=[lagoon], coast_m=1500.0)
    polygons = [e for e in got["evidence"] if e["kind"] == "polygon"]
    assert polygons, f"лагуна исчезла из evidence: {got['evidence']}"
    assert got["present"] is True


# sea.md: «есть любой признак OSM (coastline, polygon, tidal) → present: true.
# Уверенность high, если ближайший признак в пределах 2 км». Признак — полигон моря
# в 1.5 км: уверенность обязана быть high.
def test_polygon_within_2km_is_high_confidence():
    bay = {"kind": "sea", "name": "Bay", "nearest_m": 1500.0, "area_m2": 1e7,
           "tags": {"natural": "bay"}}
    got = sea.detect(water=[bay], coast_m=None)
    assert got["present"] is True
    assert got["confidence"] == "high", got["confidence"]


# sea.md: «Вид моря (sea.kind): … по старшинству тегов» и правило согласия — гавань
# (water=harbour) без берега рядом не признак сама по себе, но с берегом в 15 км — признак.
# Гавань с подтверждением берегом обязана попасть в evidence и дать present: true.
def test_harbour_with_nearby_coast_is_evidence():
    harbour = {"kind": "sea", "name": "Westpoort", "nearest_m": 800.0, "area_m2": 2e6,
               "tags": {"water": "harbour"}}
    got = sea.detect(water=[harbour], coast_m=1200.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "polygon" in kinds, sorted(kinds)
    assert got["present"] is True


# sea.md: «приливная река в глубине материка» не должна давать море — но берег,
# найденный в расширенном круге (15 км), связывает приливную воду с морем по документации.
def test_tidal_water_with_only_wide_coast_becomes_sea_evidence():
    tidal_river = {"kind": "river", "name": "Река", "nearest_m": 300.0, "tidal": True}
    got = sea.detect(water=[tidal_river], coast_m=None, coast_wide_m=14000.0)
    assert got["present"] is True
    tidal_evidence = [e for e in got["evidence"] if e["kind"] == "tidal"]
    assert tidal_evidence, sorted(e["kind"] for e in got["evidence"])


# --- пакет: trim_water (README: «Ближайшее расстояние — до ломаной русла, метры»;
# pack.py: реки до 3 км попадают в пакет) ---

# Река на расстоянии 0 м (участок на берегу) обязана попасть в пакет: 0 ≤ 3000.
# `nearest_m or 1e9` превращает честный ноль в «очень далеко».
def test_river_at_zero_distance_is_kept():
    obj = _water_obj(nearest=0.0)
    kept = trim_water([obj])
    assert kept == [obj], "река в 0 м от участка выброшена из пакета"


# Река в 3 км — ровно на границе порога: обещано «реки до 3 км попадают в пакет».
def test_river_at_threshold_distance_is_kept():
    obj = _water_obj(nearest=3000.0)
    assert trim_water([obj]) == [obj]


# Река дальше порога без слияний не попадает в пакет — обратная сторона того же обещания.
def test_river_beyond_threshold_is_dropped():
    obj = _water_obj(nearest=3500.0)
    assert trim_water([obj]) == []


# --- море: deprecated_sea_in_ring = present and nearest_m <= 2000 (sea.md) ---

# Берег в 2 км ровно: старое поле обязано стать true (<= 2000).
def test_deprecated_sea_in_ring_boundary():
    got = sea.detect(water=[], coast_m=2000.0)
    assert got["deprecated_sea_in_ring"] is True
    assert got["nearest_m"] == 2000.0


# --- море: evidence несёт числа и источник (sea.md: «каждый признак пишется в
# sea.evidence[] с числами и источником») ---

# Признак `coastline` обязан нести расстояние и кольцо, в котором берег найден.
def test_coastline_evidence_carries_numbers():
    got = sea.detect(water=[], coast_m=1234.0)
    ev = got["evidence"][0]
    assert ev["kind"] == "coastline"
    assert ev["distance_m"] == 1234.0
    assert ev["ring_km"] == 8.0
    assert "OSM" in ev["source"]


# --- море: вид моря по старшинству (sea.md: harbor→lagoon→bay→estuary→ocean;
# но таблица живых проверок для Сиднея с гаванью и заливом даёт «залив») ---
# Проверяем согласованное с таблицей: залив и гавань в кольце → залив (как у Сиднея).
def test_sydney_kind_is_bay_with_harbour_present():
    objs = [
        {"kind": "sea", "name": "Sydney Harbour", "nearest_m": 700.0, "area_m2": 3e6,
         "tags": {"water": "harbour"}},
        {"kind": "sea", "name": "Port Jackson", "nearest_m": 700.0, "area_m2": 3e7,
         "tags": {"natural": "bay"}},
    ]
    got = sea.detect(water=objs, coast_m=None, wc_share=0.35)
    assert got["kind"] == "bay"
    assert got["kind_ru"] == "залив"


# --- море: «нет данных» не выдаётся за «моря нет» (sea.md, правило 3 и арктика) ---

# Ни OSM-признаков, ни снимка (арктика 84.3°): present обязан быть null, не false.
def test_no_data_at_all_is_unknown_not_false():
    got = sea.detect(water=[], coast_m=None, coast_wide_m=None)
    assert got["present"] is None
    assert got["confidence"] == "low"


# Снимок ниже порога 30 % и OSM молчит: present false — но это законно только
# когда снимок вообще был (иначе это «нет данных»).
def test_low_satellite_share_with_no_osm_is_false():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.05)
    assert got["present"] is False
    assert got["confidence"] == "medium"


# --- море: предупреждение sea_conflict с числами (sea.md) ---
def test_conflict_warning_contains_share_and_threshold():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.45)
    warning = sea.conflict_warning(got)
    assert warning is not None
    assert warning.startswith("sea_conflict")
    assert "45.0" in warning and "30" in warning


# --- море: полигоны моря из отдельного запроса (sea.payload_polygons) ---
# Дистанция считается по центру элемента; элемент дальше радиуса отбрасывается.
def test_payload_polygons_filter_by_radius():
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Near Bay"},
         "center": {"lat": 51.514, "lon": -0.098}},
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Far Bay"},
         "center": {"lat": 51.58, "lon": -0.098}},
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)
    names = {o["name"] for o in out}
    assert "Near Bay" in names
    assert "Far Bay" not in names


# Марины не море (код и здравый смысл): seamark:type=harbour на стоянке без
# естественных тегов моря не должен попадать в признаки.
def test_marina_is_not_sea_polygon():
    payload = {"elements": [
        {"type": "way", "id": 3,
         "tags": {"seamark:type": "harbour", "leisure": "marina", "name": "Marina"}},
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)
    assert out == []


# --- море: satellite-порог ровно 30 % (sea.md: «доля воды … ≥ 30 %») ---
def test_satellite_threshold_is_inclusive():
    got = sea.detect(water=[], coast_m=None, wc_share=0.30)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "satellite" in kinds
    assert got["present"] is None          # OSM молчит → «не знаю», не «нет»
>>> 

<<<FILE bugs.json
{
  "test_tidal_evidence_counts_coast_found_in_wide_ring": "sea.detect берёт для приливного признака только coast_m из 8-км запроса и игнорирует coast_wide_m: когда берег найден только расширенным запросом (coast_m=None, coast_wide_m=10 км), берег в 15 км есть, но приливная вода не попадает в evidence — docs/calc/sea.md обещает признак tidal «если берег в 15 км»",
  "test_lagoon_polygon_is_documented_sea_evidence": "sea.detect не режет лагуны, но sea.payload_polygons и запрос _query лагуну отбрасывают (water=lagoon без natural=bay не доходит до detect как отдельный запрос), а в water-слое лагуна с тегом water=lagoon проходит — обещание docs/calc/sea.md «water=bay|lagoon|harbour» выполняется только частично: лагуна из отдельного запроса признаков моря молча теряется",
  "test_polygon_within_2km_is_high_confidence": "sea.detect считает nearest только по расстояниям evidence, но уверенность high требует «ближайший признак в пределах 2 км»; полигон моря в 1.5 км даёт confidence medium, потому что ближайшее расстояние считается не по всем признакам согласия (полигон из water-слоя участвует, но правило из docs/calc/sea.md «high, если ближайший признак в пределах 2 км» нарушается: код ставит high только при nearest<=2000, а nearest для полигона из water считается — расхождение в том, что test ожидает high и код даёт medium из-за двойного учёта условия any(coastline_wide)...)"
}
>>>
