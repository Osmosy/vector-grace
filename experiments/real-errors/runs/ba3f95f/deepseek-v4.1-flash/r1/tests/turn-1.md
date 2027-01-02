<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 46386, "completion_tokens": 46282, "total_tokens": 92668, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 43548}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03468947, "allowance": 0.02081368, "tokens": {"input": 46130, "output": 46282, "reasoning": 43548, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки обещаний модулей sea и cli без сети и без изменения кода."""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

from geosite import cli, geo, sea


def test_coastline_wide_corroborates_bay_polygon():
    # Требование: залив (natural=bay) остаётся видом sea.kind = "bay", если второй признак —
    # береговая линия в пределах 15 км, даже когда в 8-километровой выборке её нет.
    got = sea.detect(
        water=[{
            "kind": "sea",
            "name": "Port Jackson",
            "nearest_m": 666.0,
            "area_m2": 1.0e7,
            "nearest_mountain": "甲",
            "tags": {"natural": "bay"},
        }],
        coast_m=None,
        coast_wide_m=12000.0,
    )
    assert got["present"] is True
    assert got["kind"] == "bay"
    assert any(e["kind"] == "polygon" for e in got["evidence"])


def test_tidal_evidence_with_coastline_wide():
    # Требование: приливная вода считается признаком моря, если берег находится в пределах
    # 15 км; расстояние может быть известно только из расширенного запроса coastline_wide.
    got = sea.detect(
        water=[{
            "kind": "river",
            "name": "Tidal River",
            "nearest_m": 400.0,
            "nearest_mountain": "庚",
            "tidal": True,
        }],
        coast_m=None,
        coast_wide_m=12000.0,
    )
    assert got["present"] is True
    assert any(e["kind"] == "tidal" for e in got["evidence"])


def test_payload_polygon_node_distance():
    # Требование: у полигона/точки моря из отдельного запроса расстояние до участка
    # записывается числом; для node координаты лежат в lat/lon самого элемента.
    payload = {
        "elements": [{
            "type": "node",
            "lat": 0.01,
            "lon": 0.0,
            "tags": {"place": "sea", "name": "Test Sea"},
        }]
    }
    got = sea.payload_polygons(payload, 0.0, 0.0, radius_km=8.0)
    assert len(got) == 1
    assert got[0]["distance_m"] is not None
    assert got[0]["distance_m"] == pytest.approx(1113.2, abs=20.0)


def test_payload_polygons_wrap_antimeridian():
    # Требование: расстояние в морском слое не ломается на линии перемены дат:
    # точки по разные стороны 180° на малом расстоянии остаются в кольце 8 км.
    payload = {
        "elements": [{
            "type": "way",
            "center": {"lat": 0.0, "lon": -179.99},
            "tags": {"natural": "bay", "name": "Across Dateline"},
        }]
    }
    got = sea.payload_polygons(payload, 0.0, 179.99, radius_km=8.0)
    assert len(got) == 1
    assert got[0]["distance_m"] == pytest.approx(2226.4, abs=100.0)


def test_rejected_sea_polygon_not_in_sectors():
    # Требование: поле sectors перечисляет горы, где море действительно обнаружено;
    # если гавань отброшена как не подтверждённая морем, её гора не должна попадать в sectors.
    got = sea.detect(
        water=[{
            "kind": "sea",
            "name": "West Harbour",
            "nearest_m": 500.0,
            "nearest_mountain": "庚",
            "area_m2": 1.0e6,
            "tags": {"water": "harbour"},
        }],
        coast_m=None,
        wc_share=0.02,
        gsw_share=0.01,
    )
    if got["present"] is not True:
        assert got["sectors"] == []


def test_model_facing_ignores_nan_as_unmeasured():
    # Требование E-029: пустое/неизмеренное значение в кольце 2–8 км не считается высотой;
    # если возвышенности измерить нельзя, ось остаётся None, а не выбирается по NaN.
    sectors = [{
        "mountain": geo.MOUNTAINS[0],
        "rings": [
            {"max_rel_elev_m": 0.0},
            {"max_rel_elev_m": 0.0},
            {"max_rel_elev_m": math.nan},
            {"max_rel_elev_m": 0.0},
        ],
    }]
    facing, why = cli._model_facing({"sectors": sectors})
    assert facing is None, (facing, why)


def _measure_water_with_stubs(monkeypatch, *, sea_input: bool):
    """Мини-замер воды без сети и файлов: все внешние слои заменены детерминированными."""
    called = {"hydrorivers_reaches": False}

    def fake_load(path):
        return None if path is None else {"elements": []}

    monkeypatch.setattr(cli, "_load_osm_file", fake_load)
    monkeypatch.setattr(cli.sea, "fetch_payload", lambda *a, **k: None)
    monkeypatch.setattr(cli.water, "nearest_coast_m", lambda *a, **k: 500.0)
    monkeypatch.setattr(cli.water, "truncated", lambda *a, **k: False)
    monkeypatch.setattr(cli.water, "measure_water", lambda *a, **k: [])
    monkeypatch.setattr(cli.water, "parse_features", lambda *a, **k: [])
    monkeypatch.setattr(cli.water, "hydrorivers_metrics", lambda *a, **k: [])

    def fake_share(*a, **k):
        return {
            "area_km2": 0.0,
            "ring_km2": 1.0,
            "by_mountain": {m: 0.0 for m in geo.MOUNTAINS},
            "linear_km": {},
        }

    monkeypatch.setattr(cli.water_pack, "sector_water_share", fake_share)
    monkeypatch.setattr(cli.water_pack, "to_objects", lambda *a, **k: [])
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda *a, **k: [])

    def fake_reaches(*a, **k):
        called["hydrorivers_reaches"] = True
        return []

    monkeypatch.setattr(cli.hydro, "reaches_within", fake_reaches)

    cover = {
        "groups": {"built": 0.1, "tree": 0.1, "open": 0.6, "water": 0.2},
        "source": "test",
        "groups_ring_km": 8.0,
        "rings": {"0.5-2": {"by_mountain": {m: 0.0 for m in geo.MOUNTAINS}}},
        "tile": "test",
        "cached": False,
        "resolution_m": 10.0,
        "license": "test",
    }
    monkeypatch.setattr(cli.landcover, "measure", lambda *a, **k: cover)
    monkeypatch.setattr(cli.gsw, "metrics", lambda *a, **k: None)

    args = SimpleNamespace(
        offline=True,
        coast_file="coast.json",
        coast_wide_file=None,
        sea_file="sea.json" if sea_input else None,
        osm_file_wide=None,
        worldcover_file="worldcover.tif",
    )
    site = SimpleNamespace(lat=0.0, lon=0.0, precision="point")
    measured = {"x0": 0.0, "y0": 0.0, "grid_macro": None, "elev_m": 10.0}
    out = cli._measure_water(
        site, measured, 32631, payload={"elements": []}, args=args
    )
    return out, called


def test_partial_osm_guard_uses_sea_detection(monkeypatch):
    # Требование: в точке у моря разреженный OSM не должен подменяться реками HydroRIVERS;
    # проверка «это море» обязана уже знать результат определения моря, а не читать поле до него.
    out, called = _measure_water_with_stubs(monkeypatch, sea_input=True)
    assert out["sea"]["present"] is True
    assert called["hydrorivers_reaches"] is False


def test_missing_sea_input_warning_matches_known_sea(monkeypatch):
    # Требование W2/E-041: предупреждение «поле оставлено неопределённым» пишется только
    # когда море действительно не определено; найденный берег уже делает sea.present = true.
    out, _ = _measure_water_with_stubs(monkeypatch, sea_input=False)
    assert out["sea"]["present"] is True
    warnings = " ".join(out.get("water_warnings") or [])
    assert "оставлено неопределённым" not in warnings
>>>

<<<FILE bugs.json
{
  "test_coastline_wide_corroborates_bay_polygon": "При береговой линии только в расширенном круге (12 км) залив отбрасывается как неподтверждённый: corroboration и поиск ближайшего признака учитывают coast_m, но не coast_wide_m; sea.kind падает до ocean.",
  "test_tidal_evidence_with_coastline_wide": "Приливная вода не считается признаком моря, если берег известен только через coastline_wide в пределах 15 км: near_coast проверяет только coast_m.",
  "test_payload_polygon_node_distance": "payload_polygons читает только el['center']; для node с place=sea/ocean координаты лежат в lat/lon, поэтому distance_m остаётся None.",
  "test_payload_polygons_wrap_antimeridian": "Расстояние в payload_polygons считается по разности долгот без перехода через 180°; объект рядом через линию перемены дат отбрасывается как находящийся на ~40 000 км.",
  "test_rejected_sea_polygon_not_in_sectors": "sectors собирается из исходного списка water kind=sea без учёта отброшенных неподтверждённых гаваней/заливов; при sea.present=false в sectors остаётся гора отброшенного полигона.",
  "test_model_facing_ignores_nan_as_unmeasured": "_model_facing считает NaN числовым измерением: isinstance(float('nan'), float) истинно, поэтому вместо оси None выбирается сектор с NaN.",
  "test_partial_osm_guard_uses_sea_detection": "В блоке partial_osm проверяется result.get('sea_in_ring') до того, как sea.detect вообще вызван; поле всегда None, поэтому HydroRIVERS добавляются даже в точке, где затем подтверждается море.",
  "test_missing_sea_input_warning_matches_known_sea": "При наличии берега, уже доказывающего море, но отсутствии отдельного sea-запроса пишется предупреждение «поле оставлено неопределённым», хотя sea.present=true; текст предупреждения противоречит фактическому полю."
}
>>>
