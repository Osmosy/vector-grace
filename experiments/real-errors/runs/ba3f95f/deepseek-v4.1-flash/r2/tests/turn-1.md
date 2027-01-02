<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 46386, "completion_tokens": 40182, "total_tokens": 86568, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 36819}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03102947, "allowance": 0.01861768, "tokens": {"input": 46130, "output": 40182, "reasoning": 36819, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модулей `sea` и `cli` на синтетических входах.

Все тесты офлайн и не зависят друг от друга.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from geosite import cli, geo, sea


# Требование: приливная вода считается морским признаком, если береговая линия
# (в том числе найденная только в расширенном круге 15 км) находится в пределах 15 км.
def test_tidal_counts_with_wide_coast_only():
    water = [{"kind": "river", "name": "Tidal River", "nearest_m": 400.0, "tidal": True}]

    got = sea.detect(water=water, coast_m=None, coast_wide_m=9000.0)

    assert any(e["kind"] == "tidal" for e in got["evidence"]), got["evidence"]


# Требование: вид моря `estuary` различается по тегам и попадает в поле `sea.kind`.
def test_estuary_polygon_kind_is_estuary():
    water = [{
        "kind": "sea",
        "name": "Test Estuary",
        "nearest_m": 900.0,
        "area_m2": 2_000_000.0,
        "nearest_mountain": "庚",
        "tags": {"water": "estuary"},
    }]

    got = sea.detect(water=water, coast_m=900.0)

    assert got["present"] is True
    assert got["kind"] == "estuary", got


# Требование: любой OSM-признак моря, включая полигон natural=bay,
# даёт present=true по правилам согласия sea.md.
def test_bay_polygon_alone_is_sea():
    water = [{
        "kind": "sea",
        "name": "Named Bay",
        "nearest_m": 700.0,
        "area_m2": 1_500_000.0,
        "nearest_mountain": "庚",
        "tags": {"natural": "bay"},
    }]

    got = sea.detect(water=water, coast_m=None)

    assert got["present"] is True, got
    assert got["kind"] == "bay", got


# Требование: расстояние до найденной площади моря измеряется по её центру;
# для OSM-узла (node place=sea|ocean) его координаты и есть центр.
def test_payload_polygons_node_sea_has_distance():
    payload = {
        "elements": [{
            "type": "node",
            "id": 1,
            "lat": 51.5238,
            "lon": -0.0984,
            "tags": {"place": "sea", "name": "Near Sea"},
        }]
    }

    got = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)

    assert len(got) == 1, got
    assert got[0]["distance_m"] is pytest.approx(1113.0, abs=30.0), got[0]


# Требование: признаком морской площади служит тег water=lagoon
# (docs/calc/sea.md, таблица признаков).
def test_payload_polygons_keeps_documented_lagoon():
    payload = {
        "elements": [{
            "type": "way",
            "id": 2,
            "center": {"lat": 51.52, "lon": -0.09},
            "tags": {"water": "lagoon", "name": "Coastal Lagoon"},
        }]
    }

    got = sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)

    assert len(got) == 1, got
    assert got[0]["kind"] == "lagoon", got[0]


