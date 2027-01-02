"""Профировщики: пишут записи в лог после вызовов функций geosite.

Каждая функция получает args (словарь аргументов вызова) и result (готовый ответ).
Сверка ответа с входом делается здесь, независимым от кода проекта путём.

Важно: функции проекта вызываются ровно с их сигнатурой — никаких лишних
keyword-аргументов (сценарий и т.п.), иначе вызов падает с TypeError и записей
не бывает вовсе. Сценарий, где он нужен, профировщик выводит сам из входа и
ответа (имена рек, геометрия, поля ответа).
"""

from probe import emit

import math


# --- REQ-0001: склейка по имени ---

def prove_merge(args, result):
    features = args.get("features") or []
    anonymous = all(getattr(f, "name", None) is None for f in features)
    lines = result or []
    names = [getattr(m, "name", None) for m in lines]
    emit("WATER.MERGE.SUM", req=["REQ-0001"],
         detail={"lines": len(lines),
                 "anonymous": anonymous,
                 "names0": names[0] if names else None,
                 "names": names[:4]})
    for m in lines:
        emit("WATER.MERGE.LINE", req=["REQ-0001"],
             detail={"name": getattr(m, "name", None),
                     "key": getattr(m, "key", None),
                     "ways": getattr(m, "ways", None),
                     "coords": len(getattr(m, "coords", []) or [])})


# --- REQ-0002: водные врата ---

def prove_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0002"], detail={"none": True})
        return
    enc = result.get("enclosure")
    ci = result.get("closure_index")
    formula_ok = None
    if enc is not None and ci is not None:
        formula_ok = abs(ci - enc / (1.0 + enc)) < 0.002
    emit("WATER.MOUTH", req=["REQ-0002"],
         detail={"closure_index": ci,
                 "closure_index_null": result.get("closure_index") is None,
                 "closure_reason": result.get("closure_reason"),
                 "closure_confidence": result.get("closure_confidence"),
                 "capped_sides": result.get("capped_sides"),
                 "width_m": result.get("width_m"),
                 "enclosure": enc,
                 "formula_ok": formula_ok})


# --- REQ-0003 / REQ-0007#C3: измерение объекта воды ---

def prove_feature(args, result):
    if result is None:
        emit("WATER.FEATURE", req=["REQ-0003"], detail={"none": True})
        return
    emit("WATER.FEATURE", req=["REQ-0003", "REQ-0007"],
         detail={"kind": result.kind,
                 "visible": result.visible,
                 "hidden_share": result.hidden_share,
                 "tidal": result.tidal,
                 "tidal_source": result.tidal_source,
                 "nearest_m": result.nearest_m,
                 "flow_rule": result.flow_rule})


# --- REQ-0004: петля ---

def prove_loop(args, result):
    pts = args.get("pts")
    near_site_m = args.get("near_site_m")
    if near_site_m is None:
        near_site_m = 8000.0
    near_points = 0
    if pts is not None and len(pts):
        import numpy as np
        d = np.hypot(np.asarray(pts)[:, 0], np.asarray(pts)[:, 1])
        near_points = int((d <= float(near_site_m)).sum())
    if result is None:
        emit("WATER.LOOP", req=["REQ-0004"],
             detail={"none": True, "near_points": near_points})
        return
    emit("WATER.LOOP", req=["REQ-0004"],
         detail={"is_loop": result.get("is_loop"),
                 "ratio": result.get("ratio"),
                 "turn_deg": result.get("turn_deg"),
                 "area_k": result.get("area_k"),
                 "site_position": result.get("site_position"),
                 "gap_m": result.get("gap_m"),
                 "along_m": result.get("along_m"),
                 "near_points": near_points})


# --- REQ-0011: уверенность петли ---

def prove_loop_conf(args, result):
    margin, confidence = result
    worst = min(margin.values())
    expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    turn = args.get("turn_deg")
    # сценарий выводится из входа: пороговый вызов — с поворотом 181°, просторный — 270°
    scenario = "threshold" if (turn is not None and turn < 200.0) else "spacious"
    emit("WATER.LOOP_CONF", req=["REQ-0011"],
         detail={"scenario": scenario,
                 "margin": margin,
                 "confidence": confidence,
                 "worst": worst,
                 "worst_ok": expected == confidence})


# --- REQ-0005: слияния ---

def prove_confluences(args, result):
    features = args.get("features") or []
    area_participant = any(getattr(f, "geom", "line") == "area" for f in features)
    names = {getattr(f, "name", None) for f in features}
    if len(names) <= 1:
        scenario = "same_river"
    elif "C" in names:
        scenario = "zigzag"
    else:
        scenario = "cross"
    total = sum(len(v) for v in (result or {}).values())
    emit("WATER.CONFLUENCE", req=["REQ-0005"],
         detail={"scenario": scenario,
                 "total": total,
                 "area_participant": area_participant,
                 "lines": len(features)})


# --- REQ-0006: одна запись на имя ---

