"""Проф provers: записи в лог для проверки требований из claims.json.

Каждая функция получает (args, result) — аргументы вызова и готовый ответ функции —
и сверяет ответ с входом сам, другим путём, чем код проекта. Все provers дешёвые:
никаких пересчётов геометрии и регрессий — только чтение готовых полей ответа.
"""
from __future__ import annotations

from probe import emit

# состояние для REQ-0008: был ли предыдущий ответ зеркала пустым
_LAST_ASK_EMPTY = {"value": False}


# ---------- REQ-0001: сборка мультиполигона отношения ----------

def prove_assemble_relation(args, result):
    pieces = len(result or [])
    rel_id = int((args.get("el") or {}).get("id") or 0)
    emit("WATERSHARE.RELATION_PIECES", req=["REQ-0001"],
         detail={"pieces": pieces, "relation_id": rel_id})


# ---------- REQ-0002 / REQ-0003: водные врата ----------

def prove_water_mouth(args, result):
    if not isinstance(result, dict) or "width_m" not in result:
        return
    emit("MOUTH.WIDTH", req=["REQ-0002"], detail={"width_m": result.get("width_m")})
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    capped = result.get("capped_sides", 0)
    # независимая проверка правила уверенности (другой путь, чем код)
    if enc is None:
        rule_ok = conf in (None, "low")
    elif enc < 0.05:
        rule_ok = conf == "low"
    elif enc >= 0.2:
        rule_ok = conf == "high"
    else:
        rule_ok = conf in ("medium", "low")
    emit("MOUTH.CONF", req=["REQ-0003"],
         detail={"enclosure": enc, "confidence": conf, "capped_sides": capped,
                 "rule_ok": bool(rule_ok)})


# ---------- REQ-0004: правило выбора water_share ----------

def prove_calibrate_choice(args, result):
    osm = float(args.get("osm", 0.0))
    wc = float(args.get("wc", 0.0))
    chosen = float(result)
    almost_blind = (osm < 0.005) or (wc >= 0.01 and osm < 0.25 * wc)
    if almost_blind:
        rule_ok = abs(chosen - wc) < 1e-9
    else:
        rule_ok = abs(chosen - osm) < 1e-9
    emit("CALIBRATE.CHOICE", req=["REQ-0004"],
         detail={"osm": osm, "wc": wc, "chosen": chosen, "almost_blind": almost_blind,
                 "rule_ok": bool(rule_ok)})


# ---------- REQ-0005 / REQ-0006: I-07b ----------

def prove_measure_feature(args, result):
    if result is None:
        return
    hidden_share = getattr(result, "hidden_share", None) or 0.0
    emit("WATER.SAME_MOUNTAIN", req=["REQ-0005", "REQ-0006"],
         detail={"hidden": hidden_share >= 0.8,
                 "reason": getattr(result, "same_mountain_reason", None),
                 "in_mountain": getattr(result, "in_mountain", None),
                 "flow_chosen": getattr(result, "flow_chosen", None),
                 "flow_confidence": getattr(result, "flow_confidence", None),
                 "kind": getattr(result, "kind", None)})


# ---------- REQ-0007: петля ----------

def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    ratio = float(result.get("ratio", 0.0))
    turn = float(result.get("turn_deg", 0.0))
    area_k = float(result.get("area_k", 0.0))
    all_conditions = ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05
    emit("LOOP.CHECK", req=["REQ-0007"],
         detail={"is_loop": is_loop, "all_conditions": all_conditions,
                 "ratio": ratio, "turn_deg": turn, "area_k": area_k})


# ---------- REQ-0008: зеркала Overpass ----------

def prove_ask(args, result):
    n = len((result or {}).get("elements") or [])
    was_empty = _LAST_ASK_EMPTY["value"]
    _LAST_ASK_EMPTY["value"] = (n == 0)
    if was_empty and n > 0:
        emit("OVERPASS.EMPTY_THEN_FULL", req=["REQ-0008"],
             detail={"returned_elements": n})


# ---------- REQ-0009: слияния ----------

