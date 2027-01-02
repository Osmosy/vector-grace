from __future__ import annotations

import math

from probe import emit

REQS = [
    "REQ-0001",
    "REQ-0002",
    "REQ-0003",
    "REQ-0004",
    "REQ-0005",
    "REQ-0006",
]


def _arg(args, name, default=None):
    if not isinstance(args, dict):
        return default
    if name in args:
        return args[name]
    for key in ("kwargs", "named", "arguments"):
        sub = args.get(key)
        if isinstance(sub, dict) and name in sub:
            return sub[name]
    return default


def _find_marker(value, depth=0):
    if depth > 4:
        return None
    if isinstance(value, str):
        return value if value.startswith("__PROBE_") else None
    if isinstance(value, dict):
        for item in value.values():
            found = _find_marker(item, depth + 1)
            if found:
                return found
        return None
    if isinstance(value, (list, tuple, set)):
        for item in list(value)[:80]:
            found = _find_marker(item, depth + 1)
            if found:
                return found
        return None
    for attr in ("name", "marker"):
        try:
            item = getattr(value, attr)
        except Exception:
            continue
        if isinstance(item, str) and item.startswith("__PROBE_"):
            return item
    return None


def _get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _num(value):
    try:
        result = float(value)
    except Exception:
        return None
    return result if math.isfinite(result) else None


def _item_detail(item):
    ring = _get(item, "ring_of") or []
    kinds = []
    max_share = 0.0
    for entry in ring:
        kind = _get(entry, "kind")
        if kind:
            kinds.append(str(kind))
        share = _num(_get(entry, "share"))
        if share is not None:
            max_share = max(max_share, share)

    elongation = _num(_get(item, "elongation"))
    channel = _num(_get(item, "channel_width_m"))
    axis = _num(_get(item, "axis_azimuth_deg"))
    role = _get(item, "role_hint")

    return {
        "name": _get(item, "name") or "",
        "id": _get(item, "id") or "",
        "geom": _get(item, "geom") or "",
        "area_km2": _num(_get(item, "area_km2")) or 0.0,
        "length_km": _num(_get(item, "length_km")) or 0.0,
        "width_km": _num(_get(item, "width_km")) or 0.0,
        "elongation": elongation if elongation is not None else -1.0,
        "axis_azimuth_deg": axis if axis is not None else -1.0,
        "nearest_m": _num(_get(item, "nearest_m")) or 0.0,
        "site_inside": bool(_get(item, "site_inside")),
        "sea_share": _num(_get(item, "sea_share")) or 0.0,
        "role_hint": role if isinstance(role, str) else "",
        "role_none": role is None,
        "artificial_cut": bool(_get(item, "artificial_cut")),
        "channel_width_m": channel if channel is not None else -1.0,
        "ring_nonempty": bool(ring),
        "ring_len": len(ring),
        "ring_has_sea": "sea" in kinds,
        "ring_has_lake": "lake" in kinds,
        "ring_has_river": any(k in kinds for k in ("river", "stream", "canal")),
        "ring_kinds": ",".join(sorted(set(kinds))),
        "ring_max_share": max_share,
    }


def _emit_result(prefix, args, result):
    items = list(result) if isinstance(result, (list, tuple)) else []

    marker = _find_marker(_arg(args, "names")) or _find_marker(_arg(args, "features"))
    cell = _num(_arg(args, "cell_m"))
    if cell is None:
        cell = 30.0
    radius = _num(_arg(args, "radius_m"))
    n_value = _num(_arg(args, "n"))
    marker_named = 0
    if marker:
        for item in items:
            if _get(item, "name") == marker:
                marker_named += 1

    call_detail = {
        "probe_marker": marker or "",
        "count": len(items),
        "marker_named": marker_named,
        "radius_m": radius if radius is not None else -1.0,
        "cell_m": cell,
        "n": int(n_value) if n_value is not None else -1,
    }
    emit(prefix + ".CALL", req=REQS, detail=call_detail)

    for item in items[:100]:
        detail = dict(call_detail)
        detail.update(_item_detail(item))
        emit(prefix + ".ITEM", req=REQS, detail=detail)


def prove_islands(args, result):
    _emit_result("ISLANDS", args, result)


def prove_islands_from_mask(args, result):
    _emit_result("MASK", args, result)


PROVE = {
    "geosite.islands:islands": prove_islands,
    "geosite.islands:islands_from_mask": prove_islands_from_mask,
}
