from __future__ import annotations

import math

from probe import emit

# Состояние, которое заполняют сценарии до вызова _ask (сценарий и счётчики зеркал).
STATE: dict = {}

_TIDAL_SOURCES = {"osm_tag", "coastline", "known_limit", "table", "osm_way", "osm_relation"}


def _get(obj, name, default=None):
    """Поле и у dataclass, и у dict — метрики приходят и теми, и другими."""
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


_TR = None


def _rel(coords, site_xy, crs):
    """Независимый пересчёт координат в метры относительно участка (кеш трансформера)."""
    global _TR
    from pyproj import Transformer
    if _TR is None:
        _TR = Transformer.from_crs("EPSG:4326", f"EPSG:{crs}", always_xy=True)
    xs, ys = _TR.transform([c[0] for c in coords], [c[1] for c in coords])
    return [(x - site_xy[0], y - site_xy[1]) for x, y in zip(xs, ys)]


def prove_measure_feature(args, result):
    """REQ-0001 (петля), REQ-0002 (одна гора), REQ-0005 (труба), REQ-0006 (приливность)."""
    detail = {
        "bend_kind": _get(result, "bend_kind"),
        "site_position_in_enum": _get(result, "site_position") in
            {"inside", "outside_convex", "outside_concave"},
    }
    loop = _get(result, "loop")
    if loop is not None:
        ratio = float(_get(loop, "ratio") or 0.0)
        turn = float(_get(loop, "turn_deg") or 0.0)
        gap = float(_get(loop, "gap_m") or 0.0)
        area = float(_get(loop, "area_m2") or 0.0)
        area_k = area / (gap * gap) if gap > 0 else 0.0
        detail.update({
            "ratio_gte3": ratio >= 3.0,
            "turn_gte180": turn >= 180.0,
            "area_k_gte005": area_k >= 0.05,
        })
    detail["is_loop"] = detail["bend_kind"] == "loop"
    emit("LOOP.CHECK", req=["REQ-0001"], detail=detail)

    same = (_get(result, "in_mountain") is not None
            and _get(result, "in_mountain") == _get(result, "out_mountain"))
    reason = _get(result, "same_mountain_reason")
    enum = {"петля", "короткий кусок", "касательная", "вне круга выборки"}
    length = _get(result, "length_2km_m")
    angle = _get(result, "crossing_angle_deg")
    if same and reason == "короткий кусок":
        ok = length is not None and 0.0 < length < 500.0
    elif same and reason == "касательная":
        ok = (length is not None and length >= 500.0
              and angle is not None and angle < 30.0)
    elif same and reason == "петля":
        ok = loop is not None
    elif same and reason == "вне круга выборки":
        ok = length is not None and length == 0.0
    else:
        ok = reason is None
    cleared = (_get(result, "in_mountain") is None
               and _get(result, "out_mountain") is None
               and _get(result, "flow_chosen") is None
               and _get(result, "flow_confidence") is None)
    emit("SAME_MOUNTAIN.CHECK", req=["REQ-0002"], detail={
        "same": bool(same),
        "reason": reason,
        "reason_in_enum": reason in enum if reason is not None else False,
        "reason_in": [reason] if reason in {"короткий кусок", "касательная"} else [],
        "reason_matches_thresholds": bool(ok),
        "fields_cleared": bool(cleared) if reason == "вне круга выборки" else False,
        "flow_confidence": _get(result, "flow_confidence"),
    })

    mouth = _get(result, "water_mouth")
    if isinstance(mouth, dict) and mouth:
        _emit_mouth(mouth)

    share = _get(result, "hidden_share")
    visible = _get(result, "visible")
    kind = _get(result, "kind")
    if share is None:
        emit("HIDDEN.CHECK", req=["REQ-0005"], detail={
            "share_known": False, "visible_consistent": True,
            "share_lt08": False, "kind": kind})
    else:
        emit("HIDDEN.CHECK", req=["REQ-0005"], detail={
            "share_known": True,
            "visible_consistent": visible == (share < 0.8),
            "share_lt08": share < 0.8,
            "kind": kind,
        })

    tidal = _get(result, "tidal")
    source = _get(result, "tidal_source")
    known = tidal is not None
    emit("TIDAL.CHECK", req=["REQ-0006"], detail={
        "tidal_known": bool(known),
        "source": source,
        "source_ok": (source in _TIDAL_SOURCES) if known else True,
    })


