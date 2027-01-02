"""Проверка обещаний документации, не повторяющая существующие тесты."""

from __future__ import annotations

import math
from types import SimpleNamespace

from pyproj import Transformer

from geosite import cli, geo, gsw, hydro, landcover, pack, sea, water, water_pack


def _sea_poly(name: str, distance: float, tags: dict) -> dict:
    return {"kind": "sea", "name": name, "nearest_m": distance,
            "area_m2": 1_000_000.0, "tags": tags}


def test_sea_polygon_alone_is_sea():
    # Требование: любой OSM-признак моря, включая полигон natural=bay/water=bay,
    # означает present=true; при ближайшем признаке не дальше 2 км уверенность high.
    got = sea.detect(
        water=[_sea_poly("Port Jackson", 666.5, {"natural": "bay"})],
        coast_m=None,
        coast_wide_m=None,
        wc_share=None,
        gsw_share=None,
    )
    assert got["present"] is True
    assert got["kind"] == "bay"
    assert got["confidence"] == "high"


def test_sea_tidal_uses_wide_coast_within_15km():
    # Требование: приливная вода (tidal=yes) считается признаком моря,
    # если берег находится в пределах 15 км, даже когда он дальше кольца 8 км.
    tidal = {"kind": "river", "name": "Tidal River",
             "nearest_m": 400.0, "tidal": True}
    got = sea.detect(water=[tidal], coast_m=None, coast_wide_m=12_000.0)
    kinds = {e["kind"] for e in got["evidence"]}
    assert "tidal" in kinds
    assert got["confidence"] == "high"


def test_sea_lagoon_is_requested_and_parsed():
    # Требование: полигон с water=lagoon относится к признакам моря и должен
    # запрашиваться у Overpass и разбираться как kind=lagoon.
    payload = {
        "elements": [{
            "type": "way",
            "id": 10,
            "tags": {"water": "lagoon", "name": "Coastal Lagoon"},
            "center": {"lat": 0.01, "lon": 0.02},
        }]
    }
    polys = sea.payload_polygons(payload, 0.0, 0.0, radius_km=8.0)
    assert [p.get("kind") for p in polys] == ["lagoon"]
    assert "lagoon" in sea._query(0.0, 0.0, 8000)


def test_pack_keeps_explicit_null_sea_present():
    # Требование: моря может быть «не знаю»: sea.present=null — это ответ,
    # он не должен выбрасываться при очистке пакета.
    pruned = pack._prune({
        "sea": {
            "present": None,
            "confidence": "low",
            "note": "OSM молчит, снимок показывает воду",
        }
    })
    assert "present" in pruned["sea"]
    assert pruned["sea"]["present"] is None


def test_algo_versions_include_sea_module():
    # Требование I-11: у каждого модуля, чьи числа есть в пакете,
    # версия алгоритма записана в algo; sea попадает в пакет и имеет ALGO_VERSION.
    assert pack.ALGO.get("sea") == sea.ALGO_VERSION


def test_water_names_use_true_azimuth_in_utm(monkeypatch):
    # Требование: азимуты только истинные; привязка имени воды к горе
    # должна учитывать сходимость меридианов UTM, а не угол сетки.
    lat, lon = 51.5138, -0.0984
    crs = 32630
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{crs}", always_xy=True)
    to_wgs = Transformer.from_crs(f"EPSG:{crs}", "EPSG:4326", always_xy=True)
    x0, y0 = to_utm.transform(lon, lat)

    raw_deg = 6.5
    dx = 1000.0 * math.sin(math.radians(raw_deg))
    dy = 1000.0 * math.cos(math.radians(raw_deg))
    point_lon, point_lat = to_wgs.transform(x0 + dx, y0 + dy)

    true_az = geo.azimuth_geodesic(lat, lon, point_lat, point_lon)
    expected_mountain = geo.mountain_name(true_az)
    raw_mountain = geo.mountain_name(raw_deg)
    assert expected_mountain != raw_mountain

    metric = SimpleNamespace(
        id="w-1",
        name="Test water",
        kind="river",
        nearest_m=1000.0,
        coords=[(point_lon, point_lat)],
        flow_rule=1,
        flow_confidence="high",
    )

    monkeypatch.setattr(water, "truncated", lambda payload: False)
    monkeypatch.setattr(water, "fetch_coast", lambda *a, **k: None)
    monkeypatch.setattr(water, "nearest_coast_m", lambda *a, **k: None)
    monkeypatch.setattr(water, "measure_water", lambda *a, **k: [metric])
    monkeypatch.setattr(water, "parse_features", lambda *a, **k: [])

    share = {"area_km2": 0.0, "ring_km2": 1.0, "by_mountain": {}, "linear_km": {}}
    monkeypatch.setattr(water_pack, "sector_water_share", lambda *a, **k: dict(share))
    monkeypatch.setattr(water_pack, "to_objects", lambda *a, **k: [])

    monkeypatch.setattr(sea, "fetch_payload", lambda *a, **k: None)
    monkeypatch.setattr(sea, "payload_polygons", lambda *a, **k: [])

    monkeypatch.setattr(hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(hydro, "assign", lambda *a, **k: [])
    monkeypatch.setattr(landcover, "measure", lambda *a, **k: None)
    monkeypatch.setattr(gsw, "metrics", lambda *a, **k: None)

    args = SimpleNamespace(offline=True, coast_file=None)
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    result = cli._measure_water(
        SimpleNamespace(lat=lat, lon=lon),
        measured,
        crs,
        payload={"elements": []},
        args=args,
    )

    names = result.get("water_names") or {}
    assert expected_mountain in names
    assert raw_mountain not in names


def test_sea_without_evidence_is_unknown():
    # Требование: если нет ни OSM-признаков, ни снимка, писать «моря нет» нельзя:
    # ответ — present=null, уверенность low.
    got = sea.detect(
        water=[],
        coast_m=None,
        coast_wide_m=None,
        wc_share=None,
        gsw_share=None,
    )
    assert got["present"] is None
    assert got["confidence"] == "low"


def test_area_water_has_no_river_fields():
    # Требование E-018: у площадного водоёма нет входа, выхода, изгиба и слияний;
    # эти речные поля должны отсутствовать, а данные самого водоёма — сохраняться.
    props = {
        "geom": "area",
        "name": "Basin",
        "in_mountain": "子",
        "out_mountain": "午",
        "bend": "outer",
        "tidal": True,
        "confluences": [{"with": "x"}],
    }
    out = pack._strip_area_fields(dict(props))
    assert "in_mountain" not in out
    assert "out_mountain" not in out
    assert "bend" not in out
    assert "confluences" not in out
    assert out["name"] == "Basin"
    assert out["geom"] == "area"
