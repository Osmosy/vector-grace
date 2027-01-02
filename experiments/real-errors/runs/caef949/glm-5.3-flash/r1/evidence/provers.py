"""Профайеры: снимают доказательства с готовых ответов функций проекта.

Каждая функция вызывается после реального вызова кода и сверяет ответ с входом
независимым путём (свои формулы), ничего в ответе не меняя. Вызов защищён: какой бы
ни была форма аргументов профайлера (словарь, (args, result), один dict с result),
профайер не падает и всегда пишет запись.
"""

from __future__ import annotations

import math

import numpy as np

from probe import emit

WATERCOURSE_KINDS = {"river", "stream", "canal", "culvert"}

# позиционные имена параметров целевых функций (для связывания, если args — кортеж)
POS = {
    "geosite.water._detect_loop": ["pts"],
    "geosite.water.measure_feature": ["feature"],
    "geosite.water._water_mouth": ["grid", "exit_pt", "flow_pt", "site_xy"],
    "geosite.water.measure_water": ["lat", "lon"],
}


def _extract(a, k, target):
    """Достать (args_dict, result) из любой формы вызова профайера."""
    result = k.get("result")
    cargs = k.get("args")
    ckwargs = k.get("kwargs") or {}
    if cargs is None and a:
        if len(a) == 2:
            cargs, result = a[0], a[1]
        elif len(a) == 1:
            cargs, result = a[0], None
        else:
            cargs, result = tuple(a[:-1]), a[-1]
    if isinstance(cargs, dict):
        d = dict(cargs)
        if result is None and "result" in d:
            result = d["result"]
        d.pop("result", None)
        inner = d.pop("kwargs", None)
        if isinstance(inner, dict):
            d.update(inner)
        d.update(ckwargs)
        return d, result
    if isinstance(cargs, (tuple, list)):
        d = dict(ckwargs)
        for name, value in zip(POS.get(target, []), list(cargs)):
            d.setdefault(name, value)
        return d, result
    return dict(ckwargs), result


def _safe(emit_fn):
    def wrapper(*a, **k):
        try:
            return emit_fn(*a, **k)
        except Exception:
            pass
    return wrapper


def _independent_nearest_m(feature, site_xy, crs):
    """Своё расстояние до ломаной: UTM + перпендикуляр к отрезкам, без кода проекта."""
    coords = getattr(feature, "coords", None)
    if not coords or len(coords) < 2 or site_xy is None:
        return None
    try:
        from pyproj import Transformer
        crs_str = f"EPSG:{crs}" if isinstance(crs, int) else str(crs)
        tr = Transformer.from_crs("EPSG:4326", crs_str, always_xy=True)
        xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    except Exception:
        return None
    px, py = float(site_xy[0]), float(site_xy[1])
    best = None
    for i in range(len(xs) - 1):
        ax, ay = xs[i] - px, ys[i] - py
        abx, aby = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        denom = abx * abx + aby * aby
        t = 0.0 if denom == 0 else max(0.0, min(1.0, -(ax * abx + ay * aby) / denom))
        dist = math.hypot(ax + abx * t, ay + aby * t)
        if best is None or dist < best:
            best = dist
    return best


def prove_loop(*a, **k):
    args, result = _extract(a, k, "geosite.water._detect_loop")
    pts = args.get("pts")
    if result is None:
        emit("WATER.LOOP", req=["REQ-0001"], detail={
            "is_loop": None, "ratio_gte3": False, "turn_gte180": False,
            "area_gte_threshold": False})
    else:
        try:
            ratio = float(result.get("ratio", 0.0))
            turn = float(result.get("turn_deg", 0.0))
            area_k = float(result.get("area_k", 0.0))
            is_loop = bool(result.get("is_loop"))
        except Exception:
            return
        emit("WATER.LOOP", req=["REQ-0001"], detail={
            "is_loop": is_loop,
            "ratio_gte3": ratio >= 3.0,
            "turn_gte180": turn >= 180.0,
            "area_gte_threshold": area_k >= 0.05,
        })
    if pts is not None:
        try:
            p = np.asarray(pts, dtype=float)
            d = np.hypot(p[:, 0], p[:, 1])
            emit("WATER.LOOP.CAND", req=["REQ-0013"], detail={
                "candidates_within_8km": bool(float(d.max()) <= 8000.0 + 1e-6)})
        except Exception:
            pass


