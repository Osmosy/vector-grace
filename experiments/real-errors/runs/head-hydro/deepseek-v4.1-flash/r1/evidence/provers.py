from __future__ import annotations

import math

from probe import emit


def _arg(args, name, index):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        for key in ("args", "_args", "positional"):
            seq = args.get(key)
            if isinstance(seq, (list, tuple)) and len(seq) > index:
                return seq[index]
    return None


def _num(value):
    if value is None:
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is None and b is None
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return False


def _rough_distance_m(lat0, lon0, points):
    """Независимая локальная оценка расстояния до ломаной, точки (lon, lat)."""
    if not points:
        return float("inf")
    lat0 = float(lat0)
    lon0 = float(lon0)
    ky = 111_195.0
    kx = ky * max(math.cos(math.radians(lat0)), 1e-9)
    best = float("inf")
    prev = None
    for pt in points:
        lon, lat = float(pt[0]), float(pt[1])
        x = (lon - lon0) * kx
        y = (lat - lat0) * ky
        if prev is None:
            best = min(best, math.hypot(x, y))
        else:
            ax, ay = prev
            bx, by = x, y
            dx, dy = bx - ax, by - ay
            seg = dx * dx + dy * dy
            t = 0.0 if seg <= 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg))
            best = min(best, math.hypot(ax + t * dx, ay + t * dy))
        prev = (x, y)
    return best


def _small_reader(reader):
    if reader is None:
        return False
    try:
        return len(reader) <= 128
    except Exception:
        return False


def _kind(m):
    value = getattr(m, "kind", "")
    return str(value).lower() if value is not None else ""


def _is_watercourse(m):
    geom = getattr(m, "geom", None)
    if geom not in (None, "line"):
        return False
    return _kind(m) in {"river", "stream", "canal"}


def prove_distance(args, result):
    lat0 = _arg(args, "lat0", 0)
    lon0 = _arg(args, "lon0", 1)
    points = _arg(args, "points", 2)
    detail = {}

    finite = False
    nonnegative = False
    try:
        value = float(result)
        finite = math.isfinite(value)
        nonnegative = finite and value >= -1e-9
        detail["distance_m"] = value
    except (TypeError, ValueError):
        detail["distance_m"] = None

    detail["finite"] = finite
    detail["nonnegative"] = nonnegative

    if lat0 is not None and lon0 is not None and points:
        try:
            lat0f = float(lat0)
            lon0f = float(lon0)
            on_vertex = any(
                abs(float(pt[1]) - lat0f) <= 1e-12
                and abs(float(pt[0]) - lon0f) <= 1e-12
                for pt in points
                if len(pt) >= 2
            )
            if on_vertex:
                detail["case"] = "zero_vertex"
                try:
                    detail["zero_ok"] = abs(float(result)) <= 1e-6
                except (TypeError, ValueError):
                    detail["zero_ok"] = False

            equator_case = (
                abs(lat0f) <= 1e-12
                and abs(lon0f) <= 1e-12
                and len(points) >= 2
                and abs(float(points[0][0]) - 0.001) <= 1e-12
                and abs(float(points[0][1])) <= 1e-12
                and abs(float(points[1][0]) - 0.001) <= 1e-12
                and abs(float(points[1][1]) - 0.001) <= 1e-12
            )
            if equator_case:
                detail["case"] = "equator_001"
                expected = 111_319.490793 * 0.001
                try:
                    detail["equator_ok"] = abs(float(result) - expected) <= 1.0
                except (TypeError, ValueError):
                    detail["equator_ok"] = False
        except Exception:
            pass

    emit("HYDRO.DISTANCE", req=["REQ-0001"], detail=detail)


