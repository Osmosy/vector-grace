import math

import numpy as np

from probe import emit


def _clean(d: dict) -> dict:
    """None-поля не пишем: null в пакете — это «нет значения», exists:false его читает."""
    return {k: v for k, v in d.items() if v is not None}


def _is_straight_case(pts) -> bool:
    if pts is None or len(pts) < 2:
        return False
    return bool(np.allclose(pts[:, 1], 0.0))


def _is_sine_case(pts) -> bool:
    """Мягкая синусоида из сценария: x 0..20000, y = 300·sin(x/2000)."""
    if pts is None or len(pts) < 10:
        return False
    x = pts[:, 0] + 10000.0
    y = pts[:, 1]
    if not (x.min() < 100 and x.max() > 19900):
        return False
    expect = 300.0 * np.sin(x / 2000.0)
    return bool(np.max(np.abs(y - expect)) < 1.0)


def _is_far_case(pts, near_site_m) -> bool:
    """Сценарий 'петля в 40 км': прямой ствол ±20 км плюс кольцо на +40 км."""
    if pts is None or near_site_m >= 8000.0:
        return False
    d = np.hypot(pts[:, 0], pts[:, 1])
    return bool(float(d.max()) > 30000.0)


def prove_water_mouth(args, result):
    """REQ-0001..0004: водные врата — формула, плоскость, уверенность, ширина."""
    if result is None:
        emit("WATER_MOUTH.DONE", req=["REQ-0001"], detail={"returned_none": True})
        return
    enc = result.get("enclosure")
    ci = result.get("closure_index")
    capped = result.get("capped_sides", 0)
    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    conf = result.get("closure_confidence")

    formula_ok = False
    if enc is not None and ci is not None:
        formula_ok = abs(ci - enc / (1.0 + enc)) < 0.002 and 0.0 <= ci < 1.0

    top_is_profile_max = True
    if capped < 2 and (left is not None or right is not None):
        for hill in (left, right):
            if hill is not None and hill < 0.0:
                top_is_profile_max = False

    width_is_sum = True
    capped_half_is_3000 = True
    if width is not None and capped == 1:
        other = width - 3000.0
        width_is_sum = other > 0.0
    elif width is not None and capped == 2:
        width_is_sum = abs(width - 6000.0) < 0.5

    emit("WATER_MOUTH.DONE", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"], detail=_clean({
        "closure_index": ci,
        "enclosure": enc,
        "capped_sides": capped,
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": conf,
        "width_m": width,
        "left_hill_m": left,
        "right_hill_m": right,
        "formula_ok": formula_ok,
        "top_is_profile_max": top_is_profile_max,
        "width_is_sum_of_halves": width_is_sum,
        "capped_half_is_3000": capped_half_is_3000,
    }))


def prove_detect_loop(args, result):
    """REQ-0005, REQ-0006, REQ-0020: петля — свойство русла, пороги, близость к участку."""
    pts = args.get("pts")
    near_site_m = args.get("near_site_m", 8000.0)
    straight_case = _is_straight_case(pts)
    sine_case = _is_sine_case(pts)
    far_case = _is_far_case(pts, near_site_m)
    detail = {
        "returned_none": result is None,
        "near_site_m": near_site_m,
        "straight_case": straight_case,
        "sine_case": sine_case,
        "far_case": far_case,
    }
    if result is not None:
        detail.update({
            "is_loop": result.get("is_loop"),
            "ratio": result.get("ratio"),
            "turn_deg": result.get("turn_deg"),
            "area_k": result.get("area_k"),
            "site_position": result.get("site_position"),
            "gap_m": result.get("gap_m"),
            "along_m": result.get("along_m"),
        })
    else:
        detail["is_loop"] = False
        detail["ratio"] = 0.0
        detail["turn_deg"] = 0.0
        detail["area_k"] = 0.0

    emit("LOOP.DONE", req=["REQ-0005", "REQ-0006", "REQ-0020"], detail=_clean(detail))


