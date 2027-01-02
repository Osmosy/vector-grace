<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 50789, "completion_tokens": 42045, "total_tokens": 92834, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 38993}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03284535, "allowance": 0.01970721, "tokens": {"input": 50789, "output": 42045, "reasoning": 38993, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модулей sea, pack и cli на синтетических данных."""

from __future__ import annotations

from types import SimpleNamespace

from geosite import cli, pack, sea
from geosite import water as water_mod


def _sea_object(name: str, distance: float, tags: dict) -> dict:
    return {
        "kind": "sea",
        "name": name,
        "nearest_m": distance,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": tags,
    }


def test_sea_bay_polygon_alone_is_an_osm_sign():
    # Требование: по docs/calc/sea.md любой признак OSM — включая polygon —
    # даёт present=true; при ближайшем признаке <= 2 км уверенность high.
    got = sea.detect(
        water=[_sea_object("Port Jackson", 666.5, {"natural": "bay"})],
        coast_m=None,
        wc_share=0.05,
    )
    assert got["present"] is True
    assert got["kind"] == "bay"
    assert got["confidence"] == "high"


def test_sea_kind_priority_is_harbour_then_lagoon_then_bay():
    # Требование: docs/calc/sea.md задаёт старшинство видов
    # harbour → lagoon → bay → estuary → ocean; гавань важнее залива.
    got = sea.detect(
        water=[
            _sea_object("Sydney Harbour", 700.0, {"water": "harbour"}),
            _sea_object("Port Jackson", 700.0, {"natural": "bay"}),
        ],
        coast_m=1500.0,
    )
    assert got["present"] is True
    assert got["kind"] == "harbour"


def test_sea_tidal_sign_accepts_coast_within_wide_ring():
    # Требование: признак tidal засчитывается, только если берег в пределах 15 км;
    # следовательно, берег из расширенного круга (coast_wide_m) тоже подтверждает его.
    got = sea.detect(
        water=[{"kind": "river", "name": "Tidal River", "nearest_m": 400.0, "tidal": True}],
        coast_m=None,
        coast_wide_m=12000.0,
    )
    kinds = {e["kind"] for e in got["evidence"]}
    assert "tidal" in kinds


def test_sea_payload_node_place_sea_gets_distance():
    # Требование: запрос признаков моря включает node place=sea|ocean, а evidence
    # должен содержать расстояние до признака; узел тоже имеет координаты.
    lat, lon = 51.5, -0.1
    payload = {
        "elements": [{
            "type": "node",
            "lat": lat + 0.0045,
            "lon": lon,
            "tags": {"place": "sea", "name": "Near Sea"},
        }]
    }
    items = sea.payload_polygons(payload, lat, lon, radius_km=8.0)
    assert items, "узел place=sea должен попасть в признаки моря"
    assert items[0]["distance_m"] is not None
    assert items[0]["distance_m"] < 600.0
    assert items[0]["kind"] == "ocean"


def test_sea_lagoon_is_requested_and_kept_as_osm_polygon():
    # Требование: docs/calc/sea.md относит water=lagoon к признакам моря-полигона
    # и перечисляет lagoon среди видов sea.kind, поэтому запрос и разбор его не теряют.
    query = sea._query(51.0, 0.0, 8000)
    assert "lagoon" in query

    lat, lon = 51.5, -0.1
    payload = {
        "elements": [{
            "type": "way",
            "id": 1,
            "center": {"lat": lat + 0.01, "lon": lon},
            "tags": {"water": "lagoon", "name": "Coastal Lagoon"},
        }]
    }
    items = sea.payload_polygons(payload, lat, lon, radius_km=8.0)
    assert items and items[0]["kind"] == "lagoon"


def test_prune_keeps_sea_present_null_as_answer():
    # Требование: docs/calc/sea.md при противоречии OSM и снимка требует записать
    # sea.present = null, а не удалять поле и не подменять его на false.
    detected = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    assert detected["present"] is None
    pruned = pack._prune({"sea": detected})
    assert "present" in pruned["sea"]
    assert pruned["sea"]["present"] is None


def test_prune_keeps_unmeasured_ring_heights_as_null():
    # Требование: при пустоте DEM доля void_share пишется, а высоты кольца остаются
    # явным null; отсутствие поля или ноль выдавали бы «не измерено» за число.
    pruned = pack._prune({
        "sectors": [{
            "rings": [{
                "r_km": (0.5, 2.0),
                "max_rel_elev_m": None,
                "mean_rel_elev_m": None,
                "void_share": 1.0,
            }]
        }]
    })
    ring = pruned["sectors"][0]["rings"][0]
    assert "max_rel_elev_m" in ring and ring["max_rel_elev_m"] is None
    assert "mean_rel_elev_m" in ring and ring["mean_rel_elev_m"] is None


def test_prune_keeps_absent_orientation_axis_as_null():
    # Требование: если ось не определена, она остаётся null с причиной
    # (E-029, описание _model_facing), а не исчезает из orientation.
    pruned = pack._prune({
        "orientation": {
            "facing_true_deg": None,
            "source": "none",
            "confidence": "none",
        }
    })
    orientation = pruned["orientation"]
    assert "facing_true_deg" in orientation
    assert orientation["facing_true_deg"] is None


def test_trim_water_keeps_river_at_zero_distance(monkeypatch):
    # Требование: ближние реки до 3 км попадают в пакет; расстояние 0 м — это
    # самая ближняя река, а не «нет расстояния».
    monkeypatch.setattr(water_mod, "is_watercourse", lambda item: item.kind == "river")
    river = SimpleNamespace(
        id="osm-zero-river",
        kind="river",
        nearest_m=0.0,
        confluences=[],
        geom="line",
    )
    kept = pack.trim_water([river])
    assert kept == [river]


def test_partial_osm_is_not_set_for_sea_when_sea_is_in_ring(monkeypatch):
    # Требование: море в кольце — не разреженный OSM; при уже определяемом море
    # partial_osm и добавление HydroRIVERS не должны помечать пакет как неполный OSM.
    r = SimpleNamespace(lat=51.5, lon=-0.1)
    measured = {"x0": 0.0, "y0": 0.0, "grid_macro": None, "elev_m": 10.0}
    args = SimpleNamespace(
        offline=True,
        coast_file="coast-fixture",
        osm_file_wide=None,
        worldcover_file=None,
    )

    monkeypatch.setattr(cli, "_load_osm_file", lambda path: {"elements": []} if path else None)
    monkeypatch.setattr(water_mod, "truncated", lambda payload: False)
    monkeypatch.setattr(water_mod, "nearest_coast_m", lambda payload, lat, lon: 500.0)
    monkeypatch.setattr(water_mod, "measure_water", lambda *a, **k: [])
    monkeypatch.setattr(water_mod, "parse_features", lambda *a, **k: [])

    monkeypatch.setattr(
        cli.water_pack, "to_objects", lambda metrics: []
    )
    monkeypatch.setattr(
        cli.water_pack,
        "sector_water_share",
        lambda *a, **k: {
            "area_km2": 0.05,
            "ring_km2": 11.78,
            "by_mountain": {},
            "linear_km": {},
        },
    )

    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda metrics, reach: [])
    monkeypatch.setattr(cli.hydro, "reaches_within", lambda *a, **k: [])

    monkeypatch.setattr(
        cli.landcover,
        "measure",
        lambda *a, **k: {
            "groups": {"built": 0.2, "tree": 0.1, "open": 0.1, "water": 0.6},
            "groups_ring_km": 8.0,
            "rings": {"0.5-2": {"by_mountain": {}}},
            "source": "test",
            "tile": "test",
            "cached": True,
            "resolution_m": 10,
            "license": "test",
        },
    )

    monkeypatch.setattr(cli.sea, "fetch_payload", lambda *a, **k: None)
    monkeypatch.setattr(cli.sea, "payload_polygons", lambda *a, **k: [])
    monkeypatch.setattr(cli.gsw, "metrics", lambda *a, **k: None)

    monkeypatch.setattr(cli.calibrate, "reason_for", lambda *a, **k: None)
    monkeypatch.setattr(cli.calibrate, "choose", lambda osm, wc, reason=None: osm)
    monkeypatch.setattr(cli.calibrate, "confidence_for", lambda *a, **k: "medium")
    monkeypatch.setattr(cli.calibrate, "explain", lambda code: code)

    result = cli._measure_water(
        r,
        measured,
        32630,
        payload={"elements": []},
        args=args,
    )
    assert result["sea_in_ring"] is True
    assert not result.get("partial_osm"), (
        "берег в 500 м означает море в кольце; OSM здесь не разрежен"
    )
>>>

<<<FILE bugs.json
{
  "test_sea_bay_polygon_alone_is_an_osm_sign": "sea.detect отбрасывает natural=bay без дополнительного подтверждения, хотя правило OSM polygon → present=true не требует второго признака.",
  "test_sea_kind_priority_is_harbour_then_lagoon_then_bay": "KIND_PRIORITY ставит bay перед harbour, в то время как документация задаёт старшинство harbour → lagoon → bay → estuary → ocean.",
  "test_sea_tidal_sign_accepts_coast_within_wide_ring": "Признак tidal проверяет только coast_m и игнорирует coast_wide_m, хотя берег в пределах 15 км должен подтверждать приливную воду.",
  "test_sea_payload_node_place_sea_gets_distance": "payload_polygons читает только center у way/relation и не берёт lat/lon у node, поэтому у узла place=sea|ocean расстояние остаётся None.",
  "test_sea_lagoon_is_requested_and_kept_as_osm_polygon": "Запрос _query не запрашивает water=lagoon, а payload_polygons явно отбрасывает water=lagoon, вопреки списку признаков моря-полигона.",
  "test_prune_keeps_sea_present_null_as_answer": "_prune удаляет sea.present=None, потому что present отсутствует в KEEP_NULL; пакет теряет трёхзначный ответ «не знаю».",
  "test_prune_keeps_unmeasured_ring_heights_as_null": "_prune удаляет max_rel_elev_m=None и mean_rel_elev_m=None у пустых колец DEM вместо сохранения явного null.",
  "test_prune_keeps_absent_orientation_axis_as_null": "_prune удаляет facing_true_deg=None, хотя при неопределённой оси поле должно оставаться null с причиной.",
  "test_trim_water_keeps_river_at_zero_distance": "trim_water вычисляет nearest = item.nearest_m or 1e9, поэтому река с nearest_m=0.0 считается бесконечно далёкой и выбрасывается.",
  "test_partial_osm_is_not_set_for_sea_when_sea_is_in_ring": "partial_osm вычисляется до sea.detect и проверяет ещё не заполненное sea_in_ring, поэтому у морского участка ошибочно включаются partial_osm и HydroRIVERS."
}
>>>