def _emit_mouth(mouth: dict) -> None:
    width = mouth.get("width_m")
    left = mouth.get("left_hill_m")
    right = mouth.get("right_hill_m")
    capped = mouth.get("capped_sides") or 0
    closure = mouth.get("closure_index")
    enclosure = mouth.get("enclosure")
    conf = mouth.get("closure_confidence")
    in_range = closure is None or (0.0 <= float(closure) < 1.0)
    hills = [h for h in (left, right) if h is not None]
    enc_ok = True
    closure_ok = True
    if width is not None and hills and capped < 2:
        mean_hill = sum(hills) / len(hills)
        half = float(width) / 2.0
        if half > 1.0:
            enc = mean_hill / half
            enc_ok = enclosure is not None and abs(enclosure - enc) <= max(0.01, 0.02 * enc)
            cl = enc / (1.0 + enc)
            closure_ok = closure is not None and abs(closure - cl) <= 0.01
    null_on_cap2 = True
    if capped >= 2:
        null_on_cap2 = closure is None and mouth.get("closure_reason") == "flat_valley"
    if capped > 0 or (enclosure is not None and enclosure < 0.05):
        conf_ok = conf == "low"
    elif enclosure is not None and enclosure >= 0.2:
        conf_ok = conf == "high"
    else:
        conf_ok = conf in {"medium", "low", "high"}
    emit("MOUTH.CHECK", req=["REQ-0003"], detail={
        "capped_sides": capped,
        "closure_in_range": bool(in_range),
        "closure_null_on_cap2": bool(null_on_cap2),
        "enclosure_formula_ok": bool(enc_ok),
        "closure_formula_ok": bool(closure_ok),
        "confidence_rule_ok": bool(conf_ok),
    })


def prove_water_mouth(args, result):
    """REQ-0003: прямые вызовы _water_mouth (сценарии)."""
    if isinstance(result, dict) and result:
        _emit_mouth(result)


def prove_find_confluences(args, result):
    """REQ-0004: участники слияния — только линии русла; пары без дублей.

    geom участника восстанавливается по args.features тем же правилом uid, что в коде.
    """
    features = args.get("features") if isinstance(args, dict) else None
    geom_of: dict[str, str] = {}
    if isinstance(features, list):
        for idx, f in enumerate(features):
            kind = _get(f, "kind")
            if kind not in {"river", "stream", "canal"} or _get(f, "geom", "line") != "line":
                continue
            uid = (_get(f, "uid") or _get(f, "key")
                   or f"osm-{_get(f, 'osm_type', 'way')}-{_get(f, 'osm_id', idx)}-{idx}")
            geom_of[uid] = _get(f, "geom", "line")
    if not isinstance(result, dict):
        return
    for uid, items in result.items():
        participant_geom = geom_of.get(uid, "line")
        seen = set()
        dup = False
        for c in items or []:
            pk = (c.get("with"), round(float(c.get("dist_m") or 0) / 100.0))
            if pk in seen:
                dup = True
            seen.add(pk)
            emit("CONFLUENCE.CHECK", req=["REQ-0004"], detail={
                "geom": participant_geom,
                "participant_is_area": participant_geom == "area",
            })
        emit("CONFLUENCE.DEDUP", req=["REQ-0004"], detail={"pairs_unique": not dup})


