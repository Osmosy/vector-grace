from __future__ import annotations

import json
import math
from pathlib import Path

from probe import emit


def _arg(args, name, idx=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if idx is not None:
            if idx in args:
                return args[idx]
            if str(idx) in args:
                return args[str(idx)]
    return None


def _get(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _hav(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _num(v):
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    try:
        return float(v)
    except Exception:
        return None


def _feature_area_km2(feature, epsg, site_xy):
    from pyproj import Transformer

    coords = _get(feature, "coords", []) or []
    if len(coords) < 3:
        return 0.0
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    sx, sy = float(site_xy[0]), float(site_xy[1])
    pts = [(x - sx, y - sy) for x, y in zip(xs, ys)]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    s = 0.0
    for i in range(len(pts) - 1):
        s += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    return abs(s) / 2.0 / 1_000_000.0


def _polyline_len_km(feature, epsg):
    from pyproj import Transformer

    coords = _get(feature, "coords", []) or []
    if len(coords) < 2:
        return 0.0
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    total = 0.0
    for i in range(len(xs) - 1):
        total += math.hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i])
    return total / 1000.0


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit("WATER.MOUTH.NULL", req=["REQ-0001"], detail={"null": True})
        return

    capped = int(result.get("capped_sides") or 0)
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")

    if ci is not None and enc is not None:
        try:
            expected = round(float(enc) / (1.0 + float(enc)), 3)
            formula_violation = abs(float(ci) - expected) > 0.02
        except Exception:
            formula_violation = True
    elif ci is not None:
        formula_violation = True
    else:
        formula_violation = capped < 2

    if capped >= 2:
        flat_violation = not (ci is None and reason == "flat_valley")
    else:
        flat_violation = reason == "flat_valley"

    if capped > 0 or (enc is not None and float(enc) < 0.05):
        expected_conf = "low"
    elif enc is not None and float(enc) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    confidence_violation = (conf != expected_conf)

    cap_flag_violation = bool(result.get("width_capped")) != (capped > 0)

    emit(
        "WATER.MOUTH.CHECK",
        req=["REQ-0001"],
        detail={
            "capped_sides": capped,
            "closure_index": _num(ci),
            "enclosure": _num(enc),
            "formula_violation": bool(formula_violation),
            "flat_violation": bool(flat_violation),
            "confidence_violation": bool(confidence_violation),
            "cap_flag_violation": bool(cap_flag_violation),
        },
    )


def prove_merge_by_name(args, result):
    features = _arg(args, "features", 0) or []
    res = result or []
    near = args.get("near") if isinstance(args, dict) else None

    for line in res:
        emit(
            "WATER.MERGE.CHECK",
            req=["REQ-0006"],
            detail={
                "hidden_share": _num(_get(line, "hidden_share")),
                "kind": _get(line, "kind"),
                "ways": _get(line, "ways"),
            },
        )

    names = [(_get(f, "name") or "") for f in features]

    if any("loddon" in str(n).lower() for n in names):
        emit("WATER.MERGE.ALIAS", req=["REQ-0007"], detail={"n_out": len(res)})

    if len(res) > 1:
        out_names = [_get(x, "name") for x in res]
        if len(set(out_names)) == 1:
            uids = [_get(x, "uid") for x in res]
            emit(
                "WATER.MERGE.SPLIT",
                req=["REQ-0007"],
                detail={"n_out": len(res), "uids_unique": len(set(uids)) == len(uids)},
            )

    if any("волга" in str(n).lower() for n in names):
        emit(
            "WATER.MERGE.KIND",
            req=["REQ-0007"],
            detail={"n_out": len(res), "kind": _get(res[0], "kind") if res else None},
        )

    if near is not None and len(res) == 1 and features:
        lat0, lon0 = near

        def min_dist(f):
            coords = _get(f, "coords", []) or []
            if not coords:
                return 1e30
            return min(_hav(float(lat0), float(lon0), float(c[1]), float(c[0])) for c in coords)

        nearest = min(features, key=min_dist)
        exp_tidal = _get(_get(nearest, "tags", {}) or {}, "tidal")
        act_tidal = _get(_get(res[0], "tags", {}) or {}, "tidal")
        emit(
            "WATER.MERGE.TAG",
            req=["REQ-0007"],
            detail={"tag_ok": exp_tidal == act_tidal, "tidal": act_tidal},
        )


def prove_measure_feature(args, result):
    feature = _arg(args, "feature", 0)
    fname = _get(feature, "name")

    if result is None:
        if fname == "SC_LONG_CHORD":
            emit("WATER.CROSS.CHECK", req=["REQ-0010"], detail={"crossings_2km": None})
        if fname == "SC_VIS_RIVER":
            emit(
                "WATER.VIS.CHECK",
                req=["REQ-0011"],
                detail={"outflow_visible": None, "mouth_exists": False},
            )
        return

    emit(
        "WATER.METRIC.CHECK",
        req=["REQ-0006", "REQ-0009"],
        detail={
            "feature_name": fname,
            "hidden_share": _num(_get(result, "hidden_share")),
            "kind": _get(result, "kind"),
            "visible": _get(result, "visible"),
            "flow_rule": _get(result, "flow_rule"),
            "flow_confidence": _get(result, "flow_confidence"),
            "flow_chosen": _get(result, "flow_chosen"),
            "flow_agree": _get(result, "flow_agree"),
            "flow_dem_dir": _get(result, "flow_dem_dir"),
            "tidal": _get(result, "tidal"),
            "outflow_visible": _get(result, "outflow_visible"),
            "crossings_2km": _get(result, "crossings_2km"),
        },
    )

    if fname == "SC_LONG_CHORD":
        emit(
            "WATER.CROSS.CHECK",
            req=["REQ-0010"],
            detail={"crossings_2km": _get(result, "crossings_2km")},
        )
    if fname == "SC_VIS_RIVER":
        emit(
            "WATER.VIS.CHECK",
            req=["REQ-0011"],
            detail={
                "outflow_visible": _get(result, "outflow_visible"),
                "mouth_exists": _get(result, "water_mouth") is not None,
            },
        )


def prove_find_confluences(args, result):
    features = _arg(args, "features", 0) or []
    res = result if isinstance(result, dict) else {}

    max_per_line = 5
    if isinstance(args, dict):
        max_per_line = int(args.get("max_per_line", 5) or 5)

    total = sum(len(v or []) for v in res.values())
    cap_violation = False
    sort_violation = False
    max_len = 0

    for items in res.values():
        items = items or []
        max_len = max(max_len, len(items))
        if len(items) > max_per_line:
            cap_violation = True
        dists = [float(it.get("dist_m", 0.0)) for it in items]
        if any(dists[i] > dists[i + 1] for i in range(len(dists) - 1)):
            sort_violation = True

    emit(
        "WATER.CONF.CHECK",
        req=["REQ-0004"],
        detail={"cap_violation": cap_violation, "sort_violation": sort_violation},
    )

    if any(_get(f, "geom") == "area" for f in features):
        emit("WATER.CONF.AREA", req=["REQ-0004"], detail={"hits": total})

    if len(features) == 2 and all(_get(f, "name") == "R" for f in features):
        k0, k1 = _get(features[0], "key"), _get(features[1], "key")
        if k0 is not None and k0 == k1:
            emit("WATER.CONF.SAME", req=["REQ-0004"], detail={"hits": total})

    names = {_get(f, "name") for f in features}
    if "Horseshoe" in names and "Tributary" in names:
        emit("WATER.CONF.HORSESHOE", req=["REQ-0004"], detail={"hits": total})

    if len(features) == 2 and names == {"A", "B"}:
        if all(len(_get(f, "coords", []) or []) == 2 for f in features):
            emit("WATER.CONF.DUP", req=["REQ-0004"], detail={"max_len": max_len})


def prove_find_waterbody_links(args, result):
    res = result if isinstance(result, dict) else {}
    items = []
    for value in res.values():
        items.extend(value or [])
    all_enters = all(it.get("kind") == "enters_waterbody" for it in items)
    emit(
        "WATER.LINK.CHECK",
        req=["REQ-0005"],
        detail={"total_links": len(items), "all_enters": bool(all_enters)},
    )


def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP.NULL", req=["REQ-0008"], detail={"null": True})
        return
    emit(
        "WATER.LOOP.CHECK",
        req=["REQ-0008"],
        detail={
            "is_loop": bool(result.get("is_loop")),
            "ratio": _num(result.get("ratio")),
            "turn_deg": _num(result.get("turn_deg")),
            "area_k": _num(result.get("area_k")),
            "site_position": result.get("site_position"),
        },
    )


def prove_one_entry_per_name(args, result):
    res = result or []
    emit(
        "WATER.ONE_NAME",
        req=["REQ-0016"],
        detail={
            "n_out": len(res),
            "pieces": _get(res[0], "pieces") if res else None,
        },
    )


def prove_tidal_reach(args, result):
    metrics = _arg(args, "metrics", 0) or []
    for m in metrics:
        tidal = _get(m, "tidal")
        source = _get(m, "tidal_source")
        reason = _get(m, "tidal_reason")
        emit(
            "WATER.TIDAL.REACH",
            req=["REQ-0017"],
            detail={
                "name": _get(m, "name"),
                "no_wide_case": tidal is None and reason == "no_wide_payload",
                "known_limit_case": tidal is True and source == "known_limit",
            },
        )


def prove_to_objects(args, result):
    metrics = _arg(args, "metrics", 0) or []
    objs = result or []

    for m, obj in zip(metrics, objs):
        confs_in = _get(m, "confluences", []) or []
        in_kinds = [_get(c, "kind") for c in confs_in]
        if any(k is not None for k in in_kinds):
            confs_out = _get(obj, "confluences", []) or []
            out_kinds = [_get(c, "kind") for c in confs_out]
            emit(
                "WATER.OBJECT.CONF",
                req=["REQ-0012"],
                detail={
                    "preserved": in_kinds == out_kinds,
                    "in_count": len(in_kinds),
                    "out_count": len(out_kinds),
                },
            )

        bend_in = _get(m, "bend_kind")
        if bend_in is not None:
            bend_out = _get(obj, "bend_kind", None)
            emit(
                "WATER.OBJECT.FIELDS",
                req=["REQ-0012"],
                detail={
                    "bend_checked": True,
                    "bend_kind_preserved": bend_out == bend_in,
                },
            )

        dem_reason_in = _get(m, "dem_reason")
        dem_slope_in = _get(m, "dem_slope_m_per_km")
        dem_snr_in = _get(m, "dem_slope_snr")
        if dem_reason_in is not None or dem_slope_in is not None or dem_snr_in is not None:
            dem_reason_out = _get(obj, "dem_reason", None)
            dem_slope_out = _get(obj, "dem_slope_m_per_km", None)
            dem_snr_out = _get(obj, "dem_slope_snr", None)

            def same(a, b):
                if a is None and b is None:
                    return True
                if a is None or b is None:
                    return False
                if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                    return abs(float(a) - float(b)) < 1e-9
                return a == b

            preserved = (
                same(dem_reason_in, dem_reason_out)
                and same(dem_slope_in, dem_slope_out)
                and same(dem_snr_in, dem_snr_out)
            )
            emit(
                "WATER.OBJECT.FIELDS",
                req=["REQ-0012"],
                detail={"dem_checked": True, "dem_preserved": bool(preserved)},
            )

        wm = _get(obj, "water_mouth", None)
        if wm is not None:
            emit(
                "WATER.OBJECT.MOUTH",
                req=["REQ-0012"],
                detail={
                    "mouth_confidence": _get(wm, "closure_confidence"),
                    "mouth_enclosure": _num(_get(wm, "enclosure")),
                    "width_capped": _get(wm, "width_capped"),
                    "capped_sides": _get(wm, "capped_sides"),
                    "flow_rule": _get(obj, "flow_rule"),
                    "flow_confidence": _get(obj, "flow_confidence"),
                },
            )


def prove_polygon_features(args, result):
    features = _arg(args, "features", 0) or []
    in_names = {_get(f, "name") for f in features}
    if "SC_CLOSED_RIVER_LINE" in in_names and "SC_BIG_WATER" in in_names:
        out = result or []
        out_names = {_get(f, "name") for f in out}
        emit(
            "WATER.POLYF.CHECK",
            req=["REQ-0003"],
            detail={
                "closed_line_checked": True,
                "big_included": "SC_BIG_WATER" in out_names,
                "closed_line_included": "SC_CLOSED_RIVER_LINE" in out_names,
                "open_included": "SC_OPEN_STREAM" in out_names,
            },
        )


def prove_sector_water_share(args, result):
    if not isinstance(result, dict):
        return
    features = _arg(args, "features", 0) or []
    names = {_get(f, "name") for f in features}
    epsg = _arg(args, "epsg")
    site_xy = _arg(args, "site_xy")
    by_m = result.get("by_mountain") or {}
    max_share = float(max(by_m.values())) if by_m else 0.0
    polygons = int(result.get("polygons") or 0)
    ring_km2 = float(result.get("ring_km2") or 0.0)

    if "SC_BIG_WATER" in names and epsg is not None and site_xy is not None:
        big = next((f for f in features if _get(f, "name") == "SC_BIG_WATER"), None)
        area_ind = _feature_area_km2(big, epsg, site_xy)
        expected_share = area_ind / (ring_km2 / 24.0) if ring_km2 > 0 else 0.0
        area_ok = abs(float(result.get("area_km2") or 0.0) - area_ind) <= 0.003
        share_ok = abs(max_share - expected_share) <= 0.005
        emit(
            "WATER.SHARE.POLY",
            req=["REQ-0002"],
            detail={
                "case": "big",
                "polygons": polygons,
                "area_ok": bool(area_ok),
                "share_ok": bool(share_ok),
            },
        )

    if "SC_SMALL_POND" in names:
        emit(
            "WATER.SHARE.POLY",
            req=["REQ-0002"],
            detail={
                "case": "small",
                "polygons": polygons,
                "small_ok": bool(polygons == 0 and abs(max_share) < 1e-12),
            },
        )

    if "SC_CLOSED_RIVER_LINE" in names:
        treated = bool(polygons > 0 or max_share > 0.0)
        emit(
            "WATER.SHARE.POLY",
            req=["REQ-0002"],
            detail={
                "case": "closed_line",
                "polygons": polygons,
                "treated_as_polygon": treated,
            },
        )


def prove_linear_water_by_sector(args, result):
    if not isinstance(result, dict):
        return
    features = _arg(args, "features", 0) or []
    names = {_get(f, "name") for f in features}
    if "SC_STRAIGHT_LINE" not in names:
        return
    epsg = _arg(args, "epsg")
    line = next((f for f in features if _get(f, "name") == "SC_STRAIGHT_LINE"), None)
    expected = _polyline_len_km(line, epsg) if epsg is not None else 0.0
    got = float(max(result.values())) if result else 0.0
    emit(
        "WATER.SHARE.LINE",
        req=["REQ-0002"],
        detail={
            "case": "straight",
            "length_ok": abs(got - expected) <= 0.02,
            "got": got,
            "expected": expected,
        },
    )


def prove_trim_water(args, result):
    objects = _arg(args, "objects", 0) or []
    ids_in = {_get(o, "id") for o in objects}
    if "r_near" not in ids_in:
        return
    kept_ids = {_get(o, "id") for o in (result or [])}
    emit(
        "PACK.TRIM",
        req=["REQ-0014"],
        detail={
            "r_near_kept": "r_near" in kept_ids,
            "r_far_dropped": "r_far" not in kept_ids,
            "lake_near_kept": "lake_near" in kept_ids,
            "lake_far_dropped": "lake_far" not in kept_ids,
            "culvert_far_dropped": "culvert_far" not in kept_ids,
            "river_far_conf_kept": "river_far_conf" in kept_ids,
        },
    )


def prove_prune(args, result):
    value = _arg(args, "value", 0)
    if not isinstance(value, dict):
        return
    required = {"tidal", "dem_reason", "closure_index", "foo", "empty_list"}
    if not required.issubset(set(value.keys())):
        return
    res = result if isinstance(result, dict) else {}
    emit(
        "PACK.PRUNE",
        req=["REQ-0015"],
        detail={
            "tidal_kept": ("tidal" in res and res.get("tidal") is None),
            "dem_reason_kept": ("dem_reason" in res and res.get("dem_reason") is None),
            "closure_kept": ("closure_index" in res and res.get("closure_index") is None),
            "foo_dropped": "foo" not in res,
            "empty_list_dropped": "empty_list" not in res,
        },
    )


def prove_write_water_geojson(args, result):
    path = _arg(args, "path", 0)
    if path is None:
        return
    p = Path(path)
    license_ok = False
    feature_count = 0
    geometry_ok = False
    try:
        payload = json.loads(p.read_text(encoding="utf-8"))
        license_ok = "ODbL" in str(payload.get("license", ""))
        features = payload.get("features") or []
        feature_count = len(features)
        if features:
            geom = features[0].get("geometry") or {}
            coords = geom.get("coordinates") or []
            geometry_ok = geom.get("type") == "LineString" and len(coords) >= 2
    except Exception:
        pass
    emit(
        "PACK.GEOJSON",
        req=["REQ-0013"],
        detail={
            "license_ok": bool(license_ok),
            "feature_count": feature_count,
            "geometry_ok": bool(geometry_ok),
        },
    )


def prove_build_pack(args, result):
    out_dir = args.get("out_dir") if isinstance(args, dict) else None
    if out_dir is None:
        return
    out = Path(out_dir)
    site_pack = out / "site_pack.json"
    rose = out / "figures" / "rose24.svg"
    horizon = out / "figures" / "horizon.svg"

    site_pack_exists = site_pack.exists()
    rose_exists = rose.exists()
    horizon_exists = horizon.exists()
    schema_ok = False
    attribution_present = False
    warnings_present = False

    if site_pack_exists:
        try:
            data = json.loads(site_pack.read_text(encoding="utf-8"))
            schema = data.get("schema", data.get("schema_id"))
            schema_ok = schema == "site_pack/1"
            attr = data.get("attribution") or []
            attribution_present = any("OpenStreetMap" in str(x) for x in attr)
            quality = data.get("quality") or {}
            warnings = quality.get("warnings") or []
            warnings_present = any("тест" in str(w) for w in warnings)
        except Exception:
            pass

    emit(
        "PACK.BUILT",
        req=["REQ-0013"],
        detail={
            "site_pack_exists": bool(site_pack_exists),
            "rose_exists": bool(rose_exists),
            "horizon_exists": bool(horizon_exists),
            "schema_ok": bool(schema_ok),
            "attribution_present": bool(attribution_present),
            "warnings_present": bool(warnings_present),
        },
    )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_resolve_tidal_by_reach": prove_tidal_reach,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:polygon_features": prove_polygon_features,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.water_pack:linear_water_by_sector": prove_linear_water_by_sector,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:write_water_geojson": prove_write_water_geojson,
    "geosite.pack:build_pack": prove_build_pack,
}
