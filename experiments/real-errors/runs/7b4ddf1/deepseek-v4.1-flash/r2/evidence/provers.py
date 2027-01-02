from __future__ import annotations

import math
from probe import emit


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _num(x):
    if isinstance(x, bool) or x is None:
        return None
    try:
        v = float(x)
        if math.isfinite(v):
            return v
    except Exception:
        pass
    return None


def _bool(x):
    return bool(x)


def prove_water_mouth(args, result):
    d = result if isinstance(result, dict) else {}
    closure = _get(d, "closure_index")
    reason = _get(d, "closure_reason")
    sides = _get(d, "capped_sides") or 0
    width_capped = _get(d, "width_capped")
    width = _num(_get(d, "width_m")) or 0.0
    enclosure = _num(_get(d, "enclosure"))
    left = _num(_get(d, "left_hill_m")) or 0.0
    right = _num(_get(d, "right_hill_m")) or 0.0
    conf = _get(d, "closure_confidence")

    closure_num = _num(closure)
    flat_ok = (
        closure is None
        and reason == "flat_valley"
        and sides == 2
        and width_capped is True
    )
    v_valley_high = (
        closure_num is not None
        and closure_num >= 0.7
        and width_capped is False
    )

    formula_checked = False
    formula_ok = True
    if closure_num is not None and enclosure is not None and width > 0.0:
        formula_checked = True
        half = width / 2.0
        if half > 1.0:
            exp_enc = ((left + right) / 2.0) / half
            exp_closure = exp_enc / (1.0 + exp_enc)
            formula_ok = abs(enclosure - exp_enc) <= 0.01 and abs(closure_num - exp_closure) <= 0.01
        else:
            formula_ok = False

    width_capped_matches = bool(width_capped) == (sides > 0)
    closure_range_ok = closure_num is None or (0.0 <= closure_num < 1.0)
    cap_conf_low = (sides == 0) or (conf == "low")

    emit(
        "WATER.MOUTH",
        req=["REQ-0001"],
        detail={
            "closure_index": closure,
            "closure_reason": reason,
            "capped_sides": sides,
            "width_capped": width_capped,
            "width_m": width,
            "enclosure": enclosure,
            "closure_confidence": conf,
            "flat_ok": bool(flat_ok),
            "v_valley_high": bool(v_valley_high),
            "formula_checked": bool(formula_checked),
            "formula_ok": bool(formula_ok),
            "width_capped_matches": bool(width_capped_matches),
            "closure_range_ok": bool(closure_range_ok),
            "cap_conf_low": bool(cap_conf_low),
        },
    )


def prove_detect_loop(args, result):
    if result is None:
        emit(
            "WATER.LOOP",
            req=["REQ-0002"],
            detail={"found": False, "is_loop": False},
        )
        return
    d = result if isinstance(result, dict) else {}
    emit(
        "WATER.LOOP",
        req=["REQ-0002"],
        detail={
            "found": True,
            "is_loop": bool(d.get("is_loop")),
            "ratio": _num(d.get("ratio")),
            "turn_deg": _num(d.get("turn_deg")),
            "area_k": _num(d.get("area_k")),
            "gap_m": _num(d.get("gap_m")),
            "along_m": _num(d.get("along_m")),
            "site_position": d.get("site_position"),
        },
    )


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    near = args.get("near")
    merged = result if isinstance(result, list) else []

    for line in merged:
        emit(
            "WATER.MERGE.LINE",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "name": _get(line, "name"),
                "kind": _get(line, "kind"),
                "ways": _get(line, "ways"),
                "hidden_share": _num(_get(line, "hidden_share")),
                "geom": _get(line, "geom", "line"),
                "uid": _get(line, "uid"),
                "key": _get(line, "key"),
            },
        )

    names = [_get(f, "name") for f in features]

    if "River Loddon" in names and "The Loddon" in names:
        ok = len(merged) == 1 and _get(merged[0], "ways") == 2
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "alias", "ok": bool(ok)})

    if names.count("R") == 2 and len(features) == 2:
        if len(merged) == 1:
            ok = _get(merged[0], "ways") == 2
            emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "contiguous", "ok": bool(ok)})
        else:
            emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "distant", "ok": len(merged) == 2})
            if len(merged) == 2:
                ok = (
                    _get(merged[0], "key") == _get(merged[1], "key")
                    and _get(merged[0], "uid") != _get(merged[1], "uid")
                )
                emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "unique_uid", "ok": bool(ok)})

    if set(x for x in names if x is not None) == {"A", "B"}:
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "different", "ok": len(merged) == 2})

    if any(x == "Волга" for x in names):
        ok = len(merged) == 1 and _get(merged[0], "kind") == "river"
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "kind_priority", "ok": bool(ok)})

    if near is not None and names.count("T") == 2 and merged:
        tags = _get(merged[0], "tags", {}) or {}
        ok = len(merged) == 1 and tags.get("tidal") == "yes"
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "near_tags", "ok": bool(ok)})

    if near is None and names.count("C") == 2 and merged:
        tags = _get(merged[0], "tags", {}) or {}
        ok = len(merged) == 1 and tags.get("tidal") == "yes" and "tunnel" not in tags
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "common_tags", "ok": bool(ok)})


