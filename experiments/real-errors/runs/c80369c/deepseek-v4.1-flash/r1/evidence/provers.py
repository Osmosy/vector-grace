from __future__ import annotations

import math

import numpy as np
from probe import emit


def _arg(args, name, default=None, pos=None):
    if not isinstance(args, dict):
        return default
    if name in args:
        return args[name]
    kw = args.get("kwargs")
    if isinstance(kw, dict) and name in kw:
        return kw[name]
    if pos is not None:
        for key in (pos, str(pos)):
            if key in args:
                return args[key]
        seq = args.get("args")
        if isinstance(seq, (list, tuple)) and 0 <= pos < len(seq):
            return seq[pos]
        seq = args.get("positional")
        if isinstance(seq, (list, tuple)) and 0 <= pos < len(seq):
            return seq[pos]
    return default


def _num(value):
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(result):
        return None
    return result


def _circle_crossings(pts: np.ndarray, radius: float) -> list[np.ndarray]:
    out: list[np.ndarray] = []
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa < 1e-18:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a) - radius * radius)
        disc = bb * bb - 4.0 * aa * cc
        if disc < -1e-9:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        for t in sorted((t1, t2)):
            if -1e-9 <= t <= 1.0 + 1e-9:
                p = a + d * t
                if not out or float(np.hypot(*(p - out[-1]))) > 1e-6:
                    out.append(p)
    return out


def prove_is_hidden(args, result):
    tags = _arg(args, "tags", {}, 0)
    if not isinstance(tags, dict):
        tags = {}
    if (tags.get("tunnel") or "").lower() == "culvert":
        case = "tunnel"
    elif (tags.get("covered") or "").lower() in {"yes", "culvert"}:
        case = "covered"
    elif (tags.get("location") or "").lower() == "underground":
        case = "underground"
    elif (tags.get("waterway") or "") == "river":
        case = "ordinary"
    else:
        case = "other"
    emit(
        "WATER.HIDDEN",
        req=["REQ-0001"],
        detail={"case": case, "hidden": bool(result)},
    )


def prove_crossings_with_circle(args, result):
    pts = _arg(args, "pts", None, 0)
    radius = _arg(args, "radius", None, 1)
    if pts is None or radius is None:
        return
    try:
        pts_np = np.asarray(pts, dtype=float)
        radius_f = float(radius)
    except (TypeError, ValueError):
        return
    if pts_np.ndim != 2 or pts_np.shape != (2, 2):
        return
    if abs(radius_f - 2000.0) > 1e-6:
        return
    if not (
        np.allclose(pts_np[0], [-3000.0, -1500.0], atol=2.0)
        and np.allclose(pts_np[1], [3000.0, -1500.0], atol=2.0)
    ):
        return
    expected = _circle_crossings(pts_np, radius_f)
    emit(
        "WATER.CROSS.CHORD",
        req=["REQ-0004"],
        detail={
            "actual_count": len(result) if result is not None else 0,
            "expected_count": len(expected),
        },
    )


def _mountain_for_point(point: np.ndarray) -> str | None:
    try:
        from geosite import geo

        bearing = geo.normalize_deg(math.degrees(math.atan2(float(point[0]), float(point[1]))))
        return geo.mountain_name(bearing)
    except Exception:
        return None


def prove_measure_feature(args, result):
    feature = _arg(args, "feature", None, 0)
    if feature is None:
        return
    name = getattr(feature, "name", None)
    if not isinstance(name, str) or not name.startswith("SC_"):
        return

    if name in {"SC_CULVERT", "SC_STRAIGHT", "SC_BEND_INNER", "SC_BEND_OUTER"}:
        emit(
            "WATER.FEATURE",
            req=["REQ-0001", "REQ-0003"],
            detail={
                "case": name,
                "kind": getattr(result, "kind", None),
                "nearest_m": _num(getattr(result, "nearest_m", None)),
                "bend": getattr(result, "bend", None),
                "curvature_radius_m": _num(getattr(result, "curvature_radius_m", None)),
                "straight_at_site": getattr(result, "straight_at_site", None),
                "bend_kind": getattr(result, "bend_kind", None),
            },
        )
        return

    if name == "SC_CHORD":
        actual_in = getattr(result, "in_mountain", None) if result is not None else None
        actual_out = getattr(result, "out_mountain", None) if result is not None else None
        expected_in = expected_out = None
        try:
            site_xy = _arg(args, "site_xy", None)
            epsg = _arg(args, "epsg", None)
            coords = getattr(feature, "coords", [])
            if site_xy is not None and epsg is not None and len(coords) >= 2:
                from pyproj import Transformer

                tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
                xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
                site = np.asarray(site_xy, dtype=float)
                pts = np.column_stack([np.asarray(xs, dtype=float) - site[0],
                                       np.asarray(ys, dtype=float) - site[1]])
                crossings = _circle_crossings(pts, 2000.0)
                if len(crossings) >= 2:
                    expected_in = _mountain_for_point(crossings[0])
                    expected_out = _mountain_for_point(crossings[-1])
        except Exception:
            expected_in = expected_out = None
        ok = (
            expected_in is not None
            and expected_out is not None
            and actual_in == expected_in
            and actual_out == expected_out
        )
        emit(
            "WATER.CHORD.FEATURE",
            req=["REQ-0004"],
            detail={
                "case": name,
                "entry_actual": actual_in,
                "exit_actual": actual_out,
                "entry_expected": expected_in,
                "exit_expected": expected_out,
                "mountains_ok": bool(ok),
            },
        )
        return

    if name == "SC_VIS":
        vis = getattr(result, "outflow_visible", None) if result is not None else None
        emit(
            "WATER.VISIBILITY",
            req=["REQ-0008"],
            detail={
                "case": name,
                "outflow_visible": vis,
                "expected_visible": True,
                "visibility_ok": vis is True,
            },
        )


