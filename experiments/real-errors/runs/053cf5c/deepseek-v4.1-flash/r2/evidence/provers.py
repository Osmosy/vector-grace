from __future__ import annotations

import numbers

from probe import emit


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _is_num(value) -> bool:
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def _state(value) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    return str(value)


def _texts(item) -> list[str]:
    texts: list[str] = []
    tags = _get(item, "tags", None)
    if isinstance(tags, dict):
        for value in tags.values():
            if value is not None:
                texts.append(str(value).lower())
    name = _get(item, "name", None)
    if name:
        texts.append(str(name).lower())
    return texts


def prove_sea_detect(args, result):
    if not isinstance(result, dict):
        return

    water = args.get("water") or []
    if not isinstance(water, list):
        water = []
    sea_polygons = args.get("sea_polygons") or []

    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    wc_share = args.get("wc_share")
    gsw_share = args.get("gsw_share")

    evidence = result.get("evidence") or []
    kinds = [e.get("kind") for e in evidence if isinstance(e, dict)]
    present = result.get("present")
    nearest = result.get("nearest_m")

    expected_deprecated = (
        present is True
        and _is_num(nearest)
        and float(nearest) <= 2000.0
    )
    emit(
        "SEA.DEPRECATED",
        req=["REQ-0001"],
        detail={"matches": bool(result.get("deprecated_sea_in_ring")) == bool(expected_deprecated)},
    )

    has_polygon_item = any(_get(w, "kind") == "sea" for w in water)
    any_tidal = any(_get(w, "tidal") is True for w in water)

    if (
        has_polygon_item
        and not sea_polygons
        and coast_m is None
        and coast_wide_m is None
        and wc_share is None
        and gsw_share is None
        and not any_tidal
    ):
        emit(
            "SEA.POLY_ONLY",
            req=["REQ-0001"],
            detail={"present_state": _state(present), "kind": result.get("kind")},
        )

    if (
        gsw_share is not None
        and wc_share is None
        and not water
        and coast_m is None
        and coast_wide_m is None
    ):
        share = float(gsw_share)
        emit(
            "SEA.SAT",
            req=["REQ-0001"],
            detail={
                "at_least_30": share >= 0.30,
                "below_30": share < 0.30,
                "present_state": _state(present),
                "confidence": result.get("confidence"),
            },
        )

    if "coastline_wide" in kinds and "coastline" not in kinds:
        emit(
            "SEA.WIDE",
            req=["REQ-0001"],
            detail={
                "present_state": _state(present),
                "confidence": result.get("confidence"),
            },
        )

    if (
        any_tidal
        and coast_m is None
        and _is_num(coast_wide_m)
        and float(coast_wide_m) <= 15000.0
    ):
        emit(
            "SEA.TIDAL_WIDE",
            req=["REQ-0001"],
            detail={"tidal_evidence": "tidal" in kinds},
        )

    if (
        not water
        and not sea_polygons
        and coast_m is None
        and coast_wide_m is None
        and wc_share is None
        and gsw_share is None
    ):
        emit(
            "SEA.NODATA",
            req=["REQ-0001"],
            detail={
                "present_state": _state(present),
                "confidence": result.get("confidence"),
            },
        )

    texts = [_texts(w) for w in water]
    flat = [t for per_item in texts for t in per_item]
    has_harbour = any("harbour" in t or "harbor" in t for t in flat)
    has_bay = any("bay" in t for t in flat)
    has_lagoon = any("lagoon" in t for t in flat)
    has_estuary = any("estuary" in t for t in flat)

    if has_harbour and has_bay:
        emit("SEA.PRIORITY", req=["REQ-0002"], detail={"kind": result.get("kind")})
    if has_lagoon and has_bay:
        emit("SEA.PRIORITY_LAGOON", req=["REQ-0002"], detail={"kind": result.get("kind")})
    if has_estuary:
        emit("SEA.ESTUARY", req=["REQ-0002"], detail={"kind": result.get("kind")})

    port_names = []
    for w in water:
        name = str(_get(w, "name") or "").lower()
        if name.startswith("port ") or " port " in name:
            port_names.append(name)
    if port_names:
        emit("SEA.PORT_NAME", req=["REQ-0001"], detail={"kind": result.get("kind")})

    for e in evidence:
        if isinstance(e, dict) and e.get("kind") == "polygon" and e.get("distance_m") is not None:
            emit(
                "SEA.EVIDENCE",
                req=["REQ-0001"],
                detail={
                    "distance_present": True,
                    "source_osm": "OSM" in str(e.get("source") or ""),
                },
            )
            break

    if "coastline" in kinds:
        emit(
            "SEA.COAST",
            req=["REQ-0001"],
            detail={
                "present_state": _state(present),
                "confidence": result.get("confidence"),
                "deprecated": bool(result.get("deprecated_sea_in_ring")),
            },
        )


