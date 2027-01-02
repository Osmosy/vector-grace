from __future__ import annotations

import math

import numpy as np
from probe import emit
from pyproj import Transformer

_VALID_CONFIDENCE = {"low", "medium", "high"}
_TRANSFORMERS: dict[int, Transformer] = {}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and not (
        isinstance(value, float) and math.isnan(value)
    )


def _first_pack(args):
    if isinstance(args, dict):
        if isinstance(args.get("pack"), dict):
            return args["pack"]
        for value in args.values():
            if isinstance(value, dict) and ("water" in value or "sectors" in value):
                return value
    return None


def prove_validate(args, result):
    pack = _first_pack(args)
    if not isinstance(pack, dict):
        return
    violations = result if isinstance(result, list) else []

    def reported(code: str, prefix: str) -> bool:
        for item in violations:
            if not isinstance(item, dict):
                continue
            if item.get("code") == code and str(item.get("path", "")).startswith(prefix):
                return True
        return False

    waters = pack.get("water") or []
    if not isinstance(waters, list):
        return

    for index, water in enumerate(waters):
        if not isinstance(water, dict):
            continue
        base = f"water[{index}]"

        # I-07: явные исключения по документации.
        if water.get("visible") is True:
            hidden_share = water.get("hidden_share")
            hidden_by_share = _is_number(hidden_share) and float(hidden_share) >= 0.8
            hidden_exception = hidden_by_share or water.get("visible") is False
            crossings = water.get("crossings_2km")
            crossings_ok = _is_number(crossings) and float(crossings) >= 2
            same_mountain = (
                water.get("in_mountain") is not None
                and water.get("in_mountain") == water.get("out_mountain")
            )
            required = (
                same_mountain
                and not hidden_exception
                and not water.get("loop")
                and crossings_ok
            )
            if required:
                emit(
                    "VALIDATE.I07_CASE",
                    req=["REQ-0001"],
                    detail={
                        "index": index,
                        "reported": reported("I-07", base + "."),
                    },
                )

        # I-05: все три критерия петли.
        loop = water.get("loop")
        if isinstance(loop, dict):
            ratio = loop.get("ratio")
            turn = loop.get("turn_deg")
            area_k = loop.get("area_k")
            ratio_ok = _is_number(ratio) and float(ratio) >= 3.0
            bad_turn = _is_number(turn) and float(turn) < 180.0
            bad_area = _is_number(area_k) and float(area_k) < 0.05
            if ratio_ok and (bad_turn or bad_area):
                emit(
                    "VALIDATE.I05_CASE",
                    req=["REQ-0002"],
                    detail={
                        "index": index,
                        "reported": reported("I-05", base + ".loop"),
                    },
                )

        # I-04: capped_sides == 2 требует closure_index = null.
        mouth = water.get("water_mouth")
        if isinstance(mouth, dict):
            closure = mouth.get("closure_index")
            capped_sides = mouth.get("capped_sides")
            if (
                closure is not None
                and _is_number(capped_sides)
                and int(capped_sides) >= 2
            ):
                emit(
                    "VALIDATE.I04_CASE",
                    req=["REQ-0003"],
                    detail={
                        "index": index,
                        "reported": reported("I-04", base + ".water_mouth"),
                    },
                )

        # I-10: парная уверенность должна присутствовать и быть допустимым значением.
        flow_present = water.get("flow_chosen") is not None
        if flow_present and water.get("flow_confidence") not in _VALID_CONFIDENCE:
            emit(
                "VALIDATE.I10_CASE",
                req=["REQ-0004"],
                detail={
                    "index": index,
                    "field": "flow",
                    "reported": reported("I-10", base + "."),
                },
            )
        if isinstance(mouth, dict):
            heuristic_present = (
                mouth.get("closure_index") is not None
                or mouth.get("enclosure") is not None
            )
            if heuristic_present and mouth.get("closure_confidence") not in _VALID_CONFIDENCE:
                emit(
                    "VALIDATE.I10_CASE",
                    req=["REQ-0004"],
                    detail={
                        "index": index,
                        "field": "water_mouth",
                        "reported": reported("I-10", base + "."),
                    },
                )


