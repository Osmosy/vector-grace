"""Проберы: пишут записи в лог после вызовов функций geosite.

Каждый пробер сверяет готовый ответ функции с её входом независимым путём
(своя арифметика по докам), результат сверки кладёт в detail.checks.
Код проекта не меняется: только чтение args и result.
"""

from __future__ import annotations

from probe import emit

WIDE_KM = 15.0
NEAR_KM = 8.0
SATELLITE_MIN = 0.30
DEPRECATED_NEAR_M = 2000.0
# старшинство вида моря — из docs/calc/sea.md, а не из кода
DOC_KIND_PRIORITY = ["harbour", "lagoon", "bay", "estuary", "ocean"]


def _num(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _sat_share(args):
    candidates = [v for v in (args.get("wc_share"), args.get("gsw_share")) if v is not None]
    return max(candidates) if candidates else None


def _evidence_kinds(result):
    return [e.get("kind") for e in (result or {}).get("evidence") or []]


def prove_sea_detect(args, result):
    """Сверка sea.detect с правилами согласия из docs/calc/sea.md."""
    water = args.get("water") or []
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    osm_water_share = args.get("osm_water_share")
    evidence_available = args.get("evidence_available", True)
    sat = _sat_share(args)

    kinds = _evidence_kinds(result)
    present = result.get("present")
    confidence = result.get("confidence")
    kind = result.get("kind")
    nearest = result.get("nearest_m")
    note = result.get("note") or ""

    # независимый пересчёт: какие OSM-признаки должны были попасть в evidence
    osm_signs = []
    if coast_m is not None and coast_m <= NEAR_KM * 1000:
        osm_signs.append("coastline")
    if coast_wide_m is not None and coast_wide_m <= WIDE_KM * 1000 and (
            coast_m is None or coast_m > NEAR_KM * 1000):
        osm_signs.append("coastline_wide")
    sea_polys = [w for w in water if w.get("kind") == "sea"]
    tidal_items = [w for w in water if w.get("tidal") is True
                   and coast_m is not None and coast_m <= WIDE_KM * 1000
                   and (_num(w.get("nearest_m")) is None or _num(w.get("nearest_m")) <= NEAR_KM * 1000)]
    if sea_polys:
        osm_signs.append("polygon")
    if tidal_items:
        osm_signs.append("tidal")

    # случай (для меток в claims): по входу определяем, какой это сценарий из дока
    case = "other"
    if coast_m is not None and coast_m <= NEAR_KM * 1000 and not sea_polys and not tidal_items:
        case = "coastline_in_ring" if coast_m <= DEPRECATED_NEAR_M else "coastline_far"
    elif coast_wide_m is not None and coast_wide_m <= WIDE_KM * 1000 and (
            coast_m is None or coast_m > NEAR_KM * 1000) and not sea_polys and not tidal_items:
        case = "wide_only"
    elif len([p for p in sea_polys if (p.get("tags") or {}).get("natural") == "bay"]) >= 1 \
            and sat is not None and sat >= SATELLITE_MIN:
        has_harbour = any("harbour" in str((p.get("tags") or {}).get("water") or "")
                          or "harbour" in str((p.get("tags") or {}).get("natural") or "")
                          for p in sea_polys)
        case = "bay_and_harbour" if has_harbour else "bay_polygon_corroborated"
    elif sea_polys and not (coast_m is not None and coast_m <= WIDE_KM * 1000) \
            and not tidal_items and (sat is None or sat < SATELLITE_MIN):
        # гавань/лагуна без второго признака: портовой бассейн, не море
        case = "harbour_alone"
    elif tidal_items and coast_m is not None and coast_m <= WIDE_KM * 1000:
        case = "tidal_with_coast"
    elif any(w.get("tidal") is True for w in water) and not tidal_items:
        case = "tidal_without_coast"
    elif sat is not None and sat >= SATELLITE_MIN and not osm_signs:
        if osm_water_share is not None and osm_water_share >= sat * 0.7:
            case = "satellite_explained_inland"
        elif abs(sat - SATELLITE_MIN) < 1e-9:
            case = "satellite_at_threshold"
        else:
            case = "satellite_conflict"
    elif sat is not None and sat < SATELLITE_MIN and not osm_signs:
        case = "inland_city" if water else "satellite_below_threshold"
    if case == "other" and not osm_signs and sat is None and not water and not evidence_available:
        case = "no_evidence_unavailable"
    if case == "other" and not osm_signs and sat is None and not water and evidence_available:
        case = "inland_city"

    # --- проверки (независимый путь) ---
    checks = {}

    # п.1: любой OSM-признак -> present true
    if osm_signs:
        checks["osm_implies_true"] = (present is True)
    # уверенность: high при ближайшем признаке <= 2 км, иначе medium
    if osm_signs and nearest is not None:
        checks["confidence_by_distance"] = (confidence == ("high" if nearest <= DEPRECATED_NEAR_M else "medium"))
    # п.3: снимок >= 30 % без OSM -> null, low
    if case in ("satellite_conflict", "satellite_at_threshold"):
        checks["satellite_conflict_is_null_low"] = (present is None and confidence == "low")
    # исключение «внутренние воды» (в дока не описано — фиксируем как есть, см. bugs.json)
    if case == "satellite_explained_inland":
        checks["inland_explained_is_false"] = (present is False)
    # п.4: ничего нет -> false, medium
    if case == "inland_city":
        checks["inland_is_false_medium"] = (present is False and confidence == "medium"
                                            and kind is None
                                            and result.get("deprecated_sea_in_ring") is False)
    # W2: входы не получены -> null, low (не «моря нет»)
    if case == "no_evidence_unavailable":
        checks["not_absent"] = (present is None and confidence == "low" and present is not False)
    # deprecated-правило
    expected_deprecated = (present is True and nearest is not None and nearest <= DEPRECATED_NEAR_M)
    checks["deprecated_rule_ok"] = (result.get("deprecated_sea_in_ring") is expected_deprecated)
    # прилив только у берега в 15 км
    if case == "tidal_without_coast":
        checks["tidal_evidence_present"] = ("tidal" not in kinds)
    elif case == "tidal_with_coast":
        checks["tidal_evidence_present"] = ("tidal" in kinds)
    # вид моря по старшинству из дока — только на сценарии «залив и гавань вместе»
    if case == "bay_and_harbour":
        poly_kinds = {e.get("sea_kind") for e in (result.get("evidence") or [])
                      if e.get("kind") == "polygon"}
        expected_kind = next((k for k in DOC_KIND_PRIORITY if k in poly_kinds), "ocean")
        checks["kind_priority_ok"] = (kind == expected_kind)
    # полнота evidence: polygon
    poly_evidence = [e for e in (result.get("evidence") or []) if e.get("kind") == "polygon"]
    checks["polygon_evidence_complete"] = bool(poly_evidence) and all(
        e.get("name") is not None and e.get("distance_m") is not None
        and e.get("area_m2") is not None and "OSM" in str(e.get("source") or "")
        for e in poly_evidence)
    # полнота evidence: satellite
    sat_evidence = [e for e in (result.get("evidence") or []) if e.get("kind") == "satellite"]
    checks["satellite_evidence_complete"] = bool(sat_evidence) and all(
        e.get("share") is not None and e.get("threshold") == SATELLITE_MIN for e in sat_evidence)
    # отброшенные гавани/лагуны видны в evidence
    checks["dropped_recorded"] = any(e.get("kind") == "polygon_dropped"
                                     for e in (result.get("evidence") or []))

    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                            "REQ-0005", "REQ-0006", "REQ-0007", "REQ-0008"],
         detail={"case": case, "present": present, "confidence": confidence,
                 "kind": kind, "nearest_m": nearest, "note": note,
                 "deprecated": result.get("deprecated_sea_in_ring"),
                 "kinds_in": ",".join(kinds) if kinds else "",
                 "checks": checks})