def prove_nearest(args, result):
    lat = _arg(args, "lat", 0)
    lon = _arg(args, "lon", 1)
    max_km = args.get("max_km", 10.0) if isinstance(args, dict) else 10.0
    if max_km is None:
        max_km = 10.0
    max_m = float(max_km) * 1000.0
    reader = args.get("reader") if isinstance(args, dict) else None
    index = args.get("index") if isinstance(args, dict) else None

    detail = {
        "empty_result": result is None,
        "case": "empty_radius" if float(max_km) <= 0.1 else "default",
    }

    if result is None:
        detail["within_max"] = True
        detail["fields_present"] = None
        detail["source_ok"] = None
    elif isinstance(result, dict):
        dist = result.get("distance_m")
        detail["distance_m"] = dist
        try:
            detail["within_max"] = float(dist) <= max_m + 0.2
        except (TypeError, ValueError):
            detail["within_max"] = False
        required = ("HYRIV_ID", "ORD_STRA", "DIS_AV_CMS", "distance_m")
        detail["fields_present"] = all(k in result for k in required)
        source = result.get("source") or ""
        detail["source_ok"] = "HydroRIVERS" in str(source)
    else:
        detail["within_max"] = False
        detail["fields_present"] = False
        detail["source_ok"] = False

    selection_ok = None
    if lat is not None and lon is not None and _small_reader(reader) and index is not None:
        best = None
        try:
            for row in index:
                idx = int(row[0])
                shape = reader.shape(idx)
                dist = _rough_distance_m(lat, lon, shape.points)
                if dist <= max_m + 1e-6:
                    rec = reader.record(idx).as_dict()
                    if best is None or dist < best[0]:
                        best = (dist, rec.get("HYRIV_ID"))
        except Exception:
            best = None

        if best is None:
            selection_ok = result is None
        else:
            selection_ok = isinstance(result, dict) and result.get("HYRIV_ID") == best[1]

    detail["selection_ok"] = selection_ok
    emit("HYDRO.NEAREST", req=["REQ-0002"], detail=detail)


def prove_reaches_within(args, result):
    lat = _arg(args, "lat", 0)
    lon = _arg(args, "lon", 1)
    max_km = args.get("max_km", 2.0) if isinstance(args, dict) else 2.0
    if max_km is None:
        max_km = 2.0
    max_m = float(max_km) * 1000.0
    with_geometry = bool(args.get("with_geometry", False)) if isinstance(args, dict) else False
    reader = args.get("reader") if isinstance(args, dict) else None
    index = args.get("index") if isinstance(args, dict) else None
    items = result if isinstance(result, list) else []
    valid_result = isinstance(result, list)

    distances = []
    fields_ok = valid_result
    for item in items:
        if not isinstance(item, dict):
            fields_ok = False
            continue
        if "distance_m" not in item or "HYRIV_ID" not in item or "ORD_STRA" not in item:
            fields_ok = False
        try:
            distances.append(float(item.get("distance_m")))
        except (TypeError, ValueError):
            fields_ok = False

    detail = {
        "count": len(items),
        "all_within": valid_result and all(d <= max_m + 0.2 for d in distances),
        "distances_nonneg": valid_result and all(d >= -1e-9 for d in distances),
        "fields_present": fields_ok if valid_result else False,
        "with_geometry": with_geometry,
    }

    if with_geometry:
        detail["geometry_ok"] = valid_result and all(
            isinstance(item, dict) and bool(item.get("_points")) for item in items
        )
    else:
        detail["geometry_ok"] = None

    count_matches = None
    if lat is not None and lon is not None and _small_reader(reader) and index is not None:
        expected_ids = set()
        try:
            for row in index:
                idx = int(row[0])
                shape = reader.shape(idx)
                dist = _rough_distance_m(lat, lon, shape.points)
                if dist <= max_m + 1e-6:
                    rec = reader.record(idx).as_dict()
                    expected_ids.add(rec.get("HYRIV_ID"))
            got_ids = {
                item.get("HYRIV_ID") for item in items if isinstance(item, dict)
            }
            count_matches = got_ids == expected_ids
        except Exception:
            count_matches = None

    detail["count_matches"] = count_matches
    emit("HYDRO.REACHES", req=["REQ-0003"], detail=detail)


