"""Сценарии для проверки требований к validate/calibrate/dem.

Каждый тест только вызывает код; ожидания сформулированы в claims.json и
проверяются по логу, который пишут provers.py. Сценарий помечается строкой в
quality.notes — провкер читает её, чтобы различить вызовы.
"""

from __future__ import annotations

from geosite import calibrate, dem, validate as V


def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "left_vs_right": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }


def _pack(scenario: str) -> dict:
    pack = base_pack()
    pack["quality"]["notes"] = [scenario]
    return pack


# --- REQ-0001 / REQ-0002: I-07a / I-07b ---

def test_i07_long_same_mountain():
    pack = _pack("i07a-long")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    V.validate(pack)
    V.warnings(pack)


def test_i07_long_different_mountains():
    pack = _pack("i07a-different")
    w = pack["water"][0]
    w["visible"] = True
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    V.validate(pack)


def test_i07_short_course():
    pack = _pack("i07b-short")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 120.0
    w["crossing_angle_deg"] = 90.0
    w["same_mountain_reason"] = "короткий кусок"
    V.validate(pack)
    V.warnings(pack)


def test_i07_tangent():
    pack = _pack("i07b-tangent")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["crossing_angle_deg"] = 4.0
    w["same_mountain_reason"] = "касательная"
    V.validate(pack)
    V.warnings(pack)


def test_i07_loop_reason():
    pack = _pack("i07-loop")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["crossing_angle_deg"] = 90.0
    w["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "turn_deg": 200.0, "area_k": 0.1}
    w["same_mountain_reason"] = "петля"
    V.validate(pack)
    V.warnings(pack)


def test_i07_hidden_water():
    pack = _pack("i07-hidden")
    w = pack["water"][0]
    w["visible"] = False
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    V.validate(pack)
    V.warnings(pack)


def test_i07_area_geom():
    pack = _pack("i07-area")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["geom"] = "area"
    V.validate(pack)
    V.warnings(pack)


def test_i07_far_water():
    pack = _pack("i07-far")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["nearest_m"] = 5000.0
    V.validate(pack)
    V.warnings(pack)


def test_i07_outside_ring():
    pack = _pack("i07-outside-ring")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 0.0
    w["crossing_angle_deg"] = 90.0
    w["same_mountain_reason"] = "вне круга выборки"
    V.validate(pack)
    V.warnings(pack)


# --- REQ-0003: I-05 ---

def test_i05_no_ratio():
    pack = _pack("i05-no-ratio")
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0}
    V.validate(pack)


def test_i05_low_ratio():
    pack = _pack("i05-low-ratio")
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5}
    V.validate(pack)


def test_i05_turn_and_area_fail():
    pack = _pack("i05-turn-area")
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 6700.0, "ratio": 6.7,
                                "turn_deg": 170.0, "area_k": 0.01}
    V.validate(pack)


def test_i05_ok():
    pack = _pack("i05-ok")
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 200.0, "area_k": 0.1}
    V.validate(pack)


# --- REQ-0004: I-04 / I-12 ---

def test_i04_both_sides_capped():
    pack = _pack("i04-capped")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "medium",
                                       "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    V.validate(pack)


def test_i04_one_side_capped():
    pack = _pack("i04-one-side")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "medium",
                                       "width_capped": True, "capped_sides": 1, "width_m": 4000.0}
    V.validate(pack)


def test_i12_zero_with_cap():
    pack = _pack("i12-zero")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "closure_confidence": "medium",
                                       "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    V.validate(pack)


# --- REQ-0005: I-01 / I-02 / I-03 ---

def test_i01_bad_mountain():
    pack = _pack("i01-bad-mountain")
    pack["sectors"][0]["mountain"] = "XX"
    V.validate(pack)


def test_i01_azimuth():
    pack = _pack("i01-azimuth")
    pack["sectors"][0]["to_deg"] = 400.0
    V.validate(pack)


def test_i02_negative():
    pack = _pack("i02-neg")
    pack["water"][0]["nearest_m"] = -5.0
    V.validate(pack)


def test_i02_beyond_radius():
    pack = _pack("i02-far")
    pack["water"][0]["nearest_m"] = 50_000.0
    V.validate(pack)