def prove_parse_features(args, result):
    if not isinstance(result, list):
        return
    for feature in result:
        if getattr(feature, "geom", None) != "area":
            continue
        tags = getattr(feature, "tags", {}) or {}
        emit(
            "WATER.PARSE_AREA",
            req=["REQ-0005"],
            detail={
                "kind": str(getattr(feature, "kind", "")),
                "closed": bool(getattr(feature, "closed", False)),
                "waterway": str(tags.get("waterway") or ""),
            },
        )


def prove__water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped_sides = result.get("capped_sides")
    if _is_number(capped_sides) and int(capped_sides) >= 2:
        emit(
            "WATER.MOUTH.CAPPED_TWO",
            req=["REQ-0007"],
            detail={
                "closure_is_none": result.get("closure_index") is None,
                "reason": str(result.get("closure_reason") or ""),
                "width_capped": bool(result.get("width_capped")),
                "capped_sides": int(capped_sides),
            },
        )

    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    if _is_number(width) and _is_number(left) and _is_number(right) and float(width) > 0.0:
        expected = (float(left) + float(right)) / float(width)
        actual = result.get("enclosure")
        matches = False
        if _is_number(actual):
            tolerance = max(0.01, abs(expected) * 0.05)
            matches = abs(float(actual) - expected) <= tolerance
        emit(
            "WATER.MOUTH.ENCLOSURE",
            req=["REQ-0007"],
            detail={
                "matches": bool(matches),
                "capped_sides": int(capped_sides) if _is_number(capped_sides) else None,
                "actual_is_none": actual is None,
            },
        )


def _forward_transformer(epsg: int) -> Transformer:
    tr = _TRANSFORMERS.get(int(epsg))
    if tr is None:
        tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
        _TRANSFORMERS[int(epsg)] = tr
    return tr


def _segment_distances(pts: np.ndarray) -> np.ndarray:
    a = pts[:-1]
    b = pts[1:]
    ab = b - a
    ap = -a
    denom = np.einsum("ij,ij->i", ab, ab)
    denom = np.where(denom == 0.0, 1e-9, denom)
    t = np.clip(np.einsum("ij,ij->i", ap, ab) / denom, 0.0, 1.0)
    proj = a + ab * t[:, None]
    return np.hypot(proj[:, 0], proj[:, 1])


def _circle_crossings(pts: np.ndarray, radius: float):
    out = []
    for idx, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        d = b - a
        aa = float(np.dot(d, d))
        if aa < 1e-12:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - radius * radius
        disc = bb * bb - 4.0 * aa * cc
        if disc < -1e-6:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        roots = [(-bb - root) / (2.0 * aa), (-bb + root) / (2.0 * aa)]
        last_t = None
        for t in roots:
            if -1e-7 <= t <= 1.0 + 1e-7:
                tc = min(1.0, max(0.0, t))
                if last_t is not None and abs(tc - last_t) < 1e-6:
                    continue
                last_t = tc
                point = a + d * tc
                out.append((point, idx, d))
    return out


def _half_width(grid, center: np.ndarray, perp: np.ndarray, sign: int, z0: float) -> float:
    half = 0.0
    for step in range(1, 61):
        d = float(step) * 50.0
        pos = center + perp * (sign * d)
        z = grid.point_value(float(pos[0]), float(pos[1]))
        if z is None or (isinstance(z, float) and math.isnan(z)):
            break
        zf = float(z)
        if math.isnan(zf):
            break
        half = d
        if zf - z0 > 20.0:
            # Максимум по оставшемуся профилю на ширину уже не влияет.
            return half
    return half