# Требование: если берег рядом и море уже определяется, разреженная разметка OSM
# не должна запускать подстановку inland-русел HydroRIVERS как «материковую».
def test_sparse_osm_fallback_skipped_when_sea_in_ring(monkeypatch):
    result_payload = {"elements": [{"type": "node", "id": 100}]}
    site = SimpleNamespace(lat=51.5138, lon=-0.0984)

    measured = {
        "x0": 0.0,
        "y0": 0.0,
        "grid_macro": None,
        "elev_m": 10.0,
    }
    args = SimpleNamespace(
        offline=True,
        coast_file=None,
        coast_wide_file=None,
        sea_file=None,
        osm_file_wide=None,
        worldcover_file=None,
    )

    monkeypatch.setattr(cli.water, "truncated", lambda payload: False)
    monkeypatch.setattr(cli.water, "fetch_coast", lambda *a, **k: None)
    monkeypatch.setattr(cli.water, "nearest_coast_m", lambda payload, lat, lon: 1000.0)
    monkeypatch.setattr(cli.water, "measure_water", lambda *a, **k: [])
    monkeypatch.setattr(cli.water, "parse_features", lambda *a, **k: [])
    monkeypatch.setattr(cli.water, "hydrorivers_metrics", lambda *a, **k: [])

    share = {"area_km2": 0.0, "ring_km2": 1.0, "by_mountain": {}}
    monkeypatch.setattr(cli.water_pack, "sector_water_share", lambda *a, **k: dict(share))
    monkeypatch.setattr(cli.water_pack, "to_objects", lambda metrics: [])

    monkeypatch.setattr(cli.hydro, "site_reach", lambda lat, lon: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda metrics, reach: [])

    reached = []

    def reaches_within(*a, **k):
        reached.append((a, k))
        return []

    monkeypatch.setattr(cli.hydro, "reaches_within", reaches_within)

    cover = {
        "groups": {"built": 0.10, "tree": 0.10, "open": 0.40, "water": 0.40},
        "groups_ring_km": 8.0,
        "source": "test-cover",
        "rings": {"0.5-2": {}, "2-8": {}},
        "tile": "tile",
        "cached": False,
        "resolution_m": 10,
        "license": "test",
    }
    monkeypatch.setattr(cli.landcover, "measure", lambda *a, **k: cover)

    monkeypatch.setattr(cli.gsw, "metrics", lambda *a, **k: None)

    monkeypatch.setattr(cli.calibrate, "reason_for", lambda *a, **k: None)
    monkeypatch.setattr(cli.calibrate, "choose", lambda osm, wc, reason=None: osm)
    monkeypatch.setattr(cli.calibrate, "confidence_for", lambda *a, **k: "medium")

    monkeypatch.setattr(cli.sea, "fetch_payload", lambda *a, **k: None)
    monkeypatch.setattr(cli.sea, "conflict_warning", lambda value: None)
    monkeypatch.setattr(
        cli.sea,
        "detect",
        lambda **kwargs: {
            "present": True,
            "kind": "ocean",
            "kind_ru": "океан",
            "nearest_m": 1000.0,
            "sectors": [],
            "confidence": "high",
            "evidence": [],
            "note": None,
            "radius_km": 8.0,
            "deprecated_sea_in_ring": True,
        },
    )

    got = cli._measure_water(
        site, measured, 32630, payload=result_payload, args=args
    )

    assert got.get("sea_in_ring") is True
    assert got.get("partial_osm") is not True, got
    assert reached == [], "HydroRIVERS не должен подключаться при море в кольце"


# Требование: геометрия участка выбирается по точке и радиусу (UTM или азимутальная),
# поэтому команда `water` обязана считать в выбранной сетке, а не всегда в UTM.
def test_water_command_uses_selected_grid(monkeypatch):
    class Resolved:
        lat = 0.0
        lon = 0.0
        precision = "point"
        display_name = "test point"
        input = "0, 0"

    seen = {}

    monkeypatch.setattr(cli, "_resolve", lambda text: Resolved())
    monkeypatch.setattr(
        cli.geo,
        "grid_crs",
        lambda lat, lon, radius_km: {
            "crs": "+proj=aeqd +lat_0=0 +lon_0=0",
            "kind": "aeqd",
            "reason": "test",
        },
    )
    monkeypatch.setattr(cli.geo, "utm_epsg", lambda lat, lon: 32631)

    def fake_measure_site(*args, **kwargs):
        seen["terrain_crs"] = kwargs.get("crs")
        return {"x0": 0.0, "y0": 0.0, "grid_macro": None}

    def fake_measure_water(*args, **kwargs):
        seen["water_crs"] = args[2] if len(args) > 2 else kwargs.get("crs")
        return {"water": [], "water_count": 0}

    monkeypatch.setattr(cli.terrain, "measure_site", fake_measure_site)
    monkeypatch.setattr(cli, "_measure_water", fake_measure_water)

    assert cli.main(["water", "0, 0", "--offline"]) == 0
    chosen = "+proj=aeqd +lat_0=0 +lon_0=0"
    assert seen.get("terrain_crs") == chosen, seen
    assert seen.get("water_crs") == chosen, seen


