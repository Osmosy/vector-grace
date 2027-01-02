from __future__ import annotations

from probe import emit


def _val(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped = int(result.get("capped_sides") or 0)
    width = float(result.get("width_m") or 0.0)
    left = float(result.get("left_hill_m") or 0.0)
    right = float(result.get("right_hill_m") or 0.0)
    enc = result.get("enclosure")
    idx = result.get("closure_index")

    if capped >= 2:
        expected_enc = None
        expected_idx = None
    else:
        half = width / 2.0
        if half <= 1.0:
            expected_enc = 99.0
            expected_idx = 1.0
        else:
            expected_enc = ((left + right) / 2.0) / half
            expected_idx = expected_enc / (1.0 + expected_enc)

    if expected_enc is None:
        enc_matches = enc is None
    else:
        enc_matches = enc is not None and abs(float(enc) - expected_enc) <= 0.002

    if expected_idx is None:
        idx_matches = idx is None
    else:
        idx_matches = idx is not None and abs(float(idx) - expected_idx) <= 0.002

    conf = result.get("closure_confidence")
    if capped > 0 or (enc is not None and float(enc) < 0.05):
        expected_conf = "low"
    elif enc is not None and float(enc) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    conf_matches = conf == expected_conf

    width_flag = bool(result.get("width_capped"))
    width_flag_matches = width_flag == (capped > 0)

    both_capped = capped >= 2
    both_capped_flat = bool(
        both_capped
        and idx is None
        and result.get("closure_reason") == "flat_valley"
    )
    flat_case_bad = bool(both_capped and not both_capped_flat)

    emit(
        "WATER.MOUTH",
        req=["REQ-0001"],
        detail={
            "capped_sides": capped,
            "width_m": width,
            "enclosure": enc,
            "closure_index": idx,
            "closure_confidence": conf,
            "width_capped": width_flag,
            "index_matches": bool(idx_matches),
            "enclosure_matches": bool(enc_matches),
            "confidence_matches": bool(conf_matches),
            "width_flag_matches": bool(width_flag_matches),
            "both_capped_flat": both_capped_flat,
            "flat_case_bad": flat_case_bad,
        },
    )


def prove_merge_by_name(args, result):
    if not result:
        return

    names = [str(_val(item, "name") or "") for item in result]

    if any("Loddon" in name for name in names):
        emit(
            "WATER.MERGE",
            req=["REQ-0007"],
            detail={
                "kind": "loddon",
                "count": len(result),
                "ways_total": sum(int(_val(item, "ways", 0) or 0) for item in result),
                "names": names,
            },
        )

    if any("Culverted Brook" in name for name in names):
        shares = [
            float(_val(item, "hidden_share"))
            for item in result
            if _val(item, "hidden_share") is not None
        ]
        emit(
            "WATER.MERGE",
            req=["REQ-0007"],
            detail={
                "kind": "culverted",
                "count": len(result),
                "hidden_share": max(shares) if shares else None,
                "names": names,
            },
        )


def prove_measure_feature(args, result):
    if result is None:
        return

    name = str(_val(result, "name") or "")

    if "Proof Loop" in name:
        loop = _val(result, "loop")
        is_dict = isinstance(loop, dict)
        present = is_dict and ("site_inside" in loop)
        value = bool(loop.get("site_inside")) if present else False
        emit(
            "WATER.LOOP",
            req=["REQ-0003"],
            detail={
                "name": name,
                "loop_present": loop is not None,
                "bend_kind": _val(result, "bend_kind"),
                "site_position": _val(result, "site_position"),
                "site_inside_present": bool(present),
                "site_inside_value": value,
            },
        )

    if "Proof Hidden" in name:
        emit(
            "WATER.FEATURE",
            req=["REQ-0002"],
            detail={
                "name": name,
                "kind": _val(result, "kind"),
                "visible": _val(result, "visible"),
                "hidden_share": _val(result, "hidden_share"),
            },
        )

    if name == "Proof Straight":
        in_m = _val(result, "in_mountain")
        out_m = _val(result, "out_mountain")
        curv = _val(result, "curvature_radius_m")
        bend_kind = _val(result, "bend_kind")
        curvature_ok = (curv is None) or (float(curv) > 5000.0)
        emit(
            "WATER.GEOM",
            req=["REQ-0008"],
            detail={
                "name": name,
                "nearest_m": _val(result, "nearest_m"),
                "straight_at_site": _val(result, "straight_at_site"),
                "curvature_radius_m": curv,
                "curvature_ok": bool(curvature_ok),
                "bend": _val(result, "bend"),
                "bend_kind": bend_kind,
                "crossings_2km": _val(result, "crossings_2km"),
                "in_mountain": in_m,
                "out_mountain": out_m,
                "in_out_distinct": bool(in_m is not None and out_m is not None and in_m != out_m),
            },
        )


def prove_measure_water(args, result):
    if not result:
        return

    for metric in result:
        name = str(_val(metric, "name") or "")
        if "Proof" not in name:
            continue

        dem_dir = _val(metric, "flow_dem_dir")
        osm_dir = _val(metric, "flow_osm_dir")
        obs_agree = _val(metric, "flow_agree")
        local_agree = None
        if dem_dir is not None and osm_dir is not None:
            local_agree = (dem_dir == osm_dir)

        local_matches = None
        if local_agree is not None:
            local_matches = (obs_agree == local_agree)

        emit(
            "WATER.FLOW",
            req=["REQ-0004", "REQ-0005", "REQ-0006"],
            detail={
                "name": name,
                "tidal": _val(metric, "tidal"),
                "tidal_null": _val(metric, "tidal") is None,
                "flow_rule": _val(metric, "flow_rule"),
                "flow_confidence": _val(metric, "flow_confidence"),
                "flow_chosen": _val(metric, "flow_chosen"),
                "flow_dem_dir": dem_dir,
                "flow_osm_dir": osm_dir,
                "flow_agree": obs_agree,
                "local_agree": local_agree,
                "local_agree_matches": local_matches,
                "flow_ways_share": _val(metric, "flow_ways_share"),
            },
        )


def prove_find_confluences(args, result):
    if not isinstance(result, dict) or not result:
        return

    main_key = None
    for key in result:
        if "Main" in str(key):
            main_key = key
            break
    if main_key is None:
        return

    entries = result.get(main_key) or []
    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0009"],
        detail={
            "count": len(entries),
            "has_dist": bool(entries) and all("dist_m" in item for item in entries),
            "has_mountain": bool(entries) and all("mountain" in item for item in entries),
            "keys": [str(k) for k in result],
        },
    )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:find_confluences": prove_find_confluences,
}
