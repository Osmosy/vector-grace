from __future__ import annotations

import math

import numpy as np

from probe import emit

_MISSING = object()


def _get(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _num(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        value = float(value)
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    return None


def _has_code(violations, code):
    if not isinstance(violations, list):
        return False
    return any(isinstance(item, dict) and item.get("code") == code for item in violations)


def prove_validate(args, result):
    pack = args.get("pack") or {}
    violations = result if isinstance(result, list) else []
    radius_m = _num(args.get("radius_m"))
    if radius_m is None:
        radius_m = 20000.0
    dem_point = _num(args.get("dem_point"))

    sectors = pack.get("sectors") or []
    waters = pack.get("water") or []
    spirits = pack.get("four_spirits") or {}
    quality = pack.get("quality") or {}
    warnings = [str(x) for x in (quality.get("warnings") or [])]
    algo = pack.get("algo") or {}

    loop_high_ratio_not_inside = False
    loop_bad_ratio = False
    loop_valid = False

    nearest_negative = False
    nearest_beyond = False
    confluence_distance_negative = False
    duplicate_confluence = False
    distinct_confluence = False
    passing_river_same_mountain = False
    flow_chosen_without_rule = False
    low_flow_confidence = False
    closure_eq_one = False
    both_capped_closure_present = False
    both_capped_no_flag_closure = False
    both_capped_consistent = False
    zero_with_cap = False

    for water in waters:
        if not isinstance(water, dict):
            continue

        nearest = _num(water.get("nearest_m"))
        if nearest is not None:
            if nearest < 0:
                nearest_negative = True
            if nearest > radius_m:
                nearest_beyond = True

        loop = water.get("loop")
        if isinstance(loop, dict):  # loop object present
            ratio = _num(loop.get("ratio"))
            if ratio is None or ratio < 3.0:
                loop_bad_ratio = True
            else:
                if loop.get("site_inside") is True:
                    loop_valid = True
                else:
                    loop_high_ratio_not_inside = True

        confluences = water.get("confluences") or []
        conf_data = []
        for confluence in confluences:
            if not isinstance(confluence, dict):
                continue
            dist = _num(confluence.get("dist_m"))
            if dist is not None and dist < 0:
                confluence_distance_negative = True
            other = str(confluence.get("with"))
            conf_data.append((other, dist if dist is not None else 0.0))
        for i in range(len(conf_data)):
            for j in range(i + 1, len(conf_data)):
                other_i, dist_i = conf_data[i]
                other_j, dist_j = conf_data[j]
                if other_i == other_j and abs(dist_i - dist_j) < 50.0:
                    duplicate_confluence = True
                else:
                    distinct_confluence = True

        crossings = _num(water.get("crossings_2km")) or 0.0
        angle = _num(water.get("crossing_angle_deg")) or 0.0
        in_m = water.get("in_mountain")
        out_m = water.get("out_mountain")
        if (water.get("kind") == "river"
                and nearest is not None and nearest < 3000.0
                and crossings >= 2.0
                and angle >= 30.0
                and in_m is not None and in_m == out_m):
            passing_river_same_mountain = True

        if water.get("flow_chosen") and water.get("flow_rule") is None:
            flow_chosen_without_rule = True

        if water.get("flow_confidence") == "low":
            low_flow_confidence = True

        mouth = water.get("water_mouth")
        if isinstance(mouth, dict) and mouth:
            closure = _num(mouth.get("closure_index"))
            capped_sides = _num(mouth.get("capped_sides")) or 0.0
            capped_flag = mouth.get("width_capped") is True

            if closure is not None and abs(closure - 1.0) < 1e-12:
                closure_eq_one = True

            if capped_sides >= 2.0 and closure is not None:
                both_capped_closure_present = True
                if not capped_flag:
                    both_capped_no_flag_closure = True

            if (capped_sides >= 2.0
                    and closure is None
                    and mouth.get("closure_reason") == "flat_valley"
                    and capped_flag):
                both_capped_consistent = True

            cap_any = capped_flag or capped_sides > 0.0
            if cap_any:
                for key in ("closure_index", "width_m", "left_hill_m", "right_hill_m"):
                    val = _num(mouth.get(key))
                    if val is not None and abs(val) < 1e-12:
                        zero_with_cap = True

    bad_mountain = False
    bad_azimuth = False
    share_out_of_range = False
    for sector in sectors:
        if not isinstance(sector, dict):
            continue
        name = sector.get("mountain")
        if name not in set(__import__("geosite.geo", fromlist=["MOUNTAINS"]).MOUNTAINS):
            bad_mountain = True
        for key in ("from_deg", "to_deg"):
            deg = _num(sector.get(key))
            if deg is None or not (0.0 <= deg < 360.0):
                bad_azimuth = True
        for ring in sector.get("rings") or []:
            if not isinstance(ring, dict):
                continue
            for key in ("water_share", "hill_share"):
                val = _num(ring.get(key))
                if val is not None and not (0.0 <= val <= 1.0):
                    share_out_of_range = True

    continuity_out_of_range = False
    spirit_distance_negative = False
    for key in ("tortoise", "bird", "dragon", "tiger"):
        spirit = spirits.get(key) or {}
        if not isinstance(spirit, dict):
            continue
        cont = _num(spirit.get("continuity"))
        if cont is not None and not (0.0 <= cont <= 1.0):
            continuity_out_of_range = True
        dist_km = _num(spirit.get("dist_km"))
        if dist_km is not None and dist_km < 0.0:
            spirit_distance_negative = True

    site = pack.get("site") or {}
    elev = _num(site.get("elev_m"))
    elev_out_of_range = elev is not None and not (-430.0 <= elev <= 8850.0)
    dem_mismatch = (elev is not None and dem_point is not None
                    and abs(elev - dem_point) > 1.0)

    flow_warning_present = any(
        ("water.flow" in item or "flow_conflict" in item) for item in warnings
    )
    empty_algo = len(algo) == 0

    detail = {
        "i01": _has_code(violations, "I-01"),
        "i02": _has_code(violations, "I-02"),
        "i03": _has_code(violations, "I-03"),
        "i04": _has_code(violations, "I-04"),
        "i05": _has_code(violations, "I-05"),
        "i06": _has_code(violations, "I-06"),
        "i07": _has_code(violations, "I-07"),
        "i08": _has_code(violations, "I-08"),
        "i09": _has_code(violations, "I-09"),
        "i10": _has_code(violations, "I-10"),
        "i11": _has_code(violations, "I-11"),
        "i12": _has_code(violations, "I-12"),
        "loop_high_ratio_not_inside": loop_high_ratio_not_inside,
        "loop_bad_ratio": loop_bad_ratio,
        "loop_valid": loop_valid,
        "closure_eq_one": closure_eq_one,
        "both_capped_closure_present": both_capped_closure_present,
        "both_capped_no_flag_closure": both_capped_no_flag_closure,
        "both_capped_consistent": both_capped_consistent,
        "nearest_negative": nearest_negative,
        "nearest_beyond": nearest_beyond,
        "confluence_distance_negative": confluence_distance_negative,
        "spirit_distance_negative": spirit_distance_negative,
        "bad_mountain": bad_mountain,
        "bad_azimuth": bad_azimuth,
        "share_out_of_range": share_out_of_range,
        "continuity_out_of_range": continuity_out_of_range,
        "duplicate_confluence": duplicate_confluence,
        "distinct_confluence": distinct_confluence,
        "passing_river_same_mountain": passing_river_same_mountain,
        "flow_chosen_without_rule": flow_chosen_without_rule,
        "elev_out_of_range": elev_out_of_range,
        "dem_mismatch": dem_mismatch,
        "low_flow_confidence": low_flow_confidence,
        "flow_warning_present": flow_warning_present,
        "empty_algo": empty_algo,
        "zero_with_cap": zero_with_cap,
    }
    emit(
        "VALIDATE.DONE",
        req=[
            "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
            "REQ-0005", "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009",
        ],
        detail=detail,
    )


def prove_apply(args, result):
    quality = _get(result, "quality", {}) or {}
    violations = _get(quality, "violations", []) or []
    emit(
        "APPLY.DONE",
        req=["REQ-0010"],
        detail={
            "valid": _get(quality, "valid", None),
            "violations_count": len(violations) if hasattr(violations, "__len__") else 0,
        },
    )


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objects = result or []

    count_in = len(metrics) if hasattr(metrics, "__len__") else 0
    count_out = len(objects) if hasattr(objects, "__len__") else 0
    count_matches = count_in == count_out

    basic_keys = (
        "id", "name", "kind", "nearest_m", "in_mountain", "out_mountain",
        "bend", "straight_at_site", "tidal", "outflow_visible",
        "curvature_radius_m", "flow_ways_share", "crossings_2km",
        "crossing_angle_deg",
    )
    flow_keys = ("flow_chosen", "flow_rule", "flow_confidence")
    mouth_meta_keys = (
        "width_capped", "capped_sides", "closure_confidence", "enclosure",
    )

    basic_total = 0
    basic_matched = 0
    flow_total = 0
    flow_matched = 0
    cap_total = 0
    cap_matched = 0
    bend_total = 0
    bend_matched = 0

    pairs = zip(metrics, objects)
    for metric, obj in pairs:
        for key in basic_keys:
            expected = _get(metric, key, _MISSING)
            if expected is _MISSING:
                continue
            basic_total += 1
            actual = _get(obj, key, _MISSING)
            if actual is not _MISSING and actual == expected:
                basic_matched += 1

        for key in flow_keys:
            expected = _get(metric, key, _MISSING)
            if expected is _MISSING or expected is None:
                continue
            flow_total += 1
            actual = _get(obj, key, _MISSING)
            if actual is not _MISSING and actual == expected:
                flow_matched += 1

        input_mouth = _get(metric, "water_mouth", None)
        output_mouth = _get(obj, "water_mouth", None)
        if input_mouth is not None:
            for key in mouth_meta_keys:
                expected = _get(input_mouth, key, _MISSING)
                if expected is _MISSING or expected is None:
                    continue
                cap_total += 1
                actual = _get(output_mouth, key, _MISSING)
                if actual is not _MISSING and actual == expected:
                    cap_matched += 1

        expected_bend = _get(metric, "bend_kind", _MISSING)
        if expected_bend is not _MISSING and expected_bend is not None:
            bend_total += 1
            actual_bend = _get(obj, "bend_kind", _MISSING)
            if actual_bend is not _MISSING and actual_bend == expected_bend:
                bend_matched += 1

    detail = {
        "count_in": count_in,
        "count_out": count_out,
        "count_matches": count_matches,
        "basic_total": basic_total,
        "basic_matched": basic_matched,
        "basic_all_preserved": basic_total > 0 and basic_matched == basic_total,
        "flow_total": flow_total,
        "flow_matched": flow_matched,
        "flow_all_preserved": flow_total > 0 and flow_matched == flow_total,
        "cap_total": cap_total,
        "cap_matched": cap_matched,
        "cap_all_preserved": cap_total > 0 and cap_matched == cap_total,
        "bend_total": bend_total,
        "bend_matched": bend_matched,
        "bend_all_preserved": bend_total > 0 and bend_matched == bend_total,
    }
    emit("TO_OBJECTS.DONE", req=["REQ-0011", "REQ-0012", "REQ-0013", "REQ-0014"], detail=detail)


def prove_water_mask(args, result):
    features = args.get("features") or []
    grid = args.get("grid")
    radius_px = args.get("radius_px", 1)
    try:
        radius_px = int(radius_px)
    except Exception:
        radius_px = -1

    arr = np.asarray(result)
    grid_data = _get(grid, "data", None)
    grid_shape = tuple(grid_data.shape) if grid_data is not None and hasattr(grid_data, "shape") else None
    shape_matches = grid_shape is not None and tuple(arr.shape) == grid_shape
    is_bool = str(arr.dtype) == "bool"
    nonzero_pixels = int(arr.astype(bool).sum()) if arr.size else 0

    has_features = len(features) > 0
    has_closed = False
    for feature in features:
        coords = _get(feature, "coords", None) or []
        if len(coords) > 3:
            first = coords[0]
            last = coords[-1]
            if first[0] == last[0] and first[1] == last[1]:
                has_closed = True
                break

    emit(
        "WATER_MASK.DONE",
        req=["REQ-0015"],
        detail={
            "has_features": has_features,
            "has_closed": has_closed,
            "radius_px": radius_px,
            "shape_matches": bool(shape_matches),
            "is_bool": bool(is_bool),
            "nonzero_pixels": nonzero_pixels,
        },
    )


def prove_sector_water_share(args, result):
    mask = np.asarray(args.get("mask"), dtype=bool).ravel()
    frame = args.get("frame")
    bearing = np.asarray(_get(frame, "bearing", []), dtype=float).ravel()
    dist = np.asarray(_get(frame, "dist", []), dtype=float).ravel()
    valid = np.asarray(_get(frame, "valid", []), dtype=bool).ravel()

    ring_km = args.get("ring_km") or (0.0, 0.0)
    r0 = float(ring_km[0]) * 1000.0
    r1 = float(ring_km[1]) * 1000.0

    from geosite import geo
    names = list(geo.MOUNTAINS)

    ring_mask = (dist >= r0) & (dist < r1) & valid
    counts = [0] * 24
    water_counts = [0] * 24

    n = min(len(mask), len(bearing), len(dist), len(valid))
    for i in range(n):
        if not ring_mask[i]:
            continue
        b = float(bearing[i]) % 360.0
        idx = int(math.floor((b + 7.5) / 15.0)) % 24
        counts[idx] += 1
        if mask[i]:
            water_counts[idx] += 1

    expected = {}
    for idx, name in enumerate(names):
        expected[name] = round(water_counts[idx] / counts[idx], 3) if counts[idx] else 0.0

    result_dict = result if isinstance(result, dict) else {}
    names_match = set(result_dict.keys()) == set(names)
    fractions_unit = True
    independent_match = names_match
    nonzero_sector_count = 0

    for name in names:
        value = result_dict.get(name)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if not (0.0 <= float(value) <= 1.0):
                fractions_unit = False
            if float(value) > 0.0:
                nonzero_sector_count += 1
        else:
            fractions_unit = False
            independent_match = False
            continue
        if abs(round(float(value), 6) - round(float(expected.get(name, 0.0)), 6)) > 1e-9:
            independent_match = False

    emit(
        "SECTOR_WATER.DONE",
        req=["REQ-0016"],
        detail={
            "n_sectors": len(result_dict),
            "names_match": names_match,
            "fractions_unit": fractions_unit,
            "independent_match": independent_match,
            "nonzero_sector_count": nonzero_sector_count,
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:water_mask": prove_water_mask,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
}
