from __future__ import annotations

import gzip
import json
import math
import os
from pathlib import Path

from probe import emit


def _as_float(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _obj_get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _has_violation(violations, code, prefix=None, exact=None):
    for item in violations or []:
        if not isinstance(item, dict) or item.get("code") != code:
            continue
        path = str(item.get("path", ""))
        if prefix is not None and not path.startswith(prefix):
            continue
        if exact is not None and path != exact:
            continue
        return True
    return False


def _affine6(transform):
    return (
        float(transform.a),
        float(transform.b),
        float(transform.c),
        float(transform.d),
        float(transform.e),
        float(transform.f),
    )


def prove_read_hgt(args, result):
    import numpy as np

    path = Path(args.get("path"))
    with gzip.open(path, "rb") as fh:
        raw = fh.read()

    side = int(round(math.sqrt(len(raw) / 2)))
    vals = np.frombuffer(raw, dtype=">i2").reshape(side, side).astype(np.float64)
    data, transform = result
    arr = np.asarray(data)

    nodata = vals == -32768
    raw_nodata_count = int(np.sum(nodata))
    nodata_all_nan = bool(np.all(np.isnan(arr[nodata]))) if raw_nodata_count else True

    valid = ~nodata
    valid_preserved = bool(np.allclose(arr[valid], vals[valid], atol=1e-3)) if np.any(valid) else True
    shape_ok = tuple(arr.shape) == (side, side)

    name = path.name.split(".")[0]
    lat_floor = int(name[1:3]) * (1 if name[0] == "N" else -1)
    lon_floor = int(name[4:7]) * (1 if name[3] == "E" else -1)
    step = 1.0 / (side - 1) if side > 1 else 0.0
    origin_ok = bool(
        abs(float(transform.c) - lon_floor) < 1e-9
        and abs(float(transform.f) - (lat_floor + 1.0)) < 1e-9
        and abs(float(transform.a) - step) < 1e-9
        and float(transform.e) < 0
    )

    emit(
        "DEM.HGT",
        req=["REQ-0001"],
        detail={
            "raw_nodata_count": raw_nodata_count,
            "nodata_all_nan": nodata_all_nan,
            "valid_preserved": valid_preserved,
            "shape_ok": shape_ok,
            "origin_ok": origin_ok,
        },
    )


def prove_load_dem(args, result):
    from geosite import dem as dem_module

    requested_source = args.get("source")
    env_source = os.environ.get("GEOSITE_DEM")
    requested = str(requested_source or env_source or "auto").lower()
    source = getattr(result, "source", None)
    label = getattr(result, "label", "")
    expected = {
        "copernicus": dem_module.DEM_LABEL,
        "srtm": dem_module.SRTM_LABEL,
    }.get(source)
    source_label_consistent = expected is not None and label == expected

    emit(
        "DEM.LOAD",
        req=["REQ-0002"],
        detail={
            "requested": requested,
            "source": source,
            "source_label_consistent": source_label_consistent,
        },
    )


def prove_smooth(args, result):
    import numpy as np

    grid = args.get("grid")
    if grid is None or result is None:
        return
    src = np.asarray(grid.data)
    dst = np.asarray(result.data)
    if src.size == 0 or src.size > 200000 or dst.shape != src.shape:
        return

    finite = src[np.isfinite(src)]
    if finite.size == 0:
        return

    median = float(np.median(finite))
    peak_excess = float(np.max(finite) - median)
    has_nan = bool(np.any(np.isnan(src)))
    nan_preserved = bool(np.all(np.isnan(dst[np.isnan(src)]))) if has_nan else True
    shape_same = src.shape == dst.shape
    transform_same = bool(np.allclose(_affine6(grid.transform), _affine6(result.transform), atol=1e-12))
    crs_same = str(grid.crs) == str(result.crs)

    try:
        peak_flat = int(np.nanargmax(src))
        peak_index = np.unravel_index(peak_flat, src.shape)
        peak_before = float(src[peak_index])
        peak_after = float(dst[peak_index])
        spike_attenuated = bool(
            math.isfinite(peak_after)
            and abs(peak_after - median) < abs(peak_before - median)
        )
    except Exception:
        spike_attenuated = False

    emit(
        "DEM.SMOOTH",
        req=["REQ-0003"],
        detail={
            "peak_excess": peak_excess,
            "has_nan": has_nan,
            "shape_same": shape_same,
            "nan_preserved": nan_preserved,
            "transform_same": transform_same,
            "crs_same": crs_same,
            "spike_attenuated": spike_attenuated,
        },
    )


def prove_gradient(args, result):
    import numpy as np

    grid = args.get("grid")
    if grid is None or result is None:
        return
    z = np.asarray(grid.data, dtype="float64")
    if z.size == 0 or z.size > 50000:
        return

    slope_arr, aspect_arr = result
    slope_arr = np.asarray(slope_arr)
    aspect_arr = np.asarray(aspect_arr)

    mask = np.isfinite(z)
    if int(np.sum(mask)) < 8 or slope_arr.size == 0 or aspect_arr.size == 0:
        emit("DEM.GRADIENT", req=["REQ-0004"], detail={"planar_fit": False})
        return

    rows, cols = np.nonzero(mask)
    values = z[rows, cols]
    resolution = float(getattr(grid, "resolution_m", 1.0) or 1.0)
    x = cols.astype("float64") * resolution
    y = -rows.astype("float64") * resolution
    design = np.column_stack([x, y, np.ones_like(x)])

    coef, *_ = np.linalg.lstsq(design, values, rcond=None)
    a, b, _ = [float(v) for v in coef]
    predicted = design @ coef
    rmse = float(np.sqrt(np.mean((values - predicted) ** 2)))
    scale = max(1.0, float(np.max(np.abs(values))))
    planar_fit = rmse < max(1e-3, 1e-4 * scale)

    expected_slope = math.degrees(math.atan(math.hypot(a, b)))
    expected_aspect = math.degrees(math.atan2(-a, -b)) % 360.0

    mid_r, mid_c = z.shape[0] // 2, z.shape[1] // 2
    got_slope = float(slope_arr[mid_r, mid_c])
    got_aspect = float(aspect_arr[mid_r, mid_c])
    slope_match = bool(math.isfinite(got_slope) and abs(got_slope - expected_slope) <= 0.25)
    aspect_diff = abs((got_aspect - expected_aspect + 180.0) % 360.0 - 180.0)
    aspect_match = bool(math.isfinite(got_aspect) and aspect_diff <= 1.5)

    emit(
        "DEM.GRADIENT",
        req=["REQ-0004"],
        detail={
            "planar_fit": planar_fit,
            "expected_slope_deg": expected_slope,
            "slope_match": slope_match,
            "aspect_match": aspect_match,
        },
    )


def prove_tiles_for_bbox(args, result):
    lat_min = float(args.get("lat_min"))
    lat_max = float(args.get("lat_max"))
    lon_min = float(args.get("lon_min"))
    lon_max = float(args.get("lon_max"))
    tiles = [tuple(int(v) for v in item) for item in (result or [])]

    required = {
        (la, lo)
        for la in range(math.floor(lat_min), math.floor(lat_max) + 1)
        for lo in range(math.floor(lon_min), math.floor(lon_max) + 1)
    }
    actual = set(tiles)
    covers_required = required.issubset(actual)
    unique = len(tiles) == len(actual)

    emit(
        "DEM.TILES",
        req=["REQ-0005"],
        detail={
            "covers_required": covers_required,
            "unique": unique,
            "count": len(tiles),
        },
    )


def _count_empty_containers(value):
    total = 0
    if isinstance(value, dict):
        if not value:
            total += 1
        for item in value.values():
            total += _count_empty_containers(item)
    elif isinstance(value, list):
        if not value:
            total += 1
        for item in value:
            total += _count_empty_containers(item)
    return total


def prove_prune(args, result):
    value = args.get("value")
    if not isinstance(value, dict):
        return
    has_probe = all(k in value for k in ("probe_outer", "probe_list", "keep"))
    if not has_probe:
        return

    empty_count = _count_empty_containers(result)
    source_null_preserved = isinstance(result, dict) and "source" in result and result.get("source") is None
    ordinary_null_dropped = isinstance(result, dict) and "dropped" not in result
    keep_value_preserved = isinstance(result, dict) and result.get("keep") == value.get("keep")

    emit(
        "PACK.PRUNE",
        req=["REQ-0007"],
        detail={
            "has_probe": True,
            "empty_container_count": empty_count,
            "source_null_preserved": source_null_preserved,
            "ordinary_null_dropped": ordinary_null_dropped,
            "keep_value_preserved": keep_value_preserved,
        },
    )


def prove_dump_pack(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict) or payload.get("_probe") != "dump":
        return

    text = str(result)
    try:
        parsed = json.loads(text)
        json_valid = True
    except Exception:
        parsed = {}
        json_valid = False

    water = payload.get("water") or []
    water_roundtrip = json_valid and parsed.get("water") == water
    compact_water = bool(
        json_valid
        and all(
            json.dumps(item, ensure_ascii=False, separators=(",", ":")) in text
            for item in water
        )
    )

    emit(
        "PACK.DUMP",
        req=["REQ-0006"],
        detail={
            "has_water_count": len(water),
            "json_valid": json_valid,
            "water_roundtrip": water_roundtrip,
            "compact_water": compact_water,
        },
    )


def prove_attribution(args, result):
    cover = args.get("cover")
    cover_truthy = bool(cover)
    has_worldcover = any("WorldCover" in str(item) for item in (result or []))
    emit(
        "PACK.ATTR",
        req=["REQ-0010"],
        detail={
            "cover_truthy": cover_truthy,
            "has_worldcover": has_worldcover,
        },
    )


def prove_build_pack(args, result):
    out_dir = Path(args.get("out_dir"))
    pack_path = out_dir / "site_pack.json"
    figures_dir = out_dir / "figures"

    written = pack_path.exists()
    parsed = {}
    if written:
        try:
            parsed = json.loads(pack_path.read_text(encoding="utf-8"))
        except Exception:
            parsed = {}

    schema_expected = getattr(result, "schema_id", "site_pack/2")
    schema_ok = bool(written and parsed.get("schema") == schema_expected)
    rose_exists = (figures_dir / "rose24.svg").exists()
    horizon_exists = (figures_dir / "horizon.svg").exists()
    hillshade_exists = (figures_dir / "hillshade_macro.png").exists()

    dem_source = str(args.get("dem_source") or "copernicus")
    attribution = list(getattr(result, "attribution", []) or [])
    has_copernicus_attr = any("Copernicus" in str(item) for item in attribution)
    has_srtm_attr = any(("SRTM" in str(item) or "NASA/USGS" in str(item)) for item in attribution)

    emit(
        "PACK.BUILD",
        req=["REQ-0011"],
        detail={
            "written": written,
            "schema_ok": schema_ok,
            "rose_exists": rose_exists,
            "horizon_exists": horizon_exists,
            "hillshade_exists": hillshade_exists,
            "dem_source": dem_source,
            "has_copernicus_attr": has_copernicus_attr,
            "has_srtm_attr": has_srtm_attr,
        },
    )


def prove_trim_water(args, result):
    objects = list(args.get("objects") or [])
    kept = list(result or [])
    kept_ids = {str(_obj_get(item, "id")) for item in kept}

    for item in objects:
        wid = _obj_get(item, "id")
        if wid is None or not str(wid).startswith("probe-"):
            continue

        kind = str(_obj_get(item, "kind", "") or "")
        nearest = _as_float(_obj_get(item, "nearest_m"))
        effective_nearest = 1e9 if nearest is None else nearest
        confluences = _obj_get(item, "confluences", None)
        has_confluences = bool(confluences)

        is_watercourse = kind in {"river", "stream", "canal", "culvert"}
        if is_watercourse and effective_nearest <= 3000.0:
            expected = True
        elif kind in {"dock", "sea"} and effective_nearest <= 2000.0:
            expected = True
        elif effective_nearest <= 1000.0:
            expected = True
        elif has_confluences:
            expected = True
        else:
            expected = False

        actual = str(wid) in kept_ids or any(entry is item for entry in kept)
        emit(
            "PACK.TRIM",
            req=["REQ-0008"],
            detail={
                "id": str(wid),
                "kind": kind,
                "expected_keep": expected,
                "actual_keep": bool(actual),
                "has_confluences": has_confluences,
            },
        )


def prove_strip_area_fields(args, result):
    props = args.get("props")
    if not isinstance(props, dict):
        return
    wid = str(props.get("id", ""))
    if not wid.startswith("probe-"):
        return

    out = result if isinstance(result, dict) else {}
    is_area = props.get("geom") == "area"

    emit(
        "PACK.STRIP",
        req=["REQ-0009"],
        detail={
            "is_area": is_area,
            "input_has_length": "length_2km_m" in props,
            "input_has_same_reason": "same_mountain_reason" in props,
            "has_in_mountain": "in_mountain" in out,
            "has_loop": "loop" in out,
            "has_length": "length_2km_m" in out,
            "has_same_reason": "same_mountain_reason" in out,
            "kept_nearest": "nearest_m" in out,
            "kept_kind": "kind" in out,
        },
    )


def prove_validate(args, result):
    pack = args.get("pack") or {}
    violations = result or []
    waters = pack.get("water") or []

    for index, water in enumerate(waters):
        if not isinstance(water, dict):
            continue
        wid = water.get("id", "?")
        prefix = f"water[{index}]"

        loop = water.get("loop")
        if isinstance(loop, dict) and loop:
            ratio = _as_float(loop.get("ratio"))
            turn = _as_float(loop.get("turn_deg"))
            area = _as_float(loop.get("area_k"))
            ratio_ok = ratio is not None and ratio >= 3.0
            turn_ok = turn is not None and turn >= 180.0
            area_ok = area is not None and area >= 0.05
            should_violation = not (ratio_ok and turn_ok and area_ok)
            emit(
                "VALIDATE.LOOP",
                req=["REQ-0012"],
                detail={
                    "index": index,
                    "id": str(wid),
                    "ratio_ok": ratio_ok,
                    "turn_ok": turn_ok,
                    "area_ok": area_ok,
                    "should_violation": should_violation,
                    "has_i05": _has_violation(violations, "I-05", prefix=prefix),
                },
            )

        nearest = _as_float(water.get("nearest_m"))
        geom = water.get("geom", "line")
        visible_false = water.get("visible") is False
        hidden_share = _as_float(water.get("hidden_share"))
        hidden_ge = hidden_share is not None and hidden_share >= 0.8
        hidden_lt = hidden_share is not None and 0.0 < hidden_share < 0.8
        is_hidden = visible_false or hidden_ge

        length = _as_float(water.get("length_2km_m"))
        if length is not None:
            long_enough = length >= 500.0
        else:
            crossings = _as_float(water.get("crossings_2km"))
            long_enough = (crossings or 0.0) >= 2.0

        angle = _as_float(water.get("crossing_angle_deg")) or 0.0
        has_loop = bool(water.get("loop"))
        should_check = bool(
            nearest is not None
            and nearest < 3000.0
            and geom == "line"
            and not is_hidden
            and not has_loop
            and long_enough
            and angle >= 30.0
        )
        in_mountain = water.get("in_mountain")
        out_mountain = water.get("out_mountain")
        should_i07 = bool(
            should_check
            and in_mountain is not None
            and in_mountain == out_mountain
        )
        emit(
            "VALIDATE.I07",
            req=["REQ-0013"],
            detail={
                "index": index,
                "id": str(wid),
                "hidden_share_lt_threshold": hidden_lt,
                "hidden_share_ge_threshold": hidden_ge,
                "should_violation": should_i07,
                "has_i07": _has_violation(violations, "I-07", prefix=prefix),
            },
        )

        flow_present = "flow_chosen" in water
        missing_flow_conf = bool(flow_present and "flow_confidence" not in water)
        mouth = water.get("water_mouth")
        mouth_dict = mouth if isinstance(mouth, dict) else {}
        mouth_heuristic_present = (
            "closure_index" in mouth_dict or "enclosure" in mouth_dict
        )
        missing_mouth_conf = bool(
            mouth_heuristic_present and "closure_confidence" not in mouth_dict
        )
        emit(
            "VALIDATE.I10",
            req=["REQ-0015"],
            detail={
                "index": index,
                "id": str(wid),
                "missing_flow_conf": missing_flow_conf,
                "missing_mouth_conf": missing_mouth_conf,
                "has_i10": _has_violation(violations, "I-10", prefix=prefix),
            },
        )

        if mouth_dict:
            closure = _as_float(mouth_dict.get("closure_index"))
            capped = mouth_dict.get("width_capped")
            capped_sides = _as_float(mouth_dict.get("capped_sides")) or 0.0
            should_i04 = bool(
                closure is not None and capped is True and capped_sides >= 2.0
            )
            cap_active = capped is True or capped_sides > 0.0
            zero_metric = any(
                key in mouth_dict and _as_float(mouth_dict.get(key)) == 0.0
                for key in ("closure_index", "width_m", "left_hill_m", "right_hill_m")
            )
            should_i12 = bool(cap_active and zero_metric)
            emit(
                "VALIDATE.MOUTH",
                req=["REQ-0017"],
                detail={
                    "index": index,
                    "id": str(wid),
                    "should_i04": should_i04,
                    "has_i04": _has_violation(violations, "I-04", prefix=prefix),
                    "should_i12": should_i12,
                    "has_i12": _has_violation(violations, "I-12", prefix=prefix),
                },
            )

        confluences = water.get("confluences") or []
        seen = []
        should_duplicate = False
        for conf in confluences:
            if not isinstance(conf, dict):
                continue
            other = str(conf.get("with"))
            dist = _as_float(conf.get("dist_m")) or 0.0
            for previous_other, previous_dist in seen:
                if other == previous_other and abs(dist - previous_dist) < 50.0:
                    should_duplicate = True
            seen.append((other, dist))
        emit(
            "VALIDATE.I06",
            req=["REQ-0018"],
            detail={
                "index": index,
                "id": str(wid),
                "should_duplicate": should_duplicate,
                "has_i06": _has_violation(violations, "I-06", prefix=prefix),
            },
        )

        should_i08 = bool(water.get("flow_chosen") and water.get("flow_rule") is None)
        emit(
            "VALIDATE.FLOW",
            req=["REQ-0019"],
            detail={
                "index": index,
                "id": str(wid),
                "should_i08": should_i08,
                "has_i08": _has_violation(violations, "I-08", prefix=prefix),
            },
        )

    algo = pack.get("algo") or {}
    try:
        from geosite import pack as pack_module

        pack_code_version = getattr(pack_module, "ALGO_VERSION", None)
    except Exception:
        pack_code_version = None
    try:
        from geosite import water as water_module

        water_code_version = getattr(water_module, "ALGO_VERSION", None)
    except Exception:
        water_code_version = None

    pack_present = "pack" in algo
    pack_matches = bool(pack_present and algo.get("pack") == pack_code_version)
    water_present = "water" in algo
    water_matches = bool(water_present and algo.get("water") == water_code_version)

    emit(
        "VALIDATE.ALGO",
        req=["REQ-0016"],
        detail={
            "pack_present": pack_present,
            "pack_matches_code": pack_matches,
            "has_i11_pack": _has_violation(violations, "I-11", exact="algo.pack"),
            "water_present": water_present,
            "water_matches_code": water_matches,
            "has_i11_water": _has_violation(violations, "I-11", exact="algo.water"),
        },
    )

    cover = pack.get("land_cover") or {}
    total = 0.0
    for key in ("water_wc", "built", "tree", "open"):
        value = _as_float(cover.get(key))
        if value is not None:
            total += value
    should_i15_cover = total > 1.001
    has_i15_cover = _has_violation(violations, "I-15", exact="land_cover")
    emit(
        "VALIDATE.COVER",
        req=["REQ-0020"],
        detail={
            "should_i15_cover": should_i15_cover,
            "has_i15_cover": has_i15_cover,
        },
    )


def prove_warnings(args, result):
    pack = args.get("pack") or {}
    items = list(result or [])
    warnings_text = [str(item) for item in items]

    hidden_candidates = 0
    hidden_warnings = 0
    visible_candidates = 0
    visible_warnings = 0

    for water in pack.get("water") or []:
        if not isinstance(water, dict):
            continue
        reason = water.get("same_mountain_reason")
        if not reason or reason == "вне круга выборки":
            continue
        if water.get("geom", "line") != "line":
            continue
        nearest = _as_float(water.get("nearest_m"))
        if nearest is None or nearest >= 3000.0:
            continue

        wid = str(water.get("id") or "?")
        emitted_for_object = any(wid in text for text in warnings_text)

        hidden_share = _as_float(water.get("hidden_share"))
        hidden = water.get("visible") is False or (
            hidden_share is not None and hidden_share >= 0.8
        )

        if hidden:
            hidden_candidates += 1
            if emitted_for_object:
                hidden_warnings += 1
        else:
            visible_candidates += 1
            if emitted_for_object:
                visible_warnings += 1

    emit(
        "VALIDATE.WARNINGS",
        req=["REQ-0014"],
        detail={
            "hidden_candidate": hidden_candidates > 0,
            "hidden_warning_count": hidden_warnings,
            "visible_candidate": visible_candidates > 0,
            "visible_warning_count": visible_warnings,
        },
    )


def prove_apply_to_pack(args, result):
    pack = args.get("pack") or {}
    violations = args.get("violations") or []
    quality = pack.get("quality") or {}
    expected_valid = len(violations) == 0
    valid_matches = quality.get("valid") is expected_valid
    violations_recorded = quality.get("violations") == violations

    emit(
        "VALIDATE.APPLY",
        req=["REQ-0021"],
        detail={
            "violations_count": len(violations),
            "valid_matches": valid_matches,
            "violations_recorded": violations_recorded,
        },
    )


PROVE = {
    "geosite.dem:read_hgt": prove_read_hgt,
    "geosite.dem:load_dem": prove_load_dem,
    "geosite.dem:smooth": prove_smooth,
    "geosite.dem:gradient": prove_gradient,
    "geosite.dem:tiles_for_bbox": prove_tiles_for_bbox,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:_dump_pack": prove_dump_pack,
    "geosite.pack:_attribution": prove_attribution,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:_strip_area_fields": prove_strip_area_fields,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply_to_pack,
}
