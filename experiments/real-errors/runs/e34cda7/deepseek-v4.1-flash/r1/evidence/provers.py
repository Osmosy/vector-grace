from __future__ import annotations

import math
from pathlib import Path

from probe import emit


def _as_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    model_dump = getattr(obj, "model_dump", None)
    if callable(model_dump):
        try:
            return model_dump()
        except Exception:
            pass
    dict_method = getattr(obj, "dict", None)
    if callable(dict_method):
        try:
            return dict_method()
        except Exception:
            pass
    return getattr(obj, "__dict__", {}) or {}


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objects = result if isinstance(result, list) else []

    conf_relevant = False
    conf_ok = True
    bend_relevant = False
    bend_ok = True
    dem_relevant = False
    dem_ok = True
    mouth_relevant = False
    mouth_ok = True
    flow_relevant = False
    flow_ok = True

    for metric, obj in zip(metrics, objects):
        od = _as_dict(obj)

        confluences = getattr(metric, "confluences", None) or []
        if confluences:
            input_kinds = [
                c.get("kind") for c in confluences
                if isinstance(c, dict) and c.get("kind") is not None
            ]
            if input_kinds:
                conf_relevant = True
                out_confluences = od.get("confluences") or []
                out_kinds = {
                    c.get("kind") for c in out_confluences
                    if isinstance(c, dict) and c.get("kind") is not None
                }
                for kind in input_kinds:
                    if kind not in out_kinds:
                        conf_ok = False

        bend_kind = getattr(metric, "bend_kind", None)
        if bend_kind is not None:
            bend_relevant = True
            if od.get("bend_kind") != bend_kind:
                bend_ok = False

        dem_values = (
            getattr(metric, "dem_slope_m_per_km", None),
            getattr(metric, "dem_slope_snr", None),
            getattr(metric, "dem_reason", None),
        )
        if any(value is not None for value in dem_values):
            dem_relevant = True
            if od.get("dem_slope_m_per_km") != dem_values[0]:
                dem_ok = False
            if od.get("dem_slope_snr") != dem_values[1]:
                dem_ok = False
            if od.get("dem_reason") != dem_values[2]:
                dem_ok = False

        water_mouth = getattr(metric, "water_mouth", None)
        if isinstance(water_mouth, dict):
            has_pair_fields = ("closure_index" in water_mouth or "enclosure" in water_mouth)
            expected_conf = water_mouth.get("closure_confidence")
            if has_pair_fields or expected_conf is not None:
                mouth_relevant = True
                out_mouth = od.get("water_mouth") or {}
                if expected_conf is not None and out_mouth.get("closure_confidence") != expected_conf:
                    mouth_ok = False
                if has_pair_fields and not out_mouth.get("closure_confidence"):
                    mouth_ok = False

        flow_chosen = getattr(metric, "flow_chosen", None)
        flow_conf = getattr(metric, "flow_confidence", None)
        if flow_chosen is not None or flow_conf is not None:
            flow_relevant = True
            if od.get("flow_chosen") != flow_chosen:
                flow_ok = False
            if od.get("flow_confidence") != flow_conf:
                flow_ok = False

    emit(
        "WATER.OBJECTS",
        req=["REQ-0001", "REQ-0002", "REQ-0003"],
        detail={
            "confluence_kind_kept": bool(conf_ok) if conf_relevant else None,
            "bend_kind_kept": bool(bend_ok) if bend_relevant else None,
            "dem_fields_kept": bool(dem_ok) if dem_relevant else None,
            "mouth_conf_ok": bool(mouth_ok) if mouth_relevant else None,
            "flow_conf_ok": bool(flow_ok) if flow_relevant else None,
        },
    )

    if mouth_relevant and flow_relevant:
        if mouth_ok and flow_ok:
            emit("WATER.CONFIDENCE", req=["REQ-0019"], detail={"ok": True})
        else:
            emit("WATER.CONFIDENCE.BAD", req=["REQ-0019"], detail={"ok": False})


