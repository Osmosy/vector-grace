from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from probe import emit

_KEEP_NULL = {
    "closure_index", "closure_reason", "tidal", "dem_reason", "flow_dem_dir",
    "water_share", "outflow_visible", "confidence", "source", "exit",
}


def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _is_hidden_tags(tags: dict) -> bool:
    tags = tags or {}
    values = " ".join(str(tags.get(k, "")).lower() for k in
                      ("tunnel", "covered", "location", "indoor", "layer")).split()
    if "underground" in values or "culvert" in values:
        return True
    return str(tags.get("tunnel", "")).lower() in {"yes", "culvert"} or \
        str(tags.get("covered", "")).lower() in {"yes", "culvert"}


def _inside_segment_m(a, b, radius: float) -> float:
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    dx, dy = bx - ax, by - ay
    aa = dx * dx + dy * dy
    if aa <= 0.0:
        return 0.0
    bb = 2.0 * (ax * dx + ay * dy)
    cc = ax * ax + ay * ay - radius * radius
    disc = bb * bb - 4.0 * aa * cc
    cuts = [0.0, 1.0]
    if disc > 0.0:
        root = math.sqrt(disc)
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        for t in (t1, t2):
            if 0.0 < t < 1.0:
                cuts.append(t)
    cuts.sort()
    total = 0.0
    length = math.sqrt(aa)
    for t0, t1 in zip(cuts, cuts[1:]):
        mid = (t0 + t1) / 2.0
        x = ax + dx * mid
        y = ay + dy * mid
        if math.hypot(x, y) <= radius + 1e-9:
            total += (t1 - t0) * length
    return total


def prove_loop_confidence(args, result):
    try:
        ratio = float(args["ratio"])
        turn = float(args["turn_deg"])
        area = float(args["area_k"])
        worst = min(ratio / 3.0 - 1.0, turn / 180.0 - 1.0, area / 0.05 - 1.0)
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        confidence = result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else None
        emit("LOOP.CONF.CHECK", req=["REQ-0002"], detail={
            "loop_conf": True,
            "bad": bool(confidence != expected),
            "confidence": confidence,
            "expected": expected,
        })
    except Exception:
        pass


def prove_detect_loop(args, result):
    try:
        if result is None:
            emit("LOOP.DETECT.CHECK", req=["REQ-0001"], detail={
                "loop_true": False, "bad": False,
            })
            return
        is_loop = bool(result.get("is_loop"))
        bad = False
        if is_loop:
            bad = not (
                float(result.get("ratio", 0.0)) >= 3.0 - 1e-9
                and float(result.get("turn_deg", 0.0)) >= 180.0 - 1e-9
                and float(result.get("area_k", 0.0)) >= 0.05 - 1e-9
            )
        emit("LOOP.DETECT.CHECK", req=["REQ-0001"], detail={
            "loop_true": is_loop,
            "bad": bool(bad),
        })
    except Exception:
        pass


def prove_water_mouth(args, result):
    try:
        if result is None:
            emit("MOUTH.CHECK", req=["REQ-0003"], detail={"has_result": False, "bad": False})
            return
        violations = []
        capped = int(result.get("capped_sides") or 0)
        if bool(result.get("width_capped")) != (capped > 0):
            violations.append("width_capped")
        closure_index = result.get("closure_index")
        enclosure = result.get("enclosure")
        conf = result.get("closure_confidence")

        if capped >= 2:
            if closure_index is not None or result.get("closure_reason") != "flat_valley":
                violations.append("flat_valley")
            if conf != "low":
                violations.append("capped2_confidence")
        else:
            if result.get("closure_reason") is not None:
                violations.append("reason_without_two_caps")
            if enclosure is None or closure_index is None:
                violations.append("missing_enclosure_or_closure")
            width = float(result.get("width_m") or 0.0)
            lh = float(result.get("left_hill_m") or 0.0)
            rh = float(result.get("right_hill_m") or 0.0)
            if enclosure is not None and width > 0.0:
                expected_enclosure = ((lh + rh) / 2.0) / (width / 2.0)
                if abs(float(enclosure) - expected_enclosure) > 0.02:
                    violations.append("enclosure_formula")
            if enclosure is not None and float(enclosure) < 90.0 and closure_index is not None:
                expected_ci = round(float(enclosure) / (1.0 + float(enclosure)), 3)
                if abs(float(closure_index) - expected_ci) > 0.002:
                    violations.append("closure_formula")
            if enclosure is not None:
                enc = float(enclosure)
                # не проверяем уверенность вплотную к границе округления порога
                near_threshold = abs(enc - 0.05) < 0.005 or abs(enc - 0.20) < 0.005
                if not near_threshold:
                    if capped > 0 or enc < 0.05:
                        expected_conf = "low"
                    elif enc >= 0.20:
                        expected_conf = "high"
                    else:
                        expected_conf = "medium"
                    if conf != expected_conf:
                        violations.append("confidence")
        emit("MOUTH.CHECK", req=["REQ-0003"], detail={
            "has_result": True,
            "bad": bool(violations),
            "violations": ",".join(violations) if violations else None,
        })
    except Exception:
        pass


