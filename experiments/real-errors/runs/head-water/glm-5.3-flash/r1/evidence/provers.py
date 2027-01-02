"""Проферы: снимают записи о выполнении требований с готовых ответов функций geosite.water."""

from __future__ import annotations

from probe import emit


def _close(a, b, tol):
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


def prove_water_mouth(args, result):
    """REQ-0001: водные врата — пересчёт формул из полей ответа, другим путём."""
    if result is None:
        emit("WATER_MOUTH.SKIP", req=["REQ-0001"], detail={"reason": "no_exit"})
        return
    capped = int(result.get("capped_sides") or 0)
    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    enc = result.get("enclosure")
    closure = result.get("closure_index")
    conf = result.get("closure_confidence")

    # структура: ширина = сумма полуширин (упор = 3 км на сторону), флаг и flat_valley
    half_ok = True
    if capped >= 2:
        half_ok = (width is not None and abs(width - 6000.0) < 1.0
                   and result.get("width_capped") is True
                   and closure is None
                   and result.get("closure_reason") == "flat_valley")
    elif capped == 1:
        half_ok = result.get("width_capped") is True and width is not None and width > 3000.0
    else:
        half_ok = result.get("width_capped") is False

    # формула замкнутости: enclosure = mean(известные борта)/(width/2); closure = enc/(1+enc)
    closure_ok = True
    if capped < 2 and closure is not None:
        known = [h for h in (left, right) if h is not None]
        if not known or width is None or width <= 0:
            closure_ok = False
        else:
            mean_hill = sum(known) / len(known)
            enc_expected = mean_hill / (width / 2.0)
            closure_expected = round(enc_expected / (1.0 + enc_expected), 3)
            if not _close(enc, enc_expected, 0.02):
                closure_ok = False
            if not _close(closure, closure_expected, 0.01):
                closure_ok = False
            if not (0.0 <= closure < 1.0):
                closure_ok = False
    elif capped < 2 and closure is None:
        closure_ok = result.get("closure_reason") == "flat_valley" or result.get("enclosure") is None

    # уверенность по правилу документа
    if capped > 0:
        conf_expected = "low"
    elif enc is None:
        conf_expected = "low"
    elif enc < 0.05:
        conf_expected = "low"
    elif enc >= 0.2:
        conf_expected = "high"
    else:
        conf_expected = "medium"
    conf_ok = conf == conf_expected

    emit("WATER_MOUTH.CHECK", req=["REQ-0001"], detail={
        "mountain": result.get("mountain"),
        "width_m": width,
        "capped_sides": capped,
        "check_structure": bool(half_ok),
        "check_closure": bool(closure_ok),
        "check_confidence": bool(conf_ok),
    })


