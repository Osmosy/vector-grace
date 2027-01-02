from probe import emit

import math


def prove_measure_water(args, result):
    """args: (lat, lon) + kwargs measure_water; result: список WaterMetrics."""
    emit("WATER.CALL", req=["REQ-0001"],
         detail={"lat": args.get("lat"), "lon": args.get("lon"), "n": len(result)})

    nearest = [m.nearest_m for m in result]
    emit("WATER.SORTED_OK", req=["REQ-0001"],
         detail={"sorted": all(a <= b for a, b in zip(nearest, nearest[1:]))})

    for m in result:
        detail = {
            "name": m.name, "kind": m.kind, "nearest_m": m.nearest_m,
            "in_mountain": m.in_mountain, "out_mountain": m.out_mountain,
            "bend": m.bend, "curvature_radius_m": m.curvature_radius_m,
            "straight_at_site": m.straight_at_site,
            "outflow_visible": m.outflow_visible,
        }
        if m.loop is not None:
            detail["loop_gap_m"] = m.loop.get("gap_m")
            detail["loop_ratio"] = m.loop.get("ratio")
            detail["loop_site_inside"] = m.loop.get("site_inside")
        if m.confluences:
            detail["confluence_dist_m"] = m.confluences[0].get("dist_m")
        emit("WATER.MEASURED", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                                    "REQ-0005", "REQ-0006", "REQ-0008", "REQ-0009"],
             detail=detail)


def prove_merge_by_name(args, result):
    """args: (features,); result: список MergedLine. Число ways считаем независимо."""
    by_name = {}
    for f in args["features"]:
        if f.name:
            by_name.setdefault(f.name, []).append(f)
    for name, feats in by_name.items():
        lines = [m for m in result if m.name == name]
        emit("WATER.MERGED", req=["REQ-0010"],
             detail={"name": name, "lines": len(lines), "ways": len(feats),
                     "covered_ways": sum(m.ways for m in lines)})


def prove_water_mouth(args, result):
    """args: (grid, exit_pt, flow_pt, site_xy); result: dict или None."""
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0007"], detail={"present": False})
        return
    detail = {
        "present": True,
        "width_m": result.get("width_m"),
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "width_capped": result.get("width_capped"),
        "capped_sides": result.get("capped_sides"),
        "closure_reason": result.get("closure_reason"),
    }
    ci = result.get("closure_index")
    if ci is not None:                      # REQ-0007#C2: отсутствие поля = null
        detail["closure_index"] = ci
    emit("WATER.MOUTH", req=["REQ-0007"], detail=detail)


def prove_flow_convention_share(args, result):
    """args: (features, grid, epsg); result: float | None."""
    detail = {"has_grid": args.get("grid") is not None}
    if result is not None:                  # REQ-0011#C2: None = значения нет
        detail["share"] = result
    emit("WATER.FLOW_SHARE", req=["REQ-0011"], detail=detail)


def prove_find_confluences(args, result):
    total = sum(len(v) for v in result.values())
    emit("WATER.CONFLUENCES", req=["REQ-0006"],
         detail={"entries": total, "keys": len(result)})


def _independent_los(grid, start_abs, end_abs, eye_m=2.0, step_m=50.0):
    """Независимая проверка видимости: луч строго из участка (абсолютные координаты)
    в точку выхода, глаз 2 м, глазок цели 0.5 м, порог 1 м — как обещано в README."""
    dx, dy = end_abs[0] - start_abs[0], end_abs[1] - start_abs[1]
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = grid.point_value(start_abs[0], start_abs[1])
    z1 = grid.point_value(end_abs[0], end_abs[1])
    if math.isnan(z0) or math.isnan(z1):
        return None
    h0, h1 = z0 + eye_m, z1 + 0.5
    n = max(2, int(length / step_m))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(start_abs[0] + dx * t, start_abs[1] + dy * t)
        if math.isnan(z):
            continue
        if z > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def prove_measure_feature(args, result):
    """Независимые перепроверки: (1) радиус кривизны и сторона изгиба из сырых
    координат; (2) видимость ухода воды лучом строго из участка."""
    if result is None:
        return
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    grid = args.get("grid")
    if feature is None or site_xy is None or epsg is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in feature.coords], [c[1] for c in feature.coords])
    pts = [[x - site_xy[0], y - site_xy[1]] for x, y in zip(xs, ys)]

    # --- REQ-0003/0004: радиус кривизны и bend ---
    if len(pts) >= 3:
        best_i, best_d = 1, None
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            abx, aby = bx - ax, by - ay
            denom = abx * abx + aby * aby
            t = 0.0 if denom == 0 else max(0.0, min(1.0, (-ax * abx - ay * aby) / denom))
            d = math.hypot(ax + abx * t, ay + aby * t)
            if best_d is None or d < best_d:
                best_d, best_i = d, i
        j = min(max(best_i, 1), len(pts) - 2)
        a, b, c = pts[j - 1], pts[j], pts[j + 1]
        d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
        if abs(d) > 1e-12:
            ux = ((a[0]**2 + a[1]**2) * (b[1] - c[1]) + (b[0]**2 + b[1]**2) * (c[1] - a[1])
                  + (c[0]**2 + c[1]**2) * (a[1] - b[1])) / d
            uy = ((a[0]**2 + a[1]**2) * (c[0] - b[0]) + (b[0]**2 + b[1]**2) * (a[0] - c[0])
                  + (c[0]**2 + c[1]**2) * (b[0] - a[0])) / d
            r = math.hypot(ux - pts[j][0], uy - pts[j][1])
            to_c = (ux - pts[j][0], uy - pts[j][1])
            to_s = (-pts[j][0], -pts[j][1])
            cosang = (to_c[0] * to_s[0] + to_c[1] * to_s[1]) / (math.hypot(*to_c) * math.hypot(*to_s))
            bend = "inner" if cosang > 0 else "outer"
        else:
            r, bend = None, None
        emit("WATER.CHECK", req=["REQ-0003", "REQ-0004"],
             detail={"name": result.name,
                     "independent_radius_m": None if r is None else round(r, 1),
                     "independent_bend": bend,
                     "reported_radius_m": result.curvature_radius_m,
                     "reported_bend": result.bend,
                     "reported_straight": result.straight_at_site})

    # --- REQ-0008: видимость ухода воды, луч строго из участка ---
    if grid is not None and len(pts) >= 2:
        # точка выхода: последнее пересечение русла с окружностью 8 км
        # (направление течения — к концу линии, как в OSM-соглашении)
        R = 8000.0
        exit_rel = None
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            da, db = math.hypot(ax, ay), math.hypot(bx, by)
            if (da - R) * (db - R) > 0:
                continue
            lo, hi = 0.0, 1.0
            for _ in range(40):
                mid = (lo + hi) / 2
                m = (ax + (bx - ax) * mid, ay + (by - ay) * mid)
                if (math.hypot(*m) - R) * (da - R) > 0:
                    lo = mid
                else:
                    hi = mid
            exit_rel = (ax + (bx - ax) * (lo + hi) / 2, ay + (by - ay) * (lo + hi) / 2)
        if exit_rel is not None:
            exit_abs = (exit_rel[0] + site_xy[0], exit_rel[1] + site_xy[1])
            indep = _independent_los(grid, (site_xy[0], site_xy[1]), exit_abs)
            emit("WATER.VIS_CHECK", req=["REQ-0008"],
                 detail={"name": result.name, "independent_visible": indep,
                         "reported": result.outflow_visible,
                         "start": "site_absolute",
                         "exit_abs": [round(exit_abs[0], 1), round(exit_abs[1], 1)]})


PROVE = {
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
}
