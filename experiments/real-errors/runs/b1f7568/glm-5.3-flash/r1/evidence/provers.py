from probe import emit

import importlib
import inspect


def _named(target, args):
    """Привязать аргументы вызова к именам параметров функции.

    Проба отдаёт словарь аргументов; имена берём из сигнатуры самой функции —
    другим путём, чем код.
    """
    if "args" in args or "kwargs" in args:
        module_name, func_name = target.split(":")
        func = getattr(importlib.import_module(module_name), func_name)
        ba = inspect.signature(func).bind(*args.get("args", ()), **args.get("kwargs", {}))
        ba.apply_defaults()
        return dict(ba.arguments)
    return dict(args)


def prove_mountain_bounds(args, result):
    named = _named("geosite.geo:mountain_bounds", args)
    mountain = next((v for v in named.values() if isinstance(v, str)), None)
    pair = list(result) if isinstance(result, (tuple, list)) else []
    if len(pair) == 2:
        a, b = float(pair[0]), float(pair[1])
        span_cw = (b - a) % 360.0
        span_ccw = (a - b) % 360.0
        span = min(span_cw, span_ccw)
        # середина меньшей дуги — центр сектора; нормализуем к (-180, 180]
        if span_cw <= span_ccw:
            center = (a + span_cw / 2.0) % 360.0
        else:
            center = (b + span_ccw / 2.0) % 360.0
        if center > 180.0:
            center -= 360.0
        emit("MOUNT.BOUNDS", req=["REQ-0001"],
             detail={"mountain": mountain, "from_deg": a, "to_deg": b,
                     "span_deg": float(span), "center_deg": float(center)})


def prove_loop_confidence(args, result):
    named = _named("geosite.water:loop_confidence", args)
    margins, confidence = result
    worst = min(margins.values())
    emit("LOOP.CONF", req=["REQ-0002"],
         detail={"ratio": float(named["ratio"]), "turn_deg": float(named["turn_deg"]),
                 "area_k": float(named["area_k"]),
                 "margin_ratio": float(margins.get("ratio", 0.0)),
                 "worst": float(worst), "confidence": confidence})


def prove_water_mouth(args, result):
    m = result
    if m is None:
        return
    emit("MOUTH.DONE", req=["REQ-0003"],
         detail={"capped_sides": m.get("capped_sides"),
                 "width_capped": m.get("width_capped"),
                 "width_m": m.get("width_m"),
                 "closure_index": m.get("closure_index"),
                 "closure_reason": m.get("closure_reason"),
                 "enclosure": m.get("enclosure"),
                 "closure_confidence": m.get("closure_confidence")})


def prove_measure_feature(args, result):
    m = result
    if m is None:
        return
    detail = {
        "name": m.name, "kind": m.kind, "visible": m.visible,
        "hidden_share": m.hidden_share, "tidal": m.tidal,
        "tidal_source": m.tidal_source, "tidal_reason": m.tidal_reason,
        "flow_rule": m.flow_rule, "flow_chosen": m.flow_chosen,
        "flow_confidence": m.flow_confidence,
        "in_mountain": m.in_mountain, "out_mountain": m.out_mountain,
        "same_mountain_reason": m.same_mountain_reason,
        "length_2km_m": m.length_2km_m,
        "crossing_angle_deg": m.crossing_angle_deg,
    }
    emit("WATER.FEATURE", req=["REQ-0004", "REQ-0005", "REQ-0006", "REQ-0009"], detail=detail)
    if m.same_mountain_reason is not None or (m.in_mountain and m.in_mountain == m.out_mountain):
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0004"], detail=detail)


def prove_merge_by_name(args, result):
    lines = result
    if not lines:
        return
    emit("MERGE.DONE", req=["REQ-0007"],
         detail={"lines": len(lines), "ways": lines[0].ways, "kind": lines[0].kind,
                 "names": sorted((l.name or "") for l in lines)})
    if len(lines) > 1:
        same_key = len({l.key for l in lines}) < len(lines)
        diff_uid = len({l.uid for l in lines}) == len(lines)
        emit("MERGE.UID", req=["REQ-0007"],
             detail={"same_key": same_key, "diff_uid": diff_uid})


def prove_one_entry(args, result):
    kept = result
    named = _named("geosite.water:_one_entry_per_name", args)
    inputs = named.get("_inputs") or []
    emit("WATER.ONE_ENTRY", req=["REQ-0008"],
         detail={"kept": len(kept),
                 "pieces": kept[0].pieces if kept else None,
                 "kept_nearest_m": kept[0].nearest_m if kept else None,
                 "inputs_nearest": sorted(m.nearest_m for m in inputs)})


def prove_resolve_tidal_by_reach(args, result):
    named = _named("geosite.water:_resolve_tidal_by_reach", args)
    metrics = named["metrics"]
    for m in metrics:
        if getattr(m, "name", None) and (getattr(m, "tidal_source", None) == "known_limit"
                                         or getattr(m, "tidal_reason", None) == "no_wide_payload"):
            emit("TIDAL.RESOLVE", req=["REQ-0009"],
                 detail={"tidal": m.tidal, "tidal_source": m.tidal_source,
                         "tidal_reason": m.tidal_reason, "name": m.name})


def prove_find_confluences(args, result):
    res = result
    total = sum(len(v) for v in res.values())
    max_dist = max((item["dist_m"] for items in res.values() for item in items), default=None)
    emit("CONFL.DONE", req=["REQ-0010"],
         detail={"total": total, "max_dist": max_dist})


def prove_model_facing(args, result):
    facing, why = result
    named = _named("geosite.cli:_model_facing", args)
    measured = named["measured"]
    best = max(measured["sectors"], key=lambda s: s["rings"][2]["max_rel_elev_m"])
    hill = best["mountain"]
    from geosite import geo
    center = (geo.MOUNTAINS.index(hill) * 15.0) % 360.0
    emit("AXIS.MODEL", req=["REQ-0011"],
         detail={"facing_deg": float(facing), "hill_mountain": hill,
                 "hill_center_deg": center, "source": "model"})


def prove_trim_water(args, result):
    named = _named("geosite.pack:trim_water", args)
    inputs, kept = named["objects"], result
    def kept_by(name):
        for m in inputs:
            if m.name == name:
                return any(k is m for k in kept)
        return None
    emit("TRIM.DONE", req=["REQ-0013"],
         detail={"river_near_kept": kept_by("NearRiver"),
                 "river_far_kept": kept_by("FarRiver"),
                 "dock_mid_kept": kept_by("MidDock"),
                 "stream_mid_kept": kept_by("MidStream")})


def prove_algo(args, result):
    from geosite import calibrate, climate, geocode, landcover, pack as pack_mod, sun, terrain, water
    expected = {
        "water": water.ALGO_VERSION, "terrain": terrain.ALGO_VERSION,
        "geocode": geocode.ALGO_VERSION, "climate": climate.ALGO_VERSION,
        "sun": sun.ALGO_VERSION, "landcover": landcover.ALGO_VERSION,
        "calibrate": calibrate.ALGO_VERSION, "pack": pack_mod.ALGO_VERSION,
    }
    emit("ALGO.CHECK", req=["REQ-0012"],
         detail={"pack_matches": pack_mod.ALGO.get("pack") == pack_mod.ALGO_VERSION,
                 "all_from_modules": pack_mod.ALGO == expected})


PROVE = {
    "geosite.geo:mountain_bounds": prove_mountain_bounds,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:build_pack": prove_algo,
}