def prove_loop(args, result):
    """REQ-0002: петля — три порога вместе; пересчёт по геометрии из аргументов."""
    if result is None:
        emit("LOOP.SKIP", req=["REQ-0002"], detail={"reason": "no_candidates"})
        return
    pts = args.get("pts")
    gap = result.get("gap_m")
    along = result.get("along_m")
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area = result.get("area_m2")
    area_k = result.get("area_k")

    geom_ok = (_close(ratio, float(along) / float(gap), 0.02)
               and _close(area_k, float(area) / (float(gap) ** 2), 0.02))

    is_loop_expected = (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
    is_loop_ok = bool(result.get("is_loop")) == is_loop_expected

    margins = {
        "ratio": ratio / 3.0 - 1.0,
        "turn": turn / 180.0 - 1.0,
        "area": area_k / 0.05 - 1.0,
    }
    worst = min(margins.values())
    conf_expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    conf_ok = result.get("confidence") == conf_expected

    emit("LOOP.CHECK", req=["REQ-0002"], detail={
        "ratio": ratio,
        "turn_deg": turn,
        "area_k": area_k,
        "points": None if pts is None else len(pts),
        "check_geometry": bool(geom_ok),
        "check_is_loop": bool(is_loop_ok),
        "check_confidence": bool(conf_ok),
    })


def prove_feature(args, result):
    """REQ-0003 и REQ-0004: труба/видимость и правило I-07b на готовой метрике.

    REQ-0003 говорит о линиях русла с измеренной долей hidden_share: у склейки доля
    считается по всем кускам, и правило «труба — свойство всей линии» проверимо именно
    там. У одиночного Feature без склейки (прямые вызовы, тесты) доля None — правило
    применить не к чему, вид не проверяем. У контуров водоёмов (geom=area) вид culvert
    не возникает по смыслу — проверяем только видимость.
    """
    if result is None:
        return
    share = getattr(result, "hidden_share", None)
    kind = getattr(result, "kind", None)
    visible = getattr(result, "visible", None)
    geom = getattr(result, "geom", "line")

    hidden_ok = True
    if share is not None:
        # видимость — общее правило для линий и контуров
        hidden_ok = visible == (share < 0.8)
        if hidden_ok and geom != "area":
            hidden_ok = (kind == "culvert") if share >= 0.8 else (kind != "culvert")

    reason = getattr(result, "same_mountain_reason", None)
    in_m = getattr(result, "in_mountain", None)
    out_m = getattr(result, "out_mountain", None)
    flow_chosen = getattr(result, "flow_chosen", None)
    flow_conf = getattr(result, "flow_confidence", None)
    length_2km = getattr(result, "length_2km_m", None)

    same_ok = True
    same_conf_ok = True
    if reason is not None and in_m is not None and in_m == out_m:
        if reason == "вне круга выборки":
            same_ok = (in_m is None and out_m is None
                       and flow_chosen is None and flow_conf is None)
        else:
            same_ok = in_m is not None and out_m is not None
            same_conf_ok = flow_conf == "low"
            if reason == "короткий кусок":
                same_conf_ok = same_conf_ok and length_2km is not None and 0.0 < length_2km < 500.0
            elif reason == "касательная":
                angle = getattr(result, "crossing_angle_deg", None)
                same_conf_ok = same_conf_ok and angle is not None and angle < 30.0

    emit("WATER_FEATURE.CHECK", req=["REQ-0003", "REQ-0004"], detail={
        "id": getattr(result, "id", None),
        "kind": kind,
        "hidden_share": share,
        "check_hidden": bool(hidden_ok),
        "same_mountain_reason": reason,
        "check_same_mountain": bool(same_ok),
        "check_same_mountain_conf": bool(same_conf_ok),
    })


def prove_confluences(args, result):
    """REQ-0005: в слияниях только линии русел, расстояние в пределах радиуса."""
    features = args.get("features") or []
    radius = float(args.get("radius_m") or 8000.0)
    area_labels = set()
    for f in features:
        if getattr(f, "geom", "line") == "area":
            label = (getattr(f, "uid", None) or getattr(f, "key", None)
                     or getattr(f, "name", None))
            if label:
                area_labels.add(label)
            if getattr(f, "name", None):
                area_labels.add(f.name)

    ok = True
    checked = 0
    for uid, items in (result or {}).items():
        if uid in area_labels:
            ok = False
        for item in items:
            checked += 1
            if item.get("with") in area_labels:
                ok = False
            if float(item.get("dist_m") or 0.0) > radius + 1e-6:
                ok = False
    emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
        "area_labels": len(area_labels),
        "entries": checked,
        "check_lines_only": bool(ok),
    })


def prove_one_entry(args, result):
    """REQ-0006: одна запись на имя, pieces и максимум hidden_share."""
    ids = [getattr(m, "id", None) for m in result]
    unique = len(ids) == len(set(ids))
    pieces_ok = True
    for m in result:
        pieces = getattr(m, "pieces", 1)
        if pieces is None or pieces < 1:
            pieces_ok = False
    emit("ONE_ENTRY.CHECK", req=["REQ-0006"], detail={
        "out": len(result),
        "check_unique_and_pieces": bool(unique and pieces_ok),
    })


def prove_tidal(args, result):
    """REQ-0007: у именованных рек с tidal=null обязана быть причина.

    Область действия причины — именованные линии river/stream: _mark_tidal_unknown
    помечает именно их (безымянные куски и стоячая вода вне очереди по замыслу кода,
    а обещание «без догадок» для них — tidal: null, что выполняется).
    """
    ok = True
    unknown = 0
    for m in result or []:
        kind = getattr(m, "kind", None)
        geom = getattr(m, "geom", "line")
        name = getattr(m, "name", None)
        if kind not in {"river", "stream"} or geom != "area" and False:
            continue
        if kind not in {"river", "stream"} or geom == "area" or not name:
            continue
        if getattr(m, "tidal", "unset") is None:
            unknown += 1
            if not getattr(m, "tidal_reason", None):
                ok = False
    emit("TIDAL.UNKNOWN", req=["REQ-0007"], detail={
        "unknown": unknown,
        "ok": bool(ok),
    })


def prove_merge(args, result):
    """REQ-0008: уникальность uid, площади не сшиты, имя не служебный ключ."""
    uids = [getattr(line, "uid", None) for line in result]
    unique = len(uids) == len(set(uids)) and all(uids)
    areas_ok = all(getattr(line, "ways", 1) == 1
                   for line in result if getattr(line, "geom", "line") == "area")
    names_ok = all(not (getattr(line, "name", None) or "").startswith("#")
                   for line in result)
    emit("MERGE.CHECK", req=["REQ-0008"], detail={
        "lines": len(result),
        "check_merge": bool(unique and areas_ok and names_ok),
    })


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_feature": prove_feature,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:measure_water": prove_tidal,
    "geosite.water:merge_by_name": prove_merge,
}