# Требование: `geosite terrain` показывает четыре духа; если фасад не задан,
# ось берётся по модели (спина к главной возвышенности мезо-охвата).
def test_terrain_command_models_axis_for_four_spirits(monkeypatch, capsys):
    class Resolved:
        lat = 0.0
        lon = 0.0
        precision = "point"
        display_name = "test point"
        input = "0, 0"

    sectors = []
    for name in geo.MOUNTAINS:
        rings = [
            {"max_rel_elev_m": 1.0, "mean_rel_elev_m": 1.0,
             "horizon_deg": 0.0, "void_share": 0.0}
            for _ in range(4)
        ]
        rings[2] = {
            "max_rel_elev_m": 100.0 if name == "午" else 5.0,
            "mean_rel_elev_m": 50.0 if name == "午" else 2.0,
            "horizon_deg": 1.0,
            "void_share": 0.0,
        }
        sectors.append({"mountain": name, "rings": rings})

    measured = {
        "elev_m": 10.0,
        "point": {"slope_deg": 0.0, "aspect_deg": 0.0,
                  "shape": "склон", "elev_m": 10.0},
        "four_spirits": None,
        "dragon_vein": None,
        "sectors": sectors,
        "grid_macro": object(),
        "frame": object(),
    }

    calls = []

    def fake_four_spirits(grid, frame, elev, facing, meso_km=8.0):
        calls.append(facing)
        return {"computed": facing}

    monkeypatch.setattr(cli, "_resolve", lambda text: Resolved())
    monkeypatch.setattr(cli, "_measure", lambda *a, **k: measured)
    monkeypatch.setattr(cli.terrain, "four_spirits", fake_four_spirits)

    assert cli.main(["terrain", "0, 0"]) == 0
    printed = json.loads(capsys.readouterr().out)

    assert printed["four_spirits"] == {"computed": 0.0}, printed
    assert calls == [0.0], calls
>>>

<<<FILE bugs.json
{
  "test_tidal_counts_with_wide_coast_only": "Приливный признак учитывается только по coast_m; coast_wide_m в пределах 15 км игнорируется, хотя именно он и задаёт берег в расширенном круге.",
  "test_estuary_polygon_kind_is_estuary": "_polygon_kind не распознаёт estuary и превращает такой полигон в ocean, хотя estuary предусмотрен в SEA_KINDS, POLYGON_KIND_RU и документации.",
  "test_bay_polygon_alone_is_sea": "Полигоны bay/harbour/lagoon без дополнительного подтверждения удаляются, а документация обещает present=true уже по любому OSM-признаку polygon.",
  "test_payload_polygons_node_sea_has_distance": "payload_polygons читает только поле center и не учитывает lat/lon у node, поэтому расстояние до node place=sea|ocean остаётся None.",
  "test_payload_polygons_keeps_documented_lagoon": "payload_polygons отбрасывает water=lagoon без natural=bay, хотя документация перечисляет water=lagoon среди признаков морской площади.",
  "test_sparse_osm_fallback_skipped_when_sea_in_ring": "Проверка отсутствия sea_in_ring выполняется до вычисления sea_in_ring, поэтому условие всегда истинно и HydroRIVERS подключается даже при море в кольце.",
  "test_water_command_uses_selected_grid": "cmd_water жёстко берёт geo.utm_epsg и не использует geo.grid_crs, поэтому азимутальная сетка для подходящих точек не применяется.",
  "test_terrain_command_models_axis_for_four_spirits": "cmd_terrain не определяет ось по модели и не считает four_spirits при отсутствии --facing, хотя команда обещает четыре духа и модельную ось по умолчанию."
}
>>>