def prove_conflict_warning(args, result):
    sea_block = args.get("sea") or {}
    is_conflict = sea_block.get("present") is None and any(
        e.get("kind") == "satellite" for e in sea_block.get("evidence") or [])
    starts = isinstance(result, str) and result.startswith("sea_conflict")
    emit("SEA.CONFLICT_WARNING", req=["REQ-0002"],
         detail={"is_conflict_case": is_conflict,
                 "starts_with_sea_conflict": starts if is_conflict else None,
                 "warning": result if isinstance(result, str) else None})


def prove_payload_polygons(args, result):
    items = result or []
    radius_m = args.get("radius_km", 8.0) * 1000.0

    def tags(el):
        return el.get("tags") or {}

    marinas = [el for el in items if tags(el).get("leisure") in {"marina", "slipway"}]
    lagoons_alone = [el for el in items if tags(el).get("water") == "lagoon"
                     and tags(el).get("natural") != "bay"]
    bays = [el for el in items if tags(el).get("natural") == "bay"]
    place_sea = [el for el in items if "sea" in str(tags(el).get("place") or "")]
    # «Port» в имени — не гавань: Port Jackson остаётся bay
    port_jackson = [el for el in items if "port jackson" in str(el.get("name") or "").lower()]
    port_ok = all(el.get("kind") != "harbour" for el in port_jackson) if port_jackson else True
    distances = [el.get("distance_m") for el in items if el.get("distance_m") is not None]
    emit("SEA.POLYGONS", req=["REQ-0008", "REQ-0009"],
         detail={"case": "mixed_tags",
                 "n_out": len(items),
                 "checks": {
                     "marina_excluded": not marinas,
                     "lagoon_alone_excluded": not lagoons_alone,
                     "bay_included": bool(bays),
                     "place_sea_included": bool(place_sea),
                     "port_not_harbour": port_ok,
                     "radius_respected": all(d <= radius_m + 1.0 for d in distances),
                 }})