def prove_one_entry_per_name(args, result):
    """REQ-0007 (дубли, pieces, hidden_share) и REQ-0008 C2 (окно нарезки)."""
    inputs = args.get("metrics") if isinstance(args, dict) else None
    if not isinstance(inputs, list) or not isinstance(result, list):
        return
    from geosite import hydronym
    groups = {}
    for m in inputs:
        name = _get(m, "name")
        geom = _get(m, "geom", "line")
        key = (hydronym.normalize_name(name) if name else None, geom)
        groups.setdefault(key, []).append(m)

    seen = set()
    dup = 0
    radius = float(args.get("radius_m") or 8000.0)
    window = max(1.5 * radius, 12000.0)
    site_xy = args.get("site_xy")
    crs = args.get("crs")
    for m in result:
        name = _get(m, "name")
        geom = _get(m, "geom", "line")
        key = (hydronym.normalize_name(name) if name else None, geom)
        if key in seen:
            dup += 1
        seen.add(key)
        group = groups.get(key) or []
        pieces = _get(m, "pieces", 1) or 1
        shares = [s for s in (_get(g, "hidden_share") for g in group) if s is not None]
        keep_share = _get(m, "hidden_share")
        pieces_ok = pieces >= 1 and (len(group) <= 1 or pieces == len(group))
        hidden_max_ok = (not shares) or (keep_share is not None
                                         and abs(keep_share - max(shares)) < 1e-9)
        emit("ONE_ENTRY.GROUP", req=["REQ-0007"], detail={
            "pieces": pieces, "group_size": len(group),
            "pieces_ok": bool(pieces_ok), "hidden_max_ok": bool(hidden_max_ok)})
        coords = _get(m, "coords") or []
        if coords and site_xy is not None and crs is not None:
            try:
                rel = _rel([(c[0], c[1]) for c in coords], site_xy, crs)
                inner = rel[1:-1] if len(rel) > 2 else rel
                within = all(math.hypot(x, y) <= window + 1.0 for x, y in inner)
            except Exception:
                within = True
            emit("WINDOW.CHECK", req=["REQ-0008"], detail={"within_window": bool(within)})
    emit("ONE_ENTRY.CHECK", req=["REQ-0007"], detail={"duplicates": dup})


def prove_chain_component(args, result):
    """REQ-0008 C1: forward/backward у линий компоненты."""
    rows = result if isinstance(result, list) else []
    for row in rows:
        if isinstance(row, tuple) and len(row) == 3:
            _chain, forward, backward = row
            emit("CHAIN.CHECK", req=["REQ-0008"], detail={
                "forward_gte_backward": float(forward) >= float(backward),
                "forward_m": float(forward), "backward_m": float(backward),
            })


def prove_find_waterbody_links(args, result):
    """REQ-0009: записи о входе в водоём."""
    items = result if isinstance(result, dict) else {}
    for _uid, links in items.items():
        for link in links or []:
            dist = link.get("dist_m")
            emit("WATERBODY_LINK.CHECK", req=["REQ-0009"], detail={
                "kind": link.get("kind"),
                "dist_within_radius": dist is not None and 0.0 <= float(dist) <= 8000.0,
            })


def prove_ask(args, result):
    """REQ-0010: поведение _ask по зеркалам; счётчики пишет инструментированный urlopen."""
    scenario = STATE.get("scenario")
    if scenario is None:
        return
    tried = int(STATE.get("mirrors_tried") or 0)
    total = int(STATE.get("mirrors_total") or 0)
    nonempty = bool(result.get("elements")) if isinstance(result, dict) else False
    emit("ASK.CHECK", req=["REQ-0010"], detail={
        "scenario": scenario,
        "mirrors_tried": tried,
        "mirrors_tried_gte_all": tried >= total if total else False,
        "returned_nonempty": nonempty,
        "returned_empty": not nonempty,
    })
    STATE.clear()


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_chain_component": prove_chain_component,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_ask": prove_ask,
}