def prove_find_confluences(args, result):
    features = args.get("features") or []
    # одна карта метка -> (geom, kind), без повторного обхода на каждую запись
    geom_of = {}
    for idx, f in enumerate(features):
        labels = {getattr(f, "uid", None), getattr(f, "key", None),
                  f"osm-{getattr(f, 'osm_type', 'way')}-{getattr(f, 'osm_id', idx)}-{idx}"}
        for label in labels:
            if label:
                geom_of[label] = (getattr(f, "geom", "line"), getattr(f, "kind", None))
    emit("CONFLUENCE.SCAN", req=["REQ-0009"], detail={"features": len(features)})
    ok_kinds = {"river", "stream", "canal", "culvert"}
    for uid, items in (result or {}).items():
        for item in items:
            both = True
            for label in (uid, item.get("with")):
                info = geom_of.get(label)
                if info is None or info[0] != "line" or info[1] not in ok_kinds:
                    both = False
            emit("CONFLUENCE.PAIR", req=["REQ-0009"],
                 detail={"uid": uid, "with": item.get("with"), "both_lines": bool(both)})


# ---------- REQ-0013: входы в водоёмы ----------

def prove_find_waterbody_links(args, result):
    links = sum(len(v) for v in (result or {}).values())
    emit("WATERBODY.LINK_SCAN", req=["REQ-0013"], detail={"links": links})


# ---------- REQ-0010: приливность по руслу ----------

def prove_status_by_distance(args, result):
    if not isinstance(result, dict):
        return
    emit("TIDAL.REACH", req=["REQ-0010"],
         detail={"decided": result.get("tidal") is not None,
                 "tidal": result.get("tidal"),
                 "source": result.get("tidal_source")})


# ---------- REQ-0011: теги ближайшего куска ----------

def prove_merge_by_name(args, result):
    near = args.get("near")
    features = args.get("features") or []
    if near is None or not features or len(features) > 100:
        return  # тяжёлый перебор только на маленьких сценарных входах
    from geosite import geo
    for line in result or []:
        tags = getattr(line, "tags", {}) or {}
        if not tags:
            continue
        best = None
        for f in features:
            if not f.coords:
                continue
            d = min(geo.haversine_m(near[0], near[1], c[1], c[0]) for c in f.coords)
            if best is None or d < best[0]:
                best = (d, f)
        if best is None:
            continue
        nearest_tags = best[1].tags or {}
        from_nearest = all(nearest_tags.get(k) == v for k, v in tags.items())
        emit("MERGE.TAGS", req=["REQ-0011"],
             detail={"key": line.key, "from_nearest": bool(from_nearest)})


# ---------- REQ-0012: одна запись на имя ----------

def prove_one_entry_per_name(args, result):
    import geosite.water as w
    site_xy = args.get("site_xy")
    crs = args.get("crs")
    radius = float(args.get("radius_m", 8000.0))
    metrics = args.get("metrics") or []
    if site_xy is None or crs is None or len(metrics) > 100:
        return  # пересчёт покрытия только на маленьких сценарных входах
    groups = {}
    for m in metrics:
        key = f"{m.name}|{getattr(m, 'geom', 'line')}"
        groups.setdefault(key, []).append(m)
    kept_ids = {getattr(m, "id", None) for m in (result or [])}
    for key, items in groups.items():
        if len(items) < 2:
            continue
        scored = []
        for m in items:
            cov = w._coverage_m(m.coords, site_xy, crs, radius) if w.is_watercourse(m) else 0.0
            scored.append((-cov, m.nearest_m, getattr(m, "id", None)))
        scored.sort()
        best_id = scored[0][2]
        emit("ONEENTRY.CHECK", req=["REQ-0012"],
             detail={"key": key, "picked_best": bool(best_id in kept_ids),
                     "pieces": len(items)})


PROVE = {
    "geosite.water:_assemble_relation": prove_assemble_relation,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.calibrate:choose": prove_calibrate_choice,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_ask": prove_ask,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.tides:status_by_distance": prove_status_by_distance,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
}
