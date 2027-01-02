from __future__ import annotations

import math
import os

from probe import emit


_MOUNTAIN_AZ = {
    "子": 0.0, "癸": 15.0, "丑": 30.0, "艮": 45.0,
    "寅": 60.0, "甲": 75.0, "卯": 90.0, "乙": 105.0,
    "辰": 120.0, "巽": 135.0, "巳": 150.0, "丙": 165.0,
    "午": 180.0, "丁": 195.0, "未": 210.0, "坤": 225.0,
    "申": 240.0, "庚": 255.0, "酉": 270.0, "辛": 285.0,
    "戌": 300.0, "乾": 315.0, "亥": 330.0, "壬": 345.0,
}

_KIND_RU = {
    "ocean": "океан",
    "bay": "залив",
    "harbour": "гавань",
    "lagoon": "лагуна",
    "estuary": "устье",
}


def _num(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _arg(args, *names, index: int = 0):
    if isinstance(args, dict):
        for name in names:
            if name in args:
                return args[name]
        for key in (index, str(index)):
            if key in args:
                return args[key]
        values = list(args.values())
        if index < len(values):
            return values[index]
        return None
    if isinstance(args, (list, tuple)):
        if index < len(args):
            return args[index]
    return None


def _mapping_arg(args, *names, index: int = 0):
    value = _arg(args, *names, index=index)
    return value if isinstance(value, dict) else {}


def _list_arg(args, *names, index: int = 0):
    value = _arg(args, *names, index=index)
    return value if isinstance(value, list) else []


def _evidence_items(result) -> list[dict]:
    if not isinstance(result, dict):
        return []
    items = result.get("evidence")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def prove_sea_detect(args, result):
    try:
        if not isinstance(result, dict):
            return

        water = _list_arg(args, "water", index=0)
        sea_polygons = _list_arg(args, "sea_polygons", index=6)
        coast_m = _arg(args, "coast_m", index=2)
        coast_wide_m = _arg(args, "coast_wide_m", index=3)
        wc_share = _arg(args, "wc_share", index=4)
        gsw_share = _arg(args, "gsw_share", index=5)
        osm_water_share = _arg(args, "osm_water_share", index=7)

        if isinstance(args, dict):
            evidence_available = bool(args.get("evidence_available", True))
        else:
            evidence_available = True

        water_names = [
            str(item.get("name"))
            for item in water
            if isinstance(item, dict) and item.get("name") is not None
        ]
        polygon_names = [
            str(item.get("name"))
            for item in sea_polygons
            if isinstance(item, dict) and item.get("name") is not None
        ]
        all_names = water_names + polygon_names

        present = result.get("present")
        confidence = result.get("confidence")
        kind = result.get("kind")
        nearest_m = result.get("nearest_m")
        deprecated = result.get("deprecated_sea_in_ring")

        evidence = _evidence_items(result)
        evidence_kinds = {item.get("kind") for item in evidence}
        has_coast_evidence = "coastline" in evidence_kinds
        has_wide_evidence = "coastline_wide" in evidence_kinds
        has_polygon_evidence = "polygon" in evidence_kinds
        has_tidal_evidence = "tidal" in evidence_kinds
        has_satellite_evidence = "satellite" in evidence_kinds

        input_polygon_count = sum(
            1 for item in water if isinstance(item, dict) and item.get("kind") == "sea"
        ) + len(sea_polygons)
        tidal_items = [
            item for item in water
            if isinstance(item, dict) and item.get("tidal") is True
        ]

        coast_near_15 = _num(coast_m) and float(coast_m) <= 15000.0
        wide_near_15 = _num(coast_wide_m) and float(coast_wide_m) <= 15000.0
        tidal_near_zone = bool(coast_near_15 or wide_near_15)
        has_tidal_expected = bool(tidal_items) and tidal_near_zone

        coast_signal = _num(coast_m) or _num(coast_wide_m)
        osm_sea_input = (
            input_polygon_count > 0
            or bool(coast_signal)
            or has_tidal_expected
        )

        satellite_values = [
            float(value) for value in (wc_share, gsw_share) if _num(value)
        ]
        satellite_share = max(satellite_values) if satellite_values else None

        sat_high_expected = (
            satellite_share is not None
            and satellite_share >= 0.30
            and not osm_sea_input
        )
        sat_high_ok = (
            (not sat_high_expected)
            or (
                present is None
                and confidence == "low"
                and has_satellite_evidence
            )
        )

        sat_low_expected = (
            satellite_share is not None
            and satellite_share < 0.30
            and not osm_sea_input
            and evidence_available
        )
        sat_low_ok = (
            (not sat_low_expected)
            or (present is False and confidence == "medium")
        )

        nodata_expected = (
            satellite_share is None
            and not osm_sea_input
            and len(water) == 0
            and len(sea_polygons) == 0
        )
        nodata_ok = (
            (not nodata_expected)
            or (present is None and confidence == "low")
        )

        unavailable_expected = (
            (not evidence_available) and not osm_sea_input
        )
        unavailable_ok = (
            (not unavailable_expected)
            or (present is None and confidence == "low")
        )

        deprecated_expected = (
            present is True
            and _num(nearest_m)
            and float(nearest_m) <= 2000.0
        )
        deprecated_ok = bool(deprecated) == bool(deprecated_expected)

        expected_kind_ru = _KIND_RU.get(kind) if kind is not None else None
        kind_ru_ok = result.get("kind_ru") == expected_kind_ru

        predicate_evidence = []
        for item in evidence:
            item_kind = item.get("kind")
            if item_kind in {
                "coastline", "coastline_wide", "tidal", "satellite"
            } or (item_kind == "polygon" and "sea_kind" in item):
                predicate_evidence.append(item)

        evidence_sources_ok = all(
            isinstance(item.get("source"), str) and bool(item.get("source"))
            for item in predicate_evidence
        )

        coast_event = next(
            (item for item in predicate_evidence if item.get("kind") == "coastline"),
            None,
        )
        coast_evidence_numeric = bool(
            coast_event and _num(coast_event.get("distance_m"))
        )

        polygon_events = [
            item for item in predicate_evidence
            if item.get("kind") == "polygon" and "sea_kind" in item
        ]
        polygon_evidence_numeric = bool(polygon_events) and all(
            _num(item.get("distance_m")) for item in polygon_events
        )

        satellite_event = next(
            (item for item in predicate_evidence if item.get("kind") == "satellite"),
            None,
        )
        sat_evidence_numeric = bool(
            satellite_event
            and _num(satellite_event.get("share"))
            and _num(satellite_event.get("threshold"))
        )

        tidal_event = next(
            (item for item in predicate_evidence if item.get("kind") == "tidal"),
            None,
        )
        tidal_evidence_numeric = bool(
            tidal_event and _num(tidal_event.get("distance_m"))
        )

        if "Probe Only Bay" in all_names:
            scenario = "polygon_only_bay"
        elif "Probe Harbour" in all_names:
            scenario = "priority_harbour_bay"
        elif "Probe Lagoon Choice" in all_names:
            scenario = "priority_lagoon_bay"
        elif "Probe Estuary" in all_names:
            scenario = "kind_estuary"
        elif "Port Jackson Probe" in all_names:
            scenario = "port_name_bay"
        elif "Probe Tidal Near" in all_names:
            scenario = "tidal_near_coast"
        elif "Probe Tidal Wide" in all_names:
            scenario = "tidal_wide_coast"
        elif "Probe Tidal Inland" in all_names:
            scenario = "tidal_inland"
        elif (
            _num(coast_m)
            and float(coast_m) == 1500.0
            and len(water) == 0
            and len(sea_polygons) == 0
        ):
            scenario = "coastline_1500"
        elif (
            _num(coast_m)
            and float(coast_m) == 5000.0
            and len(water) == 0
            and len(sea_polygons) == 0
        ):
            scenario = "coastline_5000"
        elif (
            coast_m is None
            and _num(coast_wide_m)
            and float(coast_wide_m) == 12000.0
            and len(water) == 0
            and len(sea_polygons) == 0
        ):
            scenario = "wide_only"
        else:
            scenario = "other"

        polygon_rule_ok = (input_polygon_count == 0) or (present is True)

        tidal_rule_ok = (
            (not (has_tidal_expected and not has_tidal_evidence))
            and (not (bool(tidal_items) and not tidal_near_zone and has_tidal_evidence))
        )

        emit(
            "SEA.DETECT",
            req=[
                "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                "REQ-0005", "REQ-0007",
            ],
            detail={
                "scenario": scenario,
                "present": present,
                "confidence": confidence,
                "kind": kind,
                "nearest_m": nearest_m,
                "deprecated": deprecated,
                "deprecated_checked": True,
                "deprecated_ok": deprecated_ok,
                "kind_ru_checked": True,
                "kind_ru_ok": kind_ru_ok,
                "has_coast_evidence": has_coast_evidence,
                "has_wide_evidence": has_wide_evidence,
                "has_polygon_evidence": has_polygon_evidence,
                "has_tidal_evidence": has_tidal_evidence,
                "has_satellite_evidence": has_satellite_evidence,
                "input_polygon_count": input_polygon_count,
                "polygon_rule_ok": polygon_rule_ok,
                "tidal_near_input": has_tidal_expected,
                "tidal_rule_ok": tidal_rule_ok,
                "sat_high_expected": sat_high_expected,
                "sat_high_ok": sat_high_ok,
                "sat_low_expected": sat_low_expected,
                "sat_low_ok": sat_low_ok,
                "nodata_expected": nodata_expected,
                "nodata_ok": nodata_ok,
                "unavailable_expected": unavailable_expected,
                "unavailable_ok": unavailable_ok,
                "recognized_evidence_count": len(predicate_evidence),
                "evidence_sources_ok": evidence_sources_ok,
                "coast_evidence_numeric": coast_evidence_numeric,
                "polygon_evidence_numeric": polygon_evidence_numeric,
                "sat_evidence_numeric": sat_evidence_numeric,
                "tidal_evidence_numeric": tidal_evidence_numeric,
            },
        )
    except Exception:
        return


def prove_sea_polygons(args, result):
    try:
        out = result if isinstance(result, list) else []
        items = [item for item in out if isinstance(item, dict)]

        def kept(name: str, kind: str | None = None) -> bool:
            for item in items:
                if item.get("name") != name:
                    continue
                if kind is None or item.get("kind") == kind:
                    return True
            return False

        bay_item = next(
            (item for item in items if item.get("name") == "Probe Bay"),
            None,
        )
        bay_distance = (
            _num(bay_item.get("distance_m")) if isinstance(bay_item, dict) else False
        )

        emit(
            "SEA.POLYGONS",
            req=["REQ-0006"],
            detail={
                "output_count": len(items),
                "probe_bay_kept": kept("Probe Bay", "bay"),
                "probe_bay_distance_numeric": bool(bay_distance),
                "probe_lagoon_kept": kept("Probe Lagoon", "lagoon"),
            },
        )
    except Exception:
        return


def prove_conflict_warning(args, result):
    try:
        sea_obj = _mapping_arg(args, "sea", index=0)
        if not sea_obj:
            return
        evidence = _evidence_items(sea_obj)
        has_satellite = any(item.get("kind") == "satellite" for item in evidence)
        present = sea_obj.get("present")
        expected_conflict = present is None and has_satellite
        actual_conflict = isinstance(result, str) and result.startswith("sea_conflict")
        warning_ok = actual_conflict if expected_conflict else (result is None)
        emit(
            "SEA.WARNING",
            req=["REQ-0011"],
            detail={
                "expected_conflict": expected_conflict,
                "actual_conflict": actual_conflict,
                "warning_ok": warning_ok,
            },
        )
    except Exception:
        return


def prove_model_facing(args, result):
    try:
        measured = _mapping_arg(args, "measured", index=0)
        sectors = measured.get("sectors") if isinstance(measured, dict) else None
        if not isinstance(sectors, list):
            sectors = []

        seen = []
        for sector in sectors:
            if not isinstance(sector, dict):
                continue
            rings = sector.get("rings")
            if not isinstance(rings, list) or len(rings) < 3:
                continue
            ring = rings[2]
            if not isinstance(ring, dict):
                continue
            value = ring.get("max_rel_elev_m")
            if _num(value):
                seen.append((sector.get("mountain"), float(value)))

        actual = result[0] if isinstance(result, (tuple, list)) and result else None
        reason = (
            result[1]
            if isinstance(result, (tuple, list)) and len(result) > 1
            else ""
        )
        reason_text = str(reason or "")

        empty_input = len(seen) == 0
        none_for_empty = empty_input and actual is None
        reason_nonempty = bool(reason_text.strip())

        best_mountain = None
        best_value = None
        for mountain, value in seen:
            if best_value is None or value > best_value:
                best_mountain = mountain
                best_value = value

        expected_facing = None
        facing_matches = None
        reason_has_mountain = None
        if not empty_input:
            best_name = str(best_mountain) if best_mountain is not None else ""
            az = _MOUNTAIN_AZ.get(best_name)
            if az is not None:
                expected_facing = (az + 180.0) % 360.0
                if _num(actual):
                    diff = abs(((float(actual) - expected_facing + 180.0) % 360.0) - 180.0)
                    facing_matches = diff < 1e-6
                else:
                    facing_matches = False
            reason_has_mountain = best_name in reason_text

        emit(
            "CLI.MODEL_FACING",
            req=["REQ-0009"],
            detail={
                "nonempty_input": not empty_input,
                "empty_input": empty_input,
                "facing": actual,
                "expected_facing": expected_facing,
                "facing_matches": facing_matches,
                "reason_has_mountain": reason_has_mountain,
                "none_for_empty": none_for_empty,
                "reason_nonempty": reason_nonempty,
            },
        )
    except Exception:
        return


def prove_load_osm(args, result):
    try:
        if not isinstance(result, dict):
            return
        path = _arg(args, "path", index=0)
        elements = result.get("elements")
        count = len(elements) if isinstance(elements, list) else 0
        emit(
            "CLI.OSM_FILE",
            req=["REQ-0010"],
            detail={
                "filename": os.path.basename(str(path)) if path is not None else "",
                "elements_count": count,
                "has_elements": isinstance(elements, list),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        if not isinstance(result, dict):
            return
        warnings = result.get("water_warnings")
        if not isinstance(warnings, list):
            warnings = []
        has_missing_warning = any(
            "признаки не получены" in str(line) for line in warnings
        )

        sea_obj = result.get("sea")
        if not isinstance(sea_obj, dict):
            sea_obj = {}
        present = sea_obj.get("present")
        confidence = sea_obj.get("confidence")

        evidence = _evidence_items(sea_obj)
        has_osm_sign = False
        for item in evidence:
            kind = item.get("kind")
            if kind in {
                "coastline", "coastline_wide", "tidal"
            } or (kind == "polygon" and "sea_kind" in item):
                has_osm_sign = True
                break

        missing_no_osm = has_missing_warning and not has_osm_sign
        missing_result_ok = (
            (not missing_no_osm)
            or (present is None and confidence == "low")
        )

        emit(
            "CLI.WATER",
            req=["REQ-0008"],
            detail={
                "has_missing_warning": has_missing_warning,
                "has_osm_sea_sign": has_osm_sign,
                "sea_present": present,
                "sea_confidence": confidence,
                "missing_no_osm": missing_no_osm,
                "missing_result_ok": missing_result_ok,
            },
        )
    except Exception:
        return


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:payload_polygons": prove_sea_polygons,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm,
    "geosite.cli:_measure_water": prove_measure_water,
}