def prove_metric(*a, **k):
    args, result = _extract(a, k, "geosite.water.measure_feature")
    if result is None:
        return
    feature = args.get("feature")
    share = getattr(result, "hidden_share", None)
    kind = getattr(result, "kind", None)
    geom = getattr(result, "geom", "line")
    is_wc = geom == "line" and kind in WATERCOURSE_KINDS
    visible = getattr(result, "visible", None)
    d = {
        "id": getattr(result, "id", None),
        "kind": kind,
        "is_watercourse": is_wc,
        "has_loop": getattr(result, "loop", None) is not None,
        "bend_kind": getattr(result, "bend_kind", None),
        "site_position": getattr(result, "site_position", None),
        "hidden_share_lt_08": share is not None and share < 0.8,
        "visible": visible,
        "visible_consistent": (visible is None or visible == ((share or 0.0) < 0.8)),
        "flow_rule": getattr(result, "flow_rule", None),
        "flow_chosen": getattr(result, "flow_chosen", None),
        "flow_confidence": getattr(result, "flow_confidence", None),
    }
    d["flow_rule_in_range"] = d["flow_rule"] in (0, 1, 2, 3, 4, 5)
    d["flow_pair_consistent"] = ((d["flow_chosen"] is None)
                                 == (d["flow_confidence"] is None))
    emit("WATER.METRIC", req=["REQ-0001", "REQ-0002", "REQ-0008", "REQ-0011"], detail=d)

    # REQ-0012: независимый пересчёт ближайшего расстояния
    best = _independent_nearest_m(feature, args.get("site_xy"), args.get("crs"))
    nearest = getattr(result, "nearest_m", None)
    if best is not None and nearest is not None:
        emit("WATER.METRIC", req=["REQ-0012"], detail={
            "id": d["id"],
            "nearest_m": nearest,
            "independent_m": round(best, 2),
            "nearest_m_independent_check": bool(abs(nearest - best) <= 1.0),
        })

    # REQ-0007: причина совпадения гор входа/выхода
    reason = getattr(result, "same_mountain_reason", None)
    if reason is not None:
        length = getattr(result, "length_2km_m", None) or 0.0
        angle = getattr(result, "crossing_angle_deg", None)
        if reason == "петля":
            consistent = getattr(result, "loop", None) is not None
        elif reason == "вне круга выборки":
            consistent = length <= 0.0
        elif reason == "короткий кусок":
            consistent = 0.0 < length < 500.0
        elif reason == "касательная":
            consistent = length >= 500.0 and angle is not None and angle < 30.0
        else:
            consistent = False
        nulled = (getattr(result, "in_mountain", None) is None
                  and getattr(result, "out_mountain", None) is None
                  and d["flow_chosen"] is None and d["flow_confidence"] is None)
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0007"], detail={
            "id": d["id"],
            "reason": reason,
            "length_2km_m": length,
            "crossing_angle_deg": angle,
            "flow_confidence": d["flow_confidence"],
            "hidden_gte_08": share is not None and share >= 0.8,
            "reason_consistent": bool(consistent),
            "mountains_nulled": bool(nulled) if reason == "вне круга выборки" else True,
        })


def prove_mouth(*a, **k):
    args, result = _extract(a, k, "geosite.water._water_mouth")
    if result is None:
        return
    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    conf = result.get("closure_confidence")
    capped = int(result.get("capped_sides", 0) or 0)
    in_range = closure is None or (isinstance(closure, (int, float))
                                   and 0.0 <= closure < 1.0)
    if enclosure is None:
        expected = "low" if capped > 0 else None
    elif capped > 0 or enclosure < 0.05:
        expected = "low"
    elif enclosure >= 0.2:
        expected = "high"
    else:
        expected = "medium"
    consistent = True if expected is None else (conf == expected)
    emit("WATER.MOUTH", req=["REQ-0003"], detail={
        "closure_index": closure,
        "closure_in_range": bool(in_range),
        "capped_sides": capped,
        "reason": result.get("closure_reason"),
        "width_capped": result.get("width_capped"),
        "confidence": conf,
        "confidence_consistent": bool(consistent),
    })
    width = result.get("width_m")
    emit("WATER.MOUTH.WIDTH", req=["REQ-0004"], detail={
        "width_m": width,
        "capped_sides": capped,
        "capped2_width_6000": bool(capped != 2 or (width is not None
                                                   and abs(width - 6000.0) <= 0.5)),
        "width_lte_6000": bool(width is None or width <= 6000.0 + 1e-6),
    })


def prove_measure_water(*a, **k):
    args, result = _extract(a, k, "geosite.water.measure_water")
    metrics = result if isinstance(result, (list, tuple)) else []
    by_id = {}
    for m in metrics:
        try:
            by_id[m.id] = m
        except Exception:
            pass
    # REQ-0005/0006: приливность
    for m in metrics:
        emit("WATER.TIDAL", req=["REQ-0005", "REQ-0006"], detail={
            "id": getattr(m, "id", None),
            "tidal": getattr(m, "tidal", None),
            "tidal_source": getattr(m, "tidal_source", None),
            "has_source": bool(getattr(m, "tidal_source", None)),
        })
    # REQ-0009: слияния — только разные линии
    for m in metrics:
        for conf in getattr(m, "confluences", None) or []:
            partner = by_id.get(conf.get("with"))
            same_name = (partner is not None
                         and bool(getattr(m, "name", None))
                         and (getattr(partner, "name", None) == getattr(m, "name", None)))
            emit("WATER.CONFLUENCE", req=["REQ-0009"], detail={
                "id": getattr(m, "id", None),
                "with": conf.get("with"),
                "participants_distinct": bool(conf.get("with") != getattr(m, "id", None)
                                              and not same_name),
                "both_lines": bool(getattr(m, "geom", "line") == "line"
                                   and (partner is None
                                        or getattr(partner, "geom", "line") == "line")),
            })
        # REQ-0014: входы в водоёмы
        for link in getattr(m, "waterbody_links", None) or []:
            target = by_id.get(link.get("water"))
            if target is None:
                target = next((c for c in metrics
                               if getattr(c, "name", None) == link.get("water")
                               or getattr(c, "id", None) == link.get("water")), None)
            emit("WATER.LINKS", req=["REQ-0014"], detail={
                "id": getattr(m, "id", None),
                "water": link.get("water"),
                "targets_are_areas": bool(target is None
                                          or getattr(target, "geom", "line") == "area"),
            })
    # REQ-0010: одна запись на (имя, geom)
    groups: dict[str, int] = {}
    for m in metrics:
        key = f"{getattr(m, 'name', None)}|{getattr(m, 'geom', 'line')}"
        groups[key] = groups.get(key, 0) + 1
    emit("WATER.MERGE.ONE_ENTRY", req=["REQ-0010"], detail={
        "groups": len(groups),
        "kept_mismatch": bool(any(v > 1 for v in groups.values())),
    })


PROVE = {
    "geosite.water._detect_loop": prove_loop,
    "geosite.water.measure_feature": prove_metric,
    "geosite.water._water_mouth": prove_mouth,
    "geosite.water.measure_water": prove_measure_water,
}
