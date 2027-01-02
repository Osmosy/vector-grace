from __future__ import annotations

import math

import numpy as np

from probe import emit


MOUNTAIN_NAMES = (
    "子", "癸", "丑", "艮", "寅", "甲",
    "卯", "乙", "辰", "巽", "巳", "丙",
    "午", "丁", "未", "坤", "申", "庚",
    "酉", "辛", "戌", "乾", "亥", "壬",
)


def _field(obj, name, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _as_dict(obj):
    """Приводит модель/объект к словарю с именами полей по алиасам (важно для поля `with`)."""
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    dump = getattr(obj, "model_dump", None)
    if callable(dump):
        try:
            return dump(by_alias=True)
        except TypeError:
            try:
                return dump()
            except Exception:
                pass
        except Exception:
            pass
    d = getattr(obj, "dict", None)
    if callable(d):
        try:
            return d(by_alias=True)
        except Exception:
            try:
                return d()
            except Exception:
                pass
    if hasattr(obj, "__dict__"):
        try:
            return {k: v for k, v in vars(obj).items()}
        except Exception:
            return {}
    return {}


def _dict_get(d, key):
    if not isinstance(d, dict):
        return None
    if key in d:
        return d[key]
    if key == "with":
        return d.get("with_")
    return None


def _coords(obj):
    return getattr(obj, "coords", None) or []


def _closed(coords) -> bool:
    try:
        if len(coords) < 4:
            return False
        return (
            abs(float(coords[0][0]) - float(coords[-1][0])) <= 1e-8
            and abs(float(coords[0][1]) - float(coords[-1][1])) <= 1e-8
        )
    except Exception:
        return False


def _to_utm_many(coords, crs):
    from pyproj import Transformer

    if isinstance(crs, str):
        crs_s = crs
    elif isinstance(crs, (int, np.integer)):
        crs_s = f"EPSG:{int(crs)}"
    else:
        crs_s = str(crs)

    tr = Transformer.from_crs("EPSG:4326", crs_s, always_xy=True)
    lons = [float(p[0]) for p in coords]
    lats = [float(p[1]) for p in coords]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack((np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)))


def _raw_polygon_area_m2(feature, crs):
    from shapely.geometry import Polygon

    coords = _coords(feature)
    if len(coords) < 4:
        return None
    try:
        shell = _to_utm_many(coords, crs)
        holes = []
        for hole in (getattr(feature, "holes", None) or []):
            if hole:
                holes.append(_to_utm_many(hole, crs))
        geom = Polygon(shell, holes) if holes else Polygon(shell)
        if not geom.is_valid:
            geom = geom.buffer(0)
        return float(geom.area)
    except Exception:
        return None


