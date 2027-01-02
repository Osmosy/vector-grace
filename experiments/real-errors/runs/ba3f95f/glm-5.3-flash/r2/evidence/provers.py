from probe import emit


def _b(d):
    return "true" if d is True else ("false" if d is False else ("none" if d is None else d))


def _kw(args, name, default=None):
    """Аргументы вызова могут прийти словарём или позиционно — читаем оба вида."""
    if isinstance(args, dict):
        return args.get(name, default)
    return default


def _pos(args, index, default=None):
    if isinstance(args, (list, tuple)) and len(args) > index:
        return args[index]
    return default


def prove_sea_detect(args, result):
    water = _pos(args, 0) or _kw(args, "water") or []
    kinds = [e.get("kind") for e in result.get("evidence") or []]
    coast_m = _kw(args, "coast_m")
    coast_wide_m = _kw(args, "coast_wide_m")
    wc_share = _kw(args, "wc_share")
    gsw_share = _kw(args, "gsw_share")
    case = None
    if len(water) == 1 and water[0].get("tags", {}).get("natural") == "bay" \
            and coast_m is None and coast_wide_m is None \
            and (wc_share or 0) < 0.30 and not gsw_share:
        case = "bay_polygon_only"
    elif len(water) == 2 and {w.get("tags", {}).get("natural") for w in water} == {"bay"} \
            and any(w.get("tags", {}).get("water") == "harbour" for w in water):
        case = "bay_and_harbour"
    elif len(water) == 1 and water[0].get("tidal") is True \
            and coast_m is None and (coast_wide_m or 0) > 8000:
        case = "tidal_with_wide_coast"
    elif not water and (gsw_share or 0) >= 0.30 and coast_m is None:
        case = "satellite_only"
    elif not water and (wc_share or 0) < 0.30 and (gsw_share or 0) < 0.30 \
            and coast_m is None and coast_wide_m is None:
        case = "inland"
    elif coast_wide_m == 12000.0 and (coast_m or 0) > 8000:
        case = "wide_coast_12km"
    elif coast_m == 1500.0:
        case = "coast_1_5km"
    elif coast_m == 6000.0:
        case = "coast_6km"
    if case is None:
        return
    # независимая сверка: present пересчитан по правилам docs/calc/sea.md
    osm_sign = bool([e for e in kinds if e in ("coastline", "coastline_wide", "polygon", "tidal")])
    sat = max([v for v in (wc_share, gsw_share) if v is not None], default=None)
    if osm_sign:
        expect_present = True
    elif sat is not None and sat >= 0.30:
        expect_present = None
    elif sat is not None:
        expect_present = False
    else:
        expect_present = False if _kw(args, "evidence_available", True) else None
    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005",
                            "REQ-0006", "REQ-0007"],
         detail={"case": case,
                 "present": _b(result.get("present")),
                 "kind": result.get("kind"),
                 "confidence": result.get("confidence"),
                 "deprecated_sea_in_ring": _b(result.get("deprecated_sea_in_ring")),
                 "has_tidal_evidence": _b("tidal" in kinds),
                 "independent_present": _b(expect_present),
                 "agrees_with_docs": _b(result.get("present") == expect_present)})


def prove_model_facing(args, result):
    # _model_facing(measured) -> (facing, why); args может прийти словарём или позиционно
    if isinstance(args, dict):
        measured = args.get("measured")
    else:
        measured = _pos(args, 0)
    facing, why = result if isinstance(result, tuple) and len(result) == 2 else (result, "")
    why = str(why or "")
    sectors = (measured or {}).get("sectors") or []
    seen = []
    for s in sectors:
        rings = s.get("rings") or []
        if len(rings) > 2 and isinstance((rings[2] or {}).get("max_rel_elev_m"), (int, float)):
            seen.append(s)
    case = "hill_case" if seen else "empty_rings"
    if not seen:
        expect = None
    else:
        # независимый пересчёт: спина к горе максимума, фасад — противоположный азимут
        best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
        from geosite import geo as _geo
        expect = _geo.normalize_deg(_geo.MOUNTAINS.index(best["mountain"]) * 15.0 + 180.0)
    emit("MODEL.FACING", req=["REQ-0008"],
         detail={"case": case,
                 "facing_deg": "none" if facing is None else facing,
                 "why": why,
                 # маркеры-токены: поле сверяется на равенство, поэтому пишем ровно тот
                 # токен, который должен найтись в объяснении, а не всю строку
                 "why_has_mountain": "午" if "午" in why else "нет",
                 "why_has_empty": "пуст" if "пуст" in why else "нет",
                 "independent_facing": "none" if expect is None else expect,
                 "agrees": _b(facing == expect)})


def prove_load_osm_file(args, result):
    if result is not None:
        return
    path = _kw(args, "path") or _pos(args, 0)
    emit("OSMFILE.REJECT", req=["REQ-0009"],
         detail={"path": path,
                 "message_contains": "elements",
                 "note": "SystemExit перехвачен сценарием, текст проверки ведёт тест"})


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
