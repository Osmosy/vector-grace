"""Проверки обещаний модулей geosite по готовым ответам вызовов."""

from __future__ import annotations

import json
from pathlib import Path

from probe import emit


def _arg(args, key, default=None):
    if isinstance(args, dict):
        return args.get(key, default)
    return default


def _item_get(item, key, default=None):
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def prove_sea_detect(args, result):
    if not isinstance(result, dict):
        return

    water = _arg(args, "water") or []
    coast_m = _arg(args, "coast_m")
    coast_wide_m = _arg(args, "coast_wide_m")
    wc_share = _arg(args, "wc_share")
    gsw_share = _arg(args, "gsw_share")

    has_bay_item = any(_item_get(w, "kind") == "sea" for w in water)
    has_tidal_item = any(_item_get(w, "tidal") is True for w in water)
    no_sat = wc_share is None and gsw_share is None

    evidence = result.get("evidence") or []
    kinds = {e.get("kind") for e in evidence if isinstance(e, dict)}

    coast_in_ring_case = (
        _is_number(coast_m)
        and coast_m <= 8000.0
        and coast_wide_m is None
        and not water
        and no_sat
    )
    coast_in_ring_ok = bool(
        coast_in_ring_case
        and result.get("present") is True
        and result.get("kind") == "ocean"
        and result.get("confidence") == "high"
        and result.get("deprecated_sea_in_ring") is True
        and "coastline" in kinds
        and "coastline_wide" not in kinds
    )

    wide_alone_case = (
        _is_number(coast_m)
        and coast_m > 8000.0
        and _is_number(coast_wide_m)
        and coast_wide_m <= 15000.0
        and not water
        and no_sat
    )
    wide_alone_ok = bool(
        wide_alone_case
        and result.get("present") is True
        and result.get("confidence") == "medium"
        and result.get("kind") == "ocean"
        and result.get("deprecated_sea_in_ring") is False
        and "coastline_wide" in kinds
    )

    sat_conflict_case = (
        coast_m is None
        and coast_wide_m is None
        and not water
        and wc_share is None
        and _is_number(gsw_share)
        and gsw_share >= 0.30
    )
    sat_conflict_ok = bool(
        sat_conflict_case
        and result.get("present") is None
        and result.get("confidence") == "low"
        and "satellite" in kinds
    )

    # Берег в расширенном круге должен работать как «берег в 15 км» и для
    # подтверждения залива, и для приливного признака.
    wide_bay_case = (
        coast_m is None
        and _is_number(coast_wide_m)
        and abs(float(coast_wide_m) - 12000.0) < 1e-6
        and has_bay_item
        and not has_tidal_item
        and no_sat
    )
    wide_bay_ok = bool(
        wide_bay_case
        and result.get("present") is True
        and result.get("kind") == "bay"
        and "polygon" in kinds
        and "coastline_wide" in kinds
    )

    wide_tidal_case = (
        coast_m is None
        and _is_number(coast_wide_m)
        and abs(float(coast_wide_m) - 12000.0) < 1e-6
        and has_tidal_item
        and not has_bay_item
        and no_sat
    )
    wide_tidal_ok = bool(
        wide_tidal_case
        and result.get("present") is True
        and "tidal" in kinds
        and "coastline_wide" in kinds
    )

    emit(
        "SEA.DETECT",
        req=["REQ-0001"],
        detail={
            "coast_in_ring_case": coast_in_ring_case,
            "coast_in_ring_ok": coast_in_ring_ok,
            "wide_alone_case": wide_alone_case,
            "wide_alone_ok": wide_alone_ok,
            "sat_conflict_case": sat_conflict_case,
            "sat_conflict_ok": sat_conflict_ok,
            "wide_bay_case": wide_bay_case,
            "wide_bay_ok": wide_bay_ok,
            "wide_tidal_case": wide_tidal_case,
            "wide_tidal_ok": wide_tidal_ok,
            "present": result.get("present"),
            "kind": result.get("kind"),
            "confidence": result.get("confidence"),
            "evidence_kinds": sorted(str(k) for k in kinds),
        },
    )


