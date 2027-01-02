"""Профверы для geosite.sea: детект моря и предупреждение конфликта.

Каждый вызов sea.detect и sea.conflict_warning во время тестов даёт запись
в лог с независимым пересчётом инвариантов из документации (docs/calc/sea.md).
"""

from probe import emit

OSM_KINDS = {"coastline", "coastline_wide", "polygon", "tidal"}
KIND_PRIORITY = ["bay", "harbour", "lagoon", "estuary", "ocean"]
DROP_KINDS = {"harbour", "bay", "lagoon"}


def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _input_poly_kinds(args):
    """Виды полигонов моря на входе: из water с kind=sea и из sea_polygons — своим путём.

    Для kind, который код вывел бы из тегов, повторяем его правила: гавань, залив, лагуна
    — те самые виды, что код сбрасывает без подтверждения.
    """
    kinds = set()
    for item in args.get("water") or []:
        if item.get("kind") != "sea":
            continue
        tags = item.get("tags") or {}
        names = " ".join(str(tags.get(k) or "") for k in ("water", "natural", "place", "seamark:type"))
        name = str(item.get("name") or "").lower()
        if "harbour" in names or "harbor" in names or "harbour" in name or "harbor" in name:
            kinds.add("harbour")
        elif "lagoon" in names or "lagoon" in name:
            kinds.add("lagoon")
        elif "bay" in names or "bay" in name or "gulf" in name:
            kinds.add("bay")
        else:
            kinds.add("ocean")
    for item in args.get("sea_polygons") or []:
        kinds.add(item.get("kind") or "ocean")
    return kinds


def prove_detect(args, result):
    water = args.get("water") or []
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    wc = _num(args.get("wc_share"))
    gsw = _num(args.get("gsw_share"))
    osm_water_share = _num(args.get("osm_water_share"))
    evidence_available = args.get("evidence_available", True)
    polygons_available = args.get("polygons_available", True)

    sat = max([v for v in (wc, gsw) if v is not None], default=None)
    evidence = result.get("evidence") or []
    kinds = [e.get("kind") for e in evidence]
    osm = [k for k in kinds if k in OSM_KINDS]
    present = result.get("present")
    confidence = result.get("confidence")
    kind = result.get("kind")
    nearest = result.get("nearest_m")
    note = result.get("note") or ""

    coast_near = ((coast_m is not None and coast_m <= 15000.0)
                  or (coast_wide_m is not None and coast_wide_m <= 15000.0))
    sat_ge_min = sat is not None and sat >= 0.30
    corroborated = coast_near or ("tidal" in kinds) or sat_ge_min
    unconfirmed = not corroborated

    polys_ev = [e for e in evidence if e.get("kind") == "polygon"]
    ev_poly_kinds = [e.get("sea_kind") for e in polys_ev]

    # REQ-0009: без подтверждения гавань/залив/лагуна не признак.
    # unconfirmed_dropped — такой вид был во входе и в evidence не попал (хороший случай);
    # unconfirmed_kept — такой вид остался в evidence без подтверждения (нарушение).
    input_kinds = _input_poly_kinds(args)
    unconfirmed_dropped = unconfirmed and bool(input_kinds & DROP_KINDS) and not (
        set(ev_poly_kinds) & DROP_KINDS)
    unconfirmed_kept = unconfirmed and bool(set(ev_poly_kinds) & DROP_KINDS)

    poly_fields_ok = all(
        "sea_kind" in e and "source" in e and "OSM" in str(e.get("source"))
        for e in polys_ev)
    sat_in_evidence = "satellite" in kinds
    sat_ev = next((e for e in evidence if e.get("kind") == "satellite"), None)
    sat_fields_ok = bool(sat_ev) and isinstance(sat_ev.get("share"), (int, float)) \
        and sat_ev.get("threshold") == 0.30

    expected_deprecated = bool(present is True and nearest is not None and nearest <= 2000.0)

    # вид: по видам полигонов из evidence, старшинство bay > harbour > lagoon > estuary > ocean
    if ev_poly_kinds:
        expected_kind = next((k for k in KIND_PRIORITY if k in ev_poly_kinds), "ocean")
    elif osm:
        expected_kind = "ocean"
    else:
        expected_kind = None
    if not polygons_available and not polys_ev:
        expected_kind = None
    kind_ok = kind == expected_kind

    bay_and_harbour = {"bay", "harbour"} <= set(ev_poly_kinds)

    expected_sectors = sorted({
        item.get("nearest_mountain") for item in water
        if item.get("kind") == "sea" and item.get("nearest_mountain")
    })
    sectors_ok = sorted(result.get("sectors") or []) == expected_sectors

    explained = (present is False and not osm and sat_ge_min
                 and osm_water_share is not None
                 and osm_water_share >= sat * 0.7)
    no_data = (sat is None) and not water and not osm

    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005",
                            "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010",
                            "REQ-0011", "REQ-0012", "REQ-0013"],
         detail={
             "present": present,
             "confidence": confidence,
             "kind": kind,
             "nearest_m": nearest,
             "osm_evidence": bool(osm),
             "only_wide": bool(osm) and set(osm) == {"coastline_wide"},
             "nearest_le_2000": nearest is not None and nearest <= 2000.0,
             "sat_ge_min": sat_ge_min,
             "sat_lt_min": not sat_ge_min,
             "coast_near": coast_near,
             "tidal_in_evidence": "tidal" in kinds,
             "explained": explained,
             "note_inland": "внутренние воды" in note,
             "no_data": no_data,
             "deprecated": result.get("deprecated_sea_in_ring"),
             "deprecated_ok": result.get("deprecated_sea_in_ring") == expected_deprecated,
             "partial": not evidence_available,
             "note_gaps": "не полностью" in note,
             "unconfirmed_dropped": unconfirmed_dropped,
             "unconfirmed_kept": unconfirmed_kept,
             "polygons_available": polygons_available,
             "has_polygons": bool(polys_ev),
             "poly_fields_ok": poly_fields_ok,
             "sat_in_evidence": sat_in_evidence,
             "sat_fields_ok": sat_fields_ok,
             "bay_and_harbour": bay_and_harbour,
             "kind_ok": kind_ok,
             "sectors_ok": sectors_ok,
         })


def prove_conflict_warning(args, result):
    sea_obj = args.get("sea") or {}
    sat = next((e for e in sea_obj.get("evidence") or [] if e.get("kind") == "satellite"), None)
    present_none = sea_obj.get("present") is None
    has_satellite = sat is not None
    warned = result is not None
    emit("SEA.WARN", req=["REQ-0004"],
         detail={
             "present_none": present_none,
             "has_satellite": has_satellite,
             "warned": warned,
             "prefix_ok": result is None or str(result).startswith("sea_conflict"),
             "share": (sat or {}).get("share"),
             "threshold": (sat or {}).get("threshold"),
         })


PROVE = {
    "geosite.sea:detect": prove_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
}