def prove_is_hidden(args, result):
    emit(
        "WATER.HIDDEN",
        req=["REQ-0003"],
        detail={"hidden": bool(result)},
    )


def prove_relation_ways(args, result):
    ways = result if isinstance(result, list) else []
    tags = (_get(ways[0], "tags", {}) or {}) if ways else {}
    takes_name = (
        len(ways) == 1
        and tags.get("name") == "Тест"
        and str(tags.get("_rel")) == "99"
    )
    ids = [_get(w, "id") for w in ways]
    far_dropped = ids == [1]
    emit(
        "WATER.RELATION.WAYS",
        req=["REQ-0005"],
        detail={
            "count": len(ways),
            "takes_name": bool(takes_name),
            "far_dropped": bool(far_dropped),
        },
    )


def prove_find_confluences(args, result):
    features = args.get("features") or []
    res = result if isinstance(result, dict) else {}
    counts = [len(v) for v in res.values() if isinstance(v, list)]
    max_count = max(counts) if counts else 0
    total = sum(counts)
    kinds = {
        item.get("kind")
        for items in res.values()
        if isinstance(items, list)
        for item in items
        if isinstance(item, dict)
    }
    has_canal_junction = "canal_junction" in kinds
    all_sorted = True
    for items in res.values():
        if not isinstance(items, list):
            continue
        distances = [_num(it.get("dist_m")) for it in items if isinstance(it, dict)]
        distances = [d for d in distances if d is not None]
        if distances != sorted(distances):
            all_sorted = False
            break

    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0006"],
        detail={
            "total": total,
            "max_count": max_count,
            "has_canal_junction": bool(has_canal_junction),
            "all_sorted": bool(all_sorted),
        },
    )

    names = {_get(f, "name") for f in features}
    if names == {"A", "B"}:
        if max_count >= 2:
            emit(
                "WATER.CONFLUENCE.CASE",
                req=["REQ-0006"],
                detail={"case": "ab_two", "count": max_count},
            )
        else:
            emit(
                "WATER.CONFLUENCE.CASE",
                req=["REQ-0006"],
                detail={"case": "ab_one", "count": max_count},
            )

    if len(features) > 5:
        emit(
            "WATER.CONFLUENCE.CAP",
            req=["REQ-0006"],
            detail={"ok": max_count <= 5, "max_count": max_count},
        )


def _point_value(grid, x, y):
    z = grid.point_value(float(x), float(y))
    try:
        if z is None or math.isnan(float(z)):
            return None
        return float(z)
    except Exception:
        return None


def _expected_mouth_width_from_tangent(feature, site_xy, grid, epsg, radius, flow_chosen):
    import numpy as np
    from pyproj import Transformer

    coords = list(_get(feature, "coords", []) or [])
    if len(coords) < 2:
        return None
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    pts = np.column_stack([
        np.array(xs, dtype=float) - float(site_xy[0]),
        np.array(ys, dtype=float) - float(site_xy[1]),
    ])

    R = float(radius)
    crossings = []
    for k in range(len(pts) - 1):
        a = pts[k]
        b = pts[k + 1]
        d = b - a
        A = float(np.dot(d, d))
        if A <= 1e-12:
            continue
        B = float(2.0 * np.dot(a, d))
        C = float(np.dot(a, a) - R * R)
        disc = B * B - 4.0 * A * C
        if disc < -1e-9:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        for t in ((-B - root) / (2.0 * A), (-B + root) / (2.0 * A)):
            if -1e-6 <= t <= 1.0 + 1e-6:
                tt = min(1.0, max(0.0, t))
                pt = a + d * tt
                tangent = d / math.sqrt(A)
                crossings.append((pt, tangent))

    if not crossings:
        return None
    if flow_chosen == "downstream_toward_start":
        exit_pt, tangent = crossings[0]
    else:
        exit_pt, tangent = crossings[-1]

    normal = np.array([-tangent[1], tangent[0]], dtype=float)
    z0 = _point_value(grid, float(site_xy[0]) + float(exit_pt[0]),
                      float(site_xy[1]) + float(exit_pt[1]))
    if z0 is None:
        return None

    total = 0.0
    for sign in (1.0, -1.0):
        half = 0.0
        for step in range(1, 61):
            dist = 50.0 * step
            rel = exit_pt + normal * sign * dist
            z = _point_value(grid, float(site_xy[0]) + float(rel[0]),
                             float(site_xy[1]) + float(rel[1]))
            if z is None:
                break
            if z - z0 > 20.0:
                half = dist
                break
            half = dist
        total += half
    return total


