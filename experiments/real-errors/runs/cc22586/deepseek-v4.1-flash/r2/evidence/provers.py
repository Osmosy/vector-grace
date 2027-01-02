from __future__ import annotations

import math

from probe import emit


def _arg(args, name, default=None, pos=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kwargs = args.get("kwargs")
        if isinstance(kwargs, dict) and name in kwargs:
            return kwargs[name]
        positional = args.get("args")
        if pos is not None and isinstance(positional, (list, tuple)) and len(positional) > pos:
            return positional[pos]
    elif isinstance(args, (list, tuple)) and pos is not None and len(args) > pos:
        return args[pos]
    return default


def _f(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number):
        return None
    return number


def _bool(value):
    return bool(value) if value is not None else False


def _haversine_m(a, b):
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371008.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(x)))


def _expected_hidden(tags):
    tags = tags or {}
    if str(tags.get("tunnel") or "").lower() == "culvert":
        return True
    if str(tags.get("covered") or "").lower() in {"yes", "culvert"}:
        return True
    return str(tags.get("location") or "").lower() == "underground"


def prove_is_hidden(args, result):
    tags = _arg(args, "tags", {}, 0) or {}
    expected = _expected_hidden(tags)
    actual = _bool(result)
    emit("WATER.HIDDEN", req=["REQ-0001"], detail={
        "expected": expected,
        "actual": actual,
        "ok": expected == actual,
    })


def prove_merge_by_name(args, result):
    features = list(_arg(args, "features", [], 0) or [])
    out = list(result or [])
    max_gap = _f(_arg(args, "max_gap_m", 150.0, 1))
    if max_gap is None:
        max_gap = 150.0

    supported = {"river", "stream", "canal", "lake", "sea", "dock"}
    case = "other"
    expected = None

    if len(features) == 2 and abs(max_gap - 150.0) < 1e-6:
        a, b = features
        a_name, b_name = getattr(a, "name", None), getattr(b, "name", None)
        a_kind, b_kind = getattr(a, "kind", None), getattr(b, "kind", None)
        a_coords = list(getattr(a, "coords", []) or [])
        b_coords = list(getattr(b, "coords", []) or [])
        if (a_kind in supported and b_kind in supported
                and a_name and b_name and a_coords and b_coords):
            if a_name != b_name:
                case, expected = "different_names", 2
            elif a_kind != b_kind:
                case, expected = "different_kind", 2
            else:
                a_ends = [a_coords[0], a_coords[-1]]
                b_ends = [b_coords[0], b_coords[-1]]
                best = min(_haversine_m(x, y) for x in a_ends for y in b_ends)
                if best <= 150.0:
                    case, expected = "contiguous", 1
                else:
                    case, expected = "distant", 2

    ok = True
    if expected is not None and len(out) != expected:
        ok = False

    emit("WATER.MERGE", req=["REQ-0002"], detail={
        "input_n": len(features),
        "output_n": len(out),
        "case": case,
        "ok": ok,
    })


def prove_detect_loop(args, result):
    present = result is not None
    ratio = _f((result or {}).get("ratio")) if present else None
    gap = _f((result or {}).get("gap_m")) if present else None
    along = _f((result or {}).get("along_m")) if present else None
    ratio_ok = True
    if present:
        if ratio is None or ratio < 1.5 - 1e-9:
            ratio_ok = False
        elif gap is not None and along is not None and gap > 0.0:
            # В результате along_m и gap_m округлены до 0.1 м, а ratio — до 0.01.
            # Проверяем, что ratio попадает в интервал, допускаемый таким округлением.
            half = 0.05
            low_gap = gap + half
            high_gap = max(gap - half, 1e-6)
            lo = max(0.0, (along - half) / low_gap)
            hi = (along + half) / high_gap
            if ratio < lo - 0.05 or ratio > hi + 0.05:
                ratio_ok = False
        else:
            ratio_ok = False

    emit("LOOP.DETECT", req=["REQ-0003"], detail={
        "present": present,
        "ratio": ratio,
        "gap_m": gap,
        "along_m": along,
        "ratio_ok": ratio_ok,
    })


