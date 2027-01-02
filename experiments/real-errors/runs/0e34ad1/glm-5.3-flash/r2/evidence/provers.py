"""Provers: снимают записи с готовых ответов функций geosite.water.

Метку сценария берём из args["feature"].scenario — тесты кладут её на объект заранее,
чтобы записи разных вызовов можно было различать.
"""

from probe import emit


def _sc(feature):
    return getattr(feature, "scenario", None)


def prove_merge(args, result):
    lines = result if isinstance(result, list) else []
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "lines": len(lines),
        "ways0": lines[0].ways if lines else None,
        "points0": len(lines[0].coords) if lines else None,
        "ways1": lines[1].ways if len(lines) > 1 else None,
        "points1": len(lines[1].coords) if len(lines) > 1 else None,
        "ways2": lines[2].ways if len(lines) > 2 else None,
    })


def prove_measure_feature(args, result):
    scenario = _sc(args.get("feature"))
    if result is None:
        emit("WATER.FEATURE", req=["REQ-0009"], detail={"scenario": scenario, "skipped": True})
        return
    mouth = result.water_mouth or {}
    loop = result.loop or {}
    detail = {
        "scenario": scenario,
        "id": result.id,
        "kind": result.kind,
        "nearest_m": result.nearest_m,
        "in_mountain": result.in_mountain,
        "out_mountain": result.out_mountain,
        "bend": result.bend,
        "bend_none": result.bend is None,
        "curvature_radius_m": result.curvature_radius_m,
        "straight_at_site": result.straight_at_site,
        "outflow_visible": result.outflow_visible,
        "flow_chosen": result.flow_chosen,
        "flow_ways_share": result.flow_ways_share,
        "flow_agree": result.flow_agree,
        "mouth_width_m": mouth.get("width_m"),
        "mouth_closure": mouth.get("closure_index"),
        "mouth_left_hill_m": mouth.get("left_hill_m"),
        "mouth_right_hill_m": mouth.get("right_hill_m"),
        "mouth_width_capped": mouth.get("width_capped"),
        "loop_none": result.loop is None,
        "loop_site_inside": loop.get("site_inside"),
        "loop_along_m": loop.get("along_m"),
        # частично скрытая вода: у исходных кусков были и culvert, и открытые
        "partially_hidden": bool(getattr(args.get("feature"), "mixed_hidden", False)),
    }
    emit("WATER.FEATURE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0006",
                               "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010"], detail=detail)


def prove_find_confluences(args, result):
    features = args.get("features") or []
    scenario = _sc(features[0]) if features else None
    named = [getattr(f, "name", None) for f in features]
    named = [n for n in named if n]
    same_name = len(set(named)) < len(named)
    entries = []
    for v in result.values():
        entries.extend(v)
    detail = {
        "scenario": scenario,
        "pair": len(entries),
        "self_merge": bool(same_name and entries),
        "dist_m": entries[0]["dist_m"] if entries else None,
        "mountain": entries[0]["mountain"] if entries else None,
    }
    emit("WATER.CONFLUENCE", req=["REQ-0005"], detail=detail)


def prove_flow_convention_share(args, result):
    emit("WATER.FLOWSHARE", req=["REQ-0010"], detail={"share": result})


def prove_measure_water(args, result):
    ms = result if isinstance(result, list) else []
    ok_order = all(ms[i].nearest_m <= ms[i + 1].nearest_m for i in range(len(ms) - 1))
    emit("WATER.LIST", req=["REQ-0009"], detail={
        "scenario": _sc(args.get("payload")) if args.get("payload") is not None else None,
        "count": len(ms),
        "first_nearest_lte_second": ok_order,
        "nearest_values": [m.nearest_m for m in ms],
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:measure_water": prove_measure_water,
}
