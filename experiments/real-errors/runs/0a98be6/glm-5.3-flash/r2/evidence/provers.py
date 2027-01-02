"""Проферы: записи в лог для проверки требований. Вход и ответ функций не меняются.

PROVE вызывает функцию после каждого вызова названной функции:
  args   — словарь аргументов вызова,
  result — готовый ответ функции.

Записи пишутся экономно: только значимые факты и нарушения, чтобы не упереться
в лимит журнала.
"""

from probe import emit

import math


def _has_river_fields(m):
    return any(
        getattr(m, f, None) not in (None, [], False)
        for f in ("bend", "bend_kind", "loop", "flow_rule", "flow_chosen",
                  "water_mouth", "in_mountain", "out_mountain"))


def _norm(name):
    from geosite import hydronym
    return hydronym.normalize_name(name)


# ---------- measure_water: result — список WaterMetrics после всех правил ----------

def prove_measure_water(args, result):
    metrics = result if isinstance(result, list) else []
    by_id = {getattr(m, "id", None): m for m in metrics}

    for m in metrics:
        mid = getattr(m, "id", None)

        # REQ-0001: поля водоёма (только контуры)
        if getattr(m, "geom", "line") == "area":
            emit("WATER.AREA_FIELDS", req=["REQ-0001"], detail={
                "id": mid,
                "has_river_fields": bool(_has_river_fields(m)),
                "area_m2": getattr(m, "area_m2", None)
                if isinstance(getattr(m, "area_m2", None), (int, float)) else -1.0,
            })
            if getattr(m, "tidal", None) is True:
                emit("WATER.AREA_TIDAL", req=["REQ-0001"], detail={
                    "id": mid, "geom": "area", "tidal": True,
                    "tidal_source": getattr(m, "tidal_source", None)})

        # REQ-0004: скрытая вода
        kind = getattr(m, "kind", None)
        share = getattr(m, "hidden_share", None)
        visible = getattr(m, "visible", None)
        if kind == "culvert" or visible is False:
            emit("WATER.HIDDEN", req=["REQ-0004"], detail={
                "id": mid, "kind": kind, "hidden_share": share,
                "visible": visible,
                "share_ok": bool(share is not None and share >= 0.8)})

        # REQ-0006: приливность — только нарушения и подтверждённые случаи
        tidal = getattr(m, "tidal", None)
        source = getattr(m, "tidal_source", None)
        if tidal is True and not source:
            emit("WATER.TIDAL", req=["REQ-0006"], detail={
                "id": mid, "tidal": True, "source_ok": False})
        elif tidal is None and source:
            emit("WATER.TIDAL", req=["REQ-0006"], detail={
                "id": mid, "tidal": None, "source_ok": True})

        # REQ-0008: направление течения — только значимые случаи
        rule = getattr(m, "flow_rule", None)
        conf = getattr(m, "flow_confidence", None)
        chosen = getattr(m, "flow_chosen", None)
        reason = getattr(m, "same_mountain_reason", None)
        if kind in {"canal", "culvert"}:
            emit("FLOW.CHECK", req=["REQ-0008"], detail={
                "id": mid, "kind": kind, "rule": rule,
                "chosen_null": chosen is None,
                "confidence": conf, "tidal": tidal,
                "conf_ok": True})
        elif rule == 2:
            # правило 2 даёт medium; I-07b может понизить до low по причине
            ok = (conf == "medium") or (conf == "low" and bool(reason))
            emit("FLOW.CHECK", req=["REQ-0008"], detail={
                "id": mid, "kind": kind, "rule": rule,
                "chosen_null": chosen is None,
                "confidence": conf, "tidal": tidal,
                "conf_ok": bool(ok)})
        elif rule == 4:
            emit("FLOW.CHECK", req=["REQ-0008"], detail={
                "id": mid, "kind": kind, "rule": rule,
                "chosen_null": chosen is None,
                "confidence": conf, "tidal": tidal,
                "conf_ok": conf == "low"})

        # REQ-0013: входы в водоёмы
        links = getattr(m, "waterbody_links", None) or []
        for link in links:
            dist = link.get("dist_m")
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": mid, "water": link.get("water"), "links": len(links),
                "dist_gt_radius": bool(dist is not None and dist > 8000.0)})

        # REQ-0014: одна гора входа и выхода
        inm = getattr(m, "in_mountain", None)
        outm = getattr(m, "out_mountain", None)
        if inm and inm == outm:
            emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
                "id": mid, "reason": reason, "in_mountain": inm,
                "flow_confidence": conf})

        # REQ-0005: слияния только между линиями
        for conf_item in getattr(m, "confluences", None) or []:
            partner = by_id.get(conf_item.get("with"))
            area_participant = (
                getattr(m, "geom", "line") == "area"
                or (partner is not None
                    and getattr(partner, "geom", "line") == "area"))
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": mid, "with": conf_item.get("with"),
                "pairs_checked": 1, "area_participant": bool(area_participant)})

        # REQ-0017: берег у линии русла
        rbo = getattr(m, "riverbank_of", None)
        if rbo:
            target = by_id.get(rbo)
            line_exists = (target is not None
                           and getattr(target, "geom", "line") == "line")
            emit("BANK.LINK", req=["REQ-0017"], detail={
                "id": mid, "riverbank_of": rbo,
                "name": getattr(m, "name", None),
                "linked": True, "line_exists": bool(line_exists)})

    # REQ-0009: одна запись на нормализованное имя и геометрию
    seen = set()
    duplicates = 0
    for m in metrics:
        name = getattr(m, "name", None)
        key = (_norm(name) if name else None, getattr(m, "geom", "line"))
        if key in seen:
            duplicates += 1
        seen.add(key)
    emit("WATER.ONE_ENTRY", req=["REQ-0009"], detail={
        "duplicates": duplicates, "total": len(metrics)})