def prove_measure_feature(args, result):
    if result is None:
        return

    feature = args.get("feature")
    share = getattr(feature, "hidden_share", None)
    input_kind = getattr(feature, "kind", None)

    if share is not None and input_kind in {"river", "stream", "canal"}:
        expected_hidden = float(share) >= 0.8
        result_kind = getattr(result, "kind", None)
        result_visible = getattr(result, "visible", None)
        kind_ok = (
            result_kind == "culvert" if expected_hidden
            else result_kind == input_kind
        )
        consistent = kind_ok and (result_visible is (not expected_hidden))
        if consistent:
            emit("WATER.FEATURE.HIDDEN", req=["REQ-0004"], detail={"share": float(share)})
        else:
            emit("WATER.FEATURE.HIDDEN.BAD", req=["REQ-0004"], detail={"share": float(share)})

    mouth = getattr(result, "water_mouth", None)
    grid = args.get("grid")
    if mouth and grid is not None:
        visible = getattr(result, "outflow_visible", None)
        emit(
            "WATER.SIGHT",
            req=["REQ-0006"],
            detail={"visible_is_bool": isinstance(visible, bool)},
        )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped = int(result.get("capped_sides") or 0)
    closure_index = result.get("closure_index")
    closure_reason = result.get("closure_reason")
    closure_conf = result.get("closure_confidence")
    enclosure = result.get("enclosure")

    if capped == 2:
        if closure_index is None and closure_reason == "flat_valley":
            emit("WATER.MOUTH.FLAT_OK", req=["REQ-0005"], detail={})
        else:
            emit("WATER.MOUTH.FLAT_BAD", req=["REQ-0005"], detail={})

    if capped > 0 or (enclosure is not None and enclosure < 0.05):
        expected_conf = "low"
    elif (enclosure or 0.0) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"

    if closure_conf in {"low", "medium", "high"} and closure_conf == expected_conf:
        emit("WATER.MOUTH.CONF_OK", req=["REQ-0005"], detail={})
    else:
        emit("WATER.MOUTH.CONF_BAD", req=["REQ-0005"], detail={})

    if closure_index is not None:
        try:
            value = float(closure_index)
        except (TypeError, ValueError):
            value = None
        if value is not None and 0.0 <= value < 1.0:
            emit("WATER.MOUTH.INDEX", req=["REQ-0005"], detail={"value": value})
            if value >= 0.7:
                emit("WATER.MOUTH.HIGH", req=["REQ-0005"], detail={"value": value})
        else:
            emit("WATER.MOUTH.RANGE_BAD", req=["REQ-0005"], detail={})