def _check_local_tangent(args, result):
    grid = args.get("grid") if isinstance(args, dict) else None
    if grid is None:
        return
    mouth = getattr(result, "water_mouth", None)
    coords = getattr(result, "coords", None)
    if not isinstance(mouth, dict) or not coords or len(coords) < 2:
        return
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if site_xy is None or epsg is None:
        return
    try:
        site_xy = np.asarray(site_xy, dtype=float)
        tr = _forward_transformer(int(epsg))
        lons = [float(c[0]) for c in coords]
        lats = [float(c[1]) for c in coords]
        xs, ys = tr.transform(lons, lats)
        pts = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)]) - site_xy
        if len(pts) < 2:
            return

        radius = float(args.get("meso_radius_m", 8000.0))
        crossings = _circle_crossings(pts, radius)
        if not crossings:
            return
        if len(crossings) == 1:
            chosen = crossings[0]
        elif getattr(result, "flow_chosen", None) == "downstream_toward_start":
            chosen = crossings[0]
        else:
            chosen = crossings[-1]

        exit_rel, _, tangent_vec = chosen
        distances = _segment_distances(pts)
        nearest = int(np.argmin(distances))
        i = min(max(nearest, 1), len(pts) - 2)
        flow_point = pts[i]

        chord = exit_rel - flow_point
        chord_norm = float(np.hypot(*chord))
        tangent_norm = float(np.hypot(*tangent_vec))
        if chord_norm < 1e-6 or tangent_norm < 1e-6:
            return
        tangent = tangent_vec / tangent_norm
        chord_u = chord / chord_norm
        dot = min(1.0, max(0.0, abs(float(np.dot(tangent, chord_u)))))
        angle_deg = math.degrees(math.acos(dot))
        if angle_deg < 15.0:
            return

        perp = np.array([-tangent[1], tangent[0]], dtype=float)
        abs_exit = exit_rel + site_xy
        z0 = grid.point_value(float(abs_exit[0]), float(abs_exit[1]))
        if z0 is None or math.isnan(float(z0)):
            return
        z0 = float(z0)

        width = _half_width(grid, abs_exit, perp, 1, z0) + _half_width(
            grid, abs_exit, perp, -1, z0
        )
        observed = mouth.get("width_m")
        if not _is_number(observed):
            return
        observed = float(observed)
        matches = abs(width - observed) <= max(1.0, 0.001 * abs(width))
        emit(
            "WATER.MOUTH_TANGENT",
            req=["REQ-0009"],
            detail={
                "matches": bool(matches),
                "angle_deg": round(float(angle_deg), 1),
                "expected_width_m": round(float(width), 1),
                "observed_width_m": round(observed, 1),
                "name": str(getattr(result, "name", "") or ""),
            },
        )
    except Exception:
        return


def prove_measure_feature(args, result):
    if result is None:
        return
    grid = args.get("grid") if isinstance(args, dict) else None
    if grid is not None and getattr(result, "water_mouth", None):
        value = getattr(result, "outflow_visible", None)
        if value is True:
            state = "true"
        elif value is False:
            state = "false"
        else:
            state = "none"
        emit(
            "WATER.MOUTH_VISIBILITY",
            req=["REQ-0006"],
            detail={
                "visible_state": state,
                "has_mouth": True,
            },
        )
    _check_local_tangent(args, result)


def prove_measure_water(args, result):
    if not isinstance(result, list):
        return
    for metric in result:
        name = getattr(metric, "name", None)
        if not name:
            continue
        confluences = getattr(metric, "confluences", None) or []
        emit(
            "WATER.METRIC",
            req=["REQ-0010"],
            detail={
                "name": str(name),
                "confluence_count": int(len(confluences)),
                "pieces": int(getattr(metric, "pieces", 1) or 1),
            },
        )


def prove__query(args, result):
    query = str(result or "")
    has_reservoir = ("landuse" in query and "reservoir" in query)
    has_basin = ("landuse" in query and "basin" in query)
    emit(
        "WATER.QUERY",
        req=["REQ-0008"],
        detail={
            "has_landuse_reservoir": bool(has_reservoir),
            "has_landuse_basin": bool(has_basin),
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_water_mouth": prove__water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_query": prove__query,
}