def prove_merge_by_name(args, result):
    features = _arg(args, "features", [], 0)
    if features is None:
        return
    features = list(features)
    names = [getattr(f, "name", None) for f in features]
    ids = [getattr(f, "osm_id", None) for f in features]

    if "SC_MERGE_START" in names:
        case = "start"
    elif "SC_MERGE_CONTIG" in names:
        case = "contig"
    elif "SC_MERGE_FAR" in names:
        case = "far"
    elif "SC_MERGE_DIFF_A" in names and "SC_MERGE_DIFF_B" in names:
        case = "diff"
    elif 8801 in ids and 8802 in ids:
        case = "anon"
    else:
        return

    merged = list(result) if result is not None else []
    first = merged[0] if merged else None
    emit(
        "WATER.MERGE",
        req=["REQ-0002"],
        detail={
            "case": case,
            "input_count": len(features),
            "output_count": len(merged),
            "first_ways": getattr(first, "ways", None),
            "first_coords": len(first.coords) if first is not None and hasattr(first, "coords") else None,
        },
    )


def prove_flow_convention_share(args, result):
    features = _arg(args, "features", [], 0)
    if features is None:
        return
    features = list(features)
    names = [getattr(f, "name", None) for f in features]
    if not any(isinstance(n, str) and n.startswith("SC_FLOW") for n in names):
        return
    grid = _arg(args, "grid", None, 1)
    emit(
        "WATER.FLOW_SHARE",
        req=["REQ-0005"],
        detail={
            "has_sc": True,
            "grid_present": grid is not None,
            "share": _num(result),
            "share_is_none": result is None,
            "feature_count": len(features),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    width = _num(result.get("width_m"))
    closure = _num(result.get("closure_index"))
    enclosure = _num(result.get("enclosure"))

    if closure is None:
        formula_ok = True
    elif enclosure is not None:
        formula_ok = abs(closure - enclosure / (1.0 + enclosure)) <= 0.002
    else:
        formula_ok = False

    readme_ok = False
    if closure is not None and width is not None:
        readme_expected = 1.0 - width / 4000.0
        readme_ok = abs(closure - readme_expected) <= 0.0015

    emit(
        "WATER.MOUTH",
        req=["REQ-0007", "REQ-0010"],
        detail={
            "width_m": width,
            "width_capped": bool(result.get("width_capped")),
            "capped_sides": int(result.get("capped_sides") or 0),
            "closure_index": closure,
            "closure_null": closure is None,
            "closure_reason": result.get("closure_reason"),
            "closure_confidence": result.get("closure_confidence"),
            "enclosure": enclosure,
            "formula_ok": bool(formula_ok),
            "readme_formula_ok": bool(readme_ok),
        },
    )


def prove_detect_loop(args, result):
    pts = _arg(args, "pts", None, 0)
    if pts is None:
        return
    try:
        n_points = len(pts)
    except TypeError:
        return
    detail = {"n_points": n_points, "is_none": result is None}
    if isinstance(result, dict):
        detail.update(
            {
                "gap_m": _num(result.get("gap_m")),
                "along_m": _num(result.get("along_m")),
                "ratio": _num(result.get("ratio")),
                "site_inside": result.get("site_inside"),
            }
        )
    emit("WATER.LOOP", req=["REQ-0009"], detail=detail)


def prove_site_between_branches(args, result):
    pts = _arg(args, "pts", None, 0)
    if pts is None or not isinstance(result, dict):
        return
    try:
        n_points = len(pts)
    except TypeError:
        return
    emit(
        "WATER.BRANCHES",
        req=["REQ-0009"],
        detail={
            "n_points": n_points,
            "between": result.get("between_branches"),
            "pair_deg": result.get("pair_deg"),
        },
    )


def prove_find_confluences(args, result):
    features = _arg(args, "features", [], 0)
    if features is None:
        return
    features = list(features)
    names = [getattr(f, "name", None) for f in features]
    if not any(isinstance(n, str) and n.startswith("SC_CONF_NEAR") for n in names):
        return

    entries = []
    if isinstance(result, dict):
        for value in result.values():
            if isinstance(value, list):
                entries.extend(value)
    distances = [_num(e.get("dist_m")) for e in entries if isinstance(e, dict)]
    distances = [d for d in distances if d is not None]
    min_dist = min(distances) if distances else None
    has_mountain = bool(entries) and all(
        isinstance(e, dict) and bool(e.get("mountain")) for e in entries
    )
    emit(
        "WATER.CONF.DIRECT",
        req=["REQ-0006"],
        detail={
            "case": "near",
            "total_hits": len(entries),
            "min_dist": min_dist,
            "has_mountain": bool(has_mountain),
        },
    )


def prove_measure_water(args, result):
    if result is None:
        return
    metrics = list(result) if isinstance(result, (list, tuple)) else [result]
    far_names = {"SC_FAR_A", "SC_FAR_B"}
    far = [m for m in metrics if getattr(m, "name", None) in far_names]
    if not far:
        return
    total_conf = 0
    for m in far:
        conf = getattr(m, "confluences", None) or []
        total_conf += len(conf)
    emit(
        "WATER.MEASURE.FAR",
        req=["REQ-0006"],
        detail={
            "far_metric_count": len(far),
            "far_confluence_entries": total_conf,
        },
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
}
