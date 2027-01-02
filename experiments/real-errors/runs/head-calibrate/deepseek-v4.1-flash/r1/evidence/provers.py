from probe import emit

SECTOR_TOL = 0.03
RING_TOL = 0.01
SHADOW_BUILT = 0.60
SHADOW_GAP = 0.10
BLIND_OSM = 0.005
BLIND_WC = 0.01
BLIND_RATIO = 0.25
AXIS_KM = 0.3


def _arg(args, name, pos, default=None, list_fallback=False):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos in args:
            return args[pos]
        if str(pos) in args:
            return args[str(pos)]
        if list_fallback:
            vals = list(args.values())
            if len(vals) > pos:
                return vals[pos]
        return default
    if isinstance(args, (list, tuple)) and len(args) > pos:
        return args[pos]
    return default


def _same(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return False


def prove_reason_for(args, result):
    osm = float(_arg(args, "osm", 0, 0.0, True))
    wc = float(_arg(args, "wc", 1, 0.0, True))
    linear = _arg(args, "linear_km", 2, None, False)
    tidal = bool(_arg(args, "tidal", 3, False, False))
    built = _arg(args, "built_share", 4, None, False)
    sea = bool(_arg(args, "sea", 5, False, False))

    diff = osm - wc
    within = abs(diff) <= SECTOR_TOL
    outside = not within
    linear_km = 0.0 if linear is None else float(linear)
    built_share = 0.0 if built is None else float(built)

    blind_case = outside and (not sea) and osm < BLIND_OSM and wc >= BLIND_WC
    snapshot_case = outside and (not sea) and (not blind_case) and diff < 0
    osm_more_case = outside and (not sea) and (not blind_case) and diff > 0

    expected_blind = "axis_line" if linear_km >= AXIS_KM else "stale_osm"
    expected_snapshot = (
        "shadow"
        if built_share >= SHADOW_BUILT and abs(diff) <= SHADOW_GAP
        else "stale_osm"
    )
    expected_osm_more = "tidal_flat" if tidal else "stale_osm"

    reserved = result in ("bridge", "dock_lock")
    bad_within = within and result is not None
    bad_outside_no_reason = outside and result is None
    bad_sea = outside and sea and result != "sea_in_ring"
    bad_blind = blind_case and result != expected_blind
    bad_snapshot = snapshot_case and result != expected_snapshot
    bad_osm_more = osm_more_case and result != expected_osm_more

    emit(
        "CAL.REASON",
        req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0006"],
        detail={
            "osm": osm,
            "wc": wc,
            "diff": diff,
            "within": within,
            "outside": outside,
            "sea": sea,
            "tidal": tidal,
            "linear_km": linear_km,
            "built_share": built_share,
            "reason": result,
            "blind_case": blind_case,
            "snapshot_case": snapshot_case,
            "osm_more_case": osm_more_case,
            "bad_within": bad_within,
            "bad_outside_no_reason": bad_outside_no_reason,
            "bad_sea": bad_sea,
            "bad_blind": bad_blind,
            "bad_snapshot": bad_snapshot,
            "bad_osm_more": bad_osm_more,
            "reserved": reserved,
        },
    )


def prove_confidence_for(args, result):
    osm = float(_arg(args, "osm", 0, 0.0, True))
    wc = float(_arg(args, "wc", 1, 0.0, True))
    ring_diff = float(_arg(args, "ring_diff", 2, 0.0, True))
    reason = _arg(args, "reason", 3, None, False)

    diff = abs(osm - wc)
    sea_case = reason == "sea_in_ring"
    sector_case = (not sea_case) and (diff > SECTOR_TOL or reason is not None)
    ring_case = (not sea_case) and (not sector_case) and abs(ring_diff) > RING_TOL
    ok_case = (not sea_case) and (not sector_case) and (not ring_case)

    sea_high_case = sea_case and abs(ring_diff) <= RING_TOL
    sea_medium_case = sea_case and abs(ring_diff) > RING_TOL

    bad_sector_low = sector_case and result != "low"
    bad_ring_medium = ring_case and result != "medium"
    bad_ok_high = ok_case and result != "high"
    bad_sea_high = sea_high_case and result != "high"
    bad_sea_medium = sea_medium_case and result != "medium"

    emit(
        "CAL.CONFIDENCE",
        req=["REQ-0007", "REQ-0008"],
        detail={
            "osm": osm,
            "wc": wc,
            "ring_diff": ring_diff,
            "reason": reason,
            "confidence": result,
            "sea_case": sea_case,
            "sea_high_case": sea_high_case,
            "sea_medium_case": sea_medium_case,
            "sector_case": sector_case,
            "ring_case": ring_case,
            "ok_case": ok_case,
            "bad_sector_low": bad_sector_low,
            "bad_ring_medium": bad_ring_medium,
            "bad_ok_high": bad_ok_high,
            "bad_sea_high": bad_sea_high,
            "bad_sea_medium": bad_sea_medium,
        },
    )


def prove_choose(args, result):
    osm = float(_arg(args, "osm", 0, 0.0, True))
    wc = float(_arg(args, "wc", 1, 0.0, True))
    reason = _arg(args, "reason", 2, None, False)

    blind = osm < BLIND_OSM or osm < BLIND_RATIO * wc
    wc_enough = wc >= BLIND_WC
    rounded_osm = round(osm, 4)
    rounded_wc = round(wc, 4)

    sea_case = reason == "sea_in_ring"
    axis_case = reason in ("axis_line", "stale_osm")
    none_case = reason is None
    other_case = (not sea_case) and (not axis_case) and (not none_case)

    bad_sea = sea_case and not _same(result, rounded_osm)

    replace_expected = blind and wc_enough
    axis_replace_case = axis_case and replace_expected
    axis_keep_case = axis_case and (not replace_expected)
    expected_axis = rounded_wc if replace_expected else rounded_osm
    bad_axis = axis_case and not _same(result, expected_axis)
    bad_axis_replace = axis_replace_case and bad_axis
    bad_axis_keep = axis_keep_case and bad_axis

    expected_other = rounded_osm
    bad_other = other_case and not _same(result, expected_other)

    none_blind_case = none_case and blind and wc_enough
    none_keep_case = none_case and (not (blind and wc_enough))
    bad_none_blind = none_blind_case and not _same(result, rounded_wc)
    bad_none_keep = none_keep_case and not _same(result, rounded_osm)

    emit(
        "CAL.CHOOSE",
        req=["REQ-0009", "REQ-0010", "REQ-0011"],
        detail={
            "osm": osm,
            "wc": wc,
            "reason": reason,
            "selected": result,
            "blind": blind,
            "wc_enough": wc_enough,
            "sea_case": sea_case,
            "axis_replace_case": axis_replace_case,
            "axis_keep_case": axis_keep_case,
            "other_case": other_case,
            "none_blind_case": none_blind_case,
            "none_keep_case": none_keep_case,
            "bad_sea": bad_sea,
            "bad_axis_replace": bad_axis_replace,
            "bad_axis_keep": bad_axis_keep,
            "bad_other": bad_other,
            "bad_none_blind": bad_none_blind,
            "bad_none_keep": bad_none_keep,
        },
    )


PROVE = {
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
}
