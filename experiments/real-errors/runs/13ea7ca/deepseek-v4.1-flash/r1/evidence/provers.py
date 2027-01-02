from __future__ import annotations

import math

import numpy as np

from probe import emit


def _arg(args, name, default=None):
    try:
        return args.get(name, default)
    except AttributeError:
        return default


def _seg_dist_origin(a, b) -> float:
    a = np.asarray(a, dtype=float)[:2]
    b = np.asarray(b, dtype=float)[:2]
    ab = b - a
    den = float(np.dot(ab, ab))
    if den <= 1e-18:
        t = 0.0
    else:
        t = float(np.clip(-float(np.dot(a, ab)) / den, 0.0, 1.0))
    p = a + ab * t
    return float(np.hypot(p[0], p[1]))


def _polyline_dist_local(lon0: float, lat0: float, coords) -> float:
    if not coords:
        return float("inf")
    r_earth = 6371008.8
    coslat = math.cos(math.radians(lat0))
    pts = []
    for c in coords:
        lon, lat = float(c[0]), float(c[1])
        x = math.radians(lon - lon0) * r_earth * coslat
        y = math.radians(lat - lat0) * r_earth
        pts.append((x, y))
    if len(pts) == 1:
        return math.hypot(pts[0][0], pts[0][1])
    best = float("inf")
    origin = np.array([0.0, 0.0], dtype=float)
    for pa, pb in zip(pts[:-1], pts[1:]):
        a = np.array(pa, dtype=float)
        b = np.array(pb, dtype=float)
        ab = b - a
        den = float(np.dot(ab, ab))
        if den <= 1e-18:
            t = 0.0
        else:
            t = float(np.clip(float(np.dot(origin - a, ab)) / den, 0.0, 1.0))
        p = a + ab * t
        d = float(np.hypot(p[0], p[1]))
        if d < best:
            best = d
    return best


def prove_measure_water(args, result):
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    if lat is None or lon is None:
        return
    try:
        is_scenario = (
            abs(float(lat) - 47.1234) < 1e-7
            and abs(float(lon) - 19.5678) < 1e-7
        )
    except (TypeError, ValueError):
        return
    if not is_scenario:
        return
    emit(
        "WATER.MEASURE_PAYLOAD",
        req=["REQ-0001"],
        detail={
            "lat": float(lat),
            "lon": float(lon),
            "payload_supplied": _arg(args, "payload") is not None,
            "result_count": len(result) if isinstance(result, list) else None,
        },
    )


def prove_clip_near(args, result):
    pts = _arg(args, "pts")
    limit = _arg(args, "limit_m")
    if pts is None or limit is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        lim = float(limit)
    except (TypeError, ValueError):
        return
    if arr.ndim != 2 or arr.shape[0] != 2 or arr.shape[1] < 2:
        return
    a, b = arr[0, :2], arr[1, :2]
    r0 = float(np.hypot(a[0], a[1]))
    r1 = float(np.hypot(b[0], b[1]))
    sd = _seg_dist_origin(a, b)
    if r0 > lim and r1 > lim and sd < lim - 1e-9:
        pieces = len(result) if isinstance(result, list) else 0
        emit(
            "CLIP.NEAR_CROSSING",
            req=["REQ-0002"],
            detail={
                "pieces": pieces,
                "limit_m": lim,
                "segment_distance": sd,
            },
        )


def prove_crossings(args, result):
    pts = _arg(args, "pts")
    radius = _arg(args, "radius")
    if pts is None or radius is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        rad = float(radius)
    except (TypeError, ValueError):
        return
    if arr.ndim != 2 or arr.shape[0] != 2 or arr.shape[1] < 2:
        return
    a, b = arr[0, :2], arr[1, :2]
    r0 = float(np.hypot(a[0], a[1]))
    r1 = float(np.hypot(b[0], b[1]))
    sd = _seg_dist_origin(a, b)
    if r0 > rad and r1 > rad and sd < rad - 1e-9:
        emit(
            "CIRCLE.CROSSING_SEGMENT",
            req=["REQ-0002"],
            detail={
                "count": len(result) if isinstance(result, list) else 0,
                "radius": rad,
                "segment_distance": sd,
            },
        )


