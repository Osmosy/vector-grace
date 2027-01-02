<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 50699, "completion_tokens": 7137, "total_tokens": 57836, "prompt_tokens_details": {"cached_tokens": 47040}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00552855, "allowance": 0.00552855, "tokens": {"input": 3659, "output": 7137, "reasoning": 4096, "cache_read": 47040, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации против кода: море (docs/calc/sea.md), пакет (pack.py)."""

from __future__ import annotations

from types import SimpleNamespace

from geosite import sea
from geosite.pack import trim_water


def _water_obj(kind="river", name="Река", nearest=500.0, tidal=None, geom="line",
               confluences=()):
    return SimpleNamespace(kind=kind, name=name, nearest_m=nearest, tidal=tidal,
                           geom=geom, confluences=list(confluences))


# --- море: правила согласия из docs/calc/sea.md ---

# sea.md, признак `coastline_wide`: «береговая линия в расширенном круге до 15 км»
# → present: true, confidence: medium. Берег найден только расширенным запросом
# (coast_m = None, coast_wide_m = 10 км) — море есть.
def test_wide_coastline_alone_is_sea():
    got = sea.detect(water=[], coast_m=None, coast_wide_m=10000.0)
    assert got["present"] is True
    assert got["confidence"] == "medium"
    assert "coastline_wide" in {e["kind"] for e in got["evidence"]}


# sea.md, признак `tidal`: «приливная вода (tidal=yes), только если берег в 15 км».
# Берег найден расширенным запросом (coast_wide_m = 14 км ≤ 15 км), в 8-км выборке его
# нет (coast_m = None). По документации приливная вода обязана стать признаком моря.
def test_tidal_evidence_when_coast_found_in_wide_ring():
    tidal = {"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}
    got = sea.detect(water=[tidal], coast_m=None, coast_wide_m=14000.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "tidal" in kinds, f"признаков нет: {sorted(kinds)}"
    assert got["present"] is True


# sea.md, признак `polygon`: «площадь воды с признаком моря: natural=bay,
# water=bay|lagoon|harbour…». Лагуна с тегом water=lagoon — признак моря по документации.
def test_lagoon_polygon_is_documented_sea_evidence():
    lagoon = {"kind": "sea", "name": "Laguna", "nearest_m": 900.0, "area_m2": 5e6,
              "tags": {"water": "lagoon"}}
    got = sea.detect(water=[lagoon], coast_m=1500.0)
    polygons = [e for e in got["evidence"] if e["kind"] == "polygon"]
    assert polygons, f"лагуна исчезла из evidence: {got['evidence']}"
    assert got["present"] is True


# sea.md: «есть любой признак OSM (coastline, polygon, tidal) → present: true.
# Уверенность high, если ближайший признак в пределах 2 км». Полигон моря natural=bay
# в 1.5 км при береге в 1.2 км: ближайший признак в пределах 2 км → high.
def test_polygon_within_2km_is_high_confidence():
    bay = {"kind": "sea", "name": "Bay", "nearest_m": 1500.0, "area_m2": 1e7,
           "tags": {"natural": "bay"}}
    got = sea.detect(water=[bay], coast_m=1200.0)
    assert got["present"] is True
    assert got["confidence"] == "high", got["confidence"]


# sea.md: «Гавань без берега рядом — это портовый бассейн, а не море» — но с берегом
# рядом гавань (water=harbour) является признаком и попадает в evidence.
def test_harbour_with_nearby_coast_is_evidence():
    harbour = {"kind": "sea", "name": "Westpoort", "nearest_m": 800.0, "area_m2": 2e6,
               "tags": {"water": "harbour"}}
    got = sea.detect(water=[harbour], coast_m=1200.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "polygon" in kinds, sorted(kinds)
    assert got["present"] is True


# sea.md: «приливная река в глубине материка» морем не становится — берега нет вовсе.
def test_tidal_water_without_any_coast_is_not_sea():
    tidal_river = {"kind": "river", "name": "Река", "nearest_m": 300.0, "tidal": True}
    got = sea.detect(water=[tidal_river], coast_m=None, coast_wide_m=None)
    assert got["present"] is False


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


# --- море: вид моря по старшинству (таблица живых проверок: Сидней с гаванью
# и заливом в кольце → «залив») ---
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


# --- море: «нет данных» не выдаётся за «моря нет» (sea.md, арктика 84.3°) ---

# Ни OSM-признаков, ни снимка: present обязан быть null, не false.
def test_no_data_at_all_is_unknown_not_false():
    got = sea.detect(water=[], coast_m=None, coast_wide_m=None)
    assert got["present"] is None
    assert got["confidence"] == "low"


# Снимок ниже порога 30 % есть, OSM молчит: законный present false.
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

# Элемент дальше радиуса отбрасывается: центр на 51.60 — это ~9.6 км от участка,
# за пределами кольца 8 км. Ближний (51.514, ~30 м) остаётся.
def test_payload_polygons_filter_by_radius():
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Near Bay"},
         "center": {"lat": 51.514, "lon": -0.098}},
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Far Bay"},
         "center": {"lat": 51.60, "lon": -0.098}},
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)
    names = {o["name"] for o in out}
    assert "Near Bay" in names
    assert "Far Bay" not in names


# Марины не море: seamark:type=harbour на стоянке без естественных тегов моря
# не должен попадать в признаки.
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


# --- пакет: trim_water (pack.py: «реки до 3 км попадают в пакет») ---

# Река на расстоянии 0 м (участок на берегу) обязана попасть в пакет: 0 ≤ 3000.
def test_river_at_zero_distance_is_kept():
    obj = _water_obj(nearest=0.0)
    kept = trim_water([obj])
    assert kept == [obj], "река в 0 м от участка выброшена из пакета"


# Река в 3 км — ровно на границе порога: обещано «реки до 3 км попадают в пакет».
def test_river_at_threshold_distance_is_kept():
    obj = _water_obj(nearest=3000.0)
    assert trim_water([obj]) == [obj]


# Река дальше порога без слияний не попадает в пакет — обратная сторона обещания.
def test_river_beyond_threshold_is_dropped():
    obj = _water_obj(nearest=3500.0)
    assert trim_water([obj]) == []


# Док и бассейн — именованная вода у участка, порог как у реки — 2 км (E-018).
def test_dock_kept_up_to_2km():
    dock = _water_obj(kind="dock", name="Basin", nearest=1800.0)
    assert trim_water([dock]) == [dock]
    far_dock = _water_obj(kind="dock", name="Basin", nearest=2500.0)
    assert trim_water([far_dock]) == []


# Объект с слияниями остаётся в пакете, даже если он дальше порогов:
# «Оставить в пакете … ближние реки, воду и все слияния».
def test_object_with_confluences_is_kept():
    obj = _water_obj(nearest=9000.0, confluences=[{"with": "osm-1"}])
    assert trim_water([obj]) == [obj]
>>>

<<<FILE bugs.json
{
  "test_river_at_zero_distance_is_kept": "pack.trim_water: порог проверяется как `item.nearest_m or 1e9`, поэтому честное расстояние 0 м (участок стоит на берегу реки) превращается в «очень далеко» и река выбрасывается из пакета. Нужно `1e9 if item.nearest_m is None else item.nearest_m`",
  "test_tidal_evidence_when_coast_found_in_wide_ring": "sea.detect: признак tidal по docs/calc/sea.md добавляется «только если берег в 15 км», но код проверяет `coast_m is not None and coast_m <= 15000` — то есть фактически требует берег в 8-км выборке и полностью игнорирует coast_wide_m (расширенный запрос до 15 км, который вызывающий код в cli._measure_water специально делает и передаёт). Когда берег найден только расширенным запросом (coast_m=None, coast_wide_m=14 км), приливная вода не попадает в evidence, хотя по документации обязана"
}
>>>
