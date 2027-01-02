"""Свои входы: только вызывают код, без assert. Лог пишет provers.py."""
from __future__ import annotations

from geosite import sea


def _poly(name, dist, tags):
    return {"kind": "sea", "name": name, "nearest_m": dist, "area_m2": 1e7,
            "nearest_mountain": "庚", "tags": tags}


def test_scenario_bay_polygon_only():
    """REQ-0001: залив natural=bay — единственный признак OSM, подтверждения нет."""
    sea.detect(water=[_poly("Inner Bay", 700.0, {"natural": "bay"})],
               coast_m=None, coast_wide_m=None, wc_share=0.10, gsw_share=None,
               sea_polygons=[], osm_water_share=0.10, evidence_available=True)


def test_scenario_bay_and_harbour():
    """REQ-0002: в кольце и залив, и гавань — вид по старшинству."""
    sea.detect(water=[_poly("Sydney Harbour", 700, {"water": "harbour"}),
                      _poly("Port Jackson", 700, {"natural": "bay"})],
               coast_m=None, wc_share=0.35)


def test_scenario_tidal_with_wide_coast():
    """REQ-0003: приливная река, берег найден только wide-запросом на 9 км."""
    tidal = {"kind": "river", "name": "Река", "nearest_m": 400.0, "tidal": True}
    sea.detect(water=[tidal], coast_m=None, coast_wide_m=9000.0,
               wc_share=0.10, gsw_share=None, sea_polygons=[])


def test_scenario_satellite_only():
    """REQ-0004: снимок 62 %, OSM молчит."""
    sea.detect(water=[], coast_m=None, coast_wide_m=None, wc_share=None,
               gsw_share=0.62, sea_polygons=[], evidence_available=True)


def test_scenario_inland():
    """REQ-0005: ничего нет, снимок ниже порога."""
    sea.detect(water=[], coast_m=None, coast_wide_m=None, wc_share=0.04,
               gsw_share=0.03, sea_polygons=[], evidence_available=True)


def test_scenario_wide_coast_12km():
    """REQ-0006/0007: берег в 12 км — море есть, sea_in_ring false."""
    sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0, wc_share=0.05)


def test_scenario_coast_confidence():
    """REQ-0007: уверенность по расстоянию до ближайшего признака."""
    sea.detect(water=[], coast_m=1500.0)
    sea.detect(water=[], coast_m=6000.0)


def test_scenario_model_facing():
    """REQ-0008: ось по модели — холм на юге и пустые кольца."""
    from geosite import cli, geo

    def measured_with_hill(mountain):
        sectors = []
        for name in geo.MOUNTAINS:
            rings = [{"max_rel_elev_m": 120.0 if name == mountain else 5.0}] * 3
            sectors.append({"mountain": name, "rings": rings})
        return {"sectors": sectors}

    cli._model_facing(measured_with_hill("午"))

    empty = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": None, "void_share": 1.0}] * 3
        empty.append({"mountain": name, "rings": rings})
    cli._model_facing({"sectors": empty})


def test_scenario_load_osm_file_reject():
    """REQ-0009: файл без elements отвергается."""
    import tempfile
    from pathlib import Path

    from geosite import cli

    bad = Path(tempfile.mkdtemp()) / "bad.json"
    bad.write_text('{"nope": 1}', encoding="utf-8")
    try:
        cli._load_osm_file(str(bad))
    except SystemExit:
        pass