# ---------- REQ-0005: слияния на уровне поиска ----------

def prove_find_confluences(args, result):
    features = args.get("features") or []
    # метки площадей — ровно так, как их строит сам поиск: key или uid
    area_labels = set()
    for idx, f in enumerate(features):
        if getattr(f, "geom", "line") != "area":
            continue
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{getattr(f, 'osm_type', '?')}-{getattr(f, 'osm_id', '?')}-{idx}")
        area_labels.add(getattr(f, "key", None) or uid)
    pairs = 0
    for uid, items in (result or {}).items():
        for conf in items:
            pairs += 1
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": uid, "with": conf.get("with"),
                "pairs_checked": pairs,
                "area_participant": bool(conf.get("with") in area_labels)})


# ---------- REQ-0013: входы в водоёмы на уровне поиска ----------

def prove_find_waterbody_links(args, result):
    for uid, items in (result or {}).items():
        for link in items:
            dist = link.get("dist_m")
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": uid, "water": link.get("water"), "links": len(items),
                "dist_gt_radius": bool(dist is not None and dist > 8000.0)})


# ---------- REQ-0002: водные врата ----------

def prove_water_mouth(args, result):
    mouth = result
    if not isinstance(mouth, dict):
        return
    e = mouth.get("enclosure")
    ci = mouth.get("closure_index")
    if e is not None and ci is not None:
        ok = abs(ci - e / (1.0 + e)) < 2e-3 and 0.0 <= ci < 1.0
        emit("MOUTH.FORMULA", req=["REQ-0002"], detail={
            "formula_ok": bool(ok), "enclosure": e, "closure_index": ci})
    capped = mouth.get("capped_sides", 0)
    if capped > 0:
        detail = {
            "capped_sides": capped,
            "closure_null": ci is None,
            "reason": mouth.get("closure_reason"),
            "confidence": mouth.get("closure_confidence"),
            "width_capped": mouth.get("width_capped"),
        }
        if ci is not None:
            detail["closure_index"] = ci
        emit("MOUTH.CAPPED", req=["REQ-0002"], detail=detail)


# ---------- REQ-0003 / REQ-0015: петля ----------

def prove_detect_loop(args, result):
    loop = result
    if not isinstance(loop, dict):
        return
    ratio = loop.get("ratio", 0.0)
    turn = loop.get("turn_deg", 0.0)
    area_k = loop.get("area_k", 0.0)
    thresholds_ok = (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
    emit("LOOP.CHECK", req=["REQ-0003"], detail={
        "is_loop": bool(loop.get("is_loop", False)),
        "thresholds_ok": bool(thresholds_ok),
        "site_position": loop.get("site_position"),
        "ratio": ratio, "turn_deg": turn, "area_k": area_k})
    margin = loop.get("margin") or {}
    worst = min(margin.values()) if margin else None
    conf = loop.get("confidence")
    if worst is not None and conf is not None:
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        emit("LOOP.CONFIDENCE", req=["REQ-0015"], detail={
            "worst_margin": worst, "confidence": conf,
            "confidence_ok": conf == expected})


# ---------- REQ-0004 / REQ-0008 / REQ-0014: одно измерение ----------

def prove_measure_feature(args, result):
    m = result
    if m is None:
        return
    mid = getattr(m, "id", None)
    kind = getattr(m, "kind", None)
    share = getattr(m, "hidden_share", None)
    visible = getattr(m, "visible", None)
    if kind == "culvert" or visible is False:
        emit("WATER.HIDDEN", req=["REQ-0004"], detail={
            "id": mid, "kind": kind, "hidden_share": share, "visible": visible,
            "share_ok": bool(share is not None and share >= 0.8)})
    rule = getattr(m, "flow_rule", None)
    conf = getattr(m, "flow_confidence", None)
    chosen = getattr(m, "flow_chosen", None)
    reason = getattr(m, "same_mountain_reason", None)
    if kind in {"canal", "culvert"}:
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": mid, "kind": kind, "rule": rule,
            "chosen_null": chosen is None, "confidence": conf,
            "tidal": getattr(m, "tidal", None), "conf_ok": True})
    elif rule == 2:
        ok = (conf == "medium") or (conf == "low" and bool(reason))
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": mid, "kind": kind, "rule": rule,
            "chosen_null": chosen is None, "confidence": conf,
            "tidal": getattr(m, "tidal", None), "conf_ok": bool(ok)})
    elif rule == 4:
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": mid, "kind": kind, "rule": rule,
            "chosen_null": chosen is None, "confidence": conf,
            "tidal": getattr(m, "tidal", None), "conf_ok": conf == "low"})
    inm = getattr(m, "in_mountain", None)
    outm = getattr(m, "out_mountain", None)
    if inm and inm == outm:
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
            "id": mid, "reason": reason, "in_mountain": inm,
            "flow_confidence": conf})