def prove_coverage(args, result):
    try:
        coords = args.get("coords")
        if not coords or len(coords) != 2:
            return
        if not (abs(float(coords[0][0]) - 44.0) < 1e-9
                and abs(float(coords[0][1]) - 56.0) < 1e-9
                and abs(float(coords[1][0]) - 44.2) < 1e-9
                and abs(float(coords[1][1]) - 56.0) < 1e-9):
            return
        from pyproj import Transformer

        epsg = int(args.get("epsg"))
        site_xy = args.get("site_xy")
        radius = float(args.get("radius_m"))
        tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        x0, y0 = tr.transform(float(coords[0][0]), float(coords[0][1]))
        x1, y1 = tr.transform(float(coords[1][0]), float(coords[1][1]))
        sx, sy = float(site_xy[0]), float(site_xy[1])
        expected = _inside_segment_m((x0 - sx, y0 - sy), (x1 - sx, y1 - sy), radius)
        got = float(result)
        emit("COVERAGE.CHECK", req=["REQ-0004"], detail={
            "marker": True,
            "bad": bool(abs(got - expected) > 1.0),
            "expected_m": round(expected, 2),
            "got_m": round(got, 2),
        })
    except Exception:
        pass


def prove_crossings(args, result):
    try:
        pts = np.asarray(args.get("pts"), dtype=float)
        radius = float(args.get("radius"))
        if pts.shape != (2, 2):
            return
        if not (abs(pts[0, 0] + 20000.0) < 1e-6 and abs(pts[0, 1]) < 1e-6
                and abs(pts[1, 0] - 20000.0) < 1e-6 and abs(pts[1, 1]) < 1e-6
                and abs(radius - 8000.0) < 1e-6):
            return
        hits = list(result or [])
        bad = len(hits) != 2
        if not bad:
            xs = sorted(float(h[0]) for h in hits)
            ys = [float(h[1]) for h in hits]
            bad = not (abs(xs[0] + 8000.0) < 1.0 and abs(xs[1] - 8000.0) < 1.0
                       and all(abs(y) < 1.0 for y in ys))
        emit("CROSSINGS.CHECK", req=["REQ-0005"], detail={
            "marker": True,
            "bad": bool(bad),
            "count": len(hits),
        })
    except Exception:
        pass


def prove_clip(args, result):
    try:
        pts = np.asarray(args.get("pts"), dtype=float)
        limit = float(args.get("limit_m"))
        if pts.shape != (2, 2):
            return
        if not (abs(pts[0, 0] + 20000.0) < 1e-6 and abs(pts[0, 1]) < 1e-6
                and abs(pts[1, 0] - 20000.0) < 1e-6 and abs(pts[1, 1]) < 1e-6
                and abs(limit - 12000.0) < 1e-6):
            return
        pieces = list(result or [])
        bad = len(pieces) != 1
        if not bad:
            piece = np.asarray(pieces[0], dtype=float)
            bad = not (
                piece.shape[0] >= 2
                and abs(float(piece[0, 0]) + 12000.0) < 1.0
                and abs(float(piece[-1, 0]) - 12000.0) < 1.0
                and abs(float(piece[0, 1])) < 1.0
                and abs(float(piece[-1, 1])) < 1.0
            )
        emit("CLIP.CHECK", req=["REQ-0006"], detail={
            "marker": True,
            "bad": bool(bad),
            "pieces": len(pieces),
        })
    except Exception:
        pass


def prove_prune(args, result):
    try:
        value = args.get("value")
        if not isinstance(value, dict) or not isinstance(result, dict):
            return
        bad = False
        for key, item in value.items():
            if item is None:
                expected_keep = key in _KEEP_NULL
            elif isinstance(item, (list, dict)) and not item:
                expected_keep = False
            else:
                expected_keep = True
            if (key in result) != expected_keep:
                bad = True
        emit("PRUNE.CHECK", req=["REQ-0008"], detail={"bad": bool(bad)})
    except Exception:
        pass


def prove_dump(args, result):
    try:
        payload = args.get("payload") or {}
        water_in = payload.get("water") or []
        ok = False
        try:
            parsed = json.loads(result)
            ok = len(parsed.get("water") or []) == len(water_in)
        except Exception:
            ok = False
        emit("DUMP.CHECK", req=["REQ-0009"], detail={
            "ok": bool(ok),
            "has_water": bool(water_in),
        })
    except Exception:
        pass