def _sector_name(bearing_deg: float, offset_deg: float = 0.0) -> str:
    bearing = (bearing_deg + offset_deg) % 360.0
    idx = int((bearing + 7.5) // 15.0) % 24
    return MOUNTAIN_NAMES[idx]


def _segment_expected_length(p0, p1, r0, r1, *, do_sector):
    dx = float(p1[0] - p0[0])
    dy = float(p1[1] - p0[1])
    length = math.hypot(dx, dy)
    if length <= 0.0:
        return 0.0, {}

    p0x = float(p0[0])
    p0y = float(p0[1])
    a = dx * dx + dy * dy
    b = p0x * dx + p0y * dy
    c0 = p0x * p0x + p0y * p0y

    ts = [0.0, 1.0]

    for radius in (r0, r1):
        if radius < 0:
            continue
        cc = c0 - radius * radius
        disc = b * b - a * cc
        if disc >= -1e-9:
            disc = max(0.0, disc)
            root = math.sqrt(disc)
            for t in ((-b - root) / a, (-b + root) / a):
                if 1e-12 < t < 1.0 - 1e-12:
                    ts.append(float(t))

    if do_sector:
        for k in range(24):
            theta = math.radians(7.5 + 15.0 * k)
            ux = math.sin(theta)
            uy = math.cos(theta)
            ar = dx * uy - dy * ux
            br = p0x * uy - p0y * ux
            if abs(ar) <= 1e-12:
                continue
            t = -br / ar
            if not (1e-12 < t < 1.0 - 1e-12):
                continue
            vx = p0x + dx * t
            vy = p0y + dy * t
            if vx * ux + vy * uy > 0.0:
                ts.append(float(t))

    ts.sort()
    uniq = []
    for t in ts:
        if not uniq or abs(t - uniq[-1]) > 1e-10:
            uniq.append(t)

    total_m = 0.0
    by_sector = {}
    for ta, tb in zip(uniq[:-1], uniq[1:]):
        if tb - ta <= 1e-12:
            continue
        tm = (ta + tb) / 2.0
        vx = p0x + dx * tm
        vy = p0y + dy * tm
        dist = math.hypot(vx, vy)
        if not (r0 <= dist < r1):
            continue
        part = (tb - ta) * length
        total_m += part
        if do_sector:
            bearing = math.degrees(math.atan2(vx, vy))
            name = _sector_name(bearing, 0.0)
            by_sector[name] = by_sector.get(name, 0.0) + part
    return total_m, by_sector


def _expected_linear(features, crs, site_xy, ring_m, *, do_sector):
    r0, r1 = float(ring_m[0]), float(ring_m[1])
    site = np.asarray(site_xy, dtype=float).reshape(-1)[:2]
    total_m = 0.0
    by_sector = {name: 0.0 for name in MOUNTAIN_NAMES}

    for f in features:
        coords = _coords(f)
        geom = getattr(f, "geom", None)
        if geom == "area":
            continue
        if geom is None and _closed(coords):
            continue
        if len(coords) < 2:
            continue
        try:
            pts = _to_utm_many(coords, crs) - site
        except Exception:
            continue
        for i in range(len(pts) - 1):
            part_m, parts = _segment_expected_length(
                pts[i], pts[i + 1], r0, r1, do_sector=do_sector
            )
            total_m += part_m
            if do_sector:
                for name, value in parts.items():
                    by_sector[name] += value

    return total_m / 1000.0, {k: v / 1000.0 for k, v in by_sector.items()}


def prove_polygon_features(args, result):
    features = args.get("features") or []
    try:
        features = list(features)
    except Exception:
        features = []
    out = list(result) if isinstance(result, (list, tuple)) else []
    out_ids = {id(x) for x in out}

    included_non_area = 0
    included_open = 0
    for x in out:
        geom = getattr(x, "geom", None)
        if geom is not None and geom != "area":
            included_non_area += 1
        if not _closed(_coords(x)):
            included_open += 1

    missed_closed_area = 0
    for f in features:
        if getattr(f, "geom", None) == "area" and _closed(_coords(f)):
            if id(f) not in out_ids:
                missed_closed_area += 1

    emit(
        "POLY.CHECK",
        req=["REQ-0003"],
        detail={
            "n_in": len(features),
            "n_out": len(out),
            "included_non_area": int(included_non_area),
            "included_open": int(included_open),
            "missed_closed_area": int(missed_closed_area),
        },
    )


def prove_sector_water_share(args, result):
    if not isinstance(result, dict):
        return

    by_mountain = result.get("by_mountain") or {}
    vals = []
    for value in by_mountain.values():
        try:
            vals.append(float(value))
        except Exception:
            pass

    area_km2 = float(result.get("area_km2") or 0.0)
    ring_km2 = float(result.get("ring_km2") or 0.0)

    emit(
        "SHARE.SHAPE",
        req=["REQ-0001"],
        detail={
            "n_sectors": int(len(by_mountain)),
            "min_share": float(min(vals)) if vals else 0.0,
            "max_share": float(max(vals)) if vals else 0.0,
            "area_km2": area_km2,
            "ring_km2": ring_km2,
        },
    )

    features = args.get("features") or []
    try:
        features = list(features)
    except Exception:
        features = []
    crs = args.get("crs")
    site_xy = args.get("site_xy")

    area_features = [f for f in features if getattr(f, "geom", None) == "area"]
    has_area = bool(area_features)

    closed_lines = [
        f for f in features
        if getattr(f, "geom", None) == "line" and _closed(_coords(f))
    ]
    if closed_lines:
        emit(
            "SHARE.CLOSED_LINE",
            req=["REQ-0001"],
            detail={
                "line_only": not has_area,
                "area_km2": area_km2,
                "closed_lines": int(len(closed_lines)),
            },
        )

    if area_features and crs is not None:
        raw_areas = []
        for f in area_features:
            raw_areas.append(_raw_polygon_area_m2(f, crs))
        if all(a is not None for a in raw_areas):
            min_area = float(args.get("min_area_m2", 2000.0) or 2000.0)
            if raw_areas and all(float(a) < min_area for a in raw_areas):
                emit(
                    "SHARE.SMALL",
                    req=["REQ-0001"],
                    detail={
                        "area_km2": area_km2,
                        "polygons": int(result.get("polygons") or 0),
                        "n_small": int(len(raw_areas)),
                    },
                )

            if len(area_features) == 1 and site_xy is not None:
                f = area_features[0]
                holes = getattr(f, "holes", None) or []
                ring_m = args.get("ring_m") or (0.0, 0.0)
                r0, r1 = float(ring_m[0]), float(ring_m[1])
                if holes and r0 <= 1e-9 and raw_areas[0] is not None:
                    try:
                        site = np.asarray(site_xy, dtype=float).reshape(-1)[:2]
                        pts = _to_utm_many(_coords(f), crs) - site
                        max_r = float(np.hypot(pts[:, 0], pts[:, 1]).max())
                        if max_r < r1:
                            expected = float(raw_areas[0]) / 1e6
                            delta = abs(area_km2 - expected)
                            emit(
                                "SHARE.HOLES",
                                req=["REQ-0001"],
                                detail={
                                    "expected_area_km2": expected,
                                    "area_km2": area_km2,
                                    "abs_error_km2": delta,
                                },
                            )
                    except Exception:
                        pass


def prove_linear_water_by_sector(args, result):
    if not isinstance(result, dict):
        return

    features = args.get("features") or []
    try:
        features = list(features)
    except Exception:
        features = []
    crs = args.get("crs")
    site_xy = args.get("site_xy")
    ring_m = args.get("ring_m")
    if crs is None or site_xy is None or ring_m is None:
        return

    lat = args.get("lat")
    lon = args.get("lon")
    do_sector = lat is None or lon is None

    try:
        expected_total, expected_by = _expected_linear(
            features, crs, site_xy, ring_m, do_sector=do_sector
        )
    except Exception:
        return

    vals = []
    for value in result.values():
        try:
            vals.append(float(value))
        except Exception:
            pass
    reported_total = float(sum(vals))
    min_reported = float(min(vals)) if vals else 0.0
    abs_error = abs(reported_total - expected_total)

    emit(
        "LINEAR.DONE",
        req=["REQ-0002"],
        detail={
            "expected_total_km": expected_total,
            "reported_total_km": reported_total,
            "abs_error_km": abs_error,
            "min_reported_km": min_reported,
        },
    )

    if do_sector:
        max_error = 0.0
        for name in MOUNTAIN_NAMES:
            try:
                reported = float(result.get(name, 0.0) or 0.0)
            except Exception:
                reported = 0.0
            err = abs(reported - expected_by.get(name, 0.0))
            if err > max_error:
                max_error = err
        emit(
            "LINEAR.SECTOR",
            req=["REQ-0002"],
            detail={
                "max_sector_error_km": float(max_error),
                "reported_total_km": reported_total,
                "expected_total_km": expected_total,
            },
        )


def _num_equal(a, b, eps=1e-6) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    try:
        return abs(float(a) - float(b)) <= eps
    except Exception:
        return a == b


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    try:
        metrics = list(metrics)
    except Exception:
        metrics = []
    objects = list(result) if isinstance(result, (list, tuple)) else []

    emit(
        "PACK.COUNT",
        req=["REQ-0004"],
        detail={
            "n_in": len(metrics),
            "n_out": len(objects),
            "count_preserved": len(metrics) == len(objects),
        },
    )

    for metric, obj in zip(metrics, objects):
        in_confs = _field(metric, "confluences", []) or []
        out_confs = _field(obj, "confluences", []) or []

        for c_in, c_out in zip(in_confs, out_confs):
            di = _as_dict(c_in)
            do = _as_dict(c_out)

            kind_in = _dict_get(di, "kind")
            kind_out = _dict_get(do, "kind")

            with_ok = _dict_get(di, "with") == _dict_get(do, "with")
            dist_ok = _num_equal(_dict_get(di, "dist_m"), _dict_get(do, "dist_m"))
            mountain_ok = _dict_get(di, "mountain") == _dict_get(do, "mountain")

            emit(
                "PACK.CONFLUENCE",
                req=["REQ-0004"],
                detail={
                    "kind_in": kind_in,
                    "kind_out": kind_out,
                    "kind_preserved": kind_in == kind_out,
                    "core_preserved": bool(with_ok and dist_ok and mountain_ok),
                },
            )

        in_mouth = _field(metric, "water_mouth", None)
        out_mouth = _field(obj, "water_mouth", None)
        if in_mouth is not None:
            confidence_ok = (
                _field(in_mouth, "closure_confidence", None)
                == _field(out_mouth, "closure_confidence", None)
            )
            width_capped_ok = (
                _field(in_mouth, "width_capped", None)
                == _field(out_mouth, "width_capped", None)
            )
            capped_ok = (
                _field(in_mouth, "capped_sides", None)
                == _field(out_mouth, "capped_sides", None)
            )
            enclosure_ok = _num_equal(
                _field(in_mouth, "enclosure", None),
                _field(out_mouth, "enclosure", None),
            )
            emit(
                "PACK.MOUTH",
                req=["REQ-0004"],
                detail={
                    "closure_confidence_match": bool(confidence_ok),
                    "width_capped_match": bool(width_capped_ok),
                    "capped_sides_match": bool(capped_ok),
                    "enclosure_match": bool(enclosure_ok),
                    "pair_ok": bool(
                        confidence_ok and width_capped_ok and capped_ok and enclosure_ok
                    ),
                },
            )

        tidal_reason_in = _field(metric, "tidal_reason", None)
        if tidal_reason_in is not None:
            tidal_reason_out = _field(obj, "tidal_reason", None)
            emit(
                "PACK.TIDAL",
                req=["REQ-0004"],
                detail={
                    "tidal_reason_in": tidal_reason_in,
                    "tidal_reason_out": tidal_reason_out,
                    "tidal_reason_preserved": tidal_reason_in == tidal_reason_out,
                },
            )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    try:
        capped = int(result.get("capped_sides") or 0)
    except Exception:
        capped = 0

    flat_ok = None
    if capped >= 2:
        flat_ok = (
            result.get("closure_index") is None
            and result.get("closure_reason") == "flat_valley"
        )

    capped_conf_ok = None
    hills_ok = None
    if capped >= 1:
        capped_conf_ok = result.get("closure_confidence") == "low"
        none_hills = (
            int(result.get("left_hill_m") is None)
            + int(result.get("right_hill_m") is None)
        )
        hills_ok = (none_hills == capped)

    emit(
        "MOUTH.DONE",
        req=["REQ-0005"],
        detail={
            "capped_sides": capped,
            "flat_ok": flat_ok,
            "capped_conf_ok": capped_conf_ok,
            "capped_hills_ok": hills_ok,
            "closure_index": result.get("closure_index"),
            "closure_reason": result.get("closure_reason"),
            "closure_confidence": result.get("closure_confidence"),
        },
    )


PROVE = {
    "geosite.water_pack:polygon_features": prove_polygon_features,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.water_pack:linear_water_by_sector": prove_linear_water_by_sector,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water:_water_mouth": prove_water_mouth,
}