def prove_crossings(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    if pts is None or radius is None:
        return
    try:
        radius = float(radius)
        if len(pts) != 2:
            return
        a = [float(pts[0][0]), float(pts[0][1])]
        b = [float(pts[1][0]), float(pts[1][1])]
    except Exception:
        return

    dx = b[0] - a[0]
    dy = b[1] - a[1]
    denom = dx * dx + dy * dy
    da = math.hypot(a[0], a[1])
    db = math.hypot(b[0], b[1])
    if denom <= 0.0:
        return
    t = -(a[0] * dx + a[1] * dy) / denom
    t = max(0.0, min(1.0, t))
    dmin = math.hypot(a[0] + t * dx, a[1] + t * dy)

    secant_case = da > radius and db > radius and dmin < radius - 1e-9
    if not secant_case:
        return

    count = len(result) if isinstance(result, list) else 0
    emit(
        "CIRCLE.CROSS",
        req=["REQ-0007"],
        detail={"found_two": count == 2, "count": count},
    )


def prove_polygon_features(args, result):
    features = args.get("features") or []
    output = result if isinstance(result, list) else []

    closed_lines = []
    for feature in features:
        coords = getattr(feature, "coords", None) or []
        if getattr(feature, "geom", None) != "line":
            continue
        if len(coords) >= 4 and coords[0] == coords[-1]:
            closed_lines.append(feature)

    if not closed_lines:
        return

    kept = False
    for feature in closed_lines:
        fid = getattr(feature, "osm_id", None)
        fgeom = getattr(feature, "geom", None)
        for item in output:
            if getattr(item, "osm_id", None) == fid and getattr(item, "geom", None) == fgeom:
                kept = True
                break

    emit(
        "POLY.FEATURES",
        req=["REQ-0008"],
        detail={"closed_line_excluded": not kept},
    )


def prove_parse_features(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict):
        return
    output = result if isinstance(result, list) else []

    landuse_ids = []
    riverbank_ids = []
    for element in payload.get("elements") or []:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if element.get("type") != "way":
            continue
        try:
            eid = int(element.get("id"))
        except (TypeError, ValueError):
            continue
        if tags.get("landuse") in {"reservoir", "basin"}:
            landuse_ids.append(eid)
        if tags.get("waterway") == "riverbank":
            riverbank_ids.append(eid)

    if not landuse_ids and not riverbank_ids:
        return

    def kept_as_area(eid):
        for feature in output:
            if (getattr(feature, "osm_id", None) == eid
                    and getattr(feature, "geom", None) == "area"):
                return True
        return False

    detail = {}
    if landuse_ids:
        detail["landuse_areas_kept"] = all(kept_as_area(eid) for eid in landuse_ids)
    if riverbank_ids:
        detail["riverbank_area_kept"] = all(kept_as_area(eid) for eid in riverbank_ids)

    emit("PARSE.POLYGONS", req=["REQ-0009"], detail=detail)


def prove_query(args, result):
    if not isinstance(result, str):
        return
    has_landuse = ("landuse" in result and ("reservoir" in result or "basin" in result))
    emit(
        "WATER.QUERY",
        req=["REQ-0009"],
        detail={"requests_landuse_areas": has_landuse},
    )


def prove_linear_sector(args, result):
    features = args.get("features") or []
    scenario_features = [
        feature for feature in features
        if getattr(feature, "name", None) == "Scenario Linear Cross"
    ]
    if not scenario_features:
        return

    epsg = args.get("epsg")
    site_xy = args.get("site_xy")
    ring_m = args.get("ring_m")
    if epsg is None or site_xy is None or not ring_m:
        return

    try:
        from pyproj import Transformer
        transformer = Transformer.from_crs(
            "EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True
        )
        sx, sy = float(site_xy[0]), float(site_xy[1])
        r0, r1 = float(ring_m[0]), float(ring_m[1])
    except Exception:
        return

    expected_m = 0.0
    for feature in scenario_features:
        coords = getattr(feature, "coords", None) or []
        if len(coords) < 2:
            continue
        pts = []
        for lon, lat in coords:
            x, y = transformer.transform(float(lon), float(lat))
            pts.append((float(x) - sx, float(y) - sy))
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            seg_len = math.hypot(dx, dy)
            if seg_len <= 0.0:
                continue
            steps = max(1, int(seg_len / 5.0))
            inside = 0
            for k in range(steps):
                t = (k + 0.5) / steps
                x = a[0] + dx * t
                y = a[1] + dy * t
                dist = math.hypot(x, y)
                if r0 <= dist < r1:
                    inside += 1
            expected_m += seg_len * inside / steps

    measured_km = 0.0
    if isinstance(result, dict):
        for value in result.values():
            try:
                measured_km += float(value)
            except (TypeError, ValueError):
                pass
    expected_km = expected_m / 1000.0
    ring_total_ok = abs(measured_km - expected_km) <= 0.05

    emit(
        "LINEAR.SCENARIO",
        req=["REQ-0010"],
        detail={
            "ring_total_ok": bool(ring_total_ok),
            "measured_km": round(measured_km, 4),
            "expected_km": round(expected_km, 4),
        },
    )


def prove_measure_water(args, result):
    metrics = result if isinstance(result, list) else []
    names = {str(getattr(metric, "name", "")) for metric in metrics}
    if not ({"Scenario Main", "Scenario Trib"} & names):
        return

    found = any(bool(getattr(metric, "confluences", None)) for metric in metrics)
    emit(
        "WATER.SCENARIO.CONFLUENCE",
        req=["REQ-0011"],
        detail={"found": bool(found)},
    )


def prove_ask(args, result):
    query = str(args.get("query", ""))
    if "SCENARIO_PARTIAL_EMPTY" not in query:
        return
    if isinstance(result, dict) and not result.get("elements"):
        emit(
            "ASK.PARTIAL_EMPTY",
            req=["REQ-0015"],
            detail={"accepted_empty": True},
        )


def prove_find_confluences(args, result):
    features = args.get("features") or []
    area_count = sum(
        1 for feature in features if getattr(feature, "geom", None) == "area"
    )
    line_count = sum(
        1 for feature in features
        if getattr(feature, "geom", None) == "line"
        and getattr(feature, "kind", None) in {"river", "stream", "canal"}
    )
    if area_count == 0 or line_count > 1:
        return

    total = 0
    if isinstance(result, dict):
        for items in result.values():
            if isinstance(items, list):
                total += len(items)

    if total == 0:
        emit("CONFLUENCE.AREAS.OK", req=["REQ-0012"], detail={})
    else:
        emit("CONFLUENCE.AREAS.BAD", req=["REQ-0012"], detail={"count": total})


def prove_waterbody_links(args, result):
    if not isinstance(result, dict):
        return
    has_enters = False
    for items in result.values():
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and item.get("kind") == "enters_waterbody":
                has_enters = True
                break
        if has_enters:
            break
    if has_enters:
        emit("WATER.LINKS", req=["REQ-0012"], detail={"has_enters": True})


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    merged = result if isinstance(result, list) else []
    names = [getattr(feature, "name", None) for feature in features]

    if "River Loddon" in names and "The Loddon" in names:
        merged_one = (
            len(merged) == 1
            and getattr(merged[0], "ways", 0) == 2
        )
        emit(
            "MERGE.ALIAS",
            req=["REQ-0013"],
            detail={"merged_one": bool(merged_one)},
        )

    if len(features) == 4 and all(name == "R" for name in names):
        emit(
            "MERGE.ISLAND",
            req=["REQ-0013"],
            detail={"two_lines": len(merged) == 2},
        )


def prove_detect_loop(args, result):
    if not isinstance(result, dict) or not result.get("is_loop"):
        return

    try:
        ratio = float(result.get("ratio", 0.0))
        turn = float(result.get("turn_deg", 0.0))
        area_k = float(result.get("area_k", 0.0))
    except (TypeError, ValueError):
        ratio = turn = area_k = 0.0

    ok = ratio >= 3.0 - 1e-9 and turn >= 180.0 - 1e-9 and area_k >= 0.05 - 1e-9
    if ok:
        emit("LOOP.DETECTED", req=["REQ-0014"], detail={"ok": True})
    else:
        emit("LOOP.BAD", req=["REQ-0014"], detail={"ok": False})

    position = result.get("site_position")
    if position in {"inside", "outside_convex", "outside_concave"}:
        emit("LOOP.POS.OK", req=["REQ-0014"], detail={"position": position})
    else:
        emit("LOOP.POS.BAD", req=["REQ-0014"], detail={"position": position})


def prove_resolve_tidal(args, result):
    metrics = args.get("metrics") or []
    wide_payload = args.get("wide_payload")

    if wide_payload is None:
        if any(getattr(metric, "tidal_reason", None) == "no_wide_payload" for metric in metrics):
            emit(
                "TIDAL.NO_WIDE",
                req=["REQ-0016"],
                detail={"no_wide_reason": True},
            )
    else:
        if any(
            getattr(metric, "tidal", None) is True
            and getattr(metric, "tidal_source", None) == "known_limit"
            for metric in metrics
        ):
            emit(
                "TIDAL.WIDE",
                req=["REQ-0016"],
                detail={"known_limit_resolved": True},
            )


def prove_build_pack(args, result):
    out_dir = args.get("out_dir")
    if out_dir is None:
        return
    out_dir = Path(out_dir)
    required = [
        out_dir / "site_pack.json",
        out_dir / "schema" / "site_pack-1.json",
        out_dir / "figures" / "rose24.svg",
        out_dir / "figures" / "horizon.svg",
        out_dir / "figures" / "hillshade_macro.png",
    ]
    complete = all(path.exists() for path in required)
    emit(
        "PACK.BUILT",
        req=["REQ-0017"],
        detail={"catalog_complete": bool(complete)},
    )


def prove_sector_water_share(args, result):
    features = args.get("features") or []
    if not any(getattr(feature, "name", None) == "Scenario Pond" for feature in features):
        return
    if not isinstance(result, dict):
        return
    values = []
    for value in (result.get("by_mountain") or {}).values():
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            values.append(0.0)
    nonzero = sum(1 for value in values if value > 0.0)
    total = sum(values)
    shape_ok = total > 0.0 and nonzero == 1
    emit(
        "WATER.SHARE",
        req=["REQ-0018"],
        detail={"shape_ok": bool(shape_ok), "nonzero": nonzero, "total": total},
    )


PROVE = {
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water_pack:polygon_features": prove_polygon_features,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_query": prove_query,
    "geosite.water_pack:linear_water_by_sector": prove_linear_sector,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_ask": prove_ask,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_waterbody_links,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
}