def prove_conflict_warning(args, result):
    sea = _arg(args, "sea") or {}
    present_is_none = isinstance(sea, dict) and sea.get("present") is None
    warning_has_conflict = isinstance(result, str) and result.startswith("sea_conflict")
    warning_is_none = result is None
    emit(
        "SEA.CONFLICT",
        req=["REQ-0001"],
        detail={
            "present_is_none": present_is_none,
            "warning_has_conflict": warning_has_conflict,
            "warning_is_none": warning_is_none,
        },
    )


def prove_prune(args, result):
    value = _arg(args, "value")
    if not isinstance(value, dict) or value.get("_probe_prune_sea") is not True:
        return
    out = result if isinstance(result, dict) else {}
    sea = out.get("sea") if isinstance(out.get("sea"), dict) else {}
    present_key_present = "present" in sea
    present_value_none = present_key_present and sea.get("present") is None
    emit(
        "PACK.PRUNE",
        req=["REQ-0003"],
        detail={
            "present_key_present": present_key_present,
            "present_value_none": present_value_none,
        },
    )


def prove_trim_water(args, result):
    objects = _arg(args, "objects") or []
    if len(objects) != 1:
        return
    item = objects[0]
    nearest = getattr(item, "nearest_m", None)
    if not _is_number(nearest):
        return
    kept = bool(result)
    emit(
        "PACK.TRIM.ONE",
        req=["REQ-0004"],
        detail={
            "kind": getattr(item, "kind", None),
            "nearest_m": float(nearest),
            "kept": kept,
        },
    )


def prove_model_facing(args, result):
    measured = _arg(args, "measured") or {}
    sectors = measured.get("sectors") if isinstance(measured, dict) else None
    sectors = sectors or []

    seen = []
    for sector in sectors:
        if not isinstance(sector, dict):
            continue
        rings = sector.get("rings") or []
        if len(rings) < 3 or not isinstance(rings[2], dict):
            continue
        value = rings[2].get("max_rel_elev_m")
        if _is_number(value):
            seen.append((sector.get("mountain"), value))

    if isinstance(result, (tuple, list)) and result:
        facing = result[0]
        why = result[1] if len(result) > 1 else None
    else:
        facing = None
        why = None

    has_best = bool(seen)
    expected = None
    opposite_ok = False
    if has_best:
        best_name, _ = max(seen, key=lambda pair: pair[1])
        try:
            from geosite import geo

            idx = geo.MOUNTAINS.index(best_name)
            expected = (idx * 15.0 + 180.0) % 360.0
            if _is_number(facing):
                diff = abs(((float(facing) - expected + 180.0) % 360.0) - 180.0)
                opposite_ok = diff < 1e-6
        except Exception:
            opposite_ok = False

    emit(
        "CLI.MODEL_FACING",
        req=["REQ-0006"],
        detail={
            "has_best": has_best,
            "is_null": facing is None,
            "facing": facing if _is_number(facing) else None,
            "expected": expected,
            "opposite_ok": opposite_ok,
            "why": str(why) if why is not None else None,
        },
    )


def prove_build_pack(args, result):
    out_dir = _arg(args, "out_dir")
    if out_dir is None:
        return
    pack_path = Path(out_dir) / "site_pack.json"
    if not pack_path.exists():
        return
    try:
        payload = json.loads(pack_path.read_text(encoding="utf-8"))
    except Exception:
        return

    algo = payload.get("algo") or {}
    sea_version = None
    try:
        from geosite import sea as sea_mod

        sea_version = sea_mod.ALGO_VERSION
    except Exception:
        pass

    measured = _arg(args, "measured") or {}
    dtm_info = measured.get("dtm_info") if isinstance(measured, dict) else None
    scope = dtm_info.get("scope") if isinstance(dtm_info, dict) else None

    vein = payload.get("dragon_vein") if isinstance(payload.get("dragon_vein"), dict) else {}
    vein_length = vein.get("length_km")
    vein_layer = vein.get("dem_layer")

    emit(
        "PACK.BUILD",
        req=["REQ-0002", "REQ-0005"],
        detail={
            "schema": payload.get("schema"),
            "has_algo_sea": "sea" in algo,
            "algo_sea_matches": "sea" in algo and sea_version is not None
            and algo.get("sea") == sea_version,
            "scope": scope,
            "near_scope": scope == "near_ring",
            "vein_length_km": float(vein_length) if _is_number(vein_length) else None,
            "vein_dem_layer": vein_layer,
        },
    )


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.cli:_model_facing": prove_model_facing,
}