def test_i03_hill_share():
    pack = _pack("i03-share")
    pack["sectors"][0]["rings"][0]["hill_share"] = 1.4
    V.validate(pack)


def test_i03_continuity():
    pack = _pack("i03-continuity")
    pack["four_spirits"]["back"]["continuity"] = 1.4
    V.validate(pack)


# --- REQ-0006: I-06 ---

def test_i06_duplicate():
    pack = _pack("i06-dup")
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"},
    ]
    V.validate(pack)


def test_i06_distinct():
    pack = _pack("i06-distinct")
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"},
    ]
    V.validate(pack)


# --- REQ-0007: I-09 ---

def test_i09_out_of_range():
    pack = _pack("i09-range")
    pack["site"]["elev_m"] = 12_000.0
    V.validate(pack)


def test_i09_dem_mismatch():
    pack = _pack("i09-dem")
    V.validate(pack, dem_point=35.0)


def test_i09_dem_match():
    pack = _pack("i09-dem-ok")
    V.validate(pack, dem_point=30.5)


# --- REQ-0008: I-08 / I-10 (flow) ---

def test_i08_flow_without_rule():
    pack = _pack("i08-flow")
    pack["water"][0]["flow_rule"] = None
    V.validate(pack)


def test_i10_low_flow_no_warning():
    pack = _pack("i10-low-flow")
    pack["water"][0]["flow_confidence"] = "low"
    V.validate(pack)


def test_i10_low_flow_with_warning():
    pack = _pack("i10-low-flow-warn")
    pack["water"][0]["flow_confidence"] = "low"
    pack["quality"]["warnings"] = ["water.flow: low — плоский профиль"]
    V.validate(pack)


# --- REQ-0009: I-10 (confidence pairs) ---

def test_i10_pair_closure_missing():
    pack = _pack("i10-pair-closure")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01, "width_m": 100.0}
    V.validate(pack)


def test_i10_pair_closure_present():
    pack = _pack("i10-pair-closure-ok")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                       "closure_confidence": "low", "width_m": 100.0}
    V.validate(pack)


def test_i10_pair_flow_missing():
    pack = _pack("i10-pair-flow")
    del pack["water"][0]["flow_confidence"]
    V.validate(pack)


# --- REQ-0010: I-11 ---

def test_i11_version_mismatch():
    pack = _pack("i11-mismatch")
    pack["algo"]["water"] = "6.0.0"
    V.validate(pack)


def test_i11_old_pack_without_climate():
    pack = _pack("i11-old-pack")
    pack["algo"].pop("climate", None)
    V.validate(pack)


def test_i11_missing_algo():
    pack = _pack("i11-missing")
    pack["algo"] = {}
    V.validate(pack)


# --- REQ-0011: I-14 / I-15 ---

def _sector_pack(scenario: str, sector: dict, cover: dict | None = None) -> dict:
    pack = _pack(scenario)
    pack["sectors"][0].update(sector)
    if cover is not None:
        pack["land_cover"] = cover
    return pack


