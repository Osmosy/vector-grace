"""Проферы: после каждого вызова функции geosite пишут записи в лог.

Каждая проверка — независимый пересчёт ответа другим путём, чем код проекта.
"""
from __future__ import annotations

import numpy as np

from probe import emit

from geosite import geo, hydronym, water

REQ_MERGE = ["REQ-0001"]
REQ_TAGS = ["REQ-0002"]
REQ_HIDDEN = ["REQ-0003"]
REQ_LOOP = ["REQ-0004"]
REQ_MOUTH = ["REQ-0005"]
REQ_CONF = ["REQ-0006"]
REQ_LINKS = ["REQ-0007"]
REQ_CLIP = ["REQ-0008"]
REQ_TIDAL = ["REQ-0009"]
REQ_SAME = ["REQ-0010"]
REQ_ONE = ["REQ-0011"]
REQ_FLOW = ["REQ-0012"]
REQ_REL = ["REQ-0013"]

FLOW_CONF = {0: "high", 1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium"}
SITE_POSITIONS = {"inside", "outside_convex", "outside_concave"}
SAME_REASONS = {"петля", "короткий кусок", "касательная", "вне круга выборки"}


def _scenario():
    """Метка сценария: тесты ставят water.SCENARIO перед вызовом (в kwargs функции
    её передать нельзя — сигнатура кода проекта не меняется)."""
    return getattr(water, "SCENARIO", None)


def _nm(coords, lat, lon):
    return min(geo.haversine_m(lat, lon, c[1], c[0]) for c in coords)


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    near = args.get("near")
    lines = result or []

    uids = [ln.uid for ln in lines]
    emit("MERGE.UIDS", req=REQ_MERGE,
         detail={"unique": len(set(uids)) == len(uids), "count": len(lines)})

    by_key_names: dict[str, set] = {}
    for f in features:
        if f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}:
            k = hydronym.normalize_name(f.name) or f"#{f.osm_id}"
            by_key_names.setdefault(k, set()).add(f.name)
    alias_joined = any(
        len(by_key_names.get(hydronym.normalize_name(ln.name) or "", set())) > 1
        for ln in lines)
    emit("MERGE.ALIAS", req=REQ_MERGE, detail={"joined": bool(alias_joined)})

    keys_count: dict[str, int] = {}
    for ln in lines:
        keys_count[ln.key] = keys_count.get(ln.key, 0) + 1
        emit("MERGE.LINE", req=REQ_MERGE,
             detail={"key": ln.key, "uid": ln.uid, "ways": ln.ways,
                     "hidden_share": ln.hidden_share, "geom": ln.geom,
                     "n_coords": len(ln.coords), "lines_same_key": keys_count[ln.key]})

    if near is not None:
        lat0, lon0 = near
        ok = True
        for ln in lines:
            k = hydronym.normalize_name(ln.name) or f"#{ln.uid}"
            items = [f for f in features
                     if (hydronym.normalize_name(f.name) or f"#{f.osm_id}") == k
                     and f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}]
            if not items:
                continue
            nearest = min(items, key=lambda f: _nm(f.coords, lat0, lon0))
            if dict(ln.tags) != dict(nearest.tags):
                ok = False
        emit("MERGE.TAGS", req=REQ_TAGS, detail={"near_ok": bool(ok)})
    else:
        ok = True
        for ln in lines:
            k = hydronym.normalize_name(ln.name) or f"#{ln.uid}"
            items = [f for f in features
                     if (hydronym.normalize_name(f.name) or f"#{f.osm_id}") == k
                     and f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}]
            if len(items) < 2:
                continue
            common = {kk: vv for kk, vv in items[0].tags.items()
                      if all(f.tags.get(kk) == vv for f in items[1:])}
            if dict(ln.tags) != common:
                ok = False
        emit("MERGE.TAGS", req=REQ_TAGS, detail={"common_ok": bool(ok)})


