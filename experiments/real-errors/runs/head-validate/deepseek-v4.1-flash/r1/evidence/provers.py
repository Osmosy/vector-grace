from probe import emit

_VALIDATE_REQS = [
    "REQ-0001",
    "REQ-0002",
    "REQ-0005",
    "REQ-0006",
    "REQ-0007",
    "REQ-0008",
    "REQ-0011",
]
_CAL_REQS = ["REQ-0012"]
_REASON_CODES = {
    "axis_line",
    "bridge",
    "dock_lock",
    "tidal_flat",
    "stale_osm",
    "shadow",
    "sea_in_ring",
}


def _flatten(obj):
    if isinstance(obj, dict):
        for value in obj.values():
            yield from _flatten(value)
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            yield from _flatten(value)
    else:
        yield obj


def _find_pack(obj):
    if isinstance(obj, dict):
        if "query" in obj and (
            "sectors" in obj or "water" in obj or "quality" in obj or "schema" in obj
        ):
            return obj
        if "sectors" in obj and "algo" in obj:
            return obj
        for value in obj.values():
            found = _find_pack(value)
            if found is not None:
                return found
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            found = _find_pack(value)
            if found is not None:
                return found
    return None


def _marker(pack):
    if isinstance(pack, dict):
        query = pack.get("query")
        if isinstance(query, dict) and query.get("input") is not None:
            return str(query.get("input"))
    return ""


def _numbers(args):
    nums = []
    if isinstance(args, dict):
        positional_key = None
        for key in ("args", "positional", "pos_args", "argv"):
            if key in args and isinstance(args[key], (list, tuple)):
                positional_key = key
                break
        if positional_key is not None:
            for value in _flatten(args[positional_key]):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    nums.append(value)
            for key, value in args.items():
                if key == positional_key:
                    continue
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    nums.append(value)
                else:
                    for nested in _flatten(value):
                        if isinstance(nested, (int, float)) and not isinstance(nested, bool):
                            nums.append(nested)
            return nums
        for value in args.values():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                nums.append(value)
        if len(nums) >= 2:
            return nums
        for value in _flatten(args):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if not nums or value != nums[0]:
                    nums.append(value)
        return nums
    for value in _flatten(args):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            nums.append(value)
    return nums


def _first_scalar(args):
    for value in _flatten(args):
        if not isinstance(value, (dict, list, tuple)):
            return value
    return None


def _strings(args):
    return [value for value in _flatten(args) if isinstance(value, str)]


def _first_string(args):
    values = _strings(args)
    return values[0] if values else None


def _simple_result(value):
    if isinstance(value, str) or value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    return str(value)


def prove_validate(args, result):
    pack = _find_pack(args) or {}
    codes = []
    if isinstance(result, (list, tuple)):
        for item in result:
            if isinstance(item, dict) and item.get("code") is not None:
                codes.append(str(item.get("code")))
    detail = {
        "marker": _marker(pack),
        "count": len(codes),
        "codes": ",".join(codes),
        "i10_count": codes.count("I-10"),
        "i14_count": codes.count("I-14"),
        "i15_count": codes.count("I-15"),
    }
    for suffix in (
        "01",
        "02",
        "03",
        "04",
        "05",
        "06",
        "07",
        "08",
        "09",
        "10",
        "11",
        "12",
        "14",
        "15",
    ):
        detail["has_i" + suffix] = ("I-" + suffix) in codes
    emit("VALIDATE.DONE", req=list(_VALIDATE_REQS), detail=detail)


def prove_warnings(args, result):
    pack = _find_pack(args) or {}
    items = list(result) if isinstance(result, (list, tuple)) else []
    joined = " | ".join(str(item) for item in items)
    emit(
        "VALIDATE.WARNINGS",
        req=["REQ-0003"],
        detail={
            "marker": _marker(pack),
            "count": len(items),
            "has_korotkiy": "короткий кусок" in joined,
            "has_petlya": "петля" in joined,
            "has_tangent": "касательная" in joined,
        },
    )