def prove_site_reach(args, result):
    lat = _arg(args, "lat", 0)
    lon = _arg(args, "lon", 1)
    max_km = args.get("max_km", 2.0) if isinstance(args, dict) else 2.0
    if max_km is None:
        max_km = 2.0
    max_m = float(max_km) * 1000.0
    reaches = args.get("reaches") if isinstance(args, dict) else None
    reader = args.get("reader") if isinstance(args, dict) else None
    index = args.get("index") if isinstance(args, dict) else None

    candidates = []
    calculable = False

    if reaches is not None and isinstance(reaches, (list, tuple)):
        calculable = True
        for item in reaches:
            if not isinstance(item, dict):
                continue
            dist = item.get("distance_m")
            if dist is None:
                pts = item.get("_points") or item.get("points") or []
                if lat is not None and lon is not None and pts:
                    dist = _rough_distance_m(lat, lon, pts)
            try:
                if dist is not None and float(dist) <= max_m + 0.2:
                    candidates.append(item)
            except (TypeError, ValueError):
                continue
    elif lat is not None and lon is not None and _small_reader(reader) and index is not None:
        calculable = True
        try:
            for row in index:
                idx = int(row[0])
                shape = reader.shape(idx)
                dist = _rough_distance_m(lat, lon, shape.points)
                if dist <= max_m + 1e-6:
                    rec = reader.record(idx).as_dict()
                    item = dict(rec)
                    item["distance_m"] = dist * 1.0
                    item["_points"] = list(shape.points)
                    candidates.append(item)
        except Exception:
            candidates = []
            calculable = False

    best = None
    if candidates:
        best = max(
            candidates,
            key=lambda r: (_num(r.get("ORD_STRA")), _num(r.get("DIS_AV_CMS"))),
        )

    detail = {}
    if result is None:
        detail["within_radius"] = True
        detail["fields_present"] = None
        detail["source_ok"] = None
    elif isinstance(result, dict):
        dist = result.get("distance_m")
        detail["distance_m"] = dist
        try:
            detail["within_radius"] = float(dist) <= max_m + 0.2
        except (TypeError, ValueError):
            detail["within_radius"] = False
        required = (
            "order", "order_class", "discharge_m3s", "distance_m",
            "channels_within_km", "hyriv_id", "source",
        )
        detail["fields_present"] = all(k in result for k in required)
        detail["source_ok"] = "HydroRIVERS" in str(result.get("source") or "")
    else:
        detail["within_radius"] = False
        detail["fields_present"] = False
        detail["source_ok"] = False

    selection_ok = None
    if calculable:
        if best is None:
            selection_ok = result is None
        elif isinstance(result, dict):
            selection_ok = (
                result.get("order") == best.get("ORD_STRA")
                and _close(result.get("discharge_m3s"), best.get("DIS_AV_CMS"))
            )
        else:
            selection_ok = False

    detail["selection_ok"] = selection_ok

    tie_case = False
    if len(candidates) >= 2:
        max_order = max(_num(c.get("ORD_STRA")) for c in candidates)
        top = [c for c in candidates if _num(c.get("ORD_STRA")) == max_order]
        discharges = {round(_num(c.get("DIS_AV_CMS")), 9) for c in top}
        tie_case = len(top) >= 2 and len(discharges) > 1
    detail["tie_case"] = tie_case
    detail["tie_ok"] = selection_ok if tie_case else None

    if reaches is None and _small_reader(reader) and index is not None:
        detail["case"] = "fake_radius"
    elif tie_case:
        detail["case"] = "tie_discharge"
    else:
        detail["case"] = "default"

    emit("HYDRO.SITE_REACH", req=["REQ-0004"], detail=detail)