def prove_model_facing(args, result):
    try:
        measured = args.get("measured") or {}
        sectors = measured.get("sectors") or []
        if not sectors:
            return
        for sector in sectors:
            rings = sector.get("rings") or []
            if len(rings) < 3:
                return
        best_idx = max(
            range(len(sectors)),
            key=lambda i: sectors[i]["rings"][2]["max_rel_elev_m"],
        )
        expected = (best_idx * 15.0 + 180.0) % 360.0
        facing, why = result
        diff = abs((float(facing) - expected + 180.0) % 360.0 - 180.0)
        best_name = sectors[best_idx].get("mountain")
        bad = diff > 0.05 or (best_name is not None and str(best_name) not in str(why))
        emit("FACING.CHECK", req=["REQ-0010"], detail={
            "model_case": True,
            "bad": bool(bad),
            "expected_deg": round(expected, 3),
            "got_deg": round(float(facing), 3),
        })
    except Exception:
        pass


def prove_merge_by_name(args, result):
    try:
        features = args.get("features") or []
        marker_features = [f for f in features if getattr(f, "name", None) == "HiddenShareClaim"]
        if not marker_features:
            return
        total = 0.0
        hidden = 0.0
        for feature in features:
            coords = getattr(feature, "coords", None) or []
            length = 0.0
            for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
                length += _haversine_m(lon1, lat1, lon2, lat2)
            if getattr(feature, "name", None) == "HiddenShareClaim":
                total += length
                if _is_hidden_tags(getattr(feature, "tags", {}) or {}):
                    hidden += length
        if total <= 0.0:
            return
        expected = round(hidden / total, 2)
        lines = [line for line in (result or []) if getattr(line, "name", None) == "HiddenShareClaim"]
        got = getattr(lines[0], "hidden_share", None) if lines else None
        bad = not lines or got is None or abs(float(got) - expected) > 0.011
        emit("MERGE.HIDDEN.CHECK", req=["REQ-0011"], detail={
            "hidden_marker": True,
            "bad": bool(bad),
            "expected": expected,
            "got": got,
        })
    except Exception:
        pass


def prove_measure_feature(args, result):
    try:
        if result is None:
            return
        detail = {}
        req = ["REQ-0012"]

        flow_chosen = getattr(result, "flow_chosen", None)
        flow_confidence = getattr(result, "flow_confidence", None)
        i10_bad = flow_chosen is not None and flow_confidence is None

        mouth = getattr(result, "water_mouth", None)
        if isinstance(mouth, dict):
            has_pair_field = ("closure_index" in mouth) or ("enclosure" in mouth)
            if has_pair_field and mouth.get("closure_confidence") is None:
                i10_bad = True
        detail["i10_bad"] = bool(i10_bad)

        feature = args.get("feature")
        name = getattr(feature, "name", None)

        if name == "VisibilityClaim":
            req.append("REQ-0007")
            outflow = getattr(result, "outflow_visible", None)
            detail.update({
                "visibility_marker": True,
                "has_mouth": bool(mouth is not None),
                "visibility_missing": bool(outflow is None),
                "outflow_visible": outflow,
            })

        if name == "HiddenShareClaim":
            req.append("REQ-0011")
            kind = getattr(result, "kind", None)
            visible = getattr(result, "visible", None)
            detail.update({
                "hidden_marker": True,
                "kind": kind,
                "visible": visible,
                "hidden_bad": bool(not (kind == "culvert" and visible is False)),
            })

        emit("MEASURE.CHECK", req=req, detail=detail)
    except Exception:
        pass


def prove_find_confluences(args, result):
    try:
        if not isinstance(result, dict):
            return
        radius = float(args.get("radius_m", 8000.0))
        max_per_line = int(args.get("max_per_line", 5))
        bad = False
        for items in result.values():
            if items is None:
                continue
            if len(items) > max_per_line:
                bad = True
            distances = [float(item.get("dist_m", 0.0)) for item in items]
            if distances != sorted(distances):
                bad = True
            if any(d > radius + 0.2 for d in distances):
                bad = True
        emit("CONF.CHECK", req=["REQ-0013"], detail={"bad": bool(bad)})
    except Exception:
        pass


def prove_is_watercourse(args, result):
    try:
        obj = args.get("obj")
        geom = getattr(obj, "geom", "line")
        kind = getattr(obj, "kind", None)
        expected = geom == "line" and kind in {"river", "stream", "canal", "culvert"}
        emit("COURSE.CHECK", req=["REQ-0015"], detail={
            "bad": bool(bool(result) != expected),
            "geom": geom,
            "kind": kind,
        })
    except Exception:
        pass


def prove_load_osm_file(args, result):
    try:
        path = Path(str(args.get("path", "")))
        elements = result.get("elements") if isinstance(result, dict) else None
        emit("OSM.FILE.CHECK", req=["REQ-0014"], detail={
            "magic_case": bool(path.name == "magic_gzip.json"),
            "elements_count": int(len(elements or [])),
        })
    except Exception:
        pass


PROVE = {
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:is_watercourse": prove_is_watercourse,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:_dump_pack": prove_dump,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