def test_i14_no_reason_above_tolerance():
    pack = _sector_pack("i14-no-reason",
                        {"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                         "water_share_confidence": "high", "water_share_reason": None})
    V.validate(pack)


def test_i14_ok_with_reason():
    pack = _sector_pack("i14-ok",
                        {"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                         "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(pack)


def test_i14_high_confidence_with_reason():
    pack = _sector_pack("i14-high-with-reason",
                        {"water_share": 0.2, "water_share_osm": 0.2, "water_share_wc": 0.2,
                         "water_share_confidence": "high", "water_share_reason": "shadow"})
    V.validate(pack)


def test_i15_share_out_of_range():
    pack = _sector_pack("i15-share",
                        {"water_share": 1.4, "water_share_osm": 1.4, "water_share_wc": 1.2,
                         "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(pack)


def test_i15_cover_sum_over_one():
    pack = _sector_pack("i15-sum-over", {},
                        {"water": 0.30, "water_wc": 0.20, "built": 0.70, "tree": 0.10, "open": 0.05})
    V.validate(pack)


def test_i15_cover_sum_ok():
    pack = _sector_pack("i15-sum-ok", {},
                        {"water": 0.30, "water_wc": 0.28, "built": 0.60, "tree": 0.10, "open": 0.02})
    V.validate(pack)


# --- REQ-0012: I-10 (dem_layer, D2) ---
# four_spirits убирается: он тоже поле по рельефу, и его отсутствие dem_layer
# попало бы в тот же счётчик; здесь проверяются только point и dragon_vein.

def _quality_pack(scenario: str, **quality) -> dict:
    pack = _pack(scenario)
    pack.pop("four_spirits", None)
    pack["quality"].update(quality)
    return pack


def test_d2_missing_dem_layer():
    pack = _quality_pack("d2-missing", dem_kind="dsm_smoothed", dem_confidence="high")
    pack["point"] = {"slope_deg": 1.0}
    pack["dragon_vein"] = {"length_km": 1.0}
    V.validate(pack)


def test_d2_present_dem_layer():
    pack = _quality_pack("d2-present", dem_kind="dsm_smoothed", dem_confidence="high")
    pack["point"] = {"slope_deg": 1.0, "dem_layer": "dsm_smoothed"}
    pack["dragon_vein"] = {"length_km": 1.0, "dem_layer": "dsm_smoothed"}
    V.validate(pack)


def test_d2_no_dem_kind():
    pack = _quality_pack("d2-no-kind")
    pack["point"] = {"slope_deg": 1.0}
    V.validate(pack)


def test_d2_water_flow_without_layer():
    pack = _quality_pack("d2-water-flow", dem_kind="dsm_smoothed", dem_confidence="high")
    pack["water"][0]["flow_dem_dir"] = 135.0
    V.validate(pack)


# --- REQ-0013: П7 ---

def test_p7_dsm_confidence():
    for built in (0.0, 0.19, 0.2, 0.49, 0.5, 0.82):
        dem.relief_confidence("dsm_smoothed", built)


def test_p7_dtm_confidence():
    dem.relief_confidence("dtm", 0.0)
    dem.relief_confidence("dtm", 0.82)


def test_p7_no_land_cover():
    dem.relief_confidence("dsm_smoothed", None)


# --- REQ-0014: D1 ---

def test_file_blocks():
    dem.file_block("copernicus")
    dem.file_block("srtm")
    dem.file_block("gedtm30", kind="dtm", resolution_m=30.0)


# --- REQ-0015: калибровка ---

def test_calibrate_reasons():
    calibrate.reason_for(0.20, 0.215)
    calibrate.reason_for(0.02, 0.09, built_share=0.8)
    calibrate.reason_for(0.02, 0.09, built_share=0.1)
    calibrate.reason_for(0.042, 0.194, built_share=0.8)
    calibrate.reason_for(0.49, 0.39, tidal=True)
    calibrate.reason_for(0.49, 0.39, tidal=False)
    calibrate.reason_for(0.0, 0.35, linear_km=1.2)
    calibrate.reason_for(0.001, 0.2, linear_km=0.0)


def test_calibrate_confidence():
    calibrate.confidence_for(0.20, 0.215, ring_diff=0.002, reason=None)
    calibrate.confidence_for(0.0, 0.35, ring_diff=0.1, reason="axis_line")


def test_calibrate_choose():
    calibrate.choose(0.49, 0.39, reason="tidal_flat")
    calibrate.choose(0.02, 0.09, reason="shadow")
    calibrate.choose(0.004, 0.12, reason="stale_osm")
    calibrate.choose(0.042, 0.194, reason="stale_osm")
    calibrate.choose(0.10, 0.20, reason="stale_osm")


def test_calibrate_explain():
    calibrate.explain("bridge")
    calibrate.explain(None)


# --- REQ-0016: apply_to_pack ---

def test_apply_marks_invalid():
    pack = _pack("apply-bad")
    pack["water"][0]["nearest_m"] = -1.0
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)


def test_apply_does_not_duplicate_warnings():
    pack = _pack("apply-twice")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 120.0
    w["crossing_angle_deg"] = 90.0
    w["same_mountain_reason"] = "короткий кусок"
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)
    V.apply_to_pack(pack, violations)