def prove_measure_feature(args, result):
    if result is None:
        return
    name = getattr(result, "name", None)
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    scenario_visibility = False
    if lat is not None and lon is not None:
        try:
            scenario_visibility = (
                abs(float(lat) - 51.4321) < 1e-7
                and abs(float(lon) + 0.1234) < 1e-7
            )
        except (TypeError, ValueError):
            scenario_visibility = False
    if not (scenario_visibility or name in {"Mixed", "Buried", "Т"}):
        return

    outflow = getattr(result, "outflow_visible", None)
    chosen = getattr(result, "flow_chosen", None)
    emit(
        "WATER.FEATURE",
        req=["REQ-0003", "REQ-0005", "REQ-0006"],
        detail={
            "name": name,
            "kind": getattr(result, "kind", None),
            "visible": getattr(result, "visible", None),
            "hidden_share": getattr(result, "hidden_share", None),
            "flow_rule": getattr(result, "flow_rule", None),
            "flow_confidence": getattr(result, "flow_confidence", None),
            "flow_chosen": chosen,
            "flow_chosen_none": chosen is None,
            "tidal": getattr(result, "tidal", None),
            "outflow_visible": outflow,
            "outflow_visible_true": outflow is True,
            "scenario_visibility": scenario_visibility,
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    ci = result.get("closure_index")
    reason = result.get("closure_reason")
    capped = result.get("capped_sides")
    width_capped = bool(result.get("width_capped"))
    conf = result.get("closure_confidence")

    flat_contract_ok = (
        ci is None
        and reason == "flat_valley"
        and capped == 2
        and width_capped
        and conf == "low"
    )
    capped_but_conf_not_low = (
        (width_capped or (isinstance(capped, int) and capped > 0))
        and conf != "low"
    )
    emit(
        "WATER.MOUTH",
        req=["REQ-0004"],
        detail={
            "closure_index": ci,
            "closure_reason": reason,
            "capped_sides": capped,
            "width_capped": width_capped,
            "closure_confidence": conf,
            "enclosure": result.get("enclosure"),
            "flat_contract_ok": flat_contract_ok,
            "capped_but_confidence_not_low": capped_but_conf_not_low,
        },
    )


def prove_merge_by_name(args, result):
    merged = result if isinstance(result, list) else []
    near = _arg(args, "near")
    near_zero = False
    lat0 = lon0 = 0.0
    if near is not None:
        try:
            lat0, lon0 = float(near[0]), float(near[1])
            near_zero = abs(lat0) < 1e-12 and abs(lon0) < 1e-12
        except (TypeError, ValueError, IndexError):
            near_zero = False

    loddon = [
        m for m in merged
        if "loddon" in (getattr(m, "name", None) or "").lower()
    ]
    has_loddon = bool(loddon)
    loddon_count = len(loddon)
    loddon_kind = getattr(loddon[0], "kind", None) if loddon else None
    loddon_ways = getattr(loddon[0], "ways", None) if loddon else None

    uids = [getattr(m, "uid", None) for m in merged]
    all_uids_unique = len(set(uids)) == len(uids)

    tags_match = False
    expected_tidal = None
    actual_tidal = None
    if near_zero:
        features = _arg(args, "features") or []
        best_d = float("inf")
        best_tags = None
        for f in features:
            coords = getattr(f, "coords", []) or []
            d = _polyline_dist_local(lon0, lat0, coords)
            if d < best_d:
                best_d = d
                best_tags = getattr(f, "tags", {}) or {}
        if best_tags is not None:
            expected_tidal = best_tags.get("tidal")
        if merged:
            actual_tags = getattr(merged[0], "tags", {}) or {}
            actual_tidal = actual_tags.get("tidal")
        tags_match = expected_tidal == actual_tidal

    emit(
        "MERGE.BY_NAME",
        req=["REQ-0009"],
        detail={
            "has_loddon": has_loddon,
            "loddon_count": loddon_count,
            "loddon_kind": loddon_kind,
            "loddon_ways": loddon_ways,
            "all_uids_unique": all_uids_unique,
            "near_zero": near_zero,
            "tags_match": tags_match,
            "expected_tidal": expected_tidal,
            "actual_tidal": actual_tidal,
        },
    )


def prove_detect_loop(args, result):
    pts = _arg(args, "pts")
    input_straight = False
    if pts is not None:
        try:
            arr = np.asarray(pts, dtype=float)
            if arr.ndim == 2 and len(arr) >= 2 and arr.shape[1] >= 2:
                same_y = bool(np.all(np.abs(arr[:, 1] - arr[0, 1]) < 1e-7))
                same_x = bool(np.all(np.abs(arr[:, 0] - arr[0, 0]) < 1e-7))
                input_straight = same_y or same_x
        except (TypeError, ValueError):
            input_straight = False

    if result is None and not input_straight:
        return

    is_dict = isinstance(result, dict)
    is_loop = bool(result.get("is_loop")) if is_dict else False
    emit(
        "LOOP.DETECT",
        req=["REQ-0008"],
        detail={
            "is_loop": is_loop,
            "ratio": result.get("ratio") if is_dict else None,
            "turn_deg": result.get("turn_deg") if is_dict else None,
            "area_k": result.get("area_k") if is_dict else None,
            "site_position": result.get("site_position") if is_dict else None,
            "input_straight": input_straight,
        },
    )


def _features_share_endpoint(features) -> bool:
    per_feature = []
    for f in features:
        coords = getattr(f, "coords", []) or []
        if coords:
            per_feature.append((coords[0], coords[-1]))
    for i in range(len(per_feature)):
        for j in range(i + 1, len(per_feature)):
            for pa in per_feature[i]:
                for pb in per_feature[j]:
                    latm = math.radians((float(pa[1]) + float(pb[1])) / 2.0)
                    dx = (float(pa[0]) - float(pb[0])) * 111320.0 * math.cos(latm)
                    dy = (float(pa[1]) - float(pb[1])) * 110540.0
                    if math.hypot(dx, dy) <= 0.5:
                        return True
    return False


def prove_find_confluences(args, result):
    features = _arg(args, "features") or []
    shared = _features_share_endpoint(features)

    all_entries = []
    max_per_line = 0
    sorted_ok = True
    if isinstance(result, dict):
        for items in result.values():
            if not isinstance(items, list):
                continue
            max_per_line = max(max_per_line, len(items))
            all_entries.extend(items)
            dists = [item.get("dist_m") for item in items if isinstance(item, dict)]
            if any(
                dists[k] is not None
                and dists[k + 1] is not None
                and dists[k] > dists[k + 1]
                for k in range(len(dists) - 1)
            ):
                sorted_ok = False

    has_canal_junction = any(
        isinstance(item, dict) and item.get("kind") == "canal_junction"
        for item in all_entries
    )
    emit(
        "CONFLUENCES.SUMMARY",
        req=["REQ-0007"],
        detail={
            "input_shared_endpoint": shared,
            "entries_total": len(all_entries),
            "max_per_line": max_per_line,
            "sorted_ok": sorted_ok,
            "has_canal_junction": has_canal_junction,
        },
    )


def prove_query(args, result):
    q = result if isinstance(result, str) else ""
    ql = q.lower()
    emit(
        "WATER.QUERY",
        req=["REQ-0010"],
        detail={
            "query_has_landuse_reservoir": ("landuse" in ql and "reservoir" in ql),
            "query_has_landuse_basin": ("landuse" in ql and "basin" in ql),
            "query_has_natural_water": ("natural" in ql and "water" in ql),
        },
    )


def prove_parse_features(args, result):
    payload = _arg(args, "payload")
    if not isinstance(payload, dict):
        return
    elements = payload.get("elements") or []
    allowed = {"reservoir", "basin"}
    input_count = 0
    for el in elements:
        if not isinstance(el, dict):
            continue
        tags = el.get("tags") or {}
        val = str(tags.get("landuse") or "").lower()
        if val in allowed:
            input_count += 1
    if input_count == 0:
        return

    out_count = 0
    if isinstance(result, list):
        for f in result:
            tags = getattr(f, "tags", {}) or {}
            val = str(tags.get("landuse") or "").lower()
            if val in allowed:
                out_count += 1
    emit(
        "WATER.POLYGON_PARSE",
        req=["REQ-0010"],
        detail={
            "landuse_input": input_count,
            "landuse_output": out_count,
        },
    )


def prove_relation_ways(args, result):
    if not isinstance(result, list):
        return
    has_way_555 = any(isinstance(el, dict) and el.get("id") == 555 for el in result)
    has_way_2 = any(isinstance(el, dict) and el.get("id") == 2 for el in result)

    named_test = bool(result) and all(
        isinstance(el, dict)
        and (el.get("tags") or {}).get("name") == "Тест"
        for el in result
    )
    rel_99 = bool(result) and all(
        isinstance(el, dict)
        and (el.get("tags") or {}).get("_rel") == "99"
        for el in result
    )
    emit(
        "RELATION.WAYS",
        req=["REQ-0012"],
        detail={
            "has_way_555": has_way_555,
            "has_way_2": has_way_2,
            "named_test": named_test,
            "rel_99": rel_99,
            "count": len(result),
        },
    )


def prove_hydro_site_reach(args, result):
    if not isinstance(result, dict):
        return
    src = str(result.get("source") or "")
    emit(
        "HYDRO.SITE",
        req=["REQ-0011"],
        detail={
            "order": result.get("order"),
            "discharge_m3s": result.get("discharge_m3s"),
            "distance_m": result.get("distance_m"),
            "channels_within_km": result.get("channels_within_km"),
            "source_has_hydro": "HydroRIVERS" in src,
        },
    )


def prove_hydro_assign(args, result):
    metrics = _arg(args, "metrics")
    reach = _arg(args, "reach")
    if metrics is None:
        try:
            for value in args.values():
                if isinstance(value, list) and value and hasattr(value[0], "name"):
                    metrics = value
                    break
        except AttributeError:
            pass
    if reach is None:
        try:
            for value in args.values():
                if isinstance(value, dict) and ("order" in value or "_points" in value):
                    reach = value
                    break
        except AttributeError:
            pass

    warnings = result if isinstance(result, list) else []
    warn_site = any("site.hydro" in str(w) for w in warnings)
    warn_source = any("HydroRIVERS" in str(w) for w in warnings)
    if warn_site or warn_source:
        emit(
            "HYDRO.ASSIGN.DONE",
            req=["REQ-0011"],
            detail={
                "site_hydro_warning": warn_site,
                "source_warning": warn_source,
            },
        )

    case_follow = False
    if isinstance(reach, dict):
        pts = reach.get("_points") or []
        try:
            is_case_points = (
                len(pts) == 3
                and abs(float(pts[0][0]) + 0.100) < 1e-4
                and abs(float(pts[0][1]) - 51.500) < 1e-4
            )
            case_follow = (
                float(reach.get("distance_m", -1.0)) == 300.0
                and is_case_points
            )
        except (TypeError, ValueError, IndexError):
            case_follow = False

    if case_follow and isinstance(metrics, list):
        for metric in metrics:
            order = getattr(metric, "order", None)
            emit(
                "HYDRO.ASSIGN.METRIC",
                req=["REQ-0011"],
                detail={
                    "case_follow": True,
                    "name": getattr(metric, "name", None),
                    "order": order,
                    "order_exists": order is not None,
                    "discharge_m3s": getattr(metric, "discharge_m3s", None),
                },
            )


PROVE = {
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_query": prove_query,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
}