# ---------- REQ-0007: доля воды ----------

def prove_sector_water_share(args, result):
    data = result or {}
    linear = data.get("linear_km")
    for mountain, value in (data.get("by_mountain") or {}).items():
        if value is None:
            continue
        emit("WATERSHARE.CHECK", req=["REQ-0007"], detail={
            "mountain": mountain, "value": value,
            "in_range": bool(0.0 <= value <= 1.0),
            "linear_separate": isinstance(linear, dict)})


# ---------- REQ-0010: ось по модели ----------

def prove_model_facing(args, result):
    from geosite import geo
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    facing, why = result if isinstance(result, tuple) else (None, "")
    seen = [s for s in sectors
            if isinstance((s["rings"][2] or {}).get("max_rel_elev_m"), (int, float))]
    if not seen:
        emit("AXIS.MODEL", req=["REQ-0010"], detail={
            "empty_rings": True, "facing": None, "formula_ok": True,
            "reason": why})
        return
    best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
    idx = geo.MOUNTAINS.index(best["mountain"])
    expected = (idx * 15.0 + 180.0) % 360.0
    ok = facing is not None and abs(((facing - expected + 180.0) % 360.0) - 180.0) < 0.05
    emit("AXIS.MODEL", req=["REQ-0010"], detail={
        "empty_rings": False, "facing": facing, "expected": expected,
        "formula_ok": bool(ok), "reason": why})


# ---------- REQ-0012: HydroRIVERS ----------

def _dist_m(rlat, rlon, clat, clon):
    dlat = (clat - rlat) * 111320.0
    dlon = (clon - rlon) * 111320.0 * math.cos(math.radians(rlat))
    return math.hypot(dlat, dlon)


def prove_hydro_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach") or {}
    warnings = result if isinstance(result, list) else []
    reach_points = reach.get("_points") or []
    for m in metrics:
        mid = getattr(m, "id", None)
        kind = getattr(m, "kind", None)
        order = getattr(m, "order", None)
        coords = getattr(m, "coords", None) or []
        along = False
        if reach_points and coords:
            for (rlon, rlat) in reach_points:
                for (clon, clat) in coords:
                    if _dist_m(rlat, rlon, clat, clon) < 500.0:
                        along = True
                        break
                if along:
                    break
        if kind == "dock":
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": mid, "dock_has_order": order is not None,
                "along_has_order": False, "along": along,
                "order_given": order is not None,
                "disagree_refused": False, "warning": False})
        else:
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": mid, "dock_has_order": False,
                "along_has_order": order is not None and along,
                "along": along, "order_given": order is not None,
                "disagree_refused": order is None and not along and bool(warnings),
                "warning": bool(warnings)})


# ---------- REQ-0016: видимость ----------

def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start, end = args.get("start"), args.get("end")
    if grid is None or start is None or end is None:
        return
    got = result
    z0 = grid.point_value(start[0], start[1])
    z1 = grid.point_value(end[0], end[1])
    if math.isnan(z0) or math.isnan(z1):
        expected = None
    else:
        expected = True
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        n = max(2, int(length / 50.0))
        h0, h1 = z0 + 2.0, z1 + 0.5
        for k in range(1, n):
            t = k / n
            z = grid.point_value(start[0] + dx * t, start[1] + dy * t)
            if math.isnan(z):
                continue
            if z > h0 + (h1 - h0) * t + 1.0:
                expected = False
                break
    agree = (got == expected) if expected is not None else (got is None)
    emit("SIGHT.CHECK", req=["REQ-0016"], detail={
        "checked": True, "got": got, "expected": expected,
        "agree": bool(agree)})


PROVE = {
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.hydro:assign": prove_hydro_assign,
    "geosite.water:_line_of_sight": prove_line_of_sight,
}