def prove_measure_feature(args, result):
    if result is None:
        return

    feature = args.get("feature")
    site_xy = args.get("site_xy")
    grid = args.get("grid")
    epsg = args.get("epsg") or 32630
    radius = args.get("meso_radius_m") or 8000.0

    name = _get(result, "name")
    kind = _get(result, "kind")
    geom = _get(result, "geom", "line")
    visible = _get(result, "visible")
    hidden_share = _num(_get(result, "hidden_share"))
    flow_chosen = _get(result, "flow_chosen")
    flow_rule = _get(result, "flow_rule")
    flow_conf = _get(result, "flow_confidence")
    dem_slope = _num(_get(result, "dem_slope_m_per_km"))
    dem_snr = _num(_get(result, "dem_slope_snr"))
    mouth = _get(result, "water_mouth")

    if flow_chosen is not None:
        flow_pair_ok = flow_rule is not None and flow_conf in {"low", "medium", "high"}
    elif flow_rule is not None:
        flow_pair_ok = flow_conf in {"low", "medium", "high"}
    else:
        flow_pair_ok = True

    dem_pair_ok = (dem_slope is None) or (dem_snr is not None)

    waterbody_clean = True
    if geom == "area":
        waterbody_clean = (
            _get(result, "in_mountain") is None
            and _get(result, "out_mountain") is None
            and _get(result, "bend") is None
            and _get(result, "flow_chosen") is None
            and _get(result, "water_mouth") is None
            and _get(result, "loop") is None
        )

    emit(
        "WATER.METRIC",
        req=["REQ-0003", "REQ-0007", "REQ-0008"],
        detail={
            "name": name,
            "kind": kind,
            "geom": geom,
            "visible": visible,
            "hidden_share": hidden_share,
            "tidal": _get(result, "tidal"),
            "tidal_source": _get(result, "tidal_source"),
            "flow_rule": flow_rule,
            "flow_confidence": flow_conf,
            "flow_chosen": flow_chosen,
            "flow_pair_ok": bool(flow_pair_ok),
            "dem_measured": dem_slope is not None,
            "dem_pair_ok": bool(dem_pair_ok),
            "waterbody_clean": bool(waterbody_clean),
        },
    )

    if name == "PROBE-MOUTH-TANGENT" and isinstance(mouth, dict) and grid is not None:
        actual = _num(mouth.get("width_m"))
        expected = None
        try:
            expected = _expected_mouth_width_from_tangent(
                feature, site_xy, grid, epsg, radius, flow_chosen
            )
        except Exception:
            expected = None
        ok = (
            actual is not None
            and expected is not None
            and abs(actual - expected) <= 10.0
        )
        emit(
            "WATER.MOUTH.TANGENT",
            req=["REQ-0001"],
            detail={
                "actual_width_m": actual,
                "expected_width_m": expected,
                "width_matches_tangent": bool(ok),
            },
        )


def _waterbody_clean(metric):
    return (
        _get(metric, "geom", "line") != "area"
        or (
            _get(metric, "in_mountain") is None
            and _get(metric, "out_mountain") is None
            and _get(metric, "bend") is None
            and _get(metric, "flow_chosen") is None
            and _get(metric, "water_mouth") is None
            and _get(metric, "loop") is None
        )
    )


