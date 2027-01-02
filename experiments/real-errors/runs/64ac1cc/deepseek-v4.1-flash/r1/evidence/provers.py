from __future__ import annotations

import math
from collections import Counter

from probe import emit


def _g(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _first_dict(args):
    if isinstance(args, dict):
        for key in ("pack", "payload", "result"):
            val = args.get(key)
            if isinstance(val, dict):
                return val
        for val in args.values():
            if isinstance(val, dict):
                return val
    return {}


def _num(value, default=0.0):
    try:
        return float(value)
    except Exception:
        return default


# ---------- water: склейка и скрытая вода ----------

def prove_merge_by_name(args, result):
    features = args.get("features") or []
    lines = result or []
    uids = [getattr(line, "uid", None) for line in lines]
    duplicate_uid = len(uids) != len(set(uids))
    shares = []
    for line in lines:
        share = getattr(line, "hidden_share", None)
        if share is not None:
            shares.append(_num(share, -1.0))
    invalid_share = any(share < 0.0 or share > 1.0 for share in shares)
    input_kinds = {getattr(f, "kind", None) for f in features}
    kind_not_from_input = any(getattr(line, "kind", None) not in input_kinds for line in lines)
    emit(
        "MERGE.DONE",
        req=["REQ-0001"],
        detail={
            "n_in": len(features),
            "n_out": len(lines),
            "duplicate_uid": bool(duplicate_uid),
            "invalid_hidden_share": bool(invalid_share),
            "kind_not_from_input": bool(kind_not_from_input),
        },
    )


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    expected = None
    if tags.get("tunnel") == "culvert":
        expected = True
    elif tags.get("covered") in {"yes", "culvert"}:
        expected = True
    elif tags.get("location") == "underground":
        expected = True
    elif tags.get("waterway") == "river" and not any(
        key in tags for key in ("tunnel", "covered", "location")
    ):
        expected = False
    if expected is None:
        return
    emit(
        "HIDDEN.CASE",
        req=["REQ-0001"],
        detail={"expected": bool(expected), "got": bool(result), "mismatch": bool(result) != expected},
    )


# ---------- water: петля ----------

def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        emit(
            "LOOP.DETECT",
            req=["REQ-0002"],
            detail={
                "returned": False,
                "is_loop": False,
                "loop_below_threshold": False,
                "site_position_bad": False,
            },
        )
        return
    ratio = _num(result.get("ratio"), 0.0)
    turn = _num(result.get("turn_deg"), 0.0)
    area_k = _num(result.get("area_k"), 0.0)
    is_loop = bool(result.get("is_loop"))
    below = bool(is_loop and (ratio < 3.0 or turn < 180.0 or area_k < 0.05))
    site_pos = result.get("site_position")
    site_bad = site_pos not in {"inside", "outside_convex", "outside_concave"}
    emit(
        "LOOP.DETECT",
        req=["REQ-0002"],
        detail={
            "returned": True,
            "is_loop": is_loop,
            "ratio": ratio,
            "turn_deg": turn,
            "area_k": area_k,
            "loop_below_threshold": below,
            "site_position_bad": bool(site_bad),
        },
    )


# ---------- water: водные врата ----------

def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    capped = int(result.get("capped_sides") or 0)
    width_capped = bool(result.get("width_capped"))
    width_capped_mismatch = width_capped != (capped > 0)
    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    reason = result.get("closure_reason")

    flat_violation = False
    if capped == 2:
        if not (closure is None and reason == "flat_valley"):
            flat_violation = True
    elif reason == "flat_valley":
        flat_violation = True

    formula_violation = False
    if enclosure is not None and closure is not None:
        enc = _num(enclosure, 0.0)
        if enc > -1.0:
            expected = enc / (1.0 + enc)
            if abs(_num(closure, 0.0) - expected) > 0.01:
                formula_violation = True
    width = result.get("width_m")
    left_h = result.get("left_hill_m")
    right_h = result.get("right_hill_m")
    if enclosure is not None and width is not None and left_h is not None and right_h is not None:
        w = _num(width, 0.0)
        if w > 0.0:
            expected_enc = ((_num(left_h) + _num(right_h)) / 2.0) / (w / 2.0)
            if abs(_num(enclosure, 0.0) - expected_enc) > 0.02:
                formula_violation = True

    range_violation = False
    if closure is not None:
        c = _num(closure, -1.0)
        if not (0.0 <= c < 1.0):
            range_violation = True

    emit(
        "MOUTH.DONE",
        req=["REQ-0003"],
        detail={
            "capped_sides": capped,
            "width_capped": width_capped,
            "width_capped_mismatch": bool(width_capped_mismatch),
            "flat_valley_violation": bool(flat_violation),
            "formula_violation": bool(formula_violation),
            "range_violation": bool(range_violation),
            "closure_index": closure if closure is None else _num(closure),
        },
    )


# ---------- water: измерение объекта ----------

def prove_measure_feature(args, result):
    # measure_feature возвращает None для объекта дальше meso-радиуса или с <2 точками:
    # это не измеренный объект, и полей метрик у него нет — проверять нечего.
    if result is None:
        return
    feature = args.get("feature")
    grid = args.get("grid")
    site_xy = args.get("site_xy")

    geom = _g(result, "geom", _g(feature, "geom", "line"))
    kind = _g(result, "kind", _g(feature, "kind", None))
    hidden_share = _g(result, "hidden_share", None)
    visible = _g(result, "visible", None)
    flow_rule = _g(result, "flow_rule", None)
    flow_chosen = _g(result, "flow_chosen", None)
    flow_conf = _g(result, "flow_confidence", None)
    flow_osm = _g(result, "flow_osm_dir", None)
    tidal = _g(result, "tidal", None)
    same_reason = _g(result, "same_mountain_reason", None)
    loop = _g(result, "loop", None)
    length = _g(result, "length_2km_m", None)
    angle = _g(result, "crossing_angle_deg", None)
    in_m = _g(result, "in_mountain", None)
    out_m = _g(result, "out_mountain", None)
    mouth = _g(result, "water_mouth", None)
    outflow = _g(result, "outflow_visible", None)

    hidden_rule_ok = True
    if geom == "line" and hidden_share is not None and _num(hidden_share, 0.0) >= 0.8:
        hidden_rule_ok = bool(kind == "culvert" and visible is False)

    share_for_visible = 0.0 if hidden_share is None else _num(hidden_share, 0.0)
    vis_expected = share_for_visible < 0.8
    visible_rule_ok = True if visible is None else (bool(visible) == bool(vis_expected))

    # Правило 0 («у канала и трубы течения нет») относится к линейным руслам:
    # у площадного водоёма речных полей нет по смыслу (E-018), flow_rule=None — это норма.
    zero_rule_applicable = bool(
        geom != "area" and kind in {"canal", "culvert"} and same_reason is None
    )
    zero_rule_ok = True
    if zero_rule_applicable:
        zero_rule_ok = bool(flow_rule == 0 and flow_chosen is None and flow_conf == "high")

    tags = getattr(feature, "tags", None) or {}
    if not isinstance(tags, dict):
        tags = {}
    explicit = (str(tags.get("direction") or "").lower() in {"up", "down", "forward", "backward"}) or bool(
        tags.get("oneway")
    )
    tidal_rule_applicable = bool(
        geom == "line"
        and kind not in {"canal", "culvert", "lake", "sea", "dock"}
        and tidal is True
        and not explicit
        and same_reason is None
    )
    tidal_rule_ok = True
    if tidal_rule_applicable:
        tidal_rule_ok = bool(
            flow_rule == 2
            and flow_chosen is not None
            and flow_chosen == flow_osm
            and flow_conf == "medium"
        )

    reason_ok = True
    if same_reason == "петля":
        reason_ok = loop is not None
    elif same_reason == "короткий кусок":
        reason_ok = length is not None and 0.0 < _num(length) < 500.0
    elif same_reason == "касательная":
        reason_ok = (
            length is not None
            and _num(length) >= 500.0
            and angle is not None
            and _num(angle) < 30.0
        )
    elif same_reason == "вне круга выборки":
        reason_ok = length is not None and _num(length) <= 0.0 and in_m is None and out_m is None
    elif same_reason is not None:
        reason_ok = False

    short_conf_ok = True
    if same_reason in {"короткий кусок", "касательная"} and kind in {"river", "stream"} and flow_chosen is not None:
        short_conf_ok = flow_conf == "low"

    visible_water = geom == "line" and (hidden_share is None or _num(hidden_share, 0.0) < 0.8)
    length_zero_fields_written = bool(
        visible_water
        and length is not None
        and _num(length) <= 0.0
        and (in_m is not None or out_m is not None)
    )

    site_valid = False
    if grid is not None and site_xy is not None:
        try:
            x = float(site_xy[0])
            y = float(site_xy[1])
            z = grid.point_value(x, y)
            site_valid = z is not None and not math.isnan(float(z))
        except Exception:
            site_valid = False
    visibility_should_be_bool = bool(grid is not None and mouth is not None and site_valid)
    visibility_bug = bool(visibility_should_be_bool and outflow is None)

    emit(
        "WATER.FEATURE",
        req=["REQ-0004", "REQ-0005", "REQ-0006"],
        detail={
            "geom": str(geom),
            "kind": None if kind is None else str(kind),
            "visible": visible if isinstance(visible, (bool, type(None))) else bool(visible),
            "hidden_share": None if hidden_share is None else _num(hidden_share),
            "hidden_rule_ok": bool(hidden_rule_ok),
            "visible_rule_ok": bool(visible_rule_ok),
            "zero_rule_applicable": bool(zero_rule_applicable),
            "zero_rule_ok": bool(zero_rule_ok),
            "tidal_rule_applicable": bool(tidal_rule_applicable),
            "tidal_rule_ok": bool(tidal_rule_ok),
            "reason_ok": bool(reason_ok),
            "short_conf_ok": bool(short_conf_ok),
            "length_2km_zero": bool(length is not None and _num(length) <= 0.0),
            "length_zero_fields_written": length_zero_fields_written,
            "has_in": in_m is not None,
            "has_out": out_m is not None,
            "same_reason": "" if same_reason is None else str(same_reason),
            "visibility_should_be_bool": visibility_should_be_bool,
            "outflow_is_none": outflow is None,
            "visibility_bug": visibility_bug,
        },
    )


# ---------- water: слияния ----------

def prove_find_confluences(args, result):
    features = args.get("features")
    if features is None:
        for value in args.values():
            if isinstance(value, (list, tuple)) and value and hasattr(value[0], "kind"):
                features = value
                break
    features = list(features or [])
    result = result if isinstance(result, dict) else {}
    max_per_line = int(args.get("max_per_line", 5) or 5)

    line_uids = set()
    line_labels = set()
    for idx, f in enumerate(features):
        kind = getattr(f, "kind", None)
        geom = getattr(f, "geom", "line")
        coords = getattr(f, "coords", []) or []
        if kind in {"river", "stream", "canal"} and len(coords) > 1 and geom == "line":
            uid = getattr(f, "uid", None) or getattr(f, "key", None)
            if not uid:
                uid = f"osm-{getattr(f, 'osm_type', 'way')}-{getattr(f, 'osm_id', 0)}-{idx}"
            uid = str(uid)
            line_uids.add(uid)
            label = getattr(f, "key", None) or uid
            line_labels.add(str(label))

    non_line_key = False
    non_line_participant = False
    too_many = False
    unsorted = False
    for key, items in result.items():
        if str(key) not in line_uids:
            non_line_key = True
        items = items or []
        if len(items) > max_per_line:
            too_many = True
        dists = [_num(item.get("dist_m"), 0.0) for item in items]
        if any(dists[i] > dists[i + 1] + 1e-9 for i in range(len(dists) - 1)):
            unsorted = True
        for item in items:
            if str(item.get("with")) not in line_labels:
                non_line_participant = True
    emit(
        "CONF.DONE",
        req=["REQ-0007"],
        detail={
            "n_keys": len(result),
            "non_line_key": bool(non_line_key),
            "non_line_participant": bool(non_line_participant),
            "too_many": bool(too_many),
            "unsorted": bool(unsorted),
        },
    )


def prove_dedupe_confluences(args, result):
    items = args.get("items")
    if items is None:
        for value in args.values():
            if isinstance(value, (list, tuple)):
                items = value
                break
    items = list(items or [])
    out = list(result or []) if isinstance(result, (list, tuple)) else []
    merge_m = _num(args.get("merge_m", 50.0), 50.0)

    duplicate = False
    for i in range(len(out)):
        for j in range(i + 1, len(out)):
            a, b = out[i], out[j]
            if not isinstance(a, dict) or not isinstance(b, dict):
                continue
            if a.get("with") != b.get("with"):
                continue
            if abs(_num(a.get("dist_m")) - _num(b.get("dist_m"))) <= merge_m:
                duplicate = True
    emit(
        "CONF.DEDUPE",
        req=["REQ-0007"],
        detail={
            "n_in": len(items),
            "n_out": len(out),
            "duplicate": bool(duplicate),
            "merge_m": merge_m,
        },
    )


# ---------- water: одна запись на имя ----------

def prove_one_entry_per_name(args, result):
    metrics = args.get("metrics")
    if metrics is None:
        for value in args.values():
            if isinstance(value, (list, tuple)) and value and hasattr(value[0], "kind"):
                metrics = value
                break
    metrics = list(metrics or [])
    out = list(result or [])
    try:
        from geosite import hydronym

        def norm(value):
            return hydronym.normalize_name(value)
    except Exception:
        def norm(value):
            return (value or "").strip().lower() if isinstance(value, str) else None

    def key_of(metric):
        name = norm(_g(metric, "name", None)) or str(_g(metric, "id", ""))
        geom = _g(metric, "geom", "line")
        return f"{name}|{geom}"

    keys = [key_of(m) for m in out]
    duplicate_key = len(keys) != len(set(keys))
    counts = Counter(key_of(m) for m in metrics)
    pieces_mismatch = False
    for metric, key in zip(out, keys):
        expected = counts.get(key, 1)
        got = _g(metric, "pieces", 1)
        if got is None:
            got = 1
        try:
            got_int = int(got)
        except Exception:
            got_int = -1
        if got_int != expected:
            pieces_mismatch = True
    emit(
        "ONEENTRY.DONE",
        req=["REQ-0008"],
        detail={
            "n_in": len(metrics),
            "n_out": len(out),
            "duplicate_key": bool(duplicate_key),
            "pieces_mismatch": bool(pieces_mismatch),
        },
    )


# ---------- water: разбор геометрии ----------

def prove_parse_features(args, result):
    features = list(result or [])
    bad_geom = any(getattr(f, "geom", None) not in {"line", "area"} for f in features)
    emit(
        "PARSE.DONE",
        req=["REQ-0011"],
        detail={"n_features": len(features), "bad_geom": bool(bad_geom)},
    )


def prove_is_watercourse(args, result):
    obj = args.get("obj")
    if obj is None:
        for value in args.values():
            if hasattr(value, "geom") or hasattr(value, "kind"):
                obj = value
                break
    if obj is None:
        return
    geom = _g(obj, "geom", "line")
    kind = _g(obj, "kind", None)
    area_true = bool(result) and geom == "area"
    expected = geom == "line" and kind in {"river", "stream", "canal", "culvert"}
    emit(
        "WATERCOURSE.CHECK",
        req=["REQ-0011"],
        detail={
            "area_true": bool(area_true),
            "rule_mismatch": bool(bool(result) != bool(expected)),
            "geom": str(geom),
            "kind": None if kind is None else str(kind),
        },
    )


# ---------- hydro ----------

def _metric_coords(metric):
    coords = _g(metric, "coords", []) or []
    out = []
    for point in coords:
        try:
            if len(point) >= 2:
                out.append((float(point[0]), float(point[1])))
        except Exception:
            continue
    return out


def _point_to_polyline_m(lon, lat, points):
    if not points:
        return float("inf")
    if len(points) == 1:
        dlon = points[0][0] - lon
        dlat = points[0][1] - lat
        return math.hypot(dlon * 111320.0 * math.cos(math.radians(lat)), dlat * 110540.0)
    best = float("inf")
    coslat = math.cos(math.radians(lat))
    for a, b in zip(points[:-1], points[1:]):
        ax = (float(a[0]) - lon) * 111320.0 * coslat
        ay = (float(a[1]) - lat) * 110540.0
        bx = (float(b[0]) - lon) * 111320.0 * coslat
        by = (float(b[1]) - lat) * 110540.0
        dx, dy = bx - ax, by - ay
        denom = dx * dx + dy * dy
        if denom <= 1e-12:
            dist = math.hypot(ax, ay)
        else:
            t = -(ax * dx + ay * dy) / denom
            t = max(0.0, min(1.0, t))
            px, py = ax + t * dx, ay + t * dy
            dist = math.hypot(px, py)
        if dist < best:
            best = dist
    return best


def prove_hydro_site_reach(args, result):
    reaches = args.get("reaches")
    if reaches is None:
        for value in args.values():
            if isinstance(value, (list, tuple)) and value and isinstance(value[0], dict):
                reaches = value
                break
    reaches = list(reaches or [])
    if not isinstance(result, dict):
        emit(
            "HYDRO.SITE",
            req=["REQ-0009"],
            detail={"has_result": False, "picked_max_order": True, "chosen_within_2km": True},
        )
        return
    cands = []
    for reach in reaches:
        if not isinstance(reach, dict):
            continue
        dist = reach.get("distance_m")
        order = reach.get("ORD_STRA")
        if dist is None or order is None:
            continue
        if _num(dist, 1e18) <= 2000.0 + 1e-6:
            cands.append((int(order), _num(dist)))
    picked_max = True
    within = True
    if cands:
        max_order = max(item[0] for item in cands)
        order_got = result.get("order")
        try:
            picked_max = order_got is not None and int(order_got) == max_order
        except Exception:
            picked_max = False
        dist_got = result.get("distance_m")
        within = dist_got is not None and _num(dist_got, 1e18) <= 2000.0 + 1e-6
    emit(
        "HYDRO.SITE",
        req=["REQ-0009"],
        detail={
            "has_result": True,
            "order": result.get("order"),
            "picked_max_order": bool(picked_max),
            "chosen_within_2km": bool(within),
        },
    )


def prove_hydro_assign(args, result):
    metrics = None
    reach_marker = "__missing__"
    for key, value in (args.items() if isinstance(args, dict) else []):
        if key == "reach":
            reach_marker = value
        if isinstance(value, (list, tuple)) and (
            not value or hasattr(value[0], "kind") or (isinstance(value[0], dict) and "kind" in value[0])
        ):
            if metrics is None or key in {"metrics", "water", "items"}:
                metrics = list(value)
    if metrics is None:
        metrics = []
    reach = reach_marker
    if reach == "__missing__":
        reach = None
        for value in args.values():
            if isinstance(value, dict) and ("_points" in value or "order" in value):
                reach = value
                break

    warnings = result if isinstance(result, list) else []
    warnings_lower = " ".join(str(item) for item in warnings).lower()
    assigned_count = 0
    bad_dock_area_order = False
    far_assigned = False
    close_unassigned = False

    points = []
    if isinstance(reach, dict):
        raw_points = reach.get("_points") or reach.get("points") or []
        for point in raw_points:
            try:
                if len(point) >= 2:
                    points.append((float(point[0]), float(point[1])))
            except Exception:
                continue

    has_river = False
    for metric in metrics:
        kind = _g(metric, "kind", None)
        geom = _g(metric, "geom", "line")
        order = _g(metric, "order", None)
        if order is not None:
            assigned_count += 1
        if (kind in {"dock", "lake", "sea"} or geom == "area") and order is not None:
            bad_dock_area_order = True
        if kind in {"river", "stream"} and geom != "area":
            has_river = True
            coords = _metric_coords(metric)
            if coords and points and reach is not None:
                dists = [_point_to_polyline_m(lon, lat, points) for lon, lat in coords]
                min_dist = min(dists)
                max_dist = max(dists)
                if max_dist <= 30.0 and order is None:
                    close_unassigned = True
                if min_dist > 900.0 and order is not None:
                    far_assigned = True

    reach_none = reach is None
    no_source_warning_missing = bool(
        reach_none and has_river and "hydrorivers" not in warnings_lower
    )
    no_assign_warning_missing = bool(
        (not reach_none)
        and has_river
        and assigned_count == 0
        and "site.hydro" not in warnings_lower
    )
    emit(
        "HYDRO.ASSIGN",
        req=["REQ-0009"],
        detail={
            "reach_none": bool(reach_none),
            "warnings_count": len(warnings),
            "assigned_count": assigned_count,
            "bad_dock_area_order": bool(bad_dock_area_order),
            "far_assigned": bool(far_assigned),
            "close_unassigned": bool(close_unassigned),
            "no_source_warning_missing": no_source_warning_missing,
            "no_assign_warning_missing": no_assign_warning_missing,
        },
    )


# ---------- validate ----------

def _violation_present(violations, code, path=None):
    for item in violations:
        if not isinstance(item, dict):
            continue
        if item.get("code") != code:
            continue
        if path is None or item.get("path") == path:
            return True
    return False


def _i07_condition(water):
    if not isinstance(water, dict):
        return False
    if water.get("geom", "line") == "area":
        return False
    if water.get("visible") is False:
        return False
    share = water.get("hidden_share")
    if share is not None and _num(share, 0.0) >= 0.8:
        return False
    nearest = water.get("nearest_m")
    if nearest is None or _num(nearest, 1e18) >= 3000.0:
        return False
    if water.get("loop") is not None:
        return False
    in_m = water.get("in_mountain")
    out_m = water.get("out_mountain")
    if in_m is None or out_m is None or in_m != out_m:
        return False
    if "length_2km_m" in water and water.get("length_2km_m") is not None:
        length = _num(water.get("length_2km_m"), 0.0)
        if length < 500.0:
            return False
        angle = water.get("crossing_angle_deg")
        if angle is None or _num(angle, 0.0) < 30.0:
            return False
    else:
        if int(water.get("crossings_2km") or 0) < 2:
            return False
    return True


def prove_validate(args, result):
    pack = _first_dict(args)
    violations = result if isinstance(result, list) else []
    waters = pack.get("water") or []

    i07_expected = any(_i07_condition(water) for water in waters)
    i07_present = _violation_present(violations, "I-07")

    quality = pack.get("quality") if isinstance(pack.get("quality"), dict) else {}
    warnings_list = quality.get("warnings") or []
    joined_warnings = " ".join(str(item) for item in warnings_list).lower()
    missing_flow_conf = False
    missing_mouth_conf = False
    low_no_warning = False
    for water in waters:
        if not isinstance(water, dict):
            continue
        if water.get("flow_chosen") is not None and water.get("flow_confidence") is None:
            missing_flow_conf = True
        mouth = water.get("water_mouth")
        if isinstance(mouth, dict):
            if (
                mouth.get("closure_index") is not None or mouth.get("enclosure") is not None
            ) and mouth.get("closure_confidence") is None:
                missing_mouth_conf = True
        if water.get("flow_confidence") == "low":
            if not ("flow" in joined_warnings and "low" in joined_warnings):
                low_no_warning = True
    i10_present = _violation_present(violations, "I-10")
    i11_present = _violation_present(violations, "I-11")

    algo = pack.get("algo")
    mismatches = []
    empty_algo = False
    no_mismatch_nonempty = False
    if isinstance(algo, dict):
        try:
            from geosite import validate as validate_mod

            code_versions = getattr(validate_mod, "CODE_VERSIONS", {}) or {}
        except Exception:
            code_versions = {}
        mismatches = [
            str(key)
            for key, value in algo.items()
            if key in code_versions and value != code_versions[key]
        ]
        empty_algo = len(algo) == 0
        no_mismatch_nonempty = bool(len(algo) > 0 and not mismatches)

    emit(
        "VALIDATE.DONE",
        req=["REQ-0010"],
        detail={
            "i07_expected": bool(i07_expected),
            "i07_present": bool(i07_present),
            "i10_present": bool(i10_present),
            "i11_present": bool(i11_present),
            "missing_flow_conf": bool(missing_flow_conf),
            "missing_mouth_conf": bool(missing_mouth_conf),
            "low_no_warning": bool(low_no_warning),
            "empty_algo": bool(empty_algo),
            "no_mismatch_nonempty": bool(no_mismatch_nonempty),
        },
    )

    if empty_algo:
        emit(
            "VALIDATE.I11",
            req=["REQ-0010"],
            detail={
                "empty": True,
                "key": "",
                "i11_present": bool(i11_present),
                "path_found": True,
            },
        )
    for key in mismatches:
        path_found = _violation_present(violations, "I-11", f"algo.{key}")
        emit(
            "VALIDATE.I11",
            req=["REQ-0010"],
            detail={
                "empty": False,
                "key": key,
                "i11_present": bool(i11_present),
                "path_found": bool(path_found),
            },
        )


def prove_warnings(args, result):
    pack = _first_dict(args)
    warns = list(result or [])
    reasons = set()
    for water in pack.get("water") or []:
        if not isinstance(water, dict):
            continue
        reason = water.get("same_mountain_reason")
        if reason in {"петля", "короткий кусок", "касательная"}:
            reasons.add(reason)
    missing = False
    for reason in reasons:
        if not any(reason in str(item) for item in warns):
            missing = True
    emit(
        "VALIDATE.WARN",
        req=["REQ-0010"],
        detail={"missing_reason_warning": bool(missing), "n_reasons": len(reasons)},
    )


# ---------- cli offline ----------

def prove_load_osm_file(args, result):
    # На ошибочных путях _load_osm_file завершается исключением (SystemExit), и готового
    # ответа-словаря нет: это не «успешно прочитанный файл», проверять elements нечего.
    if not isinstance(result, dict):
        return
    has_elements = isinstance(result.get("elements"), list)
    count = len(result.get("elements")) if has_elements else 0
    emit(
        "LOADOSM.DONE",
        req=["REQ-0012"],
        detail={"has_elements": bool(has_elements), "n_elements": int(count)},
    )


def prove_cli_measure_water(args, result):
    payload_supplied = isinstance(args, dict) and args.get("payload") is not None
    if isinstance(result, dict):
        water_error = result.get("water_error")
        waters = result.get("water") or []
        n_water = len(waters) if isinstance(waters, (list, tuple)) else 0
    else:
        water_error = "no_result"
        n_water = 0
    payload_ok = bool(payload_supplied and water_error is None and n_water > 0)
    emit(
        "CLI.PAYLOAD",
        req=["REQ-0012"],
        detail={
            "payload_supplied": bool(payload_supplied),
            "payload_ok": payload_ok,
            "water_error_is_none": water_error is None,
            "n_water": int(n_water),
        },
    )


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_dedupe_confluences": prove_dedupe_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:is_watercourse": prove_is_watercourse,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_cli_measure_water,
}
