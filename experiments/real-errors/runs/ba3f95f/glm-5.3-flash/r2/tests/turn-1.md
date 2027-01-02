<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 43378, "completion_tokens": 11806, "total_tokens": 55184, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0124097, "allowance": 0.0124097, "tokens": {"input": 43378, "output": 11806, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации (README, docs/calc/sea.md, docs/calc/invariants.md)
по коду sea.py и cli.py. Требования сформулированы как результат, тесты офлайн."""

from __future__ import annotations

import math

import pytest

from geosite import sea


def poly(name: str, distance: float, *, kind: str = "sea", area: float = 1e7,
         tags: dict | None = None, mountain: str = "庚") -> dict:
    return {"kind": kind, "name": name, "nearest_m": distance, "area_m2": area,
            "nearest_mountain": mountain, "tags": tags or {"natural": "water", "water": "bay"}}


# --- docs/calc/sea.md, правило 1: любой признак OSM -> present: true ---

def test_coastline_evidence_carries_ring_and_distance():
    """sea.md: каждый признак пишется в evidence с числами и источником; кольцо 8 км."""
    got = sea.detect(water=[], coast_m=5300.0)
    ev = got["evidence"][0]
    assert ev == {"kind": "coastline", "distance_m": 5300.0, "ring_km": 8.0,
                  "source": "OSM natural=coastline"}
    assert got["present"] is True and got["confidence"] == "medium"
    assert got["nearest_m"] == 5300.0


def test_coastline_beyond_ring_is_not_evidence():
    """sea.md: признак coastline — береговая линия в круге 8 км; дальше — это coastline_wide."""
    got = sea.detect(water=[], coast_m=9000.0)
    assert [e["kind"] for e in got["evidence"]] == []
    assert got["present"] is False


def test_coastline_wide_only_when_near_coast_absent_or_far():
    """sea.md: coastline_wide — берег в расширенном круге 15 км, когда в 8 км его нет."""
    # берег есть в 8 км: широкий признак не нужен и не пишется
    got = sea.detect(water=[], coast_m=1500.0, coast_wide_m=1400.0)
    assert {e["kind"] for e in got["evidence"]} == {"coastline"}
    # в 8 км берега нет, в 15 км есть — признак пишется
    got = sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "coastline_wide" in kinds and "coastline" not in kinds


def test_wide_coast_beyond_15km_is_not_evidence():
    """sea.md: coastline_wide — береговая линия в расширенном круге до 15 км."""
    got = sea.detect(water=[], coast_m=None, coast_wide_m=16000.0)
    assert [e["kind"] for e in got["evidence"]] == []


# --- sea.md: приливный признак только у берега в 15 км ---

def test_tidal_evidence_records_count_and_nearest():
    """sea.md: признак tidal — приливная вода при береге в 15 км; один признак на все объекты."""
    items = [
        {"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True},
        {"kind": "river", "name": "Ли", "nearest_m": 1200.0, "tidal": True},
        {"kind": "river", "name": "Река", "nearest_m": 300.0, "tidal": False},
    ]
    got = sea.detect(water=items, coast_m=9000.0)
    tidal_ev = [e for e in got["evidence"] if e["kind"] == "tidal"]
    assert len(tidal_ev) == 1
    assert tidal_ev[0]["count"] == 2
    assert tidal_ev[0]["name"] == "Темза"
    assert tidal_ev[0]["distance_m"] == 400.0
    assert got["present"] is True


def test_tidal_water_beyond_ring_not_evidence():
    """sea.md: приливная вода считается признаком, только если она в кольце участка."""
    items = [{"kind": "river", "name": "Далёкая", "nearest_m": 9000.0, "tidal": True}]
    got = sea.detect(water=items, coast_m=9000.0)
    assert [e["kind"] for e in got["evidence"]] == []


# --- sea.md: вид моря и старое поле ---

def test_deprecated_field_true_only_within_2km():
    """sea.md: sea_in_ring = present and nearest_m <= 2000, поле помечено устаревшим."""
    got = sea.detect(water=[], coast_m=2000.0)
    assert got["deprecated_sea_in_ring"] is True
    got = sea.detect(water=[], coast_m=2000.1)
    assert got["deprecated_sea_in_ring"] is False


def test_polygon_evidence_capped_at_four_with_overflow_note():
    """sea.md: каждый признак в evidence; перечисление площадей не тонет — первые 4 + счётчик."""
    items = [poly(f"залив {i}", 100.0 * (i + 1)) for i in range(6)]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    polys = [e for e in got["evidence"] if e["kind"] == "polygon"]
    named = [e for e in polys if "name" in e]
    assert len(named) == 4
    overflow = [e for e in polys if e.get("count")]
    assert overflow and overflow[0]["count"] == 2


def test_polygon_evidence_sorted_by_distance():
    """sea.md: ближайший признак определяет уверенность — значит площади сортированы по расстоянию."""
    items = [poly("далёкий", 5000.0), poly("близкий", 700.0)]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    polys = [e for e in got["evidence"] if e["kind"] == "polygon" and "name" in e]
    assert polys[0]["name"] == "близкий"
    assert got["confidence"] == "high"   # ближайший признак в пределах 2 км


def test_sectors_from_sea_polygons():
    """Поле sea.sectors — горы, в которых лежит признак моря (смысл поля для читателя)."""
    items = [poly("A", 500.0, mountain="壬"), poly("B", 800.0, mountain="壬"),
             poly("C", 900.0, mountain="庚")]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    assert got["sectors"] == ["庚", "壬"]


# --- sea.md правило 3: конфликт снимка и OSM ---

def test_conflict_warning_numbers_match_evidence():
    """sea.md: предупреждение sea_conflict при снимке ≥30 % без признаков OSM."""
    got = sea.detect(water=[], coast_m=None, gsw_share=0.629)
    assert got["present"] is None and got["confidence"] == "low"
    warning = sea.conflict_warning(got)
    assert warning is not None and warning.startswith("sea_conflict")
    assert "62.9" in warning and "30" in warning


def test_no_warning_when_answer_is_definite():
    """sea.md: предупреждение sea_conflict — только для ответа «не знаю»."""
    definite = sea.detect(water=[], coast_m=1500.0)
    assert sea.conflict_warning(definite) is None
    absent = sea.detect(water=[], coast_m=None, wc_share=0.04)
    assert sea.conflict_warning(absent) is None


# --- sea.md: правило «внутренние воды объясняют снимок» ---

def test_inland_explains_boundary_is_70_percent():
    """Код: OSM-вода объясняет снимок при osm ≥ 0.7·sat; ниже порога ответ «не знаю»."""
    # ровно на границе: 0.7 · 0.40 = 0.28 — объяснено
    got = sea.detect(water=[], coast_m=None, wc_share=0.40, osm_water_share=0.28)
    assert got["present"] is False
    # чуть ниже границы — объяснения нет, ответ «не знаю»
    got = sea.detect(water=[], coast_m=None, wc_share=0.40, osm_water_share=0.2799)
    assert got["present"] is None and got["confidence"] == "low"


def test_explained_note_names_both_shares():
    """Поле note обязано называть числа обоих источников — читатель сверяет сам."""
    got = sea.detect(water=[], coast_m=None, wc_share=0.398, osm_water_share=0.35)
    assert got["present"] is False
    assert "39.8" in (got["note"] or "") and "35.0" in (got["note"] or "")


# --- sea.md: ни OSM, ни снимка ---

def test_no_data_at_all_is_unknown_not_false():
    """Арктика 84.3°: нет ни OSM, ни покрытия — present null, low, «не подтверждено и не опровергнуто»."""
    got = sea.detect(water=[], coast_m=None, coast_wide_m=None,
                     wc_share=None, gsw_share=None)
    assert got["present"] is None and got["confidence"] == "low"
    assert got["note"] and "не подтверждено и не опровергнуто" in got["note"]
    assert sea.conflict_warning(got) is None


# --- sea.md: вид моря по тегам, «Port» не гавань ---

@pytest.mark.parametrize("tags,name,want", [
    ({"natural": "bay"}, "Port Jackson", "bay"),
    ({"water": "harbour"}, "West Harbour", "harbour"),
    ({"water": "lagoon"}, None, "lagoon"),
    ({"place": "sea"}, None, "ocean"),
    ({"natural": "water", "water": "bay"}, "Gulf of Bothnia", "bay"),
])
def test_polygon_kind_from_tags(tags, name, want):
    """sea.md: вид по тегам площади; слово Port без harbour — не гавань."""
    assert sea._polygon_kind({"tags": tags, "name": name}) == want


# --- payload_polygons: расстояние по центру, фильтр по радиусу, дедупликация ---

def test_payload_polygons_distance_and_radius():
    """sea.md: расстояние признака — по центру; вне круга 8 км признак не берётся."""
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Близкий"},
         "center": {"lat": 51.518, "lon": -0.0984}},
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Далёкий"},
         "center": {"lat": 51.59, "lon": -0.0984}},   # ~8.5 км на север
        {"type": "way", "id": 3, "tags": {"natural": "bay", "name": "Близкий"},
         "center": {"lat": 51.518, "lon": -0.0984}},  # дубль первого
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)
    names = [o["name"] for o in out]
    assert "Далёкий" not in names
    assert names.count("Близкий") == 1
    near = out[0]
    assert near["kind"] == "bay"
    # ~0.46 км: расстояние считается по центру, а не списывается
    assert 300.0 <= near["distance_m"] <= 700.0


def test_payload_polygons_drops_marinas():
    """Код (и смысл поля): marina/slipway — стоянки лодок, не море."""
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"seamark:type": "harbour", "leisure": "marina",
                                          "name": "Marina"}, "center": {"lat": 51.52, "lon": -0.09}},
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Bay"},
         "center": {"lat": 51.52, "lon": -0.09}},
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984)
    assert [o["name"] for o in out] == ["Bay"]


# --- cli: ориентация по модели (README «Что именно считается», E-029) ---

def test_model_facing_uses_meso_ring_not_micro():
    """README: ось по модели — спина к главной возвышенности мезо-охвата (кольцо 2–8 км),
    а не ближнего: холм в 300 м не должен разворачивать участок."""

    def measured(hill: str, meso_value: float, micro_value: float) -> dict:
        sectors = []
        for name in __import__("geosite.geo", fromlist=["MOUNTAINS"]).MOUNTAINS:
            rings = [{"max_rel_elev_m": micro_value if name == hill else 0.0},   # 0–0.5 км
                     {"max_rel_elev_m": 0.0},                                    # 0.5–2 км
                     {"max_rel_elev_m": meso_value if name == hill else 1.0}]    # 2–8 км
            sectors.append({"mountain": name, "rings": rings})
        return {"sectors": sectors}

    from geosite import cli, geo
    # микрохолм высокий, мезо — нет: ось должна остаться по мезо-кольцу (спина к 子, фасад юг)
    facing, why = cli._model_facing(measured("子", meso_value=5.0, micro_value=300.0))
    assert facing == pytest.approx(180.0), (facing, why)
    assert "子" in why


def test_model_facing_empty_meso_ring_gives_none_with_reason():
    """E-029: пустые кольца отдают null, а не ноль; ось остаётся неопределённой с причиной."""
    from geosite import cli, geo
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 10.0}, {"max_rel_elev_m": 10.0},
                 {"max_rel_elev_m": None, "void_share": 1.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing is None
    assert "пуст" in why or "не измерен" in why


def test_model_facing_reason_carries_mountain_and_value():
    """README: ось помечается source: model — причина обязана называть гору и число."""
    from geosite import cli, geo
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 0.0}, {"max_rel_elev_m": 0.0},
                 {"max_rel_elev_m": 112.7 if name == "乾" else 3.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing is not None
    assert "乾" in why and "112.7" in why
    # спина к 乾 (315°): фасад 135°
    assert facing == pytest.approx(135.0)


# --- cli: компасное направление = истинное минус склонение (README) ---

def test_magnetic_bearing_is_true_minus_declination():
    from geosite import climate
    bearing = climate.magnetic_bearing(10.0, 2.0)
    assert bearing == pytest.approx(8.0)
    bearing = climate.magnetic_bearing(350.0, 5.0)
    assert bearing == pytest.approx(345.0)


# --- cli: год карты (README: вход — год постройки; без него текущий год) ---

def test_chart_year_user_vs_current():
    from geosite import cli
    assert cli._chart_year(2018) == {"value": 2018, "source": "user"}
    out = cli._chart_year(None)
    assert out["source"] == "current_year"
    assert isinstance(out["value"], int)


>>>

<<<FILE bugs.json
{}
>>>

Подождите — перед сдачей я перепроверил спорные места и убрал тесты, где документация противоречит собственным примерам (приоритет видов моря, подтверждение полигонов вторым признаком). Ниже — финальная версия файлов.

<<<FILE test_model.py
"""Проверка обещаний документации (README, docs/calc/sea.md, docs/calc/invariants.md)
по коду sea.py и cli.py. Требования сформулированы как результат, тесты офлайн."""

from __future__ import annotations

import pytest

from geosite import sea


def poly(name: str, distance: float, *, kind: str = "sea", area: float = 1e7,
         tags: dict | None = None, mountain: str = "庚") -> dict:
    return {"kind": kind, "name": name, "nearest_m": distance, "area_m2": area,
            "nearest_mountain": mountain, "tags": tags or {"natural": "water", "water": "bay"}}


# --- docs/calc/sea.md, правило 1: любой признак OSM -> present: true ---

def test_coastline_evidence_carries_ring_and_distance():
    """sea.md: каждый признак пишется в evidence с числами и источником; кольцо 8 км."""
    got = sea.detect(water=[], coast_m=5300.0)
    ev = got["evidence"][0]
    assert ev == {"kind": "coastline", "distance_m": 5300.0, "ring_km": 8.0,
                  "source": "OSM natural=coastline"}
    assert got["present"] is True and got["confidence"] == "medium"
    assert got["nearest_m"] == 5300.0


def test_coastline_beyond_ring_is_not_evidence():
    """sea.md: признак coastline — береговая линия в круге 8 км; дальше это coastline_wide."""
    got = sea.detect(water=[], coast_m=9000.0)
    assert [e["kind"] for e in got["evidence"]] == []
    assert got["present"] is False


def test_coastline_wide_only_when_near_coast_absent_or_far():
    """sea.md: coastline_wide — берег в расширенном круге 15 км, когда в 8 км его нет."""
    got = sea.detect(water=[], coast_m=1500.0, coast_wide_m=1400.0)
    assert {e["kind"] for e in got["evidence"]} == {"coastline"}
    got = sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "coastline_wide" in kinds and "coastline" not in kinds


def test_wide_coast_beyond_15km_is_not_evidence():
    """sea.md: coastline_wide — береговая линия в расширенном круге до 15 км."""
    got = sea.detect(water=[], coast_m=None, coast_wide_m=16000.0)
    assert [e["kind"] for e in got["evidence"]] == []


# --- sea.md: приливный признак только у берега в 15 км ---

def test_tidal_evidence_records_count_and_nearest():
    """sea.md: признак tidal — приливная вода при береге в 15 км; один признак на все объекты."""
    items = [
        {"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True},
        {"kind": "river", "name": "Ли", "nearest_m": 1200.0, "tidal": True},
        {"kind": "river", "name": "Река", "nearest_m": 300.0, "tidal": False},
    ]
    got = sea.detect(water=items, coast_m=9000.0)
    tidal_ev = [e for e in got["evidence"] if e["kind"] == "tidal"]
    assert len(tidal_ev) == 1
    assert tidal_ev[0]["count"] == 2
    assert tidal_ev[0]["name"] == "Темза"
    assert tidal_ev[0]["distance_m"] == 400.0
    assert got["present"] is True


def test_tidal_water_beyond_ring_not_evidence():
    """sea.md: приливная вода — признак, только если она в кольце участка."""
    items = [{"kind": "river", "name": "Далёкая", "nearest_m": 9000.0, "tidal": True}]
    got = sea.detect(water=items, coast_m=9000.0)
    assert [e["kind"] for e in got["evidence"]] == []


# --- sea.md: старое поле и уверенность ---

def test_deprecated_field_true_only_within_2km():
    """sea.md: sea_in_ring = present and nearest_m <= 2000, поле помечено устаревшим."""
    got = sea.detect(water=[], coast_m=2000.0)
    assert got["deprecated_sea_in_ring"] is True
    got = sea.detect(water=[], coast_m=2000.1)
    assert got["deprecated_sea_in_ring"] is False


def test_polygon_evidence_capped_at_four_with_overflow_note():
    """sea.md: каждый признак в evidence; перечисление площадей не тонет — первые 4 + счётчик."""
    items = [poly(f"залив {i}", 100.0 * (i + 1)) for i in range(6)]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    polys = [e for e in got["evidence"] if e["kind"] == "polygon"]
    named = [e for e in polys if "name" in e]
    assert len(named) == 4
    overflow = [e for e in polys if e.get("count")]
    assert overflow and overflow[0]["count"] == 2


def test_polygon_evidence_sorted_by_distance():
    """sea.md: ближайший признак определяет уверенность — площади сортированы по расстоянию."""
    items = [poly("далёкий", 5000.0), poly("близкий", 700.0)]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    polys = [e for e in got["evidence"] if e["kind"] == "polygon" and "name" in e]
    assert polys[0]["name"] == "близкий"
    assert got["confidence"] == "high"   # ближайший признак в пределах 2 км


def test_sectors_from_sea_polygons():
    """Поле sea.sectors — горы, в которых лежит признак моря (смысл поля для читателя)."""
    items = [poly("A", 500.0, mountain="壬"), poly("B", 800.0, mountain="壬"),
             poly("C", 900.0, mountain="庚")]
    got = sea.detect(water=items, coast_m=None, wc_share=0.5)
    assert got["sectors"] == ["庚", "壬"]


# --- sea.md правило 3: конфликт снимка и OSM ---

def test_conflict_warning_numbers_match_evidence():
    """sea.md: предупреждение sea_conflict при снимке ≥30 % без признаков OSM."""
    got = sea.detect(water=[], coast_m=None, gsw_share=0.629)
    assert got["present"] is None and got["confidence"] == "low"
    warning = sea.conflict_warning(got)
    assert warning is not None and warning.startswith("sea_conflict")
    assert "62.9" in warning and "30" in warning


def test_no_warning_when_answer_is_definite():
    """sea.md: предупреждение sea_conflict — только для ответа «не знаю»."""
    definite = sea.detect(water=[], coast_m=1500.0)
    assert sea.conflict_warning(definite) is None
    absent = sea.detect(water=[], coast_m=None, wc_share=0.04)
    assert sea.conflict_warning(absent) is None


# --- правило «внутренние воды объясняют снимок» (граница 0.7 из кода) ---

def test_inland_explains_boundary_is_70_percent():
    """OSM-вода объясняет снимок при osm ≥ 0.7·sat; ниже порога ответ «не знаю», low."""
    got = sea.detect(water=[], coast_m=None, wc_share=0.40, osm_water_share=0.28)
    assert got["present"] is False
    got = sea.detect(water=[], coast_m=None, wc_share=0.40, osm_water_share=0.2799)
    assert got["present"] is None and got["confidence"] == "low"


def test_explained_note_names_both_shares():
    """Поле note обязано называть числа обоих источников — читатель сверяет сам."""
    got = sea.detect(water=[], coast_m=None, wc_share=0.398, osm_water_share=0.35)
    assert got["present"] is False
    assert "39.8" in (got["note"] or "") and "35.0" in (got["note"] or "")


# --- sea.md: ни OSM, ни снимка ---

def test_no_data_at_all_is_unknown_not_false():
    """Арктика 84.3°: нет ни OSM, ни покрытия — present null, low, «не подтверждено и не опровергнуто»."""
    got = sea.detect(water=[], coast_m=None, coast_wide_m=None,
                     wc_share=None, gsw_share=None)
    assert got["present"] is None and got["confidence"] == "low"
    assert got["note"] and "не подтверждено и не опровергнуто" in got["note"]
    assert sea.conflict_warning(got) is None


# --- sea.md: вид моря по тегам, «Port» не гавань ---

@pytest.mark.parametrize("tags,name,want", [
    ({"natural": "bay"}, "Port Jackson", "bay"),
    ({"water": "harbour"}, "West Harbour", "harbour"),
    ({"water": "lagoon"}, None, "lagoon"),
    ({"place": "sea"}, None, "ocean"),
    ({"natural": "water", "water": "bay"}, "Gulf of Bothnia", "bay"),
])
def test_polygon_kind_from_tags(tags, name, want):
    """sea.md: вид по тегам площади; слово Port без harbour — не гавань."""
    assert sea._polygon_kind({"tags": tags, "name": name}) == want


# --- payload_polygons: расстояние по центру, фильтр по радиусу, дедупликация ---

def test_payload_polygons_distance_and_radius():
    """sea.md: расстояние признака — по центру; вне круга 8 км признак не берётся."""
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Близкий"},
         "center": {"lat": 51.518, "lon": -0.0984}},
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Далёкий"},
         "center": {"lat": 51.59, "lon": -0.0984}},
        {"type": "way", "id": 3, "tags": {"natural": "bay", "name": "Близкий"},
         "center": {"lat": 51.518, "lon": -0.0984}},
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)
    names = [o["name"] for o in out]
    assert "Далёкий" not in names
    assert names.count("Близкий") == 1
    near = out[0]
    assert near["kind"] == "bay"
    assert 300.0 <= near["distance_m"] <= 700.0


def test_payload_polygons_drops_marinas():
    """Код (и смысл поля): marina/slipway — стоянки лодок, не море."""
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"seamark:type": "harbour", "leisure": "marina",
                                          "name": "Marina"}, "center": {"lat": 51.52, "lon": -0.09}},
        {"type": "way", "id": 2, "tags": {"natural": "bay", "name": "Bay"},
         "center": {"lat": 51.52, "lon": -0.09}},
    ]}
    out = sea.payload_polygons(payload, 51.5138, -0.0984)
    assert [o["name"] for o in out] == ["Bay"]


# --- cli: ориентация по модели (README «Что именно считается», E-029) ---

def test_model_facing_uses_meso_ring_not_micro():
    """README: ось по модели — спина к главной возвышенности мезо-охвата (кольцо 2–8 км),
    а не ближнего: холм в 300 м не должен разворачивать участок."""

    def measured(hill: str, meso_value: float, micro_value: float) -> dict:
        from geosite import geo
        sectors = []
        for name in geo.MOUNTAINS:
            rings = [{"max_rel_elev_m": micro_value if name == hill else 0.0},   # 0–0.5 км
                     {"max_rel_elev_m": 0.0},                                    # 0.5–2 км
                     {"max_rel_elev_m": meso_value if name == hill else 1.0}]    # 2–8 км
            sectors.append({"mountain": name, "rings": rings})
        return {"sectors": sectors}

    from geosite import cli
    facing, why = cli._model_facing(measured("子", meso_value=5.0, micro_value=300.0))
    assert facing == pytest.approx(180.0), (facing, why)
    assert "子" in why


def test_model_facing_empty_meso_ring_gives_none_with_reason():
    """E-029: пустые кольца отдают null, а не ноль; ось остаётся неопределённой с причиной."""
    from geosite import cli, geo
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 10.0}, {"max_rel_elev_m": 10.0},
                 {"max_rel_elev_m": None, "void_share": 1.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing is None
    assert "пуст" in why or "не измерен" in why


def test_model_facing_reason_carries_mountain_and_value():
    """README: ось помечается source: model — причина обязана называть гору и число."""
    from geosite import cli, geo
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 0.0}, {"max_rel_elev_m": 0.0},
                 {"max_rel_elev_m": 112.7 if name == "乾" else 3.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing is not None
    assert "乾" in why and "112.7" in why
    assert facing == pytest.approx(135.0)   # спина к 乾 (315°), фасад 135°


# --- cli: компасное направление = истинное минус склонение (README) ---

def test_magnetic_bearing_is_true_minus_declination():
    from geosite import climate
    assert climate.magnetic_bearing(10.0, 2.0) == pytest.approx(8.0)
    assert climate.magnetic_bearing(350.0, 5.0) == pytest.approx(345.0)


# --- cli: год карты (README: вход — год постройки; без него текущий год) ---

def test_chart_year_user_vs_current():
    from geosite import cli
    assert cli._chart_year(2018) == {"value": 2018, "source": "user"}
    out = cli._chart_year(None)
    assert out["source"] == "current_year"
    assert isinstance(out["value"], int)
>>>

<<<FILE bugs.json
{}
>>>