def prove_measure_water(args, result):
    metrics = result if isinstance(result, list) else []
    radius = _num(args.get("radius_m")) or 8000.0

    keys = [
        (str(_get(m, "name") or _get(m, "id")), str(_get(m, "geom", "line")))
        for m in metrics
    ]
    duplicate_names = len(keys) != len(set(keys))

    dist_ok = True
    hidden_consistent = True
    waterbody_clean = True
    has_area = False

    for m in metrics:
        nearest = _num(_get(m, "nearest_m"))
        if nearest is None or nearest < 0.0 or nearest > radius + 1.0:
            dist_ok = False
        share = _num(_get(m, "hidden_share"))
        visible = _get(m, "visible")
        if share is not None and share >= 0.8 and visible is not False:
            hidden_consistent = False
        if visible is False and (share is None or share < 0.8):
            hidden_consistent = False
        if _get(m, "geom", "line") == "area":
            has_area = True
        if not _waterbody_clean(m):
            waterbody_clean = False

    emit(
        "WATER.MEASURE",
        req=["REQ-0008"],
        detail={
            "count": len(metrics),
            "duplicate_names": bool(duplicate_names),
            "dist_ok": bool(dist_ok),
            "has_area": bool(has_area),
            "waterbody_clean": bool(waterbody_clean),
            "hidden_consistent": bool(hidden_consistent),
        },
    )


def prove_resolve_tidal_by_reach(args, result):
    metrics = args.get("metrics") or []
    no_wide = False
    known_limit = False
    for m in metrics:
        reason = _get(m, "tidal_reason")
        if reason == "no_wide_payload":
            no_wide = True
        if _get(m, "tidal") is True and _get(m, "tidal_source") == "known_limit":
            known_limit = True
    emit(
        "WATER.TIDAL.REACH",
        req=["REQ-0007"],
        detail={
            "has_no_wide": bool(no_wide),
            "has_known_limit": bool(known_limit),
        },
    )


def prove_ask(args, result):
    query = str(args.get("query") or "")
    payload = result if isinstance(result, dict) else {}
    elements = payload.get("elements") if isinstance(payload.get("elements"), list) else []
    empty = len(elements) == 0

    if "PROBE_ASK_ALL_EMPTY" in query:
        if empty:
            emit(
                "WATER.ASK.ALL_EMPTY_OK",
                req=["REQ-0010"],
                detail={"empty": True},
            )
    elif "PROBE_ASK_ONE_EMPTY" in query:
        if empty:
            emit(
                "WATER.ASK.BAD_EMPTY",
                req=["REQ-0010"],
                detail={"empty": True},
            )
    elif "PROBE_ASK_NONEMPTY" in query:
        if not empty:
            emit(
                "WATER.ASK.NONEMPTY_OK",
                req=["REQ-0010"],
                detail={"elements_count": len(elements)},
            )


def prove_validate(args, result):
    pack = args.get("pack") or {}
    violations = result if isinstance(result, list) else []
    codes = [v.get("code") for v in violations if isinstance(v, dict)]

    emit(
        "VALIDATE.SUMMARY",
        req=["REQ-0009"],
        detail={
            "count": len(violations),
            "valid": len(violations) == 0,
        },
    )

    for v in violations:
        if isinstance(v, dict):
            emit(
                "VALIDATE.VIOLATION",
                req=["REQ-0009"],
                detail={
                    "code": v.get("code"),
                    "path": v.get("path"),
                },
            )

    marker = ((pack.get("query") or {}).get("input") if isinstance(pack, dict) else None)
    case_map = {
        "PROBE_I07_PARTIAL_HIDDEN": "i07_partial_hidden",
        "PROBE_I07_SHALLOW_ANGLE": "i07_shallow_angle",
        "PROBE_I05_LOW_TURN": "i05_low_turn",
        "PROBE_I05_LOW_AREA": "i05_low_area",
        "PROBE_I10_NULL_CONF": "i10_null_conf",
        "PROBE_I04_CAPPED2_NOFLAG": "i04_capped2_noflag",
    }
    case = case_map.get(marker)
    if case is not None:
        code_set = set(codes)
        emit(
            "VALIDATE.PROBE",
            req=["REQ-0009"],
            detail={
                "case": case,
                "has_i07": "I-07" in code_set,
                "has_i05": "I-05" in code_set,
                "has_i10": "I-10" in code_set,
                "has_i04": "I-04" in code_set,
            },
        )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:_ask": prove_ask,
    "geosite.validate:validate": prove_validate,
}