def prove_model_facing(args, result):
    """Ось по модели: спина к максимуму кольца 2–8 км, фасад = гора + 180°; пусто -> null.

    Порядок гор берём из самого замера (поле mountain каждого сектора): сектор i — это
    гора с азимутом i·15°, поэтому фасад = (индекс максимума · 15 + 180) mod 360.
    """
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    facing, why = result if isinstance(result, tuple) else (result, "")

    best_idx = None
    best_val = None
    for i, s in enumerate(sectors):
        rings = s.get("rings") or []
        ring = rings[2] if len(rings) > 2 else None
        val = (ring or {}).get("max_rel_elev_m")
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            if best_val is None or val > best_val:
                best_val, best_idx = val, i
    if best_idx is None:
        expected = None
        why_ok = ("пуст" in why) or ("не измерен" in why)
    else:
        expected = (best_idx * 15.0 + 180.0) % 360.0
        why_ok = True
    checks = {"facing_matches_formula": (facing == expected) if expected is not None
              else (facing is None),
              "why_mentions_empty": why_ok if expected is None else None}
    case = "all_void" if best_idx is None else (
        "hill_in_zi" if (sectors[best_idx].get("mountain") == "子") else "hill_in_wu")
    emit("CLI.MODEL_FACING", req=["REQ-0010"],
         detail={"case": case, "facing": facing, "why": why, "checks": checks})


def prove_load_osm_file(args, result):
    """Чтение ответа Overpass: elements читаются, gzip по магии."""
    path = str(args.get("path") or "")
    n = None
    ok = False
    if isinstance(result, dict):
        elements = result.get("elements")
        if isinstance(elements, list):
            n = len(elements)
            ok = True
    if ok:
        case = "gzip_overpass" if path.endswith(".gz") else "plain_overpass"
    else:
        case = "no_elements"
    emit("CLI.OSM_FILE", req=["REQ-0011"],
         detail={"case": case, "n_elements": n, "rejected": not ok,
                 "checks": {"elements_count_ok": ok}})


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.sea:payload_polygons": prove_payload_polygons,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
