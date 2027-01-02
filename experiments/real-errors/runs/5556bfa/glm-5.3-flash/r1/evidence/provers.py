"""Проферы: независимая сверка ответов функций с требованиями.

Каждая prove_* получает args (словарь аргументов вызова) и result (готовый ответ),
пересчитывает проверяемую величину другим путём, чем код проекта, и пишет запись
через probe.emit. Ни args, ни result не изменяются.
"""

from __future__ import annotations

import math

from probe import emit

from geosite import hydronym

EPS_M = 1.0

# типы, которые merge_by_name вообще берёт в склейку (по документации: водотоки и водоёмы)
MERGE_KINDS = {"river", "stream", "canal", "lake", "sea", "dock"}

# геодезическая длина одной формулой для входа и выхода: сравнивать длины, посчитанные
# разными формулами (сфера против эллипсоида), нельзя — разница до ~0.5% на длинных реках
try:
    from pyproj import Geod
    _GEOD = Geod(ellps="WGS84")
except Exception:  # pragma: no cover
    _GEOD = None


def _polyline_len_m(coords):
    if _GEOD is not None:
        lons = [c[0] for c in coords]
        lats = [c[1] for c in coords]
        if len(coords) < 2:
            return 0.0
        _, _, dists = _GEOD.inv(lons[:-1], lats[:-1], lons[1:], lats[1:])
        return float(sum(dists))
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
        r = 6371008.8
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = p2 - p1
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        total += 2 * r * math.asin(math.sqrt(a))
    return total


# ---------- REQ-0001: merge_by_name ----------

def prove_merge(args, result):
    features = args.get("features") or []
    # только то, что склейка вправе взять: тип из MERGE_KINDS
    usable = [f for f in features
              if getattr(f, "kind", None) in MERGE_KINDS and len(getattr(f, "coords", []) or []) >= 2]
    input_names = set()
    total_in = 0.0
    for f in usable:
        if getattr(f, "name", None):
            input_names.add(f.name)
        total_in += _polyline_len_m(f.coords)

    names_ok = True
    total_out = 0.0
    for line in result:
        total_out += _polyline_len_m(line.coords)
        nm = line.name
        if nm is None:
            continue                     # безымянная линия: имя не выдумано — это допустимо
        if nm in input_names:
            continue
        # служебный ключ безымянной группы вида «#<osm_id>» — тоже не выдуманное имя реки
        if nm.startswith("#") and not any(
                getattr(f, "name", None) for f in usable
                if hydronym.normalize_name(f.name) == hydronym.normalize_name(nm)):
            continue
        names_ok = False

    # hidden_share: арифметика доли по группам имени; «скрыт» — по канонному предикату проекта
    groups = {}
    for f in usable:
        key = hydronym.normalize_name(getattr(f, "name", None)) or f"#{getattr(f, 'osm_id', 0)}"
        ln = _polyline_len_m(f.coords)
        g = groups.setdefault(key, [0.0, 0.0])
        g[0] += ln
        if hydronym.is_hidden(f.tags or {}):
            g[1] += ln
    shares_ok = True
    for line in result:
        if line.hidden_share is None:
            continue
        key = hydronym.normalize_name(line.name) or line.key
        total_len, hidden_len = groups.get(key, [0.0, 0.0])
        if total_len <= 0:
            continue
        expected = round(hidden_len / total_len, 2)
        if abs(line.hidden_share - expected) > 0.02:
            shares_ok = False

    emit("MERGE.DONE", req=["REQ-0001"], detail={
        "names_from_input": bool(names_ok),
        # длины входа и выхода считены одной геодезической формулой; допуск — только
        # на сшивку совпадающих концов (узлы не дублируются, длина может лишь убывать)
        "length_not_greater": bool(total_out <= total_in + 2.0),
        "hidden_share_ok": bool(shares_ok),
    })


# ---------- REQ-0002: _detect_loop ----------

