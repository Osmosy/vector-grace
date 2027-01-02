from probe import emit

import math

import numpy as np

from geosite import water


def _min_gap_for_apart(pts, apart_m=1500.0):
    """Независимый пересчёт: минимальный разрыв среди пар с вдоль-русла ≥ apart_m."""
    pts = np.asarray(pts, dtype=float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    best = None
    for i in range(len(pts)):
        for j in range(i + 2, len(pts)):
            along = cum[j] - cum[i]
            if along < apart_m:
                continue
            gap = float(np.hypot(*(pts[i] - pts[j])))
            if best is None or gap < best:
                best = gap
    return best


def prove_detect_loop(args, result):
    pts = args.get("pts")
    if result is None or pts is None:
        return
    min_gap = _min_gap_for_apart(pts)
    gap = result.get("gap_m")
    gap_is_minimal = (
        min_gap is not None and gap is not None
        and abs(gap - round(min_gap, 1)) <= 1.0
    )
    site_inside = result.get("site_position") == "inside"
    emit("WATER.LOOP", req=["REQ-0001", "REQ-0002"], detail={
        "is_loop": bool(result.get("is_loop")),
        "site_inside": site_inside,
        "site_position": result.get("site_position"),
        "ratio": result.get("ratio"),
        "gap_m": gap,
        "gap_is_minimal": gap_is_minimal,
        "turn_deg": result.get("turn_deg"),
    })


def _independent_mouth_profile(grid, exit_pt, flow_pt, site_xy,
                               max_steps=60, step_m=50.0, rise_m=20.0):
    """Независимый пересчёт профиля по формуле из docs/calc/water_mouth.md:
    шаг 50 м, до 3 км в каждую сторону, борт — подъём на 20 м."""
    flow_dir = np.asarray(exit_pt, dtype=float) - np.asarray(flow_pt, dtype=float)
    norm = np.hypot(*flow_dir)
    if norm < 1e-6:
        return None
    flow_dir = flow_dir / norm
    perp = np.array([-flow_dir[1], flow_dir[0]])
    base = np.asarray(site_xy, dtype=float) + np.asarray(exit_pt, dtype=float)
    z0 = grid.point_value(base[0], base[1])
    if math.isnan(z0):
        return None
    widths, hills, capped = [], [], 0
    for sign in (1, -1):
        found = None
        top = 0.0
        for step in range(1, max_steps + 1):
            d = step * step_m
            p = base + perp * sign * d
            z = grid.point_value(p[0], p[1])
            if math.isnan(z):
                break
            top = max(top, float(z) - z0)
            if z - z0 > rise_m and found is None:
                found = d
        if found is None:
            capped += 1
            widths.append(max_steps * step_m)
        else:
            widths.append(found)
        hills.append(top)
    return {"width": widths[0] + widths[1], "capped": capped, "hills": hills}


def prove_water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m", 0.0)
    indep = _independent_mouth_profile(args.get("grid"), args.get("exit_pt"),
                                       args.get("flow_pt"), args.get("site_xy"))
    width_equals_found_plus_3000 = (
        indep is not None and abs(width - indep["width"]) <= 1.0
        and indep["capped"] == capped
    )
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    emit("WATER.MOUTH", req=["REQ-0003", "REQ-0004"], detail={
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "width_m": width,
        "width_equals_found_plus_3000": width_equals_found_plus_3000,
        "enclosure": enc,
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": conf,
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    emit("WATER.FEATURE", req=["REQ-0005", "REQ-0007", "REQ-0009", "REQ-0010"], detail={
        "name": result.name,
        "kind": result.kind,
        "hidden_share": result.hidden_share,
        "visible": result.visible,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "flow_chosen": result.flow_chosen,
        "flow_dem_dir": result.flow_dem_dir,
        "flow_osm_dir": result.flow_osm_dir,
        "outflow_visible": result.outflow_visible,
        "bend_kind": result.bend_kind,
        "loop": result.loop,
    })


def prove_merge_by_name(args, result):
    for line in result:
        emit("WATER.MERGE", req=["REQ-0006"], detail={
            "name": line.name,
            "lines": len(result),
            "ways": line.ways,
            "coords": len(line.coords),
        })


def prove_find_confluences(args, result):
    for key, items in result.items():
        dists = [it["dist_m"] for it in items]
        emit("WATER.CONFLUENCE_LIST", req=["REQ-0008"], detail={
            "key": key,
            "count": len(items),
            "sorted": dists == sorted(dists),
            "dists": dists,
        })


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
}
