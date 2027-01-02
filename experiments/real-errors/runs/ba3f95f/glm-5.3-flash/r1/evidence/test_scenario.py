"""Свои входы для проберов: только вызовы кода, без assert.

Все входы синтетические, сеть не нужна. Проберы из provers.py пишут записи,
а условия над записями проверяет claims.json.
"""

from __future__ import annotations

import gzip
import json

from geosite import sea
from geosite.cli import _load_osm_file, _model_facing


def _poly(name, distance, *, tags=None, area=1e7):
    return {"kind": "sea", "name": name, "nearest_m": distance, "area_m2": area,
            "nearest_mountain": "庚", "tags": tags or {"natural": "water", "water": "bay"}}


def test_req1_coastline_in_ring():
    sea.detect(water=[], coast_m=1500.0)


def test_req1_coastline_far():
    sea.detect(water=[], coast_m=5000.0)


def test_req1_bay_polygon_corroborated():
    sea.detect(water=[_poly("Port Jackson", 666.5, tags={"natural": "bay"})],
               coast_m=None, wc_share=0.35)


def test_req1_wide_only():
    sea.detect(water=[], coast_m=None, coast_wide_m=12000.0)


def test_req1_tidal_with_coast():
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=9000.0)


def test_req1_tidal_without_coast():
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=None)


def test_req1_bay_and_harbour():
    sea.detect(water=[_poly("Sydney Harbour", 700, tags={"water": "harbour"}),
                      _poly("Port Jackson", 700, tags={"natural": "bay"})],
               coast_m=None, wc_share=0.35)


def test_req2_satellite_conflict():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.conflict_warning(got)


def test_req2_satellite_thresholds():
    sea.detect(water=[], coast_m=None, gsw_share=0.29)
    sea.detect(water=[], coast_m=None, gsw_share=0.30)


def test_req3_inland_city():
    sea.detect(water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
               coast_m=None, wc_share=0.04, gsw_share=0.03)


def test_req4_no_evidence_unavailable():
    sea.detect(water=[], coast_m=None, coast_wide_m=None, wc_share=None, gsw_share=None,
               sea_polygons=None, evidence_available=False)


def test_req7_evidence_completeness():
    sea.detect(water=[_poly("Sydney Harbour", 666.5)], coast_m=None, wc_share=0.9)


def test_req8_harbour_alone():
    sea.detect(water=[_poly("Westpoort Harbour", 800, tags={"water": "harbour"})],
               coast_m=None)


def test_req9_payload_polygons_mixed():
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Port Jackson"},
         "center": {"lat": -33.85, "lon": 151.21}},
        {"type": "way", "id": 2, "tags": {"leisure": "marina", "name": "Marina"},
         "center": {"lat": -33.85, "lon": 151.22}},
        {"type": "way", "id": 3, "tags": {"water": "lagoon", "name": "Pond"},
         "center": {"lat": -33.86, "lon": 151.20}},
        {"type": "node", "id": 4, "tags": {"place": "sea", "name": "Tasman Sea"},
         "lat": -33.9, "lon": 151.3},
        {"type": "way", "id": 5, "tags": {"natural": "bay", "name": "Far Bay"},
         "center": {"lat": -34.4, "lon": 151.9}},
    ]}
    sea.payload_polygons(payload, -33.8688, 151.2093, radius_km=8.0)


def test_req10_model_facing_hill_in_zi():
    sectors = [{"mountain": name, "rings": [{"max_rel_elev_m": 120.0 if name == "子" else 5.0}] * 3}
               for name in _mountains()]
    _model_facing({"sectors": sectors})


def test_req10_model_facing_hill_in_wu():
    sectors = [{"mountain": name, "rings": [{"max_rel_elev_m": 120.0 if name == "午" else 5.0}] * 3}
               for name in _mountains()]
    _model_facing({"sectors": sectors})


def test_req10_model_facing_all_void():
    sectors = [{"mountain": name, "rings": [{"max_rel_elev_m": None, "void_share": 1.0}] * 3}
               for name in _mountains()]
    _model_facing({"sectors": sectors})


def test_req11_load_gzip_overpass(tmp_path):
    data = {"elements": [{"type": "node", "id": 1}, {"type": "node", "id": 2},
                         {"type": "way", "id": 3}]}
    path = tmp_path / "osm-water.json.gz"
    path.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))
    _load_osm_file(str(path))


def test_req11_load_rejects_no_elements(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"nope": 1}', encoding="utf-8")
    try:
        _load_osm_file(str(bad))
    except SystemExit:
        pass  # отклонение фиксирует пробер: вызов состоялся, результат — отказ


def _mountains():
    # 24 горы в порядке кода: 子 на севере, дальше по 15°
    return ["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
            "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"]
