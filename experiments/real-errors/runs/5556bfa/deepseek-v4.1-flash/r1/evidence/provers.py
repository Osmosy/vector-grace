from __future__ import annotations

import math

import numpy as np
from probe import emit


def _g(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _arg(args, name, index=0):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if index in args:
            return args[index]
        if str(index) in args:
            return args[str(index)]
        return None
    if isinstance(args, (list, tuple)):
        return args[index] if len(args) > index else None
    return None


def _segment_distance_origin(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ab = b - a
    den = float(np.dot(ab, ab))
    if den <= 1e-18:
        return float(np.hypot(a[0], a[1]))
    t = float(-np.dot(a, ab) / den)
    t = max(0.0, min(1.0, t))
    p = a + ab * t
    return float(np.hypot(p[0], p[1]))


def _num_or_none(value):
    try:
        return float(value)
    except Exception:
        return None


def prove_measure_feature(args, result):
    try:
        feature = _arg(args, "feature", 0)
        name = _g(result, "name", None) if result is not None else _g(feature, "name", None)
        outflow = _g(result, "outflow_visible", None) if result is not None else None
        kind = _g(result, "kind", None) if result is not None else None
        visible = _g(result, "visible", None) if result is not None else None
        share = _g(result, "hidden_share", None) if result is not None else None
        rule = _g(result, "flow_rule", None) if result is not None else None
        conf = _g(result, "flow_confidence", None) if result is not None else None

        culvert_rule_ok = True
        if share is not None:
            try:
                if float(share) >= 0.8:
                    culvert_rule_ok = bool(kind == "culvert" and visible is False)
            except Exception:
                culvert_rule_ok = True

        emit(
            "WATER.FEATURE",
            req=["REQ-0001", "REQ-0002", "REQ-0009"],
            detail={
                "name": name,
                "outflow_visible": None if outflow is None else bool(outflow),
                "kind": kind,
                "visible": None if visible is None else bool(visible),
                "hidden_share": None if share is None else _num_or_none(share),
                "flow_rule": rule,
                "flow_confidence": conf,
                "culvert_rule_ok": bool(culvert_rule_ok),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        if not isinstance(result, (list, tuple)):
            return
        for metric in result:
            name = _g(metric, "name", None)
            fd = _g(metric, "flow_dem_dir", None)
            fo = _g(metric, "flow_osm_dir", None)
            agree = _g(metric, "flow_agree", None)
            rule = _g(metric, "flow_rule", None)
            conf = _g(metric, "flow_confidence", None)
            tram = _g(metric, "tidal", None)

            mismatch = bool(fd is not None and fo is not None and fd != fo)
            match = bool(fd is not None and fo is not None and fd == fo)

            confs = _g(metric, "confluences", []) or []
            cnames = []
            for item in confs:
                other = _g(item, "with", None)
                if other is not None:
                    cnames.append(str(other))
            has_conf_trib = any("conf_trib" in value.lower() for value in cnames)

            emit(
                "WATER.METRIC",
                req=["REQ-0002", "REQ-0010"],
                detail={
                    "name": name,
                    "flow_dem_dir": fd,
                    "flow_osm_dir": fo,
                    "flow_dir_mismatch": mismatch,
                    "flow_dir_match": match,
                    "flow_agree": None if agree is None else bool(agree),
                    "flow_rule": rule,
                    "flow_confidence": conf,
                    "tidal": None if tram is None else bool(tram),
                    "confluence_count": len(confs),
                    "has_conf_trib": bool(has_conf_trib),
                },
            )
    except Exception:
        return


def prove_merge_by_name(args, result):
    try:
        lines = result if isinstance(result, (list, tuple)) else []
        uids = [str(_g(line, "uid", "") or "") for line in lines]
        uid_present = all(bool(value) for value in uids)
        uids_unique = bool(uid_present and len(set(uids)) == len(uids))

        hidden_valid = True
        for line in lines:
            share = _g(line, "hidden_share", None)
            if share is None:
                continue
            try:
                value = float(share)
                if value < 0.0 or value > 1.0:
                    hidden_valid = False
            except Exception:
                hidden_valid = False

        emit(
            "WATER.MERGE",
            req=["REQ-0009"],
            detail={
                "line_count": len(lines),
                "uids_unique": bool(uids_unique),
                "hidden_share_valid": bool(hidden_valid),
            },
        )
    except Exception:
        return


def prove_find_confluences(args, result):
    try:
        if not isinstance(result, dict):
            return
        cap_raw = _arg(args, "max_per_line", 5)
        try:
            cap = int(cap_raw) if cap_raw is not None else 5
        except Exception:
            cap = 5

        radius_raw = _arg(args, "radius_m", 3)
        try:
            radius = float(radius_raw) if radius_raw is not None else 8000.0
        except Exception:
            radius = 8000.0

        counts = [len(items or []) for items in result.values()]
        cap_ok = all(value <= cap for value in counts)

        entries_valid = True
        radius_ok = True
        needed = ("with", "dist_m", "mountain", "kind")
        for items in result.values():
            for item in items or []:
                if isinstance(item, dict):
                    if not all(key in item for key in needed):
                        entries_valid = False
                else:
                    if not all(hasattr(item, key) for key in needed):
                        entries_valid = False
                dist = _num_or_none(_g(item, "dist_m", None))
                if dist is not None and dist > radius + 0.5:
                    radius_ok = False

        emit(
            "WATER.CONFLUENCE_LIST",
            req=["REQ-0010"],
            detail={
                "line_count": len(result),
                "max_len": max(counts) if counts else 0,
                "cap_ok": bool(cap_ok),
                "entries_valid": bool(entries_valid),
                "radius_ok": bool(radius_ok),
            },
        )
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        capped = result.get("capped_sides")
        ci = result.get("closure_index")
        reason = result.get("closure_reason")
        enc = result.get("enclosure")
        conf = result.get("closure_confidence")
        wc = result.get("width_capped")

        try:
            capped_i = int(capped)
        except Exception:
            capped_i = 0

        flat_rule_ok = True
        if capped_i >= 2:
            flat_rule_ok = bool(ci is None and reason == "flat_valley")

        widthcap_ok = bool(wc) == bool(capped_i > 0)

        expected_conf = None
        if capped_i > 0 or (enc is not None and float(enc) < 0.05):
            expected_conf = "low"
        elif enc is not None and float(enc) >= 0.2:
            expected_conf = "high"
        elif enc is not None:
            expected_conf = "medium"
        confidence_ok = bool(expected_conf is None or conf == expected_conf)

        range_ok = bool(ci is None or (0.0 <= float(ci) < 1.0))

        emit(
            "WATER.MOUTH",
            req=["REQ-0007"],
            detail={
                "capped_sides": capped_i,
                "width_capped": wc,
                "closure_index": None if ci is None else _num_or_none(ci),
                "closure_reason": reason,
                "enclosure": None if enc is None else _num_or_none(enc),
                "closure_confidence": conf,
                "flat_rule_ok": bool(flat_rule_ok),
                "confidence_ok": bool(confidence_ok),
                "widthcap_ok": bool(widthcap_ok),
                "range_ok": bool(range_ok),
            },
        )
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        if not isinstance(result, dict):
            return
        is_loop = bool(result.get("is_loop"))
        ratio = _num_or_none(result.get("ratio"))
        turn = _num_or_none(result.get("turn_deg"))
        area_k = _num_or_none(result.get("area_k"))

        ratio = ratio if ratio is not None else 0.0
        turn = turn if turn is not None else 0.0
        area_k = area_k if area_k is not None else 0.0

        loop_rule_ok = True
        if is_loop:
            loop_rule_ok = bool(ratio >= 2.99 and turn >= 179.5 and area_k >= 0.045)
        else:
            if ratio > 3.05 and turn > 181.0 and area_k > 0.051:
                loop_rule_ok = False

        emit(
            "WATER.LOOP",
            req=["REQ-0008"],
            detail={
                "is_loop": is_loop,
                "ratio": ratio,
                "turn_deg": turn,
                "area_k": area_k,
                "loop_rule_ok": bool(loop_rule_ok),
            },
        )
    except Exception:
        return


def prove_ask(args, result):
    try:
        if not isinstance(result, dict):
            return
        query_raw = _arg(args, "query", 0)
        query_text = "" if query_raw is None else str(query_raw)
        query_out = query_text if query_text.startswith("TEST_") else query_text[:120]
        elements = result.get("elements") or []
        count = len(elements) if hasattr(elements, "__len__") else 0

        emit(
            "WATER.ASK",
            req=["REQ-0003"],
            detail={
                "query": query_out,
                "element_count": int(count),
                "empty": bool(count == 0),
            },
        )
    except Exception:
        return


def prove_query(args, result):
    try:
        query = "" if result is None else str(result)
        has_res = bool("landuse" in query and "reservoir" in query)
        has_basin = bool("landuse" in query and "basin" in query)
        has_water_filter = bool('["water"' in query or "['water'" in query)
        has_natural_water = bool('"natural"="water"' in query or '"natural" = "water"' in query)
        radius = _num_or_none(_arg(args, "radius_m", 2))

        emit(
            "WATER.QUERY",
            req=["REQ-0004"],
            detail={
                "radius_m": radius,
                "has_landuse_reservoir": has_res,
                "has_landuse_basin": has_basin,
                "has_water_filter": has_water_filter,
                "has_natural_water": has_natural_water,
            },
        )
    except Exception:
        return


def prove_parse_features(args, result):
    try:
        payload = _arg(args, "payload", 0)
        elements = payload.get("elements", []) if isinstance(payload, dict) else []
        marker_tags = []
        for element in elements:
            tags = element.get("tags") or {}
            name = str(tags.get("name", ""))
            if name.startswith("PROBE_POLY"):
                marker_tags.append(tags)

        features = result if isinstance(result, (list, tuple)) else []
        out_tags = []
        for feature in features:
            tags = _g(feature, "tags", {}) or {}
            if isinstance(tags, dict):
                out_tags.append(tags)

        need_res = any(str(t.get("landuse", "")).lower() == "reservoir" for t in marker_tags)
        need_basin = any(str(t.get("landuse", "")).lower() == "basin" for t in marker_tags)
        need_water = any("water" in t for t in marker_tags)

        got_res = any(str(t.get("landuse", "")).lower() == "reservoir" for t in out_tags)
        got_basin = any(str(t.get("landuse", "")).lower() == "basin" for t in out_tags)
        got_water = any("water" in t for t in out_tags)

        missed = bool((need_res and not got_res) or (need_basin and not got_basin) or
                      (need_water and not got_water))

        emit(
            "WATER.PARSE",
            req=["REQ-0005"],
            detail={
                "marker_input": bool(marker_tags),
                "need_reservoir": bool(need_res),
                "need_basin": bool(need_basin),
                "need_water": bool(need_water),
                "missed_promised": missed,
            },
        )
    except Exception:
        return


def prove_crossings(args, result):
    try:
        pts = _arg(args, "pts", 0)
        radius = _num_or_none(_arg(args, "radius", 1))
        if pts is None or radius is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return
        points = [] if result is None else list(result)
        count = len(points)

        missed_through = False
        if len(arr) == 2:
            da = float(np.hypot(arr[0, 0], arr[0, 1]))
            db = float(np.hypot(arr[1, 0], arr[1, 1]))
            seg_d = _segment_distance_origin(arr[0], arr[1])
            through = bool(da > radius + 1e-6 and db > radius + 1e-6 and seg_d < radius - 1e-6)
            missed_through = bool(through and count < 2)

        unique = []
        for point in points:
            p = np.asarray(point, dtype=float)
            if all(float(np.hypot(p[0] - u[0], p[1] - u[1])) > 1e-3 for u in unique):
                unique.append(p)
        unique_count = len(unique)

        dists = np.hypot(arr[:, 0], arr[:, 1])
        vertex_on = bool(len(arr) >= 3 and np.any(np.abs(dists - radius) < 1e-4))
        vertex_duplicate = bool(vertex_on and unique_count < count)

        span = float(np.hypot(arr[-1, 0] - arr[0, 0], arr[-1, 1] - arr[0, 1]))

        emit(
            "WATER.CIRCLE",
            req=["REQ-0006"],
            detail={
                "radius_m": float(radius),
                "span_m": span,
                "count": int(count),
                "unique_count": int(unique_count),
                "missed_through": bool(missed_through),
                "vertex_duplicate": bool(vertex_duplicate),
            },
        )
    except Exception:
        return


def prove_clip_near(args, result):
    try:
        pts = _arg(args, "pts", 0)
        limit = _num_or_none(_arg(args, "limit_m", 1))
        if pts is None or limit is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return

        pieces = result if isinstance(result, (list, tuple)) else []
        missed_through = False
        if len(arr) == 2:
            da = float(np.hypot(arr[0, 0], arr[0, 1]))
            db = float(np.hypot(arr[1, 0], arr[1, 1]))
            seg_d = _segment_distance_origin(arr[0], arr[1])
            through = bool(da > limit + 1e-6 and db > limit + 1e-6 and seg_d < limit - 1e-6)
            missed_through = bool(through and len(pieces) == 0)

        span = float(np.hypot(arr[-1, 0] - arr[0, 0], arr[-1, 1] - arr[0, 1]))
        emit(
            "WATER.CLIP_NEAR",
            req=["REQ-0006"],
            detail={
                "limit_m": float(limit),
                "span_m": span,
                "piece_count": len(pieces),
                "missed_through": bool(missed_through),
            },
        )
    except Exception:
        return


def prove_clip_runs(args, result):
    try:
        pts = _arg(args, "pts", 0)
        limit = _num_or_none(_arg(args, "limit_m", 1))
        if pts is None or limit is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return

        runs = result if isinstance(result, (list, tuple)) else []
        missed_through = False
        if len(arr) == 2:
            da = float(np.hypot(arr[0, 0], arr[0, 1]))
            db = float(np.hypot(arr[1, 0], arr[1, 1]))
            seg_d = _segment_distance_origin(arr[0], arr[1])
            through = bool(da > limit + 1e-6 and db > limit + 1e-6 and seg_d < limit - 1e-6)
            missed_through = bool(through and len(runs) == 0)

        span = float(np.hypot(arr[-1, 0] - arr[0, 0], arr[-1, 1] - arr[0, 1]))
        emit(
            "WATER.CLIP_RUNS",
            req=["REQ-0006"],
            detail={
                "limit_m": float(limit),
                "span_m": span,
                "run_count": len(runs),
                "missed_through": bool(missed_through),
            },
        )
    except Exception:
        return


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_query": prove_query,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:clip_runs_near": prove_clip_runs,
}
