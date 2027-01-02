"""Профверы: записи в лог по вызовам функций geosite. Код проекта не меняется.

Соглашение: поле со значением None не пишется в detail вовсе — «нет значения» и
«значение None» в пакете одно и то же, а условия {"exists": false} проверяют отсутствие.
"""

from probe import emit

import numpy as np


def _clean(detail: dict) -> dict:
    return {k: v for k, v in detail.items() if v is not None}


def prove_detect_loop(args, result):
    if result is None:
        emit("LOOP.DETECT", req=["REQ-0001"], detail={"result": "none"})
        return
    emit("LOOP.DETECT", req=["REQ-0001"], detail=_clean({
        "is_loop": bool(result.get("is_loop")),
        "turn_deg": result.get("turn_deg"),
        "area_k": result.get("area_k"),
        "ratio": result.get("ratio"),
        "site_position": result.get("site_position"),
    }))


def _isnan(v):
    return v is None or v != v


def prove_water_mouth(args, result):
    if result is None:
        return
    hill_is_max = None
    try:
        grid = args.get("grid")
        exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
        if grid is not None and result.get("_x") is not None:
            z0 = float(grid.point_value(result["_x"], result["_y"]))
            fdir = exit_pt - flow_pt
            n = float(np.hypot(*fdir))
            hill_is_max = True
            if n > 1e-6 and not _isnan(z0):
                fdir = fdir / n
                perp = np.array([-fdir[1], fdir[0]])
                for sign, claimed in ((1, result.get("left_hill_m")), (-1, result.get("right_hill_m"))):
                    best = 0.0
                    for step in range(1, 61):
                        z = grid.point_value(*(site_xy + exit_pt + perp * sign * step * 50.0))
                        if _isnan(z):
                            break
                        best = max(best, float(z) - z0)
                    if claimed is not None and best > claimed + 0.5:
                        hill_is_max = False
    except Exception:
        hill_is_max = None
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    conf = result.get("closure_confidence")
    if conf is not None:
        expected = ("low" if (capped > 0 or (enc is not None and enc < 0.05))
                    else ("high" if (enc or 0.0) >= 0.2 else "medium"))
    else:
        expected = None
    emit("MOUTH.DONE", req=["REQ-0002", "REQ-0003"], detail=_clean({
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "width_m": result.get("width_m"),
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "hill_is_profile_max": hill_is_max,
        "confidence_rule_ok": (conf == expected) if conf is not None else None,
    }))


def prove_measure_feature(args, result):
    if result is None:
        return
    detail = {
        "id": result.id,
        "name": result.name,
        "named": bool(result.name),
        "kind": result.kind,
        "visible": result.visible,
        "hidden_share": result.hidden_share,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "flow_dem_dir": result.flow_dem_dir,
        "flow_osm_dir": result.flow_osm_dir,
        "flow_agree": result.flow_agree,
    }
    if result.tidal is True and result.flow_dem_dir and result.flow_osm_dir \
            and result.flow_dem_dir != result.flow_osm_dir:
        emit("FLOW.CONFLICT", req=["REQ-0006"], detail={
            "tidal": True, "rule": result.flow_rule,
            "name": result.name, "dem": result.flow_dem_dir, "osm": result.flow_osm_dir,
        })
    emit("WATER.MEASURED", req=["REQ-0004", "REQ-0006", "REQ-0011"], detail=_clean(detail))


def prove_merge_by_name(args, result):
    lines = result or []
    emit("MERGE.GROUP", req=["REQ-0005"], detail={
        "lines": len(lines),
        "keys": [l.key for l in lines],
    })
    if lines:
        keys = [l.key for l in lines]
        uids = [l.uid for l in lines]
        emit("MERGE.UIDS", req=["REQ-0005"], detail={
            "unique": len(set(uids)) == len(uids),
            "same_key": len(set(keys)) == 1,
        })


def prove_find_confluences(args, result):
    for key, items in (result or {}).items():
        dists = [it["dist_m"] for it in items]
        emit("CONFLUENCE.LINE", req=["REQ-0007"], detail={
            "key": key,
            "count": len(items),
            "distinct_distances": len(set(dists)),
            "sorted": dists == sorted(dists),
            "far_chunk_has_confluence": len(items) > 0,
        })


def prove_clip_near(args, result):
    limit = float(args.get("limit_m", 0.0))
    err = 0.0
    for piece in (result or []):
        for pt in (piece[0], piece[-1]):
            err = max(err, abs(float(np.hypot(pt[0], pt[1])) - limit))
    emit("CLIP.NEAR", req=["REQ-0008"], detail={
        "limit_m": limit, "pieces": len(result or []),
        "boundary_error_m": err,
    })


def prove_relation_ways(args, result):
    ids = [el.get("id") for el in (result or [])]
    emit("RELATION.WAYS", req=["REQ-0008"], detail={
        "kept_ids": ids,
        "dropped_ids": [i for i in (1, 2) if i not in ids],
    })


def prove_one_entry_per_name(args, result):
    # независимая сверка: hidden_share записи = максимум hidden_share её кусков-входов
    inputs = args.get("metrics") or []
    for m in (result or []):
        key = m.name or m.id
        shares = [x.hidden_share for x in inputs
                  if (x.name or x.id) == key and x.hidden_share is not None]
        is_max = (m.hidden_share == max(shares)) if shares else None
        emit("ONE.PER.NAME", req=["REQ-0009"], detail=_clean({
            "name": m.name, "pieces": m.pieces,
            "hidden_share": m.hidden_share,
            "hidden_share_is_max": is_max,
        }))


def prove_hydro_site_reach(args, result):
    if not result:
        return
    emit("HYDRO.REACH", req=["REQ-0010"], detail=_clean({
        "order": result.get("order"),
        "discharge_m3s": result.get("discharge_m3s"),
        "distance_m": result.get("distance_m"),
        "channels_within_km": result.get("channels_within_km"),
        "source": result.get("source"),
    }))


def prove_hydro_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach")
    warnings = result or []
    for m in metrics:
        detail = {
            "name": m.name,
            "order": m.order,
            "discharge_m3s": m.discharge_m3s,
            "refused": bool(warnings) and m.order is None and reach is not None,
            "warning_has_site_hydro": any("site.hydro" in w for w in warnings),
            "warning_has_hydrorivers": any("HydroRIVERS" in w for w in warnings),
        }
        emit("HYDRO.ASSIGN", req=["REQ-0010"], detail=_clean(detail))


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
}
