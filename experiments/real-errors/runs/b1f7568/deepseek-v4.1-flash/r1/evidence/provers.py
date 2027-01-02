from __future__ import annotations

import math

import numpy as np

from probe import emit


def _get(args, name, default=None, pos=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        pa = args.get("args")
        if pos is not None and isinstance(pa, (list, tuple)) and len(pa) > pos:
            return pa[pos]
        return default
    if isinstance(args, (list, tuple)) and pos is not None and len(args) > pos:
        return args[pos]
    return default


def _as_float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _exact_length_inside_circle(coords, site_xy, epsg, radius_m):
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    xs, ys = [], []
    for lon, lat in coords:
        x, y = tr.transform(lon, lat)
        xs.append(float(x))
        ys.append(float(y))
    pts = np.column_stack([xs, ys]) - np.asarray(site_xy, dtype=float)
    radius = float(radius_m)
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 1e-18:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - radius * radius
        disc = bb * bb - 4.0 * aa * cc
        if disc <= 0.0:
            continue
        root = math.sqrt(disc)
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        if t1 > t2:
            t1, t2 = t2, t1
        lo = max(0.0, t1)
        hi = min(1.0, t2)
        if hi > lo:
            total += math.sqrt(aa) * (hi - lo)
    return total


def prove_coverage(args, result):
    try:
        coords = _get(args, "coords", pos=0)
        site_xy = _get(args, "site_xy", pos=1)
        epsg = _get(args, "epsg", pos=2)
        radius_m = _as_float(_get(args, "radius_m", 2000.0, pos=3), 2000.0)
        if not coords or site_xy is None or epsg is None or result is None:
            return
        expected = _exact_length_inside_circle(coords, site_xy, epsg, radius_m)
        got = float(result)
        diff = abs(got - expected)
        emit(
            "WATER.COVERAGE2KM",
            req=["REQ-0001"],
            detail={
                "consistent": bool(diff <= 1.0),
                "diff_m": round(float(diff), 3),
                "result_m": round(got, 3),
                "expected_m": round(float(expected), 3),
                "radius_m": radius_m,
            },
        )
    except Exception:
        return


def prove_parse_features(args, result):
    try:
        payload = _get(args, "payload", pos=0)
        if not isinstance(payload, dict):
            return
        relations = []
        for el in payload.get("elements") or []:
            if not isinstance(el, dict) or el.get("type") != "relation":
                continue
            tags = el.get("tags") or {}
            if tags.get("_req_marker") == "RELATION_MANY_RINGS":
                relations.append(el)
        if not relations:
            return
        rel = relations[0]
        expected = 0
        for member in rel.get("members") or []:
            if not isinstance(member, dict) or member.get("type") != "way":
                continue
            if (member.get("role") or "outer") == "inner":
                continue
            geom = member.get("geometry") or []
            if len(geom) >= 4:
                first, last = geom[0], geom[-1]
                if (first.get("lat") == last.get("lat")
                        and first.get("lon") == last.get("lon")):
                    expected += 1
        features = result or []
        got = 0
        for feature in features:
            tags = getattr(feature, "tags", None) or {}
            if tags.get("_req_marker") == "RELATION_MANY_RINGS":
                got += 1
        complete = bool(expected > 0 and got >= expected)
        emit(
            "WATER.RELATION_ASSEMBLED",
            req=["REQ-0002"],
            detail={
                "complete": complete,
                "expected": int(expected),
                "got": int(got),
            },
        )
    except Exception:
        return


def prove_trim(args, result):
    try:
        objects = _get(args, "objects", pos=0)
        if not isinstance(objects, (list, tuple)):
            return
        zero = []
        for item in objects:
            nearest = _as_float(getattr(item, "nearest_m", None))
            kind = getattr(item, "kind", None)
            geom = getattr(item, "geom", "line")
            if nearest == 0.0 and geom == "line" and kind in {
                    "river", "stream", "canal", "culvert"}:
                zero.append(item)
        if not zero:
            return
        kept = result or []
        kept_ids = {id(item) for item in kept}
        all_kept = all(id(item) in kept_ids for item in zero)
        emit(
            "WATER.TRIM_ZERO",
            req=["REQ-0003"],
            detail={
                "zero_count": len(zero),
                "all_zero_kept": bool(all_kept),
            },
        )
    except Exception:
        return


def prove_measure_feature(args, result):
    try:
        if result is None:
            return
        feature = _get(args, "feature", pos=0)
        grid = _get(args, "grid", pos=5)

        if grid is not None and getattr(result, "water_mouth", None) is not None:
            visible = getattr(result, "outflow_visible", None)
            is_bool = isinstance(visible, bool)
            missing = visible is None
            emit(
                "WATER.OUTFLOW_VISIBILITY",
                req=["REQ-0004"],
                detail={
                    "visibility_is_bool": bool(is_bool),
                    "visibility_missing": bool(missing),
                },
            )

        base_kind = getattr(feature, "kind", None)
        geom = getattr(feature, "geom", "line")
        if geom == "line" and base_kind in {"river", "stream", "canal", "culvert"}:
            hidden = bool(getattr(feature, "hidden", False))
            share = getattr(feature, "hidden_share", None)
            share_f = _as_float(share)
            expected_hidden = hidden or (share_f is not None and share_f >= 0.8)
            expected_kind = "culvert" if expected_hidden else base_kind
            got_kind = getattr(result, "kind", None)
            emit(
                "WATER.HIDDEN_KIND",
                req=["REQ-0008"],
                detail={
                    "consistent": bool(got_kind == expected_kind),
                    "expected_kind": str(expected_kind),
                    "got_kind": str(got_kind),
                },
            )
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        capped = int(result.get("capped_sides") or 0)
        width_capped = bool(result.get("width_capped"))
        ci = result.get("closure_index")
        enc = result.get("enclosure")
        reason = result.get("closure_reason")
        confidence = result.get("closure_confidence")

        if capped >= 2:
            flat_ok = bool(ci is None and reason == "flat_valley")
        else:
            flat_ok = True

        width_ok = bool(width_capped == (capped > 0))

        if capped >= 2:
            formula_ok = bool(ci is None)
        elif enc is not None:
            enc_f = float(enc)
            expected_ci = enc_f / (1.0 + enc_f)
            formula_ok = bool(ci is not None and abs(float(ci) - expected_ci) <= 0.005)
        else:
            formula_ok = bool(ci is None)

        if capped > 0 or (enc is not None and float(enc) < 0.05):
            expected_conf = "low"
        elif enc is not None and float(enc) >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
        conf_ok = bool(confidence == expected_conf)

        all_ok = bool(flat_ok and width_ok and formula_ok and conf_ok)
        emit(
            "WATER.MOUTH_RULE",
            req=["REQ-0005"],
            detail={
                "all_ok": all_ok,
                "flat_ok": bool(flat_ok),
                "width_ok": bool(width_ok),
                "formula_ok": bool(formula_ok),
                "confidence_ok": bool(conf_ok),
            },
        )
    except Exception:
        return


def _polyline_hits_disk(arr, radius):
    pts = np.asarray(arr, dtype=float)
    if pts.ndim != 2 or pts.shape[1] < 2 or len(pts) == 0:
        return False
    pts = pts[:, :2]
    r = float(radius) + 1e-9
    if np.any(np.hypot(pts[:, 0], pts[:, 1]) <= r):
        return True
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        dd = float(np.dot(d, d))
        if dd <= 1e-18:
            continue
        t = -float(np.dot(a, d)) / dd
        t = min(1.0, max(0.0, t))
        closest = a + t * d
        if float(np.hypot(closest[0], closest[1])) <= r:
            return True
    return False


def prove_clip_runs(args, result):
    try:
        pts = _get(args, "pts", pos=0)
        limit = _as_float(_get(args, "limit_m", pos=1))
        if pts is None or limit is None:
            return
        should_keep = _polyline_hits_disk(pts, limit)
        emit(
            "WATER.CLIP_RUNS",
            req=["REQ-0006"],
            detail={
                "should_keep": bool(should_keep),
                "kept": bool(result),
            },
        )
    except Exception:
        return


def prove_clip_near(args, result):
    try:
        pts = _get(args, "pts", pos=0)
        limit = _as_float(_get(args, "limit_m", pos=1))
        if pts is None or limit is None:
            return
        should_keep = _polyline_hits_disk(pts, limit)
        emit(
            "WATER.CLIP_NEAR",
            req=["REQ-0006"],
            detail={
                "should_keep": bool(should_keep),
                "kept": bool(result),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        payload = _get(args, "payload")
        elements = payload.get("elements") if isinstance(payload, dict) else None
        elements = elements if isinstance(elements, list) else []

        markers = set()
        names = set()
        for el in elements:
            if not isinstance(el, dict):
                continue
            tags = el.get("tags") or {}
            if tags.get("_req_marker"):
                markers.add(str(tags.get("_req_marker")))
            if tags.get("name"):
                names.add(str(tags.get("name")))

        if "CONFLUENCE_5KM" in markers:
            by_name = {}
            for metric in result or []:
                name = getattr(metric, "name", None)
                if name:
                    by_name[name] = metric
            alpha = by_name.get("ReqAlpha")
            beta = by_name.get("ReqBeta")
            ac = len(getattr(alpha, "confluences", None) or []) if alpha is not None else 0
            bc = len(getattr(beta, "confluences", None) or []) if beta is not None else 0
            emit(
                "WATER.CONFLUENCE_RADIUS",
                req=["REQ-0007"],
                detail={
                    "both_found": bool(ac > 0 and bc > 0),
                    "alpha_confs": int(ac),
                    "beta_confs": int(bc),
                },
            )

        if "TIDAL_ALLOW_1" in markers:
            allowed = bool(_get(args, "allow_network", True))
            emit(
                "TIDAL.NETWORK_ALLOWED",
                req=["REQ-0009"],
                detail={"allowed": allowed},
            )
    except Exception:
        return


PROVE = {
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.pack:trim_water": prove_trim,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:measure_water": prove_measure_water,
}