def _max_ratio_all_pairs(pts, near_m=2000.0, apart_m=1500.0):
    """Максимальное отношение along/gap по ВСЕМ парам точек (не по выборке кода)."""
    import numpy as np
    pts = np.asarray(pts, dtype=float)
    n = len(pts)
    if n < 3:
        return 0.0
    seg = np.hypot(*(np.diff(pts, axis=0).T))
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    best = 0.0
    step = max(1, n // 2000)             # разрежаем для скорости, но по всем диапазонам
    idx = list(range(0, n, step))
    if idx[-1] != n - 1:
        idx.append(n - 1)
    for a_pos, i in enumerate(idx):
        xi, yi = pts[i]
        for j in idx[a_pos + 1:]:
            along = cum[j] - cum[i]
            if along < apart_m:
                continue
            gap = math.hypot(pts[j][0] - xi, pts[j][1] - yi)
            if gap < 1.0 or gap > near_m:
                continue
            best = max(best, along / gap)
    return best


def prove_loop(args, result):
    pts = args.get("pts")
    max_ratio = _max_ratio_all_pairs(pts) if pts is not None else None
    if result is None:
        # None допустим, только если даже по всем парам точек изгиба нет (max < 1.5).
        # Если по всем парам max ≥ 1.5, а код ответил None, — выборка кода потеряла изгиб.
        no_weak_loop = True if max_ratio is None else bool(max_ratio < 1.5 - 1e-9)
        emit("LOOP.DONE", req=["REQ-0002"], detail={
            "loop_invariants_ok": True, "ratio_consistent": True,
            "no_weak_loop": bool(no_weak_loop)})
        return
    gap = float(result.get("gap_m") or 0.0)
    along = float(result.get("along_m") or 0.0)
    ratio = float(result.get("ratio") or 0.0)
    turn = float(result.get("turn_deg") or 0.0)
    area_k = float(result.get("area_k") or 0.0)
    # gap_m и along_m округлены до 0.1 м, ratio — до 0.01: при малом gap относительная
    # ошибка деления на округлённых значениях до ~0.05/gap
    tol = 0.03 + 0.02 * ratio + 0.06 * ratio / max(gap, 1.0)
    ratio_recomputed = (along / gap) if gap > 0 else 0.0
    ratio_consistent = abs(ratio - ratio_recomputed) <= tol
    full_loop = (ratio >= 3.0 - 1e-9 and turn >= 180.0 - 1e-9 and area_k >= 0.05 - 1e-9)
    loop_invariants_ok = True
    no_weak_loop = True
    if result.get("is_loop"):
        loop_invariants_ok = full_loop
    else:
        # не-петля: это изгиб, и он не должен удовлетворять всем трём признакам петли сразу
        if full_loop:
            no_weak_loop = False
    emit("LOOP.DONE", req=["REQ-0002"], detail={
        "loop_invariants_ok": bool(loop_invariants_ok),
        "ratio_consistent": bool(ratio_consistent),
        "no_weak_loop": bool(no_weak_loop),
    })


# ---------- REQ-0003, REQ-0005, REQ-0009: measure_feature ----------

def prove_measure(args, result):
    if result is None:
        return
    share = getattr(result, "hidden_share", None)
    hidden_flag = bool(getattr(result, "hidden", False))
    culvert_expected = hidden_flag or (share is not None and share >= 0.8)
    culvert_rule_ok = (result.kind == "culvert") == culvert_expected
    visible_expected = (share or 0.0) < 0.8
    visible_rule_ok = bool(result.visible) == visible_expected
    culvert_no_flow = True
    if result.kind == "culvert" and result.flow_rule not in (None, 0):
        culvert_no_flow = False
    tidal = result.tidal
    tidal_source = result.tidal_source
    tidal_source_paired = (tidal is not None) == (tidal_source is not None)
    valid = {"子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
             "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"}
    mountain_names_valid = ((result.in_mountain is None or result.in_mountain in valid)
                            and (result.out_mountain is None or result.out_mountain in valid))
    emit("MEASURE.DONE", req=["REQ-0003", "REQ-0005", "REQ-0009"], detail={
        "culvert_rule_ok": bool(culvert_rule_ok),
        "visible_rule_ok": bool(visible_rule_ok),
        "culvert_no_flow": bool(culvert_no_flow),
        "tidal_source_paired": bool(tidal_source_paired),
        "tidal_null_no_guess": bool(tidal is not None or tidal_source is None),
        "mountain_names_valid": bool(mountain_names_valid),
    })


# ---------- REQ-0004: _water_mouth ----------

def prove_mouth(args, result):
    if result is None:
        return
    enc = result.get("enclosure")
    closure = result.get("closure_index")
    capped = result.get("capped_sides", 0)
    closure_formula_ok = True
    if closure is not None and enc is not None:
        closure_formula_ok = abs(closure - round(enc / (1.0 + enc), 3)) <= 0.002
    capped_rule_ok = True
    if capped >= 2:
        capped_rule_ok = (closure is None
                          and result.get("closure_reason") == "flat_valley")
    capped_rule_ok = bool(capped_rule_ok) and (bool(result.get("width_capped")) == (capped > 0))
    conf_expected = ("low" if (capped > 0 or (enc is not None and enc < 0.05))
                     else ("high" if (enc or 0.0) >= 0.2 else "medium"))
    confidence_rule_ok = result.get("closure_confidence") == conf_expected
    emit("MOUTH.DONE", req=["REQ-0004"], detail={
        "closure_formula_ok": bool(closure_formula_ok),
        "capped_rule_ok": bool(capped_rule_ok),
        "confidence_rule_ok": bool(confidence_rule_ok),
    })


# ---------- REQ-0006: find_confluences ----------

def prove_confluences(args, result):
    labels = {}
    for f in args.get("features") or []:
        key = getattr(f, "key", None) or getattr(f, "uid", None)
        if key:
            labels[key] = getattr(f, "name", None) or key
    no_self = True
    sorted_capped = True
    for key, items in (result or {}).items():
        label = labels.get(key, key)
        for item in items:
            if item.get("with") == label:
                no_self = False
        dists = [it.get("dist_m", 0.0) for it in items]
        if dists != sorted(dists) or len(items) > 5:
            sorted_capped = False
    emit("CONFLUENCE.DONE", req=["REQ-0006"], detail={
        "no_self_confluence": bool(no_self),
        "sorted_and_capped": bool(sorted_capped),
    })


# ---------- REQ-0007: _one_entry_per_name ----------

def prove_one_per_name(args, result):
    metrics = args.get("metrics") or []
    seen = set()
    unique_names = True
    for m in result:
        key = hydronym.normalize_name(m.name) or m.id
        if key in seen:
            unique_names = False
        seen.add(key)
    epsg = args.get("epsg")
    site_xy = args.get("site_xy")
    radius = args.get("radius_m", 8000.0)
    main_channel_kept = True
    if epsg is not None and site_xy is not None:
        from geosite.water import to_utm
        groups = {}
        for m in metrics:
            groups.setdefault(hydronym.normalize_name(m.name) or m.id, []).append(m)
        for m in result:
            key = hydronym.normalize_name(m.name) or m.id
            items = groups.get(key, [])
            if len(items) <= 1 or m.kind not in {"river", "stream", "canal", "culvert"}:
                continue

            def cov(metric):
                if not metric.coords or len(metric.coords) < 2:
                    return 0.0
                pts = to_utm(metric.coords, epsg) - site_xy
                total = 0.0
                for a, b in zip(pts[:-1], pts[1:]):
                    if float(math.hypot(*((a + b) / 2.0))) <= radius:
                        total += float(math.hypot(*(b - a)))
                return total

            best = max(cov(it) for it in items)
            if cov(m) < best - EPS_M:
                main_channel_kept = False
    emit("ONEPERNAME.DONE", req=["REQ-0007"], detail={
        "unique_names": bool(unique_names),
        "main_channel_kept": bool(main_channel_kept),
    })


# ---------- REQ-0008: clip_near ----------

def prove_clip(args, result):
    limit = float(args.get("limit_m", 0.0))
    pts = args.get("pts")
    had_outside = False
    if pts is not None and len(pts):
        import numpy as np
        arr = np.asarray(pts, dtype=float)
        d = np.hypot(arr[:, 0], arr[:, 1])
        had_outside = bool(d.max() > limit)
    boundary_ok = True
    for piece in result:
        for p in piece:
            if math.hypot(p[0], p[1]) > limit + EPS_M:
                boundary_ok = False
        if had_outside:
            # у линии, выходящей за круг, оба края каждого куска — на границе круга;
            # у целиком внутренней линии это условие не применяется
            for p in (piece[0], piece[-1]):
                if abs(math.hypot(p[0], p[1]) - limit) > 1.0:
                    boundary_ok = False
    if not had_outside and len(result) != 1:
        boundary_ok = False
    emit("CLIP.DONE", req=["REQ-0008"], detail={"boundary_ok": bool(boundary_ok)})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_one_entry_per_name": prove_one_per_name,
    "geosite.water:clip_near": prove_clip,
}
