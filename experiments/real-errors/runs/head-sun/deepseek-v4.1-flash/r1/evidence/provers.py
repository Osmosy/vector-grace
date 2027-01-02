from __future__ import annotations

import json
import math
import os

from probe import emit


def _get(obj, name, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _finite(v):
    try:
        f = float(v)
    except Exception:
        return None
    return f if math.isfinite(f) else None


def _city(lat, lon):
    try:
        lat = float(lat)
        lon = float(lon)
    except Exception:
        return "other"
    if abs(lat - 51.5138) < 0.08 and abs(lon + 0.0984) < 0.15:
        return "london"
    if abs(lat + 33.8568) < 0.12 and abs(lon - 151.2153) < 0.25:
        return "sydney"
    if abs(lat - 1.3521) < 0.12 and abs(lon - 103.8198) < 0.25:
        return "singapore"
    if abs(lat - 64.1466) < 0.15 and abs(lon + 21.9426) < 0.25:
        return "reykjavik"
    return "other"


def _looks_like_metric(x):
    if isinstance(x, dict):
        return "kind" in x or "nearest_m" in x
    return hasattr(x, "kind") or hasattr(x, "nearest_m")


def _find_metrics(value, depth=0):
    if value is None or depth > 4:
        return None
    if isinstance(value, (list, tuple)):
        if value and any(_looks_like_metric(x) for x in value):
            return list(value)
        for item in value:
            found = _find_metrics(item, depth + 1)
            if found is not None:
                return found
        return None
    if isinstance(value, dict):
        for key in ("metrics", "water_metrics", "objects", "objs", "items", "args", "kwargs"):
            if key in value:
                found = _find_metrics(value[key], depth + 1)
                if found is not None:
                    return found
        for item in value.values():
            found = _find_metrics(item, depth + 1)
            if found is not None:
                return found
        return None
    if _looks_like_metric(value):
        return [value]
    return None


def _emit_i07(metrics):
    if metrics is None:
        return
    try:
        items = list(metrics)
    except Exception:
        return
    for m in items:
        kind = _get(m, "kind")
        geom = _get(m, "geom")
        if geom is not None:
            is_line = (geom == "line")
        else:
            is_line = kind in {"river", "stream", "canal", "drain", "ditch", "waterway", "culvert"}

        visible = _get(m, "visible", None)
        hidden_share = _finite(_get(m, "hidden_share", None))
        hidden = (visible is False) or (hidden_share is not None and hidden_share >= 0.8) \
            or kind == "culvert"

        nearest = _finite(_get(m, "nearest_m", None))
        loop_obj = _get(m, "loop", None)
        bend_kind = _get(m, "bend_kind", None)
        is_loop = (loop_obj is not None) or (bend_kind == "loop")
        length = _finite(_get(m, "length_2km_m", None))
        angle = _finite(_get(m, "crossing_angle_deg", None))
        inm = _get(m, "in_mountain", None)
        outm = _get(m, "out_mountain", None)

        applicable = bool(
            is_line and not hidden and nearest is not None and nearest < 3000.0
            and not is_loop and length is not None and length >= 500.0
            and angle is not None and angle >= 30.0
            and inm is not None and outm is not None
        )
        violation = bool(applicable and inm == outm)
        emit(
            "WATER.I07",
            req=["REQ-0010"],
            detail={
                "checked": True,
                "applicable": applicable,
                "violation": violation,
                "kind": str(kind or ""),
                "nearest_m": nearest if nearest is not None else -1.0,
                "length_2km_m": length if length is not None else -1.0,
                "angle_deg": angle if angle is not None else -1.0,
            },
        )


def prove_noons(args, result):
    rows = list(result or [])
    lat, lon = args.get("lat"), args.get("lon")
    city = _city(lat, lon)
    valid_all = True
    names = set()
    for row in rows:
        if not isinstance(row, dict):
            valid_all = False
            continue
        event_name = str(row.get("event", ""))
        names.add(event_name)
        alt = _finite(row.get("altitude_deg"))
        az = _finite(row.get("azimuth_deg"))
        utc = _finite(row.get("utc_hour"))
        side = row.get("side8")
        mountain = row.get("mountain")
        ok = (
            alt is not None and -90.0 <= alt <= 90.0
            and az is not None and 0.0 <= az < 360.000001
            and utc is not None and 0.0 <= utc <= 24.000001
            and isinstance(side, str) and len(side) > 0
            and isinstance(mountain, str) and len(mountain) > 0
        )
        valid_all = valid_all and ok
        emit(
            "SUN.NOON_ROW",
            req=["REQ-0001"],
            detail={
                "city": city,
                "event": event_name,
                "altitude_deg": alt if alt is not None else 0.0,
                "azimuth_deg": az if az is not None else 0.0,
                "utc_hour": utc if utc is not None else 0.0,
                "side8": str(side or ""),
                "mountain": str(mountain or ""),
                "valid": bool(ok),
            },
        )
    has_three = names == {"june_solstice", "december_solstice", "equinox"} and len(rows) == 3
    emit(
        "SUN.NOONS",
        req=["REQ-0001"],
        detail={"has_three": bool(has_three), "valid": bool(valid_all and has_three)},
    )


def prove_noon_side(args, result):
    result = result or {}
    lat, lon = args.get("lat"), args.get("lon")
    city = _city(lat, lon)
    days_n = int(result.get("days_noon_north", -1))
    days_s = int(result.get("days_noon_south", -1))
    by_side = result.get("by_side8") or {}
    try:
        by_values = [int(v) for v in by_side.values()]
        by_sum = sum(by_values)
    except Exception:
        by_values = []
        by_sum = -1
    side = result.get("side8")
    mountain = result.get("mountain")
    if by_side and by_values:
        max_count = max(by_values)
        argmax = {k for k, v in by_side.items() if int(v) == max_count}
        side_is_max = side in argmax
    else:
        side_is_max = False
    valid = (
        days_n >= 0 and days_s >= 0 and days_n + days_s == 365
        and by_sum == 365 and bool(side_is_max)
        and isinstance(mountain, str) and len(mountain) > 0
    )
    emit(
        "SUN.NOON_SIDE",
        req=["REQ-0001"],
        detail={
            "city": city,
            "days_north": days_n,
            "days_south": days_s,
            "days_sum": days_n + days_s,
            "by_side_sum": by_sum,
            "side8": str(side or ""),
            "mountain": str(mountain or ""),
            "side_is_argmax": bool(side_is_max),
            "balance_ok": bool(abs(days_n - days_s) < 30),
            "valid": bool(valid),
        },
    )


def prove_side8(args, result):
    az = args.get("azimuth_deg")
    if type(az) is not int:
        return
    labels = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    center = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0,
              "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}
    val = str(result or "")
    ok = val in labels
    if ok:
        diff = abs(((float(az) % 360.0) - center[val] + 180.0) % 360.0 - 180.0)
        ok = diff <= 22.5 + 1e-9
    emit("SUN.SIDE8", req=["REQ-0002"],
         detail={"azimuth_deg": float(az % 360), "side8": val, "valid": bool(ok)})


def prove_solar_noon(args, result):
    lat = _finite(args.get("lat"))
    lon = _finite(args.get("lon"))
    hour = _finite(result)
    if lat is None or lon is None or hour is None:
        return
    if abs(lat) > 1e-9 or abs(abs(lon) - 30.0) > 1e-9:
        return
    expected = 12.0 - lon / 15.0
    err = abs(hour - expected)
    emit(
        "SUN.NOON_TIME",
        req=["REQ-0002"],
        detail={
            "lon": lon,
            "hour_utc": hour,
            "expected_hour": expected,
            "abs_error_hours": err,
            "finite": True,
            "shift_ok": bool(err <= 0.6),
        },
    )


def _grid_stats(grid):
    data = _get(grid, "data", None)
    if data is None:
        return False, None
    try:
        import numpy as np
        arr = np.asarray(data, dtype=float)
        finite = arr[np.isfinite(arr)]
        has_nan = bool(np.any(~np.isfinite(arr)))
        mx = float(finite.max()) if finite.size else None
        return has_nan, mx
    except Exception:
        return False, None


def prove_horizon_profile(args, result):
    vals_raw = list(result or [])
    vals = []
    all_finite = True
    for v in vals_raw:
        f = _finite(v)
        if f is None:
            all_finite = False
        else:
            vals.append(f)
    nonempty = len(vals_raw) > 0
    n_bins = len(vals_raw)
    if vals:
        min_ang = min(vals)
        max_ang = max(vals)
        max_lt_zero = max_ang < -1e-9
    else:
        min_ang = 0.0
        max_ang = 0.0
        max_lt_zero = False

    z0 = _finite(args.get("z0"))
    has_nan, data_max = _grid_stats(args.get("grid"))
    terrain_all_below = bool(
        z0 is not None and data_max is not None and data_max < z0 - 1e-9
    )
    east_gt2 = bool(n_bins > 18 and vals and vals[18] > 2.0)
    west_zero = bool(n_bins > 54 and vals and abs(vals[54]) < 1e-9)
    emit(
        "SUN.HORIZON",
        req=["REQ-0003"],
        detail={
            "nonempty": bool(nonempty),
            "n_bins": int(n_bins),
            "all_finite": bool(all_finite),
            "min_angle_deg": float(min_ang),
            "max_angle_deg": float(max_ang),
            "max_lt_zero": bool(max_lt_zero),
            "grid_has_nan": bool(has_nan),
            "terrain_all_below": bool(terrain_all_below),
            "east_gt2": bool(east_gt2),
            "west_zero": bool(west_zero),
        },
    )


def prove_illumination(args, result):
    result = result or {}
    profile = args.get("profile", None)
    profile_kind = "none"
    if profile is not None:
        try:
            pv = [float(x) for x in profile]
            if pv and all(abs(x) < 1e-9 for x in pv):
                profile_kind = "zero"
            elif pv and all(x >= 89.0 for x in pv):
                profile_kind = "high"
            else:
                profile_kind = "other"
        except Exception:
            profile_kind = "other"

    hb = result.get("hours_by_side") or {}
    eight = isinstance(hb, dict) and len(hb) == 8
    vals = []
    finite_hours = True
    nonneg = True
    for v in (hb.values() if isinstance(hb, dict) else []):
        f = _finite(v)
        if f is None:
            finite_hours = False
        else:
            vals.append(f)
            if f < 0.0:
                nonneg = False
    sumh = sum(vals) if vals else 0.0
    total = _finite(result.get("total_hours"))
    blocked = _finite(result.get("blocked_hours"))
    total_f = total if total is not None else 0.0
    blocked_f = blocked if blocked is not None else 0.0
    dem = result.get("dem_layer", None)
    balance_ok = bool(
        total is not None and blocked is not None
        and abs((sumh + blocked_f) - total_f) <= 1.2
    )
    valid = bool(
        eight and finite_hours and nonneg and total is not None and total > 0.0
        and blocked is not None and balance_ok
    )
    emit(
        "SUN.ILLUM",
        req=["REQ-0004"],
        detail={
            "profile_kind": profile_kind,
            "valid": valid,
            "eight_sides": bool(eight),
            "hours_sum": float(sumh),
            "total_hours": float(total_f),
            "blocked_hours": float(blocked_f),
            "total_gt4000": bool(total_f > 4000.0),
            "blocked_gt4000": bool(blocked_f > 4000.0),
            "blocked_zero": bool(blocked is not None and abs(blocked_f) < 1e-9),
            "visible_sum_lt1": bool(sumh < 1.0),
            "dem_is_none": bool(dem is None),
            "dem_layer": "" if dem is None else str(dem),
        },
    )


def prove_block(args, result):
    result = result or {}
    required = (
        "source", "latitude_abs", "noons", "noon_side",
        "days_noon_north", "days_noon_south", "by_side8", "illumination",
    )
    has_required = all(k in result for k in required) if isinstance(result, dict) else False
    noons = result.get("noons") if isinstance(result, dict) else None
    noons_three = isinstance(noons, list) and len(noons) == 3
    dn = int(result.get("days_noon_north", 0)) if isinstance(result, dict) else 0
    ds = int(result.get("days_noon_south", 0)) if isinstance(result, dict) else 0
    noon_side = result.get("noon_side") or {}
    illum = result.get("illumination") or {}
    dem = illum.get("dem_layer", None) if isinstance(illum, dict) else None
    text = str(result)
    forbidden = ("青龍", "白虎", "玄武", "朱雀", "dragon", "tiger", "风水", "фэншуй")
    school_free = not any(word in text for word in forbidden)
    lat, lon = args.get("lat"), args.get("lon")
    emit(
        "SUN.BLOCK",
        req=["REQ-0005", "REQ-0009"],
        detail={
            "city": _city(lat, lon),
            "has_required": bool(has_required),
            "noons_three": bool(noons_three),
            "days_sum_365": bool(dn + ds == 365),
            "days_north": dn,
            "days_south": ds,
            "side8": str((noon_side or {}).get("side8", "")) if isinstance(noon_side, dict) else "",
            "illum_dem_none": bool(dem is None),
            "illum_dem": "" if dem is None else str(dem),
            "school_free": bool(school_free),
        },
    )


def prove_build_pack(args, result):
    out_dir = args.get("out_dir")
    payload = {}
    base = None
    try:
        if out_dir is not None:
            base = os.fspath(out_dir)
            path = os.path.join(base, "site_pack.json")
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as fh:
                    payload = json.load(fh)
    except Exception:
        payload = {}

    schema_ok = (
        payload.get("schema") == "site_pack/2"
        or payload.get("schema_id") == "site_pack/2"
    )
    sectors = payload.get("sectors") or []
    sectors24 = isinstance(sectors, list) and len(sectors) == 24

    site_pack_exists = False
    rose_exists = False
    horizon_exists = False
    if base is not None:
        site_pack_exists = os.path.isfile(os.path.join(base, "site_pack.json"))
        rose_exists = os.path.isfile(os.path.join(base, "figures", "rose24.svg"))
        horizon_exists = os.path.isfile(os.path.join(base, "figures", "horizon.svg"))

    spirits = payload.get("four_spirits") or {}
    neutral = False
    if isinstance(spirits, dict):
        keys = set(spirits.keys())
        required = {"back", "front", "left", "right", "left_vs_right"}
        old = {"tortoise", "bird", "dragon", "tiger", "dragon_vs_tiger"}
        neutral = required.issubset(keys) and not (keys & old)

    algo_ok = False
    algo = payload.get("algo")
    try:
        import geosite.pack as pack_mod
        expected = getattr(pack_mod, "ALGO", None)
        algo_ok = isinstance(algo, dict) and isinstance(expected, dict) and algo == expected
    except Exception:
        algo_ok = False

    emit(
        "PACK.BUILD",
        req=["REQ-0006", "REQ-0007", "REQ-0009"],
        detail={
            "schema_ok": bool(schema_ok),
            "sectors24": bool(sectors24),
            "site_pack_exists": bool(site_pack_exists),
            "rose_exists": bool(rose_exists),
            "horizon_exists": bool(horizon_exists),
            "neutral_spirit_names": bool(neutral),
            "algo_ok": bool(algo_ok),
        },
    )


def prove_to_objects(args, result):
    metrics = _find_metrics(args)
    _emit_i07(metrics)
    objects = result or []
    try:
        items = list(objects)
    except Exception:
        items = []
    for obj in items:
        mouth = _get(obj, "water_mouth", None)
        if mouth is not None:
            ci = _get(mouth, "closure_index", None)
            encl = _get(mouth, "enclosure", None)
            conf = _get(mouth, "closure_confidence", None)
            if ci is not None or encl is not None:
                pair_ok = ((ci is None) or (conf is not None)) and ((encl is None) or (conf is not None))
                emit(
                    "WATER.MOUTH",
                    req=["REQ-0008"],
                    detail={
                        "has_closure_index": bool(ci is not None),
                        "has_enclosure": bool(encl is not None),
                        "has_confidence": bool(conf is not None),
                        "pair_ok": bool(pair_ok),
                    },
                )
        flow = _get(obj, "flow_chosen", None)
        if flow is not None:
            fconf = _get(obj, "flow_confidence", None)
            emit(
                "WATER.FLOW",
                req=["REQ-0008"],
                detail={
                    "has_flow_chosen": True,
                    "has_confidence": bool(fconf is not None),
                    "pair_ok": bool(fconf is not None),
                },
            )


def prove_measure_water(args, result):
    _emit_i07(result)


PROVE = {
    "geosite.sun:noons": prove_noons,
    "geosite.sun:noon_side": prove_noon_side,
    "geosite.sun:side8": prove_side8,
    "geosite.sun:solar_noon_hour": prove_solar_noon,
    "geosite.sun:horizon_profile": prove_horizon_profile,
    "geosite.sun:illumination": prove_illumination,
    "geosite.sun:block": prove_block,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water:measure_water": prove_measure_water,
}