def prove_assign(args, result):
    metrics = _arg(args, "metrics", 0)
    reach = _arg(args, "reach", 1)
    metrics = list(metrics) if metrics is not None else []

    max_site_m = args.get("max_site_m", 1000.0) if isinstance(args, dict) else 1000.0
    agree_m = args.get("agree_m", 400.0) if isinstance(args, dict) else 400.0
    min_share = args.get("min_share", 0.6) if isinstance(args, dict) else 0.6
    if max_site_m is None:
        max_site_m = 1000.0
    if agree_m is None:
        agree_m = 400.0
    if min_share is None:
        min_share = 0.6

    if isinstance(reach, dict):
        reach_order = reach.get("order")
        reach_discharge = reach.get("discharge_m3s")
        points = reach.get("_points") or reach.get("points") or []
    else:
        reach_order = getattr(reach, "order", None) if reach is not None else None
        reach_discharge = getattr(reach, "discharge_m3s", None) if reach is not None else None
        points = getattr(reach, "_points", None) or [] if reach is not None else []

    shares = []
    eligible_flags = []
    expected_flags = [False] * len(metrics)

    for m in metrics:
        coords = getattr(m, "coords", None) or []
        nearest = getattr(m, "nearest_m", None)
        eligible = (
            _is_watercourse(m)
            and nearest is not None
            and _num(nearest) <= float(max_site_m) + 1e-6
        )
        share = None
        if points and len(coords) >= 2:
            try:
                near = 0
                for pt in points:
                    d = _rough_distance_m(float(pt[1]), float(pt[0]), coords)
                    if d <= float(agree_m) + 1e-6:
                        near += 1
                share = near / len(points)
            except Exception:
                share = None
        shares.append(share)
        eligible_flags.append(eligible)

    qualifying = [
        i for i, m in enumerate(metrics)
        if eligible_flags[i] and shares[i] is not None and shares[i] >= float(min_share) - 1e-9
    ]
    if qualifying:
        chosen = max(qualifying, key=lambda i: (shares[i], -i))
        expected_flags[chosen] = True

    scenario_tag = "existing"
    for m in metrics:
        name = getattr(m, "name", "") or ""
        if str(name).startswith("SCN_"):
            scenario_tag = str(name)
            break

    order_now_list = []
    for i, m in enumerate(metrics):
        name = getattr(m, "name", "") or ""
        tag = str(name) if str(name).startswith("SCN_") else "existing"
        order_now = getattr(m, "order", None)
        discharge_now = getattr(m, "discharge_m3s", None)
        order_now_list.append(order_now)

        order_matches = reach is not None and reach_order is not None and order_now == reach_order
        discharge_matches = (
            reach is not None and _close(discharge_now, reach_discharge)
        )
        detail = {
            "tag": tag,
            "name": str(name),
            "kind": _kind(m),
            "nearest_m": getattr(m, "nearest_m", None),
            "order": order_now,
            "discharge_m3s": discharge_now,
            "order_is_null": order_now is None,
            "order_matches": order_matches,
            "discharge_matches": discharge_matches,
            "code_assigned": bool(order_matches and discharge_matches),
            "expected_assigned": expected_flags[i],
            "eligible": eligible_flags[i],
            "share": shares[i],
        }
        emit("HYDRO.ASSIGN.METRIC", req=["REQ-0005", "REQ-0006"], detail=detail)

    warnings = result if isinstance(result, list) else []
    warning_strings = [str(w) for w in warnings]
    assigned_count = sum(1 for value in order_now_list if value is not None)
    call_detail = {
        "tag": scenario_tag,
        "reach_present": reach is not None,
        "has_points": bool(points),
        "warning_count": len(warning_strings),
        "warning_site_hydro": any("site.hydro" in w for w in warning_strings),
        "warning_hydro": any("HydroRIVERS" in w for w in warning_strings),
        "assigned_count": assigned_count,
        "no_assignment": assigned_count == 0,
    }
    emit("HYDRO.ASSIGN.CALL", req=["REQ-0006"], detail=call_detail)


PROVE = {
    "geosite.hydro:_distance_m": prove_distance,
    "geosite.hydro:nearest": prove_nearest,
    "geosite.hydro:reaches_within": prove_reaches_within,
    "geosite.hydro:site_reach": prove_site_reach,
    "geosite.hydro:assign": prove_assign,
}
