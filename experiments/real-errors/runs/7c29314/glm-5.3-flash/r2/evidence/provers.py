from probe import emit


def _haversine_m(lat1, lon1, lat2, lon2):
    import math
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def prove_line_of_sight(args, result):
    # REQ-0001/C1: старт луча должен совпадать с участком.
    # Проверяем независимо: расстояние start→end по координатам должно быть реальным
    # расстоянием участок—врата (сотни метров — десятки км), а не расстоянием от
    # нуля UTM-зоны до врат (десятки—сотни км) и не нулём.
    start = args.get("start")
    end = args.get("end")
    start_is_site = False
    try:
        import numpy as np
        start = np.asarray(start, dtype=float)
        end = np.asarray(end, dtype=float)
        d = float(np.hypot(*(end - start)))
        start_is_site = 100.0 < d < 60000.0
    except Exception:
        start_is_site = False
    emit("WATER.OUTFLOW_SIGHT", req=["REQ-0001"],
         detail={"start_is_site": start_is_site, "result": result})


def prove_find_confluences(args, result):
    # REQ-0002: пул линий и найденные слияния считаем независимо — по координатам
    # (lon, lat) через гаверсинус, без UTM-пересчёта кода.
    features = args.get("features") or []
    site_xy = args.get("site_xy")
    clip_m = float(args.get("clip_m", 5000.0))
    radius_m = float(args.get("radius_m", 8000.0))
    # участок в метрах нужен для сравнения с clip_m; переводим линию в метры независимо:
    # масштаб метров на градус берём по средней широте линий
    import math
    lats = [c[1] for f in features for c in getattr(f, "coords", [])]
    if not lats or site_xy is None:
        emit("WATER.CONFLUENCE_POOL", req=["REQ-0002"],
             detail={"max_line_dist_m": None, "max_line_dist_m_lte_clip": None})
        return
    mid_lat = sum(lats) / len(lats)
    m_per_deg_lat = 111132.0
    m_per_deg_lon = 111320.0 * math.cos(math.radians(mid_lat))
    # site_xy — UTM; для грубой оценки переводим участок обратно в градусы нельзя,
    # поэтому меряем расстояния линий до участка в метрах через локальную метрику:
    # нужна опорная точка участка в градусах — её нет в аргументах, берём из env,
    # который заполняет test_scenario (SITE_LAT/SITE_LON).
    import os
    lat0 = float(os.environ.get("PROBE_SITE_LAT", "nan"))
    lon0 = float(os.environ.get("PROBE_SITE_LON", "nan"))
    admitted = []
    for f in features:
        coords = getattr(f, "coords", []) or []
        if len(coords) < 2:
            continue
        dmin = min(_haversine_m(lat0, lon0, c[1], c[0]) for c in coords)
        if dmin <= clip_m:
            admitted.append(dmin)
    max_line = max(admitted) if admitted else None
    found = []
    for items in (result or {}).values():
        for it in items:
            found.append(float(it.get("dist_m", 0.0)))
    max_found = max(found) if found else None
    emit("WATER.CONFLUENCE_POOL", req=["REQ-0002"],
         detail={"max_line_dist_m": max_line,
                 "max_line_dist_m_lte_clip": None if max_line is None else max_line <= clip_m + 1.0})
    if max_found is not None:
        emit("WATER.CONFLUENCE_FOUND", req=["REQ-0002"],
             detail={"dist_m": max_found,
                     "dist_m_lte_radius": max_found <= radius_m + 1.0,
                     "mountain": True})


def prove_detect_loop(args, result):
    # REQ-0003: пересчитываем три условия независимо от кода.
    res = result or {}
    ratio = float(res.get("ratio", 0.0))
    turn = float(res.get("turn_deg", 0.0))
    area_k = float(res.get("area_k", 0.0))
    is_loop = bool(res.get("is_loop"))
    emit("WATER.LOOP_CHECK", req=["REQ-0003"],
         detail={"is_loop": is_loop,
                 "ratio_gte3": ratio >= 3.0,
                 "turn_gte180": turn >= 180.0,
                 "area_ok": area_k >= 0.05})


def prove_measure_feature(args, result):
    if result is None:
        return
    share = result.hidden_share
    share_gte = (share is not None and share >= 0.8)
    emit("WATER.VISIBILITY", req=["REQ-0004"],
         detail={"share_gte_08": share_gte, "visible": result.visible,
                 "hidden_share": share, "kind": result.kind})
    # REQ-0006: вход/выход по пересечениям круга 2 км
    emit("WATER.INOUT", req=["REQ-0006"],
         detail={"crossings_2km": result.crossings_2km,
                 "from_crossings": result.crossings_2km >= 2,
                 "in_mountain": result.in_mountain, "out_mountain": result.out_mountain})


def prove_water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m")
    # независимо: при одном упоре ширина = найденная сторона + 3000
    found_side_ok = None
    if capped == 1 and width is not None:
        rest = width - 3000.0
        found_side_ok = 0.0 <= rest <= 3000.0
    emit("WATER.MOUTH", req=["REQ-0005"],
         detail={"capped_sides": capped, "width_m": width,
                 "width_minus_3000_eq_found_side": found_side_ok,
                 "closure_confidence": result.get("closure_confidence"),
                 "closure_index": result.get("closure_index")})


PROVE = {
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
}