def prove_payload_polygons(args, result):
    if not isinstance(result, list):
        return
    payload = args.get("payload") or {}
    elements = payload.get("elements") or []
    if not isinstance(elements, list):
        return

    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if not isinstance(tags, dict):
            continue

        if tags.get("water") == "lagoon" and tags.get("natural") != "bay":
            name = tags.get("name")
            included = False
            for item in result:
                if not isinstance(item, dict):
                    continue
                if (name is None or item.get("name") == name) and item.get("kind") == "lagoon":
                    included = True
                    break
            emit(
                "SEA.LAGOON",
                req=["REQ-0003"],
                detail={"included": included},
            )

        if element.get("type") == "node" and tags.get("place") in {"sea", "ocean"}:
            name = tags.get("name")
            distance_present = False
            for item in result:
                if not isinstance(item, dict):
                    continue
                if name is not None and item.get("name") != name:
                    continue
                if _is_num(item.get("distance_m")):
                    distance_present = True
                    break
            emit(
                "SEA.NODE_DIST",
                req=["REQ-0003"],
                detail={"distance_present": distance_present},
            )


def prove_conflict_warning(args, result):
    if isinstance(result, str) and result:
        emit(
            "SEA.CONFLICT",
            req=["REQ-0004"],
            detail={"starts": result.startswith("sea_conflict")},
        )


def prove_pack_prune(args, result):
    value = args.get("value")
    if not isinstance(value, dict):
        return

    sea = value.get("sea")
    if (
        isinstance(sea, dict)
        and "present" in sea
        and sea.get("present") is None
    ):
        kept = False
        if isinstance(result, dict):
            out_sea = result.get("sea")
            kept = isinstance(out_sea, dict) and "present" in out_sea
        emit(
            "PACK.SEA_PRUNE",
            req=["REQ-0005"],
            detail={"present_kept": kept},
        )

    mouth = value.get("water_mouth")
    if (
        isinstance(mouth, dict)
        and "width_m" in mouth
        and mouth.get("width_m") is None
    ):
        kept = False
        if isinstance(result, dict):
            out_mouth = result.get("water_mouth")
            kept = isinstance(out_mouth, dict) and "width_m" in out_mouth
        emit(
            "PACK.NULL_WIDTH",
            req=["REQ-0005"],
            detail={"width_kept": kept},
        )


def prove_pack_dump(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict):
        return

    algo = payload.get("algo")
    if isinstance(algo, dict):
        emit(
            "PACK.ALGO",
            req=["REQ-0006"],
            detail={"has_sea_version": "sea" in algo},
        )

    sea = payload.get("sea")
    if isinstance(sea, dict):
        has_present = "present" in sea
        present_state = _state(sea.get("present")) if has_present else "missing"
        emit(
            "PACK.SEA_FINAL",
            req=["REQ-0005"],
            detail={
                "has_present": has_present,
                "present_state": present_state,
            },
        )


def prove_strip_area_fields(args, result):
    props = args.get("props")
    if not isinstance(props, dict) or props.get("geom") != "area":
        return
    if not isinstance(result, dict):
        return
    emit(
        "AREA.STRIP",
        req=["REQ-0007"],
        detail={
            "length_present": "length_2km_m" in result,
            "same_reason_present": "same_mountain_reason" in result,
        },
    )


def prove_trim_water(args, result):
    objects = args.get("objects") or []
    if not isinstance(objects, list) or not isinstance(result, list):
        return

    zero_objects = []
    for obj in objects:
        nearest = _get(obj, "nearest_m", None)
        if _is_num(nearest) and float(nearest) == 0.0:
            zero_objects.append(obj)

    if not zero_objects:
        return

    kept = False
    for obj in zero_objects:
        oid = _get(obj, "id", None)
        for out in result:
            if out is obj:
                kept = True
                break
            if oid is not None and _get(out, "id", None) == oid:
                kept = True
                break
        if kept:
            break

    emit(
        "WATER.TRIM_ZERO",
        req=["REQ-0008"],
        detail={"kept": kept},
    )


def prove_model_facing(args, result):
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    best_mountain = None
    best_value = None

    if isinstance(sectors, list):
        for sector in sectors:
            if not isinstance(sector, dict):
                continue
            rings = sector.get("rings") or []
            if not isinstance(rings, list) or len(rings) < 3:
                continue
            ring = rings[2] or {}
            if not isinstance(ring, dict):
                continue
            value = ring.get("max_rel_elev_m")
            if not _is_num(value):
                continue
            if best_value is None or float(value) > float(best_value):
                best_value = value
                best_mountain = sector.get("mountain")

    facing = None
    why = ""
    if isinstance(result, (tuple, list)):
        if len(result) >= 1:
            facing = result[0]
        if len(result) >= 2:
            why = str(result[1] or "")

    if best_mountain is not None:
        emit(
            "CLI.MODEL",
            req=["REQ-0009"],
            detail={
                "mountain": best_mountain,
                "facing": None if facing is None else float(facing),
            },
        )
    else:
        emit(
            "CLI.MODEL_EMPTY",
            req=["REQ-0009"],
            detail={
                "facing_is_null": facing is None,
                "reason_mentions": ("не определена" in why) or ("пуст" in why),
            },
        )


def prove_load_osm(args, result):
    if not isinstance(result, dict):
        return
    elements = result.get("elements")
    emit(
        "OSM.LOAD",
        req=["REQ-0010"],
        detail={
            "has_elements": isinstance(elements, list) and len(elements) > 0,
        },
    )


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:payload_polygons": prove_payload_polygons,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.pack:_prune": prove_pack_prune,
    "geosite.pack:_dump_pack": prove_pack_dump,
    "geosite.pack:_strip_area_fields": prove_strip_area_fields,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm,
}