def prove_measure_feature(args, result):
    if result is None:
        return
    m = result
    share = m.hidden_share or 0.0
    hidden_ok = True
    if share >= 0.8:
        if m.kind != "culvert" or m.visible is not False:
            hidden_ok = False
    else:
        if m.visible is False:
            hidden_ok = False

    flow_ok = (m.flow_rule in FLOW_CONF) and (m.flow_confidence == FLOW_CONF.get(m.flow_rule))
    if m.flow_rule == 0:
        flow_ok = flow_ok and (m.flow_chosen is None)

    if m.loop is not None:
        loop_ok = (m.loop.get("ratio", 0) >= 3.0
                   and m.loop.get("turn_deg", 0) >= 180.0
                   and m.loop.get("area_k", 0) >= 0.05
                   and m.bend_kind == "loop"
                   and m.site_position in SITE_POSITIONS)
    else:
        loop_ok = m.bend_kind != "loop"

    mouth = m.water_mouth
    mouth_ok = True
    if mouth is not None:
        mouth_ok = _mouth_checks(mouth)

    same_reason_in_set = m.same_mountain_reason is None or m.same_mountain_reason in SAME_REASONS
    outcircle_ok = True
    reason_conf_ok = True
    if m.same_mountain_reason == "вне круга выборки":
        outcircle_ok = (m.in_mountain is None and m.out_mountain is None
                        and m.flow_chosen is None and m.flow_confidence is None)
    elif m.same_mountain_reason is not None:
        reason_conf_ok = (m.flow_confidence == "low")

    straight_expected = (m.curvature_radius_m is None or m.curvature_radius_m > 5000.0)
    straight_ok = m.straight_at_site is None or (
        m.straight_at_site == bool(straight_expected and m.nearest_m < 2000.0))

    detail = {
        "id": m.id, "name": m.name, "kind": m.kind, "visible": m.visible,
        "hidden_share": m.hidden_share, "hidden_ok": bool(hidden_ok),
        "flow_rule": m.flow_rule, "flow_confidence": m.flow_confidence,
        "flow_ok": bool(flow_ok),
        "loop_ok": bool(loop_ok),
        "mouth_ok": bool(mouth_ok),
        "same_reason": m.same_mountain_reason,
        "same_reason_in_set": bool(same_reason_in_set),
        "outcircle_ok": bool(outcircle_ok),
        "reason_conf_ok": bool(reason_conf_ok),
        "straight_ok": bool(straight_ok),
        "in_mountain": m.in_mountain,
        "out_mountain": m.out_mountain,
        "flow_chosen": m.flow_chosen,
        "nearest_m": m.nearest_m,
    }
    detail = {k: v for k, v in detail.items() if v is not None}
    emit("MEASURE.DONE", req=REQ_HIDDEN + REQ_FLOW + REQ_SAME, detail=detail)


def _mouth_checks(mouth: dict) -> bool:
    """Независимая проверка врат. Поля width_m/hills в пакете округлены до 0.1 м,
    поэтому формула сверяется с допуском, а не на равенство строк."""
    cs = mouth.get("capped_sides", 0)
    ok = True
    if cs >= 2:
        if not (mouth.get("closure_index") is None
                and mouth.get("closure_reason") == "flat_valley"):
            ok = False
    else:
        width = mouth.get("width_m") or 0.0
        if width <= 1.0:
            if mouth.get("enclosure") is not None:
                ok = False
        else:
            enc = ((mouth.get("left_hill_m", 0.0) + mouth.get("right_hill_m", 0.0)) / 2.0) / (width / 2.0)
            stored_enc = mouth.get("enclosure")
            stored_ci = mouth.get("closure_index")
            if stored_enc is None or abs(stored_enc - enc) > 0.05:
                ok = False
            ci = enc / (1.0 + enc)
            if stored_ci is None or abs(stored_ci - ci) > 0.01:
                ok = False
    enc_v = mouth.get("enclosure")
    conf = ("low" if (cs > 0 or (enc_v is not None and enc_v < 0.05))
            else ("high" if (enc_v or 0.0) >= 0.2 else "medium"))
    if mouth.get("closure_confidence") != conf:
        ok = False
    return ok


def prove_detect_loop(args, result):
    if result is None:
        emit("LOOP.NONE", req=REQ_LOOP, detail={"scenario": _scenario()})
        return
    logic_ok = (result.get("is_loop") is True) == (
        result.get("ratio", 0) >= 3.0
        and result.get("turn_deg", 0) >= 180.0
        and result.get("area_k", 0) >= 0.05)
    emit("LOOP.DONE", req=REQ_LOOP,
         detail={"is_loop": result.get("is_loop"),
                 "ratio": result.get("ratio"), "turn_deg": result.get("turn_deg"),
                 "area_k": result.get("area_k"),
                 "site_position": result.get("site_position"),
                 "site_position_in_set": result.get("site_position") in SITE_POSITIONS,
                 "logic_ok": bool(logic_ok),
                 "scenario": _scenario()})


def prove_water_mouth(args, result):
    if result is None:
        return
    ok = _mouth_checks(result)
    cs = result.get("capped_sides", 0)
    flat_ok = (cs >= 2) == (result.get("closure_reason") == "flat_valley"
                            and result.get("closure_index") is None)
    detail = {"capped_sides": cs,
              "closure_index": result.get("closure_index"),
              "closure_reason": result.get("closure_reason"),
              "closure_confidence": result.get("closure_confidence"),
              "width_capped": result.get("width_capped"),
              "width_m": result.get("width_m"),
              "formula_ok": bool(ok), "conf_ok": bool(ok),
              "flat_ok": bool(flat_ok),
              "scenario": _scenario()}
    detail = {k: v for k, v in detail.items() if v is not None}
    emit("MOUTH.DONE", req=REQ_MOUTH, detail=detail)