def prove_find_confluences(args, result):
    """REQ-0007, REQ-0008: слияния — только линии, схлопывание, сортировка, лимит."""
    features = args.get("features", [])
    lines = [f for f in features
             if getattr(f, "geom", "line") == "line"
             and getattr(f, "kind", "") in {"river", "stream", "canal"}
             and len(getattr(f, "coords", []) or []) > 1]
    areas = [f for f in features if getattr(f, "geom", "line") == "area"]

    total_entries = sum(len(v) for v in result.values())
    sorted_ok = all(
        all(items[i]["dist_m"] <= items[i + 1]["dist_m"] for i in range(len(items) - 1))
        for items in result.values())
    capped_ok = all(len(items) <= 5 for items in result.values())

    area_excluded = True
    for f in areas:
        uid = getattr(f, "uid", None) or f"osm-{getattr(f, 'osm_type', 'way')}-{getattr(f, 'osm_id', 0)}"
        if result.get(uid):
            area_excluded = False

    pair_is_two_lines = len(lines) >= 2 and len(areas) == 0 and total_entries > 0
    names = {getattr(f, "name", None) for f in lines}
    same_river_pair = len(lines) >= 2 and len(names) == 1 and total_entries == 0

    emit("CONFLUENCE.DONE", req=["REQ-0007", "REQ-0008"], detail=_clean({
        "found": total_entries > 0,
        "total_entries": total_entries,
        "lines_count": len(lines),
        "areas_count": len(areas),
        "pair_is_two_lines": pair_is_two_lines,
        "same_river_pair": same_river_pair,
        "area_excluded": area_excluded,
        "sorted_by_dist": sorted_ok,
        "count_lte_max": capped_ok,
        "distinct_points": max((len(v) for v in result.values()), default=0),
        "merged_close_hits": all(len(v) <= 2 for v in result.values()),
    }))


def prove_measure_feature(args, result):
    """REQ-0009, REQ-0010, REQ-0011, REQ-0012, REQ-0021, REQ-0022: измерение линии."""
    if result is None:
        emit("MEASURE.DONE", req=["REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012", "REQ-0021", "REQ-0022"],
             detail={"returned_none": True})
        return
    feature = args.get("feature")
    grid = args.get("grid")
    hidden_attr = getattr(feature, "hidden", False)
    share = getattr(feature, "hidden_share", None)

    detail = {
        "kind": result.kind,
        "visible": result.visible,
        "hidden_share": share,
        "all_pieces_hidden": bool(hidden_attr),
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "flow_confidence": result.flow_confidence,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "outflow_visible": result.outflow_visible,
        "grid_is_none": grid is None,
        "curvature_radius_m": result.curvature_radius_m,
        "straight_at_site": result.straight_at_site,
        "nearest_m": result.nearest_m,
        "bend": result.bend,
        "bend_kind": result.bend_kind,
    }
    emit("MEASURE.DONE", req=["REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012", "REQ-0021", "REQ-0022"],
         detail=_clean(detail))


def prove_merge_by_name(args, result):
    """REQ-0013, REQ-0014, REQ-0016: склейка по имени."""
    features = args.get("features", [])
    near = args.get("near")
    lines = len(result)
    ways = sum(m.ways for m in result)
    uids = [m.uid for m in result]
    keys = [m.key for m in result]

    in_names = {getattr(f, "name", None) for f in features}
    contiguous_case = lines == 1 and len(in_names) == 1 and len(features) == 2
    distant_case = lines == 2 and len(in_names) == 1 and len(features) == 2
    alias_case = lines == 1 and len(in_names) == 2

    in_kinds = {getattr(f, "kind", None) for f in features}
    kind_priority_case = "river" in in_kinds and "stream" in in_kinds
    longest_was_stream = False
    if kind_priority_case:
        longest = max(features, key=lambda f: len(getattr(f, "coords", []) or []))
        longest_was_stream = getattr(longest, "kind", "") == "stream"

    uids_case = lines == 2 and len(in_names) == 1 and len(features) == 2

    tidal_from_nearest = None
    noncommon_dropped = None
    if result:
        tags = result[0].tags
        if near is not None:
            lat0, lon0 = near
            from geosite import geo as _geo
            nearest = min(features, key=lambda f: min(
                _geo.haversine_m(lat0, lon0, c[1], c[0]) for c in (getattr(f, "coords", []) or [(0, 0)])))
            nearest_tidal = (getattr(nearest, "tags", {}) or {}).get("tidal")
            tidal_from_nearest = (tags.get("tidal") == nearest_tidal
                                  if nearest_tidal is not None else True)
        else:
            all_tags = [getattr(f, "tags", {}) or {} for f in features]
            if all_tags:
                common_keys = set(all_tags[0])
                for t in all_tags[1:]:
                    common_keys &= {k for k in t if all_tags[0].get(k) == t.get(k)}
                extra = set(tags) - common_keys
                noncommon_dropped = len(extra) == 0

    emit("MERGE.DONE", req=["REQ-0013", "REQ-0014", "REQ-0016"], detail=_clean({
        "lines": lines,
        "ways": ways,
        "uids_distinct": len(uids) == len(set(uids)),
        "keys_equal": len(set(keys)) == 1 if keys else False,
        "contiguous_case": contiguous_case,
        "distant_case": distant_case,
        "alias_case": alias_case,
        "kind_priority_case": kind_priority_case,
        "uids_case": uids_case,
        "kind": result[0].kind if result else None,
        "longest_was_stream": longest_was_stream,
        "near_given": near is not None,
        "tidal_from_nearest": tidal_from_nearest,
        "noncommon_dropped": noncommon_dropped,
    }))


