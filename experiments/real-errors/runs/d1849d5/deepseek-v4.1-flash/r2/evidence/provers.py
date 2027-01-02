from __future__ import annotations

from probe import emit

_POLY_BASE: dict[str, int] = {}


def _as_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump()
        except Exception:
            pass
    if hasattr(obj, "dict"):
        try:
            return obj.dict()
        except Exception:
            pass
    try:
        return vars(obj)
    except Exception:
        return {}


def _pack_from_args(args):
    if isinstance(args, dict):
        pack = args.get("pack")
        if isinstance(pack, dict):
            return pack
        for value in args.values():
            if isinstance(value, dict) and "query" in value:
                return value
    return {}


def prove_validate(args, result):
    pack = _pack_from_args(args)
    query = pack.get("query") or {}
    case = query.get("input")
    violations = result if isinstance(result, list) else []
    codes = {
        v.get("code")
        for v in violations
        if isinstance(v, dict) and v.get("code") is not None
    }
    detail = {
        "case": case,
        "valid": len(violations) == 0,
        "n_violations": len(violations),
    }
    for number in range(1, 13):
        key = f"I-{number:02d}"
        detail[f"has_I{number:02d}"] = key in codes
    emit(
        "VALIDATE.DONE",
        req=[
            "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005",
            "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010",
            "REQ-0011", "REQ-0012", "REQ-0013",
        ],
        detail=detail,
    )


def prove_apply(args, result):
    pack = _pack_from_args(args)
    if not pack and isinstance(result, dict):
        pack = result
    query = pack.get("query") or {}
    quality = {}
    if isinstance(result, dict):
        quality = result.get("quality") or {}
    violations = quality.get("violations") or []
    emit(
        "APPLY.DONE",
        req=["REQ-0001"],
        detail={
            "case": query.get("input"),
            "valid": quality.get("valid"),
            "has_violations": bool(violations),
            "n_violations": len(violations),
        },
    )


def prove_to_objects(args, result):
    objects = result if isinstance(result, (list, tuple)) else []
    for obj in objects:
        data = _as_dict(obj)
        oid = data.get("id")
        mouth = data.get("water_mouth")
        mouth_data = _as_dict(mouth) if mouth is not None else {}
        emit(
            "WATER_PACK.OBJECT",
            req=["REQ-0014", "REQ-0015"],
            detail={
                "case_id": oid,
                "kind": data.get("kind"),
                "flow_chosen": data.get("flow_chosen"),
                "flow_rule": data.get("flow_rule"),
                "flow_confidence": data.get("flow_confidence"),
                "dem_slope_snr": data.get("dem_slope_snr"),
                "has_water_mouth": bool(mouth_data),
                "mouth_width_capped": mouth_data.get("width_capped"),
                "mouth_capped_sides": mouth_data.get("capped_sides"),
                "mouth_closure_reason": mouth_data.get("closure_reason"),
                "mouth_enclosure": mouth_data.get("enclosure"),
                "mouth_closure_confidence": mouth_data.get("closure_confidence"),
            },
        )


def prove_water_mask(args, result):
    features = args.get("features") if isinstance(args, dict) else None
    tag = None
    if features:
        first = features[0]
        if isinstance(first, dict):
            tag = first.get("tag")
        else:
            tag = getattr(first, "tag", None)
    radius = args.get("radius_px", 1) if isinstance(args, dict) else 1
    try:
        radius = int(radius)
    except Exception:
        radius = 1
    try:
        count = int(result.sum())
    except Exception:
        count = 0

    delta = None
    if tag == "poly" and radius == 0:
        _POLY_BASE["poly"] = count
    elif tag == "poly" and "poly" in _POLY_BASE:
        delta = count - _POLY_BASE["poly"]

    emit(
        "WATER_MASK.DONE",
        req=["REQ-0016"],
        detail={
            "tag": tag,
            "radius_px": radius,
            "count": count,
            "poly_delta": delta,
        },
    )


def prove_sector_share(args, result):
    data = result if isinstance(result, dict) else {}
    emit(
        "SECTOR_SHARE.DONE",
        req=["REQ-0017"],
        detail={
            "count": len(data),
            "zi": data.get("子"),
            "wu": data.get("午"),
            "sum_rounded": round(sum(data.values()), 3) if data else 0.0,
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:water_mask": prove_water_mask,
    "geosite.water_pack:sector_water_share": prove_sector_share,
}
