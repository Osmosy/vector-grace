from __future__ import annotations

import math

import numpy as np

from probe import emit


def _hypot(x, y):
    return float(math.hypot(float(x), float(y)))


def _segment_min_distance_to_origin(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = b - a
    den = float(np.dot(d, d))
    if den < 1e-12:
        return float(np.hypot(a[0], a[1]))
    t = float(np.clip(-np.dot(a, d) / den, 0.0, 1.0))
    p = a + t * d
    return float(np.hypot(p[0], p[1]))


def prove_query(args, result):
    q = result if isinstance(result, str) else str(result)
    emit(
        "WATER.QUERY",
        req=["REQ-0001"],
        detail={
            "has_reservoir": "reservoir" in q,
            "has_basin": "basin" in q,
            "has_natural_water": ("natural" in q and "water" in q),
        },
    )


def prove_clip_near(args, result):
    pts = args.get("pts")
    limit = float(args.get("limit_m") or 0.0)
    expected_inside = False
    if pts is not None:
        arr = np.asarray(pts, dtype=float)
        if arr.ndim == 2 and len(arr) >= 2 and limit > 0.0:
            for a, b in zip(arr[:-1], arr[1:]):
                if _segment_min_distance_to_origin(a, b) < limit - 1e-6:
                    expected_inside = True
                    break
    got = len(result) if result is not None else 0
    emit(
        "CLIP.DONE",
        req=["REQ-0002"],
        detail={
            "expected_inside": bool(expected_inside),
            "got": int(got),
            "missing": bool(expected_inside and got == 0),
        },
    )


def prove_crossings(args, result):
    pts = args.get("pts")
    radius = float(args.get("radius") or 0.0)
    through_count = 0
    if pts is not None and radius > 0.0:
        arr = np.asarray(pts, dtype=float)
        if arr.ndim == 2 and len(arr) >= 2:
            for a, b in zip(arr[:-1], arr[1:]):
                da = float(np.hypot(a[0], a[1]))
                db = float(np.hypot(b[0], b[1]))
                if (
                    da > radius + 1e-6
                    and db > radius + 1e-6
                    and _segment_min_distance_to_origin(a, b) < radius - 1e-6
                ):
                    through_count += 1
    expected = 2 * through_count
    got = len(result) if result is not None else 0
    emit(
        "CIRCLE.CROSS",
        req=["REQ-0003"],
        detail={
            "expected": int(expected),
            "got": int(got),
            "missing": bool(expected > got),
        },
    )


def prove_confluences(args, result):
    if not isinstance(result, dict):
        return
    cap_raw = args.get("max_per_line", 5)
    cap = 5 if cap_raw is None else int(cap_raw)
    for uid, items in result.items():
        entries = list(items or [])
        distances = []
        for item in entries:
            try:
                distances.append(float(item.get("dist_m")))
            except Exception:
                distances.append(float("inf"))
        sorted_ok = all(
            distances[i] <= distances[i + 1] + 1e-9
            for i in range(max(0, len(distances) - 1))
        )
        emit(
            "CONFLUENCE.LINE",
            req=["REQ-0004", "REQ-0012"],
            detail={
                "uid": str(uid),
                "count": int(len(entries)),
                "exceeds_cap": bool(len(entries) > cap),
                "unsorted": bool(not sorted_ok),
            },
        )


def prove_measure_feature(args, result):
    feature = args.get("feature")
    if result is not None:
        name = getattr(result, "name", None) or getattr(feature, "name", None) or ""
        kind = getattr(result, "kind", None) or ""
        visible = getattr(result, "visible", None)
        outflow = getattr(result, "outflow_visible", None)
        hidden_share = getattr(result, "hidden_share", None)
        tidal = getattr(result, "tidal", None)
        flow_rule = getattr(result, "flow_rule", None)
        flow_confidence = getattr(result, "flow_confidence", None)
        flow_chosen = getattr(result, "flow_chosen", None)
        has_mouth = getattr(result, "water_mouth", None) is not None
    else:
        name = getattr(feature, "name", None) or ""
        kind = ""
        visible = None
        outflow = None
        hidden_share = None
        tidal = None
        flow_rule = None
        flow_confidence = None
        flow_chosen = None
        has_mouth = False

    if outflow is None:
        outflow_state = "none"
    elif outflow:
        outflow_state = "true"
    else:
        outflow_state = "false"

    if visible is None:
        visible_code = -1
    elif visible:
        visible_code = 1
    else:
        visible_code = 0

    if tidal is True:
        tidal_code = 1
    elif tidal is False:
        tidal_code = 0
    else:
        tidal_code = -1

    try:
        hidden_share_value = -1.0 if hidden_share is None else float(hidden_share)
    except Exception:
        hidden_share_value = -1.0

    emit(
        "WATER.FEATURE",
        req=["REQ-0005", "REQ-0008", "REQ-0011"],
        detail={
            "name": str(name),
            "kind": str(kind),
            "visible": int(visible_code),
            "hidden_share": hidden_share_value,
            "outflow_state": outflow_state,
            "has_mouth": bool(has_mouth),
            "grid_present": bool(args.get("grid") is not None),
            "tidal": int(tidal_code),
            "flow_rule": -1 if flow_rule is None else int(flow_rule),
            "flow_confidence": "" if flow_confidence is None else str(flow_confidence),
            "flow_conf_missing": bool(
                flow_chosen is not None and flow_confidence is None
            ),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit(
            "WATER.MOUTH",
            req=["REQ-0007"],
            detail={
                "present": False,
                "capped_sides": -1,
                "width_capped": False,
                "closure_is_null": False,
                "reason": "",
                "closure_high": False,
                "confidence": "",
                "conf_missing": False,
                "conf_mismatch": False,
            },
        )
        return

    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    confidence = result.get("closure_confidence")
    capped_sides = int(result.get("capped_sides") or 0)
    width_capped = bool(result.get("width_capped"))
    reason = result.get("closure_reason") or ""

    expected_conf = None
    if capped_sides > 0:
        expected_conf = "low"
    elif enclosure is not None:
        try:
            e = float(enclosure)
        except Exception:
            e = None
        if e is not None:
            if e < 0.05:
                expected_conf = "low"
            elif e >= 0.2:
                expected_conf = "high"
            else:
                expected_conf = "medium"

    conf_missing = bool(
        (closure is not None or enclosure is not None) and confidence is None
    )
    conf_mismatch = bool(
        expected_conf is not None and confidence != expected_conf
    )
    closure_high = False
    if closure is not None:
        try:
            closure_high = float(closure) >= 0.7
        except Exception:
            closure_high = False

    emit(
        "WATER.MOUTH",
        req=["REQ-0007"],
        detail={
            "present": True,
            "capped_sides": int(capped_sides),
            "width_capped": bool(width_capped),
            "closure_is_null": bool(closure is None),
            "reason": str(reason),
            "closure_high": bool(closure_high),
            "confidence": "" if confidence is None else str(confidence),
            "conf_missing": bool(conf_missing),
            "conf_mismatch": bool(conf_mismatch),
        },
    )


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        emit(
            "LOOP.DONE",
            req=["REQ-0010"],
            detail={
                "found": False,
                "is_loop": False,
                "ratio": 0.0,
                "turn": 0.0,
                "area_k": 0.0,
                "loop_mismatch": False,
                "inside": False,
                "outside": False,
            },
        )
        return

    ratio = float(result.get("ratio") or 0.0)
    turn = float(result.get("turn_deg") or 0.0)
    area_k = float(result.get("area_k") or 0.0)
    is_loop = bool(result.get("is_loop"))
    position = str(result.get("site_position") or "")

    threshold_ok = bool(
        ratio >= 3.0 - 1e-9
        and turn >= 180.0 - 1e-6
        and area_k >= 0.05 - 1e-9
    )
    loop_mismatch = bool(is_loop and not threshold_ok)

    emit(
        "LOOP.DONE",
        req=["REQ-0010"],
        detail={
            "found": True,
            "is_loop": bool(is_loop),
            "ratio": float(ratio),
            "turn": float(turn),
            "area_k": float(area_k),
            "loop_mismatch": bool(loop_mismatch),
            "inside": bool(position == "inside"),
            "outside": bool(position.startswith("outside")),
        },
    )


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    emit(
        "IS_HIDDEN",
        req=["REQ-0008"],
        detail={
            "tunnel": str(tags.get("tunnel", "")),
            "covered": str(tags.get("covered", "")),
            "location": str(tags.get("location", "")),
            "waterway": str(tags.get("waterway", "")),
            "result": bool(result),
        },
    )


def prove_merge(args, result):
    lines = list(result or [])
    uids = []
    for line in lines:
        name = getattr(line, "name", None) or ""
        ways = int(getattr(line, "ways", 0) or 0)
        kind = getattr(line, "kind", None) or ""
        hidden_share = getattr(line, "hidden_share", None)
        try:
            hidden_share_value = (
                -1.0 if hidden_share is None else float(hidden_share)
            )
        except Exception:
            hidden_share_value = -1.0
        tags = getattr(line, "tags", None) or {}
        tidal = str(tags.get("tidal", ""))
        uid = getattr(line, "uid", None) or ""
        uids.append(str(uid))
        emit(
            "MERGE.LINE",
            req=["REQ-0009", "REQ-0008"],
            detail={
                "name": str(name),
                "ways": int(ways),
                "kind": str(kind),
                "hidden_share": hidden_share_value,
                "tidal": tidal,
                "uid": str(uid),
            },
        )
    emit(
        "MERGE.SUMMARY",
        req=["REQ-0009"],
        detail={
            "lines": int(len(lines)),
            "duplicate_uid": bool(len(set(uids)) < len(uids)),
        },
    )


def prove_cli_measure_water(args, result):
    payload = args.get("payload")
    has_probe_payload = False
    if isinstance(payload, dict):
        for element in payload.get("elements", []) or []:
            if not isinstance(element, dict):
                continue
            tags = element.get("tags") or {}
            if tags.get("name") == "PROBE-RIVER":
                has_probe_payload = True
                break

    result_names = []
    if isinstance(result, dict):
        for obj in result.get("water", []) or []:
            name = getattr(obj, "name", None)
            if name is None and isinstance(obj, dict):
                name = obj.get("name")
            if name is not None:
                result_names.append(str(name))

    emit(
        "CLI.MEASURE_WATER",
        req=["REQ-0006"],
        detail={
            "probe_payload": bool(has_probe_payload),
            "probe_result": bool("PROBE-RIVER" in result_names),
        },
    )


PROVE = {
    "geosite.water:_query": prove_query,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.cli:_measure_water": prove_cli_measure_water,
}