def prove_one_entry(args, result):
    import numpy as np
    from geosite.water import to_utm

    metrics = args.get("metrics") or []
    sx = args.get("site_xy")
    sx = np.zeros(2) if sx is None else np.asarray(sx)
    epsg = args.get("epsg")
    epsg = 32630 if epsg is None else epsg
    radius = args.get("radius_m")
    radius = 8000.0 if radius is None else float(radius)

    def coverage(m):
        coords = getattr(m, "coords", None) or []
        if len(coords) < 2:
            return 0.0
        pts = to_utm(coords, epsg) - sx
        total = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            if float(np.hypot(*((a + b) / 2.0))) <= radius:
                total += float(np.hypot(*(b - a)))
        return total

    kept = result[0] if result else None
    best = None
    best_cov = -1.0
    for m in metrics:
        c = coverage(m)
        if c > best_cov:
            best_cov, best = c, m
    emit("WATER.ONE_ENTRY", req=["REQ-0006"],
         detail={"count": len(result or []),
                 "kept_id": getattr(kept, "id", None),
                 "kept_nearest_m": getattr(kept, "nearest_m", None),
                 "kept_is_main": (kept is best) if kept is not None else None,
                 "pieces": getattr(kept, "pieces", None),
                 "coverages": [round(coverage(m), 1) for m in metrics]})


# --- REQ-0007: приливность по широкой выгрузке ---

def prove_tidal(args, result):
    for m in result or []:
        if getattr(m, "name", None) != "River Thames":
            continue
        reason = getattr(m, "tidal_reason", None)
        if reason == "no_wide_payload":
            scenario = "no_wide"
        elif m.tidal is True and m.tidal_source == "known_limit":
            scenario = "with_wide"
        else:
            scenario = None
        emit("WATER.TIDAL", req=["REQ-0007"],
             detail={"scenario": scenario,
                     "tidal": m.tidal,
                     "tidal_null": m.tidal is None,
                     "tidal_source": m.tidal_source,
                     "tidal_reason": reason,
                     "tidal_reason_null": reason is None})


# --- REQ-0008: HydroRIVERS ---

def prove_hydro_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach")
    along = aside = dock = far = None
    for m in metrics:
        name = (getattr(m, "name", None) or "")
        kind = getattr(m, "kind", None)
        if name == "Thames" and kind == "river":
            along = m
        elif name == "Fleet" and kind == "river":
            if reach and reach.get("scenario") == "disagree":
                far = m
            else:
                aside = m
        elif kind == "dock":
            dock = m
    warnings = list(result or [])
    scenario = "no_source" if reach is None else reach.get("scenario")
    emit("HYDRO.ASSIGN", req=["REQ-0008"],
         detail={"scenario": scenario,
                 "along_order": along.order if along else None,
                 "aside_order_null": (aside.order is None) if aside else None,
                 "dock_order_null": (dock.order is None) if dock else None,
                 "far_order_null": (far.order is None) if far else None,
                 "order_null": all(getattr(m, "order", None) is None for m in metrics) if metrics else None,
                 "warning_has_site_hydro": any("site.hydro" in w for w in warnings),
                 "warning_has_hydrorivers": any("HydroRIVERS" in w for w in warnings),
                 "warnings": warnings[:2]})


# --- REQ-0009: окно склейки ---

def prove_clip(args, result):
    limit = args.get("limit_m")
    pieces = result or []
    first_ok = last_ok = False
    if pieces and limit:
        first_ok = abs(float(math.hypot(*pieces[0][0])) - limit) < 1.0
        last_ok = abs(float(math.hypot(*pieces[0][-1])) - limit) < 1.0
    emit("WATER.CLIP", req=["REQ-0009"],
         detail={"pieces": len(pieces),
                 "first_on_circle": first_ok,
                 "last_on_circle": last_ok,
                 "limit_m": limit})


def prove_clip_runs(args, result):
    runs = [list(r) for r in (result or [])]
    emit("WATER.CLIP_RUNS", req=["REQ-0009"],
         detail={"runs": runs, "runs0": runs[0] if runs else None})


# --- REQ-0010: обрезка пакета и сводка ---

def prove_trim(args, result):
    objects = args.get("objects") or []
    kept = {getattr(o, "id", None) for o in (result or [])}
    for o in objects:
        emit("PACK.TRIM.OBJ", req=["REQ-0010"],
             detail={"id": getattr(o, "id", None),
                     "kind": getattr(o, "kind", None),
                     "nearest_m": getattr(o, "nearest_m", None),
                     "kept": getattr(o, "id", None) in kept})


def prove_summary(args, result):
    all_objects = args.get("all_objects") or []
    kept = args.get("kept") or []
    emit("PACK.SUMMARY", req=["REQ-0010"],
         detail={"total": result.get("total"),
                 "kept_in_summary": result.get("kept"),
                 "total_gt_kept": (result.get("total") or 0) > (result.get("kept") or 0),
                 "len_all": len(all_objects), "len_kept": len(kept)})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:measure_feature": prove_feature,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:loop_confidence": prove_loop_conf,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:_resolve_tidal_by_reach": prove_tidal,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.pack:trim_water": prove_trim,
    "geosite.pack:water_summary": prove_summary,
    "geosite.hydro:assign": prove_hydro_assign,
}