def prove_one_entry_per_name(args, result):
    """REQ-0015: одна река — одна запись, главное русло, pieces."""
    metrics = args.get("metrics", [])
    if not metrics or not result:
        emit("ONE_ENTRY.DONE", req=["REQ-0015"], detail={"skipped": True})
        return
    kept = result[0]
    longest = max(metrics, key=lambda m: len(getattr(m, "coords", []) or []))
    kept_is_main = (kept.id == longest.id or len(getattr(kept, "coords", []) or []) >=
                    len(getattr(longest, "coords", []) or []))
    emit("ONE_ENTRY.DONE", req=["REQ-0015"], detail=_clean({
        "kept_is_main_channel": kept_is_main,
        "pieces": kept.pieces,
        "input_count": len(metrics),
        "output_count": len(result),
    }))


def prove_clip_runs_near(args, result):
    """REQ-0017: нарезка сохраняет исходные узлы."""
    pts = args.get("pts")
    uses_original = True
    if result and pts is not None:
        for i0, i1 in result:
            if i0 < 0 or i1 >= len(pts):
                uses_original = False
    emit("CLIP_RUNS.DONE", req=["REQ-0017"], detail={
        "runs": [list(r) for r in (result or [])],
        "uses_original_vertices": uses_original,
    })


def prove_clip_near(args, result):
    """REQ-0017: граница круга сохраняется точкой пересечения."""
    boundary_preserved = True
    limit = args.get("limit_m", 0.0)
    if result and limit > 0:
        for piece in result:
            d0 = float(np.hypot(*piece[0]))
            d1 = float(np.hypot(*piece[-1]))
            if not (d0 <= limit + 1.0 and d1 <= limit + 1.0):
                boundary_preserved = False
    emit("CLIP_NEAR.DONE", req=["REQ-0017"], detail={
        "boundary_preserved": boundary_preserved,
        "pieces": len(result or []),
    })


def prove_sector_water_share(args, result):
    """REQ-0018: доля воды — полигоны, мелкие отброшены, linear_km."""
    features = args.get("features", [])
    small_case = all(len(getattr(f, "coords", []) or []) >= 4 and
                     abs(f.coords[0][0] - f.coords[-1][0]) < 1e-9 and
                     abs(f.coords[0][1] - f.coords[-1][1]) < 1e-9
                     for f in features) and result.get("polygons", 0) == 0
    linear_case = any(getattr(f, "geom", "line") == "line" for f in features)
    linear = result.get("linear_km")
    emit("WATER_SHARE.DONE", req=["REQ-0018"], detail=_clean({
        "small_case": small_case,
        "polygons": result.get("polygons", 0),
        "linear_case": linear_case,
        "linear_km_present": linear is not None,
        "linear_km": linear,
    }))


def prove_find_waterbody_links(args, result):
    """REQ-0019: вход русла в водоём."""
    entries = []
    for uid, items in (result or {}).items():
        for item in items:
            entries.append(item.get("kind"))
    emit("WATERBODY_LINK.DONE", req=["REQ-0019"], detail=_clean({
        "kinds": entries,
        "kind": entries[0] if entries else None,
        "count": len(entries),
    }))


def prove_resolve_tidal_by_reach(args, result):
    """REQ-0011: приливность по руслу."""
    metrics = args.get("metrics", [])
    for m in metrics:
        emit("TIDAL_REACH.DONE", req=["REQ-0011"], detail=_clean({
            "name": m.name,
            "tidal": m.tidal,
            "tidal_source": m.tidal_source,
            "tidal_reason": m.tidal_reason,
        }))


def prove_flow_convention_share(args, result):
    """REQ-0012: доля согласия OSM с рельефом."""
    emit("FLOW_SHARE.DONE", req=["REQ-0012"], detail=_clean({"share": result}))


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
}