def prove_find_confluences(args, result):
    features = args.get("features") or []
    labels = {}
    for i, f in enumerate(features):
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{f.osm_type}-{f.osm_id}-{i}")
        labels[uid] = f.name or uid
    no_self_ok = True
    cap_ok = True
    sorted_ok = True
    for uid, items in (result or {}).items():
        if len(items) > 5:
            cap_ok = False
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists):
            sorted_ok = False
        for it in items:
            if it.get("with") == labels.get(uid):
                no_self_ok = False
    emit("CONF.AGG", req=REQ_CONF,
         detail={"no_self_ok": bool(no_self_ok), "cap_ok": bool(cap_ok),
                 "sorted_ok": bool(sorted_ok), "n_lines": len(result or {})})
    for uid, items in (result or {}).items():
        emit("CONF.LINE", req=REQ_CONF,
             detail={"name": labels.get(uid) or uid, "n": len(items),
                     "sorted_ok": all(items[i]["dist_m"] <= items[i + 1]["dist_m"]
                                      for i in range(len(items) - 1)),
                     "dists": [it["dist_m"] for it in items]})


def prove_find_waterbody_links(args, result):
    """Запись — для каждой линии-русла из входа, а не только для тех, у кого нашёлся вход:
    «записей нет» у линии без входа — это тоже результат измерения."""
    features = args.get("features") or []
    res = result or {}
    for i, f in enumerate(features):
        if f.geom != "line" or f.kind not in {"river", "stream", "canal"} or len(f.coords) < 2:
            continue
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{f.osm_type}-{f.osm_id}-{i}")
        items = res.get(uid) or []
        emit("LINKS.LINE", req=REQ_LINKS,
             detail={"name": f.name or uid, "n": len(items),
                     "kind": items[0]["kind"] if items else None})
    total = sum(len(v) for v in res.values())
    emit("LINKS.DONE", req=REQ_LINKS,
         detail={"n": total, "n_keys": len(res), "keys": sorted(res.keys())})


def prove_clip_near(args, result):
    limit = args.get("limit_m")
    pts_all = args.get("pts")
    ok = True
    if result and limit is not None and pts_all is not None:
        arr = np.asarray(pts_all, dtype=float)
        d = np.hypot(arr[:, 0], arr[:, 1])
        if float(d.max()) > limit:
            for piece in result:
                for edge in (piece[0], piece[-1]):
                    if abs(float(np.hypot(*edge)) - limit) > 1.5:
                        ok = False
    emit("CLIP.DONE", req=REQ_CLIP, detail={"boundary_ok": bool(ok), "n": len(result or [])})


def prove_one_entry_per_name(args, result):
    metrics = result or []
    seen: set = set()
    unique_ok = True
    geom_seen: dict[str, set] = {}
    for m in metrics:
        k = f"{hydronym.normalize_name(m.name) or m.id}|{m.geom}"
        if k in seen:
            unique_ok = False
        seen.add(k)
        geom_seen.setdefault(hydronym.normalize_name(m.name) or m.id, set()).add(m.geom)
    coverage_ok = True
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    radius = args.get("radius_m", 8000.0)
    if site_xy is not None and epsg is not None:
        groups: dict[str, list] = {}
        for m in metrics:
            groups.setdefault(f"{hydronym.normalize_name(m.name) or m.id}|{m.geom}", []).append(m)
        for items in groups.values():
            if len(items) < 2:
                continue
            covs = [water._coverage_m(m.coords, site_xy, epsg, radius)
                    if water.is_watercourse(m) else 0.0 for m in items]
            keep = items[0]
            cov_keep = water._coverage_m(keep.coords, site_xy, epsg, radius) if water.is_watercourse(keep) else 0.0
            if cov_keep + 1e-6 < max(covs):
                coverage_ok = False
    geom_separated = any(len(v) > 1 for v in geom_seen.values())
    emit("ONE.DONE", req=REQ_ONE,
         detail={"unique_ok": bool(unique_ok), "coverage_ok": bool(coverage_ok),
                 "geom_separated_ok": bool(geom_separated)})


def prove_resolve_tidal_by_reach(args, result):
    for m in result or []:
        if not water.is_watercourse(m) or not m.name:
            continue
        detail = {"name": m.name, "tidal": m.tidal, "source": m.tidal_source,
                  "reason": m.tidal_reason}
        detail = {k: v for k, v in detail.items() if v is not None}
        emit("TIDAL.REACH", req=REQ_TIDAL, detail=detail)


def prove_relation_ways(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    radius = args.get("radius_m", 8000)
    keep = 2.5 * float(radius)
    named_ok = True
    near_ok = True
    for el in result or []:
        tags = el.get("tags") or {}
        if not (tags.get("name") or "").strip() or "_rel" not in tags:
            named_ok = False
        geometry = el.get("geometry") or []
        if geometry and _nm([(g["lon"], g["lat"]) for g in geometry], lat, lon) > keep:
            near_ok = False
    emit("REL.DONE", req=REQ_REL,
         detail={"named_ok": bool(named_ok), "near_ok": bool(near_ok),
                 "n": len(result or [])})


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:relation_ways": prove_relation_ways,
}
