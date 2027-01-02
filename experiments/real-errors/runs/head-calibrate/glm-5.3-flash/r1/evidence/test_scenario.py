"""Сценарные входы: только вызывают код, без assert — записи в лог пишут проферы."""

from __future__ import annotations

import pytest

from geosite import calibrate, cli, validate


def _sector(mountain, far, void=0.0):
    return {"mountain": mountain,
            "rings": [{"r_km": [0.0, 0.5], "max_rel_elev_m": None, "void_share": void},
                      {"r_km": [0.5, 2.0], "max_rel_elev_m": None, "void_share": void},
                      {"r_km": [2.0, 8.0], "max_rel_elev_m": far, "void_share": void}]}


@pytest.mark.parametrize("osm,wc,linear,tidal,built,sea", [
    (0.30, 0.29, None, False, None, True),     # в допуске, даже у моря
    (0.001, 0.417, None, False, None, True),   # море в кольце
    (0.001, 0.417, None, False, None, False),  # то же без моря
    (0.0, 0.35, 1.2, False, None, False),      # осевая линия
    (0.001, 0.2, 0.0, False, None, False),     # слепой OSM без линии
    (0.02, 0.09, None, False, 0.8, False),     # тень в городе
    (0.02, 0.09, None, False, 0.1, False),     # тот же разрыв вне города
    (0.042, 0.194, None, False, 0.8, False),   # большой разрыв в городе
    (0.49, 0.39, None, True, None, False),     # приливная осушка
    (0.49, 0.39, None, False, None, False),    # то же без прилива
    (0.04, 0.06, None, False, None, False),    # сопоставимые значения
])
def test_calibrate_reasons(osm, wc, linear, tidal, built, sea):
    calibrate.reason_for(osm, wc, linear_km=linear, tidal=tidal,
                         built_share=built, sea=sea)


@pytest.mark.parametrize("osm,wc,ring_diff,reason", [
    (0.20, 0.215, 0.002, None),        # in_tol
    (0.05, 0.06, 0.02, None),          # ring_gap
    (0.0, 0.35, 0.1, "axis_line"),     # axis
    (0.001, 0.417, 0.01, "sea_in_ring"),   # sea_in_tol
    (0.001, 0.417, 0.20, "sea_in_ring"),   # sea_ring_gap
    (0.49, 0.39, 0.10, "tidal_flat"),  # out_of_tol
])
def test_calibrate_confidence(osm, wc, ring_diff, reason):
    calibrate.confidence_for(osm, wc, ring_diff=ring_diff, reason=reason)


@pytest.mark.parametrize("osm,wc,reason", [
    (0.49, 0.39, "tidal_flat"),
    (0.02, 0.09, "shadow"),
    (0.0, 0.35, "axis_line"),
    (0.004, 0.12, "stale_osm"),
    (0.042, 0.194, "stale_osm"),
    (0.10, 0.20, "stale_osm"),
    (0.04, 0.06, "stale_osm"),
    (0.001, 0.417, "sea_in_ring"),
    (0.001, 0.417, "stale_osm"),
])
def test_calibrate_choose(osm, wc, reason):
    calibrate.choose(osm, wc, reason=reason)


def test_facing_all_void():
    cli._model_facing({"sectors": [_sector(m, None, 1.0) for m in ("子", "丑", "寅")]})


def test_facing_tallest_ignores_nulls():
    cli._model_facing({"sectors": [_sector("子", None), _sector("辰", 40.4), _sector("酉", 12.0)]})


def test_facing_south_hill():
    sectors = []
    for name in ["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
                 "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"]:
        val = 120.0 if name == "午" else 5.0
        sectors.append(_sector(name, val))
    cli._model_facing({"sectors": sectors})


def _pack(sector, cover=None):
    base = {"mountain": "子", "from_deg": 352.5, "to_deg": 7.5, "rings": []}
    base.update(sector)
    pack = {"algo": {}, "sectors": [base]}
    if cover is not None:
        pack["land_cover"] = cover
    return pack


def test_validate_i14_missing_reason():
    validate.validate(_pack({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                             "water_share_confidence": "high", "water_share_reason": None}))


def test_validate_i14_ok():
    validate.validate(_pack({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                             "water_share_confidence": "low", "water_share_reason": "tidal_flat"}))


def test_validate_i15_share_out_of_range():
    validate.validate(_pack({"water_share": 1.4, "water_share_osm": 1.4, "water_share_wc": 1.2,
                             "water_share_confidence": "low", "water_share_reason": "tidal_flat"}))


def test_validate_i15_cover_sum_over():
    validate.validate(_pack({}, {"water": 0.30, "water_wc": 0.20, "built": 0.70,
                                 "tree": 0.10, "open": 0.05}))


def test_validate_i15_cover_fine():
    validate.validate(_pack({}, {"water": 0.30, "water_wc": 0.28, "built": 0.60,
                                 "tree": 0.10, "open": 0.02}))
