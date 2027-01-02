from probe import emit

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def _mk(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def prove_merge(args, result):
    emit("MERGE.DONE", req=["REQ-0001"], detail={
        "count": len(result),
        "ways_total": sum(m.ways for m in result),
        "coords_total": sum(len(m.coords) for m in result),
        "names": [m.name for m in result],
    })


def prove_hidden(args, result):
    emit("HIDDEN.CHECK", req=["REQ-0002"], detail={
        "tunnel": water.is_hidden({"tunnel": "culvert"}),
        "covered": water.is_hidden({"covered": "yes"}),
        "underground": water.is_hidden({"location": "underground"}),
        "plain": water.is_hidden({"waterway": "river"}),
        "asked_tags": sorted(args["tags"].keys()),
        "result": result,
    })


def prove_loop(args, result):
    pts = args["pts"]
    emit("LOOP.DONE", req=["REQ-0003"], detail={
        "found": result is not None,
        "gap_m": None if result is None else result["gap_m"],
        "along_m": None if result is None else result["along_m"],
        "ratio": None if result is None else result["ratio"],
        "site_inside": None if result is None else result["site_inside"],
        "n_points": len(pts),
    })


def prove_confluences(args, result):
    vals = list(result.values())
    pair_found = bool(vals and all(vals))
    dists = [e["dist_m"] for lst in vals for e in lst]
    emit("CONFL.DONE", req=["REQ-0004"], detail={
        "pair_found": pair_found,
        "dist_min": min(dists) if dists else None,
        "n_lines": len(result),
    })


def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0005"], detail={"closure_null": True, "reason": "no_result"})
        return
    emit("MOUTH.DONE", req=["REQ-0005"], detail={
        "closure_index": result["closure_index"],
        "closure_null": result["closure_index"] is None,
        "reason": result["closure_reason"],
        "capped_sides": result["capped_sides"],
        "confidence": result["closure_confidence"],
        "width_m": result["width_m"],
        "left_hill_m": result["left_hill_m"],
        "right_hill_m": result["right_hill_m"],
    })


def prove_los(args, result):
    grid = args["grid"]
    start = args["start"]
    end = args["end"]
    z_start = grid.point_value(start[0], start[1])
    z_end = grid.point_value(end[0], end[1])
    emit("LOS.DONE", req=["REQ-0006"], detail={
        "start": [float(start[0]), float(start[1])],
        "end": [float(end[0]), float(end[1])],
        "result": result,
        "start_zero": bool(np.allclose(start, np.zeros(2))),
        "start_readable": not math.isnan(z_start),
        "end_readable": not math.isnan(z_end),
        "both_endpoints_readable": (not math.isnan(z_start)) and (not math.isnan(z_end)),
        "z_start": None if math.isnan(z_start) else float(z_start),
    })


def prove_flowshare(args, result):
    features = args["features"]
    grid = args["grid"]
    from geosite.water import to_utm
    readable = 0
    seen = 0
    for f in features:
        if f.kind not in {"river", "stream"} or len(f.coords) < 2:
            continue
        pts = to_utm([f.coords[0], f.coords[-1]], args["epsg"])
        z0 = grid.point_value(*pts[0])
        z1 = grid.point_value(*pts[1])
        seen += 1
        if not (math.isnan(z0) or math.isnan(z1)):
            readable += 1
    emit("FLOWSHARE.DONE", req=["REQ-0007"], detail={
        "share": result,
        "n_pieces_seen": seen,
        "n_readable": readable,
    })


def prove_between(args, result):
    emit("BETWEEN.DONE", req=["REQ-0008"], detail={
        "between": result.get("between_branches"),
        "pair_deg": result.get("pair_deg"),
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    emit("BEND.DONE", req=["REQ-0009"], detail={
        "bend": result.bend,
        "bend_kind": result.bend_kind,
        "curvature_radius_m": result.curvature_radius_m,
        "straight_at_site": result.straight_at_site,
        "nearest_m": result.nearest_m,
        "outflow_visible": result.outflow_visible,
        "flow_agree": result.flow_agree,
        "flow_ways_share": result.flow_ways_share,
        "kind": result.kind,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:is_hidden": prove_hidden,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:_line_of_sight": prove_los,
    "geosite.water:flow_convention_share": prove_flowshare,
    "geosite.water:site_between_branches": prove_between,
    "geosite.water:measure_feature": prove_measure_feature,
}
