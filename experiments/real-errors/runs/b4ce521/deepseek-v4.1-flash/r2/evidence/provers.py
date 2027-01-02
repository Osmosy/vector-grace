from __future__ import annotations

import json
import math
from pathlib import Path

from probe import emit


def _arg(args, name, pos=None, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
    return default


def _field(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _seq_from_args(args):
    if isinstance(args, dict):
        for value in args.values():
            if isinstance(value, (list, tuple)):
                return value
    return []


def _line_from_args(args):
    if isinstance(args, dict):
        for value in args.values():
            if isinstance(value, dict) and "hidden_share" in value:
                return value
            if hasattr(value, "hidden_share"):
                return value
    return None


def _float_or_none(value):
    try:
        if value is None:
            return None
        value = float(value)
        if math.isnan(value):
            return None
        return value
    except Exception:
        return None


def prove_read_hgt(args, result):
    try:
        import numpy as np

        arr, transform = result
        nan_count = int(np.isnan(arr).sum())
        emit("DEM.READ_HGT", req=["REQ-0001"], detail={
            "has_nan": nan_count > 0,
            "nan_count": nan_count,
            "shape0": int(arr.shape[0]),
            "transform_f": float(transform.f),
        })
    except Exception as exc:
        emit("DEM.READ_HGT", req=["REQ-0001"], detail={"probe_error": str(exc)})


def prove_load_dem(args, result):
    try:
        source = getattr(result, "source", None)
        label = str(getattr(result, "label", "") or "")
        emit("DEM.LOAD_DEM", req=["REQ-0002"], detail={
            "source": source,
            "label_has_srtm": "srtm" in label.lower(),
        })
    except Exception as exc:
        emit("DEM.LOAD_DEM", req=["REQ-0002"], detail={"probe_error": str(exc)})


def prove_tiles_for_bbox(args, result):
    try:
        lat_min = _arg(args, "lat_min", 0)
        lat_max = _arg(args, "lat_max", 1)
        lon_min = _arg(args, "lon_min", 2)
        lon_max = _arg(args, "lon_max", 3)
        lats = sorted({int(x[0]) for x in result})
        lons = sorted({int(x[1]) for x in result})
        probe_case = (
            lat_min is not None and lat_max is not None
            and lon_min is not None and lon_max is not None
            and abs(float(lat_min) - 51.2) < 1e-9
            and abs(float(lat_max) - 52.8) < 1e-9
            and abs(float(lon_min) - (-0.2)) < 1e-9
            and abs(float(lon_max) - 0.2) < 1e-9
        )
        emit("DEM.TILES", req=["REQ-0003"], detail={
            "probe_case": probe_case,
            "lat_count": len(lats),
            "lon_count": len(lons),
            "n_tiles": len(result),
        })
    except Exception as exc:
        emit("DEM.TILES", req=["REQ-0003"], detail={"probe_error": str(exc)})


def prove_smooth(args, result):
    try:
        window = _float_or_none(_arg(args, "window_m", 1))
        grid = result
        transform = grid.transform
        step = float(grid.resolution_m)
        point = grid.point_value(
            float(transform.c) - 0.2 * step,
            float(transform.f) + 0.2 * step,
        )
        outside_is_nan = bool(math.isnan(float(point)))
        emit("DEM.SMOOTH", req=["REQ-0005"], detail={
            "probe_marker": window is not None and abs(window - 311.0) < 1e-9,
            "outside_is_nan": outside_is_nan,
            "window_m": window,
        })
    except Exception as exc:
        emit("DEM.SMOOTH", req=["REQ-0005"], detail={"probe_error": str(exc)})


def prove_load_srtm(args, result):
    try:
        import numpy as np

        lat = _float_or_none(_arg(args, "lat", 0))
        lon = _float_or_none(_arg(args, "lon", 1))
        radius = _float_or_none(_arg(args, "radius_km", 2))
        data = result.data
        finite = data[np.isfinite(data)]
        max_value = float(finite.max()) if finite.size else None
        emit("DEM.SRTM_MOSAIC", req=["REQ-0004"], detail={
            "probe_case": (
                lat is not None and lon is not None and radius is not None
                and abs(lat - 0.5) < 1e-9
                and abs(lon - 0.95) < 1e-9
                and abs(radius - 22.0) < 1e-9
            ),
            "max_gt500": max_value is not None and max_value > 500.0,
            "max_value": max_value,
        })
    except Exception as exc:
        emit("DEM.SRTM_MOSAIC", req=["REQ-0004"], detail={"probe_error": str(exc)})


def prove_trim_water(args, result):
    try:
        objects = _arg(args, "objects", 0, []) or []
        kept = list(result or [])
        zero_present = any(
            _float_or_none(_field(item, "nearest_m")) == 0.0
            for item in objects
        )
        zero_kept = any(
            _float_or_none(_field(item, "nearest_m")) == 0.0
            for item in kept
        )
        emit("PACK.TRIM_WATER", req=["REQ-0006"], detail={
            "zero_case": zero_present,
            "zero_kept": zero_kept,
            "n_in": len(objects),
            "n_out": len(kept),
        })
    except Exception as exc:
        emit("PACK.TRIM_WATER", req=["REQ-0006"], detail={"probe_error": str(exc)})


def prove_prune(args, result):
    try:
        value = _arg(args, "value", 0)
        if not isinstance(value, dict) or "probe_marker" not in value:
            return
        res = result if isinstance(result, dict) else {}
        nested = res.get("nested") if isinstance(res.get("nested"), dict) else {}
        emit("PACK.PRUNE", req=["REQ-0007"], detail={
            "flow_dem_dir_null": ("flow_dem_dir" in res and res.get("flow_dem_dir") is None),
            "confidence_null": ("confidence" in res and res.get("confidence") is None),
            "nested_water_share_null": ("water_share" in nested and nested.get("water_share") is None),
            "foo_dropped": "foo" not in res,
            "empty_list_dropped": "empty_list" not in res,
            "empty_dict_dropped": "empty_dict" not in res,
            "nested_drop_dropped": "drop" not in nested,
            "zero_kept": res.get("zero") == 0,
            "false_kept": res.get("false_value") is False,
        })
    except Exception as exc:
        emit("PACK.PRUNE", req=["REQ-0007"], detail={"probe_error": str(exc)})


def prove_strip_area(args, result):
    try:
        props = _arg(args, "props", 0)
        if not isinstance(props, dict) or "probe_marker" not in props:
            return
        res = result if isinstance(result, dict) else {}
        emit("PACK.STRIP_AREA", req=["REQ-0008"], detail={
            "is_area": props.get("geom") == "area",
            "dropped_in_mountain": "in_mountain" not in res,
            "dropped_confluences": "confluences" not in res,
            "dropped_mouth": "water_mouth" not in res,
            "kept_nearest": "nearest_m" in res,
            "kept_name": "name" in res,
        })
    except Exception as exc:
        emit("PACK.STRIP_AREA", req=["REQ-0008"], detail={"probe_error": str(exc)})


def prove_dump_pack(args, result):
    try:
        payload = _arg(args, "payload", 0)
        if not isinstance(payload, dict) or "probe_marker" not in payload:
            return
        text = str(result)
        parsed = None
        valid = False
        try:
            parsed = json.loads(text)
            valid = True
        except Exception:
            valid = False
        water = parsed.get("water") if isinstance(parsed, dict) else None
        emit("PACK.DUMP", req=["REQ-0009"], detail={
            "valid_json": valid,
            "water_len": len(water) if isinstance(water, list) else None,
            "no_placeholder": "__WATER_PLACEHOLDER__" not in text,
        })
    except Exception as exc:
        emit("PACK.DUMP", req=["REQ-0009"], detail={"probe_error": str(exc)})


def prove_attribution(args, result):
    try:
        cover = _arg(args, "cover", 0)
        lines = [str(x) for x in (result or [])]
        text = " | ".join(lines)
        emit("PACK.ATTRIBUTION", req=["REQ-0010"], detail={
            "cover_present": bool(cover),
            "has_osm": "OpenStreetMap" in text,
            "has_copernicus": "Copernicus" in text,
            "has_wc": "WorldCover" in text,
        })
    except Exception as exc:
        emit("PACK.ATTRIBUTION", req=["REQ-0010"], detail={"probe_error": str(exc)})


def prove_build_pack(args, result):
    try:
        out_dir_value = _arg(args, "out_dir", None)
        out_dir = Path(out_dir_value) if out_dir_value is not None else None
        schema = getattr(result, "schema_id", None) or getattr(result, "schema", None)
        sectors = getattr(result, "sectors", []) or []
        emit("PACK.BUILD", req=["REQ-0011"], detail={
            "schema": schema,
            "sectors": len(sectors),
            "site_pack_exists": bool(out_dir and (out_dir / "site_pack.json").exists()),
            "rose_exists": bool(out_dir and (out_dir / "figures" / "rose24.svg").exists()),
            "horizon_exists": bool(out_dir and (out_dir / "figures" / "horizon.svg").exists()),
        })
    except Exception as exc:
        emit("PACK.BUILD", req=["REQ-0011"], detail={"probe_error": str(exc)})


def prove_validate(args, result):
    try:
        pack = _arg(args, "pack", 0, {}) or {}
        query = pack.get("query") if isinstance(pack, dict) else None
        case = query.get("input") if isinstance(query, dict) else None
        codes = set()
        for item in (result or []):
            if isinstance(item, dict) and item.get("code"):
                codes.add(item["code"])
        emit("VALIDATE.RUN", req=[
            "REQ-0012", "REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016"
        ], detail={
            "case": case,
            "has_I05": "I-05" in codes,
            "has_I07": "I-07" in codes,
            "has_I10": "I-10" in codes,
            "has_I11": "I-11" in codes,
            "has_I14": "I-14" in codes,
            "has_I15": "I-15" in codes,
        })
    except Exception as exc:
        emit("VALIDATE.RUN", req=["REQ-0012"], detail={"probe_error": str(exc)})


def prove_validate_warnings(args, result):
    try:
        pack = _arg(args, "pack", 0, {}) or {}
        query = pack.get("query") if isinstance(pack, dict) else None
        case = query.get("input") if isinstance(query, dict) else None
        items = [str(x) for x in (result or [])]
        joined = " | ".join(items)
        emit("VALIDATE.WARNINGS", req=["REQ-0017"], detail={
            "case": case,
            "count": len(items),
            "has_short": "короткий кусок" in joined,
        })
    except Exception as exc:
        emit("VALIDATE.WARNINGS", req=["REQ-0017"], detail={"probe_error": str(exc)})


def prove_calibrate_choose(args, result):
    try:
        reason = None
        if isinstance(args, dict):
            for key, value in args.items():
                if key == "reason" and isinstance(value, str):
                    reason = value
                    break
            if reason is None:
                for value in args.values():
                    if isinstance(value, str):
                        reason = value
                        break
        emit("CALIBRATE.CHOOSE", req=["REQ-0018"], detail={
            "reason": reason,
            "chosen": _float_or_none(result),
        })
    except Exception as exc:
        emit("CALIBRATE.CHOOSE", req=["REQ-0018"], detail={"probe_error": str(exc)})


def prove_calibrate_reason(args, result):
    try:
        emit("CALIBRATE.REASON", req=["REQ-0018"], detail={"reason": result})
    except Exception as exc:
        emit("CALIBRATE.REASON", req=["REQ-0018"], detail={"probe_error": str(exc)})


def prove_mountain_sectors(args, result):
    try:
        sectors = list(result or [])
        emit("TERRAIN.MOUNTAINS", req=["REQ-0019"], detail={
            "n_sectors": len(sectors),
        })
    except Exception as exc:
        emit("TERRAIN.MOUNTAINS", req=["REQ-0019"], detail={"probe_error": str(exc)})


def prove_terrain_gradient(args, result):
    try:
        slope, aspect = result
        h, w = slope.shape
        r, c = h // 2, w // 2
        emit("TERRAIN.GRADIENT", req=["REQ-0020"], detail={
            "slope_center": _float_or_none(slope[r, c]),
            "aspect_center": _float_or_none(aspect[r, c]),
        })
    except Exception as exc:
        emit("TERRAIN.GRADIENT", req=["REQ-0020"], detail={"probe_error": str(exc)})


def prove_four_spirits(args, result):
    try:
        res = result if isinstance(result, dict) else {}
        left = res.get("left") if isinstance(res.get("left"), dict) else {}
        has_axis_keys = all(k in res for k in ("back", "front", "left", "right"))
        emit("TERRAIN.SPIRITS", req=["REQ-0021"], detail={
            "has_axis_keys": has_axis_keys,
            "left_rel": _float_or_none(left.get("rel_elev_m")),
            "left_vs_right": _float_or_none(res.get("left_vs_right")),
        })
    except Exception as exc:
        emit("TERRAIN.SPIRITS", req=["REQ-0021"], detail={"probe_error": str(exc)})


def prove_dragon_vein(args, result):
    try:
        emit("TERRAIN.VEIN", req=["REQ-0022"], detail={
            "length_km": _float_or_none(_field(result, "length_km")),
            "drop_m": _float_or_none(_field(result, "drop_m")),
            "bends": _field(result, "bends"),
            "saddles": _field(result, "saddles"),
        })
    except Exception as exc:
        emit("TERRAIN.VEIN", req=["REQ-0022"], detail={"probe_error": str(exc)})


def prove_point_description(args, result):
    try:
        res = result if isinstance(result, dict) else {}
        emit("TERRAIN.POINT", req=["REQ-0023"], detail={
            "shape": res.get("shape"),
            "slope_present": res.get("slope_deg") is not None,
        })
    except Exception as exc:
        emit("TERRAIN.POINT", req=["REQ-0023"], detail={"probe_error": str(exc)})


def prove_water_hidden(args, result):
    try:
        emit("WATER.HIDDEN", req=["REQ-0024"], detail={"result": bool(result)})
    except Exception as exc:
        emit("WATER.HIDDEN", req=["REQ-0024"], detail={"probe_error": str(exc)})


def prove_merge_by_name(args, result):
    try:
        seq = _seq_from_args(args)
        merged = list(result or [])
        emit("WATER.MERGE", req=["REQ-0026"], detail={
            "n_in": len(seq),
            "n_out": len(merged),
            "max_ways": max([int(getattr(x, "ways", 0) or 0) for x in merged], default=0),
        })
    except Exception as exc:
        emit("WATER.MERGE", req=["REQ-0026"], detail={"probe_error": str(exc)})


def prove_measure_feature(args, result):
    try:
        line = _line_from_args(args)
        hs = _float_or_none(_field(line, "hidden_share")) if line is not None else None
        kind = _field(result, "kind")
        visible = _field(result, "visible")
        flow_rule = _field(result, "flow_rule")
        tidal = bool(_field(result, "tidal"))
        emit("WATER.MEASURE", req=["REQ-0025"], detail={
            "kind": kind,
            "visible_true": visible is True,
            "visible_false": visible is False,
            "flow_rule": int(flow_rule) if isinstance(flow_rule, (int,)) else flow_rule,
            "tidal": tidal,
            "partly_case": hs is not None and abs(hs - 0.1) < 0.02,
            "buried_case": hs is not None and hs >= 0.9,
            "hidden_share": hs,
        })
    except Exception as exc:
        emit("WATER.MEASURE", req=["REQ-0025"], detail={"probe_error": str(exc)})


def prove_detect_loop(args, result):
    try:
        if result is None:
            emit("WATER.LOOP", req=["REQ-0027"], detail={
                "has_result": False,
                "is_loop": False,
                "inside_position": False,
                "outside_position": False,
            })
            return
        res = result if isinstance(result, dict) else {}
        pos = res.get("site_position")
        emit("WATER.LOOP", req=["REQ-0027"], detail={
            "has_result": True,
            "is_loop": bool(res.get("is_loop")),
            "ratio": _float_or_none(res.get("ratio")),
            "turn_deg": _float_or_none(res.get("turn_deg")),
            "area_k": _float_or_none(res.get("area_k")),
            "site_position": pos,
            "inside_position": pos == "inside",
            "outside_position": isinstance(pos, str) and pos.startswith("outside"),
        })
    except Exception as exc:
        emit("WATER.LOOP", req=["REQ-0027"], detail={"probe_error": str(exc)})


def prove_find_confluences(args, result):
    try:
        mapping = result if isinstance(result, dict) else {}
        lengths = [len(v) for v in mapping.values() if isinstance(v, (list, tuple))]
        kinds = []
        for items in mapping.values():
            for item in (items or []):
                if isinstance(item, dict) and item.get("kind") is not None:
                    kinds.append(item.get("kind"))
        emit("WATER.CONFLUENCE", req=["REQ-0028"], detail={
            "total": sum(lengths),
            "max_per": max(lengths, default=0),
            "has_canal_junction": "canal_junction" in kinds,
        })
    except Exception as exc:
        emit("WATER.CONFLUENCE", req=["REQ-0028"], detail={"probe_error": str(exc)})


def prove_site_between_branches(args, result):
    try:
        res = result if isinstance(result, dict) else {}
        emit("WATER.BRANCHES", req=["REQ-0029"], detail={
            "between": bool(res.get("between_branches")),
        })
    except Exception as exc:
        emit("WATER.BRANCHES", req=["REQ-0029"], detail={"probe_error": str(exc)})


def prove_clip_runs_near(args, result):
    try:
        runs = list(result or [])
        first = runs[0] if runs else None
        emit("WATER.CLIP", req=["REQ-0029"], detail={
            "n_runs": len(runs),
            "first_start": first[0] if first is not None and len(first) > 0 else None,
            "first_end": first[1] if first is not None and len(first) > 1 else None,
        })
    except Exception as exc:
        emit("WATER.CLIP", req=["REQ-0029"], detail={"probe_error": str(exc)})


PROVE = {
    "geosite.dem:read_hgt": prove_read_hgt,
    "geosite.dem:load_dem": prove_load_dem,
    "geosite.dem:tiles_for_bbox": prove_tiles_for_bbox,
    "geosite.dem:smooth": prove_smooth,
    "geosite.dem:_load_srtm": prove_load_srtm,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:_strip_area_fields": prove_strip_area,
    "geosite.pack:_dump_pack": prove_dump_pack,
    "geosite.pack:_attribution": prove_attribution,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_validate_warnings,
    "geosite.calibrate:choose": prove_calibrate_choose,
    "geosite.calibrate:reason_for": prove_calibrate_reason,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
    "geosite.terrain:gradient": prove_terrain_gradient,
    "geosite.terrain:four_spirits": prove_four_spirits,
    "geosite.terrain:dragon_vein": prove_dragon_vein,
    "geosite.terrain:point_description": prove_point_description,
    "geosite.water:is_hidden": prove_water_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
}