def prove_site_between_branches(args, result):
    result = result or {}
    between = _bool(result.get("between_branches"))
    pair = result.get("pair_deg")
    pair_present = isinstance(pair, (list, tuple)) and len(pair) == 2
    pair_ok = (between and pair_present) or ((not between) and pair is None)
    emit("BRANCHES.CHECK", req=["REQ-0007"], detail={
        "between_branches": between,
        "pair_present": pair_present,
        "pair_ok": pair_ok,
    })


def prove_find_confluences(args, result):
    result = result or {}
    radius = _arg(args, "radius_m", 8000.0, 3)
    max_per = _arg(args, "max_per_line", 5, 5)
    radius = _f(radius)
    if radius is None:
        radius = 8000.0
    try:
        max_per = int(max_per)
    except (TypeError, ValueError):
        max_per = 5

    bad = False
    total = 0
    max_len = 0
    for items in result.values():
        items = list(items or [])
        total += len(items)
        max_len = max(max_len, len(items))
        if len(items) > max_per:
            bad = True
        distances = []
        for item in items:
            dist = _f((item or {}).get("dist_m"))
            distances.append(dist)
            if dist is None or dist < 0.0 or dist > radius + 0.2:
                bad = True
        if any(a is None for a in distances):
            bad = True
        else:
            if any(distances[i] > distances[i + 1] + 1e-9 for i in range(len(distances) - 1)):
                bad = True

    emit("CONFLUENCE.CHECK", req=["REQ-0006"], detail={
        "total": total,
        "max_len": max_len,
        "bad": bad,
    })


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    capped_sides = int(result.get("capped_sides") or 0)
    width_capped = _bool(result.get("width_capped"))
    closure = _f(result.get("closure_index"))
    enclosure = _f(result.get("enclosure"))
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")

    flat_bad = capped_sides >= 2 and not (closure is None and reason == "flat_valley")
    cap_flag_bad = width_capped != (capped_sides > 0)

    relation_bad = False
    if closure is not None:
        if enclosure is None:
            relation_bad = True
        else:
            expected_closure = enclosure / (1.0 + enclosure)
            if abs(closure - expected_closure) > 0.005:
                relation_bad = True

    conf_bad = confidence not in {"low", "medium", "high"}
    if capped_sides > 0 and confidence != "low":
        conf_bad = True
    if enclosure is not None:
        if enclosure < 0.045 and confidence != "low":
            conf_bad = True
        if enclosure >= 0.21 and confidence != "high":
            conf_bad = True

    emit("WATER.MOUTH", req=["REQ-0005"], detail={
        "capped_sides": capped_sides,
        "width_capped": width_capped,
        "closure_index": closure,
        "closure_is_null": closure is None,
        "closure_reason": reason,
        "enclosure": enclosure,
        "closure_confidence": confidence,
        "flat_bad": flat_bad,
        "cap_flag_bad": cap_flag_bad,
        "relation_bad": relation_bad,
        "conf_bad": conf_bad,
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    feature = _arg(args, "feature", None, 0)
    if feature is None:
        return
    tags = getattr(feature, "tags", {}) or {}
    hidden = bool(getattr(feature, "hidden", False)) or _expected_hidden(tags)
    input_kind = getattr(feature, "kind", None)
    expected_kind = "culvert" if hidden else input_kind
    result_kind = getattr(result, "kind", None)
    kind_correct = result_kind == expected_kind

    loop = getattr(result, "loop", None)
    loop_present = loop is not None
    loop_ratio = _f((loop or {}).get("ratio")) if loop_present else None
    loop_inside = (loop or {}).get("site_inside") if loop_present else None
    loop_valid = True
    if loop_present:
        if loop_ratio is None or loop_ratio < 3.0 - 1e-9:
            loop_valid = False
        if loop_inside is not True:
            loop_valid = False
    bend_kind = getattr(result, "bend_kind", None)
    if bend_kind == "loop" and not loop_present:
        loop_valid = False

    flow_chosen = getattr(result, "flow_chosen", None)
    flow_rule = getattr(result, "flow_rule", None)
    flow_confidence = getattr(result, "flow_confidence", None)
    flow_rule_ok = True
    if flow_chosen is not None and flow_rule is None:
        flow_rule_ok = False
    if flow_rule == 0 and flow_chosen is not None:
        flow_rule_ok = False
    if flow_rule is not None and flow_rule not in {0, 1, 2, 3, 4, 5}:
        flow_rule_ok = False
    if flow_confidence not in {"low", "medium", "high"}:
        flow_rule_ok = False

    emit("WATER.FEATURE", req=["REQ-0004"], detail={
        "hidden": hidden,
        "input_kind": input_kind,
        "result_kind": result_kind,
        "kind_correct": kind_correct,
        "loop_present": loop_present,
        "loop_ratio": loop_ratio,
        "loop_inside": loop_inside,
        "loop_valid": loop_valid,
        "bend_kind": bend_kind,
        "flow_chosen": flow_chosen,
        "flow_rule": flow_rule,
        "flow_confidence": flow_confidence,
        "flow_rule_ok": flow_rule_ok,
    })


_ALLOWED_CODES = {f"I-{i:02d}" for i in range(1, 13)}


def prove_validate(args, result):
    pack = _arg(args, "pack", None, 0)
    violations = list(result or [])
    codes = []
    unknown_code = False
    bad_shape = False
    for item in violations:
        if not isinstance(item, dict):
            bad_shape = True
            continue
        for key in ("code", "path", "message"):
            if key not in item:
                bad_shape = True
        code = str(item.get("code"))
        codes.append(code)
        if code not in _ALLOWED_CODES:
            unknown_code = True

    has = {f"has_i{i:02d}": False for i in range(1, 13)}
    for code in codes:
        for i in range(1, 13):
            if code == f"I-{i:02d}":
                has[f"has_i{i:02d}"] = True

    closure_pair_uncaught = False
    flow_rule_uncaught = False
    if isinstance(pack, dict):
        for water_item in pack.get("water") or []:
            if not isinstance(water_item, dict):
                continue
            mouth = water_item.get("water_mouth") or {}
            if isinstance(mouth, dict):
                needs_conf = ("closure_index" in mouth) or ("enclosure" in mouth)
                has_conf = "closure_confidence" in mouth
                if needs_conf and not has_conf and "I-10" not in codes:
                    closure_pair_uncaught = True
            if water_item.get("flow_chosen") and water_item.get("flow_rule") is None and "I-08" not in codes:
                flow_rule_uncaught = True

    detail = {
        "n_codes": len(violations),
        "unknown_code": unknown_code,
        "bad_shape": bad_shape,
        "closure_pair_uncaught": closure_pair_uncaught,
        "flow_rule_uncaught": flow_rule_uncaught,
    }
    detail.update(has)
    emit("VALIDATE.DONE", req=["REQ-0008"], detail=detail)


def prove_apply_to_pack(args, result):
    violations = _arg(args, "violations", [], 1)
    violations = list(violations or [])
    expected_valid = len(violations) == 0
    result = result or {}
    quality = result.get("quality") or {}
    actual_valid = quality.get("valid")
    stored = quality.get("violations")
    bad = (actual_valid != expected_valid) or (stored != violations)
    emit("VALIDATION.APPLY", req=["REQ-0009"], detail={
        "expected_valid": expected_valid,
        "valid": actual_valid,
        "n_violations": len(violations),
        "bad": bad,
    })


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:apply_to_pack": prove_apply_to_pack,
}