def prove_apply(args, result):
    pack = result if isinstance(result, dict) else None
    if pack is None:
        pack = _find_pack(args) or {}
    quality = pack.get("quality") or {}
    warnings_list = quality.get("warnings") or []
    violations_list = quality.get("violations") or []
    joined = " | ".join(str(item) for item in warnings_list) if isinstance(
        warnings_list, (list, tuple)
    ) else str(warnings_list)
    emit(
        "VALIDATE.APPLY",
        req=["REQ-0004"],
        detail={
            "marker": _marker(pack),
            "valid": quality.get("valid"),
            "violation_count": len(violations_list)
            if isinstance(violations_list, (list, tuple))
            else 0,
            "warnings_count": len(warnings_list)
            if isinstance(warnings_list, (list, tuple))
            else 0,
            "warn_short": "короткий кусок" in joined,
        },
    )


def prove_reason_for(args, result):
    nums = _numbers(args)
    a = nums[0] if len(nums) > 0 else None
    b = nums[1] if len(nums) > 1 else None
    known = result is None or (
        isinstance(result, str) and result in _REASON_CODES
    )
    emit(
        "CAL.REASON",
        req=list(_CAL_REQS),
        detail={
            "a": a,
            "b": b,
            "result": _simple_result(result),
            "result_is_none": result is None,
            "result_known": bool(known),
        },
    )


def prove_confidence_for(args, result):
    nums = _numbers(args)
    a = nums[0] if len(nums) > 0 else None
    b = nums[1] if len(nums) > 1 else None
    emit(
        "CAL.CONFIDENCE",
        req=list(_CAL_REQS),
        detail={
            "a": a,
            "b": b,
            "result": _simple_result(result),
            "reason": _first_string(args),
        },
    )


def prove_choose(args, result):
    nums = _numbers(args)
    a = nums[0] if len(nums) > 0 else None
    b = nums[1] if len(nums) > 1 else None
    emit(
        "CAL.CHOOSE",
        req=list(_CAL_REQS),
        detail={
            "a": a,
            "b": b,
            "result": _simple_result(result),
            "reason": _first_string(args),
        },
    )


def prove_explain(args, result):
    arg = _first_scalar(args)
    emit(
        "CAL.EXPLAIN",
        req=list(_CAL_REQS),
        detail={
            "arg": _simple_result(arg),
            "arg_none": arg is None,
            "result": _simple_result(result),
            "result_is_none": result is None,
            "result_exists": result is not None,
        },
    )


def prove_file_block(args, result):
    block = result if isinstance(result, dict) else {}
    kind_value = block.get("kind")
    source = block.get("source")
    if source is None:
        strings = _strings(args)
        candidates = [item for item in strings if item != kind_value]
        source = candidates[0] if candidates else (strings[0] if strings else None)
    emit(
        "DEM.FILE_BLOCK",
        req=["REQ-0009"],
        detail={
            "source": str(source) if source is not None else "",
            "kind": block.get("kind"),
            "resolution_m": block.get("resolution_m"),
            "vertical_datum": block.get("vertical_datum"),
            "license": block.get("license"),
        },
    )


def prove_relief_confidence(args, result):
    values = list(_flatten(args))
    kind = None
    non_strings = []
    for value in values:
        if isinstance(value, str) and kind is None:
            kind = value
        elif not isinstance(value, str):
            non_strings.append(value)
    found_built = bool(non_strings)
    built_value = non_strings[0] if non_strings else None
    built = (
        built_value
        if isinstance(built_value, (int, float)) and not isinstance(built_value, bool)
        else None
    )
    emit(
        "DEM.CONFIDENCE",
        req=["REQ-0010"],
        detail={
            "kind": kind,
            "built": built,
            "built_none": found_built and built_value is None,
            "result": _simple_result(result),
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:explain": prove_explain,
    "geosite.dem:file_block": prove_file_block,
    "geosite.dem:relief_confidence": prove_relief_confidence,
}
